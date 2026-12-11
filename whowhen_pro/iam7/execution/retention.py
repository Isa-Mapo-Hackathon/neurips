"""Reparse archived responses and verify every saved result before ID skipping."""
import dataclasses
import hashlib
import json
import math
from pathlib import Path

from budget import BudgetStop, FIRST_ID
from launch import MODEL, MODEL_DIR, validate_store
from whowhen_eval.parse import parse_all_at_once
from whowhen_eval.prompts import load_taxonomy
from whowhen_eval.run import iter_trace_refs, load_release
from whowhen_eval.score import score
from whowhen_eval.store import ResultsStore


def expected_record(root, entry, ref, taxonomy):
    archive = root / 'responses' / f"{entry['id']}.json"
    if not archive.is_file():
        raise BudgetStop('Missing archived settled response: ' + entry['trace_id'])
    data = archive.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    audit = json.loads(entry['audit']) if isinstance(entry['audit'], str) else entry['audit']
    if audit.get('response_sha256') and audit['response_sha256'] != digest:
        raise BudgetStop('Archived HTTP response digest mismatch')
    body = json.loads(data)
    if body.get('model') != 'z-ai/glm-5' or body.get('id') != audit['response_id'] or body.get('usage') != audit['usage']:
        raise BudgetStop('Archive metadata differs from settled ledger')
    choices = body.get('choices') or []
    raw = ((choices[0].get('message') or {}).get('content') or '') if choices else ''
    if not isinstance(raw, str):
        raise BudgetStop('Unsupported archived response content')
    prediction = dataclasses.asdict(parse_all_at_once(raw, taxonomy.codes))
    release = load_release(root / 'frozen', ref)
    gt = release['ground_truth']
    use = body['usage']
    expected = {'protocol': 'all_at_once', 'model': MODEL, 'trace_id': ref.trace_id,
                'framework': ref.framework, 'benchmark': ref.benchmark, 'modality': 'text',
                'error_mode': gt.get('mode'), 'trace_path': 'data/text.jsonl', 'ground_truth': gt,
                'raw_output': raw, 'prediction': prediction, 'score': score(prediction, gt, ref.framework),
                'usage': {'input_tokens': use['prompt_tokens'], 'output_tokens': use['completion_tokens'],
                          'total_tokens': use['prompt_tokens'] + use['completion_tokens']}, 'error': None}
    return expected, digest


def validate_records(root, ledger, recover_missing=False):
    validate_store(root, [])
    refs = {r.trace_id: r for r in iter_trace_refs(root / 'frozen', modality='text')}
    taxonomy = load_taxonomy(root / 'frozen')
    entries = ledger.snapshot()['entries']
    if any(e['state'] != 'settled' for e in entries):
        raise BudgetStop('Outstanding or uncertain response cannot be recovered or skipped')
    records = {}
    for path in (root / 'results' / MODEL_DIR).glob('*.jsonl'):
        for line in path.read_text().splitlines():
            record = json.loads(line)
            tid = record.get('trace_id')
            if tid not in refs or tid in records:
                raise BudgetStop('Unexpected or duplicate saved ID')
            records[tid] = record
    settled = {e['trace_id'] for e in entries}
    if set(records) - settled:
        raise BudgetStop('Saved ID lacks a settled charge')
    if settled - set(records) and not recover_missing:
        raise BudgetStop('Settled response missing saved record; offline archive recovery required, never replay')
    recovered = []
    for entry in entries:
        tid = entry['trace_id']
        if tid == FIRST_ID:
            # Exact original bytes already checked, including its successful-but-wrong outcome.
            record = records[tid]
            assert score(record['prediction'], record['ground_truth'], record['framework']) == record['score']
            ledger.pin_record(tid, record, None)
            continue
        expected, digest = expected_record(root, entry, refs[tid], taxonomy)
        record = records.get(tid)
        if record is None:
            audit = json.loads(entry['audit']) if isinstance(entry['audit'], str) else entry['audit']
            record = dict(expected, timestamp=audit['time'], duration_s=None,
                          recovered_from_http_archive=True, duration_unavailable_due_to_interruption=True)
            # Pin before append: another crash remains recoverable from the same archive.
            ledger.pin_record(tid, record, digest)
            store = ResultsStore.for_cell(root / 'results', MODEL, refs[tid].benchmark)
            store.append(record)
            import os
            with store.path.open('rb') as f: os.fsync(f.fileno())
            records[tid] = record
            recovered.append(tid)
        else:
            for key, value in expected.items():
                if record.get(key) != value:
                    raise BudgetStop(f'Saved record differs from archive and pinned scorer: {tid} ({key})')
            ledger.pin_record(tid, record, digest)
    return records, recovered
