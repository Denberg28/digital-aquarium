#pragma once

#include <cstddef>
#include <cstdint>

#include "aquarium_catalog.h"
#include "aquarium_config.h"

namespace aquarium {

// Simulation — Fish AI state
enum class FishState : uint8_t {
  Cruise = 0,       // Relaxed independent wandering across tank & aquascape landmarks
  Pause = 1,        // Calm hover / gentle bobbing rest beside stones, wood, or open water
  SeekFood = 2,     // Pursuing an active falling pellet
  Startled = 3,     // Brief gentle glide away from a close lower-tank tap
  SocialFollow = 4, // Brief natural parallel glide beside companion fish
  SurfaceKiss = 5,  // Rising organically to kiss the water surface, create a ripple, and exhale bubbles
  Carouseling = 6   // Graceful French-Angelfish-style reunion circling before separating again
};

// Simulation — Natural swimming pace mood (slow dreamy glide, average cruise, brief playful fast dart)
enum class SwimPace : uint8_t {
  Slow = 0,
  Average = 1,
  Fast = 2
};

struct Fish {
  bool active = false;
  SpeciesId species = SpeciesId::NeonDrift;
  FishState state = FishState::Cruise;
  SwimPace pace = SwimPace::Average;

  float x = 240.0f;
  float y = 160.0f;
  float vx = 20.0f;
  float vy = 0.0f;
  float target_x = 320.0f;
  float target_y = 160.0f;

  int8_t facing = 1;           // +1 right, -1 left
  float pitch = 0.0f;          // Smooth vertical swim tilt (radians, -0.45..+0.45)
  float hunger = 0.55f;        // 0.0 = full, 1.0 = very hungry
  float swim_phase = 0.0f;     // Tail/body oscillation phase (radians)
  float state_timer = 2.0f;    // Remaining time in current state phase (sec)
  float pace_timer = 4.0f;     // Remaining time in current Slow/Average/Fast swim pace (sec)
  float pace_mult = 1.0f;      // Smoothly eased speed multiplier (0.56..1.58)
  float bubble_timer = 5.0f;   // Remaining time before next organic mouth bubble (sec)
  float carousel_angle = 0.0f; // Orbit phase during graceful reunion carouseling
  float glow_boost = 0.0f;     // Brief satisfaction/affection shimmer (0.0..1.0)
  float speed_factor = 1.0f;   // Per-fish personality speed variance (0.88..1.14)
  int8_t target_pellet = -1;   // Index into pellet pool, or -1 if none
  int8_t companion_idx = -1;   // Index of companion fish during SocialFollow/Carouseling, or -1
};

// Simulation — Single child fish raised by the couple (different color, grows up, departs smoothly)
enum class BabyStage : uint8_t {
  None = 0,
  Hatchling = 1,  // Tiny newborn staying close beside parents
  Juvenile = 2,   // Growing explorer chasing pellets & visiting parents
  Departing = 3   // Grown strong; glides gracefully off-screen into the open sea
};

struct BabyFish {
  bool active = false;
  BabyStage stage = BabyStage::None;
  SwimPace pace = SwimPace::Average;
  uint8_t color_index = 0;     // Distinct palette hue (mint, lavender, rose, lemon, sky)

  float x = 240.0f;
  float y = 160.0f;
  float vx = 18.0f;
  float vy = 0.0f;
  float target_x = 260.0f;
  float target_y = 160.0f;

