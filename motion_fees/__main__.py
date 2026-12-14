import sys

from .budget import MotionBlock, TxEnvelope
from .pricing import H2_1_LIKE, price_us, readout_share


def demo() -> int:
    block = MotionBlock(budget_us=200_000.0, profile=H2_1_LIKE)
    txs = [
        TxEnvelope("light", {"1q": 4}),
        TxEnvelope("heavy", {"2q": 3, "shuttle": 6, "readout": 2}),
        TxEnvelope("overpay", {"1q": 10, "readout": 5}),
    ]
    for tx in txs:
        fee = block.admit(tx)
        print(f"admitted {tx.txid}: fee={fee:.0f}us (declared motion)")
    print(f"block used {block.used_us:.0f}us of {block.budget_us:.0f}us")

    actual = {
        "light": {"1q": 4},
        "heavy": {"2q": 3, "shuttle": 40, "readout": 2},
        "overpay": {"1q": 8, "readout": 5},
    }
    faults = block.audit(actual)
    for f in faults:
        print(
            f"SETTLEMENT FAULT: {f.txid} under-declared {f.op} "
            f"({f.declared} -> {f.actual}), underpaid {f.underpayment_us:.0f}us"
        )
    return 0 if faults else 1


if __name__ == "__main__":
    sys.exit(demo())
