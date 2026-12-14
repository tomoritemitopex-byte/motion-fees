"""Property tests: fees are durations, readouts dominate, budgets are
physics, and the audit catches motion cheats."""
from __future__ import annotations

import unittest

from motion_fees.budget import BudgetExceeded, MotionBlock, SettlementFault, TxEnvelope
from motion_fees.pricing import (
    DeclarationError,
    H2_1_LIKE,
    PriceProfile,
    price_us,
    readout_share,
)


class TestPricing(unittest.TestCase):
    def test_price_is_linear_in_ops(self):
        base = price_us({"1q": 1, "2q": 1, "shuttle": 1, "readout": 1})
        double = price_us({"1q": 2, "2q": 2, "shuttle": 2, "readout": 2})
        self.assertAlmostEqual(double, base * 2, places=6)

    def test_fees_are_time_from_the_profile(self):
        expected = 4 * 50.0 + 3 * 100.0 + 2 * 50.0 + 1 * 10_000.0
        self.assertAlmostEqual(
            price_us({"1q": 4, "shuttle": 3, "2q": 2, "readout": 1}), expected, places=6
        )

    def test_readout_dominates_deep_circuits(self):
        """A fair-price circuit with real readouts is readout-bound —
        the fee market inherits the clock's physics."""
        deep = {"1q": 10, "2q": 5, "shuttle": 10, "readout": 4}
        self.assertGreater(readout_share(deep), 0.85)

    def test_deeper_circuits_cost_more(self):
        shallow = price_us({"2q": 1, "shuttle": 2})
        deep = price_us({"2q": 5, "shuttle": 10})
        self.assertGreater(deep, shallow)

    def test_duck_typed_profile(self):
        class QccdProfile:
            gate_time_us = 40.0
            shuttle_time_us = 90.0
            readout_time_ms = 8.0

        profile = PriceProfile.from_profile(QccdProfile())
        expected = 1 * 40.0 + 1 * 90.0 + 1 * 8000.0
        self.assertAlmostEqual(
            price_us({"1q": 1, "shuttle": 1, "readout": 1}, profile),
            expected,
            places=6,
        )

    def test_invalid_declarations_rejected(self):
        with self.assertRaises(DeclarationError):
            price_us({"1q": -1})
        with self.assertRaises(DeclarationError):
            price_us({"gas": 5})
        with self.assertRaises(DeclarationError):
            price_us({"2q": 1.5})


class TestBudgetAdmission(unittest.TestCase):
    def test_admission_charges_declared_motion(self):
        block = MotionBlock(budget_us=50_000.0)
        fee = block.admit(TxEnvelope("a", {"readout": 2}))
        self.assertAlmostEqual(fee, 20_000.0, places=6)
        self.assertAlmostEqual(block.remaining_us, 30_000.0, places=6)

    def test_over_budget_rejected_block_unharmed(self):
        block = MotionBlock(budget_us=25_000.0)
        block.admit(TxEnvelope("a", {"readout": 2}))
        with self.assertRaises(BudgetExceeded):
            block.admit(TxEnvelope("b", {"readout": 2}))
        self.assertEqual(len(block.txs), 1)

    def test_zero_motion_tx_is_free_and_admitted(self):
        block = MotionBlock(budget_us=1.0)
        fee = block.admit(TxEnvelope("free", {}))
        self.assertEqual(fee, 0.0)

    def test_budget_is_a_hard_physics_limit(self):
        """The register cannot spend time it does not have — even a
        fee-priority queue cannot conjure readout zones."""
        block = MotionBlock(budget_us=1.0)
        with self.assertRaises(BudgetExceeded):
            block.admit(TxEnvelope("heavy", {"readout": 1}))


class TestSettlementAudit(unittest.TestCase):
    def _block_with(self, declared):
        block = MotionBlock(budget_us=1_000_000.0)
        block.admit(TxEnvelope("tx", declared))
        return block

    def test_honest_declaration_audits_clean(self):
        block = self._block_with({"2q": 2, "shuttle": 4})
        faults = block.audit({"tx": {"2q": 2, "shuttle": 4}})
        self.assertEqual(faults, [])

    def test_under_declared_motion_is_a_fault(self):
        block = self._block_with({"shuttle": 4})
        faults = block.audit({"tx": {"shuttle": 40}})
        self.assertEqual(len(faults), 1)
        fault = faults[0]
        self.assertEqual(fault.op, "shuttle")
        self.assertEqual(fault.declared, 4)
        self.assertEqual(fault.actual, 40)
        self.assertAlmostEqual(fault.underpayment_us, 36 * 100.0, places=6)

    def test_over_declaration_is_miners_loss_not_fault(self):
        block = self._block_with({"shuttle": 40})
        faults = block.audit({"tx": {"shuttle": 4}})
        self.assertEqual(faults, [])

    def test_faults_priced_per_op(self):
        block = self._block_with({"readout": 1, "1q": 1})
        faults = block.audit({"tx": {"readout": 3, "1q": 1}})
        self.assertEqual(len(faults), 1)
        self.assertAlmostEqual(faults[0].underpayment_us, 2 * 10_000.0, places=6)


if __name__ == "__main__":
    unittest.main()
