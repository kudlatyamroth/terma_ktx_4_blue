# Capture 013: schedule read from the Refresh Schedule button

- **Date / time:** 2026-12-10 22:32:33–22:32:34 (+01:00), Thursday
- **How read:** HA debug log, SPEC-005 A2 build with the `0xDD` read header; read started by the
  **Refresh Schedule** button (after a redeploy, which did **not** trigger a read: cache loaded)
- **Firmware / ESPHome version:** HA 2026.12.1, proxy ESPHome 2026.11.2

## Raw Bytes

- b1 `00 e2 00 00`, b2 `01 39 00 00`, b3 `07`, b7 `00`.
- 34 schedule frames: **identical byte for byte** to capture 012
  (`tests/fixtures/captures/012-schedule-frames.txt`).

## What Changed vs Previous Capture

Nothing in the program; 5 minutes later, new build, read forced by the button.

## Interpretation

- No layout warning: all 34 frames match `DD n 22 <10 slots> crc` with valid CRC → read-frame
  layout **verified** (012 + 013, 34 distinct frames each).
- Whole poll with the schedule read: 2.4 s.
- A2 behaviour confirmed: cache survives a restart (no read after redeploy), the button forces a
  read and updates "Schedule Last Read".
