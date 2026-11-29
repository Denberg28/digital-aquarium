# Testing, QA Gates & Hardware-in-the-Loop (HIL) Procedure

## 1. Acceptance Criteria & QA Gates

| Gate | Requirement | Check Command / Procedure | Status | Evidence Level |
| --- | --- | --- | --- | --- |
| **A — Source / Build** | Native test build (`-Wall -Wextra -Werror`) and ESP32-32E (`E32R40T`) firmware compile cleanly with zero warnings within Flash/SRAM budgets; no secrets committed | `pio test -e native`, `pio run -e esp32_e32r40t`, diff/secret scan | **PASS** | build verified |
| **B — Behavior** | Starter fauna boots inside bounds; upper-zone taps drop 3–5 falling pellets; fish pursue & eat pellets; uneaten pellets dissolve; lower-tank taps spawn ripples; debounce/cooldown/fault filtering work | `pio test -e native` (7 Unity tests) | **PASS** | simulator tested |
| **C — Regression** | Bounded entity pools under feed spam; NVS save round-trip & CRC32 corruption recovery; marketplace species unlock gating; 10-minute simulated endurance with large `dt` clamping | `pio test -e native` | **PASS** | simulator tested |
| **D — Integration** | LovyanGFX shared-HSPI display/touch config, NVS `Preferences`, Serial CLI, and Task Watchdog compile and link cleanly for `esp32dev` (`ESP32-32E`) | `pio run -e esp32_e32r40t` | **PASS** | build verified |
| **E — HIL** | Physical display rendering, color/orientation accuracy, resistive touch calibration & feeding, shared-SPI stability, NVS reboot persistence, and 30-minute thermal/stability soak on LAFVIN 4.0" E32R40T | Section 3 HIL Procedure below | **BLOCKED** (hardware unavailable in build VM) | not tested on hardware |
| **F — Delivery** | Versioned firmware binaries (`bootloader.bin`, `partitions.bin`, `firmware.bin`, `merged.bin`), SHA-256 checksums, changelog, install/upgrade/rollback docs tied to commit | Local `dist/` packaging + GitHub branch / prerelease candidate | **PASS** (test candidate tier) | build verified |

## 2. Automated Verification Commands

```bash
# Native unit, behavior, recovery, and 10-minute endurance suite
pio test -e native -v

# ESP32-32E (LAFVIN / LCDWIKI E32R40T) firmware build
pio run -e esp32_e32r40t
```

### Native Test Inventory (`test/test_aquarium_core/test_main.cpp`)
1. `test_boot_initializes_starter_fauna` — verifies 2 starter species active inside glass bounds, locked marketplace species remain locked, clean dirty flag.
2. `test_feeding_spawns_falling_pellets_and_fish_eats` — verifies upper-zone tap drops 3–5 pellets, pellets sink downward, and fish pursue/consume pellets.
3. `test_uneaten_pellets_dissolve_cleanly` — verifies no permanently stuck floor debris.
4. `test_pellet_pool_bounded_under_spam` — verifies `MAX_PELLETS = 24` cap holds under 40 rapid taps.
5. `test_touch_filter_zones_debounce_and_fault_rejection` — verifies out-of-bounds ADC rejection, `< 45 ms` spike suppression, release re-arm, `280 ms` feed cooldown, and upper/lower zone split at `y = 124 px`.
6. `test_save_roundtrip_corruption_recovery_and_unlock` — verifies species unlock gating, NVS payload CRC32 round-trip, and safe fallback on corrupt CRC.
7. `test_endurance_and_large_dt_clamping` — verifies 18,000 simulated frames (10 minutes) + `5000 ms` pause spikes keep all coordinates finite and inside bounds, with valid 10-bit dirty-band masks.

## 3. Runnable Hardware-in-the-Loop (HIL) Procedure (Required for Stable Release)

**Target Hardware**: LAFVIN / LCDWIKI 4.0" 320×480 Touch Screen with ESP32-32E (`E32R40T`, ST7796S + XPT2046), powered via 5V USB-C data cable.

### Pre-Test Setup
1. Connect the E32R40T board via USB-C and verify the CH340 serial port enumerates.
2. Flash firmware: `pio run -e esp32_e32r40t -t upload` (or flash `digital-aquarium-v0.1.0-rc.1-e32r40t-merged.bin` to `0x0` via `esptool.py`).
3. Open Serial monitor at `115200` baud: `pio device monitor -b 115200`.

### HIL Checklist (Record PASS/FAIL + Observations)

