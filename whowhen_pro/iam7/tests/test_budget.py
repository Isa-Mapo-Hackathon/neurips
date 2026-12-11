"""Durability and ceiling checks use temporary SQLite files and no network."""
import sys
import tempfile
import unittest
import fcntl
from unittest.mock import patch
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'execution'))
from budget import Ledger, BudgetStop, CHARGE_BOUND, CEILING, durable_write, suspend_admission


class BudgetTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.ledger = Ledger(self.root, bootstrap=True)

    def tearDown(self):
        self.tmp.cleanup()

    def test_includes_original_charge(self):
        self.assertEqual(self.ledger.snapshot()['actual_nusd'], 33132400)

    def test_interrupted_attempt_stays_reserved_after_restart_and_blocks_retry(self):
        self.ledger.reserve('new-id')
        reopened = Ledger(self.root)
        self.assertEqual(reopened.snapshot()['reserved_nusd'], 228966400)
        with self.assertRaises(BudgetStop): reopened.reserve('new-id')
        with self.assertRaises(BudgetStop): reopened.reserve('other-id')

    def test_settled_success_cannot_be_rebilled(self):
        ticket = self.ledger.reserve('new-id')
        self.ledger.settle(ticket, 1000000, {'status': 200})
        self.assertEqual(self.ledger.snapshot()['actual_nusd'], 34132400)
        self.assertEqual(self.ledger.snapshot()['reserved_nusd'], 0)
        with self.assertRaises(BudgetStop): Ledger(self.root).reserve('new-id')

    def test_fails_before_unaffordable_request(self):
        # Simulate already accrued authorized charges using the real transaction store.
        with self.ledger.connect() as conn:
            conn.execute('UPDATE attempts SET charge=? WHERE id=1', (CEILING - CHARGE_BOUND + 1,))
        with self.assertRaises(BudgetStop): self.ledger.reserve('new-id')
        self.assertEqual(self.ledger.snapshot()['attempts'], 1)

    def test_exact_ceiling_reservation_is_allowed(self):
        with self.ledger.connect() as conn:
            conn.execute('UPDATE attempts SET charge=? WHERE id=1', (CEILING - CHARGE_BOUND,))
        self.ledger.reserve('new-id')
        state = self.ledger.snapshot()
        self.assertEqual(state['actual_nusd'] + state['reserved_nusd'], CEILING)

    def test_over_bound_settlement_remains_uncertain(self):
        ticket = self.ledger.reserve('new-id')
        with self.assertRaises(BudgetStop): self.ledger.settle(ticket, CHARGE_BOUND + 1, {})
        self.assertEqual(Ledger(self.root).snapshot()['reserved_nusd'], CHARGE_BOUND)

    def test_deleted_ledger_cannot_reset_budget(self):
        self.ledger.reserve('new-id')
        (self.root / 'budget.sqlite3').unlink()
        with self.assertRaises(BudgetStop): Ledger(self.root, bootstrap=True)

    def test_external_pause_holds_admission_lock_through_durable_marker_write(self):
        def checked_write(path, content):
            with (self.root/'admission.lock').open('a') as other:
                with self.assertRaises(BlockingIOError):
                    fcntl.flock(other,fcntl.LOCK_EX|fcntl.LOCK_NB)
            durable_write(path,content)
        with patch('budget.durable_write',side_effect=checked_write):
            suspend_admission(self.root,'Home hold')
        self.assertEqual((self.root/'PAID_INFERENCE_SUSPENDED').read_text(),'Home hold\n')


if __name__ == '__main__': unittest.main()
