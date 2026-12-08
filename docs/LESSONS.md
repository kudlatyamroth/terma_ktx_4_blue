# Lessons Learned & Pitfalls

Curated knowledge base. Add an entry whenever something non-obvious cost time.

Format: **Title** — *Symptom* → *Root Cause* → *Rule / Fix* (with date and spec).

---

## 1. BLE Connection & Pairing

- **`bluetoothctl` pairing does not work for KTX 4 (2026-12-08)**
  - *Symptom:* pairing from the Linux host with `bluetoothctl` (the method in the inherited MOA docs) failed.
  - *Root Cause:* not yet known.
  - *Rule / Fix:* use the ESP32 / ESPHome path (`docs/esphome/ktx4-pairing.yaml`, SPEC-002); do not send users to `bluetoothctl` first.

- **KTX 4 only asks for the passkey when a protected characteristic is read (2026-12-08, SPEC-002)**
  - *Symptom:* an ESPHome `ble_client` connected, but no pairing / passkey request happened.
  - *Root Cause:* pairing is triggered by the device on access to an encrypted characteristic, not on connect.
  - *Rule / Fix:* during pairing keep a `ble_client` sensor reading `d97352b1`, use `io_capability: keyboard_only`, reply passkey `123456`, force `ESP_BLE_SEC_ENCRYPT_MITM` in `on_connect`. Success shows as `'Terma KTX4 Pairing Trigger' >> 0` in DEBUG logs. Remove the `ble_client` blocks afterwards before enabling the HA integration.

- **KTX 4 accepts only one BLE connection at a time (2026-12-08, SPEC-002)**
  - *Symptom:* with the pairing `ble_client` still in the ESP32 config, the HA integration could not connect.
  - *Root Cause:* the heater allows a single connection; ESPHome `ble_client` holds it permanently.
  - *Rule / Fix:* after pairing remove `ble_client` from the ESP32 and leave only the Bluetooth proxy. The integration must connect, do its work and disconnect (no persistent connection), and anything else talking to the heater (BlueLine app, a second proxy) will block it.

## 2. Protocol Decoding

- **Inherited MOA decoder gives wrong KTX 4 values (2026-12-08)**
  - *Symptom:* HA shows wrong temperatures / modes for KTX 4.
  - *Root Cause:* the decoder assumes the MOA layout (`<H` / 10, modes `0x20/0x21`); KTX 4 differs in a way not yet measured.
  - *Rule / Fix:* trust only fields marked `verified` in `docs/protocol/KTX4_BLE.md`; follow the capture loop in the `ble-protocol-decoding` skill.

## 3. Home Assistant Integration

_(empty)_

## 4. Tooling

_(empty)_
