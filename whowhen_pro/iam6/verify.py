"""Offline verification of published IAM-6 evidence; never calls a model."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / 'whowhen_pro/results/iam6'

def require(condition, message):
    if not condition:
        raise ValueError(message)

def read_jsonl(path):
    return [json.loads(line) for line in path.read_text().splitlines()]

def verify(rescore=False):
    for name, digest in json.loads((EVIDENCE / 'checksums.json').read_text()).items():
        require(hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest, f'Checksum mismatch: {name}')
    manifest = json.loads((EVIDENCE / 'manifest.json').read_text())
    ids = (EVIDENCE / 'ordered_ids.txt').read_text().splitlines()
    for name in ('ordered_ids.txt', 'preserved_subset_500_ids.txt'):
        require(hashlib.sha256((EVIDENCE / name).read_bytes()).hexdigest() == manifest['checksums'][name], f'Manifest hash: {name}')
    require(len((EVIDENCE / 'preserved_subset_500_ids.txt').read_text().splitlines()) == 500, '500-ID manifest count')
    rows = read_jsonl(EVIDENCE / 'predictions.jsonl')
    require(len(ids) == len(set(ids)) == len(rows) == 1444, 'Final ID count/uniqueness')
    require([r['trace_id'] for r in rows] == ids, 'Prediction order/ID mismatch')
    require(all(r['error'] is None for r in rows), 'Failed final record')
    require(all(r['model'] == 'openai/openai/gpt-oss-120b:deepinfra' and r['protocol'] == 'all_at_once' and r['modality'] == 'text' for r in rows), 'Model/protocol mismatch')
    require(all('raw_output' not in r and 'reason' not in (r['prediction'] or {}) and 'accepted_predictions_note' not in r['ground_truth'] for r in rows), 'Excluded prose field present')
    require(sum(r['score']['step'] is True for r in rows) == 1070, 'Exact-step total')
    empty = [r for r in rows if not (r['prediction'] or {}).get('step_coord')]
    require(len(empty) == 1 and empty[0]['trace_id'] == 'scibench_dylan_0023' and empty[0]['score']['step'] is False, 'Unparseable response accounting')
    require(empty[0]['usage']['output_tokens'] == 8192, 'Empty response token cap')
    totals = {k: sum(r['usage'][k] for r in rows) for k in ('input_tokens','output_tokens','total_tokens')}
    require(totals == {'input_tokens':6159963,'output_tokens':931735,'total_tokens':7091698}, 'Usage totals')
    require(all(r['usage']['input_tokens'] + r['usage']['output_tokens'] == r['usage']['total_tokens'] for r in rows), 'Per-ID usage totals')
    summary = json.loads((EVIDENCE / 'summary.json').read_text())
    require(summary['complete'] and summary['records'] == summary['denominator'] == 1444 and summary['exact_step_matches'] == 1070 and summary['usage'] == totals, 'Summary totals')
    for key in ('missing_ids','failed_ids','duplicate_ids','unexpected_ids','malformed_records','score_mismatches','metadata_mismatches','missing_usage_ids'):
        require(summary[key] == [], f'Summary {key}')
    require(summary['unparseable_ids'] == [empty[0]['trace_id']], 'Summary unparseable IDs')
    require(sorted(summary['parse_warning_ids']) == sorted(r['trace_id'] for r in rows if r['prediction']['parse_warnings']), 'Warning IDs')
    require(dict(Counter(r['benchmark'] for r in rows)) == manifest['benchmarks'], 'Benchmark denominators')
    for name, expected in summary['per_benchmark'].items():
        group = [r for r in rows if r['benchmark'] == name]
        matches = sum(r['score']['step'] is True for r in group)
        require(len(group) == expected['denominator'] == expected['records'] and matches == expected['exact_step_matches'], f'Counts: {name}')
        require(expected['accuracy'] == matches / len(group), f'Accuracy: {name}')
        require(expected['usage'] == {k:sum(r['usage'][k] for r in group) for k in totals}, f'Usage: {name}')
    tests = read_jsonl(EVIDENCE / 'scorer-tests.jsonl')
    require([r['trace_id'] for r in tests] == ids and all(r['ok'] for r in tests), 'Round-trip validation IDs/outcomes')
    require(json.loads((EVIDENCE / 'scorer-alternates.json').read_text())['ok'], 'Accepted-alternates validation')
    attempts = read_jsonl(EVIDENCE / 'http-attempts.jsonl')
    require(len(attempts) == 1468, 'Attempt count')
    require(Counter(a['trace_id'] for a in attempts if a.get('status') == 200) == Counter(ids), 'Exactly one successful HTTP response per ID')
    require(Counter(str(a.get('status', a.get('exception_type'))) for a in attempts) == Counter({'200':1444,'402':1,'429':21,'RemoteProtocolError':2}), 'Attempt outcomes')
    require(sum(int(a['sdk_retry_count'] or 0) > 0 for a in attempts) == 23, 'SDK retry count')
    require(all(a['trace_id'] in ids and a['model'] == 'openai/gpt-oss-120b:deepinfra' and a['temperature'] == 0 and a['max_tokens'] == 8192 for a in attempts), 'Actual request settings')
    historical = json.loads((EVIDENCE / 'historical-402.json').read_text())
    require(historical['trace_id'] == 'gpqa_debate_0067' and historical['prediction'] is None and '402' in historical['error'], 'Historical refusal')
    if rescore:
        from importlib.metadata import distribution
        from whowhen_eval.score import score
        provenance = json.loads(distribution('whowhen-eval').read_text('direct_url.json'))
        require(provenance['vcs_info']['commit_id'] == manifest['evaluator']['vcs_info']['commit_id'], 'Evaluator commit mismatch')
        for row in rows:
            require(score(row['prediction'], row['ground_truth'], row['framework']) == row['score'], f"Score mismatch: {row['trace_id']}")
    print('PASS: 1444 unique IDs; 1070 exact; 1 unparseable counted wrong; input=6159963 output=931735; 23 SDK retries; hashes and benchmark totals match.')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rescore', action='store_true', help='Also independently rescore with the pinned installed evaluator')
    verify(parser.parse_args().rescore)
