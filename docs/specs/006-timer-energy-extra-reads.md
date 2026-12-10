# SPEC-006: Timer, heating-time counter, full mode table, extra raw reads (read-only)

- **Status:** ✅ Complete (2026-12-10; approved and revised the same day: app source as evidence)
- **Date Created:** 2026-12-10
- **Area:** Protocol, Integration code
- **Related:** `docs/protocol/APP_ANALYSIS.md`, SPEC-003 (done), SPEC-005 (schedule)

---

## 1. Summary & Motivation

The app reads more than b1–b3 on every poll: b4 POWER_CONSUMPTION, b6 TIMER, b8 DIAGNOSTIC (and
b5 DATE for clock sync). The manual describes a timer (1–240 min from the app) and a real
heating-time counter (shown as `E hh-mm` on the display), from which energy = hours × rated power.

This spec adds these **reads** to HA, plus the full mode table from the app, so the owner can see
timer countdown and energy use. Starting/stopping the timer is a write → belongs to the writes spec.

## 2. Non-Negotiables Checklist

- [ ] Only reads. No BLE writes.
- [ ] Evidence = app source (owner decision 2026-12-10, `AGENTS.md` rule 3): rules fully defined by
      `APP_ANALYSIS.md` are `verified (app)` and drive entities directly, without waiting for captures.
- [ ] Every new characteristic also gets a raw hex diagnostic sensor, so a wrong decode can be
      checked against the device without a code change.
- [ ] What the app does not define (b4 layout, bit 7 of b3) stays raw until a capture explains it.
- [ ] Tests: app-source examples for `verified (app)` rules, capture fixtures 001–009 still pass;
      `protocol.py` stays pure.
- [ ] `just py-check` clean.

## 3. Affected Files

- `const.py`: UUIDs for b4, b5, b6, b8.
- `protocol.py`: full `KtxMode` (1–4, 9, 16–19), bit-7 masking + `mode_flag`, `decode_timer`,
  `decode_clock`, `decode_heating_counter` (after captures).
- `api.py`: read b4, b5, b6, b8 in the same connection (4 extra reads, ~0.1 s each); store raw.
- `climate.py`: timer modes count as room (`1`, `3`) / heater (`2`, `4`) modes (`3`/`4` = timer that returns to the previous mode, app calls it "dryer" internally);
  antifreeze/errors → `OFF` + `hvac_action` `OFF`; errors raise a HA repair/persistent warning (later).
- `sensor.py`: raw diagnostic sensors for b4, b5, b6, b8 and the mode flag; then decoded:
  "Timer remaining" (min), "Heating time" (h, `TOTAL_INCREASING`), "Energy" (kWh, needs rated power).
