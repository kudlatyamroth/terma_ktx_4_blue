# SPEC-005: Weekly schedule (read, show, write)

- **Status:** ✅ Phase A complete (2026-12-10); phase C draft (after SPEC-007)
- **Date Created:** 2026-12-10
- **Area:** Protocol, Integration code
- **Related:** `docs/protocol/APP_ANALYSIS.md` (schedule section), SPEC-006 (done), SPEC-007 (writes)
- **Depends on:** phase A: nothing. Phase C (writing) needs SPEC-007 (mode + temperature writes),
  because a written schedule only runs in schedule modes `7`/`8`. Clock sync moved to SPEC-007.

---

## 1. Summary & Motivation

The KTX 4 stores a 7-day program (48 × 30-min slots per day) and runs it in schedule modes. The
official app reads and uploads it over the data-transfer service (`d973f2e0…`). We want to see the
program in Home Assistant (phase A) and later change it from HA (phase C).

The program rarely changes, and a read is ~70 BLE operations while the heater accepts only one
connection, so HA reads it on a long, **configurable interval (default 72 h)** and on demand with
a **Refresh schedule** button (owner decision 2026-12-10).

## 2. Non-Negotiables Checklist

- [ ] Evidence = app source (`AGENTS.md` rule 3): layout, frames and CRC from `APP_ANALYSIS.md` are
      `verified (app)`; a capture only if HA disagrees with the app.
- [ ] Phase A only reads. The read request `BB n 22 crc` written to `d973f2e1` asks for a packet
      and changes nothing (same as the app) — it counts as part of a read, not as a "write" under
      `AGENTS.md` rule 4. No other writes.
- [ ] Read frames are used like the app (bytes 3–12, no checks); header/number/CRC mismatches are only
      logged, because the app never checks read frames (found in A2). Short frames, BLE errors and
      out-of-range slots keep the previous schedule / mark the week invalid.
- [ ] Raw frames logged at debug level (hex), so a capture can be taken from the HA log.
- [ ] Protocol code stays pure (`schedule.py`, no HA imports); `just py-check` clean.

## 3. Affected Files (phase A)

- `schedule.py` (new, pure): CRC-16/CCITT-FALSE, `read_request(n)`, `decode_frame`,
  `decode_week`, `Slot` / `WeekSchedule`, merging slots into blocks, "slot at time" / "next change".
- `const.py`: data-transfer UUIDs (`d973f2e0` service, `d973f2e1` RECEIVE_DATA, `d973f2e2`
  SEND_DATA), b7 EARLIER_START, `CONF_SCHEDULE_INTERVAL` (default 72 h, 0–336), retry delay 1 h.
- `api.py`: `read_schedule(client)` (34 request/read pairs + b7) run inside the normal poll
  connection when due.
- `coordinator.py`: due logic, persistence (`homeassistant.helpers.storage.Store`), `request_schedule_refresh()`.
- `calendar.py` (new): read-only calendar "Heating schedule" with the program as events.
- `sensor.py`: "Schedule target now", "Schedule next change" (timestamp), diagnostic "Early start"
  (min) and "Schedule last read" (timestamp).
- `button.py` (new): "Refresh schedule".
- `number.py` (new, A3): config entities "Rated Power" (W) and "Schedule Refresh Interval" (h),
  same values as the options flow (stored in `entry.options`), applied at once without a reload.
- `__init__.py`: platforms `calendar`, `button`; pass the interval option to the coordinator.
- `config_flow.py`, `strings.json`, `translations/en.json`: options field "Schedule refresh interval".
- Tests: `tests/test_schedule.py`, entity tests; `docs/protocol/KTX4_BLE.md`.

## 4. Technical Design

### Protocol (from `APP_ANALYSIS.md`, `verified (app)`)
- 7 days, Monday first, 48 × 30-min slots = 336 bytes, padded to 340, sent as 34 packets × 10 bytes.
- Slot byte: `0x00` = off; bit 7 = target (`1` heater, `0` room); bits 0–6 = whole °C.
- Read packet n (1..34): write `BB n 22 crc_hi crc_lo` (CRC over the 3 bytes) to `d973f2e1`, then
  read `d973f2e2` → frame `55 n 22 <10 slot bytes> crc_hi crc_lo` (CRC over bytes 0–12).
- CRC-16/CCITT-FALSE: poly `0x1021`, init `0xFFFF`, no reflection, no xor-out (`"123456789"` → `0x29B1`).
- Then read b7 = early start in minutes (1 byte).

### Model (pure)
```python
@dataclass(frozen=True)
class Slot:
    target: Literal["room", "heater"] | None  # None = off
    temperature: int | None  # whole °C


@dataclass(frozen=True)
class WeekSchedule:
    days: tuple[tuple[Slot, ...], ...]  # 7 × 48, Monday first
    early_start: int  # minutes (b7)


@dataclass(frozen=True)
class Block:  # equal consecutive slots merged
    weekday: int  # 0 = Monday
    start: time
    end: time  # end may be 24:00 → time.max handling
    slot: Slot
```
`decode_week(slot_bytes, early_start)`, `blocks(week)`, `slot_at(week, datetime)`,
`next_change(week, datetime)`. A block that runs to midnight and continues the next day stays two
blocks (one per day), as the app shows it.

### Empty or invalid schedule (owner question 2026-12-10)
- **Nothing set** (all slots `0x00`): a valid, empty week — the app drops `0` slots the same way.
  Calendar without events, "Schedule target now" = `off`, "Schedule next change" = unknown, no
  warning.
