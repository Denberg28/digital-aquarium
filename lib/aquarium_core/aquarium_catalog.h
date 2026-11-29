#pragma once

#include <cstddef>
#include <cstdint>

namespace aquarium {

// Fauna — Species archetype identifiers
// Starter species are unlocked locally at boot; marketplace species remain locked
// until unlocked by the future Wi-Fi marketplace phase via AquariumSim::unlockSpecies().
enum class SpeciesId : uint8_t {
  NeonDrift = 0,   // Starter: iconic luminous cyan rib-fish (inspired by neon desk tank)
  EmberTetra = 1,  // Starter: small gentle coral-amber companion
  MoonJelly = 2,   // Future marketplace: bioluminescent lavender drifter
  JadeLoach = 3,   // Future marketplace: sleek emerald bottom-cruiser
  Count = 4
};

// Fauna — Authoritative species definition table
// Edit colors (RGB888), body scale, speed bounds, or preferred depth bands here.
struct SpeciesDef {
  SpeciesId id;
  const char* slug;
  const char* display_name;
  bool starter_unlocked;
  uint32_t core_color;     // Bright inner neon stroke (RGB888)
  uint32_t glow_color;     // Outer soft halo stroke (RGB888)
  uint32_t accent_color;   // Fin / eye / rib highlight (RGB888)
  float body_length_px;    // Total visual length excluding glow margin
  float body_height_px;    // Visual height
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
        0x3BF4FF,  // Electric cyan core
        0x0C5672,  // Deep aqua halo
        0xC8FCFF,  // Crisp white-cyan eye/gill highlight
        34.0f,
        14.0f,
        28.0f,
        74.0f,
        76.0f,
        220.0f,
    },
    {
        SpeciesId::EmberTetra,
        "ember_tetra",
        "Ember Tetra",
        true,
        0xFF8C42,  // Warm coral-amber core
        0x702B0E,  // Soft ember halo
        0xFFE49E,  // Golden fin highlight
        24.0f,
        10.0f,
        34.0f,
        82.0f,
        110.0f,
        248.0f,
    },
    {
        SpeciesId::MoonJelly,
        "moon_jelly",
        "Moon Jelly",
        false,
        0xC47CFF,  // Soft violet core
        0x461F73,  // Twilight glow
        0xF1DCFF,  // Translucent bell rim
        22.0f,
        18.0f,
        16.0f,
        42.0f,
        58.0f,
        195.0f,
    },
    {
        SpeciesId::JadeLoach,
        "jade_loach",
        "Jade Loach",
        false,
        0x48F5A8,  // Luminous mint-jade core
        0x0E5B3A,  // Deep emerald halo
        0xD4FFEE,  // Dorsal shimmer
        38.0f,
        11.0f,
        32.0f,
        78.0f,
        185.0f,
        262.0f,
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

}  // namespace aquarium