- `config_flow.py`: options flow with **rated power (W)** of the element (120–1000 W, same range as the app's "power output" setting),
  used only for the energy sensor.
- Tests + fixtures; `docs/protocol/KTX4_BLE.md`.

## 4. Technical Design

Evidence per field (goes into `KTX4_BLE.md`):

| Field | Char | Rule | Status |
| :--- | :--- | :--- | :--- |
| Mode | b3 | `raw & 0x7F` → full table 0–9, 16–19 | `0`,`5`–`8` verified (captures), rest verified (app) |
| Mode flag | b3 bit 7 | `raw >> 7`, meaning unknown (candidate: heating now) | hypothesis → raw diagnostic only |
| Timer remaining | b6 | byte 0 = minutes to the end | verified (app) |
| Clock | b5 | `[weekday 1=Mon..7=Sun, hour, minute]` | verified (app) |
| Device class | b8 | byte 0 low nibble `0xF` → "second", else "first" | verified (app) |
| Heating-time counter | b4 | 8 bytes; bytes 0–3 = `uint32 BE` seconds of heating in 300 s steps; bytes 4–7 unknown | verified bytes 0–3 (captures 010, 011 = E1) |

### Mode byte
`mode = raw & 0x7F` (as the app); `mode_flag = raw >> 7` as a diagnostic sensor.
Unknown values keep `unknown_<n>`. Timer modes count as room (`1`, `3`) / heater (`2`, `4`) modes in
`climate.py`; antifreeze (`9`) and errors (`16`–`19`) → `OFF`, `hvac_action` `OFF`, mode sensor shows
the name (`antifreeze`, `error_e1`, …).

### Timer (b6)
Sensor "Timer remaining" (min) = byte 0 in timer modes (`1`–`4`), `None` otherwise.

### Clock (b5), device class (b8)
Diagnostic sensors: clock as text "Mon 22:48", device class `first` / `second`. Clock sync (a write)
is SPEC-005 phase B.

### Heating-time counter (b4)
Raw diagnostic sensor now. Manual: real heating time since the last reset, shown as `E hh-mm`
(press and hold the TIMER key; holding longer resets it to `E 00-00`). On the owner's unit a long
press shows nothing (2026-12-10), so the layout comes from the **history of the raw sensor** (E1):
which bytes grow, and by how much per minute of heating (1/min → minutes, 60/min → seconds, …).
Then energy (kWh) = heating hours × rated power / 1000 as a `TOTAL_INCREASING` sensor for
the Energy dashboard (a reset on the device is handled by `TOTAL_INCREASING`).

### Rated power (step 3, owner decision 2026-12-10)
Options flow field "Rated power" (120–1000 W), **default 200 W** (the owner's element: painted
960 × 200 radiator per Terma's selection table). "Heating Time" (h) and "Energy" (kWh) are
`TOTAL_INCREASING`. Changing the rated power rescales the whole counter: lowering it looks like a
meter reset to HA, raising it adds a one-time jump to the Energy dashboard.

## 5. Owner Checks

No measurement session before implementation. After the deploy of step 2:

| # | When | Do | Record |
| :--- | :--- | :--- | :--- |
| E1 | **needed for step 3** | let the heater heat for a few hours (e.g. manual heater 50 °C); HA polls every 5 min | from HA history: values of **Raw Heating Counter Payload** with times, plus **Mode Bit 7** and element temperature over the same period |
| E2 | optional, later | a second period (e.g. next day), ideally including time when the heater was on but not heating | same — confirms the rate and whether idle time counts |
| C1 | only if HA looks wrong | timer, clock or mode in HA disagrees with the app/display | what HA shows, what the app/display shows, raw sensor value |

## 6. Verification Plan

- [x] `just py-check`, `just test` (106 tests)
- [x] After deploy: clock matches the heater (owner); mode decoded correctly in 010/011. Timer
      modes not seen on the device yet (verified (app) only); C1 if HA ever disagrees.
- [x] E1 → captures 010 + 011 (history instead of the display, which shows no `E hh-mm` on the
      owner's unit) → b4 bytes 0–3 `verified`; Heating Time ≈ 15 h in HA after deploy (owner).

## 7. Step-by-Step Checklist

- [x] **Step 1:** `protocol.py`: full mode table + `& 0x7F` + mode flag; `decode_timer`,
      `decode_clock`, `decode_device_class`; tests from app-source examples; `KTX4_BLE.md` updated.
- [x] **Step 2:** `api.py` reads b4, b5, b6, b8; entities: timer remaining, clock, device class,
      mode flag + raw hex sensors for b4–b8; climate handles timer / antifreeze / error modes.
      Deploy; owner does E1.
- [x] **Step 3:** (deployed 2026-12-10) decode b4 from E1 (raw sensor history); options flow with rated power (120–1000 W); energy sensor.
- [x] **Step 4:** LESSONS + STATUS, close.

## 8. Retro

- **Obstacles:** the display counter (`E hh-mm`) the manual describes did not appear on the
  owner's unit; the agent first named the key from extracted PDF text without checking the icon;
  first counter resolution guess (60 s) came from two samples; `just deploy` failed twice (root-owned
  files, `ha` without `SUPERVISOR_TOKEN`).
- **Root cause & solution:** measured the counter from the raw sensor history (two captures with
  busy and idle periods) instead of the display; rendered the manual pages to check icons; deploy
  via `sudo -n` + `tar -o` and `bash -lc 'ha core restart'`. App source accepted as evidence
  (owner decision), which removed the capture sessions for modes, timer, clock and device class.
- **Left open:** b4 bytes 4–7 (counter B), mode bit 7, most of b8, whether partial 5-min chunks
  of the counter carry over; HA warning/repair for error modes 16–19 (mode sensor already shows them).
- **Entries added to `docs/LESSONS.md`:** deploy as root via sudo + login shell for `ha`; key
  icons from the manual are lost in PDF text; do not fix a counter's step size from two samples;
  app source as evidence (updated entry).
