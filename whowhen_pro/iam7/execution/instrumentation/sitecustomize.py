"""Record sanitized HTTP attempt metadata, never authorization or response bodies."""
import datetime
import hashlib
import json
import os
import threading
from pathlib import Path
import httpx

_log = os.environ.get('IAM7_ATTEMPT_LOG')
_map = os.environ.get('IAM7_PROMPT_MAP')
_ids = json.loads(Path(_map).read_text()) if _map else {}
_lock = threading.Lock()
_original = httpx.Client.send

def _send(self, request, *args, **kwargs):
    if not _log or request.url.host != 'router.huggingface.co':
        return _original(self, request, *args, **kwargs)
    payload = json.loads(request.content)
    digest = hashlib.sha256(json.dumps(payload.get('messages'), sort_keys=True).encode()).hexdigest()
    entry = {'time': datetime.datetime.now(datetime.timezone.utc).isoformat(),
             'trace_id': _ids.get(digest), 'prompt_sha256': digest,
             'sdk_retry_count': request.headers.get('x-stainless-retry-count'),
             'model': payload.get('model'), 'temperature': payload.get('temperature'),
             'max_tokens': payload.get('max_tokens'), 'path': request.url.path}
    try:
        response = _original(self, request, *args, **kwargs)
        entry['status'] = response.status_code
        if response.status_code == 200:
            body = json.loads(response.read())
            entry['response_model'] = body.get('model')
            entry['response_id'] = body.get('id')
            entry['usage'] = body.get('usage')
            entry['finish_reasons'] = [c.get('finish_reason') for c in body.get('choices', [])]
            entry['system_fingerprint'] = body.get('system_fingerprint')
        return response
    except Exception as exc:
        entry['exception_type'] = type(exc).__name__
        raise
    finally:
        with _lock:
            with open(_log, 'a') as f:
                f.write(json.dumps(entry)+'\n')

if _log:
    httpx.Client.send = _send
