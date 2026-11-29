# Changelog

All notable changes to **Digital Aquarium** are documented in this file.
This project follows semantic versioning (`MAJOR.MINOR.PATCH[-rc.N]`).

## [0.1.0-rc.1] — 2026-11-28 (Test Candidate / Prerelease)

### Added
- Portable C++17 aquarium simulation core (`lib/aquarium_core/`):
  - Minimalist luminous starter fauna (**Neon Drift** cyan rib-fish and **Ember Tetra** warm coral companion) plus marketplace-ready catalog entries (**Moon Jelly**, **Jade Loach**).
  - Tap-to-feed physics (3–5 amber pellets with gentle water drift, sinking, fish pursuit, eating bubble pop, satiety shimmer, and clean floor dissolution).
  - Lower-tank water ripple interaction and ambient swaying kelp bubble generator.
  - Deterministic hardware-seeded `xorshift32` PRNG and fixed bounded entity pools (zero runtime heap churn).
  - Resistive touch debouncer, bounds/fault filter, cooldown guard, and upper feeding-zone classifier (`TouchFilter`).
  - CRC32-validated local NVS save schema (`AquariumSaveData` v1) with safe fallback recovery.
- ESP32-32E hardware firmware (`src/`) for **LAFVIN / LCDWIKI 4.0" 320x480 E32R40T (ST7796S + XPT2046)**:
  - LovyanGFX shared-HSPI display & touch configuration (`include/board_config.h`, `src/display_driver.h`).
  - Flicker-free band-buffered neon vector renderer (`480x32` RGB565 sprite, ~30 KB SRAM) with 10-band dirty tracking.
  - Interactive 4-corner touch calibration (3s `BOOT` button hold or Serial `cal`) persisted to NVS.
  - `BOOT` button short-press feeding fallback, safe boot output init (speaker muted, bright RGB LED off), ESP32 Task Watchdog Timer (`8 s`), and non-blocking 115200 baud Serial CLI.
- Reproducible PlatformIO setup (`platformio.ini`), native Unity unit/regression/endurance test suite (`test/test_aquarium_core/`), GitHub Actions CI workflow (`.github/workflows/ci.yml`), and full documentation (`README.md`, `AGENTS.md`, `docs/`).

### Verification Status
- **Native unit, behavior, recovery & 10-minute endurance tests**: PASS (7/7 tests, `-Wall -Wextra -Werror`).
- **ESP32-32E firmware build**: Build verified (see `docs/TESTING.md` for exact binary size and SHA-256).
- **Hardware-in-the-Loop (HIL)**: **BLOCKED** (target board not connected to build VM). Eligible as **Test Candidate / Prerelease**, not Stable Release.

### Rollback
- To revert to factory demo or a previous firmware release, flash the prior version's `firmware.bin` via `esptool.py` or `pio run -e esp32_e32r40t -t upload` from the previous git tag. If NVS state needs clearing, send `reset_save` over 115200 baud Serial or run `pio run -e esp32_e32r40t -t erase`.