| Step | Test Case | Procedure | Expected Result |
| --- | --- | --- | --- |
| HIL-1 | Safe boot & outputs | Press `RESET`. Observe onboard RGB LED, speaker amp, screen, and Serial boot log. | RGB LED remains OFF; no speaker hiss/pop; deep midnight blue tank renders in 480×320 landscape with 2 glowing fish (cyan + coral), swaying green kelp, and rising cyan bubbles; Serial prints `[boot] ready. free_heap=...`. |
| HIL-2 | Color & orientation check | Inspect fish/kelp/pellet colors and USB-C orientation. | Water is deep blue/black, kelp is green, Neon Drift is cyan, food is amber. If inverted/swapped, toggle `DISPLAY_INVERT_COLORS` / `DISPLAY_RGB_ORDER` in `include/board_config.h`. |
| HIL-3 | `BOOT` button fallback | Short-press physical `BOOT` (GPIO 0). | Amber pellets drop from top center; Serial prints `[boot] short-press fallback feed`; fish swim up and eat them. |
| HIL-4 | Touch calibration & NVS save | Hold `BOOT` (GPIO 0) for 3 seconds (or send `cal` in Serial). Tap each corner arrow firmly with stylus/finger. Power-cycle board. | Calibration screen appears cleanly; Serial prints `[touch] calibration saved to NVS`; after power cycle, Serial prints `[touch] loaded calibration from NVS`. |
| HIL-5 | Upper-zone tap-to-feed | Tap left, center, and right within the upper third of the screen (`y <= 124 px`). Hold finger still for 2 seconds. | Each distinct tap drops 3–5 amber pellets + surface ripple near the tapped X coordinate. Holding finger does NOT spam continuous pellets. |
| HIL-6 | Lower-tank tap & fish liveliness | Tap lower half of screen near a fish. Wait 60 seconds without touching. | Cyan water ripple appears; nearby fish gently glides away without spawning food; over 60 seconds fish cruise, pause, and turn smoothly without flicker or SPI artifacts. |
| HIL-7 | Persistence & fault recovery | Send `status` over Serial, wait 20 seconds after feeding, unplug USB-C for 5 seconds, reconnect, send `status`. Then send `reset_save` and verify reset. | `feeds` and `eaten` counters persist across power loss; `fps` stays >= 24.0; `free_heap` stays stable (> 180 KB); `reset_save` restores starter defaults cleanly. |
| HIL-8 | 30-minute soak & thermal stability | Leave tank running for 30 minutes with occasional taps; check `status` at t=0 and t=30 min. | Zero watchdog reboots, zero heap drift, responsive touch, smooth animation, normal PCB warmth. |

## 4. Recorded Evidence Log

### `v0.2.0-rc.12` (2026-11-29 — Natural Live Fish Turning & Floating Message in a Bottle)
- **Changes**: Eliminated instant unnatural fish flipping in `AquariumEngine.kt` & `AquariumCanvasRenderer.kt` via continuous 3D horizontal turn foreshortening (`facingScale` gliding smoothly over `~0.42 s`), natural spine C-curve bending (`turnBend`), look-ahead glass-wall avoidance (`56 u`), forward-biased sweeping cruise arcs, hysteresis turn commitment (`11.5 u/s` + `0.90 s` dwell cooldown), vertical-biased personal-space gliding, biological burst-and-glide propulsion (`glidePhase`), and multi-harmonic live water surface waves (`surfaceWaveY()`); added floating **Message in a Bottle** (`BottleEntity`, `BottleMessageCatalog.kt`, `BottleLetterSheet.kt`) with 34 soul-safe short stories, awakening words, inspirations, motivations, comforting letters, and 8 custom high-DPI minimalist vector Doodle Artworks + gentle 3-note Rhodes bloom (`playBottleChime()`).
- **ESP32-32E Native Unity (`pio test -e native`)**: **PASS** — 14/14 Unity tests passed (`1.009 s`, `-Wall -Wextra -Werror`, zero warnings).
- **ESP32-32E Firmware (`pio run -e esp32_e32r40t`)**: **PASS** — Static RAM `9.2%` (`30,092 B`), Flash `35.2%` (`461,889 B`), zero warnings.
- **Android JUnit & APK build (`./gradlew --no-daemon testDebugUnitTest assembleDebug assembleRelease`)**: **PASS** — 11/11 JUnit tests passed (`0.508 s`, zero Kotlin warnings, including new `fishSwimmingNeverRapidlyFlipsAndTurnsSmoothly` & `messageInABottleFloatsOnSurfaceOpensAndCatalogIsRichAndSafe`), `lintVitalRelease` PASS, R8-shrunk signed `app-release.apk` (`97 KB`, `versionCode 12`, `apksigner verify` **PASS**).
- **Physical Device Validation (`v0.2.0-rc.12`)**: **NOT TESTED** yet on handset / E32R40T — Test Candidate / Prerelease.

