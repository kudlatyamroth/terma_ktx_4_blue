"""Decoder tests: capture fixtures (docs/protocol/captures/) and app-source examples."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from custom_components.terma_moa_blue.protocol import (
    ELEMENT_MODES,
    ERROR_MODES,
    ROOM_MODES,
    TIMER_MODES,
    DeviceClock,
    KtxDeviceClass,
    KtxMode,
    TemperaturePair,
    decode_clock,
    decode_device_class,
    decode_heating_seconds,
    decode_mode,
    decode_mode_flag,
    decode_temperature_pair,
    decode_timer,
)

FIXTURES = sorted((Path(__file__).parent / "fixtures" / "captures").glob("*.json"))


def _load(path: Path) -> dict:
    return json.loads(path.read_text())["reads"]


@pytest.mark.parametrize("path", FIXTURES, ids=lambda p: p.stem)
@pytest.mark.parametrize("char", ["room", "element"])
def test_temperature_pair_matches_capture(path: Path, char: str) -> None:
    read = _load(path)[char]
    decoded = decode_temperature_pair(bytes.fromhex(read["hex"]))
    assert decoded == TemperaturePair(current=read["current"], target=read["target"])


@pytest.mark.parametrize("path", FIXTURES, ids=lambda p: p.stem)
def test_mode_matches_capture(path: Path) -> None:
    read = _load(path)["mode"]
    assert decode_mode(bytes.fromhex(read["hex"])) is KtxMode[read["mode"]]


def test_fixtures_present() -> None:
    assert len(FIXTURES) >= 4


def test_temperature_pair_too_short() -> None:
    with pytest.raises(ValueError, match="too short"):
        decode_temperature_pair(bytes.fromhex("00ed00"))


def test_mode_unknown_value_is_none() -> None:
    assert decode_mode(bytes([0x21, 0, 0, 0])) is None


def test_mode_ignores_trailing_bytes() -> None:
    assert decode_mode(bytes([0x07, 0, 0, 0])) is KtxMode.SCHEDULE_ROOM


def test_mode_empty_payload() -> None:
    with pytest.raises(ValueError, match="empty"):
        decode_mode(b"")


# Rules below are `verified (app)`: examples follow docs/protocol/APP_ANALYSIS.md.


@pytest.mark.parametrize(
    ("raw", "mode"),
    [
        (0, KtxMode.OFF),
        (1, KtxMode.TIMER_ROOM),
        (2, KtxMode.TIMER_ELEMENT),
        (3, KtxMode.TIMER_RETURN_ROOM),
        (4, KtxMode.TIMER_RETURN_ELEMENT),
        (9, KtxMode.ANTIFREEZE),
        (16, KtxMode.ERROR_OVERHEAT),
        (17, KtxMode.ERROR_THERMISTOR),
        (18, KtxMode.ERROR_WORK_ON_DRY),
        (19, KtxMode.ERROR_OPEN_CO),
    ],
)
def test_mode_app_table(raw: int, mode: KtxMode) -> None:
    assert decode_mode(bytes([raw])) is mode


@pytest.mark.parametrize("raw", [10, 15, 20, 0x7F])
def test_mode_gaps_are_unknown(raw: int) -> None:
    assert decode_mode(bytes([raw])) is None


def test_mode_masks_bit_7() -> None:
    assert decode_mode(bytes([0x85])) is KtxMode.MANUAL_ROOM
    assert decode_mode_flag(bytes([0x85])) is True
    assert decode_mode_flag(bytes([0x05])) is False


def test_mode_flag_empty_payload() -> None:
    with pytest.raises(ValueError, match="empty"):
        decode_mode_flag(b"")


def test_room_and_element_modes_are_disjoint_and_cover_timers() -> None:
    assert not ROOM_MODES & ELEMENT_MODES
    assert TIMER_MODES <= ROOM_MODES | ELEMENT_MODES
    assert not ERROR_MODES & (ROOM_MODES | ELEMENT_MODES)


@pytest.mark.parametrize(("hex_", "minutes"), [("1e00", 30), ("f0", 240), ("00", 0)])
def test_timer_minutes_from_byte_0(hex_: str, minutes: int) -> None:
    assert decode_timer(bytes.fromhex(hex_)) == minutes


def test_timer_empty_payload() -> None:
    with pytest.raises(ValueError, match="empty"):
        decode_timer(b"")


def test_clock() -> None:
    assert decode_clock(bytes([1, 22, 48])) == DeviceClock(weekday=1, hour=22, minute=48)
    assert decode_clock(bytes([7, 0, 0, 0xFF])) == DeviceClock(weekday=7, hour=0, minute=0)


@pytest.mark.parametrize("hex_", ["0116", "001630", "081630", "011830", "01163c"])
def test_clock_invalid(hex_: str) -> None:
    with pytest.raises(ValueError, match="clock payload"):
        decode_clock(bytes.fromhex(hex_))


@pytest.mark.parametrize(
    ("hex_", "device_class"),
    [
        ("0f", KtxDeviceClass.SECOND),
        ("ff00", KtxDeviceClass.SECOND),
        ("00", KtxDeviceClass.FIRST),
        ("0e", KtxDeviceClass.FIRST),
        ("f0", KtxDeviceClass.FIRST),
    ],
)
def test_device_class(hex_: str, device_class: KtxDeviceClass) -> None:
    assert decode_device_class(bytes.fromhex(hex_)) is device_class


def test_device_class_empty_payload() -> None:
    with pytest.raises(ValueError, match="empty"):
        decode_device_class(b"")


# b4 heating counter: bytes 0-3 = uint32 BE seconds, verified by captures 010 and 011.


@pytest.mark.parametrize(
    ("hex_", "seconds"),
    [
        ("0000c94c0000b4b0", 51532),  # 010, first poll
        ("0000cba40000b4b0", 52132),  # 010, +300 per ~5 min of continuous heating
        ("0000d2ac0000b4b0", 53932),  # 011, last poll
        ("00000000", 0),  # after a reset (the app writes 4 zero bytes)
    ],
)
def test_heating_seconds(hex_: str, seconds: int) -> None:
    assert decode_heating_seconds(bytes.fromhex(hex_)) == seconds


def test_heating_seconds_too_short() -> None:
    with pytest.raises(ValueError, match="too short"):
        decode_heating_seconds(bytes.fromhex("0000c9"))
