# Capture 002: room target 24 → 30 °C

- **Date / time:** 2026-12-09 21:13:52 +01:00
- **How read:** HA debug log of the current (unchanged, LE) integration
- **Firmware / ESPHome version:** ESPHome 2026.11.2 (SLZB-06mg24 proxy)

## Reference State (ground truth)

| What | Value | Source |
| :--- | :--- | :--- |
| Mode | schedule, room temperature | owner (app) |
| Room target | **30 °C** | owner (app) |
| Room actual | **24 °C** | owner (app, whole degrees) |
| Element target | ? | — |
| Heating | ? | — |

## Log Lines (verbatim)

```
2026-12-09 21:13:52.130+01:00 DEBUG (MainThread) [custom_components.terma_moa_blue.api] Room temp: 6067.2°C / 1126.5°C
2026-12-09 21:13:52.153+01:00 DEBUG (MainThread) [custom_components.terma_moa_blue.api] Element temp: 6246.5°C / 1126.5°C
2026-12-09 21:13:52.210+01:00 DEBUG (MainThread) [custom_components.terma_moa_blue.api] Mode: ROOM_TEMP_SCHEDULE
```

## Raw Bytes (rebuilt)

| Char | Hex | Note |
| :--- | :--- | :--- |
| b1 | `00 ED 01 2C` | 6067.2 → 0xED00 LE; 1126.5 → 11265 = 0x2C01 LE |
| b2 | `01 F4 01 2C` | 6246.5 → 62465 = 0xF401 LE |
| b3 | `07 ?? ?? ??` | byte 0 only |

## What Changed vs Previous Capture

Room target 24 → 30 °C in the app (owner). Everything else untouched.

## Interpretation

- b1 target `01 2C`: BE ×256 = 300 → **30.0 °C** = owner's setting; gist ×255 → 29.9. Supports ×256.
- b1 current unchanged `00 ED` = 23.7 °C, app 24 → consistent with rounding.
- b2 target `01 2C` = 30.0 again equals the room target (2nd capture): in room mode, element target
  mirrors the room target.
- b2 current `01 F4` = 50.0 °C (was 46.7): element heats harder after the target was raised. Plausible.
- Mode still `7`.