### `v0.2.0-rc.11` (2026-11-29 — Seamless Harmonious Rhodes & Calming Deep Sea Ocean Waves)
- **Changes**: Upgraded `AquariumSoundEngine.kt` (`RhodesSynthCore`) from free-running random note intervals to seamless 4-bar harmonic chord progressions (`~58–64 BPM` resting-heartbeat pace with `±3%` rubato, 6 custom 4-chord biome progressions, rolled bass chords, and 4 rotating melodic contour motifs); added an infinite, zero-seam stereo **Deep Sea Ocean Waves** synthesizer (dual-band `45–110 Hz` deep sub-ocean rumble + `160–480 Hz` silky foam wash on an organic `11.5 s × 29 s` swell/tide envelope with `1.6 s` L/R shore drift and gentle harmonic cradling around blooming Rhodes chords); added independent **`Deep Sea Waves`** toggle in `GearMenuSheet.kt` / `AquariumPrefs.kt` / `MainActivity.kt` while keeping the horizontal scrolling `ENVIRONMENT` strip and silent Live Wallpaper.
- **ESP32-32E Native Unity (`pio test -e native`)**: **PASS** — 14/14 Unity tests passed (`1.012 s`, `-Wall -Wextra -Werror`, zero warnings).
- **ESP32-32E Firmware (`pio run -e esp32_e32r40t`)**: **PASS** — Static RAM `9.2%` (`30,092 B`), Flash `35.2%` (`461,889 B`), zero warnings.
- **Android JUnit & APK build (`./gradlew --no-daemon testDebugUnitTest assembleDebug assembleRelease`)**: **PASS** — 9/9 JUnit tests passed (`0.566 s`, zero Kotlin warnings, including multi-bar Rhodes + solo Deep Sea Waves stereo PCM verification), `lintVitalRelease` PASS, R8-shrunk signed `app-release.apk` (`85 KB`, `versionCode 11`, `apksigner verify` **PASS**).
- **Physical Device Validation (`v0.2.0-rc.11`)**: **NOT TESTED** yet on handset / E32R40T — Test Candidate / Prerelease.

### `v0.2.0-rc.10` (2026-11-29 — Horizontal Scrolling Environment Selector)
- **Changes**: Converted the `ENVIRONMENT` biome selector in `GearMenuSheet.kt` from a 2×3 vertical `GridLayout` to a sleek horizontal scrolling chip strip (`HorizontalScrollView`) matching `Fish 1` and `Fish 2`, with automatic smooth scrolling to the active biome on Settings open and `✦ Random`.
- **ESP32-32E Native Unity (`pio test -e native`)**: **PASS** — 14/14 Unity tests passed (`0.847 s`, `-Wall -Wextra -Werror`, zero warnings).
- **ESP32-32E Firmware (`pio run -e esp32_e32r40t`)**: **PASS** — Static RAM `9.2%` (`30,092 B`), Flash `35.2%` (`461,889 B`), zero warnings.
- **Android JUnit & APK build (`./gradlew --no-daemon testDebugUnitTest assembleDebug assembleRelease`)**: **PASS** — 9/9 JUnit tests passed (`0.268 s`, zero Kotlin warnings), `lintVitalRelease` PASS, R8-shrunk signed `app-release.apk` (`83 KB`, `versionCode 10`, `apksigner verify` **PASS**).
- **Physical Device Validation (`v0.2.0-rc.10`)**: **NOT TESTED** yet on handset / E32R40T — Test Candidate / Prerelease.

### `v0.2.0-rc.9` (2026-11-29 — Deep Sleep Rhodes Ambient Piano)
- **Changes**: Added real-time zero-bloat generative **Deep Sleep Rhodes** ambient piano engine (`AquariumSoundEngine.kt`: pure-Kotlin 24 kHz stereo 16-bit PCM `RhodesSynthCore` with 8-voice polyphony, 55 ms soft attack, detuned warm harmonics, dynamic low-pass damping `760 -> 300 Hz`, 4-comb + stereo allpass damped room reverb, whisper underwater tide hush, 6 biome-matched harmonic scales, subtle in-key feed/ripple notes, click-free fade envelopes, and Android `AudioManager` Audio Focus); added minimal **`Deep Sleep Rhodes`** toggle in `GearMenuSheet.kt` persisted via `AquariumPrefs.kt`; kept Live Wallpaper (`AquariumWallpaperService.kt`) silent.
- **ESP32-32E Native Unity (`pio test -e native`)**: **PASS** — 14/14 Unity tests passed (`1.333 s`, `-Wall -Wextra -Werror`, zero warnings).
- **ESP32-32E Firmware (`pio run -e esp32_e32r40t`)**: **PASS** — Static RAM `9.2%` (`30,092 B`), Flash `35.2%` (`461,889 B`), zero warnings.
- **Android JUnit & APK build (`./gradlew --no-daemon testDebugUnitTest assembleDebug assembleRelease`)**: **PASS** — 9/9 JUnit tests passed (`0.338 s`, zero Kotlin warnings, including new `deepSleepRhodesSynthRendersCleanStereoPcmAcrossAllSixBiomes`), `lintVitalRelease` PASS, R8-shrunk `app-release.apk` (`84 KB`, `versionCode 9`, `apksigner verify` **PASS**).
- **Physical Device Validation (`v0.2.0-rc.9`)**: **NOT TESTED** yet on handset / E32R40T — Test Candidate / Prerelease.

