"""Recorded HF launch, with a publication-time gate for the spending hold."""
import os
import sys
from pathlib import Path

if os.environ.get('IAM7_OWNER_CONTINUATION_APPROVED') != '1':
    raise SystemExit('Paid inference blocked: owner continuation approval is pending.')


code_root = Path(__file__).resolve().parent
root = Path(os.environ['IAM7_RUN_ROOT']).resolve()
root.mkdir(parents=True, exist_ok=True)
from huggingface_hub import get_token
token = get_token()
if not token:
    raise SystemExit('Authorized Hugging Face credential unavailable')
os.environ['OPENAI_API_KEY'] = token
os.environ['OPENAI_API_BASE'] = 'https://router.huggingface.co/v1'
os.environ['PYTHONPATH'] = str(code_root/'instrumentation')
os.environ['IAM7_ATTEMPT_LOG'] = str(root/'http-attempts.jsonl')
os.environ['IAM7_PROMPT_MAP'] = str(root/'prompt-map.json')
os.execv(sys.executable, [sys.executable, '-m', 'whowhen_eval.run',
    '--model', 'openai/zai-org/GLM-5:amazon-bedrock', '--modality', 'text',
    '--temperature', '0', '--max-tokens', '8192', '--concurrency', '1',
    '--data-root', str(root/'frozen'), '--out', str(root/'results'), *sys.argv[1:]])
