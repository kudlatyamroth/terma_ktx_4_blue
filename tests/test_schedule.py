"""Weekly schedule decoding. Rules are `verified (app)`: examples follow docs/protocol/APP_ANALYSIS.md."""

from __future__ import annotations

from datetime import datetime, time
from zoneinfo import ZoneInfo

import pytest

from custom_components.terma_moa_blue.schedule import (
    OFF,
    PACKET_COUNT,
    PAYLOAD_LENGTH,
    SLOTS_PER_DAY,
    Block,
    ScheduleError,
    Slot,
    Target,
    WeekSchedule,
    blocks,
    crc16_ccitt_false,
    decode_frame,
    decode_slot,
    decode_week,
    encode_frame,
    next_change,
    read_request,
    slot_at,
)

TZ = ZoneInfo("Europe/Warsaw")
ROOM_24 = 24  # 0x18
ROOM_22 = 22  # 0x16
HEATER_50 = 0x80 | 50  # 0xb2


def _payload(days: dict[int, dict[tuple[int, int], int]]) -> bytes:
    """340 bytes; `days[weekday][(from_slot, to_slot)] = slot byte`, everything else off."""
    data = bytearray(PAYLOAD_LENGTH)
    for weekday, ranges in days.items():
        for (start, end), value in ranges.items():
            for index in range(start, end):
                data[weekday * SLOTS_PER_DAY + index] = value
    return bytes(data)


# Monday 06:00-08:00 room 24, 18:00-22:00 room 22; Tuesday heater 50 all day.
PROGRAM = _payload(
    {
        0: {(12, 16): ROOM_24, (36, 44): ROOM_22},
        1: {(0, 48): HEATER_50},
    }
)


def test_crc_check_value() -> None:
    assert crc16_ccitt_false(b"123456789") == 0x29B1


def test_read_request() -> None:
    request = read_request(1)
    assert request[:3] == bytes([0xBB, 0x01, 0x22])
    assert int.from_bytes(request[3:], "big") == crc16_ccitt_false(request[:3])
    assert len(read_request(PACKET_COUNT)) == 5


@pytest.mark.parametrize("number", [0, 35])
def test_packet_number_out_of_range(number: int) -> None:
    with pytest.raises(ScheduleError, match="packet number"):
        read_request(number)


def test_frame_round_trip() -> None:
    slots = bytes(range(10))
    frame = encode_frame(3, slots)
    assert len(frame) == 15
    assert frame[:3] == bytes([0x55, 0x03, 0x22])
    assert decode_frame(frame, 3) == slots


@pytest.mark.parametrize(
    ("frame", "number", "message"),
    [
        (encode_frame(3, bytes(10))[:-1], 3, "frame length"),
        (bytes([0x56]) + encode_frame(3, bytes(10))[1:], 3, "header"),
        (encode_frame(3, bytes(10)), 4, "expected packet 4"),
        (encode_frame(3, bytes(10))[:-1] + b"\x00", 3, "bad CRC"),
    ],
    ids=["short", "header", "number", "crc"],
)
def test_frame_rejected(frame: bytes, number: int, message: str) -> None:
    with pytest.raises(ScheduleError, match=message):
        decode_frame(frame, number)


@pytest.mark.parametrize(
    ("value", "slot"),
    [
        (0x00, OFF),
        (0x80, OFF),  # the app masks bit 7 and drops 0
        (0x18, Slot(Target.ROOM, 24)),
        (0x0F, Slot(Target.ROOM, 15)),
        (0x1E, Slot(Target.ROOM, 30)),
        (0xB2, Slot(Target.HEATER, 50)),
        (0x9E, Slot(Target.HEATER, 30)),
        (0xBC, Slot(Target.HEATER, 60)),
    ],
)
def test_decode_slot(value: int, slot: Slot) -> None:
    assert decode_slot(value) == slot


@pytest.mark.parametrize("value", [0x0E, 0x1F, 0x9D, 0xBD, 0xFF, 0x7F])
def test_decode_slot_out_of_range(value: int) -> None:
    with pytest.raises(ScheduleError, match="out of range"):
        decode_slot(value)