### `v0.2.0-rc.8` (2026-11-29 — Landscape/Portrait Toggle & Random Mix Button)
- **Changes**: Added matte 2-button Quick Controls row to Android Settings (`GearMenuSheet.kt`, `MainActivity.kt`, `AquariumPrefs.kt`): `↻ Landscape` / `↻ Portrait` orientation toggle (instant sensor-landscape / sensor-portrait switch with zero activity restart, persisted via `OrientationMode`, synchronized on `onConfigurationChanged()`) and `✦ Random` mix button (`AquariumEngine.randomizeMix()`, rolling a fresh biome + two distinct fish breeds, auto-scrolling Fish 1 & Fish 2 strips, and syncing immediately to Live Wallpaper); enhanced `AquariumEngine.setWorldSize()` to rescale active occasional visitors and keep wall-climbing Janitor Fish flush to the glass across live portrait ↔ landscape flips.
- **ESP32-32E Native Unity (`pio test -e native`)**: **PASS** — 14/14 Unity tests passed (`2.014 s`, `-Wall -Wextra -Werror`, zero warnings).
- **ESP32-32E Firmware (`pio run -e esp32_e32r40t`)**: **PASS** — Static RAM `9.2%` (`30,092 B`), Flash `35.2%` (`461,889 B`), zero warnings.
- **Android JUnit & APK build (`./gradlew --no-daemon testDebugUnitTest assembleDebug assembleRelease`)**: **PASS** — 8/8 JUnit tests passed (`0.197 s`, zero Kotlin warnings, including new `randomizeMixSwitchesEnvironmentAndPicksTwoDistinctFishBreeds`), `lintVitalRelease` PASS, R8-shrunk `app-release.apk` (`77 KB`, `versionCode 8`, `apksigner verify` **PASS**).
- **Physical Device Validation (`v0.2.0-rc.8`)**: **NOT TESTED** yet on handset / E32R40T — Test Candidate / Prerelease.

### `v0.2.0-rc.7` (2026-11-29 — Lockscreen Pause Fix & Full Feature Sanitization)
- **Changes**: Eliminated lockscreen single-pause freeze in `AquariumWallpaperService.kt` (removed racing `ACTION_SCREEN_OFF` receiver, replaced plain `isVisible` cross-thread reads with `@Volatile visibleFlag` & `@Volatile running`, removed `Surface.setFrameRate()` Keyguard compositor stalls, added `onSurfaceRedrawNeeded()`, SystemUI `"android.wallpaper.wakingup"` wake handling, `holder.surfaceFrame` fallback, bounded relative `postDelayed(this, sleepMs)` scheduling, and `engine.clearBanner()` suppression); sanitized inputs (`isFinite()` guards in `AquariumEngine.kt`, zero-size + single-pointer `activePointerId` tracking in `AquariumView.kt`), storage/manifest (`allowBackup="false"`, safe biome lookup, legacy `brightness_norm`/`crisp_glow` key purge in `AquariumPrefs.kt`), lifecycle & layout (`MainActivity.onDestroy()` cleanup, `GearMenuSheet.onSizeChanged()` rotation width adaptation, `cachedSurfaceY` tracking in `AquariumCanvasRenderer.kt`), and docs/release notes (`README.md`, `release.yml`, `CODE_EDIT_GUIDE.md`, `KNOWN_ISSUES.md`).
- **ESP32-32E Native Unity (`pio test -e native`)**: **PASS** — 14/14 Unity tests passed (`1.724 s`, `-Wall -Wextra -Werror`, zero warnings).
- **ESP32-32E Firmware (`pio run -e esp32_e32r40t`)**: **PASS** — Static RAM `9.2%` (`30,092 B`), Flash `35.2%` (`461,889 B`), zero warnings.
- **Android JUnit & APK build (`./gradlew --no-daemon testDebugUnitTest assembleDebug assembleRelease`)**: **PASS** — 7/7 JUnit tests passed (`0.3 s`, zero Kotlin warnings, including new `sanitizationGuardsRejectNonFiniteInputsAndClearBannerWorks`), `lintVitalRelease` PASS, R8-shrunk `app-release.apk` (`76 KB`, `versionCode 7`, `apksigner verify` **PASS**).
- **Physical Device Validation (`v0.2.0-rc.7`)**: **NOT TESTED** yet on handset / E32R40T — Test Candidate / Prerelease.

