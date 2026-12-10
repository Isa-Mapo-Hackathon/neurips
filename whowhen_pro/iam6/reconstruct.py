"""Rebuild the exact frozen inputs from a downloaded release; no inference."""
import argparse
import hashlib
import json
import random
import sys
from pathlib import Path

EVIDENCE = Path(__file__).resolve().parents[1] / 'results' / 'iam6'

def require(condition, message):
    if not condition:
        raise ValueError(message)

def reconstruct(source, destination):
    require(sys.version_info[:2] == (3, 11), 'Use Python 3.11 for sampling parity')
    manifest = json.loads((EVIDENCE / 'manifest.json').read_text())
    raw = (source / 'data/text.jsonl').read_bytes()
    taxonomy = (source / 'taxonomy.yaml').read_bytes()
    require(hashlib.sha256(raw).hexdigest() == manifest['release_sha256'], 'Release checksum mismatch')
    require(hashlib.sha256(taxonomy).hexdigest() == manifest['checksums']['frozen/taxonomy.yaml'], 'Taxonomy checksum mismatch')
    lines = raw.splitlines(keepends=True)
    rows = [json.loads(line) for line in lines]
    require(len(rows) == 6257 and len({r['id'] for r in rows}) == 6257, 'Release ID/count mismatch')
    ids = (EVIDENCE / 'ordered_ids.txt').read_text().splitlines()
    sampled = random.Random(0).sample(rows, 1444)
    require([r['id'] for r in sampled] == ids, 'Sample order mismatch')
    by_id = dict(zip((r['id'] for r in rows), lines))
    frozen = b''.join(by_id[i] for i in ids)
    require(hashlib.sha256(frozen).hexdigest() == manifest['checksums']['frozen/data/text.jsonl'], 'Frozen checksum mismatch')
    require(not destination.exists(), 'Destination must be new; existing evidence is never overwritten')
    (destination / 'data').mkdir(parents=True)
    (destination / 'data/text.jsonl').write_bytes(frozen)
    (destination / 'taxonomy.yaml').write_bytes(taxonomy)
    print('Reconstructed 1444 unique rows in exact sampled order; both output hashes verified.')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--destination', type=Path, required=True)
    args = parser.parse_args()
    reconstruct(args.source, args.destination)
