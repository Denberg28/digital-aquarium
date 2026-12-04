# Known Issues & Limitations

## Active Blockers for Stable Release

| ID | Severity | Component | Description | Mitigation / Next Step |
| --- | --- | --- | --- | --- |
| HIL-001 | Required gate (blocks stable, permits test candidate) | Hardware (E32R40T) | Physical LAFVIN 4.0" ESP32-32E (ST7796S + XPT2046) hardware was not connected to the remote build environment; Gate E (HIL) checks are **BLOCKED**. | Flash `v0.2.0-rc.15` (`pixel-pond-v0.2.0-rc.15-e32r40t-merged.bin`) to the target board and run the HIL procedure in `docs/TESTING.md`. |
| HIL-002 | Required gate (blocks stable, permits test candidate) | Android High-DPI Port | Physical Android phone/tablet rendering, Gear Menu rotation, living guests, fireflies, and lockscreen Live Wallpaper validation were not executed on a physical handset in the build VM. | Sideload `pixel-pond-v0.2.0-rc.15-android.apk` on an Android 7.0+ device and verify portrait/landscape, 10 worlds, 20 fish breeds, fireflies, Gear Menu, and lockscreen/homescreen Live Wallpaper. |

## Known Limitations (Acceptable for MVP Test Candidate)

- **Android test-candidate APK signing**: Prerelease APKs (`-rc.N`) are signed with the standard Android debug key so they can be sideloaded immediately from GitHub Releases; configure a dedicated release keystore before Play Store distribution.
- **Panel revision variance**: Some third-party 4.0" ST7796S boards use inverted color mode or swapped RGB/BGR order. Both are single-line toggles in `include/board_config.h` (`DISPLAY_INVERT_COLORS`, `DISPLAY_RGB_ORDER`).
- **Initial resistive touch alignment**: Default XPT2046 ADC bounds (`260..3850`) provide reasonable out-of-box alignment, but individual resistive panels vary. Hold `BOOT` (GPIO 0) for 3 seconds (or send `cal` on 115200 baud Serial) to calibrate once and persist to NVS.
- **Offline MVP only**: Wi-Fi provisioning and remote fauna marketplace downloads are intentionally deferred to a later milestone; local species unlock hooks (`unlockSpecies()` / `addFish()`) and CRC32 NVS persistence are ready for that phase.
- **Silent speaker amp**: The onboard audio amplifier (`GPIO 4`) is held muted (`HIGH`) to avoid idle hiss during silent desk aquarium operation.
