"""Offline prompt audit and request-digest map for the portable retry logger."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
from whowhen_eval.run import iter_trace_refs, load_release, build_prompt
from whowhen_eval.prompts import load_taxonomy, user_msg

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--run-root', type=Path, required=True)
args = parser.parse_args()
root = args.run_root / 'frozen'
taxonomy = load_taxonomy(root)
expected = (Path(__file__).resolve().parents[1] / 'results/iam6/ordered_ids.txt').read_text().splitlines()
refs = list(iter_trace_refs(root, modality='text'))
if [ref.trace_id for ref in refs] != expected:
    raise ValueError('Input IDs do not match frozen order')
mapping = {}
for ref in refs:
    release = load_release(root, ref)
    parts = build_prompt(release, ref.framework, taxonomy)
    stripped = copy.deepcopy(release)
    stripped['ground_truth'] = {}
    if not all(part['type'] == 'text' for part in parts) or parts != build_prompt(stripped, ref.framework, taxonomy):
        raise ValueError(f'Prompt validation failed: {ref.trace_id}')
    digest = hashlib.sha256(json.dumps([user_msg(parts)], sort_keys=True).encode()).hexdigest()
    mapping[digest] = ref.trace_id
if len(mapping) != 1444:
    raise ValueError('Non-unique prompt digests')
(args.run_root / 'prompt-map.json').write_text(json.dumps(mapping, indent=2)+'\n')
print('PASS: 1444 text-only prompts independent of ground_truth; request digest map written.')
