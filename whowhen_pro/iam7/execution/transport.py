"""Explicitly installed HTTP budget gate; failure cannot silently disable it."""
import datetime
from decimal import Decimal
import hashlib
import json
import os
from pathlib import Path
import threading
from budget import BudgetStop, CONTEXT_LIMIT, MAX_OUTPUT, durable_write, admission_boundary


class GuardedTransport:
    def __init__(self, root, ledger, prompt_map):
        self.root = Path(root)
        self.ledger = ledger
        self.prompt_map = prompt_map
        self.lock = threading.Lock()
        self.active = set()
        self.stopped = False
        self.max_observed_inflight = 0

    def send(self, client, request, original, *args, **kwargs):
        try:
            return self._send(client, request, original, *args, **kwargs)
        except BaseException:
            with self.lock:
                self.stopped = True
            raise

    def _send(self, client, request, original, *args, **kwargs):
        if request.method != 'POST' or str(request.url) != 'https://router.huggingface.co/v1/chat/completions':
            raise BudgetStop('Unrecognized HTTP route; no request sent')
        payload = json.loads(request.content)
        if (payload.get('model') != 'zai-org/GLM-5:amazon-bedrock' or
            payload.get('temperature') != 0 or payload.get('max_tokens') != MAX_OUTPUT or
            any(k in payload for k in ['reasoning_effort', 'reasoning', 'tools', 'stream', 'n', 'response_format'])):
            raise BudgetStop('Request settings changed; no request sent')
        digest = hashlib.sha256(json.dumps(payload.get('messages'), sort_keys=True).encode()).hexdigest()
        trace_id = self.prompt_map.get(digest)
        if not trace_id:
            raise BudgetStop('Prompt outside frozen cohort; no request sent')
        with self.lock:
            if self.stopped or len(self.active) >= 8:
                raise BudgetStop('Admission stopped or eight-request concurrency ceiling reached')
            with admission_boundary(self.root):
                if (self.root / 'PAID_INFERENCE_SUSPENDED').exists():
                    raise BudgetStop('Paid admission suspended by Home; no request sent')
                ticket = self.ledger.reserve(trace_id, self.active)
                self.active.add(ticket)
                inflight = len(self.active)
                self.max_observed_inflight = max(self.max_observed_inflight, inflight)
        entry = {'time': datetime.datetime.now(datetime.timezone.utc).isoformat(),
                 'ledger_attempt': ticket, 'trace_id': trace_id, 'prompt_sha256': digest,
                 'sdk_retry_count': request.headers.get('x-stainless-retry-count'),
                 'model': payload['model'], 'temperature': payload['temperature'],
                 'max_tokens': payload['max_tokens'], 'path': request.url.path,
                 'inflight_at_admission': inflight}
        try:
            kwargs['follow_redirects'] = False
            entry['follow_redirects'] = False
            response = original(client, request, *args, **kwargs)
            entry['status'] = response.status_code
            raw = response.read()
            entry['response_sha256'] = hashlib.sha256(raw).hexdigest()
            (self.root / 'responses').mkdir(exist_ok=True)
            durable_write(self.root / 'responses' / f'{ticket}.json', raw)
            if response.status_code != 200:
                raise BudgetStop('HTTP failure: retain full possible charge; no SDK retry permitted')
            body = json.loads(raw)
            entry.update(response_model=body.get('model'), response_id=body.get('id'),
                         usage=body.get('usage'), finish_reasons=[c.get('finish_reason') for c in body.get('choices', [])],
                         system_fingerprint=body.get('system_fingerprint'))
            if body.get('model') != 'z-ai/glm-5':
                raise BudgetStop('Unexpected response model; reservation retained')
            usage = body.get('usage') or {}
            it, ot = usage.get('prompt_tokens'), usage.get('completion_tokens')
            if type(it) is not int or type(ot) is not int or not (0 <= it <= CONTEXT_LIMIT and 0 <= ot <= MAX_OUTPUT):
                raise BudgetStop('Unbounded or unknown usage; reservation retained')
            charge = it * 1000 + ot * 3200
            reported = Decimal(str(usage.get('cost', 'NaN'))) * 1_000_000_000
            if not reported.is_finite() or reported != charge or usage.get('is_byok') is not False:
                raise BudgetStop('Unknown or changed pricing; reservation retained')
            self.ledger.settle(ticket, charge, entry)
            return response
        except BudgetStop:
            raise
        except BaseException as exc:
            entry['exception_type'] = type(exc).__name__
            raise BudgetStop('Interrupted or invalid response; reservation retained') from exc
        finally:
            with self.lock:
                # Mark uncertainty before releasing its active ticket; no new admission
                # can treat a failed request as an ordinary in-flight reservation.
                if next(e for e in self.ledger.snapshot()['entries'] if e['id'] == ticket)['state'] != 'settled':
                    self.stopped = True
                with (self.root / 'http-attempts.jsonl').open('a') as f:
                    f.write(json.dumps(entry) + '\n')
                    f.flush()
                    os.fsync(f.fileno())
                self.active.remove(ticket)

    def install(self):
        import httpx
        original = httpx.Client.send
        guard = self
        def send(client, request, *args, **kwargs):
            return guard.send(client, request, original, *args, **kwargs)
        httpx.Client.send = send
        return original
