# Capture 010: heating-time counter (b4) over three polls while heating

- **Date / time:** 2026-12-10 20:37:50 – 20:48:28 (+01:00)
- **How read:** HA debug log (SPEC-006 step 2 build, all characteristics in one connection)
- **Firmware / ESPHome version:** HA 2026.12.1, proxy ESPHome 2026.11.2

## Reference State (ground truth)

| What | Value | Source |
| :--- | :--- | :--- |
| Mode | manual room, target 30 °C (room 24 °C → heats continuously) | decoded b1/b3 |
| Element actual | 40.3 → 45.8 → 51.1 °C (≈ +5.4 °C per poll) | decoded b2 |
| Heating (power draw) | yes, all the time (element temperature rises steadily) | inferred |
| Heater clock | Thu 20:38 → 20:43 → 20:49 | b5 (matches HA, owner) |

## Raw Bytes

| Time | b3 | b4 (counter) | b5 | b6 | b8 (diagnostic) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 20:37:50.374 | `05` | `00 00 c9 4c 00 00 b4 b0` | `04 14 26` | `00 00` | `02 0f 00 00 0a 00 00 0e 00 00 00 00 00 00 00 20 00 00 00 00 00 30 02 3f 01 1b 01 64 01 2c 01 93 01 07 15 00 00 21 04 ca bb 01 21 19` |
| 20:43:09.350 | `05` | `00 00 ca 78 00 00 b4 b0` | `04 14 2b` | `00 00` | `02 0f 00 00 0a 00 00 0e 00 00 00 00 00 00 00 20 00 00 00 00 00 30 02 3f 01 1b 01 64 01 2c 01 ca 01 07 15 00 00 21 04 ca bc 01 21 1a` |
| 20:48:28.399 | `05` | `00 00 cb a4 00 00 b4 b0` | `04 14 31` | `00 00` | `02 0f 00 00 0a 00 00 0e 00 00 00 00 00 00 00 20 00 00 00 00 00 30 02 3f 01 1b 01 64 01 2c 01 fe 01 08 15 00 00 21 04 ca bd 01 21 1b` |

## What Changed vs Previous Capture

First reads of b4, b5, b6, b8. Between polls only time passes; the heater heats the whole time.

## Interpretation

- **b4 is 8 bytes, not 4** (the app's reset writes 4). Two big-endian `uint32`:
  - bytes 0–3: 51532 → 51832 → 52132 = **+300 per poll**, twice, while the polls are 318.5 s
    apart. Fits **seconds of heating**; capture 011 shows the steps are 300 s (not 60 s). 52132 s = 14 h 28 min 52 s since the last reset.
  - bytes 4–7: 46256 (12 h 50 min 56 s), **constant** while heating in a room mode. Unknown:
    candidates are a counter for element modes, or a previous period.
- **Mode bit 7 = 0 while clearly heating** → the "heating now" hypothesis for bit 7 is weakened.
- b6 = 2 bytes `00 00` with no timer → byte 0 = 0 min, consistent with the app.
- b8 is 44 bytes. Byte 0 = `02` → device class "first". Bytes 30–31 follow the element temperature
  (`01 93` / `01 ca` / `01 fe` = 40.3 / 45.8 / 51.0 °C), bytes 28–29 = `01 2c` = 30.0 (target).
  Bytes 38–40 (`04 ca bb` → `bc` → `bd`) and byte 43 (`19` → `1a` → `1b`) grow by 1 per poll —
  likely connection counters. Not decoded further (not needed for SPEC-006).
