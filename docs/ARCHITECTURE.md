# Architecture & Specification — Pixel Pond

## 1. Product Specification & Scope

**Goal**: Build a tranquil, lively, reliable minimalist aquarium (**Pixel Pond**, formerly Digital Aquarium) running on Android High-DPI devices and the **LAFVIN / LCDWIKI 4.0" 320x480 touchscreen ESP32-32E (E32R40T)** module.

### MVP Essentials (Implemented in `v0.1.0-rc.1`)
- **Minimalist luminous aquarium**: Deep obsidian-to-midnight water backdrop, gentle undulating surface shimmer, swaying neon-emerald kelp fronds, rising hollow cyan bubbles, and minimal starter fauna (2 species: **Neon Drift** cyan rib-fish + **Ember Tetra** warm coral companion).
- **Interactive tap-to-feed**: Tapping anywhere in the upper feeding zone (top ~39% of the 480x320 landscape screen) creates a warm surface ripple and drops a randomized cluster of 3–5 glowing amber pellets that drift gently downward. Fish detect nearby food, accelerate smoothly to intercept and eat it, emit a happy bubble, and shimmer briefly.
- **Tactile lower-tank feedback**: Tapping below the feeding zone creates a soft water ripple and gently nudges nearby fish without dropping food.
- **Liveliness & randomness**: Hardware-seeded `xorshift32` PRNG drives varied cruise targets, natural resting pauses, per-fish personality speed variance, organic pellet scatter, and ambient kelp bubbles.
- **Local persistence & marketplace readiness**: Versioned CRC32-validated tank state persisted locally in ESP32 NVS (`Preferences`) with a data-driven `SpeciesCatalog` and `unlockSpecies()` / `addFish()` hooks ready for the future Wi-Fi marketplace phase.
- **Hardware resilience**: Band-buffered zero-flicker renderer (~30 KB SRAM), shared-HSPI display/touch arbitration, resistive touch debouncing and fault filtering, 4-corner NVS-persisted touch calibration, `BOOT` button fallback, non-blocking 115200 baud Serial CLI, and ESP32 Task Watchdog Timer.

### Non-Goals (Deferred to Future Milestones)
- Live Wi-Fi provisioning, captive portal, and remote fauna marketplace storefront (only the local unlock/catalog boundary is established in MVP).
- Audio playback over the onboard DAC speaker amplifier (amp is muted cleanly at boot).
- MicroSD asset loading or full-screen bitmap backgrounds.

## 2. User Flows

1. **Power-on**: Device boots cleanly with speaker muted and onboard RGB LED off, loads NVS save + touch calibration (falling back safely to starter defaults if blank/corrupt), seeds PRNG from `esp_random()`, and enters the ~30 FPS live aquarium immediately.
2. **Feed Fish (Primary Flow)**: User taps upper third of screen (`y <= 124 px`) → `TouchFilter` debounces (`45 ms`) and checks cooldown (`280 ms`) → `AquariumSim::feedAt()` drops 3–5 amber pellets + surface ripple → hungry fish steer toward pellets and eat them → lifetime counters mark NVS dirty → debounced write commits to flash after 15s.
3. **Lower-Tank Tap**: User taps lower tank (`y > 124 px`) → `AquariumSim::tapWaterAt()` spawns a cyan ripple and gently nudges nearby fish.
4. **Hardware Fallback & Touch Calibration**:
   - Short press `BOOT` (GPIO 0): drops food cluster at top center (works even before touch calibration).
   - Long press `BOOT` (GPIO 0, 3 seconds) or Serial `cal`: launches 4-corner resistive touch calibration, saves coefficients to NVS, and resumes the aquarium seamlessly.

## 3. Hardware Pinout & Electrical Interface (LAFVIN / LCDWIKI E32R40T)

| Subsystem | Signal | ESP32-32E GPIO | Polarity / Bus / Notes |
| --- | --- | --- | --- |
| ST7796S LCD | `TFT_CS` | GPIO 15 | Active LOW, HSPI (40 MHz write) |
| ST7796S LCD | `TFT_DC` / `RS` | GPIO 2 | HIGH = data, LOW = command |
| Shared HSPI | `SPI_SCK` | GPIO 14 | Shared between ST7796S and XPT2046 |
| Shared HSPI | `SPI_MOSI` | GPIO 13 | Shared between ST7796S and XPT2046 |
| Shared HSPI | `SPI_MISO` | GPIO 12 | Shared between ST7796S and XPT2046 |
| ST7796S LCD | `TFT_RST` | `-1` (EN) | Hardware-tied to ESP32 RESET |
| Backlight | `TFT_BL` | GPIO 27 | Active HIGH, 5 kHz PWM (`20..255`) |
| XPT2046 Touch | `TOUCH_CS` | GPIO 33 | Active LOW, HSPI (2.5 MHz, bus locked) |
| XPT2046 Touch | `TOUCH_IRQ` | GPIO 36 | Input-only, active LOW on press |
| Onboard RGB LED | `R / G / B` | GPIO 22 / 16 / 17 | Common anode: driven HIGH (OFF) at boot |
| Speaker Amp | `AMP_EN` | GPIO 4 | Active LOW enable: driven HIGH (muted) at boot |
| Fallback Button | `BOOT` | GPIO 0 | Active LOW with internal pull-up |

