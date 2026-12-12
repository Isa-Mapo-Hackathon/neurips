"""Fail-closed, durable accounting in integer nanodollars before each HTTP send."""
import datetime
from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
import sqlite3
from pathlib import Path

CEILING = 50_000_000_000
INITIAL_CHARGE = 33_132_400
CONTEXT_LIMIT = 202752
MAX_OUTPUT = 8192
# Full provider context at $1/M plus requested output ceiling at $3.20/M.
# This deliberately over-reserves input instead of estimating tokenizer usage.
CHARGE_BOUND = CONTEXT_LIMIT * 1000 + MAX_OUTPUT * 3200
FIRST_ID = 'gpqa_debate_0067'


class BudgetStop(BaseException):
    """Not retryable by the SDK or the upstream per-trace Exception handler."""


def durable_write(path, content):
    path = Path(path)
    temp = path.with_name(path.name + '.tmp')
    with temp.open('wb') as f:
        f.write(content)
        f.flush()
        os.fsync(f.fileno())
    os.replace(temp, path)
    fd = os.open(path.parent, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


@contextmanager
def admission_boundary(root):
    """Serialize durable reservation and external pause activation across processes."""
    with (Path(root) / 'admission.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def suspend_admission(root, reason):
    # Once this returns, every later reservation sees the durable marker.
    # Reservations committed before this boundary are admitted and may drain.
    with admission_boundary(root):
        durable_write(Path(root) / 'PAID_INFERENCE_SUSPENDED', (reason + '\n').encode())


class Ledger:
    def __init__(self, root, bootstrap=False):
        self.root = Path(root)
        self.path = self.root / 'budget.sqlite3'
        marker = self.root / 'budget.initialized'
        if not self.path.exists():
            if marker.exists() or not bootstrap:
                raise BudgetStop('Missing ledger: refusing to reset spending history')
            with self.connect() as conn:
                conn.execute('CREATE TABLE attempts (id INTEGER PRIMARY KEY, trace_id TEXT UNIQUE NOT NULL, state TEXT NOT NULL, bound INTEGER NOT NULL, charge INTEGER, audit TEXT NOT NULL)')
                conn.execute('CREATE TABLE policy (ceiling INTEGER NOT NULL, bound INTEGER NOT NULL)')
                conn.execute('INSERT INTO policy VALUES (?,?)', (CEILING, CHARGE_BOUND))
                conn.execute('INSERT INTO attempts VALUES (1, ?, ?, ?, ?, ?)',
                             (FIRST_ID, 'settled', INITIAL_CHARGE, INITIAL_CHARGE,
                              json.dumps({'historical': True, 'status': 200})))
            durable_write(marker, b'Never delete or reset the ledger; uncertain charges stay reserved.\n')
        with self.connect() as conn:
            conn.execute('CREATE TABLE IF NOT EXISTS records (trace_id TEXT PRIMARY KEY, record_sha256 TEXT NOT NULL, response_sha256 TEXT)')
            if conn.execute('SELECT * FROM policy').fetchall() != [(CEILING, CHARGE_BOUND)]:
                raise BudgetStop('Ledger policy mismatch')
            first = conn.execute('SELECT trace_id,state,charge FROM attempts WHERE id=1').fetchone()
            if first != (FIRST_ID, 'settled', INITIAL_CHARGE):
                raise BudgetStop('Original charge missing or changed')

    def connect(self):
        conn = sqlite3.connect(self.path, timeout=10)
        conn.execute('PRAGMA journal_mode=WAL')
        conn.execute('PRAGMA synchronous=FULL')
        return conn

    def snapshot(self):
        with self.connect() as conn:
            rows = conn.execute('SELECT id,trace_id,state,bound,charge,audit FROM attempts ORDER BY id').fetchall()
        return {'ceiling_nusd': CEILING,
                'actual_nusd': sum(r[4] or 0 for r in rows if r[2] == 'settled'),
                'reserved_nusd': sum(r[3] for r in rows if r[2] != 'settled'),
                'attempts': len(rows),
                'entries': [dict(zip(['id', 'trace_id', 'state', 'bound_nusd', 'charge_nusd', 'audit'], r)) for r in rows]}

    def reserve(self, trace_id, active_tickets=()):
        with self.connect() as conn:
            conn.execute('BEGIN IMMEDIATE')
            rows = conn.execute('SELECT trace_id,state,bound,charge,id FROM attempts').fetchall()
            if any(row[0] == trace_id for row in rows):
                raise BudgetStop('Completed or attempted ID cannot be rebilled: ' + trace_id)
            # Only this live transport's known in-flight tickets may overlap.
            # A fresh process has no such tickets, so crashes still fail closed.
            if any(row[1] != 'settled' and row[4] not in active_tickets for row in rows):
                raise BudgetStop('Outstanding or uncertain charge blocks further requests')
            spent = sum((row[3] or 0) if row[1] == 'settled' else row[2] for row in rows)
            if spent + CHARGE_BOUND > CEILING:
                raise BudgetStop('Budget stop: conservative next-request bound exceeds remaining total')
            audit = json.dumps({'reserved_at': datetime.datetime.now(datetime.timezone.utc).isoformat()})
            cursor = conn.execute('INSERT INTO attempts(trace_id,state,bound,charge,audit) VALUES (?,?,?,?,?)',
                                  (trace_id, 'reserved', CHARGE_BOUND, None, audit))
            return cursor.lastrowid

    def settle(self, ticket, charge, audit):
        if type(charge) is not int or charge < 0:
            raise BudgetStop('Unknown response charge; reservation retained')
        with self.connect() as conn:
            conn.execute('BEGIN IMMEDIATE')
            row = conn.execute('SELECT state,bound FROM attempts WHERE id=?', (ticket,)).fetchone()
            if not row or row[0] != 'reserved' or charge > row[1]:
                raise BudgetStop('Unreconciled charge or over-bound charge; reservation retained')
            conn.execute('UPDATE attempts SET state=?,charge=?,audit=? WHERE id=?',
                         ('settled', charge, json.dumps(audit), ticket))

    def pin_record(self, trace_id, record, response_sha256):
        digest = hashlib.sha256(json.dumps(record, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        with self.connect() as conn:
            conn.execute('BEGIN IMMEDIATE')
            state = conn.execute('SELECT state FROM attempts WHERE trace_id=?', (trace_id,)).fetchone()
            if state != ('settled',):
                raise BudgetStop('Cannot pin an unsettled response')
            old = conn.execute('SELECT record_sha256,response_sha256 FROM records WHERE trace_id=?', (trace_id,)).fetchone()
            if old is not None and old != (digest, response_sha256):
                raise BudgetStop('Saved result or archived response changed after durable validation: ' + trace_id)
            conn.execute('INSERT OR IGNORE INTO records VALUES (?,?,?)', (trace_id, digest, response_sha256))
        return digest

    def record_digests(self):
        with self.connect() as conn:
            return [{'trace_id': r[0], 'record_sha256': r[1], 'response_sha256': r[2]}
                    for r in conn.execute('SELECT trace_id,record_sha256,response_sha256 FROM records ORDER BY trace_id')]
