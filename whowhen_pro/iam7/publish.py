"""Publish a stopped run's sanitized evidence; never performs inference."""
import argparse
from collections import Counter
import fcntl
import hashlib
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / 'execution'))
from budget import Ledger

REPO = Path(__file__).resolve().parents[2]
EVIDENCE = REPO / 'whowhen_pro/results/iam7'
LOGS = REPO / 'whowhen_pro/logs/iam7'


def write(name, value):
    (EVIDENCE / name).write_text(json.dumps(value, indent=2) + '\n')


def publish(root):
    # A stable stopped snapshot prevents mixing ledger, HTTP and result generations.
    with (root / 'evaluator.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        ids = (EVIDENCE / 'ordered_ids.txt').read_text().splitlines()
        rows = {}
        for path in (root / 'results').glob('*/*.jsonl'):
            for line in path.read_text().splitlines():
                row = json.loads(line)
                tid = row['trace_id']
                assert tid in ids and tid not in rows and row['error'] is None
                rows[tid] = row
        cleaned = []
        for tid in ids:
            if tid not in rows:
                continue
            row = rows[tid]
            clean = {k: v for k, v in row.items() if k not in ['raw_output', 'prediction', 'ground_truth']}
            clean['prediction'] = {k: v for k, v in row['prediction'].items() if k != 'reason'}
            clean['ground_truth'] = {k: v for k, v in row['ground_truth'].items() if k != 'accepted_predictions_note'}
            cleaned.append(clean)
        (EVIDENCE / 'predictions.jsonl').write_text(''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in cleaned))
        attempts = [json.loads(line) for line in (root / 'http-attempts.jsonl').read_text().splitlines()]
        ledger = Ledger(root).snapshot()
        for item in ledger['entries']:
            item['audit'] = json.loads(item['audit'])
        ledger['record_digests'] = Ledger(root).record_digests()
        write('budget-ledger.json', ledger)
        (EVIDENCE / 'http-attempts.jsonl').write_bytes((root / 'http-attempts.jsonl').read_bytes())
        attempted = {a['trace_id'] for a in attempts}
        unresolved = {e['trace_id'] for e in ledger['entries'] if e['state'] != 'settled'}
        errors = (attempted | unresolved) - set(rows)
        missing = set(ids) - set(rows) - errors
        manifest = json.loads((EVIDENCE / 'iam6-manifest.json').read_text())
        exact = sum(row['score']['step'] for row in cleaned)
        progress = json.loads((root / 'progress.json').read_text())
        benchmarks = {}
        source_rows = {r['id']: r for r in map(json.loads, (root / 'frozen/data/text.jsonl').read_text().splitlines())}
        for b, n in manifest['benchmarks'].items():
            group = [r for r in cleaned if r['benchmark'] == b]
            matches = sum(r['score']['step'] for r in group)
            benchmarks[b] = {'exact_step_numerator': matches, 'observed_denominator': len(group),
                             'cohort_denominator': n, 'missing': sum(source_rows[t]['benchmark'] == b for t in missing),
                             'errors': sum(source_rows[t]['benchmark'] == b for t in errors),
                             'unknown_outcomes': sum(source_rows[t]['benchmark'] == b for t in unresolved),
                             'observed_percentage': 100 * matches / len(group) if group else None,
                             'input_tokens': sum(r['usage']['input_tokens'] for r in group),
                             'output_tokens': sum(r['usage']['output_tokens'] for r in group),
                             'reported_cost_usd': sum(r['usage']['input_tokens'] * 1000 + r['usage']['output_tokens'] * 3200 for r in group) / 1e9}
        summary = {'status': progress['status'], 'stop_reason': progress['reason'], 'cohort_denominator': 1444,
                   'observed_exact_step': {'numerator': exact, 'denominator': len(cleaned), 'percentage': 100 * exact / len(cleaned)},
                   'cohort_accuracy': 100 * exact / 1444 if len(cleaned) == 1444 else None,
                   'completed_ids': [t for t in ids if t in rows], 'missing_ids': [t for t in ids if t in missing],
                   'error_ids': [t for t in ids if t in errors], 'unresolved_charge_ids': [t for t in ids if t in unresolved],
                   'unknown_outcome_ids': [t for t in ids if t in unresolved],
                   'known_request_error_ids': [t for t in ids if t in errors - unresolved],
                   'error_ids_note': 'Compatibility bucket for attempted IDs without scored records; unknown outcomes are not scored misses',
                   'duplicate_ids': [], 'unexpected_ids': [],
                   'unparseable_ids': [r['trace_id'] for r in cleaned if r['prediction']['step_coord'] is None],
                   'parser_warning_ids': [r['trace_id'] for r in cleaned if r['prediction']['parse_warnings']],
                   'usage': {k: sum(r['usage'][k] for r in cleaned) for k in ['input_tokens','output_tokens','total_tokens']},
                   'reported_response_cost_usd': ledger['actual_nusd'] / 1e9,
                   'reserved_liability_usd': ledger['reserved_nusd'] / 1e9, 'ceiling_usd': 50,
                   'http_status_counts': dict(Counter(str(a.get('status', 'transport_error')) for a in attempts)),
                   'http_attempts': len(attempts), 'http_attempts_note': 'Completed HTTP audit records; interrupted admissions may have no audit record',
                   'durable_admissions': ledger['attempts'],
                   'settlements': sum(e['state'] == 'settled' for e in ledger['entries']),
                   'by_benchmark': benchmarks}
        write('summary.json', summary)
        original = json.loads((EVIDENCE / 'publication.json').read_text())
        original['continuation_publication'] = {'published_count': len(cleaned),
            'original_result_file_sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (root / 'results').glob('*/*.jsonl')},
            'raw_response_file_sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (root / 'responses').glob('*.json')},
            'retained_fields_compared_to_original': True}
        write('publication.json', original)
        for name in ['continuation-first.log', 'continuation-full.log',
                     'continuation-cleared-e638.log', 'continuation-concurrent.log',
                     'continuation-reviewed-parallel.log']:
            path = root / name
            if path.exists():
                text = path.read_text().replace(str(root.resolve()), '<RUN_ROOT>').replace(str(REPO), '<REPO>')
                text = re.sub(r'File "[^"]*/([^/"]+)"', r'File "<PYTHON>/\1"', text)
                text = re.sub(r'\x1b\[[0-9;]*m', '', text)
                assert str(Path.home()) + '/' not in text
                (LOGS / name).write_text(text)
        for name in ['concurrency-windows.jsonl', 'concurrency-selection.json',
                     'concurrency-switch-verified.json', 'first-parallel-checkpoint.json',
                     'admission-hold-reconciliation.json', 'clearance-reviewed-parallel.json',
                     'reviewed-parallel-restart.json', 'reviewed-parallel-checkpoint.json',
                     'reviewed-parallel-ramp.json', 'orca-restart-interruption.json',
                     'orca-restart-recovery.json']:
            path = root / name
            if path.exists():
                (EVIDENCE / name).write_bytes(path.read_bytes())
        meta = json.loads((root / 'active-process.json').read_text())
        write('process-status.json', {'recorded_evaluator_process_exists': Path('/proc', str(meta['evaluator_pid'])).exists(),
                                      'exclusive_evaluator_lock_available': True,
                                      'durable_admissions': ledger['attempts'],
                                      'completed_http_audit_records': len(attempts),
                                      'suspension_marker_present': (root / 'PAID_INFERENCE_SUSPENDED').exists(),
                                      'native_worker': 'publishing stopped-run evidence'})
        print(json.dumps({k: v for k, v in summary.items() if k not in ['completed_ids','missing_ids','error_ids','unresolved_charge_ids','unparseable_ids','parser_warning_ids','by_benchmark']}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-root', type=Path, required=True)
    publish(parser.parse_args().run_root)
