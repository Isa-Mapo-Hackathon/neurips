"""Verify historical checkpoint and published continuation offline; no model calls."""
from collections import Counter
import dataclasses
import hashlib
import json
import math
from pathlib import Path

from whowhen_eval.parse import parse_all_at_once
from whowhen_eval.score import score
import whowhen_eval

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / 'whowhen_pro/results/iam7'


def read(name):
    return json.loads((EVIDENCE / name).read_text())


def main():
    for name, expected in read('checksums.json').items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == expected, name
    ids = (EVIDENCE / 'ordered_ids.txt').read_text().splitlines()
    manifest = read('iam6-manifest.json')
    assert len(ids) == len(set(ids)) == 1444
    assert hashlib.sha256((EVIDENCE / 'ordered_ids.txt').read_bytes()).hexdigest() == manifest['checksums']['ordered_ids.txt']
    installed = Path(whowhen_eval.__file__).parent
    for item in read('iam6-installed-source-verification.json'):
        assert hashlib.sha256((installed / item['file']).read_bytes()).hexdigest() == item['sha256']
    first = read('first-trace.json')
    checkpoint = read('first-checkpoint.json')
    assert first['trace_id'] == ids[0] == 'gpqa_debate_0067'
    assert first['error'] is None and first['prediction']['parse_warnings'] == ['empty response']
    parsed = dataclasses.asdict(parse_all_at_once('', []))
    assert {k: v for k, v in parsed.items() if k != 'reason'} == first['prediction']
    assert score(parsed, first['ground_truth'], first['framework']) == first['score']
    assert first['score'] == {'agent': False, 'step': False, 'mode': False}
    assert checkpoint['raw_output_characters'] == 0
    attempts = [json.loads(line) for line in (EVIDENCE / 'http-attempts.jsonl').read_text().splitlines()]
    initial = attempts[0]
    assert initial['status'] == 200 and initial['sdk_retry_count'] == '0'
    assert initial['response_model'] == 'z-ai/glm-5'
    assert initial['finish_reasons'] == ['length']
    usage = initial['usage']
    assert first['usage'] == {'input_tokens': usage['prompt_tokens'], 'output_tokens': usage['completion_tokens'], 'total_tokens': usage['total_tokens']}
    cost = (usage['prompt_tokens'] + usage['completion_tokens'] * 3.2) / 1e6
    assert math.isclose(cost, usage['cost'])
    assert math.isclose(cost * 1444, checkpoint['naive_projected_cost_usd'])
    assert usage['completion_tokens_details']['reasoning_tokens'] == 8490 > usage['completion_tokens'] == 8192
    prompts = read('prompt-map.json')
    for attempt in attempts:
        assert attempt['model'] == 'zai-org/GLM-5:amazon-bedrock'
        assert attempt['temperature'] == 0 and attempt['max_tokens'] == 8192
        assert prompts[attempt['prompt_sha256']] == attempt['trace_id']
    path = EVIDENCE / 'predictions.jsonl'
    predictions = [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else [first]
    summary = read('summary.json')
    completed = [r['trace_id'] for r in predictions]
    assert completed == [i for i in ids if i in set(completed)]
    assert len(completed) == len(set(completed))
    assert completed == summary['completed_ids']
    missing, errors = set(summary['missing_ids']), set(summary['error_ids'])
    assert set(completed).isdisjoint(missing | errors) and missing.isdisjoint(errors)
    assert set(completed) | missing | errors == set(ids)
    assert summary['duplicate_ids'] == summary['unexpected_ids'] == []
    for row in predictions:
        assert row['model'] == 'openai/zai-org/GLM-5:amazon-bedrock' and row['error'] is None
        assert score(row['prediction'], row['ground_truth'], row['framework']) == row['score']
        successes = [a for a in attempts if a['trace_id'] == row['trace_id'] and a.get('status') == 200]
        assert len(successes) == 1
        use = successes[0]['usage']
        assert row['usage'] == {'input_tokens': use['prompt_tokens'], 'output_tokens': use['completion_tokens'], 'total_tokens': use['total_tokens']}
    exact = sum(r['score']['step'] for r in predictions)
    assert summary['observed_exact_step'] == {'numerator': exact, 'denominator': len(predictions), 'percentage': 100 * exact / len(predictions)}
    assert summary['usage'] == {k: sum(r['usage'][k] for r in predictions) for k in ['input_tokens','output_tokens','total_tokens']}
    assert sum(v['cohort_denominator'] for v in summary['by_benchmark'].values()) == 1444
    for b, values in summary['by_benchmark'].items():
        group = [r for r in predictions if r['benchmark'] == b]
        assert values['observed_denominator'] == len(group)
        assert values['exact_step_numerator'] == sum(r['score']['step'] for r in group)
        assert values['cohort_denominator'] == values['observed_denominator'] + values['missing'] + values.get('errors', 0)
    ledger_path = EVIDENCE / 'budget-ledger.json'
    if ledger_path.exists():
        ledger = read('budget-ledger.json')
        assert ledger['ceiling_nusd'] == 50_000_000_000
        assert ledger['actual_nusd'] + ledger['reserved_nusd'] <= ledger['ceiling_nusd']
        assert ledger['actual_nusd'] == sum(e['charge_nusd'] for e in ledger['entries'] if e['state'] == 'settled')
        assert ledger['reserved_nusd'] == sum(e['bound_nusd'] for e in ledger['entries'] if e['state'] != 'settled')
        assert ledger['entries'][0]['charge_nusd'] == 33132400
        assert ledger['attempts'] == len(ledger['entries'])
        assert summary['durable_admissions'] == ledger['attempts']
        assert summary['settlements'] == sum(e['state'] == 'settled' for e in ledger['entries'])
        uncertain = {e['trace_id'] for e in ledger['entries'] if e['state'] != 'settled'}
        assert set(summary['unknown_outcome_ids']) == uncertain
        assert set(summary['known_request_error_ids']) == errors - uncertain
        assert summary['http_attempts'] == len(attempts)
        assert {r['trace_id'] for r in ledger['record_digests']} == set(completed)
        archives = read('publication.json')['continuation_publication']['raw_response_file_sha256']
        for saved in ledger['record_digests']:
            entry = next(e for e in ledger['entries'] if e['trace_id'] == saved['trace_id'])
            if entry['id'] != 1:
                assert saved['response_sha256'] == archives[str(entry['id']) + '.json']
        assert len({e['trace_id'] for e in ledger['entries']}) == ledger['attempts']
        for entry in ledger['entries'][1:]:
            assert entry['bound_nusd'] == 228966400
            if entry['state'] == 'settled':
                audit = entry['audit']
                assert audit['status'] == 200 and audit['response_model'] == 'z-ai/glm-5'
                use = audit['usage']
                charge = use['prompt_tokens'] * 1000 + use['completion_tokens'] * 3200
                assert entry['charge_nusd'] == charge <= entry['bound_nusd']
                assert math.isclose(use['cost'] * 1e9, charge)
        assert math.isclose(summary['reported_response_cost_usd'] * 1e9, ledger['actual_nusd'])
        assert math.isclose(summary['reserved_liability_usd'] * 1e9, ledger['reserved_nusd'])
    print(f'PASS: hashes, pinned parser/scorer, {exact}/{len(predictions)} observed, '
          f'{len(missing)} unattempted, {len(summary["unknown_outcome_ids"])} unknown outcomes, '
          f'{len(summary["known_request_error_ids"])} known request errors, usage and budget.')


if __name__ == '__main__':
    main()
