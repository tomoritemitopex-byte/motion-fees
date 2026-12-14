"""Motion pricing: a fee is a duration on the device.

Op-count keys are the QCCD zone operations; weights come from a device
profile's timings. Any object with the same attribute names slots in
(qbeacon's DeviceProfile fits unchanged).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict


OPS = ("1q", "2q", "shuttle", "readout")


class PriceProfile:
    """Weights per zone operation, in microseconds. Duck-typed to
    qbeacon.qccd.DeviceProfile: gate_time_us, shuttle_time_us,
    readout_time_ms."""

    def __init__(self, gate_time_us: float, shuttle_time_us: float, readout_time_ms: float):
        if gate_time_us <= 0 or shuttle_time_us <= 0 or readout_time_ms <= 0:
            raise ValueError("zone timings must be positive")
        self.gate_time_us = gate_time_us
        self.shuttle_time_us = shuttle_time_us
        self.readout_time_ms = readout_time_ms

    @classmethod
    def from_profile(cls, profile) -> "PriceProfile":
        return cls(profile.gate_time_us, profile.shuttle_time_us, profile.readout_time_ms)

    def weight_us(self, op: str) -> float:
        if op == "1q":
            return self.gate_time_us
        if op == "2q":
            return self.gate_time_us
        if op == "shuttle":
            return self.shuttle_time_us
        if op == "readout":
            return self.readout_time_ms * 1000.0
        raise ValueError(f"unknown op {op!r}")


H2_1_LIKE = PriceProfile(gate_time_us=50.0, shuttle_time_us=100.0, readout_time_ms=10.0)


class DeclarationError(Exception):
    pass


def _clean_ops(op_counts: Dict[str, int]) -> Dict[str, int]:
    cleaned = {}
    for op in OPS:
        n = op_counts.get(op, 0)
        if not isinstance(n, int) or n < 0:
            raise DeclarationError(f"op {op!r} count must be a non-negative integer")
        cleaned[op] = n
    for op in op_counts:
        if op not in OPS:
            raise DeclarationError(f"unknown op {op!r}; valid: {OPS}")
    return cleaned


def price_us(op_counts: Dict[str, int], profile: PriceProfile = H2_1_LIKE) -> float:
    """The fee: declared motion valued at device time. Fees ARE time."""
    cleaned = _clean_ops(op_counts)
    return sum(cleaned[op] * profile.weight_us(op) for op in OPS)


def readout_share(op_counts: Dict[str, int], profile: PriceProfile = H2_1_LIKE) -> float:
    total = price_us(op_counts, profile)
    if total <= 0:
        return 0.0
    return op_counts.get("readout", 0) * profile.weight_us("readout") / total