def test_payload_from_frames() -> None:
    frames = [encode_frame(n, PROGRAM[(n - 1) * 10 : n * 10]) for n in range(1, PACKET_COUNT + 1)]
    assert b"".join(decode_frame(f, n) for n, f in enumerate(frames, start=1)) == PROGRAM


def test_decode_week_program() -> None:
    week = decode_week(PROGRAM, early_start=30)
    assert week.early_start == 30
    assert week.days[0][12] == Slot(Target.ROOM, 24)
    assert week.days[0][11] == OFF
    assert all(slot == Slot(Target.HEATER, 50) for slot in week.days[1])
    assert all(slot == OFF for day in week.days[2:] for slot in day)


def test_decode_week_empty_schedule() -> None:
    week = decode_week(bytes(PAYLOAD_LENGTH), early_start=0)
    assert all(block.slot.is_off for block in blocks(week))
    assert len(blocks(week)) == 7  # one off block per day
    assert next_change(week, datetime(2026, 12, 10, 12, 0, tzinfo=TZ)) is None


def test_decode_week_wrong_length() -> None:
    with pytest.raises(ScheduleError, match="payload length"):
        decode_week(bytes(336), early_start=0)


def test_decode_week_uninitialised_memory() -> None:
    with pytest.raises(ScheduleError, match="out of range"):
        decode_week(b"\xff" * PAYLOAD_LENGTH, early_start=0)


def test_blocks_merge_equal_slots_per_day() -> None:
    week = decode_week(PROGRAM, early_start=0)
    monday = [b for b in blocks(week) if b.weekday == 0]
    assert monday == [
        Block(0, 0, 12, OFF),
        Block(0, 12, 16, Slot(Target.ROOM, 24)),
        Block(0, 16, 36, OFF),
        Block(0, 36, 44, Slot(Target.ROOM, 22)),
        Block(0, 44, 48, OFF),
    ]
    assert (monday[1].start, monday[1].end) == (time(6, 0), time(8, 0))
    assert monday[4].end is None  # runs to midnight
    tuesday = [b for b in blocks(week) if b.weekday == 1]
    assert tuesday == [Block(1, 0, 48, Slot(Target.HEATER, 50))]


def test_slot_at() -> None:
    week = decode_week(PROGRAM, early_start=0)
    # 2026-12-07 is a Monday
    assert slot_at(week, datetime(2026, 12, 7, 6, 0, tzinfo=TZ)) == Slot(Target.ROOM, 24)
    assert slot_at(week, datetime(2026, 12, 7, 7, 59, tzinfo=TZ)) == Slot(Target.ROOM, 24)
    assert slot_at(week, datetime(2026, 12, 7, 8, 0, tzinfo=TZ)) == OFF
    assert slot_at(week, datetime(2026, 12, 8, 23, 59, tzinfo=TZ)) == Slot(Target.HEATER, 50)


@pytest.mark.parametrize(
    ("now", "expected"),
    [
        (datetime(2026, 12, 7, 5, 10, tzinfo=TZ), datetime(2026, 12, 7, 6, 0, tzinfo=TZ)),
        (datetime(2026, 12, 7, 6, 45, tzinfo=TZ), datetime(2026, 12, 7, 8, 0, tzinfo=TZ)),
        # Monday 22:00 off → Tuesday 00:00 heater (across midnight)
        (datetime(2026, 12, 7, 22, 30, tzinfo=TZ), datetime(2026, 12, 8, 0, 0, tzinfo=TZ)),
        # Tuesday heater all day → Wednesday 00:00 off
        (datetime(2026, 12, 8, 12, 0, tzinfo=TZ), datetime(2026, 12, 9, 0, 0, tzinfo=TZ)),
        # Sunday off → Monday 06:00 (across the week end)
        (datetime(2026, 12, 13, 20, 0, tzinfo=TZ), datetime(2026, 12, 14, 6, 0, tzinfo=TZ)),
    ],
)
def test_next_change(now: datetime, expected: datetime) -> None:
    assert next_change(decode_week(PROGRAM, early_start=0), now) == expected


def test_week_with_same_slot_everywhere_never_changes() -> None:
    week = WeekSchedule(
        days=tuple((Slot(Target.ROOM, 21),) * SLOTS_PER_DAY for _ in range(7)), early_start=0
    )
    assert next_change(week, datetime(2026, 12, 10, 12, 0, tzinfo=TZ)) is None
