# Capture 009: schedule uploaded from the app, heater-target schedule running

- **Date / time:** 2026-12-10 00:35:29 +01:00
- **How read:** HA debug log of v1.1.0 (raw bytes logged directly)
- **Firmware / ESPHome version:** ESPHome 2026.11.2 (SLZB-06mg24 proxy)

## Reference State (ground truth)

| What | Value | Source |
| :--- | :--- | :--- |
| Mode | schedule (heater temperature), schedule just uploaded from the app | owner (app) |
| Active schedule slot at 00:30–01:00 | **off** | owner (app schedule) |

## Log Lines (verbatim)

```
2026-12-10 00:35:29.225+01:00 DEBUG (MainThread) [custom_components.terma_moa_blue.api] Raw room: 00 d2 00 00 | element: 01 01 00 00 | mode: 08
2026-12-10 00:35:29.226+01:00 DEBUG (MainThread) [custom_components.terma_moa_blue.api] Decoded room 21.0 / 0.0 °C, element 25.7 / 0.0 °C, mode SCHEDULE_ELEMENT
```

## Raw Bytes

| Char | Hex | Note |
| :--- | :--- | :--- |
| b1 | `00 d2 00 00` | measured |
| b2 | `01 01 00 00` | measured |
| b3 | `08` | measured |

## Interpretation

- Mode `08` = schedule, heater target — first capture, matches the app source.
- **Both targets are `00 00`** (0.0 °C). The active schedule slot is "off" (owner confirmed), so in
  schedule mode the device reports target 0 for an off slot instead of the last setpoint. Element
  current 25.7 °C (cold element) fits "not heating". Seen once; a second off-slot capture verifies it.
- Room current 21.0 °C.
- Consequence for HA: a target of 0.0 must not be shown as a setpoint → treat 0 as "no active
  setpoint" (`None`) — SPEC-006 step 1.
