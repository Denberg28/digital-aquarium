# Changelog

All notable changes to **Pixel Pond** (formerly Digital Aquarium) are documented in this file.
This project follows semantic versioning (`MAJOR.MINOR.PATCH[-rc.N]`).

## [0.2.0-rc.15] — 2026-12-04 (Test Candidate / Prerelease — 4 Nocturnal Worlds, 6 New Fish Species & Random Fireflies)

### Added (Both ESP32-32E Firmware & Android High-DPI App / Live Wallpaper)
- **4 New Nocturnal Environments (6 → 10 Worlds)**:
  - **Midnight Pier** (`6`): Moonlit timber pilings, cross-bracing, hanging warm-amber dock lantern, and crescent moon glow.
  - **Torii Shrine** (`7`): Calm crimson lakeside Torii shrine gate, drifting paper lantern reflection, and moonlit water.
  - **Sunken Ruins** (`8`): Ancient fluted limestone columns, fractured lintel arch, and quiet emerald ruins silhouette.
  - **Coastal Cliffs** (`9`): Terraced coastal stone cliffs, sweeping lighthouse beacon beam, and subtle nocturnal constellation stars.
  - Added bespoke seabed floor contours (`floorSurfaceY()`) on both platforms and dynamically centered 10-dot tank banner indicators (`drawTankBanner()`).
- **6 New Bold Kinetic-Bone Fish Species & 2 New Morphologies (14 → 20 Species, 6 → 8 Breeds)**:
  - **RoyalAngel** (*Royal Ember Angel*, *Silver Moon Angel*): Tall diamond-crested angelfish silhouette with flowing dorsal & ventral filament streamers.
  - **Swordtail** (*Sapphire Swordtail*, *Sunset Swordtail*): Streamlined body with an elongated lower caudal needle sword extension.
  - Plus **Celestial Betta** (celestial gold/sapphire veil-tail) and **Opal Clown** (moonlit pearl/coral bands).
  - Preserved full backward compatibility with pre-`rc.15` ESP32 NVS v2 saves via `kCoreStarterMask` + automatic starter-mask union on load.
- **Random Nocturnal Firefly Effect (`aquarium_sim.cpp`, `aquarium_renderer.cpp`, `AquariumEngine.kt`, `AquariumCanvasRenderer.kt`)**:
  - Organic random drifting waves (`18–36 s`) plus quiet stray sparks (`7–15 s`) with soft sinusoidal breath pulsing in warm-gold (`#FFE082`) and moonlit-silver (`#D8F2FF`), slightly livelier in nocturnal/sanctuary worlds and welcoming softly ~2 s after boot or biome change.
  - Strictly bounded zero-allocation pools (`MAX_FIREFLIES = 8` with dirty-tile tracking on ESP32-32E; `MAX_FIREFLIES = 14` with power-save-aware halos on Android).
  - Added ESP32 Serial CLI `fireflies` command, `tank <0-9>`, `unlock/add <0-19>`, and live `fireflies=` count in `status`.
- **Android Soundscape & Testing (`AquariumSoundEngine.kt`, `AquariumEngineTest.kt`, `test_main.cpp`)**:
  - Added 4 custom 4-bar nocturnal Deep Sleep Rhodes progressions tailored to `MIDNIGHT_PIER`, `TORII_SHRINE`, `SUNKEN_RUINS`, and `COASTAL_CLIFFS`.
  - Added native Unity test `test_new_biomes_new_breeds_and_random_fireflies` (15/15 PASS) and Android JUnit test `newNocturnalEnvironmentsNewBreedsAndRandomFirefliesRunCleanly` (13/13 PASS).

---

## [0.2.0-rc.14] — 2026-11-29 (Test Candidate / Prerelease — Rebranded to Pixel Pond)

### Changed (Project & App Rebrand to **Pixel Pond**)
- **Repository & Brand Identity**: Renamed repository to `https://github.com/Denberg28/pixel-pond` and updated project identity across Android, ESP32-32E, CI/Release pipelines, documentation, and Reels (`reels/` & `reels/finding_you/`) to **Pixel Pond**.
- **Android App & Live Wallpaper (`strings.xml`, `settings.gradle.kts`, `build.gradle.kts`)**:
  - Updated launcher name to **`Pixel Pond`** and Live Wallpaper label to **`Pixel Pond Live`** (`versionCode = 14`, `versionName = 0.2.0-rc.14`).
  - Preserved `applicationId = com.denberg28.digitalaquarium` and `SharedPreferences` keys so existing phone installs upgrade smoothly to **Pixel Pond** without losing settings.
- **ESP32-32E Firmware & Release Packaging (`src/main.cpp`, `src/serial_cli.cpp`, `.github/workflows/`)**:
  - Updated Serial boot banner and CLI header to **Pixel Pond** while preserving NVS save schema (`SAVE_SCHEMA_VERSION`) and CRC32 compatibility.
  - Updated GitHub Actions CI & Release workflows to publish `pixel-pond-v*-android.apk` and `pixel-pond-v*-e32r40t-*.bin` artifacts.

---

## [0.2.0-rc.13] — 2026-11-29 (Test Candidate / Prerelease — Reel-Style Flowing Fish Animation & Full Feature Sanitization)

### Improved (Reel-Adapted Smooth, Flowing & Alive Fish Motion)
- **Living harmonic figure-8 flow ribbon (`AquariumEngine.kt`)**:
  - Replaced straight-line waypoint hopping during `CRUISE` with the Reel's continuous, infinitely differentiable braided figure-8 harmonic flow (`sin(φ)` horizontal sweep + `sin(2φ)·0.48 + cos(h·φ)·0.52` vertical ribbon) tracking both curve position and exact analytical tangent velocity `(rvx, rvy)` so fish glide effortlessly across the tank like live water.
  - Added slowly drifting orbit centers & amplitudes (`flowDriftTimer` every `10–18 s`, visiting biome landmarks) and seamless flow re-anchoring (`reanchorFlowToCurrentPosition()`) after feeding, startling, surface kisses, carouseling, pauses, breed switches, and portrait ↔ landscape rotation.
