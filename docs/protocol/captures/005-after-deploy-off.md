# Capture 005: first read with v1.1.0 (heater off)

- **Date / time:** 2026-12-09 22:32:33 +01:00
- **How read:** HA debug log of v1.1.0 (raw bytes logged directly, no reconstruction)
- **Firmware / ESPHome version:** ESPHome 2026.11.2 (SLZB-06mg24 proxy)

## Reference State (ground truth)

| What | Value | Source |
| :--- | :--- | :--- |
| Mode | **off** (since capture 004, ~1 h) | owner |
| Room target | 24 °C before switch-off (004) | owner |
| Room actual | ? | — |

## Log Lines (verbatim)

```
2026-12-09 22:32:33.353+01:00 DEBUG (MainThread) [custom_components.terma_moa_blue.api] Raw room: 00 d4 00 f0 | element: 01 0f 00 f0 | mode: 00
2026-12-09 22:32:33.354+01:00 DEBUG (MainThread) [custom_components.terma_moa_blue.api] Decoded room 21.2 / 24.0 °C, element 27.1 / 24.0 °C, mode OFF
2026-12-09 22:32:33.368+01:00 DEBUG (MainThread) [custom_components.terma_moa_blue.coordinator] Finished fetching terma_moa_blue data in 0.300 seconds (success: True)
```

## Raw Bytes

| Char | Hex | Note |
| :--- | :--- | :--- |
| b1 | `00 d4 00 f0` | measured |
| b2 | `01 0f 00 f0` | measured |
| b3 | `00` | measured: **1 byte**, not 4 as in the MOA code |

## What Changed vs Previous Capture

Nothing on the device; ~1 h later, new integration version deployed.

## Interpretation

- Mode payload length is 1 byte (first direct read). Matches the gist (1-byte mode write).
- Room current 21.2 °C: room cooled after switch-off (24.0 in 004). Plausible.
- Room target stays 24.0 while off (2nd capture of this behavior).
- Element current 27.1 °C: cooled from 52.3. Plausible.
- v1.1.0 decoding matches the rules in `KTX4_BLE.md`; read cycle 0.3 s.
