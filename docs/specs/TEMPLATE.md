# SPEC-NNN: [Title]

- **Status:** Draft | Approved | In Progress | Complete
- **Date Created:** YYYY-MM-DD
- **Area:** [Integration code | Protocol | Docs | ESPHome | Tooling]
- **Related:** `PLAN.md`, `docs/STATUS.md`, captures, issues

---

## 1. Summary & Motivation

*What changes and why, in 1–3 paragraphs.*

## 2. Non-Negotiables Checklist

- [ ] Decoding changes are backed by `docs/protocol/KTX4_BLE.md` and capture fixtures.
- [ ] No new BLE write before the matching read is `verified`; writes do read-back.
- [ ] Owner measurement steps are written out explicitly (what to set, what to record).
- [ ] Python passes `ruff` + `ty` (`just py-check`).

## 3. Affected Files

- `custom_components/...`
- `docs/...`
- `tests/...`

## 4. Technical Design

### Protocol / Byte Layout (if applicable)
*Characteristic UUID, byte offsets, endianness, scale, status (link to captures).*

### Code
*Functions, dataclasses, entity changes.*

### Docs / User-Facing Changes
*README, pairing guide, translations.*

## 5. Owner Measurements Needed (if applicable)

| # | Set device to | Record |
| :--- | :--- | :--- |
| 1 | | |

## 6. Verification Plan

- [ ] `just py-check`
- [ ] `just test`
- [ ] hassfest + HACS (CI)
- [ ] Deployed to HA, values compared with device (new capture file)

## 7. Step-by-Step Checklist

- [ ] **Step 1:**
- [ ] **Step 2:**
- [ ] **Step N:** Full verification, LESSONS + STATUS update.

## 8. Retro

- **Obstacles:**
- **Root cause & solution:**
- **Entries added to `docs/LESSONS.md`:**