- **Velocity-coupled continuous 3D turning (`tanh(vx / turnSoftness)`)**:
  - Replaced threshold-delayed linear ramps with smooth, frame-rate independent exponential (`1 - exp(-dt * rate)`) velocity-coupled `tanh()` foreshortening and matching spine C-curve `turnBend`, delivering identical liquid fluidity across 30 / 60 / 90 / 120 Hz displays with zero sideways sliding or snap-flipping.
  - Upgraded `BabyFishEntity` with the exact same smooth `tanh()` turning, `turnBend` C-curve rendering (`AquariumCanvasRenderer.kt`), and juvenile figure-8 exploration.

### Sanitized (Full Feature & Edge-Case Audit)
- **Wall-climbing Janitor Fish viewport clearance (`AquariumEngine.kt`)**: Adjusted glass-wall climbing offset from `4.5 u` to `7.5 u` so the entire wagging tail silhouette stays unclipped inside both left and right screen edges.
- **Live Wallpaper bottle tap handling (`AquariumWallpaperService.kt`)**: Tapping a floating glass bottle on the Live Wallpaper now cleanly dissolves it into golden ripples and bubbles instead of dropping pellets on top of it.
- **Modal sheet visibility & multi-touch guards (`GearMenuSheet.kt`, `BottleLetterSheet.kt`, `MainActivity.kt`, `AquariumView.kt`)**: Added explicit `showing` flags and touch-interception disable during fade-out transitions, guarded gear button auto-dim while `BottleLetterSheet` is open, handled `ACTION_POINTER_UP` for multi-finger pointer safety, and sanitized stale comments.
- **Automated testing (`AquariumEngineTest.kt`)**: Added `reelStyleHarmonicFlowMovesSmoothlyWithoutJerksOrWallClipping` (12/12 Android JUnit tests passing).

---

## [0.2.0-rc.12] — 2026-11-29 (Test Candidate / Prerelease — Natural Live Fish Turning & Floating Message in a Bottle)

### Improved (Natural Live Fish & Water Animation)
- **Eliminated unnatural instant fish flipping (`AquariumEngine.kt`, `AquariumCanvasRenderer.kt`)**:
  - Replaced binary 1-frame `-1 ↔ +1` mirroring with smooth continuous 3D horizontal turn foreshortening (`facingScale` gliding smoothly over `~0.42 s`) paired with natural spine C-curve bending (`turnBend`) and a subtle speed dip while arcing through turns.
  - Added look-ahead glass-wall avoidance (`56 u` soft curving before touching the edges), forward-biased sweeping cruise waypoints, hysteresis facing commitment (`11.5 u/s` threshold + `0.90 s` turn dwell cooldown), vertical-biased personal-space gliding, and biological burst-and-glide tail propulsion (`glidePhase`) for both adult and baby fish.
  - Upgraded the water surface to a shared multi-harmonic live wave (`surfaceWaveY()`) used by both the renderer and surface buoyancy.

### Added (Floating "Message in a Bottle" — Soul-Safe Letters & Minimalist Doodle Art)
- **Floating Glass Bottle (`BottleEntity` in `AquariumEngine.kt` & `AquariumCanvasRenderer.kt`)**:
  - Periodically drifts in along the living water surface (`~8.5 s` first arrival, then every `28–54 s`), bobbing and tilting realistically with the local wave slope, with a warm parchment glow inside its corked glass silhouette.
  - Tapping the bottle (`AquariumView.kt`) dissolves it into golden ripples + rising bubbles, plays a soft 3-note Rhodes harp bloom (`AquariumSoundEngine.playBottleChime()`), and opens a calm matte dark-slate letter sheet (`BottleLetterSheet.kt`) without dropping food.
- **34 Soul-Safe Notes & 8 Minimalist Doodle Artworks (`BottleMessageCatalog.kt` & `BottleLetterSheet.kt`)**:
  - Non-repeating shuffled deck (`BottleMessageCatalog.Deck`) of short poetic stories, awakening words, gentle inspirations, grounded motivations, comforting soul messages, and **8 custom high-DPI vector doodle artworks** (`Crescent Moon Sea`, `Origami Boat`, `Lotus Bloom`, `Mountain Sunrise`, `Drifting Wish Lantern`, `Whale Starlight`, `Zen Cairn`, `Compass Rose`), with **`✦ Another Note`** and **`Release to Water`** actions.
- **Automated testing (`AquariumEngineTest.kt`)**: Added `fishSwimmingNeverRapidlyFlipsAndTurnsSmoothly` and `messageInABottleFloatsOnSurfaceOpensAndCatalogIsRichAndSafe`.

---

## [0.2.0-rc.11] — 2026-11-29 (Test Candidate / Prerelease — Seamless Harmonious Rhodes & Calming Deep Sea Ocean Waves)

### Upgraded & Added (Android Soundscape & Settings)
- **Seamless, harmonious Deep Sleep Rhodes progressions (`AquariumSoundEngine.kt`)**:
  - Replaced free-running random note timers with a steady, unhurried **4-bar harmonic chord cycle** at resting-heartbeat tempo (`~58–64 BPM` with subtle `±3%` human rubato), so every bar resolves seamlessly back to bar 1 — never rushed, never awkwardly empty, and always consonant.
  - Each of the 6 aquariums now has a custom 4-chord progression (`Iwagumi Cmaj9–Am9–Fmaj9–G6/9`, `Zen Koi D5/9–Bm7–Gmaj9–A7sus4`, `Coral Fmaj9–G6–Dm9–Cmaj9`, `Bamboo Gmaj9–Em9–Cmaj9–Dsus4`, `Abyssal Dm9–Cmaj7–Gm9–Am7`, `Amazon Am9–Fmaj9–Dm9–Em9`) with gently rolled left-hand bass chords and 4 rotating melodic contour motifs.
