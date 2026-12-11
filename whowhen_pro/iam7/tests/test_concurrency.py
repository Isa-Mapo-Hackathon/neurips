"""Offline concurrent HTTP tests: real guard, SQLite, archives and HTTP plumbing."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import threading
import time
import unittest
import httpx
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'execution'))
from budget import Ledger, BudgetStop, CEILING, CHARGE_BOUND
from transport import GuardedTransport

class ConcurrencyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.ledger = Ledger(self.root, bootstrap=True)
        self.payloads = []
        mapping = {}
        for i in range(16):
            messages = [{'role': 'user', 'content': str(i)}]
            mapping[hashlib.sha256(json.dumps(messages, sort_keys=True).encode()).hexdigest()] = f'id-{i}'
            self.payloads.append(dict(model='zai-org/GLM-5:amazon-bedrock', messages=messages, temperature=0.0, max_tokens=8192))
        self.guard = GuardedTransport(self.root, self.ledger, mapping)
        self.sends = []
        self.mutex = threading.Lock()

    def tearDown(self): self.tmp.cleanup()

    def call(self, i, network):
        def boundary(request):
            with self.mutex: self.sends.append(i)
            return network(request)
        try:
            with httpx.Client(transport=httpx.MockTransport(boundary), follow_redirects=True) as client:
                req = client.build_request('POST', 'https://router.huggingface.co/v1/chat/completions', json=self.payloads[i])
                return self.guard.send(client, req, httpx.Client.send, follow_redirects=True).status_code
        except BudgetStop as exc: return str(exc)

    def response(self):
        return httpx.Response(200, json={'id':'offline', 'model':'z-ai/glm-5', 'choices':[{'finish_reason':'stop', 'message':{'role':'assistant','content':''}}], 'usage':{'prompt_tokens':10,'completion_tokens':20,'total_tokens':30,'cost':0.000074,'is_byok':False}})

    def test_eight_requests_overlap_and_all_reservations_precede_http(self):
        # A whole-request lock breaks the barrier; missing reservations break the snapshot.
        barrier = threading.Barrier(8)
        def network(request):
            barrier.wait(timeout=3)
            state = self.ledger.snapshot()
            self.assertEqual(state['attempts'], 9)
            self.assertLessEqual(state['actual_nusd'] + state['reserved_nusd'], CEILING)
            return self.response()
        with ThreadPoolExecutor(max_workers=8) as pool:
            outcomes = list(pool.map(lambda i:self.call(i, network), range(8)))
        self.assertEqual(outcomes, [200]*8)
        self.assertEqual(self.ledger.snapshot()['actual_nusd'], 33724400)
        self.assertEqual(self.ledger.snapshot()['reserved_nusd'], 0)
        self.assertEqual(len(list((self.root/'responses').glob('*.json'))), 8)
        self.assertEqual(len([json.loads(x) for x in (self.root/'http-attempts.jsonl').read_text().splitlines()]), 8)

    def test_budget_boundary_race_never_admits_more_than_two(self):
        with self.ledger.connect() as conn:
            conn.execute('UPDATE attempts SET charge=? WHERE id=1', (CEILING-2*CHARGE_BOUND,))
        release = threading.Event()
        def network(request):
            release.wait(timeout=3)
            return self.response()
        with ThreadPoolExecutor(max_workers=8) as pool:
            jobs = [pool.submit(self.call, i, network) for i in range(8)]
            time.sleep(.3)
            state = self.ledger.snapshot()
            release.set()
            outcomes = [j.result() for j in jobs]
        self.assertEqual(len(self.sends), 2)
        self.assertEqual(state['actual_nusd']+state['reserved_nusd'], CEILING)
        self.assertEqual(outcomes.count(200), 2)

    def test_ninth_request_cannot_exceed_eight_inflight(self):
        entered = threading.Barrier(9)
        release = threading.Event()
        def network(request):
            entered.wait(timeout=3)
            release.wait(timeout=3)
            return self.response()
        with ThreadPoolExecutor(max_workers=8) as pool:
            jobs = [pool.submit(self.call, i, network) for i in range(8)]
            entered.wait(timeout=3)
            self.assertNotEqual(self.call(8, lambda _:self.response()), 200)
            self.assertEqual(self.ledger.snapshot()['reserved_nusd'], 1831731200)
            release.set()
            self.assertEqual([j.result() for j in jobs], [200]*8)
        self.assertEqual(len(self.sends),8)

    def test_duplicate_id_race_sends_once_and_restart_does_not_rebill(self):
        def network(request):
            time.sleep(.1)
            return self.response()
        with ThreadPoolExecutor(max_workers=8) as pool:
            outcomes = list(pool.map(lambda _:self.call(0, network), range(8)))
        self.assertEqual(outcomes.count(200), 1)
        self.assertEqual(self.sends, [0])
        with self.assertRaises(BudgetStop): Ledger(self.root).reserve('id-0')

    def test_uncertain_parallel_call_drains_success_and_blocks_restart(self):
        barrier = threading.Barrier(2)
        def network(request):
            barrier.wait(timeout=3)
            if json.loads(request.content)['messages'][0]['content'] == '0':
                raise httpx.ReadTimeout('offline uncertainty')
            time.sleep(.05)
            return self.response()
        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(lambda i:self.call(i, network), range(2)))
        self.assertEqual(outcomes.count(200), 1)
        state = Ledger(self.root).snapshot()
        self.assertEqual(state['actual_nusd'], 33206400)
        self.assertEqual(state['reserved_nusd'], 228966400)
        with self.assertRaises(BudgetStop): Ledger(self.root).reserve('id-2')
        self.assertNotEqual(self.call(2, lambda _:self.response()), 200)
        self.assertEqual(sorted(self.sends), [0,1])

    def test_parallel_redirect_is_not_followed_and_keeps_liability(self):
        barrier = threading.Barrier(2)
        def network(request):
            barrier.wait(timeout=3)
            if json.loads(request.content)['messages'][0]['content'] == '0':
                return httpx.Response(307, headers={'location':'/redirected'})
            return self.response()
        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(lambda i:self.call(i, network), range(2)))
        self.assertEqual(outcomes.count(200), 1)
        self.assertEqual(len(self.sends), 2)
        self.assertEqual(Ledger(self.root).snapshot()['reserved_nusd'], 228966400)