### `v0.2.0-rc.6` (2026-11-29 — Zero-Delay Home/Lock Screen Live Wallpaper)
- **Changes**: Eliminated home-screen & lock-screen movement delay by moving `AquariumWallpaperService.kt` simulation and `lockHardwareCanvas()` onto a dedicated display-priority `HandlerThread("AquariumWallpaperRender", THREAD_PRIORITY_DISPLAY)`, removing the `ACTION_SCREEN_ON`/`isInteractive` wake gate on `onVisibilityChanged(true)` with immediate `postAtFrontOfQueue` frame-0 rendering, switching to rock-steady monotonic `30 FPS` (`20 FPS` Battery Saver, dividing evenly into 60/90/120 Hz OLED panels without 2:3 pulldown judder), and using `Surface.CHANGE_FRAME_RATE_ONLY_IF_SEAMLESS` (API 31+) to prevent display-mode switch freezes.
- **ESP32-32E Native Unity (`pio test -e native`) & Firmware (`pio run -e esp32_e32r40t`)**: Unchanged / verified PASS (14/14 Unity, `9.2%` RAM, `35.2%` Flash).
- **Android JUnit & APK build (`cd android && ./gradlew testDebugUnitTest assembleDebug assembleRelease`)**: **PASS** — 6/6 JUnit tests passed (zero Kotlin warnings), R8-shrunk `app-release.apk` (`75 KB`, `versionCode 6`, `apksigner verify` **PASS**).
- **Physical Device Validation (`v0.2.0-rc.6`)**: **NOT TESTED** yet on handset / E32R40T — Test Candidate / Prerelease.

### `v0.2.0-rc.5` (2026-11-29 — Janitor Fish Orientation Fix & Ultra-Low-Power Live Wallpaper)
- **Changes**: Fixed Janitor Fish left-wall orientation bug via mathematically verified `computeJanitorTransform()` (6 orientations unit-tested across floor slopes and both glass walls, flush glass attachment `4.5 u`, smooth seabed slope `floorPitch`); overhauled `AquariumWallpaperService.kt` for ultra-low battery consumption (sleep-between-frames VSync scheduler at `24 FPS` calm / `45 FPS` 3s tap boost / `15 FPS` automatic Battery Saver / `0 FPS` instant screen-off halt, Android 11+ `Surface.setFrameRate()` LTPO OLED refresh hint, and deeper pure-black `#000000` OLED wallpaper backdrop).
- **ESP32-32E Native Unity (`pio test -e native`) & Firmware (`pio run -e esp32_e32r40t`)**: Unchanged / verified PASS (14/14 Unity, `9.2%` RAM, `35.2%` Flash).
- **Android JUnit & APK build (`cd android && ./gradlew testDebugUnitTest assembleDebug assembleRelease`)**: **PASS** — 6/6 JUnit tests passed (`0.173 s`, zero Kotlin warnings, including 6-orientation Janitor Fish transform verification), R8-shrunk `app-release.apk` (`73 KB`, `versionCode 5`, `apksigner verify` **PASS**).
- **Physical Device Validation (`v0.2.0-rc.5`)**: **NOT TESTED** yet on handset / E32R40T — Test Candidate / Prerelease.

### `v0.2.0-rc.4` (2026-11-29 — rc.2 Vivid Palette + rc.3 Minimal Settings, No Brightness, Living Guests & Perf Optimization)
- **Changes**: Restored exact `v0.2.0-rc.2` vivid OLED colors across all 6 biomes & 14 fish species while retaining `v0.2.0-rc.3` minimal matte dark-slate Settings; removed brightness slider, left-edge drag, and HUD bar; added occasional living guests (**Janitor Fish** with substrate grazing + glass-wall climbing, **Seahorse**, **Sea Turtle**, pulsing **Moon Jellyfish**, **Minnows**, **Manta Ray**, **Crab**, **Shrimp**); optimized `AquariumCanvasRenderer.kt` with a 256-entry `sinLut`, pre-cached pebble/seabed/seaweed paths, and single-pass crisp strokes.
- **ESP32-32E Native Unity (`pio test -e native`) & Firmware (`pio run -e esp32_e32r40t`)**: Unchanged / verified PASS (14/14 Unity, `9.2%` RAM, `35.2%` Flash).
- **Android JUnit & APK build (`cd android && ./gradlew testDebugUnitTest assembleDebug assembleRelease`)**: **PASS** — 5/5 JUnit tests passed (`0.143 s`, zero Kotlin warnings), R8-shrunk `app-release.apk` (`71 KB`, `versionCode 4`, `apksigner verify` **PASS**).
- **Physical Device Re-validation (`v0.2.0-rc.4`)**: **NOT TESTED** yet on handset / E32R40T — Test Candidate / Prerelease.

