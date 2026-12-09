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
| Room current | b1 | 0–1 | `uint16 BE / 10` (×256 vs gist ×255 open) | ? | hypothesis | 001 |
| Room target | b1 | 2–3 | `uint16 BE / 10` | 15–29.9 (gist) | hypothesis (001 matches owner's 24 °C) | 001 |
| Element current | b2 | 0–1 | `uint16 BE / 10` | ? | hypothesis | 001 |
| Element target | b2 | 2–3 | `uint16 BE / 10`; in room mode reads same as room target? | 29.9–59.8 (gist) | hypothesis | 001 |
| Mode | b3 | 0 | `0` off, `5` manual room, `6` manual element, `7` schedule room, `8` schedule element (gist) | | hypothesis (001: `7`) | 001 |

## Writes

| Action | Char | Payload | Status |
| :--- | :--- | :--- | :--- |
| Set element target | b2 | `00 00 tgt_lo tgt_hi` (MOA) | unverified |
| Set room target | b1 | `00 00 tgt_lo tgt_hi` (MOA) | unverified |
| Mode on / off | b3 | `21 00 00 00` / `20 00 00 00` (MOA) | unverified |

## External Sources & Competing Hypotheses

None of these is verified on our device. Captures decide.

| Source | Says | Notes |
| :--- | :--- | :--- |
| Inherited MOA code (this repo) | temps `uint16 LE / 10`, `[cur, tgt]`; mode `0x00` / `0x20` off, `0x21` on; mode payload 4 bytes | what HA runs today; room + target values are wrong on KTX 4 |
| [Gist "Terma KTX 4 to MQTT"](https://gist.github.com/mantasindrasius/338a272f217fad2f3064de68cf5b17a9) (ESP-IDF C, explicitly **KTX4**) | temps `[cur_hi, cur_lo, tgt_hi, tgt_lo]`, `(hi*255 + lo) / 10` (multiplier 255, not 256); write `00 00 v/255 v%255`; mode **1 byte**: `0` off, `5` manual room, `6` manual element, `7` schedule room, `8` schedule element; on = write target, wait 1 s, write mode; clamps room 15.0–29.9, element 29.9–59.8 | pairing matches ours: MITM, passkey `123456`; auth fail reason `0x50` = wrong PIN |
| [HA forum thread, post 41](https://community.home-assistant.io/t/terma-blue-line-bluetooth-radiators-and-heating-elements/81325/41) | the `*255` big-endian lambda gave nonsense (3315.1, 1173.1); little-endian `*256` gave plausible 38.6 / 30.2 | AI-suggested fix, user reported "more correct"; author of that ESPHome repo (Andrew-a-g/terma-moa-blue-esphome) says the repo is outdated |
| Same thread, posts 29/36/38 | persistent connection works much better than connect-per-poll | relevant for SPEC-004 |

Open questions the first captures must answer: byte order (LE vs `hi*255`), which pair is current vs target,
and whether modes are `0/5/6/7/8` (gist, KTX4) or `0x20/0x21` (MOA code).

## Change Log

- 2026-12-08: Skeleton created from the MOA implementation.
- 2026-12-09: Capture 001 → temps big-endian (room target matches owner's 24 °C), mode 7; MOA LE decoding rejected.