- **Calming Stereo Deep Sea Ocean Waves (`AquariumSoundEngine.kt`, `GearMenuSheet.kt`, `AquariumPrefs.kt`, `MainActivity.kt`)**:
  - Synthesized an infinite, zero-seam dual-band stereo ocean wave layer: warm enveloping **deep-sea sub-ocean rumble** (`45–110 Hz`) + silky **receding foam wash** (`160–480 Hz`) shaped by an organic `11.5 s` rolling swell × `29 s` tide-depth envelope with `1.6 s` stereo left/right shore drift and gentle harmonic ducking (`~16%` max) around blooming Rhodes chords.
  - Added an independent **`Deep Sea Waves`** toggle in Settings (both **`Deep Sleep Rhodes`** and **`Deep Sea Waves`** default ON and fade seamlessly with zero clicks; either can be enjoyed solo or together in the app, while Live Wallpaper stays silent).
- **Retained horizontal scrolling `ENVIRONMENT` strip** matching `Fish 1` & `Fish 2` in `GearMenuSheet.kt`.

---

## [0.2.0-rc.10] — 2026-11-29 (Test Candidate / Prerelease — Horizontal Scrolling Environment Selector)

### Refined (Android Settings UI)
- **Horizontal scrolling Environment strip (`GearMenuSheet.kt`)**:
  - Converted the `ENVIRONMENT` selector from a 2×3 vertical grid to a compact horizontal scrolling chip strip matching `Fish 1` and `Fish 2`, making the matte Settings sheet noticeably sleeker in both portrait and landscape orientations.
  - Auto-scrolls the `ENVIRONMENT` strip smoothly to the active biome whenever Settings opens or `✦ Random` rolls a new mix.

---

## [0.2.0-rc.9] — 2026-11-29 (Test Candidate / Prerelease — Deep Sleep Rhodes Ambient Piano)

### Added (Android High-DPI Live Port)
- **Real-time generative Deep Sleep Rhodes ambient piano (`AquariumSoundEngine.kt`)**:
  - Pure-Kotlin zero-allocation 24 kHz stereo 16-bit PCM synthesizer (`RhodesSynthCore`) running on a dedicated audio-priority thread (`AudioTrack`, zero bundled MP3 bloat, zero extra permissions).
  - Authentic warm Rhodes timbre: 8-voice polyphony, 55 ms cosine-curved soft attack, fundamental + subtly detuned 2nd/3rd harmonics, dynamic low-pass damping (`760 Hz -> 300 Hz`), warm damped 4-comb + stereo allpass room reverb, whisper-soft pink-filtered underwater tide hush, and smooth tape-style soft clipping.
  - **Biome-aware harmonic scales across all 6 aquariums**: automatically shifts musical mood (Iwagumi C Maj 9, Zen Koi D Yo Pentatonic, Coral F Lydian, Bamboo G Pentatonic, Abyssal D Dorian Minor 9, Amazon A Minor 9) with a gentle chord bloom on tank switch/randomize.
  - **Subtle in-key reactive notes**: dropping food pellets plays 2 whisper-soft upper-octave Rhodes droplets; tapping water ripples plays a soft mid-register resonant note.
  - **Clean Settings & Android Audio Focus (`GearMenuSheet.kt`, `MainActivity.kt`, `AquariumPrefs.kt`)**: single **`Deep Sleep Rhodes`** toggle in Settings (persisted), automatic duck/pause on calls or Spotify/YouTube (`AudioManager` AudioFocus), click-free fade-out on `onPause()`, and **silent in Live Wallpaper mode** (`AquariumWallpaperService.kt`).
- **Automated DSP testing (`AquariumEngineTest.kt`)**: Added `deepSleepRhodesSynthRendersCleanStereoPcmAcrossAllSixBiomes` verifying clean audible stereo PCM, zero clipping, chimes, and smooth fade-to-silence across all 6 biomes.

---

## [0.2.0-rc.8] — 2026-11-29 (Test Candidate / Prerelease — Landscape/Portrait Toggle & Random Mix Button)

### Added (Android High-DPI Live Port)
- **Quick Controls bar in Settings (`GearMenuSheet.kt`, `MainActivity.kt`, `AquariumPrefs.kt`)**:
  - **`↻ Landscape` / `↻ Portrait` button**: Instantly switches between sensor-landscape and sensor-portrait modes with zero activity restart or simulation reset, persists `OrientationMode` in `AquariumPrefs`, and keeps the button label synchronized on `onConfigurationChanged()`.
  - **`✦ Random` mix button (`AquariumEngine.randomizeMix()`)**: One-tap mixes a fresh random environment (always different from the current tank) together with two distinct random fish breeds (`Fish 1 != Fish 2`), auto-scrolls the Fish 1 & Fish 2 strips to highlight the rolled species, and saves immediately so the Live Wallpaper updates in sync.
- **Smooth live orientation rescaling (`AquariumEngine.setWorldSize()`)**: Rescales active occasional visitors (Seahorse, Moon Jellyfish, Sea Turtle, Minnows, Manta) and keeps wall-climbing Janitor Fish flush to the glass when flipping portrait ↔ landscape live.
- **Automated testing (`AquariumEngineTest.kt`)**: Added `randomizeMixSwitchesEnvironmentAndPicksTwoDistinctFishBreeds` covering 20 consecutive random mixes interleaved with portrait ↔ landscape resizes.

---

## [0.2.0-rc.7] — 2026-11-29 (Test Candidate / Prerelease — Lockscreen Pause Fix & Full Feature Sanitization)

