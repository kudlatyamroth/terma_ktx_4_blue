# Capture 008: manual element mode, target 50 °C

- **Date / time:** 2026-12-09 22:48:24 +01:00
- **How read:** HA debug log of v1.1.0 (raw bytes logged directly)
- **Firmware / ESPHome version:** ESPHome 2026.11.2 (SLZB-06mg24 proxy)

## Reference State (ground truth)

| What | Value | Source |
| :--- | :--- | :--- |
| Mode | **manual, element temperature** | owner (app) |
| Element target | **50 °C** | owner (app) |
| Element actual | **45 °C** (exact read time vs the HA poll unknown) | owner (app) |
| Room actual | ? | — |

## Log Lines (verbatim)

```
2026-12-09 22:48:24.417+01:00 DEBUG (MainThread) [custom_components.terma_moa_blue.api] Raw room: 00 db 01 f4 | element: 01 ad 01 f4 | mode: 06
2026-12-09 22:48:24.417+01:00 DEBUG (MainThread) [custom_components.terma_moa_blue.api] Decoded room 21.9 / 50.0 °C, element 42.9 / 50.0 °C, mode MANUAL_ELEMENT
```

## Raw Bytes

| Char | Hex | Note |
| :--- | :--- | :--- |
| b1 | `00 db 01 f4` | measured |
| b2 | `01 ad 01 f4` | measured |
| b3 | `06` | measured |

## What Changed vs Previous Capture

Manual room 30 °C → manual element 50 °C (app).

## Interpretation

- Mode `06` = manual element temperature, as in the gist. Mode `6` is now verified on the device.
- Element target `01 f4` = **50.0 °C = app**. The gist's ×255 would give 49.9: second independent
  confirmation of ×256 (with 002).
- **Room target also reads 50.0.** In element mode b1's target mirrors the element target, just
  like b2's target mirrored the room target in room modes. Both characteristics report the **one
  active setpoint**; which one is "real" depends on the mode.
- Element current 42.9 °C vs app 45: differs by 2.1 °C. The element was heating fast
  (35.3 at 22:43 → 42.9 at 22:48, ~1.5 °C/min), so an app reading ~1–2 min after the poll would
  explain it. Not enough to verify; needs a simultaneous reading at a stable temperature.
- Room current 21.9 (21.5 in 007): still rising. Plausible.