  int8_t facing = 1;
  int8_t depart_dir = 1;       // Edge side (+1 right, -1 left) chosen for farewell swim
  float pitch = 0.0f;
  float age_sec = 0.0f;        // Drives continuous growth from scale 0.36 -> 0.78
  float scale = 0.36f;         // Visual scale relative to 58 px hero Bold Kinetic-Bone fish
  float swim_phase = 0.0f;
  float pace_timer = 3.0f;
  float pace_mult = 1.0f;
  float glow_boost = 0.0f;
};

// Simulation — Subtle bottom seashells shifted, tumbled, and swept away by floor currents
enum class ShellKind : uint8_t {
  Scallop = 0,  // Fan-shaped ridged shell
  Spiral = 1,   // Tiny coiled conch / nautilus
  Clam = 2      // Smooth glowing bivalve arc
};

struct Shell {
  bool active = false;
  ShellKind kind = ShellKind::Scallop;
  uint8_t color_index = 0;
  float x = 120.0f;
  float y = static_cast<float>(config::SUBSTRATE_TOP_Y + 3);
  float vx = 0.0f;
  float tilt = 0.0f;           // Gentle tumble angle as floor current pushes it
  float life = 1.0f;           // Softly fades in (0->1) and erodes/buries away (1->0)
  float max_age = 55.0f;
  float age = 0.0f;
  uint8_t size = 7;            // Visual radius in px (6..9)
};

// Simulation — Rare passing visitor species (enter from one side, glide across, exit cleanly)
enum class VisitorKind : uint8_t {
  Minnow = 0,     // Small graceful neon schooling minnows (2-3 together)
  MoonJelly = 1,  // Bioluminescent lavender drifter pulsing gently across
  MantaRay = 2    // Serene wide-winged neon ray gliding overhead
};

struct Visitor {
  bool active = false;
  VisitorKind kind = VisitorKind::Minnow;
  float x = 0.0f;
  float y = 120.0f;
  float vx = 32.0f;
  float vy = 0.0f;
  float base_y = 120.0f;
  float phase = 0.0f;
  float bob_amp = 6.0f;
  int8_t facing = 1;
};

// Simulation — Rare bottom crawler species (scuttle/glide along floor substrate, nibble crumbs)
enum class CrawlerKind : uint8_t {
  Crab = 0,    // Cute glowing coral sideways-scuttling mini crab
  Shrimp = 1   // Delicate golden neon glass shrimp with flowing antennae
};

struct Crawler {
  bool active = false;
  CrawlerKind kind = CrawlerKind::Crab;
  float x = 0.0f;
  float y = static_cast<float>(config::SUBSTRATE_TOP_Y - 5);
  float vx = 18.0f;
  float phase = 0.0f;
  float pause_timer = 0.0f;    // Brief natural foraging pauses on the floor
  float boost_timer = 0.0f;    // Cute quick sideways scuttle if tapped nearby
  int8_t dir = 1;              // +1 left-to-right, -1 right-to-left
};

struct Pellet {
  bool active = false;
  bool on_floor = false;
  float x = 0.0f;
  float y = 0.0f;
  float vx = 0.0f;
  float vy = 0.0f;
  float drift_phase = 0.0f;
  float floor_age = 0.0f;      // Seconds spent resting on floor before dissolving
  uint8_t radius = 3;          // Visual radius in px (2..4)
};

struct Bubble {
  bool active = false;
  float x = 0.0f;
  float y = 0.0f;
  float vy = -28.0f;
  float wobble_phase = 0.0f;
  uint8_t radius = 3;          // Visual radius in px (2..5)
};

struct Ripple {
  bool active = false;
  bool is_feed_splash = false;
  float x = 0.0f;
  float y = 0.0f;
  float radius = 4.0f;
  float max_radius = 28.0f;
  float age = 0.0f;
  float duration = 0.65f;
};

struct Seaweed {
  float base_x = 80.0f;
  float height = 64.0f;
  float phase_offset = 0.0f;
  float sway_speed = 1.1f;
  float sway_amp = 7.0f;
  uint8_t segments = 6;
};

// Environment — Crisp 1 px floating plankton/water motes drifting organically with tank current
struct Mote {
  float x = 100.0f;
  float y = 120.0f;
  float speed = 5.0f;
  float phase = 0.0f;
  uint8_t bright = 1;          // 0 = dim deep mote, 1 = crisp mid-water glint
};

// Storage — Versioned local save record (CRC32 validated)
// Stored in ESP32 NVS. Corrupt or incompatible records fall back cleanly to defaults.
struct AquariumSaveData {
  uint16_t schema_version = config::SAVE_SCHEMA_VERSION;
  uint8_t backlight_level = 190;
  uint8_t active_fish_count = config::STARTER_FISH_COUNT;
  uint32_t total_feeds = 0;
  uint32_t pellets_eaten = 0;
  uint32_t unlocked_species_mask = kStarterUnlockedMask;
  uint8_t active_species[config::MAX_FISH] = {
      static_cast<uint8_t>(SpeciesId::NeonDrift),
      static_cast<uint8_t>(SpeciesId::EmberTetra),
      0, 0, 0, 0, 0, 0};
  uint32_t crc32 = 0;
};

// Storage — Standard IEEE 802.3 CRC32 over save payload (excluding crc32 field)
inline uint32_t computeSaveCrc32(const AquariumSaveData& data) {
  const auto* bytes = reinterpret_cast<const uint8_t*>(&data);
  const size_t len = offsetof(AquariumSaveData, crc32);
  uint32_t crc = 0xFFFFFFFFu;
  for (size_t i = 0; i < len; ++i) {
    crc ^= bytes[i];
    for (int bit = 0; bit < 8; ++bit) {
      const uint32_t mask = -(crc & 1u);
      crc = (crc >> 1u) ^ (0xEDB88320u & mask);
    }
  }
  return ~crc;
}

inline AquariumSaveData makeDefaultSaveData(uint8_t default_backlight = 190) {
  AquariumSaveData data{};
  data.schema_version = config::SAVE_SCHEMA_VERSION;
  data.backlight_level = default_backlight;
  data.active_fish_count = config::STARTER_FISH_COUNT;
  data.total_feeds = 0;
  data.pellets_eaten = 0;
  data.unlocked_species_mask = kStarterUnlockedMask;
  data.active_species[0] = static_cast<uint8_t>(SpeciesId::NeonDrift);
  data.active_species[1] = static_cast<uint8_t>(SpeciesId::EmberTetra);
  data.crc32 = computeSaveCrc32(data);
  return data;
}

inline bool isSaveDataValid(const AquariumSaveData& data) {
  if (data.schema_version != config::SAVE_SCHEMA_VERSION) {
    return false;
  }
  if (data.active_fish_count == 0 || data.active_fish_count > config::MAX_FISH) {
    return false;
  }
  if ((data.unlocked_species_mask & kStarterUnlockedMask) != kStarterUnlockedMask) {
    return false;
  }
  for (uint8_t i = 0; i < data.active_fish_count; ++i) {
    if (!isValidSpeciesId(data.active_species[i])) {
      return false;
    }
    if ((data.unlocked_species_mask & (1u << data.active_species[i])) == 0u) {
      return false;
    }
  }
  return computeSaveCrc32(data) == data.crc32;
}

}  // namespace aquarium
