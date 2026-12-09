# Capture 007: manual room 30 °C, heating (~5 min after 006)

- **Date / time:** 2026-12-09 22:43:07 +01:00
- **How read:** HA debug log of v1.1.0 (raw bytes logged directly)
- **Firmware / ESPHome version:** ESPHome 2026.11.2 (SLZB-06mg24 proxy)

## Reference State (ground truth)

| What | Value | Source |
| :--- | :--- | :--- |
| Mode | manual ("custom") room temperature | owner (app) |
| Room target | 30 °C | owner (app, unchanged since 006) |
| Room actual | **22 °C** (whole degrees, changed from 21) | owner (app) |

## Log Lines (verbatim)

```
2026-12-09 22:43:07.358+01:00 DEBUG (MainThread) [custom_components.terma_moa_blue.api] Raw room: 00 d7 01 2c | element: 01 61 01 2c | mode: 05
2026-12-09 22:43:07.359+01:00 DEBUG (MainThread) [custom_components.terma_moa_blue.api] Decoded room 21.5 / 30.0 °C, element 35.3 / 30.0 °C, mode MANUAL_ROOM
```

## Raw Bytes

| Char | Hex | Note |
| :--- | :--- | :--- |
| b1 | `00 d7 01 2c` | measured |
| b2 | `01 61 01 2c` | measured |
| b3 | `05` | measured |

## What Changed vs Previous Capture

Nothing set; the heater kept heating for ~5 min.

## Interpretation

- Room current 21.5 °C, app switched 21 → 22: consistent with the app rounding 21.5 up.
  Third reading in line with the room current rule.
- Element current 35.3 °C (27.9 in 006): the element is heating. It is now **above** the "element
  target" 30.0, which supports that b2 target in room mode is only a copy of the room target, not a
  real element setpoint.