### `v0.2.0-rc.3` (2026-11-29 — Simplified Settings & Professional Naturalistic Palette)
- **Changes**: Simplified Android `GearMenuSheet.kt` (removed all 7 action buttons, subtitles, breed sublabels, neon-aura toggle, and gesture footer; centered matte charcoal `#111317` / brushed-silver `#B8C2CE` UI) and shifted all 6 biomes, 14 fish species, flora, bubbles, shells, and hardscape from hyper-saturated neon tones to calm, balanced dark-glass aquascape colors while retaining razor-sharp high-DPI vector strokes; refined portrait bamboo node spacing (`62 u`).
- **User Device Visual Feedback (`v0.2.0-rc.2` observed on real Android handset)**: User confirmed razor-sharp high-DPI graphics clarity on device and requested simplified settings + calmer non-neon color scheme (addressed in `v0.2.0-rc.3`).
- **ESP32-32E Native Unity (`pio test -e native`) & Firmware (`pio run -e esp32_e32r40t`)**: Unchanged / verified PASS (14/14 Unity, `9.2%` RAM, `35.2%` Flash).
- **Android JUnit & APK build (`cd android && ./gradlew testDebugUnitTest assembleDebug assembleRelease`)**: **PASS** — 5/5 JUnit tests passed (`0.182 s`, zero Kotlin warnings), R8-shrunk `app-release.apk` (`71 KB`, `versionCode 3`, `apksigner verify` **PASS**).
- **Physical Device Re-validation (`v0.2.0-rc.3`)**: **NOT TESTED** yet on handset / E32R40T — Test Candidate / Prerelease.

### `v0.2.0-rc.2` (2026-11-29 — Android High-DPI Live Port + ESP32-32E)
- **Changes**: Added native Android High-DPI OLED port (`android/`, `com.denberg28.digitalaquarium`, API 24–35) featuring a zero-allocation 60–120 FPS VSync hardware-accelerated Canvas renderer (`AquariumCanvasRenderer.kt`), adaptive portrait & landscape world scaling (`AquariumEngine.kt`), unobtrusive auto-dimming top-right `⚙` Gear Menu (`MainActivity.kt` + `GearMenuSheet.kt`) with 6 Aquarium Environments, Fish 1 & Fish 2 Mix-and-Match across all 14 Bold Kinetic-Bone breeds, live aquarium actions, anti-bleed left-edge brightness control, optional subtle neon aura, persistent `SharedPreferences` (`AquariumPrefs.kt`), and a hardware-accelerated Android Live Wallpaper (`AquariumWallpaperService.kt`).
- **ESP32-32E Native test run (`pio test -e native`)**: **PASS** — 14/14 Unity test cases passed (`-Wall -Wextra -Werror`, zero warnings).
- **ESP32-32E Firmware build (`pio run -e esp32_e32r40t`)**: **PASS** — zero warnings (Static RAM `9.2%` = `30,092 B`, Flash `35.2%` = `461,889 B`).
- **Android unit tests & APK build (`cd android && ./gradlew testDebugUnitTest assembleDebug assembleRelease`)**: **PASS** — 5/5 JUnit tests passed (`0.223 s`), `app-debug.apk` (`871 KB`) & R8-shrunk `app-release.apk` (`73 KB`, `minSdk 24`, `targetSdk 35`, `provides-component: wallpaper`, `apksigner verify` **PASS**).
- **Physical Device Validation (Android phone/tablet & LAFVIN E32R40T)**: **NOT TESTED** in build VM — labeled Test Candidate / Prerelease.

### `v0.2.0-rc.1` (2026-11-28)
- **Changes**: Final feature/animation/optimization/security audit + 5 new themed aquariums (6 total biomes: Iwagumi Nature, Zen Koi Pond, Coral Reef Lagoon, Bamboo Sanctuary, Abyssal Biolume Trench, Amazon Blackwater) with 6 distinct Bold Kinetic-Bone fish breed morphologies (`SleekTetra`, `RoyalKoi`, `ReefClown`, `VeilBetta`, `DeepAngler`, `AmazonDiscus`) and 14 species total; horizontal left/right swipe biome switching with fade-away title banner & page dots; O(1) precomputed 480-entry floor contour LUT; schema v2 with automatic v1 -> v2 NVS migration; CRC32 + span-validated touch calibration (`TouchCalRecord`); and strict Serial CLI input sanitization (`tank <0-5>`, `next`).
- **Native test run (`pio test -e native`)**: **PASS** — 14/14 Unity test cases passed (`-Wall -Wextra -Werror`, zero warnings), including `test_six_aquariums_breeds_horizontal_swipe_and_banner_fade` and `test_security_v1_migration_and_touch_cal_crc`.
- **ESP32-32E build (`pio run -e esp32_e32r40t`)**: **PASS** — zero warnings (Static RAM `9.2%` = `30,092 B`, Flash `35.2%` = `461,889 B`).
- **HIL Status (`v0.2.0-rc.1`)**: **NOT TESTED** on physical hardware yet (pending user flash & visual/gesture validation — Test Candidate / Prerelease).