- **Factory program** (if a new heater has one): shown like any other schedule.
- **Out-of-range slot** (room outside 15–30 °C, heater outside 30–60 °C, e.g. `0xFF` = heater
  127 °C from uninitialised memory): the whole week counts as invalid → schedule entities have no
  value, one warning with the raw bytes; the cache keeps the raw bytes for a capture. The app does
  not check this (it would show 127 °C).
- **Target per slot:** the app takes room/heater from the day's first slot (one target per day in
  its UI); we read bit 7 of every slot. Same result for app-made programs, exact for any other.

### When to read (owner decision 2026-12-10)
- Stored with `Store` (per config entry): raw 340 slot bytes + early start + `last_read` (UTC).
- Options field **"Schedule refresh interval"** in hours: default **72**, range **0–336**;
  **0 = manual only** (button, plus one read when there is no cache yet). Changing it reloads the
  entry; the period still counts from `last_read`, so a shorter interval may trigger a read at once.
- On setup: load the cache → entities show it at once. A read is **due** when there is no cache or
  (interval > 0 and `now - last_read >= interval`).
- A due read runs inside the next normal poll connection, after b1–b8.
- **Refresh schedule** button: marks the read as due and requests a coordinator refresh; a
  successful read sets `last_read = now`, so the interval starts again.
- Failed read (BLE error or bad CRC): keep the old schedule, log a warning, retry after 1 h
  (not after the full interval, not every 5 min); with interval 0 only the button retries.

### Entities
- **Calendar "Heating schedule"**: events from the blocks for the requested range; summary e.g.
  "Room 21 °C" / "Heater 50 °C"; "off" blocks are not events. Current event = active block.
- **Sensor "Schedule target now"**: e.g. `Room 21 °C` / `Heater 50 °C` / `off`; attributes
  `target`, `temperature`.
- **Sensor "Schedule next change"**: timestamp of the next block boundary (device class timestamp).
- **Diagnostic "Early start"** (min), **"Schedule last read"** (timestamp).
- Times use HA's local time zone. The heater clock matches HA (SPEC-006, owner); clock sync is SPEC-007.

### Settings on the device page (A3, owner request 2026-12-10)
The options flow was hard to find. Both options are also `number` entities with
`EntityCategory.CONFIG` (device page → Configuration): changing one writes `entry.options` (so the
options form shows the same value) and applies it to the running coordinator at once (rated power
→ energy sensor, interval → next due check), without reloading the entry.

### Freshness
"Schedule target now" and "Schedule next change" are recomputed on every poll (~5 min), so they
can lag a block boundary by up to one poll. The calendar entity switches exactly at block
boundaries (HA schedules its own state updates).

### Action `set_schedule` (phase C, after SPEC-007)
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
Times on 30-min boundaries; room 15–30, heater 30–60. Write = notifications on `d973f2e1`, packets
to `d973f2e2` as the device asks for them, then b7; read back and compare.

## 5. Owner Checks

| # | When | Do | Record |
| :--- | :--- | :--- | :--- |
| S1 | after phase A deploy | compare the HA calendar with the program in the app (one or two days are enough) | only if they differ: screenshot of the app day + the debug log lines with the frames |
| S4 | phase C | upload a schedule from HA, open the app | the app shows the same program |

## 6. Verification Plan

- [x] `just py-check`, `just test` (176 tests; CRC vector, frame round trip, week decode, blocks, slot at / next change, due logic, empty week, out-of-range week)
- [x] After deploy: schedule read once, not again after a restart (cache); button forces a read (012, 013). Options form works (owner); device-page numbers apply at once (Rated Power 120 → 1.81 kWh, 300 → 4.52 kWh, back to 200; owner)
- [x] S1: decoded program and the HA calendar match the app (owner, 2026-12-10)

## 7. Step-by-Step Checklist

- [x] **Phase A1:** `schedule.py` + `tests/test_schedule.py` (CRC vector, frames, decode, blocks,
      slot at / next change); `KTX4_BLE.md` schedule section `verified (app)`.
- [x] **Phase A2:** (deployed 2026-12-10; captures 012, 013: read OK, header `0xDD`, cache survives restart, button works) `api.read_schedule()` + due logic + interval option + `Store` cache + button; raw frame debug
      log; diagnostic sensors "Early start", "Schedule last read". Deploy; check one read in the log.
- [x] **Phase A3:** (deployed 2026-12-10; calendar, target now `off`, next change Fri 07:00 confirmed by the owner) calendar + "Schedule target now" + "Schedule next change"; config `number`
      entities "Rated power" and "Schedule refresh interval" on the device page (owner request
      2026-12-10); deploy; S1 on the calendar view.
- [x] **Phase A close:** LESSONS + STATUS (2026-12-10; phase C stays open until after SPEC-007).
- [ ] **Phase C:** `set_schedule` action with read-back; S4.

## 8. Retro

Phase A (2026-12-10):

- **Obstacles:** read frames start with `0xDD`, not the upload header `0x55` the spec assumed; the
  options flow was hard to find for the owner.
- **Root cause & solution:** the app never checks read frames, so their layout was a guess; reading
  the app's read path before coding led to a lenient read (log, don't reject), so the first real
  read worked and capture 012 gave the real header. Settings are also `number` config entities on
  the device page, writing the same `entry.options`.
- **Left open:** phase C (upload with read-back) after SPEC-007; schedule sensors can lag a block
  boundary by one poll (~5 min).
- **Entries added to `docs/LESSONS.md`:** the app does not validate schedule read frames (read
  the app's read path before making a check strict); options as config entities on the device page.
