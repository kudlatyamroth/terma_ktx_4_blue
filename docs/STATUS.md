# Project Status

Single source of truth for progress. Roadmap: `PLAN.md`.

| Spec | Title | Status |
| :--- | :--- | :--- |
| — | Harness (AGENTS.md, docs, skills) | ✅ Complete (2026-12-08) |
| SPEC-001 | Rebrand MOA → KTX 4 + Python tooling | 🔄 In Progress — steps 1–3/6 done (tooling, protocol.py + golden tests, api.py read-only) |
| SPEC-002 | ESP32 / ESPHome pairing guide | 📝 Draft, owner answers collected, awaiting approval |
| SPEC-003 | KTX 4 read decoding + raw diagnostics (read-only) — runs before SPEC-001 | 🔄 In Progress — steps 1–3/6 done (tooling, protocol.py + golden tests, api.py read-only) |
| SPEC-004 | Stability and HA modernization | 📝 Not started |

## Known Facts About the Hardware

- Pairing with `bluetoothctl` on the owner's machine did **not** work.
- One-time pairing from an ESP32 (ESPHome `ble_client`, passkey `123456`, MITM) **did** work; see `docs/esphome/ktx4-pairing.yaml`. After pairing the `ble_client` blocks were removed and the HA Terma integration connected.
- Advertised name `KTX4 Blue TERMA`; pairing mode = hold power 3–5 s (BT LED blinks slowly); only one BLE connection at a time.
- Owner's proxy: SMLIGHT SLZB-06mg24 with the vendor ESPHome Bluetooth package, ESPHome 2026.11.2.
- Room temperature and target temperature in HA are wrong with the inherited MOA decoder (exact values: first capture in SPEC-003).

## Owner Decisions

- 2026-12-08: domain `terma_ktx4_blue`; drop `HA_custom_thermostat_panel/`; translations EN + PL only.

## Completed

- 2026-12-08: Harness set up (AGENTS.md, CLAUDE.md, STATUS, LESSONS, spec template, protocol spec skeleton, skills).
