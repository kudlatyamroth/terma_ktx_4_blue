# SPEC-006: Timer, heating-time counter, full mode table, extra raw reads (read-only)

- **Status:** Draft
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
- [ ] New fields start as raw diagnostic sensors; decoded entities only after captures confirm them.
- [ ] Fixtures for every capture; `protocol.py` stays pure.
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

### Mode byte
`mode = raw & 0x7F` (as the app); `mode_flag = raw >> 7` exposed as diagnostic to learn its meaning
(candidate: heating relay on — compare with the heating icon on the display).
Unknown values keep `unknown_<n>`.

### Timer (b6)
App: write `[0x00, minutes]`, read byte 0 = minutes to the end (hypothesis: that is the low byte of
a 16-bit value, since 240 fits in one byte). Sensor "Timer remaining" shows minutes in timer modes
(`1`, `2`) and `None` otherwise.

### Heating-time counter (b4)
Hypothesis from the manual: hours and minutes of real heating since the last reset (display long
press `E hh-mm`). Layout unknown → raw first, then decode from captures. Energy (kWh) =
heating hours × rated power / 1000, as a `TOTAL_INCREASING` sensor so the HA Energy dashboard can
use it. A counter reset on the device is handled by `TOTAL_INCREASING`.

### Clock (b5), diagnostics (b8)
Read-only raw sensors now (`[weekday, hour, minute]` decoded as text "Mon 22:48"); clock sync is SPEC-005 phase B.

## 5. Owner Measurements Needed

| # | Do | Record |
| :--- | :--- | :--- |
| T1 | in the app start a timer: 30 min, room temperature | raw b3 (expect `01`), raw b6; again ~10 min later |
| T2 | in the app start a timer with "return to previous mode" at the end (if offered), then separately a local timer: short press of the timer key on the heater (1H) | raw b3 for each (app: expect `03`/`04`; local: unknown), raw b6 |
| E1 | long-press the timer key on the heater (shows `E hh-mm`) at the time of an HA poll | display value + raw b4 |
| E2 | after ≥ 1 h of heating, repeat E1 | display value + raw b4 |
| F1 | note when the heating icon on the display is lit vs not | raw b3 bit 7 at the same time |

## 6. Verification Plan

- [ ] `just py-check`, `just test`
- [ ] T1/T2 → timer modes + b6 decoding `verified`
- [ ] E1/E2 → b4 decoding `verified`; energy sensor matches hours × rated power

## 7. Step-by-Step Checklist

- [ ] **Step 1:** full mode table + bit-7 masking + mode flag; a target of `00 00` means "no active
      setpoint" → `None` (capture 009, schedule off-slot) (tests from app table and fixtures 001–009).
- [ ] **Step 2:** read b4, b5, b6, b8 with raw diagnostic sensors; deploy; captures T1, T2, E1, F1.
- [ ] **Step 3:** decode timer + clock (+ mode flag if F1 is clear); captures confirm.
- [ ] **Step 4:** decode heating counter (E1, E2); options flow with rated power; energy sensor.
- [ ] **Step 5:** LESSONS + STATUS, close.

## 8. Retro

- **Obstacles:**
- **Root cause & solution:**
- **Entries added to `docs/LESSONS.md`:**
