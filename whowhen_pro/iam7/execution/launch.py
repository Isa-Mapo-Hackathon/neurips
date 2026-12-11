"""Fixed IAM-7 continuation: validate retention before credentials or networking."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import sys

CODE = Path(__file__).resolve().parent
REPO = CODE.parents[2]
EVIDENCE = REPO / 'whowhen_pro/results/iam7'
RUN_ROOT = REPO / 'whowhen-pro/iam7-glm5'
MODEL = 'openai/zai-org/GLM-5:amazon-bedrock'
MODEL_DIR = 'openai_zai-org_GLM-5_amazon-bedrock'
FIRST_ID = 'gpqa_debate_0067'


def validate_store(root, args):
    if args:
        raise SystemExit('No CLI overrides accepted: resume, inputs, output and settings are fixed')
    target = root / 'results' / MODEL_DIR / 'gpqa.jsonl'
    if not target.is_file():
        raise SystemExit('Retained successful-response store is missing')
    publication = json.loads((EVIDENCE / 'publication.json').read_text())
    retained = []
    try:
        for line in target.read_bytes().splitlines(keepends=True):
            row = json.loads(line)
            if row.get('trace_id') == FIRST_ID:
                retained.append((line, row))
    except (ValueError, TypeError) as exc:
        raise SystemExit('Invalid retained result store') from exc
    if len(retained) != 1:
        raise SystemExit('Exactly one retained successful response is required')
    line, row = retained[0]
    if hashlib.sha256(line).hexdigest() != publication['raw_result_sha256']:
        raise SystemExit('Retained response changed; refuse rebilling or score alteration')
    if row.get('error') is not None or row.get('score', {}).get('step') is not False:
        raise SystemExit('Retained HTTP success must remain a scored miss')
    return row


def main():
    args = sys.argv[1:]
    root = Path(os.environ.get('IAM7_RUN_ROOT', str(RUN_ROOT))).resolve()
    validate_store(root, args)
    if (root / 'PAID_INFERENCE_SUSPENDED').exists():
        raise SystemExit('Paid inference suspended until Home relays re-review approval')
    if root != RUN_ROOT.resolve():
        raise SystemExit('Run-root relocation rejected: durable budget history is pinned')
    if os.environ.get('IAM7_OWNER_CONTINUATION_APPROVED') != '1':
        raise SystemExit('Owner continuation approval required')
    # This lock is held through validation, HTTP sends, result persistence and shutdown.
    with (root / 'evaluator.lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit('Another IAM-7 evaluator holds the lock')
        sys.path.insert(0, str(CODE))
        from continue_run import run
        run(root)


if __name__ == '__main__':
    main()
