"""Verify the partial IAM-7 evidence offline; never calls a model."""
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
    record = read('first-trace.json')
    checkpoint = read('first-checkpoint.json')
    summary = read('summary.json')
    assert record['trace_id'] == ids[0] == 'gpqa_debate_0067'
    assert record['error'] is None and record['prediction']['parse_warnings'] == ['empty response']
    # The original raw output is exactly empty; parsing it needs no taxonomy codes.
    parsed = dataclasses.asdict(parse_all_at_once('', []))
    assert {k: v for k, v in parsed.items() if k != 'reason'} == record['prediction']
    assert score(parsed, record['ground_truth'], record['framework']) == record['score']
    assert record['score'] == {'agent': False, 'step': False, 'mode': False}
    assert checkpoint['raw_output_characters'] == 0
    assert summary['completed_ids'] == [ids[0]]
    assert summary['missing_ids'] == ids[1:]
    assert summary['error_ids'] == summary['duplicate_ids'] == summary['unexpected_ids'] == []
    assert summary['observed_exact_step'] == {'numerator': 0, 'denominator': 1, 'percentage': 0.0}
    assert sum(v['cohort_denominator'] for v in summary['by_benchmark'].values()) == 1444
    assert sum(v['observed_denominator'] for v in summary['by_benchmark'].values()) == 1
    assert sum(v['missing'] for v in summary['by_benchmark'].values()) == 1443
    attempts = [json.loads(line) for line in (EVIDENCE / 'http-attempts.jsonl').read_text().splitlines()]
    assert len(attempts) == 1
    attempt = attempts[0]
    assert attempt['status'] == 200 and attempt['sdk_retry_count'] == '0'
    assert attempt['model'] == 'zai-org/GLM-5:amazon-bedrock'
    assert attempt['response_model'] == 'z-ai/glm-5'
    assert attempt['temperature'] == 0 and attempt['max_tokens'] == 8192
    assert attempt['finish_reasons'] == ['length']
    assert read('prompt-map.json')[attempt['prompt_sha256']] == ids[0]
    usage = attempt['usage']
    assert record['usage'] == {'input_tokens': usage['prompt_tokens'], 'output_tokens': usage['completion_tokens'], 'total_tokens': usage['total_tokens']}
    cost = (usage['prompt_tokens'] + usage['completion_tokens'] * 3.2) / 1e6
    assert math.isclose(cost, usage['cost'])
    assert math.isclose(cost * 1444, checkpoint['naive_projected_cost_usd'])
    assert math.isclose(cost, summary['reported_response_cost_usd'])
    assert usage['completion_tokens_details']['reasoning_tokens'] == 8490 > usage['completion_tokens'] == 8192
    print('PASS: hashes, pinned parser/scorer, 0/1 observed, 1443 missing, 1 request, usage and cost.')


if __name__ == '__main__':
    main()
