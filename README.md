# Digital Aquarium (ESP32-32E 4.0" Touchscreen)

A calm, lively, glowing minimalist desktop aquarium for the **LAFVIN / LCDWIKI 4.0" 320×480 ESP32-32E (E32R40T)** touchscreen display. Tap the upper part of the screen to drop glowing amber food pellets and watch your fish swim up to eat; tap the lower tank for gentle water ripples.

Built with a pure C++17 simulation core, flicker-free band-buffered LovyanGFX rendering (~30 KB SRAM, no PSRAM required), local NVS persistence with CRC32 integrity recovery, and a data-driven fauna catalog ready for a future Wi-Fi marketplace.

---

## Hardware Compatibility

| Parameter | Supported Target |
| --- | --- |
| Board | LAFVIN / LCDWIKI 4.0" ESP32-32E Display Module (`E32R40T`) |
| MCU | ESP32-WROOM-32E (dual-core 240 MHz, 4 MB Flash, 520 KB SRAM, no PSRAM) |
| Display | 4.0" 320×480 TFT LCD, Sitronix **ST7796S** (4-wire SPI, landscape `480×320`) |
| Touch | **XPT2046** resistive touchscreen sharing HSPI (`GPIO 12/13/14`, `TOUCH_CS = 33`, `IRQ = 36`) |
| USB Bridge | CH340 USB-C (`115200` baud serial monitor, `921600` baud flash) |

Full pin allocation and electrical notes live in [`include/board_config.h`](include/board_config.h) and [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

---

## Quick Start (Build, Test, and Flash)

### Prerequisites
- Python 3.10+ and [PlatformIO Core](https://platformio.org/install/cli) (`pip install platformio==6.2.0`)
- USB-C data cable connected to the ESP32-32E board (CH340 driver installed on Windows/macOS if needed)

### Commands

```bash
# 1. Run native C++ simulation, touch-filter, persistence & 10-minute endurance tests
pio test -e native

# 2. Compile ESP32-32E firmware (.pio/build/esp32_e32r40t/firmware.bin)
pio run -e esp32_e32r40t

# 3. Flash directly to connected LAFVIN 4.0" ESP32-32E board
pio run -e esp32_e32r40t -t upload

# 4. Open 115200 baud Serial diagnostic CLI (optional)
pio device monitor -b 115200
```

### Flashing a Prebuilt Release Binary (`esptool.py`)

If you downloaded a packaged release candidate, verify `SHA256SUMS.txt` first, then flash the single merged image to `0x0`:

```bash
esptool.py --chip esp32 --baud 921600 write_flash -z \
  0x0 digital-aquarium-v0.1.0-rc.1-e32r40t-merged.bin
```

Or flash individual images:

```bash
esptool.py --chip esp32 --baud 921600 write_flash -z \
  0x1000 digital-aquarium-v0.1.0-rc.1-e32r40t-bootloader.bin \
  0x8000 digital-aquarium-v0.1.0-rc.1-e32r40t-partitions.bin \
  0x10000 digital-aquarium-v0.1.0-rc.1-e32r40t-firmware.bin
```

---

## Using the Aquarium

- **Feed fish**: Tap anywhere in the **upper 39% of the screen** (`y <= 124 px`). A warm surface ripple appears and 3–5 amber pellets drift down; nearby fish swim over and eat them.
- **Gentle water ripple**: Tap anywhere in the **lower tank** (`y > 124 px`) to make a soft cyan ripple and nudge nearby fish.
- **Physical `BOOT` button fallback (GPIO 0)**:
  - **Short press**: Drops a cluster of food from the top center (useful even before touch calibration).
  - **Long press (3 seconds)**: Starts interactive **4-corner resistive touch calibration** and saves the result to NVS flash.
- **Serial CLI (`115200` baud)**: Type `help`, `status`, `feed [x]`, `tap <x> <y>`, `bright <20-255>`, `cal`, `unlock <0-3>`, `add <0-3>`, or `reset_save`.

---

## Quick Manual-Edit Guide

Common tuning points (full table in [`docs/CODE_EDIT_GUIDE.md`](docs/CODE_EDIT_GUIDE.md)):

| Desired result | File | Section / Symbol | Edit & units |
| --- | --- | --- | --- |
| Flip landscape 180° | `include/board_config.h` | `board::DISPLAY_ROTATION` | `1` or `3` |
| Fix inverted/swapped colors | `include/board_config.h` | `board::DISPLAY_INVERT_COLORS`, `DISPLAY_RGB_ORDER` | `false` / `true` |
| Default backlight brightness | `include/board_config.h` | `board::BACKLIGHT_DEFAULT` | `20..255` PWM duty |
| Water / food / kelp colors | `include/aquarium_config.h` | `UI — Theme colors` (`config::COLOR_*`) | `0xRRGGBB` hex |
| Upper feeding zone height | `include/aquarium_config.h` | `config::FEED_ZONE_MAX_Y` | `px` from top (`0..320`, default `124`) |
| Fish speed / species colors | `lib/aquarium_core/aquarium_catalog.h` | `kSpeciesCatalog[]` | `px/sec`, `0xRRGGBB` |

---

## Upgrade & Rollback

- **Upgrade**: Flash the new `firmware.bin`; existing NVS tank state (`schema_version = 1`) and touch calibration are preserved automatically.
- **Rollback**: Re-flash the previous release's `firmware.bin` (or checkout the prior git tag and run `pio run -e esp32_e32r40t -t upload`). To reset stored state cleanly, send `reset_save` over Serial or run `pio run -e esp32_e32r40t -t erase`.

---

## Project Documentation

- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — Specification, pinout, memory strategy, failure/recovery, future Wi-Fi marketplace contract
- [`docs/CODE_EDIT_GUIDE.md`](docs/CODE_EDIT_GUIDE.md) — Authoritative tuning & audit map
- [`docs/TESTING.md`](docs/TESTING.md) — QA gates A–F, test evidence, and step-by-step HIL checklist
- [`docs/KNOWN_ISSUES.md`](docs/KNOWN_ISSUES.md) — Known limitations and release blockers
- [`CHANGELOG.md`](CHANGELOG.md) — Version history and release notes
- [`AGENTS.md`](AGENTS.md) — Engineering and QA workflow rules
