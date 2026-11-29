#pragma once

#include <cstdint>

namespace config {

// UI — Tank dimensions and band-buffered rendering
// Tank matches 480x320 landscape display. 10 horizontal bands of 32 px use ~30 KB SRAM total.
// Keep BAND_HEIGHT a divisor of TANK_HEIGHT (320 % 32 == 0).
constexpr int16_t TANK_WIDTH = 480;
constexpr int16_t TANK_HEIGHT = 320;
constexpr int16_t BAND_HEIGHT = 32;
constexpr uint8_t BAND_COUNT = TANK_HEIGHT / BAND_HEIGHT;  // 10 bands
constexpr int16_t WATER_SURFACE_Y = 22;                    // Top luminous surface line (px)
constexpr int16_t SUBSTRATE_TOP_Y = 294;                   // Dark pebble bed start (px)

// UI — Theme colors (24-bit RGB888; converted cleanly to RGB565 in renderer)
// Edit these hex colors to adjust water mood, neon glow intensity, or food/plant hues.
constexpr uint32_t COLOR_BG_TOP = 0x071426;        // Deep midnight water near surface
constexpr uint32_t COLOR_BG_BOTTOM = 0x03070F;     // Obsidian tank depth at floor
constexpr uint32_t COLOR_SURFACE_LINE = 0x1A5276;  // Subtle surface shimmer line
constexpr uint32_t COLOR_SURFACE_GLOW = 0x0D2C44;  // Soft glow just beneath surface
constexpr uint32_t COLOR_SUBSTRATE = 0x08131E;     // Tank floor silhouette
constexpr uint32_t COLOR_PEBBLE = 0x102234;        // Subtle floor pebbles

constexpr uint32_t COLOR_PELLET_CORE = 0xFFC845;   // Bright amber-gold food center
constexpr uint32_t COLOR_PELLET_GLOW = 0xA84C0E;   // Warm orange outer halo
constexpr uint32_t COLOR_BUBBLE_RIM = 0x4BD8FF;    // Soft cyan bubble ring
constexpr uint32_t COLOR_BUBBLE_INNER = 0x10354A;  // Faint bubble highlight
constexpr uint32_t COLOR_RIPPLE = 0x38C6F4;        // Water surface tap ripple

constexpr uint32_t COLOR_SEAWEED_CORE = 0x2CE882;  // Luminous emerald frond core
constexpr uint32_t COLOR_SEAWEED_GLOW = 0x0B4F2E;  // Soft outer kelp halo

// Input — Touch feeding zone and debounce timing
// Tapping anywhere from y=0 down to FEED_ZONE_MAX_Y drops food from the surface.
// Tapping below FEED_ZONE_MAX_Y creates a gentle water ripple without spawning food.
constexpr int16_t FEED_ZONE_MAX_Y = 124;          // Top ~39% of 320 px screen
constexpr uint32_t TOUCH_DEBOUNCE_MS = 45;        // Minimum hold/filter window (ms)
constexpr uint32_t FEED_TAP_COOLDOWN_MS = 280;    // Prevents pellet flood on sustained press (ms)
constexpr uint32_t RIPPLE_TAP_COOLDOWN_MS = 220;  // Cooldown for lower-tank curiosity ripple (ms)

// Simulation — Frame pacing and bounded entity pools
// Fixed pool sizes guarantee zero runtime heap allocations and bounded CPU/SPI load.
constexpr uint32_t TARGET_FRAME_MS = 33;          // ~30 FPS relaxing cadence
constexpr uint32_t MAX_FRAME_DT_MS = 100;         // Clamp dt after pauses to prevent teleports
constexpr uint8_t MAX_FISH = 8;                   // Room for future Wi-Fi marketplace additions
constexpr uint8_t STARTER_FISH_COUNT = 2;         // Minimal calming starter fauna
constexpr uint8_t MAX_PELLETS = 24;
constexpr uint8_t MAX_BUBBLES = 24;
constexpr uint8_t MAX_RIPPLES = 8;
constexpr uint8_t MAX_SEAWEED = 5;

// Simulation — Feeding pellet cluster and sinking physics
// Edit PELLETS_PER_TAP_MIN/MAX to change how generous each tap feels.
constexpr uint8_t PELLETS_PER_TAP_MIN = 3;
constexpr uint8_t PELLETS_PER_TAP_MAX = 5;
constexpr float PELLET_SINK_SPEED_MIN = 22.0f;    // px/sec
constexpr float PELLET_SINK_SPEED_MAX = 36.0f;    // px/sec
constexpr float PELLET_DRIFT_AMPLITUDE = 10.0f;   // Gentle horizontal water sway (px/sec)
constexpr float PELLET_FLOOR_TTL_SEC = 5.5f;      // Uneaten pellets dissolve cleanly after resting

// Simulation — Fish movement, steering, and hunger cadence
// Lower speeds and softer acceleration keep the tank tranquil; feeding triggers lively pursuit.
constexpr float FISH_MARGIN_X = 34.0f;            // Horizontal turn-around margin from glass (px)
constexpr float FISH_MIN_Y = 44.0f;               // Highest swim depth below surface (px)
constexpr float FISH_MAX_Y = 266.0f;              // Lowest swim depth above floor (px)
constexpr float FISH_FEED_DETECT_RADIUS = 230.0f; // Distance at which fish notice falling food (px)
constexpr float FISH_EAT_RADIUS = 16.0f;          // Mouth contact distance to consume pellet (px)
constexpr float FISH_HUNGER_GROW_PER_SEC = 0.008f;// Slow organic hunger rise (0.0 full -> 1.0 hungry)
constexpr float FISH_EAT_SATIETY_GAIN = 0.24f;    // Hunger reduced per eaten pellet
constexpr float FISH_MIN_HUNGER_TO_CHASE = 0.10f; // Fish still nibble unless completely stuffed
constexpr float FISH_SCARE_RADIUS = 85.0f;        // Gentle reaction radius for lower-tank tap (px)

// Simulation — Ambient bubbles
constexpr float BUBBLE_SPEED_MIN = 20.0f;         // px/sec upward
constexpr float BUBBLE_SPEED_MAX = 42.0f;         // px/sec upward
constexpr float AMBIENT_BUBBLE_MIN_SEC = 0.9f;    // Min interval between ambient kelp bubbles
constexpr float AMBIENT_BUBBLE_MAX_SEC = 2.6f;    // Max interval between ambient kelp bubbles

// Storage — Local persistence cadence (ESP32 NVS)
// Batched writes protect flash endurance; state is only written when dirty after cooldown.
constexpr uint16_t SAVE_SCHEMA_VERSION = 1;
constexpr uint32_t SAVE_DEBOUNCE_MS = 15000;      // At most one NVS commit per 15 seconds

}  // namespace config