### Fixed (Android Live Wallpaper Lockscreen Pause)
- **Eliminated lockscreen "pause once" freeze (`AquariumWallpaperService.kt`)**:
  - Removed the asynchronous `ACTION_SCREEN_OFF` broadcast receiver that could race with `WallpaperService.onVisibilityChanged(true)` on lock-screen wake and stall the render loop.
  - Replaced plain `isVisible` cross-thread reads with `@Volatile visibleFlag` & `@Volatile running` synchronized strictly from `onVisibilityChanged()`, `onCreate()`, and `onDestroy()`.
  - Removed `Surface.setFrameRate()` completely so OEM Keyguard / HyperOS / MIUI compositors never pause or stall the lockscreen surface during wake.
  - Added `onSurfaceRedrawNeeded()`, SystemUI `"android.wallpaper.wakingup"` command wake handling, `holder.surfaceFrame` dimension fallback, and self-healing restarts in `onOffsetsChanged()`, `onTouchEvent()`, and `onCommand()`.
  - Replaced absolute `postAtTime()` deadlines with bounded relative `postDelayed(this, sleepMs)` (`4..33 ms` normal / `4..50 ms` Battery Saver) so Doze/suspend clock jumps can never stall a frame, and cleared the biome title pill (`engine.clearBanner()`) so no HUD banner pops up over the lock-screen clock.

### Sanitized & Hardened (Full Feature Review)
- **Simulation & Input Hygiene (`AquariumEngine.kt`, `AquariumView.kt`)**:
  - Added `isFinite()` guards across `setWorldSize()`, `dropFoodAt()`, `triggerRippleAt()`, and `update()` so `NaN`/infinite inputs can never corrupt simulation state (verified by new JUnit test `sanitizationGuardsRejectNonFiniteInputsAndClearBannerWorks`).
  - Added zero-size view guard and strict single-finger `activePointerId` tracking in `AquariumView.kt` so accidental multi-touch / palm touches never misfire horizontal biome swipes.
- **Storage, Manifest & Lifecycle Hygiene (`AndroidManifest.xml`, `AquariumPrefs.kt`, `GearMenuSheet.kt`, `MainActivity.kt`, `AquariumCanvasRenderer.kt`)**:
  - Disabled cloud auto-backup (`android:allowBackup="false"`), replaced modulo biome loading with safe `entries.getOrElse`, and stripped legacy `rc.2`/`rc.3` SharedPreferences keys (`brightness_norm`, `crisp_glow`) automatically on save.
  - Made `GearMenuSheet` dynamically recompute its centered width on `onSizeChanged()` across portrait ↔ landscape rotations, added `MainActivity.onDestroy()` cleanup of all pending `Handler` callbacks + render loop, and tracked `cachedSurfaceY` in `AquariumCanvasRenderer.ensureStaticCache()`.
- **Documentation & Release Notes Hygiene**: Updated `README.md` and `.github/workflows/release.yml` to accurately reflect the current sanitized Android feature set (no Android brightness swipe or debug action buttons, minimal Settings, living guests, and lockscreen-safe Live Wallpaper).

---

## [0.2.0-rc.6] — 2026-11-29 (Test Candidate / Prerelease — Zero-Delay Home/Lock Screen Live Wallpaper)

### Optimized (Android Live Wallpaper Responsiveness & Smoothness)
- **Eliminated home-screen & lock-screen movement delay (`AquariumWallpaperService.kt`)**:
  - Moved wallpaper simulation & `lockHardwareCanvas()` rendering onto a dedicated display-priority `HandlerThread("AquariumWallpaperRender", THREAD_PRIORITY_DISPLAY)`, completely isolating frame delivery from main-thread launcher/keyguard IPC bursts during unlock and home-screen page swipes.
  - Removed the `ACTION_SCREEN_ON` / `PowerManager.isInteractive` startup gate on `onVisibilityChanged(true)` and executed frame 0 immediately via `postAtFrontOfQueue`, eliminating the 300–800 ms lock-screen wake freeze while still halting immediately (`0 FPS`) on `ACTION_SCREEN_OFF` or occlusion.
  - Switched from 24/45 FPS (which caused 2:3 pulldown judder and `SurfaceFlinger` display-mode switch stalls) to a rock-steady monotonic **`30 FPS`** (`33 ms`, dividing evenly into `60 Hz`, `90 Hz`, and `120 Hz` OLED panels, `20 FPS` in Battery Saver) with `Surface.CHANGE_FRAME_RATE_ONLY_IF_SEAMLESS` (API 31+) for zero unlock/touch refresh hiccups while keeping ~75% frame savings vs 120 Hz.

---

## [0.2.0-rc.5] — 2026-11-29 (Test Candidate / Prerelease — Janitor Fish Orientation Fix & Ultra-Low-Power Live Wallpaper)

### Fixed & Optimized (Android High-DPI Live Port)
- **Fixed Janitor Fish orientation (`computeJanitorTransform()` in `AquariumEngine.kt` & `AquariumCanvasRenderer.kt`)**:
  - Corrected left glass-wall rotation so the Janitor Fish ALWAYS leads nose-first (`-90°` climbing UP, `+90°` descending DOWN) with its flat suction belly pressed flush against the glass (`4.5 u` from edge) and its dorsal sail fin facing into open water on BOTH left and right walls.
  - Added smooth seabed slope pitch alignment (`crawler.floorPitch`) so its flat belly hugs contoured substrate mounds and valleys naturally while grazing, with mouth-aligned micro-bubbles.
  - Added exhaustive 6-orientation JUnit verification (`janitorFishOrientationMatchesDirectionAndSurfaceOnFloorAndBothWalls`).
- **Optimized Live Wallpaper power consumption (`AquariumWallpaperService.kt` & `AquariumCanvasRenderer.kt`)**:
  - Replaced continuous 90–120 Hz `Choreographer` wakeups with a true **sleep-between-frames VSync scheduler** (`Handler.postDelayed` -> single `Choreographer` callback): calm **24 FPS** idle cadence (80% fewer frames on 120 Hz phones), smooth **45 FPS** boost for `3 s` on home-screen tap, automatic **15 FPS** in Android Battery Saver (`ACTION_POWER_SAVE_MODE_CHANGED`), and **0 FPS instant halt** on `ACTION_SCREEN_OFF` / occlusion.
  - Added Android 11+ (`API 30+`) native `Surface.setFrameRate()` hint so LTPO 120 Hz OLED screens drop hardware refresh rate to match the calm wallpaper cadence.
  - Enabled `wallpaperPowerSave` deeper pure-black (`#000000`) OLED backdrop (`24%` top gradient fade) so >95% of home-screen pixels stay powered off.

