"""Terma KTX 4 Blue BLE payload decoding.

Pure functions, no Home Assistant imports. Every rule here must match
docs/protocol/KTX4_BLE.md and be covered by a test: a capture fixture in
tests/fixtures/captures/ or, for `verified (app)` rules, an example from the BlueLine app source.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum, StrEnum

MODE_MASK = 0x7F  # the app ignores bit 7 of the mode byte; its meaning is unknown


class KtxMode(IntEnum):
    """Operating mode (characteristic b3, byte 0 & 0x7F). Names follow docs/protocol/APP_ANALYSIS.md."""

    OFF = 0
    TIMER_ROOM = 1  # timer, turns off when it ends
    TIMER_ELEMENT = 2
    TIMER_RETURN_ROOM = 3  # timer, returns to the previous mode when it ends (app: "dryer")
    TIMER_RETURN_ELEMENT = 4
    MANUAL_ROOM = 5  # BlueLine app: "custom"
    MANUAL_ELEMENT = 6
    SCHEDULE_ROOM = 7
    SCHEDULE_ELEMENT = 8
    ANTIFREEZE = 9
    ERROR_OVERHEAT = 16
    ERROR_THERMISTOR = 17
    ERROR_WORK_ON_DRY = 18
    ERROR_OPEN_CO = 19


ROOM_MODES = frozenset(
    {
        KtxMode.TIMER_ROOM,
        KtxMode.TIMER_RETURN_ROOM,
        KtxMode.MANUAL_ROOM,
        KtxMode.SCHEDULE_ROOM,
    }
)
ELEMENT_MODES = frozenset(
    {
        KtxMode.TIMER_ELEMENT,
        KtxMode.TIMER_RETURN_ELEMENT,
        KtxMode.MANUAL_ELEMENT,
        KtxMode.SCHEDULE_ELEMENT,
    }
)
TIMER_MODES = frozenset(
    {
        KtxMode.TIMER_ROOM,
        KtxMode.TIMER_ELEMENT,
        KtxMode.TIMER_RETURN_ROOM,
        KtxMode.TIMER_RETURN_ELEMENT,
    }
)
ERROR_MODES = frozenset(
    {
        KtxMode.ERROR_OVERHEAT,
        KtxMode.ERROR_THERMISTOR,
        KtxMode.ERROR_WORK_ON_DRY,
        KtxMode.ERROR_OPEN_CO,
    }
)


class KtxDeviceClass(StrEnum):
    """Device class from b8 byte 0; selects which UI the app shows."""

    FIRST = "first"
    SECOND = "second"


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
    """Decode b3 byte 0 with bit 7 masked (as the app). Unknown values return None."""
    if not data:
        raise ValueError("mode payload is empty")
    try:
        return KtxMode(data[0] & MODE_MASK)
    except ValueError:
        return None


def decode_mode_flag(data: bytes) -> bool:
    """Bit 7 of b3 byte 0. Meaning unknown (hypothesis: heating right now)."""
    if not data:
        raise ValueError("mode payload is empty")
    return bool(data[0] & ~MODE_MASK & 0xFF)


def decode_timer(data: bytes) -> int:
    """Decode b6: byte 0 = minutes until the timer ends."""
    if not data:
        raise ValueError("timer payload is empty")
    return data[0]


@dataclass(frozen=True)
class DeviceClock:
    """Heater clock from b5."""

    weekday: int  # 1 = Monday … 7 = Sunday
    hour: int
    minute: int


def decode_clock(data: bytes) -> DeviceClock:
    """Decode b5: [weekday 1=Mon..7=Sun, hour, minute]."""
    if len(data) < 3:
        raise ValueError(f"clock payload too short: {data.hex(' ')!r}")
    weekday, hour, minute = data[0], data[1], data[2]
    if not (1 <= weekday <= 7 and hour <= 23 and minute <= 59):
        raise ValueError(f"clock payload out of range: {data.hex(' ')!r}")
    return DeviceClock(weekday=weekday, hour=hour, minute=minute)


def decode_device_class(data: bytes) -> KtxDeviceClass:
    """Decode b8 byte 0: low nibble 0xF → second device class, otherwise first."""
    if not data:
        raise ValueError("diagnostic payload is empty")
    return KtxDeviceClass.SECOND if data[0] & 0x0F == 0x0F else KtxDeviceClass.FIRST


def decode_heating_seconds(data: bytes) -> int:
    """Decode b4 bytes 0-3: seconds of heating since the last reset (uint32 BE, 300 s steps).

    Bytes 4-7 hold a second, still unknown counter and are ignored (captures 010, 011).
    """
    if len(data) < 4:
        raise ValueError(f"heating counter payload too short: {data.hex(' ')!r}")
    return int.from_bytes(data[0:4], "big")
