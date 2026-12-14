"""Block admission by motion budget, and the settlement audit.

A block admits transactions whose declared motion fits the register's
budget for the round. The audit compares actual op counts (legible in
the compiled circuit) against the declaration: under-declaration is a
settlement fault — the cheater paid for 2 shuttles and used 40.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List

from .pricing import DeclarationError, H2_1_LIKE, OPS, PriceProfile, _clean_ops, price_us


class BudgetExceeded(Exception):
    pass


@dataclass
class TxEnvelope:
    txid: str
    declared_ops: Dict[str, int]

    def __post_init__(self):
        self.declared_ops = _clean_ops(dict(self.declared_ops))

    def fee_us(self, profile: PriceProfile = H2_1_LIKE) -> float:
        return price_us(self.declared_ops, profile)


@dataclass
class SettlementFault:
    txid: str
    op: str
    declared: int
    actual: int
    underpayment_us: float


@dataclass
class MotionBlock:
    budget_us: float
    profile: PriceProfile = field(default_factory=lambda: H2_1_LIKE)
    txs: List[TxEnvelope] = field(default_factory=list)
    _used_us: float = 0.0

    def admit(self, tx: TxEnvelope) -> float:
        """Admit if declared motion fits the remaining budget. Returns
        the fee charged. Budgets are physics: the register can only
        spend the time it has."""
        fee = tx.fee_us(self.profile)
        if self._used_us + fee > self.budget_us:
            raise BudgetExceeded(
                f"tx {tx.txid} needs {fee:.0f}us, block has "
                f"{self.budget_us - self._used_us:.0f}us left"
            )
        self.txs.append(tx)
        self._used_us += fee
        return fee

    @property
    def used_us(self) -> float:
        return self._used_us

    @property
    def remaining_us(self) -> float:
        return self.budget_us - self._used_us

    def audit(self, actual_ops_by_txid: Dict[str, Dict[str, int]]) -> List[SettlementFault]:
        """Compare actual op counts against declarations. Under-declared
        ops are settlement faults priced at the profile's weights;
        over-declaration is the miner's loss, not a fault."""
        faults = []
        for tx in self.txs:
            actual = actual_ops_by_txid.get(tx.txid)
            if actual is None:
                continue
            actual = _clean_ops(dict(actual))
            for op in OPS:
                under = actual[op] - tx.declared_ops[op]
                if under > 0:
                    faults.append(
                        SettlementFault(
                            txid=tx.txid,
                            op=op,
                            declared=tx.declared_ops[op],
                            actual=actual[op],
                            underpayment_us=under * self.profile.weight_us(op),
                        )
                    )
        return faults
