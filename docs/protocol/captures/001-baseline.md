# Capture 001: baseline from the inherited MOA integration

- **Date / time:** 2026-12-09 21:03:50 +01:00
- **How read:** HA debug log of the current (unchanged) integration
- **Firmware / ESPHome version:** ESPHome 2026.11.2 (SLZB-06mg24 proxy)

## Owner Steps

1. In HA `configuration.yaml`:
   ```yaml
   logger:
     default: info
     logs:
       custom_components.terma_moa_blue: debug
   ```
   Restart HA.
2. Do **not** use the HA controls (on/off, set temperature) — the write payloads are unverified for KTX 4.
3. Wait for one poll (up to ~6 min) and copy from the log the lines:
   `Room temp: … / …`, `Element temp: … / …`, `Mode: …` or `Unknown mode value: …`.
4. At the same moment note the real state in the table below.

Why this works without code changes: the current decoder is `uint16 LE / 10`, which is lossless,
so the raw bytes can be rebuilt from the logged numbers (`value * 10` → 2 bytes little-endian).

## Reference State (ground truth)

| What | Value | Source |
| :--- | :--- | :--- |
| Mode (off / on, room or element mode) | room temperature mode (schedule? — to confirm) | owner |
| Element target | ? | — |
| Room target | **24 °C** | owner (set in app) |
| Room actual | **24 °C** (app, reported later the same evening; app likely rounds to whole degrees) | BlueLine app |
| Heating (power draw) | ? | — |

## Log Lines (verbatim)

```
2026-12-09 21:03:50.122+01:00 DEBUG (MainThread) [custom_components.terma_moa_blue.api] Room temp: 6067.2°C / 6144.0°C
2026-12-09 21:03:50.156+01:00 DEBUG (MainThread) [custom_components.terma_moa_blue.api] Element temp: 5401.7°C / 6144.0°C
2026-12-09 21:03:50.202+01:00 DEBUG (MainThread) [custom_components.terma_moa_blue.api] Mode: ROOM_TEMP_SCHEDULE
```

## Raw Bytes (rebuilt)

| Char | Hex | Note |
| :--- | :--- | :--- |
| b1 | `00 ED 00 F0` | 6067.2 → 60672 = 0xED00 LE; 6144.0 → 0xF000 LE |
| b2 | `01 D3 00 F0` | 5401.7 → 54017 = 0xD301 LE |
| b3 | `07 ?? ?? ??` | only byte 0 is decoded by the old code; `OperatingMode(7)` |

## Interpretation

- Old decoder (`uint16 LE`) is wrong: values are **big-endian**.
- b1 BE / 10: current `0x00ED` = 23.7 °C (app shows 24 → consistent with rounding), target `0x00F0` = **24.0 °C = owner's setting** ✅.
- b2 BE / 10: current `0x01D3` = 46.7 °C (plausible for a heating element), target `0x00F0` = 24.0
  (same as the room target — in room mode the element target may mirror it, or be unused; open).
- Gist formula `hi*255 + lo` gives 46.6 °C for b2 current; cannot tell 255 vs 256 from this capture.
  Needs a value with high byte ≥ 1 and a known reference (e.g. element target 50 °C:
  ×256 → `01 F4`, ×255 → `01 F5`).
- Mode `7` = "schedule, room temperature" per the KTX4 gist (`0/5/6/7/8`), not MOA `0x20/0x21`.
