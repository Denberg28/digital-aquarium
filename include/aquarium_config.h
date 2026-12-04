#pragma once

#include <cmath>
#include <cstdint>

namespace config {

// UI — Tank dimensions and tile-based ping-pong DMA rendering
// 480x320 landscape divided into a 15x20 grid of 32x16 px dirty tiles.
// Two ping-pong DMA strip buffers (480x16x2 B each = 30 KB total) eliminate tearing and ghost trails.
constexpr int16_t TANK_WIDTH = 480;
constexpr int16_t TANK_HEIGHT = 320;
constexpr int16_t TILE_WIDTH = 32;
constexpr int16_t TILE_HEIGHT = 16;
constexpr uint8_t TILE_COLS = TANK_WIDTH / TILE_WIDTH;    // 15 cols (fits in uint16_t bitmask)
constexpr uint8_t TILE_ROWS = TANK_HEIGHT / TILE_HEIGHT;  // 20 rows
constexpr int16_t BAND_HEIGHT = 32;                       // Legacy compatibility alias
constexpr uint8_t BAND_COUNT = TANK_HEIGHT / BAND_HEIGHT; // 10 bands
constexpr int16_t WATER_SURFACE_Y = 20;                   // Top luminous surface line (px)
constexpr int16_t SUBSTRATE_TOP_Y = 298;                  // Minimalist dark floor start (px)

// UI — Theme colors (24-bit RGB888; converted cleanly to RGB565 in renderer)
// Pure ink-black depth eliminates TFT LCD fog/haze so standardized bold neon strokes look razor-sharp.
constexpr uint32_t COLOR_BG_TOP = 0x020812;        // Ultra-deep midnight near surface
constexpr uint32_t COLOR_BG_BOTTOM = 0x000000;     // Pure ink-black depth (maximum TFT contrast)
constexpr uint32_t COLOR_SURFACE_LINE = 0x26B8F0;  // Crisp luminous surface wave
constexpr uint32_t COLOR_SURFACE_GLOW = 0x0B3852;  // Subtle tight underside surface line
constexpr uint32_t COLOR_SUBSTRATE = 0x03070C;     // Clean minimal dark floor silhouette
constexpr uint32_t COLOR_PEBBLE = 0x10283B;        // Crisp minimal floor line and pebbles
constexpr uint32_t COLOR_STONE_FILL = 0x050E16;    // Deep obsidian Seiryu stone body
constexpr uint32_t COLOR_STONE_EDGE = 0x1B465E;    // Crisp Iwagumi stone silhouette line
constexpr uint32_t COLOR_STONE_RIDGE = 0x2E6E8E;   // Subtle Seiryu mineral facet ridge
constexpr uint32_t COLOR_WOOD_CORE = 0x4A3525;     // Minimalist spider-driftwood branch
constexpr uint32_t COLOR_WOOD_HIGHLIGHT = 0x73543A;// Fine driftwood upper edge accent
constexpr uint32_t COLOR_GRASS = 0x14B864;         // Foreground Dwarf Hairgrass tufts

constexpr uint32_t COLOR_PELLET_CORE = 0xFFC832;   // Crisp bright amber-gold food ring
constexpr uint32_t COLOR_PELLET_GLOW = 0xD97B12;   // Clean warm accent (no muddy haze)
constexpr uint32_t COLOR_BUBBLE_RIM = 0x4CE4FF;    // Razor-crisp hollow cyan bubble ring
constexpr uint32_t COLOR_BUBBLE_INNER = 0x000000;  // Pure black hollow bubble center
constexpr uint32_t COLOR_RIPPLE = 0x3AD2FF;        // Crisp water tap ripple

constexpr uint32_t COLOR_SEAWEED_CORE = 0x1BFF80;  // Vivid clean neon emerald Vallisneria frond
constexpr uint32_t COLOR_SEAWEED_GLOW = 0x073D22;  // Deep emerald accent

constexpr uint32_t COLOR_VISITOR_MINNOW = 0x6EFFD8;  // Crisp seafoam-mint passing minnows
constexpr uint32_t COLOR_VISITOR_JELLY = 0xD28EFF;   // Vivid lavender passing moon jelly
constexpr uint32_t COLOR_VISITOR_MANTA = 0x38D6FF;   // Crisp electric-aqua passing manta ray
constexpr uint32_t COLOR_CRAWLER_CRAB = 0xFF6E7E;    // Vivid coral-pink floor crab
constexpr uint32_t COLOR_CRAWLER_SHRIMP = 0xFFD466;  // Crisp golden glass shrimp
constexpr uint32_t COLOR_MOTE = 0x286E8C;            // Subtle crisp floating water dust motes
constexpr uint32_t COLOR_FIREFLY_GOLD = 0xFFDA78;    // Warm golden nocturnal firefly core
constexpr uint32_t COLOR_FIREFLY_SILVER = 0xAFE8FF;  // Pale moonlit silver-aqua firefly core
constexpr uint32_t COLOR_HUD_TRACK = 0x06131D;       // Subtle dark recessed brightness track
constexpr uint32_t COLOR_HUD_BORDER = 0x1F5673;      // Crisp thin anti-bleed track outline
constexpr uint32_t COLOR_HUD_FILL = 0x26D8FF;        // Crisp neon cyan brightness level bar

// UI — Natural per-aquarium substrate contour (10 unique seabed profiles; precomputed to LUT in renderer)
inline int16_t floorSurfaceY(int16_t x, uint8_t tank_id = 0) {
  if (x < 0) x = 0;
  if (x >= TANK_WIDTH) x = TANK_WIDTH - 1;
  const float fx = static_cast<float>(x);

  switch (tank_id) {
    case 1: {  // Zen Koi Pond — gentle terraced riverbanks on sides, deep tranquil center basin
      const float dl = (fx - 68.0f) * 0.014f;
      const float dr = (fx - 412.0f) * 0.014f;
      const float bank = 9.0f / (1.0f + dl * dl) + 9.0f / (1.0f + dr * dr);
      return static_cast<int16_t>(SUBSTRATE_TOP_Y + 4.0f - bank);
    }
    case 2: {  // Coral Reef Lagoon — twin sculpted reef shelves flanking a sandy lagoon channel
      const float dl = (fx - 102.0f) * 0.013f;
      const float dr = (fx - 382.0f) * 0.013f;
      const float shelf = 11.0f / (1.0f + dl * dl) + 10.0f / (1.0f + dr * dr);
      return static_cast<int16_t>(SUBSTRATE_TOP_Y + 3.0f - shelf);
    }
    case 3: {  // Bamboo Lotus Sanctuary — serene flat-sloped temple floor
      const float gentle = 4.0f * std::sin(fx * 0.013f);
      return static_cast<int16_t>(SUBSTRATE_TOP_Y - 1.0f - gentle * 0.5f);
    }
    case 4: {  // Abyssal Biolume Trench — steep volcanic canyon walls dipping into deep dark trench
      const float dl = (fx - 76.0f) * 0.014f;
      const float dr = (fx - 404.0f) * 0.014f;
      const float ridge = 18.0f / (1.0f + dl * dl) + 16.0f / (1.0f + dr * dr);
      return static_cast<int16_t>(SUBSTRATE_TOP_Y + 6.0f - ridge);
    }
    case 5: {  // Amazon Blackwater Roots — higher left rootbank sloping gently into river silt
      const float dl = (fx - 86.0f) * 0.0095f;
      const float rootbank = 10.0f / (1.0f + dl * dl);
      return static_cast<int16_t>(SUBSTRATE_TOP_Y + 2.0f - rootbank);
    }
    case 6: {  // Midnight Pier — gently sloped harbor seabed deeper away from wooden pilings
      const float dl = (fx - 92.0f) * 0.010f;
      const float pier_bank = 8.0f / (1.0f + dl * dl);
      return static_cast<int16_t>(SUBSTRATE_TOP_Y + 2.0f - pier_bank);
    }
    case 7: {  // Torii Shrine — tranquil symmetrical mirror-pond basin
      const float gentle = 6.0f * std::cos((fx - 240.0f) * 0.012f);
      return static_cast<int16_t>(SUBSTRATE_TOP_Y + 2.0f + gentle * 0.5f);
    }
    case 8: {  // Sunken Ruins — stepped ancient temple stone floor
      const float dl = (fx - 108.0f) * 0.013f;
      const float dr = (fx - 372.0f) * 0.013f;
      const float plinth = 10.0f / (1.0f + dl * dl) + 10.0f / (1.0f + dr * dr);
      return static_cast<int16_t>(SUBSTRATE_TOP_Y + 3.0f - plinth);
    }
    case 9: {  // Coastal Cliffs — steep left cliff shelf sloping toward deep night sea
      const float dl = (fx - 64.0f) * 0.011f;
      const float dr = (fx - 420.0f) * 0.014f;
      const float ledge = 15.0f / (1.0f + dl * dl) + 10.0f / (1.0f + dr * dr);
      return static_cast<int16_t>(SUBSTRATE_TOP_Y + 5.0f - ledge);
    }
    case 0:
    default: {  // Iwagumi Nature — gentle mounds under stone clusters, open sandy center valley
      const float d_left = (fx - 120.0f) * 0.0115f;
      const float d_right = (fx - 395.0f) * 0.0125f;
      const float left_mound = 8.0f / (1.0f + d_left * d_left);
      const float right_mound = 6.0f / (1.0f + d_right * d_right);
      return static_cast<int16_t>(SUBSTRATE_TOP_Y + 3.0f - left_mound - right_mound);
    }
  }
}

// UI — Standardized 3-tier vector stroke weights (radius in px; single-pass crisp lines, zero fog)
constexpr float STROKE_HERO_PX = 1.65f;            // Hero adult bold kinetic-bone fish (~3.3 px)
constexpr float STROKE_MEDIUM_PX = 1.30f;          // Companion fish, kelp, jelly, manta, crawlers (~2.6 px)
constexpr float STROKE_FINE_PX = 0.95f;            // Newborn baby fish, minnows, bottom seashells (~1.9 px)

// Input — Touch feeding zone, debounce timing, left-edge brightness swipe, and horizontal tank swipe
// Tap top (y <= FEED_ZONE_MAX_Y) drops food; tap bottom creates water ripple.
// Vertical swipe on left edge (x <= BRIGHTNESS_ZONE_MAX_X) adjusts PWM backlight smoothly.
// Horizontal swipe left/right (|dx| >= TANK_SWIPE_THRESHOLD_PX) cycles through all 6 aquariums.
constexpr int16_t FEED_ZONE_MAX_Y = 128;              // Top ~40% of 320 px screen
constexpr uint32_t TOUCH_DEBOUNCE_MS = 40;            // Minimum hold/filter window (ms)
constexpr uint32_t FEED_TAP_COOLDOWN_MS = 260;        // Prevents pellet flood on sustained press (ms)
constexpr uint32_t RIPPLE_TAP_COOLDOWN_MS = 220;      // Cooldown for lower-tank curiosity ripple (ms)

constexpr int16_t BRIGHTNESS_ZONE_MAX_X = 64;         // Left-edge swipe activation strip (px)
constexpr int16_t BRIGHTNESS_SWIPE_THRESHOLD_PX = 10; // Vertical drag distance to lock brightness mode
constexpr float BRIGHTNESS_SWIPE_SPAN_PX = 190.0f;    // Vertical swipe distance for 0% -> 100% range
constexpr int16_t BRIGHTNESS_BAR_X = 14;              // Center X of minimal fade-away left bar (px)
constexpr int16_t BRIGHTNESS_BAR_TOP_Y = 64;          // Top of bar (clear of water surface)
constexpr int16_t BRIGHTNESS_BAR_BOTTOM_Y = 244;      // Bottom of bar (clear of glass CO2 diffuser)
constexpr float BRIGHTNESS_HUD_HOLD_SEC = 1.5f;       // Hold time after swipe release before fade (sec)
constexpr float BRIGHTNESS_HUD_FADE_SEC = 0.85f;      // Smooth fade-out duration to 0 px (sec)

constexpr int16_t TANK_SWIPE_THRESHOLD_PX = 48;       // Horizontal swipe distance to switch aquariums
constexpr int16_t TANK_TAP_MAX_MOVE_PX = 24;          // Max finger drift to still count as a clean tap
constexpr float TANK_BANNER_HOLD_SEC = 1.9f;          // Hold time for subtle tank title banner (sec)
constexpr float TANK_BANNER_FADE_SEC = 0.70f;         // Smooth banner fade-out to pure black water (sec)

// UI — Perceptual gamma-curved backlight PWM mapping (eliminates dark-room IPS backlight bleed)
constexpr uint8_t BACKLIGHT_MIN_LEVEL = 8;            // Ultra-dim safe floor (visible, zero edge bleed)
constexpr uint8_t BACKLIGHT_MAX_LEVEL = 255;          // Full daytime brightness
constexpr float BACKLIGHT_GAMMA = 1.8f;               // Fine perceptual resolution in low-brightness range

inline uint8_t backlightNormToPwm(float norm) {
  const float u = (norm < 0.0f) ? 0.0f : (norm > 1.0f ? 1.0f : norm);
  const float curved = std::pow(u, BACKLIGHT_GAMMA);
  const float pwm = static_cast<float>(BACKLIGHT_MIN_LEVEL) +
                    curved * static_cast<float>(BACKLIGHT_MAX_LEVEL - BACKLIGHT_MIN_LEVEL);
  const int32_t rounded = static_cast<int32_t>(pwm + 0.5f);
  if (rounded < BACKLIGHT_MIN_LEVEL) return BACKLIGHT_MIN_LEVEL;
  if (rounded > BACKLIGHT_MAX_LEVEL) return BACKLIGHT_MAX_LEVEL;
  return static_cast<uint8_t>(rounded);
}

inline float backlightPwmToNorm(uint8_t pwm) {
  if (pwm <= BACKLIGHT_MIN_LEVEL) return 0.0f;
  if (pwm >= BACKLIGHT_MAX_LEVEL) return 1.0f;
  const float lin = static_cast<float>(pwm - BACKLIGHT_MIN_LEVEL) /
                    static_cast<float>(BACKLIGHT_MAX_LEVEL - BACKLIGHT_MIN_LEVEL);
  return std::pow(lin, 1.0f / BACKLIGHT_GAMMA);
}

// Simulation — Frame pacing and bounded entity pools
// Fixed pool sizes guarantee zero runtime heap allocations and bounded CPU/SPI load.
constexpr uint32_t TARGET_FRAME_MS = 25;          // ~40 FPS silky-smooth cadence
constexpr uint32_t MAX_FRAME_DT_MS = 100;         // Clamp dt after pauses to prevent teleports
constexpr uint8_t MAX_FISH = 8;                   // Room for future Wi-Fi marketplace additions
constexpr uint8_t STARTER_FISH_COUNT = 2;         // Minimal calming starter fauna
constexpr uint8_t MAX_PELLETS = 24;
constexpr uint8_t MAX_BUBBLES = 28;
constexpr uint8_t MAX_RIPPLES = 8;
constexpr uint8_t MAX_SEAWEED = 5;
constexpr uint8_t MAX_VISITORS = 3;               // Up to 3 minnows in a tiny school, or 1 jelly/manta
constexpr uint8_t MAX_SHELLS = 5;                 // Subtle neon seashells along tank floor
constexpr uint8_t MAX_MOTES = 10;                 // Crisp floating plankton motes drifting with current
constexpr uint8_t MAX_FIREFLIES = 8;              // Random nocturnal glowing fireflies (sky + water)

// Simulation — Random nocturnal firefly drift waves (zero heap, soft fade-in/out bioluminescent sparks)
constexpr float FIREFLY_WAVE_MIN_SEC = 16.0f;     // Min quiet gap between random firefly waves (sec)
constexpr float FIREFLY_WAVE_MAX_SEC = 34.0f;     // Max quiet gap between random firefly waves (sec)
constexpr float FIREFLY_STRAY_MIN_SEC = 6.0f;     // Occasional lone stray firefly between waves (sec)
constexpr float FIREFLY_STRAY_MAX_SEC = 14.0f;

// Simulation — Balanced couple independence, reunion carousels, growing child, and natural swim paces
// Couple explores independently most of the time (~70%) and genuinely reconnects via carousels & parallel glides.
constexpr float SOCIAL_COOLDOWN_MIN_SEC = 18.0f;  // Natural independent gap before reconnecting (sec)
constexpr float SOCIAL_COOLDOWN_MAX_SEC = 36.0f;
constexpr float CAROUSEL_DURATION_MIN_SEC = 4.2f; // Graceful French-Angelfish-style reunion circling (sec)
constexpr float CAROUSEL_DURATION_MAX_SEC = 6.5f;
constexpr float FISH_PERSONAL_SPACE_PX = 30.0f;   // Gentle cushion so fish never awkwardly overlap
constexpr float SURFACE_KISS_MIN_SEC = 16.0f;     // Natural rise to water surface for air gulp & ripple
constexpr float SURFACE_KISS_MAX_SEC = 34.0f;
constexpr float FISH_BUBBLE_MIN_SEC = 4.0f;       // Organic couple mouth bubble interval (sec)
constexpr float FISH_BUBBLE_MAX_SEC = 10.5f;
constexpr float BABY_COOLDOWN_MIN_SEC = 48.0f;    // Quiet couple gap before next child hatches (sec)
constexpr float BABY_COOLDOWN_MAX_SEC = 96.0f;
constexpr float BABY_HATCHLING_END_SEC = 24.0f;   // Stays close to parents while tiny (sec)
constexpr float BABY_DEPART_AGE_SEC = 76.0f;      // Grown child leaves smoothly off-screen (sec)
constexpr float BABY_FOOD_GROWTH_SEC = 7.0f;      // Extra growth boost when child eats a pellet
constexpr float PACE_SLOW_FACTOR = 0.56f;         // Dreamy unhurried glide
constexpr float PACE_AVG_FACTOR = 1.00f;          // Natural relaxed cruise
constexpr float PACE_FAST_FACTOR = 1.58f;         // Brief lively dart/play burst

// Simulation — Rare passing visitors, bottom crawlers, and shifting floor current
// Long cooldown intervals keep the tank peaceful with only the couple fish ~75% of the time.
constexpr float VISITOR_COOLDOWN_MIN_SEC = 65.0f; // Min quiet gap between passing visitors (sec)
constexpr float VISITOR_COOLDOWN_MAX_SEC = 125.0f;// Max quiet gap between passing visitors (sec)
constexpr float CRAWLER_COOLDOWN_MIN_SEC = 75.0f; // Min quiet gap between floor crawlers (sec)
constexpr float CRAWLER_COOLDOWN_MAX_SEC = 145.0f;// Max quiet gap between floor crawlers (sec)
constexpr float CRAWLER_EAT_RADIUS = 18.0f;       // Distance at which floor crawler snips a pellet (px)
constexpr float CURRENT_CHANGE_MIN_SEC = 14.0f;   // Floor current gentle shift interval (sec)
constexpr float CURRENT_CHANGE_MAX_SEC = 30.0f;
constexpr float SHELL_RESPAWN_MIN_SEC = 10.0f;    // New seashell drifts in / uncovers (sec)
constexpr float SHELL_RESPAWN_MAX_SEC = 24.0f;

// Simulation — Feeding pellet cluster and sinking physics
// Tight PELLET_SPAWN_SPREAD_X keeps food aligned directly beneath your fingertip.
constexpr uint8_t PELLETS_PER_TAP_MIN = 3;
constexpr uint8_t PELLETS_PER_TAP_MAX = 5;
constexpr float PELLET_SPAWN_SPREAD_X = 10.0f;    // Horizontal scatter around tap X (px)
constexpr float PELLET_SINK_SPEED_MIN = 24.0f;    // px/sec
constexpr float PELLET_SINK_SPEED_MAX = 38.0f;    // px/sec
constexpr float PELLET_DRIFT_AMPLITUDE = 8.0f;    // Gentle horizontal water sway (px/sec)
constexpr float PELLET_FLOOR_TTL_SEC = 5.5f;      // Uneaten pellets dissolve cleanly after resting

// Simulation — Fish movement, steering, and hunger cadence
// Lower speeds and softer acceleration keep the tank tranquil; feeding triggers lively pursuit.
constexpr float FISH_MARGIN_X = 56.0f;            // Horizontal turn-around margin from glass (px)
constexpr float FISH_SURFACE_Y = 27.0f;           // Surface-kiss nose crest right at water line (px)
constexpr float FISH_MIN_Y = 54.0f;               // Normal relaxed upper cruise bound (px)
constexpr float FISH_MAX_Y = 256.0f;              // Lowest swim depth above contoured aquascape bed (px)
constexpr float FISH_FEED_DETECT_RADIUS = 250.0f; // Distance at which fish notice falling food (px)
constexpr float FISH_EAT_RADIUS = 18.0f;          // Mouth contact distance to consume pellet (px)
constexpr float FISH_HUNGER_GROW_PER_SEC = 0.008f;// Slow organic hunger rise (0.0 full -> 1.0 hungry)
constexpr float FISH_EAT_SATIETY_GAIN = 0.24f;    // Hunger reduced per eaten pellet
constexpr float FISH_MIN_HUNGER_TO_CHASE = 0.10f; // Fish still nibble unless completely stuffed
constexpr float FISH_SCARE_RADIUS = 85.0f;        // Gentle reaction radius for lower-tank tap (px)

// Simulation — Ambient bubbles
constexpr float BUBBLE_SPEED_MIN = 22.0f;         // px/sec upward
constexpr float BUBBLE_SPEED_MAX = 44.0f;         // px/sec upward
constexpr float AMBIENT_BUBBLE_MIN_SEC = 0.9f;    // Min interval between ambient kelp bubbles
constexpr float AMBIENT_BUBBLE_MAX_SEC = 2.6f;    // Max interval between ambient kelp bubbles

// Storage — Local persistence cadence (ESP32 NVS)
// Schema v2 adds active_tank_id (0..5) with automatic v1 -> v2 migration on boot.
constexpr uint16_t SAVE_SCHEMA_VERSION = 2;
constexpr uint32_t SAVE_DEBOUNCE_MS = 15000;      // At most one NVS commit per 15 seconds

}  // namespace config
