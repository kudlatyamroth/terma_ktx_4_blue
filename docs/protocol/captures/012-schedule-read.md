# Capture 012: first weekly schedule read from the heater

- **Date / time:** 2026-12-10 22:27:09–22:27:11 (+01:00), Thursday
- **How read:** HA debug log, SPEC-005 A2 build (first read, no cache yet)
- **Firmware / ESPHome version:** HA 2026.12.1, proxy ESPHome 2026.11.2

## Reference State (ground truth)

| What | Value | Source |
| :--- | :--- | :--- |
| Mode | schedule room (`07`) | b3 |
| Targets | b1/b2 targets `00 00` (outside a schedule block at 22:26) | b1, b2 |
| Program in the app | Mon–Fri 07–22, Sat–Sun 07–23, room 24 °C — **matches** (owner, 2026-12-10, S1) | app |

## Raw Bytes

- b1 `00 e4 00 00`, b2 `01 45 00 00`, b3 `07`, b4 `00 00 d3 d8 00 00 b4 b0`, b5 `04 16 1a`, b6 `00 00`.
- b7 (early start): `00`.
- 34 frames from `d973f2e2`: `tests/fixtures/captures/012-schedule-frames.txt` (verbatim from the log).
  First: `dd 01 22 00 00 00 00 00 00 00 00 00 00 93 e0`.

## What Changed vs Previous Capture

First schedule read (34 × request `BB n 22 crc` → read).

## Interpretation

- Read frames are `DD n 22 <10 slot bytes> crc_hi crc_lo`: header **`0xDD`** (upload frames
  use `0x55`), packet numbers 1..34 in order, **CRC-16/CCITT-FALSE over bytes 0–12 valid in all
  34 frames**.
- Decoded program: Mon–Fri 07:00–22:00 room 24 °C, Sat–Sun 07:00–23:00 room 24 °C, rest off
  (slot byte `0x18` = room 24 °C).
- Consistent with the mode: Thursday 22:26 is outside the 07:00–22:00 block → schedule mode with
  targets `00 00` (as in capture 009).
