---
name: spec-driven-workflow
description: Spec-Driven Development workflow, status tracking and lessons capture for the Terma KTX 4 Blue integration. Use when starting any feature, refactor, protocol change or docs rewrite, and when closing a task.
---

# Spec-Driven Workflow

## 1. Before Implementation

1. Read `docs/STATUS.md`, `docs/LESSONS.md` and the relevant `PLAN.md` stage.
2. Find the spec in `docs/specs/NNN-<slug>.md` or create it from `docs/specs/TEMPLATE.md`.
   A spec is a concrete plan: exact files, byte layouts (linked to `docs/protocol/KTX4_BLE.md`),
   owner measurement steps, verification commands, step checklist.
3. **Approval gate:** present a new or changed spec and wait for explicit owner approval.
   If the owner says to run an approved spec (or a step of it), proceed.

## 2. Execution — One Step per Turn

1. Do exactly one checklist step (one atomic unit).
2. Verify: `just py-check`, `just test` (once SPEC-001 adds them).
3. Tick the step (`- [x]`) in the spec.
4. Stop with a short summary and a proposed commit message. Do not commit unless asked.

If a step needs the hardware, write the exact measurement instructions (what to set, what to
record, where to paste it) and stop. Never invent device output.

## 3. Closing a Spec

1. Full verification suite passes; CI (hassfest, HACS) expected green.
2. Fill the Retro section of the spec.
3. Add non-obvious pitfalls to `docs/LESSONS.md` (Symptom → Root Cause → Rule / Fix, with date and spec number).
4. Update `docs/STATUS.md` (status + Completed list) and tick the stage in `PLAN.md`.