---

## [0.2.0-rc.4] — 2026-11-29 (Test Candidate / Prerelease — rc.2 Vivid Palette + rc.3 Settings + Living Guests & Perf Optimization)

### Changed & Added (Android High-DPI Live Port)
- **Restored `v0.2.0-rc.2` vivid high-contrast OLED colors** across all 6 biomes, 14 fish species, flora, bubbles, shells, hardscape, and launcher icon while **retaining the clean `v0.2.0-rc.3` minimal matte dark-slate Settings sheet** (`GearMenuSheet.kt` & matte charcoal/silver `GearIconButton`).
- **Removed brightness control** completely from Android Settings, left-edge gesture handling (`AquariumView.kt`), window attributes (`MainActivity.kt`), preferences (`AquariumPrefs.kt`), and canvas HUD (`AquariumCanvasRenderer.kt`) so Android's native brightness handles dimming cleanly with zero touch interference.
- **Living occasional aquarium guests (`AquariumEngine.kt` & `AquariumCanvasRenderer.kt`)**:
  - **Janitor Fish (Pleco / algae-eater)**: Cruises along the contoured seabed, grazes rocks with tiny micro-bubbles, scavenges fallen pellets, and occasionally climbs vertically up & down the left or right aquarium glass wall!
  - **Seahorse**: Upright curled-tail golden silhouette with fluttering dorsal fin ray bobbing gently and pausing near flora.
  - **Moon Jellyfish**: Smooth dome-bell pulsing propulsion with 3 trailing sinuous tendrils.
  - **Sea Turtle**: Clean geometric hexagonal shell gliding serenely with rhythmic front flipper strokes.
  - Joined by occasional **Schooling Minnows**, **Manta Ray**, **Mini Coral Crab**, and **Golden Glass Shrimp** on a lively, natural cadence (`22–46 s` visitors, `26–52 s` floor/glass cleaners).
- **Graphics & performance optimization (`AquariumCanvasRenderer.kt`)**:
  - Removed glow-pass branching & brightness bar rendering (pure single-pass crisp vector strokes).
  - Added precomputed 256-entry `sinLut` (`fastSin`) and pre-cached seabed, pebble, and seaweed-base coordinates per resize/biome switch for silky-smooth zero-allocation 60–120 FPS rendering.

---

## [0.2.0-rc.3] — 2026-11-29 (Test Candidate / Prerelease — Simplified Settings & Naturalistic Palette)

### Refined (Android High-DPI Port — Calm Gallery Aesthetics & Minimal Settings)
- **Simplified Settings sheet (`GearMenuSheet.kt`)**:
  - Removed all debug/demo action buttons (`Feed`, `Reunion`, `Surface Kiss`, `Hatch Child`, `Tide Surge`, `Visitor`, `Crawler`), removed verbose subtitles, removed redundant breed sublabels & gesture hint copy, and removed the neon-aura switch.
  - Centered clean dark-slate sheet (`#111317` charcoal surface, `#282D36` hairline border, soft off-white `#ECEFF4` text, brushed-silver slider & neutral switches) with only the essentials: **Environment** (6 biomes), **Fish 1** & **Fish 2** (14 breeds + subtle `Reset` when customized), **Brightness**, **Keep Screen On**, and **Set as Live Wallpaper**.
  - Restyled the top-right auto-dimming gear button (`GearIconButton`) to matte charcoal & brushed silver (`#C5CDD8`) with zero neon ring.
- **Naturalistic, professional dark-glass color palette (`AquariumCatalog.kt` & `AquariumCanvasRenderer.kt`)**:
  - Replaced hyper-saturated laser-neon hues across all **6 biomes**, **14 fish breeds**, flora, bubbles, food pellets, seashells, visitors, crawlers, and HUD bars with calm, balanced, museum-aquascape tones (~45–68% saturation) while preserving razor-sharp high-DPI vector clarity against pure `#000000` OLED depth.
  - Improved portrait-mode bamboo culm node spacing (`62 u` vertical interval in tall portrait viewports) for cleaner visual breathing room.

---

## [0.2.0-rc.2] — 2026-11-29 (Test Candidate / Prerelease — Android High-DPI Live Port)

### Added (Android High-DPI Live Port — Fullscreen OLED App + Live Wallpaper + Gear Menu)
- **Native Android High-DPI OLED Port (`android/`, `com.denberg28.digitalaquarium`, API 24–35)**:
  - **60–120 FPS VSync hardware-accelerated Canvas renderer (`AquariumCanvasRenderer.kt`)**: Pure `#000000` OLED ink-black depth, anti-aliased native-pixel vector strokes (`Cap.ROUND`, `Join.ROUND`), resolution-independent portrait & landscape adaptive world scaling (`AquariumEngine.kt`), cached seabed spline `Path` & `LinearGradient`, and zero per-frame heap allocations in `onDraw()`.
  - **Auto-dimming top-right `⚙` Gear Menu (`MainActivity.kt` + `GearMenuSheet.kt`)**:
    - **Aquarium Environment selector**: Live switching across all **6 themed biomes** (`Iwagumi Nature`, `Zen Koi Pond`, `Coral Reef Lagoon`, `Bamboo Sanctuary`, `Abyssal Trench`, `Amazon Blackwater`).
    - **Fish Breed / Type Mix-and-Match**: Independent selectors for **Fish 1 (Hero)** and **Fish 2 (Companion)** across all **14 Bold Kinetic-Bone species** (`Neon Drift`, `Ember Tetra`, `Moon Jelly`, `Jade Loach`, `Kohaku Koi`, `Yamabuki Ogon`, `Ocellaris Clown`, `Regal Blue Tang`, `Sapphire Betta`, `Rose Petal Betta`, `Lantern Angler`, `Ghost Dragonet`, `Turquoise Discus`, `Pigeon Discus`) plus one-tap **Reset Pair** to match the tank's native couple.
    - **Live Actions & Display Controls**: `Feed`, `Reunion`, `Surface Kiss`, `Hatch Child`, `Tide Surge`, `Visitor`, `Crawler`, perceptual gamma brightness slider, `Keep Screen On`, optional `Subtle Neon Aura` (off by default = razor zero-fog), and **Set as Live Wallpaper**.
  - **Built-in Android Live Wallpaper (`AquariumWallpaperService.kt`)**: Hardware-accelerated (`lockHardwareCanvas()` on API 26+) home/lock-screen wallpaper sharing the exact same engine, renderer, tap-to-feed/ripple interactions, and `SharedPreferences` settings as the Gear Menu.
  - **Touch Gestures (`AquariumView.kt`)**: Tap top 40% to feed, tap bottom for ripples, swipe left/right to switch aquariums, swipe vertically along left edge for smooth anti-bleed window brightness + fade-away left bar.
