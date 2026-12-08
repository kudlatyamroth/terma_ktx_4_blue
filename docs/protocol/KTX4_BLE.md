# Terma KTX 4 Blue — BLE Protocol Spec

Single source of truth for how the device encodes data. Code in `protocol.py` (SPEC-003) must
match this file. Every field has a status:

- `unverified` — inherited from MOA Blue or seen once, not checked on KTX 4.
- `hypothesis` — a concrete decoding rule proposed from captures, not yet confirmed.
- `verified` — confirmed by at least two captures with different values.

## Device

| Property | Value | Status | Evidence |
| :--- | :--- | :--- | :--- |
| Advertised name | `KTX4 Blue TERMA` (match `KTX4` / `KTX 4`) | verified | owner, 2026-12-08 |
| MAC prefix | ? | unverified | |
| Pairing | passkey `123456`, MITM encryption, triggered by reading `d97352b1`; pairing mode = hold power 3–5 s (BT LED blinks slowly) | verified | owner, 2026-12-08, `docs/esphome/ktx4-pairing.yaml` |
| Connections | only **one** BLE connection at a time | verified | owner, 2026-12-08 |
| Firmware | ? | unverified | |

## GATT Services & Characteristics

Fill from a full GATT dump (SPEC-003, step 3a). The MOA values below are the starting point.

| UUID | Props | Len | Meaning | Status |
| :--- | :--- | :--- | :--- | :--- |
| `d97352b0-d19e-11e2-9e96-0800200c9a66` | service | — | Terma service (MOA) | unverified |
| `d97352b1-…` | read/write | 4 | Room temp `[cur_lo, cur_hi, tgt_lo, tgt_hi]` | unverified |
| `d97352b2-…` | read/write | 4 | Element temp `[cur_lo, cur_hi, tgt_lo, tgt_hi]` | unverified |
| `d97352b3-…` | read/write | 4 | Mode `[mode, 0, 0, 0]` | unverified |

## Field Decoding

| Field | Char | Bytes | Rule | Range | Status | Captures |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Room current | b1 | 0–1 | `uint16 LE / 10` (MOA) | ? | unverified | |
| Room target | b1 | 2–3 | `uint16 LE / 10` (MOA) | 15–30 (MOA) | unverified | |
| Element current | b2 | 0–1 | `uint16 LE / 10` (MOA) | ? | unverified | |
| Element target | b2 | 2–3 | `uint16 LE / 10` (MOA) | 30–60 (MOA) | unverified | |
| Mode | b3 | 0 | `0x00` off manual, `0x20` off, `0x21` on (MOA) | | unverified | |

## Writes

| Action | Char | Payload | Status |
| :--- | :--- | :--- | :--- |
| Set element target | b2 | `00 00 tgt_lo tgt_hi` (MOA) | unverified |
| Set room target | b1 | `00 00 tgt_lo tgt_hi` (MOA) | unverified |
| Mode on / off | b3 | `21 00 00 00` / `20 00 00 00` (MOA) | unverified |

## Change Log

- 2026-12-08: Skeleton created from the MOA implementation.
