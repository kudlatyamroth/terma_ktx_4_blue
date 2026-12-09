# SPEC-003: KTX 4 read decoding + raw diagnostics (read-only)

- **Status:** Complete (2026-12-10) — step 6 code is tested but not yet deployed; it ships with the next deploy
- **Date Created:** 2026-12-09
- **Area:** Integration code, Protocol, Tooling
- **Related:** `PLAN.md` stage 3, `docs/protocol/KTX4_BLE.md`, capture 001
- **Order:** runs **before** SPEC-001 (owner wants correct values in HA first). The domain stays
  `terma_moa_blue` for now; the rename comes in SPEC-001.

---

## 1. Summary & Motivation

Capture 001 showed the inherited MOA decoder reads KTX 4 temperatures in the wrong byte order
(room 6067.2 °C instead of 23.7 °C) and uses MOA mode values (`0x20/0x21`) instead of the KTX4
modes `0/5/6/7/8`. This spec fixes **reads only**:

- temperatures as `uint16` big-endian / 10;
- modes `0, 5, 6, 7, 8` (capture 001: `7` = schedule, room temperature, confirmed by the owner);
- raw hex of every characteristic as diagnostic sensors, so further captures need no HA restart
  and no code change;
- a pure `protocol.py` with golden tests from captures.

**Writes are disabled** in this spec (Non-Negotiable 4): the current payloads (`0x20/0x21`, LE
temperatures) are wrong for KTX 4. Correct writes come in a later spec once reads are `verified`.

## 2. Non-Negotiables Checklist

- [x] Decoding follows `docs/protocol/KTX4_BLE.md` (hypotheses from capture 001) with fixtures.
- [x] No new BLE writes; existing writes are blocked.
- [x] Owner measurement steps written out (section 5).
- [ ] Python passes `ruff` + `ty` (`just py-check`).

## 3. Affected Files

- New: `pyproject.toml`, `justfile`, `uv.lock` (tooling, moved here from SPEC-001 step 1).
- New: `custom_components/terma_moa_blue/protocol.py`.
- New: `tests/test_protocol.py`, `tests/test_api.py`, `tests/fixtures/captures/001-baseline.json`, `002-room-target-30.json`, `003-manual-room-30.json`, `004-off.json`.
- Modified: `custom_components/terma_moa_blue/api.py`, `const.py`, `climate.py`, `sensor.py`,
  `manifest.json` (version bump), `strings.json` / `translations/en.json` (new sensor names if needed).
- Docs: `docs/protocol/KTX4_BLE.md`, `docs/STATUS.md`, `docs/LESSONS.md`, `PLAN.md`.

## 4. Technical Design

### Tooling
- `pyproject.toml`: `requires-python` per current Home Assistant (checked in step 1),
  `[tool.ruff]` / `[tool.ty]` targets matching; dev deps via `uv`: `homeassistant`, `bleak`,
  `bleak-retry-connector`, `pytest`.
- `justfile`: `py-check` (ruff fix + format, then ruff check, format check, ty), `py-check check`
  (report only), `test` (pytest).

### `protocol.py` (no Home Assistant imports)
```python
class KtxMode(IntEnum):
    OFF = 0
    MANUAL_ROOM = 5
    MANUAL_ELEMENT = 6
    SCHEDULE_ROOM = 7
    SCHEDULE_ELEMENT = 8

@dataclass(frozen=True)
class TemperaturePair:
    current: float
    target: float

def decode_temperature_pair(data: bytes) -> TemperaturePair  # bytes 0-1 / 2-3, uint16 BE / 10
def decode_mode(data: bytes) -> KtxMode | None              # byte 0; unknown -> None
```
- Too short payload → `ValueError` (caller logs and keeps the previous value).
- Multiplier 256 (standard BE): capture 002 (`01 2C` = 30.0 = app) supports it over the gist's 255.

### `api.py`
- Keep transport as is; after each read store `self.raw[<char>] = bytes` and log
  `"%s raw: %s", name, data.hex(" ")` at debug level.
- Use `protocol.py` decoders; `mode` becomes `KtxMode | None`.
- `set_room_temperature`, `set_element_temperature`, `set_mode`, `turn_on`, `turn_off` raise
  `HomeAssistantError("Writes are disabled until the KTX 4 write protocol is verified")`
  without touching the device.

### Entities
- `climate.py`: `hvac_mode` = `HEAT` when the mode belongs to that entity (room: `5`, `7`;
  element: `6`, `8`), else `OFF`. `async_set_temperature` / `async_set_hvac_mode` surface the
  error above. Attributes: `ktx_mode` (enum name).
- `sensor.py`: existing temperature sensors use the new values; `operating_mode` shows the
  `KtxMode` name (or `unknown_<n>`). New diagnostic sensors (`EntityCategory.DIAGNOSTIC`,
  enabled by default): `raw_room` (b1), `raw_element` (b2), `raw_mode` (b3), value = hex string.

### `const.py`
- Remove MOA `OperatingMode`; limits from the gist as `hypothesis`: room 15.0–29.9,
  element 29.9–59.8 (only used for UI ranges now).

