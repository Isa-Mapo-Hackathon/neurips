"""Offline-only archived-response reconciliation under the evaluator lock."""
import argparse
import fcntl
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / 'execution'))
from budget import Ledger, durable_write
from continue_run import progress
from launch import EVIDENCE
from prepare import prepare
from retention import validate_records


def reconcile(root, recover):
    if not (root / 'PAID_INFERENCE_SUSPENDED').exists():
        raise SystemExit('Offline recovery requires the paid-inference suspension marker')
    with (root / 'evaluator.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        prepare(Path(__file__).resolve().parents[2] / 'whowhen-pro', root)
        original_files = {str(p.relative_to(root)): p.read_bytes() for p in (root / 'results').glob('*/*.jsonl')}
        http_before = (root / 'http-attempts.jsonl').read_bytes()
        ledger = Ledger(root)
        before = ledger.snapshot()
        records, recovered = validate_records(root, ledger, recover_missing=recover)
        after = ledger.snapshot()
        assert before['actual_nusd'] == after['actual_nusd'] and before['attempts'] == after['attempts']
        assert (root / 'http-attempts.jsonl').read_bytes() == http_before
        for name, data in original_files.items():
            assert (root / name).read_bytes().startswith(data), 'Existing results were changed'
        report = {'mode': 'offline_archived_response_recovery', 'provider_requests': 0,
                  'recovered_ids': recovered, 'validated_saved_count': len(records),
                  'actual_spend_usd': after['actual_nusd'] / 1e9,
                  'outstanding_liability_usd': after['reserved_nusd'] / 1e9,
                  'existing_saved_bytes_preserved': True,
                  'http_attempt_log_sha256_before_and_after': hashlib.sha256(http_before).hexdigest(),
                  'record_digests': ledger.record_digests(),
                  'recovered_duration_note': 'Interrupted result duration is unavailable and recorded as null; timestamp uses archived request audit time'}
        (EVIDENCE / 'reconciliation.json').write_text(json.dumps(report, indent=2) + '\n')
        ids = (EVIDENCE / 'ordered_ids.txt').read_text().splitlines()
        progress(root, ledger, records, ids, 'paused_pending_doug_rereview', 'Home suspended further paid inference')
        print(json.dumps({k: v for k, v in report.items() if k != 'record_digests'}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-root', type=Path, required=True)
    parser.add_argument('--recover-missing', action='store_true')
    args = parser.parse_args()
    reconcile(args.run_root, args.recover_missing)
