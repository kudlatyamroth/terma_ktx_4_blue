# Capture 011: heating-time counter (b4) in manual element mode, holding 55 °C

- **Date / time:** 2026-12-10 20:53:47 – 21:36:19 (+01:00), 9 polls ~319 s apart
- **How read:** HA debug log (SPEC-006 step 2 build)
- **Firmware / ESPHome version:** HA 2026.12.1, proxy ESPHome 2026.11.2

## Reference State (ground truth)

| What | Value | Source |
| :--- | :--- | :--- |
| Mode | manual element (`06`), target 55.0 °C | decoded b2/b3, set by the owner after capture 010 |
| Element actual | 53.9–55.3 °C, oscillating around the target | decoded b2 |
| Heating (power draw) | cycling on/off to hold 55 °C (part of the time only) | inferred |

## Raw Bytes

b4 per poll (other characteristics: see the owner's log; b4 bytes 4–7 always `00 00 b4 b0`):

| Time | b4 bytes 0–3 | uint32 | Δ | Element °C |
| :--- | :--- | :--- | :--- | :--- |
| 20:53:47 | `00 00 cc d0` | 52432 | | 55.3 |
| 20:59:06 | `00 00 cd fc` | 52732 | +300 | 53.9 |
| 21:04:25 | `00 00 cf 28` | 53032 | +300 | 54.6 |
| 21:09:44 | `00 00 cf 28` | 53032 | 0 | 54.6 |
| 21:15:03 | `00 00 d0 54` | 53332 | +300 | 54.8 |
| 21:20:22 | `00 00 d0 54` | 53332 | 0 | 54.4 |
| 21:25:41 | `00 00 d1 80` | 53632 | +300 | 55.3 |
| 21:31:00 | `00 00 d1 80` | 53632 | 0 | 54.6 |
| 21:36:19 | `00 00 d2 ac` | 53932 | +300 | 54.4 |

First line of the log (b8 for reference): `02 0f 00 00 0a 00 00 0e 00 00 00 00 00 00 00 20 00 00 00 00 00 30 02 3f 01 1b 00 06 02 26 02 29 01 0a 15 00 00 41 04 ca be 01 21 1c`.

## What Changed vs Previous Capture

Mode manual room 30 °C (continuous heating) → manual element 55 °C (holding the target, cycling).

## Interpretation

- Counter A (bytes 0–3) only ever moves by **0 or +300** → **seconds of heating, stored in
  5-minute (300 s) steps**. In 010 (continuous heating) every 318 s poll got one step; here, while
  cycling, about every other poll does. 25 min of heating in 42.5 min of holding 55 °C.
  Correction to 010: steps are 300 s, not 60 s.
- From 010 start to here: +2400 s = 40 min of heating in 58.5 min.
- Counter B (bytes 4–7) stays 46256 in an element mode too → not a per-mode counter. Unknown
  (previous period, total before last reset?). Not used.
- b8 byte 37: `21` in room mode (010) → `41` in element mode. Bytes 26–27 and 32–33 vary; not decoded.