- **CI/CD & Automated Android Unit Tests**:
  - Added JUnit test suite (`AquariumEngineTest.kt`) covering all 6 biomes, 14 mix-and-match breeds, portrait/landscape resizing, feeding, carouseling, baby lifecycle, and 40-second 60 FPS endurance.
  - Updated `.github/workflows/ci.yml` and `.github/workflows/release.yml` to build, test, and publish `digital-aquarium-<TAG>-android.apk` alongside all ESP32-32E binaries and `SHA256SUMS.txt`.

---

## [0.2.0-rc.1] — 2026-11-28 (Test Candidate / Prerelease)

### Added (5 New Aquariums, 6 Fish Breeds & Horizontal Swipe Navigation)
- **6 Complete Themed Aquariums (original Iwagumi + 5 new biomes)** selectable anytime via **horizontal swipe left/right** (`|dx| >= 48 px`) or Serial CLI (`tank <0-5>` / `next`), persisted automatically across reboots with a minimal fade-away top-center title banner + 6 page dots:
  1. **Iwagumi Nature** (`0`): **Neon Drift** & **Ember Tetra** (`SleekTetra`) — 3 Seiryu stones, spider driftwood, grouped Vallisneria, Dwarf Hairgrass, corner glass CO₂ diffuser.
  2. **Zen Koi Pond** (`1`): **Kohaku Koi** & **Yamabuki Ogon** (`RoyalKoi`: elongated 4-rib frame + twin curved whisker barbels) — floating lily pads with pink lotus blooms, terraced mossy river boulders, pond reeds.
  3. **Coral Reef Lagoon** (`2`): **Ocellaris Clown** & **Regal Blue Tang** (`ReefClown`: plump lively reef silhouette with contrasting stripe/tail bands) — twin sculpted reef shelves, branching neon Staghorn corals, swaying sea anemone tufts.
  4. **Bamboo Sanctuary** (`3`): **Sapphire Betta** & **Rose Petal Betta** (`VeilBetta`: flowing triple-ray halfmoon silk veil tail + dorsal silk ribbon) — tall segmented underwater bamboo culms with paired leaves and layered zen slate slabs.
  5. **Abyssal Biolume Trench** (`4`): **Lantern Angler** & **Ghost Dragonet** (`DeepAngler`: deep-sea bone frame + bobbing curved bioluminescent esca fishing lure) — steep volcanic basalt canyon walls and twin glowing hydrothermal vent chimneys emitting rising micro-bubble plumes.
  6. **Amazon Blackwater** (`5`): **Turquoise Discus** & **Pigeon Discus** (`AmazonDiscus`: tall noble 4-rib curved disc silhouette) — overhanging cypress root arches, warm tannin midnight crest fading to pure black, sunken driftwood log, and ribbed Amazon sword rosettes.

### Hardened & Optimized (Final Features, Animation, Optimization & Security Audit)
- **Security — CRC32-protected touch calibration (`TouchCalRecord`)**: Added IEEE CRC32 + ADC span sanity checks to `tcal_v2` in `src/local_storage.cpp` so corrupt NVS flash can never brick resistive touch input.
- **Security — Hardened Serial CLI parsing**: Discards non-printable control bytes (`< 0x20` / `> 0x7E`) and replaces unchecked `atoi()` with strict bounded `parseIntSafe()` across all commands.
- **Compatibility — Schema v2 + automatic v1 -> v2 NVS migration**: `AquariumSaveData` v2 persists `active_tank_id` (`0..5`) and automatically migrates existing `state_v1` saves on boot without losing user feed/eaten counts or brightness.
- **Optimization — Precomputed O(1) seabed contour LUT**: Replaced per-column floating-point seabed math inside `drawWaterBackdrop()` with a `480 × 2 B` (`960 B`) `floor_y_lut_` rebuilt only on biome switches; keeps ping-pong DMA at `30 KB` and zero heap allocation in `loop()`.
- **Ergonomics — Unified swipe-safe gesture recognizer**: Lift-confirmed feeding/ripple taps prevent accidental pellet drops or ripples during horizontal tank swipes or left-edge vertical brightness drags.

---

## [0.1.0-rc.9] — 2026-11-28 (Test Candidate / Prerelease)

### Added (Left-Edge Vertical Brightness Swipe & Anti-Bleed Fade-Away Bar)
- **Left-edge vertical brightness swipe (`TouchAction::BrightnessDrag`)**: Swiping vertically along the left edge (`x <= 64 px`, `>= 10 px` vertical movement) smoothly adjusts hardware PWM backlight brightness relative to its current level (swipe UP = brighter, swipe DOWN = dimmer) with median-of-3 lift-glitch filtering and automatic NVS persistence (debounced to protect flash). Quick taps along the left edge without vertical movement still feed fish or spawn water ripples cleanly on lift (zero dead zone).
- **Anti-bleed perceptual gamma dimming**: Lowered safe backlight floor to `BACKLIGHT_MIN = 8` (default `150`) with a perceptual **gamma 1.8 curve** (`config::backlightNormToPwm()` / `backlightPwmToNorm()`), giving ultra-fine dark-room dimming control that eliminates IPS/TFT edge backlight bleed against pure ink-black water.
- **Minimal fade-away background brightness bar (`AquariumRenderer::drawBrightnessBar()`)**: Displays a slim recessed obsidian-and-cyan pill (`x = 14`, `y = 64..244`, clear of both the water surface and corner glass CO₂ diffuser) topped with a tiny sun ring icon; holds for `1.5 s` after release and smoothly fades to `0.0` alpha over `0.85 s`. Scoped strictly to dirty tile column 0 so `prev | curr` erases every pixel back to pure `0x000000` black with zero ghosting or glare bleed.