### Tests
- Fixture `001-baseline.json`:
  `b1 "00ed00f0" → 23.7 / 24.0`, `b2 "01d300f0" → 46.7 / 24.0`, `b3 "07" → SCHEDULE_ROOM`; `002-room-target-30.json`: `b1 "00ed012c" → 23.7 / 30.0`, `b2 "01f4012c" → 50.0 / 30.0`; `003-manual-room-30.json`: `b1 "00ef012c" → 23.9 / 30.0`, `b2 "0213012c" → 53.1 / 30.0`, `b3 "05" → MANUAL_ROOM`; `004-off.json`: `b1 "00f000f0" → 24.0 / 24.0`, `b2 "020b00f0" → 52.3 / 24.0`, `b3 "00" → OFF`.
- Tests: decode of each fixture, short payload error, unknown mode → `None`.

## 5. Owner Measurements Needed

| # | When | Set device to | Record |
| :--- | :--- | :--- | :--- |
| A | after deploy | nothing (current schedule) | HA values + raw sensors vs app (room actual, room target) |
| B | after A | disable the HA integration (no restart), in the app set **manual element mode, target 50 °C**, re-enable integration | raw `b2` target (expect `01 f4`) and `b3` (expect `06`) |

Letters, not numbers: each becomes the next free capture number when recorded.
Done before the spec (old LE logs, rebuilt bytes): 001 (target 24), 002 (target 30, supports ×256,
room target `verified`), 003 (mode `5` = app "custom"), 004 (mode `0` = off; mode decoding `verified`
for 0/5/7). After B the element target in element mode and mode `6` move to `verified`.

## 6. Verification Plan

- [ ] `just py-check`
- [ ] `just test`
- [ ] hassfest + HACS (CI)
- [ ] Owner deploys (copy `custom_components/terma_moa_blue/` to HA or HACS redownload from the
      fork), restarts HA once, records capture 002

## 7. Step-by-Step Checklist

- [x] **Step 1:** Tooling (`pyproject.toml` with `requires-python >=3.14.2`, `justfile`, `uv.lock`);
      ruff format + safe autofixes on existing code (unused imports, import order,
      `collections.abc.Callable`). Left for later steps: ruff `BLE001` ×3 (`api.py`, step 3),
      `RUF012` (`climate.py`, step 4) and 26 `ty` diagnostics (all files, steps 3–4).
- [x] **Step 2:** `protocol.py` + fixtures 001–004 + tests (`just test`: 17 passed).
- [x] **Step 3:** `api.py`: raw bytes (`device.raw`) + debug hex log, protocol decoders, writes
      blocked (`HomeAssistantError`), device typed as `BLEDevice`, blind `except Exception` replaced
      by `(BleakError, TimeoutError, OSError)`. Dev deps gained HA's bluetooth/usb/hassio
      requirements so tests import the real package. `tests/test_api.py` (24 tests total).
- [x] **Step 4:** `const.py` (MOA `OperatingMode` removed, `MODEL = "KTX 4 Blue"`), new `entity.py`
      (shared base + `DeviceInfo`), `climate.py` / `sensor.py` rewritten to set `_attr_*` on each
      coordinator update (HA 2026.12 makes `current_temperature` / `target_temperature` final →
      `native_*`), raw diagnostic sensors, mode sensor fixed for `OFF` (= 0), `config_flow.py` on
      `ConfigFlowResult` + `probatio` (HA dropped voluptuous typing) and name match incl. `KTX4`,
      `manifest.json` `1.1.0`, `hacs.json` minimum HA `2026.12.0`. `tests/test_entities.py`;
      `just py-check` fully clean, 30 tests.
- [x] **Step 5:** Owner deploys, capture A → update `KTX4_BLE.md`. Done: capture 005 (heater off,
      mode payload is 1 byte). Log check: no warnings/errors after restart (owner, 2026-12-09).
      Also check the HA log after restart: no warnings from `custom_components.terma_moa_blue`
      (1.0.21 logged deprecated `_attr_temperature_unit` / `current_temperature` /
      `target_temperature`, fixed in step 4).
- [x] **Step 6 (amended + approved 2026-12-09):** captures 006–008 showed that b1 and b2 both
      report the **one active setpoint** (the other characteristic just mirrors it). Entities:
      - Room climate / "Target Room Temperature": target only in room modes (`5`, `7`), else `None`.
      - Element climate / "Target Element Temperature": target only in element modes (`6`, `8`), else `None`.
      - Off (`0`): `None` on both (the device still reports the last setpoint, but the app hides
        it and it is not active).
      - Raw sensors stay unchanged (full bytes).
      Implemented via `device.room_setpoint` / `device.element_setpoint`; tests from 004, 007, 008
      (46 tests). Mode `8` confirmed from the official app source instead of a capture (owner
      decision 2026-12-10, `APP_ANALYSIS.md`); element current stays `hypothesis`.

## 8. Retro

- **Obstacles:** the inherited MOA decoder was wrong in byte order, mode values and mode length;
  HA 2026.12 changed the climate/config-flow APIs; importing the package in tests needed HA's
  bluetooth/usb/hassio requirements; b1 and b2 targets mirror each other depending on the mode.
- **Root cause & solution:** rebuilt raw bytes from the old LE logs (lossless) → 4 captures before
  any code change; pure `protocol.py` + fixtures per capture; raw diagnostic sensors so later
  captures needed no restart; app decompilation confirmed ×256 (app writes) and the mode table.
- **Entries added to `docs/LESSONS.md`:** big-endian temps, debug logging without restart, phone vs
  HA single connection, HA 2026.12 `native_*` / `probatio` / frozen descriptions, RUF012 vs ty,
  test imports, Python version in `pyproject.toml`.
