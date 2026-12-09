# Capture 003: schedule → manual ("custom") room mode, target 30 °C

- **Date / time:** 2026-12-09 21:18:53 +01:00
- **How read:** HA debug log of the current (unchanged, LE) integration
- **Firmware / ESPHome version:** ESPHome 2026.11.2 (SLZB-06mg24 proxy)

## Reference State (ground truth)

| What | Value | Source |
| :--- | :--- | :--- |
| Mode | **"custom"** (app name) = manual, room temperature | owner (app) |
| Room target | **30 °C** | owner (app) |
| Room actual | ? (not reported; 24 in previous capture) | — |
| Element target | ? | — |
| Heating | ? | — |

## Log Lines (verbatim)

The owner pasted the first line with a cut-off timestamp (`6-12-09 …`); it belongs to the same poll.

```
6-12-09 21:18:53.135+01:00 DEBUG (MainThread) [custom_components.terma_moa_blue.api] Room temp: 6118.4°C / 1126.5°C
2026-12-09 21:18:53.168+01:00 DEBUG (MainThread) [custom_components.terma_moa_blue.api] Element temp: 486.6°C / 1126.5°C
2026-12-09 21:18:53.191+01:00 DEBUG (MainThread) [custom_components.terma_moa_blue.api] Mode: ROOM_TEMP_MANUAL
```

## Raw Bytes (rebuilt)

| Char | Hex | Note |
| :--- | :--- | :--- |
| b1 | `00 EF 01 2C` | 6118.4 → 61184 = 0xEF00 LE |
| b2 | `02 13 01 2C` | 486.6 → 4866 = 0x1302 LE |
| b3 | `05 ?? ?? ??` | `OperatingMode(5)` = ROOM_TEMP_MANUAL |

## What Changed vs Previous Capture

Mode schedule → "custom" (manual room) in the app, target kept at 30 °C.

## Interpretation

- Mode `5` = manual room temperature = app's **"custom"** mode. With 002 (`7` = schedule room) the
  mode byte now has two distinct values matching the app.
- b1 target `01 2C` = 30.0 a third time. b1 current `00 EF` = 23.9 (23.7 before): a plausible slow rise.
- b2 current `02 13` = 53.1 °C (×255 would give 52.9). b2 target still mirrors the room target (3rd time).
