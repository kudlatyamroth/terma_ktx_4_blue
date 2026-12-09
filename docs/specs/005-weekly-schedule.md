# SPEC-005: Weekly schedule (read, show, write) + clock sync

- **Status:** Draft
- **Date Created:** 2026-12-10
- **Area:** Protocol, Integration code
- **Related:** `docs/protocol/APP_ANALYSIS.md` (schedule section), SPEC-003 (reads), future writes spec
- **Depends on:** SPEC-003 closed. Phase C (writing) also needs the basic writes spec (mode +
  temperature), because a written schedule only runs in schedule modes `7`/`8`.

---

## 1. Summary & Motivation

The KTX 4 stores a 7-day program (48 × 30-min slots per day) and runs it in schedule modes. The
official app reads and uploads it over the data-transfer service (`d973f2e0…`) and keeps the
heater's clock (b5) in sync. We want the same in Home Assistant: see the active program, and change
it from HA without the phone.

## 2. Non-Negotiables Checklist

- [ ] Byte layout from `APP_ANALYSIS.md` moves into `KTX4_BLE.md` and becomes `verified` only after
      captures (a read of a schedule the owner knows from the app).
- [ ] Schedule read is safe: the request packets only ask for data (`BB n 22 crc`).
- [ ] No schedule write before the read decoder is verified; every write is read back and compared.
- [ ] Clock writes only when the device clock differs from HA's local time (like the app).
- [ ] Python passes `ruff` + `ty`; protocol code stays pure (`protocol.py` or `schedule.py`).

## 3. Affected Files

- `custom_components/terma_moa_blue/schedule.py` (new, pure): CRC-16/CCITT-FALSE, request/packet
  encode, frame decode, `WeekSchedule` model ↔ 336 slot bytes.
- `api.py`: `read_schedule()`, `write_schedule()`, `sync_clock()`; schedule read on a slower cadence
  than the 5-min poll (e.g. hourly + after any write), because it is 34 round trips.
- `const.py`: data-transfer service + characteristic UUIDs, b5/b7 UUIDs.
- `calendar.py` (new): read-only calendar entity showing the program as recurring blocks.
- `sensor.py`: "Schedule next change" (timestamp), "Schedule current target", diagnostic
  "Clock" (device time) and "Early start" (minutes).
- `services.yaml` + `__init__.py`: action `set_schedule` (phase C).
- `tests/test_schedule.py` + fixtures from captures; `docs/protocol/KTX4_BLE.md`.

## 4. Technical Design

### Model (pure)
```python
@dataclass(frozen=True)
class Slot:            # one 30-min slot
    target: Literal["room", "heater"] | None   # None = off
    temperature: int | None                    # whole °C

@dataclass(frozen=True)
class WeekSchedule:
    days: tuple[tuple[Slot, ...], ...]         # 7 × 48, Monday first
    early_start: int                           # minutes (b7)

def crc16_ccitt_false(data: bytes) -> int
def read_request(n: int) -> bytes               # BB n 22 crc
def decode_frame(frame: bytes) -> bytes         # 10 slot bytes, CRC checked
def decode_week(slots: bytes) -> WeekSchedule   # 340 → model
def encode_packets(week: WeekSchedule) -> list[bytes]   # 34 × 15-byte frames
```
Ranges in HA are built by merging equal consecutive slots (like the app).

### Action `set_schedule` (phase C)
```yaml
action: terma_moa_blue.set_schedule
target: {device_id: …}
data:
  early_start: 0
  days:
    monday:   [{from: "06:00", to: "08:00", target: room, temperature: 24},
               {from: "18:00", to: "22:00", target: room, temperature: 22}]
    tuesday:  …           # missing day = off all day
```
Times must be on 30-min boundaries; temperature ranges per target (room 15–30, heater 30–60).

### Clock
On every poll read b5; if `[weekday, hour, minute]` differs from HA local time by more than
1 minute, write it (phase B). Tolerates the minute rolling over between read and compare.

## 5. Owner Measurements Needed

| # | When | Do | Record |
| :--- | :--- | :--- | :--- |
| S1 | phase A | in the app note the active schedule (screenshots of each day) | HA debug log of the 34 frames + early start |
| S2 | phase A | change one block in the app (e.g. Monday 06:00–08:00 24 → 25 °C), upload | frames again: only that slot range should change |
| S3 | phase B | compare heater clock (b5) with the phone before/after one HA poll | raw b5 |
| S4 | phase C | upload a schedule from HA, open the app | the app shows the same program |

## 6. Verification Plan

- [ ] `just py-check`, `just test` (CRC vectors, packet round trip, decode of S1/S2 fixtures)
- [ ] S1/S2 match the app; S4 round trip app ↔ HA

## 7. Step-by-Step Checklist

- [ ] **Phase A1:** `schedule.py` + unit tests (CRC test vector `123456789` → `0x29B1`, frame round trip).
- [ ] **Phase A2:** `api.read_schedule()` with raw frame debug log; slower cadence; capture S1.
- [ ] **Phase A3:** verify against S1/S2 → `KTX4_BLE.md`; calendar + schedule sensors.
- [ ] **Phase B:** moved to SPEC-007 (clock sync is a write); here only use the synced clock.
- [ ] **Phase C:** `set_schedule` action with read-back; capture S4.
- [ ] Close: LESSONS + STATUS.

## 8. Retro

- **Obstacles:**
- **Root cause & solution:**
- **Entries added to `docs/LESSONS.md`:**