---

## [0.1.0-rc.8] — 2026-11-28 (Test Candidate / Prerelease)

### Added & Refined (Natural Couple Independence & Iwagumi Nature Aquascape)
- **Authentic bonded-pair independence & Reunion Carouseling (`FishState::Carouseling`)**: Rebalanced couple behavior from forced inseparable following to genuine real-aquarium pair ethology — both fish explore independently ~78% of the time (inspecting stones, driftwood, fronds, and full-tank open water, with a `30 px` personal-space cushion so they never awkwardly stack), punctuated every `18–36 s` by either a graceful French-Angelfish-style **Reunion Carousel** (`4.2–6.5 s` opposite-side oval orbit before parting into opposite halves of the tank) or a relaxed parallel glide (`42 px` comfortable spacing). Added Serial CLI `dance` trigger.
- **Takashi Amano Iwagumi Nature Aquascape (0 bytes extra RAM, zero fog)**:
  - **Sloped Iwagumi substrate contour (`config::floorSurfaceY(x)`)**: Gentle dark mounds beneath the left and right stone formations dipping into an open central sandy valley; shells, crawlers, kelp, and sinking pellets rest naturally along the live slope.
  - **3-Stone Seiryu rock formation (`Oyaishi`, `Fukuishi`, `Soeishi`)**: Deep obsidian fill (`0x050E16`) with crisp angular silhouettes (`0x1B465E`) and subtle Seiryu mineral facet ridges (`0x2E6E8E`), layered cleanly in front of the background plants and wood.
  - **Minimalist Spider-Driftwood & grouped flora**: Arching spider-driftwood branch behind the left stones, emerald Vallisneria fronds clustered organically behind the left and right rocks (leaving calm Iwagumi negative space in the center), and low foreground Dwarf Hairgrass tufts (`0x14B864`) tucked around rock bases.
  - **Subtle glass CO₂ diffuser corner**: Delicate glass J-stem and ceramic diffuser cup tucked at far-left (`x = 24`) releasing steady micro-bubbles (`r = 2`) every `2.0–4.4 s`.

---

## [0.1.0-rc.7] — 2026-11-28 (Test Candidate / Prerelease)

### Added & Refined (Living Aquarium Environment & Gradual Tide Seashells)
- **Fish reaching the water surface (`FishState::SurfaceKiss`)**: The couple naturally rises up to kiss the water crest (`FISH_SURFACE_Y = 27 px`, every `16–34 s`), triggering an expanding surface ripple ring and exhaling 3 rising air bubbles before gracefully pitching back down into mid-water (often with their partner gliding along nearby). Added Serial CLI `surface` trigger.
- **Couple natural mouth bubbles & surface-pop micro ripples**: Resident fish organically exhale crisp tiny bubbles from their mouths every `4–10.5 s` while swimming; rising bubbles drift gently with the underwater tide and occasionally pop into delicate micro surface-rings when breaking the crest, joined by occasional floor pebble air-stone bubble wisps.
- **Living water ecosystem**: Added 10 crisp 1 px floating water/plankton motes (`Mote`) drifting organically with the live tide, subtle overhead light glints riding the surface wave peaks, and neon emerald kelp fronds that visibly lean and breathe with `floorCurrent()`.
- **Fixed gradual bottom seashell tide physics**: Added weighty sand static friction (`abs(floor_current_) > 0.52` threshold), slow tide ramp (`dt * 0.18`), gradual sand-creep velocity (`~2–4.5 px/sec` at peak tide instead of skating quickly), gentler floor-tap shifts, and longer `85–150 s` lifespans with smooth `6–8 s` sand-burial fades.

---

## [0.1.0-rc.6] — 2026-11-28 (Test Candidate / Prerelease)

### Changed (Crisp Zero-Fog Graphics, Performance & Standardized Bold-Bone Design)
- **Eliminated TFT LCD "fog" / hazy glow**: Removed wide murky dark-colored glow halos (`glow_col` outer smudge) across fish, child fish, kelp, visitors, crawlers, pellets, and bubbles. Deepened water backdrop to pure ink-black (`0x000000` rising to `0x020812` at surface) with crisp line-art floor pebbles and vivid high-contrast neon colors so every line pops razor-sharp on the ST7796S panel.
- **Rolled back & standardized Bold Kinetic-Bone fish (`> o ((( >`)**: Replaced Option D (floating dorsal fin + crescent tail) with one unified [`AquariumRenderer::drawStandardBoneFish()`](src/aquarium_renderer.cpp) helper shared across **couple parents** (`NeonDrift` 58×22 px, `EmberTetra` 44×17 px, 3 wide-spaced ribs so bones never fuse), the **growing distinct-color child fish**, and **passing minnows**.
- **Standardized 3-tier vector line weights**: Added authoritative `STROKE_HERO_PX` (`1.65 px`), `STROKE_MEDIUM_PX` (`1.30 px`), and `STROKE_FINE_PX` (`0.95 px`) radii in `include/aquarium_config.h` applied consistently across all aquatic life, kelp, crawlers, and pearlescent bottom seashells.
- **~2× faster rendering & lighter SPI DMA traffic**: Single-pass crisp strokes halve `drawWideLine` software CPU work per frame, while tighter dirty-tile envelopes reduce SPI bytes flushed per frame.

---

## [0.1.0-rc.5] — 2026-11-28 (Test Candidate / Prerelease)

