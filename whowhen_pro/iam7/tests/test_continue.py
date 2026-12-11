"""Run the real serial coordinator with a fake HTTP boundary and frozen inputs."""
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import httpx
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'execution'))
from budget import Ledger
from continue_run import run
from launch import EVIDENCE, MODEL_DIR, validate_store


class ContinuationTests(unittest.TestCase):
    @unittest.skipUnless((EVIDENCE.parents[2] / 'whowhen-pro/data/text.jsonl').exists(), 'download hash-pinned release first')
    def test_retained_miss_is_skipped_and_new_response_is_reserved_before_send(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            row = json.loads((EVIDENCE / 'first-trace.json').read_text())
            row['raw_output'] = ''
            row['prediction']['reason'] = None
            row['prediction'] = {k: row['prediction'][k] for k in ['agent_name','step_coord','error_mode','reason','parse_warnings']}
            keys = ['protocol','model','trace_id','framework','benchmark','modality','error_mode','trace_path','ground_truth','timestamp','raw_output','prediction','score','usage','duration_s','error']
            raw = (json.dumps({k: row[k] for k in keys}, ensure_ascii=False) + '\n').encode()
            self.assertEqual(hashlib.sha256(raw).hexdigest(), json.loads((EVIDENCE / 'publication.json').read_text())['raw_result_sha256'])
            path = root / 'results' / MODEL_DIR / 'gpqa.jsonl'
            path.parent.mkdir(parents=True)
            path.write_bytes(raw)
            # This historical file remains the single original request at this revision.
            first_attempt = json.loads((EVIDENCE / 'http-attempts.jsonl').read_text().splitlines()[0])
            (root / 'http-attempts.jsonl').write_text(json.dumps(first_attempt) + '\n')
            validate_store(root, [])
            catalogue = {'data': [json.loads((EVIDENCE / 'provider-discovery.json').read_text())['router']]}
            seen = []
            def fake_send(client, request, *args, **kwargs):
                state = Ledger(root).snapshot()
                self.assertEqual(state['reserved_nusd'], 228966400)
                seen.append(state['entries'][-1]['trace_id'])
                return httpx.Response(200, request=request, json={
                    'id': 'offline-test', 'object': 'chat.completion', 'created': 1,
                    'model': 'z-ai/glm-5', 'choices': [{'index': 0, 'finish_reason': 'stop', 'message': {'role': 'assistant','content': ''}}],
                    'usage': {'prompt_tokens': 10, 'completion_tokens': 20, 'total_tokens': 30, 'cost': 0.000074, 'is_byok': False}})
            with patch.dict(os.environ, {'IAM7_STOP_AFTER': '1'}), \
                 patch('huggingface_hub.get_token', return_value='offline-test-key'), \
                 patch('urllib.request.urlopen', return_value=io.BytesIO(json.dumps(catalogue).encode())), \
                 patch('httpx.Client.send', new=fake_send), \
                 contextlib.redirect_stdout(io.StringIO()):
                run(root)
            ids = (EVIDENCE / 'ordered_ids.txt').read_text().splitlines()
            self.assertEqual(seen, [ids[1]])
            self.assertEqual(path.read_bytes(), raw)
            state = Ledger(root).snapshot()
            self.assertEqual(state['actual_nusd'], 33206400)
            self.assertEqual(state['reserved_nusd'], 0)
            self.assertEqual(json.loads((root / 'progress.json').read_text())['completed_count'], 2)


if __name__ == '__main__': unittest.main()
