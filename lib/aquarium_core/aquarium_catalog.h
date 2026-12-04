#pragma once

#include <cstddef>
#include <cstdint>

namespace aquarium {

// Environment — Ten complete aquarium biomes (original 6 + 4 Melancholy Tide nocturnal worlds)
// Swipe left/right across the touchscreen (or send `tank <0-9>` / `next` over Serial) to switch.
enum class TankBiomeId : uint8_t {
  IwagumiNature = 0,     // 1/10: Takashi Amano Seiryu stones, spider driftwood & Vallisneria
  ZenKoiPond = 1,        // 2/10: Floating lily pads, pink lotus bloom & river stones
  CoralReefLagoon = 2,   // 3/10: Sculpted reef shelves, branching Staghorn coral & anemones
  BambooSanctuary = 3,   // 4/10: Underwater bamboo culms, temple slate & serene jade fronds
  AbyssalTrench = 4,     // 5/10: Volcanic basalt canyon & glowing hydrothermal vents
  AmazonBlackwater = 5,  // 6/10: Overhanging cypress root arches, tannin tint & Amazon swords
  MidnightPier = 6,      // 7/10: Sunken wooden harbor pier, swaying hanging lantern & crescent moon
  ToriiShrine = 7,       // 8/10: Floating crimson Torii gate, mirror water & glowing paper lantern
  SunkenRuins = 8,       // 9/10: Submerged ancient fluted temple columns & mossy stone floor
  CoastalCliffs = 9,     // 10/10: Terraced coastal stone cliffs, lighthouse beam & starry horizon
  Count = 10
};

// Fauna — Distinct Bold Kinetic-Bone breed morphology styles (single-pass crisp vector strokes)
enum class FishBreedStyle : uint8_t {
  SleekTetra = 0,    // Classic crisp `> o ((( >` kinetic bone silhouette
  RoyalKoi = 1,      // Elongated 4-rib koi frame + twin curved whisker barbels
  ReefClown = 2,     // Plump buoyant reef body + contrasting white/accent center bone stripe
  VeilBetta = 3,     // Graceful slender body + dramatic sweeping triple-ray silk veil tail
  DeepAngler = 4,    // Deep-sea bone frame + delicate curved glowing bioluminescent esca lure
  AmazonDiscus = 5,  // Tall noble disc-shaped 4-rib curved silhouette + crown chevron
  RoyalAngel = 6,    // Tall diamond regal angelfish + sweeping crescent dorsal & ventral streamers
  Swordtail = 7      // Streamlined banner-fin silhouette + signature elongated glowing lower tail sword
};

// Fauna — Species archetype identifiers (0..3 preserved for save compatibility; 4..19 = themed biome pairs)
enum class SpeciesId : uint8_t {
  NeonDrift = 0,        // Tank 0 (Iwagumi): bold luminous cyan kinetic-bone fish
  EmberTetra = 1,       // Tank 0 (Iwagumi): warm coral-amber kinetic-bone companion
  MoonJelly = 2,        // Future marketplace: bioluminescent lavender drifter
  JadeLoach = 3,        // Future marketplace: sleek emerald bottom-cruiser
  KohakuKoi = 4,        // Tank 1 (Zen Koi Pond): crimson-and-white royal koi with barbels
  YamabukiKoi = 5,      // Tank 1 (Zen Koi Pond): warm metallic-gold koi with barbels
  ReefClown = 6,        // Tank 2 (Coral Reef): tangerine ocellaris clownfish with white stripes
  RegalTang = 7,        // Tank 2 (Coral Reef): electric cobalt blue tang with golden tail accent
  SapphireBetta = 8,    // Tank 3 (Bamboo Sanctuary): electric sapphire halfmoon veil betta
  RoseBetta = 9,        // Tank 3 (Bamboo Sanctuary): vivid magenta-rose halfmoon veil betta
  LanternAngler = 10,   // Tank 4 (Abyssal Trench): biolume aqua angler with glowing nose lure
  GhostDragonet = 11,   // Tank 4 (Abyssal Trench): electric violet deep-sea dragonet with lure
  TurquoiseDiscus = 12, // Tank 5 (Amazon Blackwater): tall luminous turquoise discus
  PigeonDiscus = 13,    // Tank 5 (Amazon Blackwater): tall warm ember-gold discus
  RoyalEmberAngel = 14, // Tank 6 (Midnight Pier): tall copper-gold regal angelfish with long streamers
  SilverMoonAngel = 15, // Tank 6 (Midnight Pier): moon-silver regal angelfish with pale gold fins
  SapphireSwordtail = 16,// Tank 8 (Sunken Ruins): cobalt-sapphire swordtail with elongated lower sword
  SunsetSwordtail = 17, // Tank 8 (Sunken Ruins): coral-rose & gold swordtail with banner fin
  CelestialBetta = 18,  // Tank 7 (Torii Shrine): ice-blue & gold moonlit halfmoon veil betta
  OpalClown = 19,       // Tank 9 (Coastal Cliffs): iridescent lavender-opal ghost clownfish
  Count = 20
};

// Fauna — Authoritative species definition table
// Edit colors (RGB888), bone scale, rib count, stroke boldness, breed morphology, or speed/depth here.
struct SpeciesDef {
  SpeciesId id;
  const char* slug;
  const char* display_name;
  bool starter_unlocked;
  FishBreedStyle breed_style;
  uint32_t core_color;     // Bright bold inner neon stroke (RGB888)
  uint32_t glow_color;     // Secondary / stripe / tail accent color (RGB888)
  uint32_t accent_color;   // Eye ring / lure / front highlight (RGB888)
  float body_length_px;    // Total visual length
  float body_height_px;    // Peak rib height
  uint8_t rib_count;       // Floating curved ribs emphasizing kinetic bone wave
  float stroke_radius_px;  // Core stroke half-width (1.25..1.70 px = crisp bold line weight)
  float cruise_speed;      // Relaxed wandering speed (px/sec)
  float chase_speed;       // Excited feeding speed (px/sec)
  float min_depth_y;       // Preferred upper swim bound (px)
  float max_depth_y;       // Preferred lower swim bound (px)
};

constexpr SpeciesDef kSpeciesCatalog[] = {
    {
        SpeciesId::NeonDrift, "neon_drift", "Neon Drift", true, FishBreedStyle::SleekTetra,
        0x00F6FF, 0x074159, 0xE8FFFF, 58.0f, 22.0f, 3, 1.65f, 30.0f, 82.0f, 78.0f, 212.0f,
    },
    {
        SpeciesId::EmberTetra, "ember_tetra", "Ember Tetra", true, FishBreedStyle::SleekTetra,
        0xFF822E, 0x5E2408, 0xFFF0C2, 44.0f, 17.0f, 3, 1.35f, 36.0f, 90.0f, 112.0f, 242.0f,
    },
    {
        SpeciesId::MoonJelly, "moon_jelly", "Moon Jelly", false, FishBreedStyle::SleekTetra,
        0xD28EFF, 0x421C6E, 0xF5E6FF, 32.0f, 24.0f, 3, 1.30f, 18.0f, 46.0f, 66.0f, 195.0f,
    },
    {
        SpeciesId::JadeLoach, "jade_loach", "Jade Loach", false, FishBreedStyle::SleekTetra,
        0x3BFF9E, 0x0B4D30, 0xDCFFEE, 62.0f, 17.0f, 4, 1.45f, 34.0f, 86.0f, 185.0f, 254.0f,
    },
    // Tank 1 — Zen Koi Pond
    {
        SpeciesId::KohakuKoi, "kohaku_koi", "Kohaku Koi", true, FishBreedStyle::RoyalKoi,
        0xFF4757, 0xFFF5F5, 0xFFFFFF, 64.0f, 23.0f, 4, 1.65f, 24.0f, 68.0f, 76.0f, 220.0f,
    },
    {
        SpeciesId::YamabukiKoi, "yamabuki_koi", "Yamabuki Ogon", true, FishBreedStyle::RoyalKoi,
        0xFFD338, 0xFFF7D1, 0xFFFDF0, 58.0f, 21.0f, 4, 1.50f, 26.0f, 72.0f, 96.0f, 238.0f,
    },
    // Tank 2 — Coral Reef Lagoon
    {
        SpeciesId::ReefClown, "reef_clown", "Ocellaris Clown", true, FishBreedStyle::ReefClown,
        0xFF7B24, 0xFFFFFF, 0xFFF4E6, 46.0f, 24.0f, 3, 1.55f, 32.0f, 86.0f, 118.0f, 244.0f,
    },
    {
        SpeciesId::RegalTang, "regal_tang", "Regal Blue Tang", true, FishBreedStyle::ReefClown,
        0x2E8CFF, 0xFFE638, 0xD6EEFF, 52.0f, 23.0f, 3, 1.55f, 35.0f, 92.0f, 72.0f, 210.0f,
    },
    // Tank 3 — Bamboo Lotus Sanctuary
    {
        SpeciesId::SapphireBetta, "sapphire_betta", "Sapphire Betta", true, FishBreedStyle::VeilBetta,
        0x22D3FF, 0x6A8CFF, 0xE6FAFF, 52.0f, 21.0f, 3, 1.50f, 23.0f, 74.0f, 82.0f, 216.0f,
    },
    {
        SpeciesId::RoseBetta, "rose_betta", "Rose Petal Betta", true, FishBreedStyle::VeilBetta,
        0xFF5CA8, 0xFF9ED2, 0xFFEAF5, 48.0f, 20.0f, 3, 1.45f, 25.0f, 78.0f, 108.0f, 238.0f,
    },
    // Tank 4 — Abyssal Biolume Trench
    {
        SpeciesId::LanternAngler, "lantern_angler", "Lantern Angler", true, FishBreedStyle::DeepAngler,
        0x1CE8C8, 0x64FFE8, 0xB8FFF8, 56.0f, 22.0f, 3, 1.60f, 22.0f, 72.0f, 104.0f, 242.0f,
    },
    {
        SpeciesId::GhostDragonet, "ghost_dragonet", "Ghost Dragonet", true, FishBreedStyle::DeepAngler,
        0xB87AFF, 0x5CE6FF, 0xF0E6FF, 50.0f, 20.0f, 3, 1.45f, 26.0f, 76.0f, 76.0f, 222.0f,
    },
    // Tank 5 — Amazon Blackwater Roots
    {
        SpeciesId::TurquoiseDiscus, "turquoise_discus", "Turquoise Discus", true, FishBreedStyle::AmazonDiscus,
        0x1FF0D8, 0x74B9FF, 0xE6FFFC, 48.0f, 30.0f, 4, 1.55f, 21.0f, 66.0f, 86.0f, 218.0f,
    },
    {
        SpeciesId::PigeonDiscus, "pigeon_discus", "Pigeon Discus", true, FishBreedStyle::AmazonDiscus,
        0xFF8C3B, 0xFFD166, 0xFFF3D6, 45.0f, 28.0f, 4, 1.45f, 22.0f, 68.0f, 110.0f, 236.0f,
    },
    // Tank 6 — Midnight Pier (Royal Angelfish pair)
    {
        SpeciesId::RoyalEmberAngel, "royal_ember_angel", "Ember Angelfish", true, FishBreedStyle::RoyalAngel,
        0xFF9C5E, 0xFFD88A, 0xFFF6E8, 46.0f, 32.0f, 3, 1.50f, 21.0f, 66.0f, 84.0f, 222.0f,
    },
    {
        SpeciesId::SilverMoonAngel, "silver_moon_angel", "Silver Angelfish", true, FishBreedStyle::RoyalAngel,
        0xB8DCFF, 0xF6D292, 0xFFFFFF, 44.0f, 30.0f, 3, 1.45f, 22.0f, 68.0f, 102.0f, 236.0f,
    },
    // Tank 8 — Sunken Ruins (Swordtail pair)
    {
        SpeciesId::SapphireSwordtail, "sapphire_swordtail", "Sapphire Swordtail", true, FishBreedStyle::Swordtail,
        0x5CB8FF, 0xA6F0FF, 0xF4FAFF, 54.0f, 19.0f, 3, 1.50f, 31.0f, 84.0f, 78.0f, 214.0f,
    },
    {
        SpeciesId::SunsetSwordtail, "sunset_swordtail", "Sunset Swordtail", true, FishBreedStyle::Swordtail,
        0xFF6E8A, 0xFFD670, 0xFFF5E8, 50.0f, 18.0f, 3, 1.45f, 33.0f, 86.0f, 104.0f, 238.0f,
    },
    // Tank 7 & 9 — Celestial Betta & Opal Ghost Clown
    {
        SpeciesId::CelestialBetta, "celestial_betta", "Celestial Betta", true, FishBreedStyle::VeilBetta,
        0xA8CEFF, 0xF6D292, 0xFFFFFF, 54.0f, 21.0f, 3, 1.50f, 22.0f, 72.0f, 82.0f, 220.0f,
    },
    {
        SpeciesId::OpalClown, "opal_clown", "Opal Ghost Clown", true, FishBreedStyle::ReefClown,
        0xD8A8FF, 0xFFF4E4, 0xFFFFFF, 46.0f, 22.0f, 3, 1.50f, 29.0f, 82.0f, 108.0f, 240.0f,
    },
};

constexpr size_t kSpeciesCount = sizeof(kSpeciesCatalog) / sizeof(kSpeciesCatalog[0]);

constexpr uint32_t speciesBit(SpeciesId id) {
  return (static_cast<uint8_t>(id) < 32) ? (1u << static_cast<uint8_t>(id)) : 0u;
}

// Minimum starter pair required for backward-compatible v2 NVS save validation across firmware upgrades
constexpr uint32_t kCoreStarterMask =
    speciesBit(SpeciesId::NeonDrift) | speciesBit(SpeciesId::EmberTetra);

constexpr uint32_t kStarterUnlockedMask =
    kCoreStarterMask |
    speciesBit(SpeciesId::KohakuKoi) | speciesBit(SpeciesId::YamabukiKoi) |
    speciesBit(SpeciesId::ReefClown) | speciesBit(SpeciesId::RegalTang) |
    speciesBit(SpeciesId::SapphireBetta) | speciesBit(SpeciesId::RoseBetta) |
    speciesBit(SpeciesId::LanternAngler) | speciesBit(SpeciesId::GhostDragonet) |
    speciesBit(SpeciesId::TurquoiseDiscus) | speciesBit(SpeciesId::PigeonDiscus) |
    speciesBit(SpeciesId::RoyalEmberAngel) | speciesBit(SpeciesId::SilverMoonAngel) |
    speciesBit(SpeciesId::SapphireSwordtail) | speciesBit(SpeciesId::SunsetSwordtail) |
    speciesBit(SpeciesId::CelestialBetta) | speciesBit(SpeciesId::OpalClown);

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

// Environment — Authoritative 10-aquarium biome catalog (palette, flora anchors, vents, landmarks)
struct TankThemeDef {
  TankBiomeId id;
  const char* slug;
  const char* display_name;
  SpeciesId species_a;
  SpeciesId species_b;
  uint32_t bg_top_rgb;
  uint32_t surface_line_rgb;
  uint32_t surface_glow_rgb;
  uint32_t substrate_rgb;
  uint32_t pebble_rgb;
  uint32_t flora_core_rgb;
  uint32_t mote_rgb;
  uint32_t bubble_rim_rgb;
  uint32_t accent_a_rgb;
  uint32_t accent_b_rgb;
  float flora_x[5];
  float flora_h[5];
  float vent_x[3];
  float landmark_x[4];
  float landmark_y[4];
};

constexpr TankThemeDef kTankCatalog[] = {
    {
        TankBiomeId::IwagumiNature, "iwagumi", "IWAGUMI NATURE",
        SpeciesId::NeonDrift, SpeciesId::EmberTetra,
        0x020812, 0x26B8F0, 0x0B3852, 0x03070C, 0x10283B,
        0x1BFF80, 0x286E8C, 0x4CE4FF, 0x1B465E, 0x4A3525,
        {56.0f, 86.0f, 126.0f, 398.0f, 430.0f},
        {82.0f, 66.0f, 56.0f, 62.0f, 78.0f},
        {152.0f, 268.0f, 366.0f},
        {158.0f, 96.0f, 378.0f, 256.0f},
        {218.0f, 196.0f, 216.0f, 118.0f},
    },
    {
        TankBiomeId::ZenKoiPond, "zen_koi", "ZEN KOI POND",
        SpeciesId::KohakuKoi, SpeciesId::YamabukiKoi,
        0x020A0D, 0x44D6B8, 0x0B403A, 0x04080A, 0x18383A,
        0x2BE87A, 0x3D8A7A, 0x7CF5E8, 0xFF6B9E, 0x2E595C,
        {48.0f, 76.0f, 408.0f, 434.0f, 452.0f},
        {78.0f, 62.0f, 58.0f, 74.0f, 64.0f},
        {88.0f, 240.0f, 392.0f},
        {126.0f, 344.0f, 238.0f, 178.0f},
        {96.0f, 102.0f, 186.0f, 214.0f},
    },
    {
        TankBiomeId::CoralReefLagoon, "coral_reef", "CORAL REEF LAGOON",
        SpeciesId::ReefClown, SpeciesId::RegalTang,
        0x020A18, 0x38D6FF, 0x0B446B, 0x050912, 0x1A3E5C,
        0xFF6E9C, 0x3BA6C9, 0x7AEBFF, 0xFF6E7E, 0xB87AFF,
        {88.0f, 112.0f, 134.0f, 364.0f, 392.0f},
        {46.0f, 54.0f, 44.0f, 50.0f, 44.0f},
        {118.0f, 246.0f, 378.0f},
        {114.0f, 376.0f, 244.0f, 190.0f},
        {214.0f, 212.0f, 136.0f, 170.0f},
    },
    {
        TankBiomeId::BambooSanctuary, "bamboo_sanctuary", "BAMBOO SANCTUARY",
        SpeciesId::SapphireBetta, SpeciesId::RoseBetta,
        0x010A08, 0x2CE8A8, 0x0A4232, 0x030807, 0x153B30,
        0x2EFF92, 0x2F8F6E, 0x6EFFD8, 0x18C872, 0x2A4F48,
        {72.0f, 104.0f, 382.0f, 412.0f, 442.0f},
        {64.0f, 52.0f, 56.0f, 68.0f, 54.0f},
        {96.0f, 242.0f, 390.0f},
        {116.0f, 366.0f, 240.0f, 176.0f},
        {162.0f, 158.0f, 128.0f, 206.0f},
    },
    {
        TankBiomeId::AbyssalTrench, "abyssal_trench", "ABYSSAL TRENCH",
        SpeciesId::LanternAngler, SpeciesId::GhostDragonet,
        0x040212, 0x7C66FF, 0x1E1652, 0x04030A, 0x26214D,
        0x48F5FF, 0x625CE6, 0x8CF5FF, 0x36D8FF, 0xA85CFF,
        {68.0f, 94.0f, 388.0f, 414.0f, 438.0f},
        {54.0f, 46.0f, 48.0f, 58.0f, 44.0f},
        {102.0f, 238.0f, 374.0f},
        {118.0f, 364.0f, 240.0f, 194.0f},
        {214.0f, 208.0f, 178.0f, 124.0f},
    },
    {
        TankBiomeId::AmazonBlackwater, "amazon_blackwater", "AMAZON BLACKWATER",
        SpeciesId::TurquoiseDiscus, SpeciesId::PigeonDiscus,
        0x0C0702, 0xE6A23C, 0x452A0B, 0x060402, 0x382412,
        0x2AD668, 0x996B33, 0xFFD98C, 0x6E4826, 0xA8723E,
        {66.0f, 114.0f, 160.0f, 368.0f, 418.0f},
        {78.0f, 64.0f, 52.0f, 68.0f, 76.0f},
        {134.0f, 258.0f, 380.0f},
        {138.0f, 236.0f, 344.0f, 294.0f},
        {148.0f, 128.0f, 184.0f, 212.0f},
    },
    {
        TankBiomeId::MidnightPier, "midnight_pier", "MIDNIGHT PIER",
        SpeciesId::RoyalEmberAngel, SpeciesId::SilverMoonAngel,
        0x050916, 0x84B8E8, 0x1A2E4D, 0x04060D, 0x263B59,
        0x489CB8, 0x5A84B0, 0xA6D8FF, 0x344666, 0xFFCE78,
        {54.0f, 92.0f, 376.0f, 414.0f, 444.0f},
        {60.0f, 48.0f, 52.0f, 66.0f, 50.0f},
        {146.0f, 256.0f, 364.0f},
        {136.0f, 258.0f, 348.0f, 212.0f},
        {132.0f, 168.0f, 192.0f, 118.0f},
    },
    {
        TankBiomeId::ToriiShrine, "torii_shrine", "TORII SHRINE",
        SpeciesId::CelestialBetta, SpeciesId::YamabukiKoi,
        0x100A10, 0xE4B09A, 0x45262B, 0x090609, 0x4E3238,
        0x5EC08A, 0xA6787E, 0xFFDCC8, 0x9C343A, 0xFFCE78,
        {48.0f, 78.0f, 398.0f, 428.0f, 452.0f},
        {64.0f, 52.0f, 56.0f, 68.0f, 54.0f},
        {118.0f, 240.0f, 362.0f},
        {162.0f, 318.0f, 240.0f, 214.0f},
        {114.0f, 120.0f, 182.0f, 216.0f},
    },
    {
        TankBiomeId::SunkenRuins, "sunken_ruins", "SUNKEN RUINS",
        SpeciesId::SapphireSwordtail, SpeciesId::SunsetSwordtail,
        0x030E0D, 0x7CE0C0, 0x16443A, 0x030A09, 0x24564A,
        0x56D896, 0x4C9884, 0x9CF5DC, 0x28544A, 0x6EB49C,
        {42.0f, 128.0f, 348.0f, 412.0f, 444.0f},
        {58.0f, 46.0f, 50.0f, 62.0f, 48.0f},
        {110.0f, 242.0f, 370.0f},
        {114.0f, 364.0f, 240.0f, 194.0f},
        {178.0f, 174.0f, 134.0f, 212.0f},
    },
    {
        TankBiomeId::CoastalCliffs, "coastal_cliffs", "COASTAL CLIFFS",
        SpeciesId::TurquoiseDiscus, SpeciesId::OpalClown,
        0x060A18, 0x7ECCF2, 0x1A365A, 0x040710, 0x2A4668,
        0x62A8D6, 0x6C96C2, 0xBCE4FF, 0x2C3E5E, 0xFFE098,
        {126.0f, 162.0f, 336.0f, 384.0f, 434.0f},
        {54.0f, 44.0f, 48.0f, 60.0f, 48.0f},
        {152.0f, 248.0f, 356.0f},
        {138.0f, 344.0f, 242.0f, 198.0f},
        {144.0f, 152.0f, 196.0f, 122.0f},
    },
};

constexpr size_t kTankCount = sizeof(kTankCatalog) / sizeof(kTankCatalog[0]);

inline bool isValidTankBiomeId(uint8_t raw_id) {
  return raw_id < kTankCount;
}

inline const TankThemeDef& getTankThemeDef(TankBiomeId id) {
  const uint8_t idx = static_cast<uint8_t>(id);
  if (idx < kTankCount) {
    return kTankCatalog[idx];
  }
  return kTankCatalog[0];
}

// Fauna — Distinct vivid child fish neon palettes (intentionally different from parent hues)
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
