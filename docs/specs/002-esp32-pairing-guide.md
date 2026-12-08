# SPEC-002: ESP32 / ESPHome pairing guide

- **Status:** Draft
- **Date Created:** 2026-12-08
- **Area:** Docs, ESPHome
- **Related:** `PLAN.md` stage 2, `docs/esphome/ktx4-pairing.yaml`

---

## 1. Summary & Motivation

The inherited guide pairs with `bluetoothctl`, which did not work for the KTX 4. What worked
(owner, 2026-12-08) is a one-time pairing from an ESP32 running ESPHome, after which the ESP32's
`ble_client` config is removed and the Terma integration in HA talks to the device through the ESP32.

How it works, as observed:
1. `esp32_ble: io_capability: keyboard_only` + `on_passkey_request` → `passkey_reply: 123456`.
2. `on_connect` forces MITM encryption (`esp_ble_set_encryption(..., ESP_BLE_SEC_ENCRYPT_MITM)`).
3. **Key:** a `ble_client` sensor that reads characteristic `d97352b1`. Reading a protected
   characteristic is what triggers the passkey request; without it the device never asks to pair.
4. Success = with `logger: level: DEBUG`, a line like
   `[S][sensor]: 'Terma KTX4 Pairing Trigger' >> 0`.
5. Remove the `ble_client` / `sensor` blocks, reflash, enable the Terma integration in HA.

## 2. Non-Negotiables Checklist

- [x] No code changes, no BLE writes.
- [ ] Every claim in the guide is either observed by the owner or marked as an assumption.

## 3. Affected Files

- `docs/esphome/ktx4-pairing.yaml` (done: owner's YAML, MAC via `substitutions`)
- `docs/esphome/README.md` → full guide
- `PAIRING_GUIDE.md` → short version pointing to `docs/esphome/`
- `README.md` "Setup" section
- `docs/LESSONS.md`

## 4. Technical Design

Guide outline:
1. Requirements: ESP32 with ESPHome, reachable from HA; KTX 4 in range.
2. Put the KTX 4 into pairing mode: hold power ~3–5 s until the Bluetooth LED blinks slowly.
3. Merge `ktx4-pairing.yaml`, set MAC, flash.
4. Watch logs: passkey request → MITM line → sensor value `>> 0` = paired.
5. Remove the pairing blocks, reflash. Bond is kept by the ESP32.
6. Add the integration in HA.
7. Troubleshooting: no passkey request (sensor missing / wrong UUID), `bluetoothctl` note,
   re-pairing (how to clear the bond on the ESP32).

## 5. Owner Answers (2026-12-08)

| # | Question | Answer |
| :--- | :--- | :--- |
| 1 | Config that stays after pairing? | Active Bluetooth proxy. Owner's ESP32 is an **SMLIGHT SLZB-06mg24** running the vendor ESPHome package `github://smlight-dev/slzb-06-fw-esphome/configs/bt.yaml` (Bluetooth-only); the pairing blocks were merged into that node temporarily. Guide must cover both: SLZB-06 and a plain ESP32 with `bluetooth_proxy: active: true`. |
| 2 | Pairing mode on KTX 4? | Hold the **power button ~3–5 s**; the **Bluetooth LED starts blinking slowly**. |
| 3 | Why remove `ble_client`? | The heater accepts **only one connection at a time**; `ble_client` keeps it open, so the HA integration cannot connect. |
| 4 | ESPHome version | **2026.11.2** |
| 5 | Advertised name | **`KTX4 Blue TERMA`** — match names containing `KTX4` or `KTX 4`. |

## 6. Verification Plan

- [ ] Owner reads the guide and confirms it matches what they did.
- [ ] Optional: owner re-pairs from scratch following only the guide.

## 7. Step-by-Step Checklist

- [x] **Step 1:** Save the working YAML (`docs/esphome/ktx4-pairing.yaml`).
- [ ] **Step 2:** Write `docs/esphome/README.md` with the owner's answers.
- [ ] **Step 3:** Shorten `PAIRING_GUIDE.md`, update README "Setup" (after SPEC-001 step 5).
- [ ] **Step 4:** LESSONS + STATUS update.

## 8. Retro

- **Obstacles:**
- **Root cause & solution:**
- **Entries added to `docs/LESSONS.md`:**