### `v0.1.0-rc.9` (2026-11-28)
- **Changes**: Added left-edge vertical brightness swipe (`TouchAction::BrightnessDrag` in `x <= 64 px`, `>= 10 px` vertical drag, median-filtered relative deltas, release-tap fallback so tapping the left edge still feeds/ripples), anti-bleed perceptual gamma `1.8` PWM mapping (`BACKLIGHT_MIN = 8`, `BACKLIGHT_DEFAULT = 150`), debounced NVS persistence, and a minimal fade-away left brightness bar (`AquariumRenderer::drawBrightnessBar()`, `1.5 s` hold + `0.85 s` fade to pure `0x000000` black, dirty-tile col 0 only).
- **Native test run (`pio test -e native`)**: **PASS** — 12/12 Unity test cases passed (`-Wall -Wextra -Werror`, zero warnings), including new `test_left_edge_brightness_swipe_and_hud_fade`.
- **ESP32-32E build (`pio run -e esp32_e32r40t`)**: **PASS** — zero warnings (Static RAM `8.9%` = `29,116 B`, Flash `34.1%` = `447,333 B`).
- **HIL Status (`v0.1.0-rc.9`)**: **NOT TESTED** on physical hardware yet (pending user flash & dark-room anti-bleed check — Test Candidate / Prerelease).

### `v0.1.0-rc.8` (2026-11-28)
- **Changes**: Upgraded couple behavior to authentic bonded-pair independence (~78% independent landmark & open-water exploration, `30 px` personal-space cushion, `18–36 s` social interval) punctuated by French-Angelfish-style **Reunion Carouseling** (`FishState::Carouseling`, `4.2–6.5 s` oval orbit before parting) and relaxed parallel glides; added Serial CLI `dance` trigger. Upgraded the tank into a zero-fog **Takashi Amano Iwagumi Nature Aquascape** (`floorSurfaceY()` sloped substrate contour, 3-stone Seiryu rock formation Oyaishi/Fukuishi/Soeishi, spider-driftwood branch, Vallisneria clustered behind stones with open central negative space, foreground Dwarf Hairgrass tufts, and a far-left glass CO₂ diffuser cup releasing micro-bubbles) at 0 bytes extra dynamic RAM.
- **Native test run (`pio test -e native`)**: **PASS** — 11/11 Unity test cases passed (`-Wall -Wextra -Werror`, zero warnings), verifying both healthy couple independence (`independent_frames > 1000`) and reunion carouseling (`triggerCarousel()` + `bond_frames > 150`).
- **ESP32-32E build (`pio run -e esp32_e32r40t`)**: **PASS** — zero warnings (Static RAM `8.9%` = `29,092 B`, Flash `33.8%` = `442,825 B`).
- **HIL Status (`v0.1.0-rc.8`)**: **NOT TESTED** on physical hardware yet (pending user flash & visual check — Test Candidate / Prerelease).

### `v0.1.0-rc.7` (2026-11-28)
- **Changes**: Made the aquarium environment genuinely alive — couple fish naturally rise to kiss the water surface (`FishState::SurfaceKiss` at `FISH_SURFACE_Y = 27 px`), creating expanding surface ripples and exhaling 3 rising bubbles; resident fish produce organic mouth bubbles every `4–10.5 s`; rising bubbles drift with tide and pop into micro surface-rings; added 10 crisp 1 px floating water motes, overhead surface wave glints, floor pebble air-stone bubble wisps, and tide-bent emerald kelp; fixed bottom seashells to be heavy & gradual (sand static friction threshold `> 0.52`, slow tide ramp, gradual `~2–4.5 px/s` creep, `85–150 s` lifespans); added Serial `surface` trigger.
- **Native test run (`pio test -e native`)**: **PASS** — 11/11 Unity test cases passed (`-Wall -Wextra -Werror`, zero warnings).
- **ESP32-32E build (`pio run -e esp32_e32r40t`)**: **PASS** — zero warnings (Static RAM `8.9%` = `29,060 B`, Flash `33.4%` = `437,841 B`).
- **HIL Status (`v0.1.0-rc.7`)**: **NOT TESTED** on physical hardware yet (pending user flash & visual check — Test Candidate / Prerelease).

