"""Golden tests: decode raw bytes from docs/protocol/captures/ and compare with ground truth."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from custom_components.terma_moa_blue.protocol import (
    KtxMode,
    TemperaturePair,
    decode_mode,
    decode_temperature_pair,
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
