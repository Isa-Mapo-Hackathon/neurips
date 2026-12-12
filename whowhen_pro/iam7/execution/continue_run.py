"""Bounded ID-resuming coordinator around the unchanged pinned per-trace evaluator."""
import asyncio
import datetime
import hashlib
import json
import os
from pathlib import Path
import sys
import time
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
        pending = [ref for ref in refs if ref.trace_id not in records]
        width = 2
        measurements = {}
        stage_count, stage_seconds = 0, 0.0
        selected = False
        while pending:
            if (root / 'PAID_INFERENCE_SUSPENDED').exists():
                progress(root, ledger, records, ids, 'drained', 'Admission suspended; all batch work drained')
                return
            size = min(width, len(pending), limit - count if limit else len(pending))
            batch, pending = pending[:size], pending[size:]
            guard.max_observed_inflight = 0
            started = time.monotonic()
            async def evaluate_batch():
                sem = asyncio.Semaphore(width)
                async def evaluate(ref):
                    try:
                        return await evaluate_one(sem=sem, model=MODEL, data_root=root / 'frozen',
                                                  ref=ref, taxonomy=taxonomy, temperature=0.0, max_tokens=8192,
                                                  reasoning_effort=None, dry_run=False)
                    except BaseException as exc:
                        # Return failures as values so gather drains siblings instead of
                        # cancelling requests whose provider charge may already exist.
                        return exc
                return await asyncio.gather(*(evaluate(ref) for ref in batch))
            outcomes = asyncio.run(evaluate_batch())
            failures = []
            from retention import expected_record
            entries = {e['trace_id']: e for e in ledger.snapshot()['entries']}
            for ref, record in zip(batch, outcomes):
                if isinstance(record, BaseException):
                    failures.append(str(record))
                    continue
                if record.get('error') is not None:
                    durable_write(root / ('failed-' + ref.trace_id + '.json'), (json.dumps(record) + '\n').encode())
                    failures.append('Per-trace evaluator error; reconcile before retry')
                    continue
                try:
                    expected, digest = expected_record(root, entries[ref.trace_id], ref, taxonomy)
                    if any(record.get(k) != v for k, v in expected.items()):
                        raise BudgetStop('Saved result differs from archived response and pinned scorer')
                    # Serialize and pin each successful sibling even if another call is
                    # uncertain; never discard successful work because a batch failed.
                    store = ResultsStore.for_cell(root / 'results', MODEL, ref.benchmark)
                    store.append(record)
                    with store.path.open('rb') as f:
                        os.fsync(f.fileno())
                    ledger.pin_record(ref.trace_id, record, digest)
                    records[ref.trace_id] = record
                    count += 1
                    print(json.dumps({'new_trace_id': ref.trace_id, 'score': record['score'], 'usage': record['usage']}), flush=True)
                except BaseException as exc:
                    failures.append('Persistence validation failed: ' + str(exc))
            if not failures:
                records, _ = validate_records(root, ledger)
            elapsed = time.monotonic() - started
            state = ledger.snapshot()
            window = {'time': datetime.datetime.now(datetime.timezone.utc).isoformat(),
                      'configured_concurrency': width, 'observed_max_inflight': guard.max_observed_inflight,
                      'batch_ids': [r.trace_id for r in batch], 'saved': sum(r.trace_id in records for r in batch),
                      'elapsed_seconds': elapsed, 'saved_per_minute': sum(r.trace_id in records for r in batch) * 60 / elapsed,
                      'actual_nusd': state['actual_nusd'], 'reserved_nusd': state['reserved_nusd'],
                      'failures': failures}
            with (root / 'concurrency-windows.jsonl').open('a') as f:
                f.write(json.dumps(window) + '\n')
                f.flush()
                os.fsync(f.fileno())
            progress(root, ledger, records, ids, 'running')
            if failures:
                # Throttling also stops admission: its possible charge cannot be
                # silently released to attempt a lower-concurrency paid retry.
                raise BudgetStop('; '.join(failures))
            if limit and count >= limit:
                progress(root, ledger, records, ids, 'checkpoint_stop')
                return
            stage_count += len(batch)
            stage_seconds += elapsed
            if not selected and stage_count >= 16:
                measurements[width] = stage_count * 60 / stage_seconds
                if width < 8:
                    width *= 2
                else:
                    width = max(measurements, key=measurements.get)
                    selected = True
                durable_write(root / 'concurrency-selection.json', (json.dumps({
                    'saved_per_minute_by_width': measurements, 'next_width': width,
                    'ramp_complete': selected, 'selection': 'highest observed saved/minute over at least 16 IDs per width'}) + '\n').encode())
                stage_count, stage_seconds = 0, 0.0
        progress(root, ledger, records, ids, 'complete')
    except BudgetStop as exc:
        reason = str(exc)
        if ledger is not None:
            progress(root, ledger, records, ids, 'stopped', reason)
        else:
            print('Stopped before provider request: ' + reason, flush=True)
        raise SystemExit(3)