### Added
- **Single growing & departing child fish (`BabyFish`)**: The couple naturally hatches **1 child at a time** in a distinct neon palette different from their cyan & coral hues (**Pearl Mint**, **Soft Lavender**, **Rose Blush**, **Warm Lemon Gold**, or **Periwinkle Sky**). The baby starts tiny (`0.30×` scale) nestled near both parents (`Hatchling`), grows smoothly into an exploratory `Juvenile` that chases pellets to grow faster, and when mature (`0.76×` scale) emits farewell bubbles and glides gracefully off-screen into the open sea (`Departing`), leaving quiet couple time before the next child.
- **Affectionate couple behavior**: Increased tandem swimming frequency (`3.5–8.5 s` intervals, `6.5–11.5 s` paired glides), tighter side-by-side following, warm partner-biased cruise targeting (65% gravitation toward each other), and close-pass shimmer with rising bubble pairs.
- **Bottom seashells & shifting floor currents (`Shell`)**: Subtle pearlescent bottom seashells (`Scallop`, `Spiral`, `Clam`) rest along the obsidian substrate, slowly tumble and get swept off-screen or gently buried when shifting floor currents surge (or when tapped near the floor), and periodically uncover/drift back in.
- **Natural Slow / Average / Fast swimming paces (`SwimPace`)**: Resident fish and the growing child organically ease between dreamy slow glides (`0.56×`), relaxed cruising (`1.00×`), and brief lively bursts (`1.58×`) for natural, hypnotic movement.
- **Serial CLI triggers**: Added `baby` and `current [-1..1]` commands plus `baby` stage and `shells` count in `status`.

---

## [0.1.0-rc.4] — 2026-11-28 (Test Candidate / Prerelease)

### Added
- **Rare passing visitors (`Visitor`)**: Occasional background cameos (every 55–115 s, keeping the tank peaceful with only the couple fish ~75% of the time) — **Neon Minnow Trio** (3 tiny seafoam darts), **Moon Jelly** (pulsing lavender drifter with trailing tentacles), and **Manta Ray** (serene wide-winged deep-aqua glider) entering smoothly from off-screen and exiting cleanly.
- **Rare bottom crawlers (`Crawler`)**: Occasional floor cameos (every 65–135 s) — **Mini Neon Crab** (coral-pink with animated scuttling legs and waving pinchers) and **Glass Shrimp** (golden arched body with sweeping antennae) that crawl along the pebble floor, scavenge fallen food pellets, and do a cute sideways scuttle if tapped nearby.
- **Couple-fish random interactions**: Periodic playful tandem swimming (`FishState::SocialFollow`, every 16–34 s) and subtle greeting shimmer + shared bubble when the two resident fish pass close by each other.
- **Serial CLI cameo triggers**: Added `visit [0-2]` and `crawl [0-1]` commands in `src/serial_cli.cpp` for instant testing over `115200` baud Serial.

---

## [0.1.0-rc.3] — 2026-11-28 (Test Candidate / Prerelease)

### Changed
- **Option D Hybrid Fish Design (Rib + Floating Fins)**: Upgraded `AquariumRenderer::drawBoneFish()` and `kSpeciesCatalog[]` to larger, breathing proportions (`68×24 px` Neon Drift, `46×16 px` Ember Tetra) using smooth 4-segment quadratic Bezier curves: open curved snout arc, 3 generously spaced curved kinetic ribs (`11*S px` spacing — zero rib fusion), detached floating dorsal fin arc, sweeping crescent tail, and crisp hollow ring eye.
- **Two-pass layered glow for fish and kelp**: All outer bloom strokes now draw in Pass 1 and all bright neon core strokes draw on top in Pass 2, eliminating dark bloom notches between fish bones and beaded joint seams along the glowing emerald kelp fronds.
- **Anti-ghost dirty-tile margin**: Expanded `computeDirtyTiles()` vertical envelope and tank glass margins (`FISH_MARGIN_X = 56`, `FISH_MIN_Y = 54`) to enclose Option D's floating dorsal fin and crescent tail cleanly.

---

## [0.1.0-rc.2] — 2026-11-28 (Test Candidate / Prerelease)

### Fixed (from LAFVIN E32R40T Hardware Feedback)
- **Horizontal stripe glitches & ghost trails**: Replaced single-buffer full-width `pushSprite` loop (DMA buffer overwrite hazard) with double-buffered **ping-pong DMA strips** (`2 x 480x16` = 30 KB, `waitDMA()` + `pushImageDMA`) and a generously padded **`15x20` (`32x16 px`) dirty tile grid** (`prev | curr`) that cleanly erases all moved pixels.
- **Mirrored touch-to-feed alignment**: Inverted default E32R40T landscape Y-axis raw bounds (`TOUCH_RAW_Y_MIN = 3850`, `TOUCH_RAW_Y_MAX = 260`), upgraded `TouchFilter` to **drop-first + median-of-3** coordinate sampling, and tightened pellet spawn spread (`±10 px`) directly aligned under tapped X/Y.
- **Slow / choppy frame rate**: Coalesced dirty tile horizontal runs skip untouched dark water (5×–8× less SPI data), raised display SPI write clock to `55 MHz`, gated XPT2046 reads on `PIN_TOUCH_IRQ` (GPIO 36, ~60 Hz max) to eliminate shared-HSPI polling stalls, added a 256-entry `sin` LUT, and raised target cadence to `40 FPS`.

### Changed
- **Bold modern kinetic-bone fish design**: Removed outer polygon outline lines so floating bold rounded glowing bones (`drawWideLine` nose chevron `>`, hollow ring eye `o`, undulating curved rib arcs `(((`, and swinging open tail fork `>`) travel along a smooth sine-wave spine with vertical pitch tilt toward food.
- **Arduino IDE compatibility**: Added `#ifndef AQUARIUM_VERSION` fallback in `include/board_config.h` and dual ESP-IDF 4.x / 5.x (`Arduino-ESP32` Core 2.x & 3.x) Task Watchdog init in `src/main.cpp`.

---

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
