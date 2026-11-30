# AGENTS.md — Pixel Pond (ESP32-32E / E32R40T & Android High-DPI)

Derived from `Denberg28/Agents_md/blob/main/AGENTS.md` (v1.4, 17 Nov 2026) with project-specific firmware and Android rules for **Pixel Pond** (formerly Digital Aquarium).

## Project context and boundaries

- **Repository**: `https://github.com/Denberg28/pixel-pond`
- **Target hardware**: LAFVIN / LCDWIKI 4.0" 320x480 resistive touch display with **ESP32-WROOM-32E** (E32R40T, ST7796S SPI LCD, XPT2046 SPI touch on shared HSPI, 4 MB Flash, 520 KB SRAM, no PSRAM).
- **Primary architecture**:
  - `include/board_config.h`: Single authoritative source for GPIO pins, SPI frequencies, backlight PWM, and hardware timers.
  - `include/aquarium_config.h`: Single authoritative source for tank dimensions, theme colors, touch feeding zone, entity pool limits, and physics tuning.
  - `lib/aquarium_core/`: Pure C++17 simulation, fish AI, touch debounce filter, species catalog, and CRC32 save schema with zero Arduino/ESP32 dependencies.
  - `src/`: ESP32-32E hardware integration (LovyanGFX driver, band-buffered renderer, NVS local storage, Serial CLI, Task Watchdog).
  - `test/test_aquarium_core/`: Native Unity unit, behavior, regression, and endurance tests.

## Engineering rules

1. **Preserve hardware safety and resource budgets**:
   - ESP32-32E has no PSRAM. Never allocate a full-screen 480x320 RGB565 framebuffer (~307 KB); keep rendering band-buffered (`480 x BAND_HEIGHT`, currently ~30 KB) with fixed-size static entity pools and zero runtime `new`/`malloc` in `loop()`.
   - ST7796S and XPT2046 share HSPI (GPIO 12/13/14). Keep `bus_shared = true`, `use_lock = true`, and touch SPI clock <= 2.5 MHz.
   - Keep `PIN_AUDIO_AMP_EN` (GPIO 4) driven HIGH and common-anode RGB LED pins (GPIO 22/16/17) driven HIGH at boot unless explicitly requested.
   - Keep the ESP32 Task Watchdog Timer enabled in normal operation (`WDT_TIMEOUT_SEC = 8`). Only pause WDT during interactive touch calibration and re-attach immediately afterward.
2. **Code organization and manual edits**:
   - Group authored code into coherent, paragraph-like sections separated by blank lines with searchable headings (`Hardware — ...`, `UI — ...`, `Input — ...`, `Simulation — ...`, `Storage — ...`).
   - Keep one authoritative definition per setting in `include/board_config.h`, `include/aquarium_config.h`, or `lib/aquarium_core/aquarium_catalog.h`.
   - Whenever a user-tunable setting changes, update `docs/CODE_EDIT_GUIDE.md` in the same commit.
3. **Minimal structure and compatibility**:
   - Keep `lib/aquarium_core/` free of Arduino/ESP headers so `pio test -e native` always exercises the real simulation and save-schema code.
   - Preserve `AquariumSaveData` schema compatibility (`SAVE_SCHEMA_VERSION`) and CRC32 fallback recovery. Any schema bump must include explicit migration or safe reset behavior.
   - Do not add speculative Wi-Fi/marketplace networking or fake UI controls until the marketplace milestone is explicitly scheduled; preserve the `unlockSpecies()` / `addFish()` local boundary.
4. **Verification and honest release gating**:
   - Required checks before any release candidate:
     - `pio test -e native` (Gate A/B/C/D: compiles with `-Wall -Wextra -Werror`, all tests pass)
     - `pio run -e esp32_e32r40t` (Gate A: real ESP32-32E firmware compiles and links cleanly within Flash/SRAM limits)
   - Required before **stable** release (Gate E — HIL):
     - Physical validation on LAFVIN / E32R40T hardware following `docs/TESTING.md`.
   - Never claim stable readiness without observed hardware test evidence; missing HIL permits at most a clearly labeled **test candidate / prerelease** (`-rc.N`).
   - Record check results honestly using **PASS**, **FAIL**, **NOT TESTED**, **BLOCKED**, or **N/A** (with reason) and label evidence level (**reviewed**, **build verified**, **simulator tested**, **hardware tested**, **field validated**).
5. **Delivery and rollback**:
   - Package versioned firmware binaries with SHA-256 checksums tied to commit SHA.
   - Never reuse published release tags or hide regressions. Keep rollback steps current in `README.md` and `CHANGELOG.md`.
