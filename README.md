# Pixel Pond (Android High-DPI Live Port & ESP32-32E 4.0")

A calm, lively, glowing zero-fog minimalist OLED aquarium for **Android phones & tablets (Android 7.0+ / API 24–35)** as a fullscreen app and native **Android Live Wallpaper**, plus the **LAFVIN / LCDWIKI 4.0" 320×480 ESP32-32E (E32R40T)** touchscreen display. *(Formerly Digital Aquarium — Android `applicationId` is preserved so existing installs upgrade seamlessly to **Pixel Pond**.)*

Features **10 complete calm worlds** (`Iwagumi Nature`, `Zen Koi Pond`, `Coral Reef Lagoon`, `Bamboo Sanctuary`, `Abyssal Trench`, `Amazon Blackwater`, `Midnight Pier`, `Torii Shrine`, `Sunken Ruins`, `Coastal Cliffs`), **20 Bold Kinetic-Bone fish species** across **8 distinct breed morphologies** (`SleekTetra`, `RoyalKoi`, `ReefClown`, `VeilBetta`, `DeepAngler`, `AmazonDiscus`, `RoyalAngel`, `Swordtail`), and **organic random nocturnal fireflies**.

---

## Android High-DPI Live Port (`android/`)

- **60–120 FPS VSync OLED vector rendering & living harmonic fish flow**: Pure `#000000` ink-black depth, vivid high-contrast vector strokes scaled proportionally for both portrait and landscape displays, Reel-adapted continuous harmonic figure-8 swimming with velocity-coupled `tanh()` 3D turning, spine C-curve `turnBend`, frame-rate independent exponential smoothing, multi-harmonic live water waves, **random nocturnal warm-gold & moonlit-silver fireflies**, and zero per-frame allocations in `onDraw()`.
- **Floating Message in a Bottle**: A glowing corked glass bottle periodically bobs along the water surface — tap it to unfold one of **34 soul-safe short stories, awakening words, inspirations, motivations, comforting letters, or 8 minimalist vector Doodle Artworks** with a soft Rhodes bloom.
- **Living occasional guests**: **Janitor Fish** (grazes seabed slopes & climbs both glass walls flush), **Seahorse**, pulsing **Moon Jellyfish**, **Sea Turtle**, plus Minnows, Manta Ray, Crab, and Shrimp.
- **Minimal auto-dimming `⚙` Gear Menu (top-right)**:
  - **Quick Controls**: **↻ Landscape / Portrait** orientation toggle (persisted across launches) and **✦ Random** mix button (instantly rolls a new biome + two distinct fish breeds and syncs to Live Wallpaper).
  - **Environment**: Horizontal scrolling chip strip across all **10 themed biomes** (matching Fish 1 & Fish 2).
  - **Fish 1 & Fish 2**: Horizontal scrolling mix-and-match strips across all **20 Bold Kinetic-Bone breeds**, with a subtle **Reset** link to restore the tank's native pair.
  - **Display, Sound & Live Wallpaper**: Independent **Deep Sleep Rhodes** (seamless 4-bar harmonious ~58–64 BPM progressions across all 10 biomes + damped room reverb + subtle in-key tap notes) and **Deep Sea Waves** (calming rolling stereo deep-ocean swells) toggles in app (silent in Live Wallpaper), **Keep Screen On** toggle, and one-tap **Set as Live Wallpaper** (`AquariumWallpaperService`).
- **Lockscreen-safe Live Wallpaper**: Runs on a dedicated display-priority `HandlerThread` at steady **30 FPS** (**20 FPS** Battery Saver, **0 FPS** when hidden) with deeper `#000000` OLED backdrop, SystemUI `wakingup` / `onSurfaceRedrawNeeded` self-healing, and synchronized preferences.
- **Direct Touch Gestures**:
  - Tap floating bottle to open note/art • Tap upper 40% to feed • Tap lower tank for ripples • Swipe left/right (single-finger) in the app to switch biomes.
- **Vertical Reels & Mini-Series**: Browse [`reels/`](reels/README.md), the 20-part *Finding You* series in [`reels/finding_you/`](reels/finding_you/README.md), and the 10-part *Melancholy Tide* ocean-wave series in [`reels/melancholy_tide/`](reels/melancholy_tide/README.md).

### Build & Test Android Locally

```bash
cd android
./gradlew testDebugUnitTest assembleDebug assembleRelease
# Signed test-candidate APK output:
# android/app/build/outputs/apk/release/app-release.apk
```

---

## ESP32-32E Hardware Compatibility

| Parameter | Supported Target |
| --- | --- |
| Board | LAFVIN / LCDWIKI 4.0" ESP32-32E Display Module (`E32R40T`) |
| MCU | ESP32-WROOM-32E (dual-core 240 MHz, 4 MB Flash, 520 KB SRAM, no PSRAM) |
| Display | 4.0" 320×480 TFT LCD, Sitronix **ST7796S** (4-wire SPI, landscape `480×320`) |
| Touch | **XPT2046** resistive touchscreen sharing HSPI (`GPIO 12/13/14`, `TOUCH_CS = 33`, `IRQ = 36`) |
| USB Bridge | CH340 USB-C (`115200` baud serial monitor, `921600` baud flash) |

Full pin allocation and electrical notes live in [`include/board_config.h`](include/board_config.h) and [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

---

## Quick Start (Build, Test, and Flash ESP32-32E)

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
  0x0 pixel-pond-v0.2.0-rc.15-e32r40t-merged.bin
```

Or flash individual images:

```bash
esptool.py --chip esp32 --baud 921600 write_flash -z \
  0x1000 pixel-pond-v0.2.0-rc.15-e32r40t-bootloader.bin \
  0x8000 pixel-pond-v0.2.0-rc.15-e32r40t-partitions.bin \
  0x10000 pixel-pond-v0.2.0-rc.15-e32r40t-firmware.bin
```

---

## Using the Aquarium (ESP32-32E)

- **Feed fish**: Tap anywhere in the **upper 40% of the screen** (`y <= 128 px`). A warm surface ripple appears and 3–5 amber pellets drift down; nearby fish swim over and eat them.
- **Gentle water ripple**: Tap anywhere in the **lower tank** (`y > 128 px`) to make a soft cyan ripple and nudge nearby fish.
- **Switch aquariums**: Swipe horizontally **left or right** (`|dx| >= 48 px`) to cycle across all 10 themed aquariums.
- **Adjust brightness**: Swipe vertically along the **left edge** (`x <= 64 px`) to dim or brighten with anti-bleed gamma control.
- **Physical `BOOT` button fallback (GPIO 0)**:
  - **Short press**: Drops a cluster of food from the top center (useful even before touch calibration).
  - **Long press (3 seconds)**: Starts interactive **4-corner resistive touch calibration** and saves the result to NVS flash.
- **Serial CLI (`115200` baud)**: Type `help`, `status`, `tank <0-9>`, `next`, `feed [x]`, `tap <x> <y>`, `bright <8-255>`, `fireflies`, `dance`, `surface`, `baby`, `current`, `visit`, `crawl`, `cal`, or `reset_save`.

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
