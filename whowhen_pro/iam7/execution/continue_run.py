"""Serial ID-resuming coordinator around the unchanged pinned per-trace evaluator."""
import asyncio
import datetime
import hashlib
import json
import os
from pathlib import Path
import sys
import urllib.request

from budget import BudgetStop, Ledger, durable_write
from launch import EVIDENCE, MODEL, MODEL_DIR, FIRST_ID
from transport import GuardedTransport


def load_records(root, ids):
    records = {}
    for path in (root / 'results' / MODEL_DIR).glob('*.jsonl'):
        for line in path.read_text().splitlines():
            row = json.loads(line)
            tid = row.get('trace_id')
            if tid not in ids or tid in records or row.get('error') is not None:
                raise BudgetStop('Invalid/duplicate/error result store; reconcile before continuation')
            if row.get('model') != MODEL or not isinstance(row.get('score'), dict):
                raise BudgetStop('Result model or score mismatch')
            records[tid] = row
    return records


def progress(root, ledger, records, ids, status, reason=None):
    state = ledger.snapshot()
    report = {'updated_at': datetime.datetime.now(datetime.timezone.utc).isoformat(),
              'status': status, 'reason': reason, 'cohort_count': len(ids),
              'completed_count': len(records), 'exact_step_numerator': sum(bool(r['score']['step']) for r in records.values()),
              'missing_count': len(ids) - len(records), 'actual_spend_usd': state['actual_nusd'] / 1e9,
              'reserved_liability_usd': state['reserved_nusd'] / 1e9,
              'ceiling_usd': 50, 'attempts': state['attempts']}
    durable_write(root / 'progress.json', (json.dumps(report, indent=2) + '\n').encode())
    print(json.dumps(report), flush=True)


def run(root):
    ids = (EVIDENCE / 'ordered_ids.txt').read_text().splitlines()
    ledger = None
    records = {}
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        from prepare import prepare
        prepare(Path(__file__).resolve().parents[3] / 'whowhen-pro', root)
        records = load_records(root, set(ids))
        history = (root / 'http-attempts.jsonl').read_bytes()
        bootstrap = (list(records) == [FIRST_ID] and
                     hashlib.sha256(history).hexdigest() == json.loads((EVIDENCE / 'publication.json').read_text())['original_http_log_sha256'])
        ledger = Ledger(root, bootstrap=bootstrap)
        state = ledger.snapshot()
        if state['reserved_nusd']:
            raise BudgetStop('Outstanding/uncertain liability persists; continuation refused')
        if {e['trace_id'] for e in state['entries']} != set(records):
            raise BudgetStop('Settled HTTP responses and saved results differ; recover locally, never rebill')
        from retention import validate_records
        records, _ = validate_records(root, ledger)
        catalogue = json.load(urllib.request.urlopen('https://router.huggingface.co/v1/models', timeout=30))
        model = next(m for m in catalogue['data'] if m['id'] == 'zai-org/GLM-5')
        provider = next(p for p in model['providers'] if p['provider'] == 'amazon-bedrock')
        if provider['status'] != 'live' or provider['pricing'] != {'input': 1, 'output': 3.2} or provider['context_length'] != 202752:
            raise BudgetStop('Provider availability, context or price changed')
        durable_write(root / 'continuation-provider.json', (json.dumps(model, indent=2) + '\n').encode())
        from huggingface_hub import get_token
        token = get_token()
        if not token:
            raise BudgetStop('Existing HF credential unavailable')
        os.environ['OPENAI_API_KEY'] = token
        os.environ['OPENAI_API_BASE'] = 'https://router.huggingface.co/v1'
        from whowhen_eval.run import evaluate_one, iter_trace_refs
        from whowhen_eval.prompts import load_taxonomy
        from whowhen_eval.store import ResultsStore
        guard = GuardedTransport(root, ledger, json.loads((root / 'prompt-map.json').read_text()))
        guard.install()  # Explicit import/installation; never optional sitecustomize loading.
        taxonomy = load_taxonomy(root / 'frozen')
        refs = list(iter_trace_refs(root / 'frozen', modality='text'))
        if [r.trace_id for r in refs] != ids:
            raise BudgetStop('Ordered cohort changed')
        limit = int(os.environ.get('IAM7_STOP_AFTER', '0'))
        if limit < 0:
            raise BudgetStop('Invalid checkpoint limit')
        durable_write(root / 'active-process.json', (json.dumps({'evaluator_pid': os.getpid(), 'single_process': True}) + '\n').encode())
        progress(root, ledger, records, ids, 'running')
        count = 0
        for ref in refs:
            if ref.trace_id in records:
                continue
            async def evaluate():
                return await evaluate_one(sem=asyncio.Semaphore(1), model=MODEL, data_root=root / 'frozen',
                                          ref=ref, taxonomy=taxonomy, temperature=0.0, max_tokens=8192,
                                          reasoning_effort=None, dry_run=False)
            record = asyncio.run(evaluate())
            if record.get('error') is not None:
                durable_write(root / 'failed-record.json', (json.dumps(record) + '\n').encode())
                raise BudgetStop('Per-trace evaluator error; saved separately; reconcile before retry')
            store = ResultsStore.for_cell(root / 'results', MODEL, ref.benchmark)
            store.append(record)
            with store.path.open('rb') as f:
                os.fsync(f.fileno())
            records[ref.trace_id] = record
            # Reparse archived content and pin the durable saved-record digest before advancing.
            records, _ = validate_records(root, ledger)
            count += 1
            progress(root, ledger, records, ids, 'running')
            print(json.dumps({'new_trace_id': ref.trace_id, 'score': record['score'], 'usage': record['usage']}), flush=True)
            if limit and count >= limit:
                progress(root, ledger, records, ids, 'checkpoint_stop')
                return
        progress(root, ledger, records, ids, 'complete')
    except BudgetStop as exc:
        reason = str(exc)
        if ledger is not None:
            progress(root, ledger, records, ids, 'stopped', reason)
        else:
            print('Stopped before provider request: ' + reason, flush=True)
        raise SystemExit(3)
