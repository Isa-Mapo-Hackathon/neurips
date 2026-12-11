"""Exercise real HTTP client plumbing with an in-memory transport, never network."""
import hashlib
import fcntl
import json
import sys
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
import unittest
from pathlib import Path
import httpx
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'execution'))
from budget import Ledger, BudgetStop
from transport import GuardedTransport

MESSAGES = [{'role': 'user', 'content': [{'type': 'text', 'text': 'fixture'}]}]
DIGEST = hashlib.sha256(json.dumps(MESSAGES, sort_keys=True).encode()).hexdigest()
PAYLOAD = {'model': 'zai-org/GLM-5:amazon-bedrock', 'messages': MESSAGES, 'temperature': 0.0, 'max_tokens': 8192}
RESPONSE = {'id': 'fixture-response', 'model': 'z-ai/glm-5', 'usage': {'prompt_tokens': 10, 'completion_tokens': 20, 'total_tokens': 30, 'cost': 0.000074, 'is_byok': False}, 'choices': [{'finish_reason': 'stop', 'message': {'role': 'assistant', 'content': ''}}]}


class TransportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.ledger = Ledger(self.root, bootstrap=True)
        self.guard = GuardedTransport(self.root, self.ledger, {DIGEST: 'new-id'})
        self.sends = 0

    def tearDown(self): self.tmp.cleanup()

    def call(self, response=RESPONSE, status=200, payload=PAYLOAD):
        def network(request):
            self.sends += 1
            return httpx.Response(status, json=response)
        with httpx.Client(transport=httpx.MockTransport(network)) as client:
            request = client.build_request('POST', 'https://router.huggingface.co/v1/chat/completions', json=payload)
            return self.guard.send(client, request, httpx.Client.send)

    def test_success_persists_raw_and_charge_and_prevents_rebilling(self):
        self.call()
        self.assertEqual(self.ledger.snapshot()['actual_nusd'], 33206400)
        self.assertEqual(self.ledger.snapshot()['reserved_nusd'], 0)
        self.assertTrue((self.root / 'responses/2.json').exists())
        with self.assertRaises(BudgetStop): self.call()
        self.assertEqual(self.sends, 1)

    def test_http_failure_retains_charge_bound_and_blocks_sdk_retry(self):
        with self.assertRaises(BudgetStop): self.call(status=429)
        self.assertEqual(Ledger(self.root).snapshot()['reserved_nusd'], 228966400)
        with self.assertRaises(BudgetStop): self.call()
        self.assertEqual(self.sends, 1)

    def test_unknown_cost_never_releases_reserved_charge(self):
        body = dict(RESPONSE, usage={'prompt_tokens': 10, 'completion_tokens': 20, 'total_tokens': 30})
        with self.assertRaises(BudgetStop): self.call(response=body)
        self.assertEqual(self.ledger.snapshot()['reserved_nusd'], 228966400)

    def test_parameter_change_rejected_before_http(self):
        for change in [{'model': 'other'}, {'temperature': 1}, {'max_tokens': 16384}, {'reasoning_effort': 'low'}]:
            with self.subTest(change=change):
                with self.assertRaises(BudgetStop): self.call(payload=dict(PAYLOAD, **change))
        self.assertEqual(self.sends, 0)

    def test_transport_interruption_retains_reservation_across_restart(self):
        def network(request):
            self.sends += 1
            raise httpx.ReadTimeout('offline fixture')
        with httpx.Client(transport=httpx.MockTransport(network)) as client:
            req = client.build_request('POST', 'https://router.huggingface.co/v1/chat/completions', json=PAYLOAD)
            with self.assertRaises(BudgetStop): self.guard.send(client, req, httpx.Client.send)
        with self.assertRaises(BudgetStop): Ledger(self.root).reserve('another-id')
        self.assertEqual(self.sends, 1)

    def test_redirect_is_never_followed_and_blocks_restart(self):
        def network(request):
            self.sends += 1
            if request.url.path == '/v1/chat/completions':
                return httpx.Response(302, headers={'location': '/redirected'})
            return httpx.Response(200, json=RESPONSE)
        with httpx.Client(transport=httpx.MockTransport(network), follow_redirects=True) as client:
            request = client.build_request('POST', 'https://router.huggingface.co/v1/chat/completions', json=PAYLOAD)
            with self.assertRaises(BudgetStop):
                self.guard.send(client, request, httpx.Client.send, follow_redirects=True)
        self.assertEqual(self.sends, 1)
        self.assertEqual(Ledger(self.root).snapshot()['reserved_nusd'], 228966400)
        with self.assertRaises(BudgetStop): Ledger(self.root).reserve('later-id')

    def test_home_suspension_stops_before_reservation_or_send(self):
        (self.root / 'PAID_INFERENCE_SUSPENDED').write_text('Home hold')
        with self.assertRaises(BudgetStop): self.call()
        self.assertEqual(self.sends, 0)
        self.assertEqual(self.ledger.snapshot()['attempts'], 1)

    def test_suspension_while_waiting_admission_mutex_prevents_reservation(self):
        # Reproduce the reported race without sleeps: the caller has passed any
        # pre-lock check, but cannot yet reserve or reach the HTTP boundary.
        underlying = threading.Lock()
        waiting = threading.Event()
        class ObservedLock:
            def __enter__(self):
                waiting.set()
                underlying.acquire()
            def __exit__(self, *args): underlying.release()
        self.guard.lock = ObservedLock()
        underlying.acquire()
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(self.call)
            try:
                self.assertTrue(waiting.wait(timeout=3))
                self.assertEqual(self.ledger.snapshot()['attempts'],1)
                (self.root/'PAID_INFERENCE_SUSPENDED').write_text('Home hold while queued')
            finally:
                underlying.release()
            with self.assertRaises(BudgetStop): future.result(timeout=3)
        self.assertEqual(self.ledger.snapshot()['attempts'],1)
        self.assertEqual(self.sends,0)

    def test_reservation_holds_same_external_pause_lock(self):
        reserve = self.ledger.reserve
        def checked_reserve(*args,**kwargs):
            with (self.root/'admission.lock').open('a') as other:
                with self.assertRaises(BlockingIOError):
                    fcntl.flock(other,fcntl.LOCK_EX|fcntl.LOCK_NB)
            return reserve(*args,**kwargs)
        with patch.object(self.ledger,'reserve',side_effect=checked_reserve): self.call()
        self.assertEqual(self.sends,1)
        self.assertEqual(self.ledger.snapshot()['reserved_nusd'],0)


if __name__ == '__main__': unittest.main()
