"""Portable replay of the recorded launch; supply OPENAI_API_KEY in the environment."""
import os
import sys
from pathlib import Path


code_root = Path(__file__).resolve().parent
root = Path(os.environ['IAM6_RUN_ROOT']).resolve()
root.mkdir(parents=True, exist_ok=True)
token = os.environ.get('OPENAI_API_KEY')
if not token:
    raise SystemExit('Authorized Hugging Face credential unavailable')
os.environ['OPENAI_API_KEY'] = token
os.environ['OPENAI_API_BASE'] = 'https://router.huggingface.co/v1'
os.environ['PYTHONPATH'] = str(code_root/'instrumentation')
os.environ['IAM6_ATTEMPT_LOG'] = str(root/'http-attempts.jsonl')
os.environ['IAM6_PROMPT_MAP'] = str(root/'prompt-map.json')
os.execv(sys.executable, [sys.executable, '-m', 'whowhen_eval.run',
    '--model', 'openai/openai/gpt-oss-120b:deepinfra', '--modality', 'text',
    '--temperature', '0', '--max-tokens', '8192', '--concurrency', '8',
    '--data-root', str(root/'frozen'), '--out', str(root/'results'), *sys.argv[1:]])
