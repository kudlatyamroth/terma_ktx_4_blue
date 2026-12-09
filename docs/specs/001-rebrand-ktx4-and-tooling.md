# SPEC-001: Rebrand MOA → KTX 4 + Python tooling

- **Status:** Draft
- **Date Created:** 2026-12-08
- **Area:** Integration code, Docs, Tooling
- **Related:** `PLAN.md` stage 1, `docs/STATUS.md`

---

## 1. Summary & Motivation

The repo is a fork of `johnfromul/terma_moa_blue`. Everything still says "MOA Blue": domain,
class names, manifest, Bluetooth matcher, docs, translations. This spec renames the integration to
`terma_ktx4_blue`, removes the parts we do not need, and adds the Python quality tooling. BLE
logic and decoding do **not** change here (that is SPEC-003).

Owner decisions (2026-12-08):
- Domain `terma_ktx4_blue`.
- Remove `HA_custom_thermostat_panel/` (built-in HA cards are enough).
- Translations: English + Polish only; others welcome as contributions.

## 2. Non-Negotiables Checklist

- [x] No decoding changes (SPEC-003 owns them).
- [x] No new BLE writes.
- [ ] Python passes `ruff` + `ty` (`just py-check`).

## 3. Affected Files

- New: `pyproject.toml`, `justfile`, `.gitignore` (add `.venv/`, `.idea/`, caches).
- Renamed: `custom_components/terma_moa_blue/` → `custom_components/terma_ktx4_blue/`.
- Modified: `const.py`, `api.py`, `coordinator.py`, `climate.py`, `sensor.py`, `config_flow.py`,
  `__init__.py`, `manifest.json`, `strings.json`, `translations/en.json`, `.icons/README.md`.
- New: `translations/pl.json`.
- Removed: `translations/cs.json`, `HA_custom_thermostat_panel/`, `pair_terma.sh`.
- Docs: `README.md`, `info.md`, `hacs.json`, `CHANGELOG.md`, `PAIRING_GUIDE.md`.
  `INSTALL.md`, `QUICKSTART.md`, `EXAMPLES.md` overlap heavily with README → merged into README
  and removed.

## 4. Technical Design

### Tooling
- `pyproject.toml`: `requires-python` = Python version required by the current Home Assistant
  release (checked in step 1); `[tool.ruff] target-version`, `[tool.ty.environment] python-version`
  set to match. Dev deps via `uv`: `homeassistant` (so `ty` can resolve imports), `bleak`,
  `bleak-retry-connector`, `pytest`.
- `justfile`: `py-check` (ruff fix + format, then ruff check + format check + ty), `py-check check`
  (report only), `test` (pytest; tests arrive in SPEC-003).

### Code
- `DOMAIN = "terma_ktx4_blue"`; classes `TermaMoaBlue*` → `TermaKtx4*`
  (`TermaKtx4Device`, `TermaKtx4Coordinator`, `TermaKtx4Climate`, `TermaKtx4Sensor`).
- One helper `device_info(coordinator)` used by climate and sensor; `model="KTX 4 Blue"`.
- Czech comments → English. Default titles `"Terma KTX 4 Blue"`.

### manifest.json
- `domain`, `name: "Terma KTX 4 Blue"`, `codeowners: ["@kudlatyamroth"]`,
  `documentation` / `issue_tracker` → `https://github.com/kudlatyamroth/terma_ktx_4_blue`,
  `loggers: ["custom_components.terma_ktx4_blue"]`, `version: "0.1.0"`.
- `bluetooth` matcher: `local_name: "KTX4*"` and `local_name: "KTX 4*"` instead of
  `local_name: "MOA Blue*"` (advertised name is `KTX4 Blue TERMA`; owner rule: a name containing
  `KTX4` or `KTX 4` is our device). `config_flow.py` manual pick uses the same rule
  (`"KTX4" in name or "KTX 4" in name`, case-insensitive).

### Docs
- README rewritten for KTX 4; credits to the original author kept; pairing section only points to
  `PAIRING_GUIDE.md` (rewritten in SPEC-002).
- `CHANGELOG.md`: new `0.1.0` fork section on top; MOA history kept under "Upstream history".
- Credits: `CREDITS.md` (added 2026-12-09) is the single place for thanks (johnfromul, the KTX4
  gist, HA forum thread). README gets a short "Credits" section linking to it; `info.md` too.
- `LICENSE`: keep `Copyright (c) 2026 johnfromul` (required by MIT) and add a line for the fork's
  changes.

## 5. Owner Measurements Needed

None (advertised name known: `KTX4 Blue TERMA`).

## 6. Verification Plan

- [ ] `just py-check` clean
- [ ] `grep -rni moa` only hits the fork origin / upstream history / credits
- [ ] hassfest + HACS green in CI
- [ ] Owner: integration installs in HA under the new domain and the device is found

## 7. Step-by-Step Checklist

- [ ] **Step 1:** ~~Tooling~~ moved to SPEC-003 step 1; here only `.gitignore` and the `.idea/` switch to the Python interpreter from `.venv`.
- [ ] **Step 2:** Rename directory, domain, classes, `device_info` helper, comments to English.
      Also update `custom_components.terma_moa_blue` imports in `tests/`.
- [ ] **Step 3:** `manifest.json`, `hacs.json`, `strings.json`, `en.json`, new `pl.json`, remove `cs.json`.
- [ ] **Step 4:** Remove `HA_custom_thermostat_panel/`, `pair_terma.sh`; merge INSTALL / QUICKSTART /
      EXAMPLES into README.
- [ ] **Step 5:** Rewrite `README.md`, `info.md`, `CHANGELOG.md`.
- [ ] **Step 6:** Full verification, LESSONS + STATUS update.

## 8. Retro

- **Obstacles:**
- **Root cause & solution:**
- **Entries added to `docs/LESSONS.md`:**
