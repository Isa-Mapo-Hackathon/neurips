"""Exercise the real evaluator and resume path with offline provider responses."""
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch
import httpx
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'execution'))
from budget import Ledger, BudgetStop
from continue_run import run
from launch import EVIDENCE, MODEL_DIR
from retention import validate_records

class ParallelRunTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        row = json.loads((EVIDENCE/'first-trace.json').read_text())
        row['raw_output'] = ''
        row['prediction']['reason'] = None
        row['prediction'] = {k:row['prediction'][k] for k in ['agent_name','step_coord','error_mode','reason','parse_warnings']}
        keys = ['protocol','model','trace_id','framework','benchmark','modality','error_mode','trace_path','ground_truth','timestamp','raw_output','prediction','score','usage','duration_s','error']
        self.original = (json.dumps({k:row[k] for k in keys}, ensure_ascii=False)+'\n').encode()
        path = self.root/'results'/MODEL_DIR/'gpqa.jsonl'
        path.parent.mkdir(parents=True)
        path.write_bytes(self.original)
        first = json.loads((EVIDENCE/'http-attempts.jsonl').read_text().splitlines()[0])
        (self.root/'http-attempts.jsonl').write_text(json.dumps(first)+'\n')
        self.seen = []
        self.mutex = threading.Lock()
        self.barrier = threading.Barrier(2)
        self.fail_id = None
        self.drain = False

    def tearDown(self): self.tmp.cleanup()

    def invoke(self, limit):
        catalogue = {'data':[json.loads((EVIDENCE/'provider-discovery.json').read_text())['router']]}
        def fake_send(client, request, *args, **kwargs):
            digest = hashlib.sha256(json.dumps(json.loads(request.content)['messages'], sort_keys=True).encode()).hexdigest()
            tid = json.loads((self.root/'prompt-map.json').read_text())[digest]
            with self.mutex:
                self.seen.append(tid)
                ordinal = len(self.seen)
            if ordinal <= 2: self.barrier.wait(timeout=5)
            if self.drain: (self.root/'PAID_INFERENCE_SUSPENDED').write_text('offline drain')
            if tid == self.fail_id: raise httpx.ReadTimeout('offline uncertainty')
            return httpx.Response(200, request=request, json={
                'id':tid, 'object':'chat.completion','created':1,'model':'z-ai/glm-5',
                'choices':[{'index':0,'finish_reason':'stop','message':{'role':'assistant','content':''}}],
                'usage':{'prompt_tokens':10,'completion_tokens':20,'total_tokens':30,'cost':0.000074,'is_byok':False}})
        with patch.dict(os.environ, {'IAM7_STOP_AFTER':str(limit)}), \
             patch('huggingface_hub.get_token', return_value='offline-test-key'), \
             patch('urllib.request.urlopen', return_value=io.BytesIO(json.dumps(catalogue).encode())), \
             patch('httpx.Client.send', new=fake_send), contextlib.redirect_stdout(io.StringIO()):
            run(self.root)

    def test_parallel_results_persist_once_and_resume_skips_all_saved_ids(self):
        self.invoke(4)
        ids = (EVIDENCE/'ordered_ids.txt').read_text().splitlines()
        self.assertEqual(set(self.seen), set(ids[1:5]))
        self.assertEqual(len(self.seen),4)
        ledger = Ledger(self.root)
        records, _ = validate_records(self.root, ledger)
        self.assertEqual(set(records), set(ids[:5]))
        self.assertEqual(ledger.snapshot()['actual_nusd'],33428400)
        self.assertEqual(ledger.snapshot()['reserved_nusd'],0)
        self.invoke(1)
        self.assertEqual(self.seen[-1],ids[5])
        self.assertEqual(len(set(self.seen)),5)
        # Simulate a crash after two HTTP settlements but before their saved records.
        for path in (self.root/'results'/MODEL_DIR).glob('*.jsonl'):
            path.write_text(''.join(line+'\n' for line in path.read_text().splitlines() if json.loads(line)['trace_id'] not in ids[3:5]))
        with ledger.connect() as conn:
            conn.executemany('DELETE FROM records WHERE trace_id=?',[(i,) for i in ids[3:5]])
        with patch('urllib.request.urlopen',side_effect=AssertionError('reached provider')), contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(SystemExit): run(self.root)
        with patch('httpx.Client.send',side_effect=AssertionError('paid recovery')):
            records,recovered=validate_records(self.root,ledger,recover_missing=True)
        self.assertEqual(set(recovered),set(ids[3:5]))
        self.assertEqual(set(records),set(ids[:6]))
        self.assertEqual(ledger.snapshot()['attempts'],6)

    def test_uncertain_batch_still_saves_success_and_does_not_admit_next_batch(self):
        ids = (EVIDENCE/'ordered_ids.txt').read_text().splitlines()
        self.fail_id=ids[1]
        with self.assertRaises(SystemExit): self.invoke(4)
        self.assertEqual(set(self.seen),set(ids[1:3]))
        saved=[json.loads(line)['trace_id'] for p in (self.root/'results'/MODEL_DIR).glob('*.jsonl') for line in p.read_text().splitlines()]
        self.assertEqual(set(saved),{ids[0],ids[2]})
        state=Ledger(self.root).snapshot()
        self.assertEqual(state['actual_nusd'],33206400)
        self.assertEqual(state['reserved_nusd'],228966400)
        with patch('urllib.request.urlopen',side_effect=AssertionError('reached provider')),contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(SystemExit):run(self.root)

    def test_drain_saves_inflight_batch_without_admitting_next_batch(self):
        self.drain=True
        self.invoke(4)
        self.assertEqual(len(self.seen),2)
        records,_=validate_records(self.root,Ledger(self.root))
        self.assertEqual(len(records),3)
        self.assertEqual(json.loads((self.root/'progress.json').read_text())['status'],'drained')

    def test_ramp_records_observed_overlap_and_selects_measured_throughput(self):
        self.invoke(49)
        windows=[json.loads(x) for x in (self.root/'concurrency-windows.jsonl').read_text().splitlines()]
        self.assertEqual({w['configured_concurrency'] for w in windows},{2,4,8})
        self.assertTrue(all(w['observed_max_inflight']<=w['configured_concurrency'] for w in windows))
        self.assertEqual(windows[0]['observed_max_inflight'],2)
        selection=json.loads((self.root/'concurrency-selection.json').read_text())
        self.assertTrue(selection['ramp_complete'])
        rates=selection['saved_per_minute_by_width']
        self.assertEqual(selection['next_width'],int(max(rates,key=rates.get)))
        self.assertEqual(len(self.seen),len(set(self.seen)))
