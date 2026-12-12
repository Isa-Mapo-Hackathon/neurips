"""Offline regression: no provider boundary with a missing store or CLI override."""
import os
import json
import hashlib
import sys
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

LAUNCH = Path(__file__).resolve().parents[1] / 'execution/launch.py'


sys.path.insert(0, str(LAUNCH.parent))
import launch


class LauncherRegression(unittest.TestCase):
    def invoke(self, root, args):
        with patch.dict(os.environ, {'IAM7_RUN_ROOT': str(root), 'IAM7_OWNER_CONTINUATION_APPROVED': '1'}), \
             patch('sys.argv', [str(LAUNCH), *args]), \
             patch('huggingface_hub.get_token', side_effect=AssertionError('credential boundary reached')), \
             patch('os.execv', side_effect=AssertionError('execution boundary reached')):
            runpy.run_path(str(LAUNCH), run_name='__main__')

    def test_missing_retained_store_stops_before_credentials(self):
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaises(SystemExit):
                self.invoke(Path(root), [])

    def test_overrides_stop_before_credentials(self):
        for args in [['--no-resume'], ['--out', '/tmp/other'], ['--data-root', '/tmp/other'],
                     ['--out=/tmp/other'], ['--model', 'other'], ['--temperature', '1']]:
            with self.subTest(args=args), tempfile.TemporaryDirectory() as root:
                with self.assertRaises(SystemExit):
                    self.invoke(Path(root), args)

    def test_retained_http_success_scored_wrong_is_accepted(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            record = {'trace_id': 'gpqa_debate_0067', 'error': None, 'score': {'step': False}}
            raw = (json.dumps(record) + '\n').encode()
            store = root / 'results' / launch.MODEL_DIR / 'gpqa.jsonl'
            store.parent.mkdir(parents=True)
            store.write_bytes(raw)
            (root / 'publication.json').write_text(json.dumps({'raw_result_sha256': hashlib.sha256(raw).hexdigest()}))
            with patch.object(launch, 'EVIDENCE', root):
                self.assertIs(launch.validate_store(root, [])['score']['step'], False)
                store.write_text(json.dumps({'trace_id': 'another-id'}) + '\n')
                with self.assertRaises(SystemExit): launch.validate_store(root, [])
                store.write_bytes(raw + raw)
                with self.assertRaises(SystemExit): launch.validate_store(root, [])
                store.write_bytes(raw.replace(b'false', b'true'))
                with self.assertRaises(SystemExit): launch.validate_store(root, [])


if __name__ == '__main__':
    unittest.main()