## 4. Software Architecture & Ownership Boundaries

```
+------------------------------------------------------------------+
| src/main.cpp (Boot, WDT, 30 FPS pacing, BOOT button, NVS commit) |
+---------+-----------------+------------------+-------------------+
          |                 |                  |
          v                 v                  v
  src/display_driver.h   lib/aquarium_core/   src/local_storage.cpp
  (LovyanGFX ST7796S +   - TouchFilter        (ESP32 Preferences NVS)
   XPT2046 shared HSPI)  - AquariumSim        src/serial_cli.cpp
          |              - SpeciesCatalog     (115200 baud HIL CLI)
          v              - SaveData + CRC32
  src/aquarium_renderer.cpp
  (480x32 band LGFX_Sprite, dirty-band skipping)
```

### Memory & Performance Strategy (No PSRAM)
- **Band buffer**: Single static `480 x 32 x 2 B = 30,720 bytes` (~30 KB) RGB565 `LGFX_Sprite`.
- **Dirty-band mask**: 10-bit mask (`prev_dirty_mask | curr_dirty_mask`) skips SPI writes for untouched horizontal bands, sustaining ~28–35 FPS at conservative 40 MHz SPI while keeping >200 KB SRAM free for future Wi-Fi/TLS marketplace additions.
- **Zero runtime heap churn**: All entity pools (`MAX_FISH=8`, `MAX_PELLETS=24`, `MAX_BUBBLES=24`, `MAX_RIPPLES=8`, `MAX_SEAWEED=5`) are fixed static arrays.

## 5. Failure Modes & Recovery

| Fault / Edge Case | Detection | Safe Behavior & Recovery |
| --- | --- | --- |
| Blank or corrupt NVS flash | `isSaveDataValid()` CRC32 / version / bounds check fails | Restores starter defaults cleanly and re-persists valid record on next debounced write. |
| Resistive touch noise or disconnected/saturated XPT2046 | Out-of-bounds `(x, y)` or pulse `< 45 ms` | Rejected by `TouchFilter` and counted (`rejected_touch`); aquarium continues uninterrupted; `BOOT` button remains usable for feeding. |
| Uncalibrated touch offsets | User observes offset taps | Hold `BOOT` for 3 seconds (or send `cal` over Serial) to run 4-corner calibration and save to NVS. |
| Sustained press / rapid tap spam | `TouchFilter` requires release + `280 ms` cooldown; `MAX_PELLETS = 24` cap | Prevents pellet flood and CPU/SPI overload. |
| Render / SPI bus hang or main-loop stall | ESP32 Task Watchdog Timer (`8 s`) | Automatic clean MCU reset back into live aquarium state. |
| Long frame pause (`dt > 100 ms`) | Clamped in `AquariumSim::step()` | Prevents fish or pellet teleportation out of bounds. |

## 6. Future Wi-Fi Marketplace Local Contract

When the Wi-Fi marketplace milestone is added, it integrates without rewriting the simulation or storage format:
1. Fetch catalog/entitlement payload over Wi-Fi/HTTPS on a non-blocking task.
2. Call `AquariumSim::unlockSpecies(SpeciesId)` to set the species bit in `unlocked_species_mask`.
3. Optionally call `AquariumSim::addFish(SpeciesId)` to spawn the newly purchased creature into an open tank slot (up to `MAX_FISH = 8`).
4. `LocalStorage::saveAquariumState()` persists the updated CRC32-protected `AquariumSaveData` to NVS automatically.

## 7. Android High-DPI Live Port (`android/`)

The Android port (`com.denberg28.digitalaquarium`, API 24–35) shares the exact same visual identity (pure `#000000` OLED ink-black depth, zero-fog Bold Kinetic-Bone fish silhouettes, 6 themed biomes, 14 species) while adapting dynamically to high-DPI phones and tablets in both portrait and landscape orientations:

- **Adaptive World Coordinates (`AquariumCanvasRenderer.computeUnitScale`)**: Scales proportionally by `min(width, height) / 320f` so every stroke renders in native device pixels without bitmap upscaling or letterbox bars.
- **Zero-Allocation 60–120 FPS Loop**: Driven by Android `Choreographer.FrameCallback` (`dt` clamped to `<= 50 ms`) with pre-allocated `Paint`, `Path`, `RectF`, cached `LinearGradient` shaders, and fixed entity arrays in `AquariumEngine`.
- **Auto-Dimming Gear Menu (`MainActivity` + `GearMenuSheet`)**: Top-right geometric vector gear button fades gently to `24%` alpha after `3.5 s` idle; tapping opens the dark OLED drawer for live Environment switching (6 biomes), Fish 1 & Fish 2 Mix-and-Match (14 breeds + native pair reset), live actions, perceptual gamma brightness, and one-tap Live Wallpaper activation.
- **Live Wallpaper (`AquariumWallpaperService`)**: Uses `lockHardwareCanvas()` on API 26+ (fallback `lockCanvas()`), pauses cleanly when off-screen for battery efficiency, handles both `onTouchEvent` and launcher `WallpaperManager.COMMAND_TAP`, and syncs live with `AquariumPrefs` (`SharedPreferences`).

