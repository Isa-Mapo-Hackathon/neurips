"""Reconstruct and verify frozen IAM-7 inputs offline, with no model calls."""
import argparse
import copy
import hashlib
import json
from pathlib import Path

import whowhen_eval
from whowhen_eval.run import iter_trace_refs, load_release, build_prompt
from whowhen_eval.prompts import load_taxonomy, user_msg


def digest(data):
    return hashlib.sha256(data).hexdigest()


def prepare(source, destination):
    evidence = Path(__file__).resolve().parents[1] / 'results/iam7'
    manifest = json.loads((evidence / 'iam6-manifest.json').read_text())
    ids = (evidence / 'ordered_ids.txt').read_text().splitlines()
    assert len(ids) == len(set(ids)) == 1444
    assert digest((evidence / 'ordered_ids.txt').read_bytes()) == manifest['checksums']['ordered_ids.txt']
    raw = (source / 'data/text.jsonl').read_bytes()
    taxonomy = (source / 'taxonomy.yaml').read_bytes()
    assert digest(raw) == manifest['release_sha256']
    assert digest(taxonomy) == manifest['checksums']['frozen/taxonomy.yaml']
    by_id = {json.loads(line)['id']: line for line in raw.splitlines(keepends=True)}
    frozen = b''.join(by_id[i] for i in ids)
    assert digest(frozen) == manifest['checksums']['frozen/data/text.jsonl']
    installed = Path(whowhen_eval.__file__).parent
    for item in json.loads((evidence / 'iam6-installed-source-verification.json').read_text()):
        assert digest((installed / item['file']).read_bytes()) == item['sha256'], item['file']
    for name, data in [('frozen/data/text.jsonl', frozen), ('frozen/taxonomy.yaml', taxonomy),
                       ('first-trace/data/text.jsonl', by_id[ids[0]]), ('first-trace/taxonomy.yaml', taxonomy)]:
        path = destination / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            assert path.read_bytes() == data, f'Refusing to overwrite {name}'
        else:
            path.write_bytes(data)
    refs = list(iter_trace_refs(destination / 'frozen', modality='text'))
    assert [ref.trace_id for ref in refs] == ids
    tax = load_taxonomy(destination / 'frozen')
    mapping = {}
    for ref in refs:
        release = load_release(destination / 'frozen', ref)
        parts = build_prompt(release, ref.framework, tax)
        stripped = copy.deepcopy(release)
        stripped['ground_truth'] = {}
        assert parts == build_prompt(stripped, ref.framework, tax)
        assert all(p['type'] == 'text' for p in parts)
        mapping[digest(json.dumps([user_msg(parts)], sort_keys=True).encode())] = ref.trace_id
    assert mapping == json.loads((evidence / 'prompt-map.json').read_text())
    (destination / 'prompt-map.json').write_text(json.dumps(mapping, indent=2) + '\n')
    print('PASS: 1444 ordered IDs, frozen dataset, 22 source hashes and all prompt digests.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--destination', type=Path, required=True)
    args = parser.parse_args()
    prepare(args.source, args.destination)
