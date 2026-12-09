"""Terma KTX 4 Blue BLE payload decoding.

Pure functions, no Home Assistant imports. Every rule here must match
docs/protocol/KTX4_BLE.md and be covered by a capture fixture in tests/fixtures/captures/.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum


class KtxMode(IntEnum):
    """Operating mode byte (characteristic b3, byte 0)."""

    OFF = 0
    MANUAL_ROOM = 5  # BlueLine app: "custom"
    MANUAL_ELEMENT = 6
    SCHEDULE_ROOM = 7
    SCHEDULE_ELEMENT = 8


ROOM_MODES = frozenset({KtxMode.MANUAL_ROOM, KtxMode.SCHEDULE_ROOM})
ELEMENT_MODES = frozenset({KtxMode.MANUAL_ELEMENT, KtxMode.SCHEDULE_ELEMENT})


@dataclass(frozen=True)
class TemperaturePair:
    """Current and target temperature in °C from one temperature characteristic."""

    current: float
    target: float


def _uint16_be_tenths(data: bytes, offset: int) -> float:
    return int.from_bytes(data[offset : offset + 2], "big") / 10


def decode_temperature_pair(data: bytes) -> TemperaturePair:
    """Decode b1 (room) or b2 (element): [cur_hi, cur_lo, tgt_hi, tgt_lo], uint16 BE / 10."""
    if len(data) < 4:
        raise ValueError(f"temperature payload too short: {data.hex(' ')!r}")
    return TemperaturePair(current=_uint16_be_tenths(data, 0), target=_uint16_be_tenths(data, 2))


def decode_mode(data: bytes) -> KtxMode | None:
    """Decode b3 byte 0. Unknown values return None (raw bytes stay visible in diagnostics)."""
    if not data:
        raise ValueError("mode payload is empty")
    try:
        return KtxMode(data[0])
    except ValueError:
        return None
