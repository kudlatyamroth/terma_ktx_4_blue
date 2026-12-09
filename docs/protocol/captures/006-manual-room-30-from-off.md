# Capture 006: off → manual ("custom") room mode, target 30 °C

- **Date / time:** 2026-12-09 22:37:50 +01:00
- **How read:** HA debug log of v1.1.0 (raw bytes logged directly)
- **Firmware / ESPHome version:** ESPHome 2026.11.2 (SLZB-06mg24 proxy)

## Reference State (ground truth)

| What | Value | Source |
| :--- | :--- | :--- |
| Mode | manual ("custom") room temperature | owner (app) |
| Room target | **30 °C** | owner (app) |
| Room actual | **21 °C** (whole degrees) | owner (app) |

## Log Lines (verbatim)

```
2026-12-09 22:37:50.364+01:00 DEBUG (MainThread) [custom_components.terma_moa_blue.api] Raw room: 00 d5 01 2c | element: 01 17 01 2c | mode: 05
2026-12-09 22:37:50.364+01:00 DEBUG (MainThread) [custom_components.terma_moa_blue.api] Decoded room 21.3 / 30.0 °C, element 27.9 / 30.0 °C, mode MANUAL_ROOM
```

## Raw Bytes

| Char | Hex | Note |
| :--- | :--- | :--- |
| b1 | `00 d5 01 2c` | measured |
| b2 | `01 17 01 2c` | measured |
| b3 | `05` | measured, 1 byte |

## What Changed vs Previous Capture

Off → manual room mode with target 30 °C (app), ~5 min after 005.

## Interpretation

- Mode `05` = manual room = app "custom" (2nd capture with 003, now read directly).
- Room target `01 2c` = 30.0 = app (3rd distinct confirmation of the rule).
- Room current 21.3 (21.2 in 005), app shows 21 → matches (app rounds to whole degrees).
- Element current 27.9 (27.1 in 005): element started heating. Plausible.
- Element target mirrors the room target again.
