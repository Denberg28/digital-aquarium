#pragma once

#include <cstddef>
#include <cstdint>

namespace aquarium {

// Fauna — Species archetype identifiers
// Starter species are unlocked locally at boot; marketplace species remain locked
// until unlocked by the future Wi-Fi marketplace phase via AquariumSim::unlockSpecies().
enum class SpeciesId : uint8_t {
  NeonDrift = 0,   // Starter: bold luminous cyan kinetic-bone fish (`><(((o>` inspired)
  EmberTetra = 1,  // Starter: compact coral-amber kinetic-bone companion
  MoonJelly = 2,   // Future marketplace: bioluminescent lavender drifter
  JadeLoach = 3,   // Future marketplace: sleek emerald bottom-cruiser
  Count = 4
};

// Fauna — Authoritative species definition table
// Edit colors (RGB888), bone scale, rib count, stroke boldness, or speed/depth bands here.
struct SpeciesDef {
  SpeciesId id;
  const char* slug;
  const char* display_name;
  bool starter_unlocked;
  uint32_t core_color;     // Bright bold inner neon stroke (RGB888)
  uint32_t glow_color;     // Soft outer bloom stroke (RGB888)
  uint32_t accent_color;   // Eye ring / front highlight (RGB888)
  float body_length_px;    // Total visual length excluding glow margin
  float body_height_px;    // Peak rib height
  uint8_t rib_count;       // Floating curved ribs emphasizing kinetic bone wave
  float stroke_radius_px;  // Core stroke half-width (1.4..2.2 px = bold modern line weight)
  float cruise_speed;      // Relaxed wandering speed (px/sec)
  float chase_speed;       // Excited feeding speed (px/sec)
  float min_depth_y;       // Preferred upper swim bound (px)
  float max_depth_y;       // Preferred lower swim bound (px)
};

constexpr SpeciesDef kSpeciesCatalog[] = {
    {
        SpeciesId::NeonDrift,
        "neon_drift",
        "Neon Drift",
        true,
        0x00F6FF,  // Vivid electric cyan core
        0x074159,  // Clean deep aqua accent
        0xE8FFFF,  // Crisp bright eye ring
        58.0f,
        22.0f,
        3,
        1.65f,
        30.0f,
        82.0f,
        78.0f,
        212.0f,
    },
    {
        SpeciesId::EmberTetra,
        "ember_tetra",
        "Ember Tetra",
        true,
        0xFF822E,  // Vivid warm coral-orange core
        0x5E2408,  // Clean ember accent
        0xFFF0C2,  // Crisp golden eye ring
        44.0f,
        17.0f,
        3,
        1.35f,
        36.0f,
        90.0f,
        112.0f,
        242.0f,
    },
    {
        SpeciesId::MoonJelly,
        "moon_jelly",
        "Moon Jelly",
        false,
        0xD28EFF,  // Vivid violet core
        0x421C6E,  // Twilight accent
        0xF5E6FF,  // Translucent bell rim
        32.0f,
        24.0f,
        3,
        1.30f,
        18.0f,
        46.0f,
        66.0f,
        195.0f,
    },
    {
        SpeciesId::JadeLoach,
        "jade_loach",
        "Jade Loach",
        false,
        0x3BFF9E,  // Vivid mint-jade core
        0x0B4D30,  // Emerald accent
        0xDCFFEE,  // Bright eye ring
        62.0f,
        17.0f,
        4,
        1.45f,
        34.0f,
        86.0f,
        185.0f,
        254.0f,
    },
};

constexpr size_t kSpeciesCount = sizeof(kSpeciesCatalog) / sizeof(kSpeciesCatalog[0]);

constexpr uint32_t speciesBit(SpeciesId id) {
  return (static_cast<uint8_t>(id) < 32) ? (1u << static_cast<uint8_t>(id)) : 0u;
}

constexpr uint32_t kStarterUnlockedMask =
    speciesBit(SpeciesId::NeonDrift) | speciesBit(SpeciesId::EmberTetra);

inline const SpeciesDef& getSpeciesDef(SpeciesId id) {
  const uint8_t idx = static_cast<uint8_t>(id);
  if (idx < kSpeciesCount) {
    return kSpeciesCatalog[idx];
  }
  return kSpeciesCatalog[0];
}

inline bool isValidSpeciesId(uint8_t raw_id) {
  return raw_id < kSpeciesCount;
}

// Fauna — Distinct vivid child fish neon palettes (intentionally different from cyan & coral parents)
struct BabyPalette {
  uint32_t core_color;
  uint32_t glow_color;
  uint32_t accent_color;
};

constexpr BabyPalette kBabyPalettes[] = {
    {0x5CFFC4, 0x0E4F38, 0xE6FFF6},  // Pearl Mint
    {0xD694FF, 0x4A216E, 0xF7EBFF},  // Soft Lavender
    {0xFF78C4, 0x611842, 0xFFE6F4},  // Rose Blush
    {0xFFE85C, 0x5E4F0E, 0xFFFAD9},  // Warm Lemon Gold
    {0x7EB4FF, 0x1A3666, 0xEBF3FF},  // Periwinkle Sky
};

constexpr size_t kBabyPaletteCount = sizeof(kBabyPalettes) / sizeof(kBabyPalettes[0]);

inline const BabyPalette& getBabyPalette(uint8_t idx) {
  return kBabyPalettes[idx % kBabyPaletteCount];
}

// Environment — Crisp pearlescent bottom seashell hues (clear, sharp line art against pure black)
constexpr uint32_t kShellColors[] = {
    0x7EC8E3,  // Crisp sea-glass teal
    0x8CE0C4,  // Clear mint pearl
    0xC4A4F0,  // Crisp dusk lavender
    0xE6C28B,  // Warm sand shell
};

constexpr size_t kShellColorCount = sizeof(kShellColors) / sizeof(kShellColors[0]);

}  // namespace aquarium
