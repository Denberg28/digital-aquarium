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

## 4. Recorded Evidence Log (`v0.1.0-rc.1`)

- **Date / Environment**: 2026-11-28, Ubuntu 24.04 Linux x86_64, Python 3.12, PlatformIO Core `6.2.0`, `espressif32@6.9.0`, `LovyanGFX@1.2.0`.
- **Native test run (`pio test -e native`)**: **PASS** — 7/7 Unity test cases passed in `1.51 s` with `-Wall -Wextra -Werror` (zero warnings).
- **ESP32-32E build (`pio run -e esp32_e32r40t`)**: **PASS** — zero warnings.
  - Static RAM: **8.2%** (`26,780 / 327,680 bytes`; +30,720 bytes single static band sprite = ~57.5 KB total, >265 KB free SRAM).
  - Flash: **31.6%** (`413,605 / 1,310,720 bytes` app partition).
- **Packaged Artifacts (`dist/`, SHA-256)**:
  - `digital-aquarium-v0.1.0-rc.1-e32r40t-bootloader.bin` (`18 KB`): `5b1b0cd6bcbfd6de6d388652a46e9b6e341f36adb9127d1e654d21dadeae74bd`
  - `digital-aquarium-v0.1.0-rc.1-e32r40t-partitions.bin` (`3.0 KB`): `148b959cbff1c38aa8e1d5c0ba9d612c54997b945e56a63f41223eef650653a1`
  - `digital-aquarium-v0.1.0-rc.1-e32r40t-firmware.bin` (`405 KB`): `bfc8c7c83cfe1ef380d090e2570d639a9f078e29b129e585495702c824b2022b`
  - `digital-aquarium-v0.1.0-rc.1-e32r40t-merged.bin` (`469 KB`, flash @ `0x0`): `6ba376f16def18899eb828817b48750a457c746808ab172597c8497c34b815f0`
- **HIL Status**: **BLOCKED** — physical LAFVIN 4.0" E32R40T hardware not attached. Eligible for **Test Candidate / Prerelease** only.
