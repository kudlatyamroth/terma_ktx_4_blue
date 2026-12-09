"""Device state handling: decoding of raw reads and blocked writes (no BLE involved)."""

from __future__ import annotations

import asyncio

import pytest
from bleak.backends.device import BLEDevice
from homeassistant.exceptions import HomeAssistantError

from custom_components.terma_moa_blue.api import TermaMoaBlueDevice
from custom_components.terma_moa_blue.protocol import KtxMode


def _device() -> TermaMoaBlueDevice:
    return TermaMoaBlueDevice(BLEDevice("AA:BB:CC:DD:EE:FF", "KTX4 Blue TERMA", None))


def test_decode_capture_003() -> None:
    device = _device()
    device._decode(bytes.fromhex("00ef012c"), bytes.fromhex("0213012c"), bytes.fromhex("05"))
    assert device.current_room_temp == 23.9
    assert device.target_room_temp == 30.0
    assert device.current_element_temp == 53.1
    assert device.target_element_temp == 30.0
    assert device.mode is KtxMode.MANUAL_ROOM


def test_malformed_payload_keeps_previous_values() -> None:
    device = _device()
    device._decode(bytes.fromhex("00ef012c"), bytes.fromhex("0213012c"), bytes.fromhex("05"))
    device._decode(bytes.fromhex("00"), bytes.fromhex("020b00f0"), b"")
    assert device.current_room_temp == 23.9  # kept
    assert device.current_element_temp == 52.3  # updated
    assert device.mode is KtxMode.MANUAL_ROOM  # kept


def test_unknown_mode_is_none() -> None:
    device = _device()
    device._decode(bytes.fromhex("00ef012c"), bytes.fromhex("0213012c"), bytes([0x21, 0, 0, 0]))
    assert device.mode is None


@pytest.mark.parametrize(
    "call",
    [
        lambda d: d.set_room_temperature(22.0),
        lambda d: d.set_element_temperature(50.0),
        lambda d: d.turn_on(),
        lambda d: d.turn_off(),
    ],
    ids=["set_room", "set_element", "turn_on", "turn_off"],
)
def test_writes_are_blocked(call) -> None:
    with pytest.raises(HomeAssistantError, match="not verified"):
        asyncio.run(call(_device()))