### `v0.1.0-rc.6` (2026-11-28)
- **Changes**: Eliminated TFT LCD "fog" / hazy glow by removing wide dark bloom halos across all entities and deepening water to pure ink-black (`0x000000`), rolled back & standardized all fish (couple parents, growing child, and passing minnows) to unified single-pass Bold Kinetic-Bone (`> o ((( >`) via `AquariumRenderer::drawStandardBoneFish()`, standardized 3-tier vector line weights (`1.65 / 1.30 / 0.95 px`), halved `drawWideLine` draw calls (~2× faster), and tightened dirty-tile envelopes.
- **Native test run (`pio test -e native`)**: **PASS** — 10/10 Unity test cases passed (`-Wall -Wextra -Werror`, zero warnings).
- **ESP32-32E build (`pio run -e esp32_e32r40t`)**: **PASS** — zero warnings (Static RAM `8.8%` = `28,724 B`, Flash `33.2%` = `434,937 B` — 3.6 KB smaller than `rc.5`).
- **HIL Status (`v0.1.0-rc.6`)**: **NOT TESTED** on physical hardware yet (pending user flash & visual fog-free sharpness verification — Test Candidate / Prerelease).

### `v0.1.0-rc.5` (2026-11-28)
- **Changes**: Added single growing & departing child fish (`BabyFish`, 1 at a time in 5 distinct palettes different from cyan/coral parents, hatches near couple, grows `Hatchling -> Juvenile -> Departing`, eats pellets, glides smoothly off-screen), more affectionate couple behavior (frequent tandem `SocialFollow`, warm partner-biased cruising, close-pass bubble pairs), subtle bottom seashells (`Scallop`/`Spiral`/`Clam`) tumbled and swept away by shifting floor currents, natural `Slow`/`Average`/`Fast` swim paces, and Serial CLI `baby`/`current` triggers.
- **Native test run (`pio test -e native`)**: **PASS** — 10/10 Unity test cases passed (`-Wall -Wextra -Werror`, zero warnings).
- **ESP32-32E build (`pio run -e esp32_e32r40t`)**: **PASS** — zero warnings (Static RAM `8.8%` = `28,724 B`, Flash `33.5%` = `438,545 B`).
- **HIL Status (`v0.1.0-rc.5`)**: **NOT TESTED** on physical hardware yet (pending user flash & visual check — labeled Test Candidate / Prerelease).

### `v0.1.0-rc.4` (2026-11-28)
- **Changes**: Added rare passing visitors (Neon Minnow Trio, Moon Jelly, Manta Ray — 55..115 s cooldown), rare bottom crawlers (Mini Crab, Glass Shrimp — 65..135 s cooldown, pellet scavenging & tap scuttle), couple-fish random social interactions (`SocialFollow` + close-pass greeting bubble), and Serial CLI `visit`/`crawl` triggers.
- **Native test run (`pio test -e native`)**: **PASS** — 9/9 Unity test cases passed (`-Wall -Wextra -Werror`, zero warnings), verifying cameo lifecycles, >50% quiet couple-fish occupancy over 5 simulated minutes, crawler tap boost, and social follow.
- **HIL Status (`v0.1.0-rc.4`)**: **NOT TESTED** on physical hardware yet (pending user flash & visual check).

### `v0.1.0-rc.3` (2026-11-28)
- **Changes**: Option D Hybrid fish design (open curved head, wide-spaced curved ribs, detached dorsal fin, crescent tail) with two-pass layered glow for both fish and kelp.
- **HIL Status (`v0.1.0-rc.3`)**: **NOT TESTED** on physical hardware yet (superseded by `v0.1.0-rc.4`).

### `v0.1.0-rc.2` (2026-11-28 — User Hardware Photo Verification)
- **Native test run (`pio test -e native`)**: **PASS** — 8/8 Unity test cases passed (`-Wall -Wextra -Werror`, zero warnings).
- **ESP32-32E build (`pio run -e esp32_e32r40t`)**: **PASS** — zero warnings (Static RAM `8.6%`, Flash `32.1%`).
- **Observed on LAFVIN 4.0" E32R40T photo**: Horizontal stripes and ghost trails **RESOLVED** (PASS); bubbles, water surface, and color accuracy **PASS**; fish bones bunched/fused and kelp joints slightly beaded -> addressed in `v0.1.0-rc.3`.

### `v0.1.0-rc.1` (2026-11-28 — User Hardware Observations)
- **User-reported HIL findings on LAFVIN 4.0" E32R40T**:
  - Booted and displayed tank + feeding worked, **FAIL** on HIL-5/HIL-6: mirrored horizontal touch (tap right -> food fell left), horizontal stripe glitches (single-buffer DMA race), ghost trails, and choppy/slow frames. Addressed in `v0.1.0-rc.2`.
