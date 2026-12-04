#include "aquarium_sim.h"

#include <algorithm>
#include <cmath>

namespace aquarium {

namespace {

constexpr float kPi = 3.14159265f;
constexpr float kTwoPi = 6.28318530f;

float clampFloat(float value, float min_val, float max_val) {
  if (value < min_val) {
    return min_val;
  }
  if (value > max_val) {
    return max_val;
  }
  return value;
}

}  // namespace

// Simulation — Initialization and save-state hydration
void AquariumSim::init(uint32_t rng_seed, uint8_t default_backlight) {
  const AquariumSaveData defaults = makeDefaultSaveData(default_backlight);
  initFromSave(defaults, rng_seed, default_backlight);
  state_dirty_ = false;
}

bool AquariumSim::initFromSave(const AquariumSaveData& save, uint32_t rng_seed,
                               uint8_t default_backlight) {
  rng_.seed(rng_seed);
  elapsed_sec_ = 0.0f;
  next_ambient_bubble_sec_ = rng_.rangeFloat(config::AMBIENT_BUBBLE_MIN_SEC,
                                             config::AMBIENT_BUBBLE_MAX_SEC);
  next_vent_stream_sec_ = rng_.rangeFloat(12.0f, 22.0f);
  next_diffuser_bubble_sec_ = rng_.rangeFloat(1.8f, 3.8f);
  next_surface_kiss_sec_ = rng_.rangeFloat(10.0f, 20.0f);
  next_visitor_sec_ = rng_.rangeFloat(24.0f, 46.0f);
  next_crawler_sec_ = rng_.rangeFloat(36.0f, 62.0f);
  next_social_sec_ = rng_.rangeFloat(14.0f, 26.0f);
  next_baby_sec_ = rng_.rangeFloat(28.0f, 52.0f);
  next_firefly_wave_sec_ = rng_.rangeFloat(2.0f, 4.0f);
  next_stray_firefly_sec_ = rng_.rangeFloat(5.0f, 10.0f);
  greet_cooldown_sec_ = 0.0f;
  floor_current_ = 0.0f;
  target_current_ = rng_.rangeFloat(-0.35f, 0.35f);
  next_current_sec_ = rng_.rangeFloat(10.0f, 20.0f);
  next_shell_sec_ = rng_.rangeFloat(10.0f, 20.0f);
  last_baby_color_ = static_cast<uint8_t>(
      rng_.rangeInt(0, static_cast<int32_t>(kBabyPaletteCount) - 1));

  for (auto& f : fishes_) {
    f = Fish{};
  }
  for (auto& p : pellets_) {
    p = Pellet{};
  }
  for (auto& b : bubbles_) {
    b = Bubble{};
  }
  for (auto& r : ripples_) {
    r = Ripple{};
  }
  for (auto& v : visitors_) {
    v = Visitor{};
  }
  crawler_ = Crawler{};
  baby_ = BabyFish{};
  for (auto& s : shells_) {
    s = Shell{};
  }
  initFireflies();

  const bool valid = isSaveDataValid(save);
  const AquariumSaveData effective = valid ? save : makeDefaultSaveData(default_backlight);

  active_tank_id_ = static_cast<TankBiomeId>(effective.active_tank_id);
  backlight_level_ = std::max(config::BACKLIGHT_MIN_LEVEL, effective.backlight_level);
  backlight_norm_ = config::backlightPwmToNorm(backlight_level_);
  brightness_hud_hold_ = 0.0f;
  brightness_hud_alpha_ = 0.0f;
  tank_banner_hold_ = 0.0f;
  tank_banner_alpha_ = 0.0f;
  total_feeds_ = effective.total_feeds;
  pellets_eaten_ = effective.pellets_eaten;
  unlocked_species_mask_ = effective.unlocked_species_mask | kStarterUnlockedMask;
  state_dirty_ = !valid;

  initSeaweed();
  initShells();
  initMotes();

  for (uint8_t i = 0; i < effective.active_fish_count && i < config::MAX_FISH; ++i) {
    spawnFishAtSlot(i, static_cast<SpeciesId>(effective.active_species[i]));
  }

  // Seed two calm initial bubbles appropriate to the active biome.
  const TankThemeDef& theme = getTankThemeDef(active_tank_id_);
  const float b0x = (active_tank_id_ == TankBiomeId::IwagumiNature) ? 24.0f : theme.vent_x[0];
  spawnBubble(b0x, static_cast<float>(floorYAt(static_cast<int16_t>(b0x)) - 24), 2);
  spawnBubble(seaweeds_[4].base_x,
              static_cast<float>(floorYAt(static_cast<int16_t>(seaweeds_[4].base_x)) - 64), 3);

  return valid;
}

void AquariumSim::initSeaweed() {
  const TankThemeDef& theme = getTankThemeDef(active_tank_id_);
  for (uint8_t i = 0; i < config::MAX_SEAWEED; ++i) {
    seaweeds_[i].base_x = theme.flora_x[i] + rng_.rangeFloat(-5.0f, 5.0f);
    seaweeds_[i].height = theme.flora_h[i] + rng_.rangeFloat(-5.0f, 5.0f);
    seaweeds_[i].phase_offset = rng_.rangeFloat(0.0f, kTwoPi);
    seaweeds_[i].sway_speed = rng_.rangeFloat(0.85f, 1.35f);
    seaweeds_[i].sway_amp = rng_.rangeFloat(5.0f, 8.0f);
    seaweeds_[i].segments = 6;
  }
}

void AquariumSim::initShells() {
  // Seed 3 subtle shells/pebble accents nestled along the open sandy center floor at boot.
  constexpr float kStartX[3] = {206.0f, 274.0f, 332.0f};
  for (uint8_t i = 0; i < 3 && i < config::MAX_SHELLS; ++i) {
    Shell& s = shells_[i];
    s = Shell{};
    s.active = true;
    s.kind = static_cast<ShellKind>(i % 3);
    s.color_index = static_cast<uint8_t>(
        rng_.rangeInt(0, static_cast<int32_t>(kShellColorCount) - 1));
    s.x = kStartX[i] + rng_.rangeFloat(-18.0f, 18.0f);
    s.y = static_cast<float>(floorYAt(static_cast<int16_t>(s.x))) +
          rng_.rangeFloat(3.0f, 8.0f);
    s.vx = 0.0f;
    s.tilt = rng_.rangeFloat(-0.18f, 0.18f);
    s.life = 1.0f;
    s.max_age = rng_.rangeFloat(85.0f, 150.0f);
    s.age = rng_.rangeFloat(6.0f, 24.0f);
    s.size = static_cast<uint8_t>(rng_.rangeInt(6, 9));
  }
}

void AquariumSim::initMotes() {
  for (uint8_t i = 0; i < config::MAX_MOTES; ++i) {
    Mote& m = motes_[i];
    m.x = rng_.rangeFloat(8.0f, static_cast<float>(config::TANK_WIDTH - 8));
    m.y = rng_.rangeFloat(static_cast<float>(config::WATER_SURFACE_Y + 14),
                          static_cast<float>(config::SUBSTRATE_TOP_Y - 14));
    m.speed = rng_.rangeFloat(3.5f, 8.5f);
    m.phase = rng_.rangeFloat(0.0f, kTwoPi);
    m.bright = static_cast<uint8_t>(i & 1u);
  }
}

void AquariumSim::initFireflies() {
  for (auto& ff : fireflies_) {
    ff = Firefly{};
  }
}

bool AquariumSim::spawnFirefly() {
  for (auto& ff : fireflies_) {
    if (ff.active) {
      continue;
    }
    ff = Firefly{};
    ff.active = true;
    ff.warm_gold = (rng_.nextUnit() < 0.72f) ? 1u : 0u;
    ff.radius = (rng_.nextUnit() < 0.55f) ? 2u : 1u;
    ff.x = rng_.rangeFloat(22.0f, static_cast<float>(config::TANK_WIDTH - 22));
    // Float organically both near the moonlit night surface and drifting through calm water
    ff.y = rng_.rangeFloat(8.0f, static_cast<float>(config::SUBSTRATE_TOP_Y - 36));
    ff.vx = rng_.rangeFloat(-7.5f, 7.5f);
    if (std::fabs(ff.vx) < 2.2f) {
      ff.vx = (ff.vx >= 0.0f) ? 2.6f : -2.6f;
    }
    ff.vy = rng_.rangeFloat(-3.4f, 2.2f);
    ff.age = 0.0f;
    ff.lifetime = rng_.rangeFloat(6.5f, 13.5f);
    ff.blink_phase = rng_.rangeFloat(0.0f, kTwoPi);
    ff.blink_speed = rng_.rangeFloat(1.4f, 2.8f);
    return true;
  }
  return false;
}

uint8_t AquariumSim::triggerFireflies(uint8_t count) {
  const uint8_t target = (count > 0)
                             ? std::min<uint8_t>(count, config::MAX_FIREFLIES)
                             : static_cast<uint8_t>(rng_.rangeInt(4, config::MAX_FIREFLIES));
  uint8_t spawned = 0;
  for (uint8_t i = 0; i < target; ++i) {
    if (spawnFirefly()) {
      ++spawned;
    }
  }
  return spawned;
}

void AquariumSim::spawnShell(bool from_edge) {
  for (auto& s : shells_) {
    if (!s.active) {
      s = Shell{};
      s.active = true;
      s.kind = static_cast<ShellKind>(rng_.rangeInt(0, 2));
      s.color_index = static_cast<uint8_t>(
          rng_.rangeInt(0, static_cast<int32_t>(kShellColorCount) - 1));
      s.tilt = rng_.rangeFloat(-0.18f, 0.18f);
      s.max_age = rng_.rangeFloat(85.0f, 150.0f);
      s.age = 0.0f;
      s.size = static_cast<uint8_t>(rng_.rangeInt(6, 9));
      if (from_edge) {
        const bool from_left = (floor_current_ >= 0.0f);
        s.x = from_left ? -6.0f : static_cast<float>(config::TANK_WIDTH + 6);
        s.vx = floor_current_ * rng_.rangeFloat(2.2f, 3.8f);
        s.life = 1.0f;
      } else {
        s.x = rng_.rangeFloat(190.0f, 345.0f);
        s.vx = 0.0f;
        s.life = 0.05f;
      }
      s.y = static_cast<float>(floorYAt(static_cast<int16_t>(s.x))) +
            rng_.rangeFloat(3.0f, 8.0f);
      return;
    }
  }
}

void AquariumSim::spawnFishAtSlot(uint8_t slot, SpeciesId species) {
  if (slot >= config::MAX_FISH) {
    return;
  }
  const SpeciesDef& def = getSpeciesDef(species);
  Fish& fish = fishes_[slot];
  fish = Fish{};
  fish.active = true;
  fish.species = def.id;
  fish.state = FishState::Cruise;
  fish.x = rng_.rangeFloat(config::FISH_MARGIN_X + 30.0f,
                           static_cast<float>(config::TANK_WIDTH) - config::FISH_MARGIN_X - 30.0f);
  fish.y = rng_.rangeFloat(def.min_depth_y, def.max_depth_y);
  fish.facing = (rng_.nextU32() & 1u) ? 1 : -1;
  fish.vx = static_cast<float>(fish.facing) * def.cruise_speed * 0.7f;
  fish.vy = 0.0f;
  fish.hunger = rng_.rangeFloat(0.45f, 0.70f);
  fish.swim_phase = rng_.rangeFloat(0.0f, kTwoPi);
  fish.speed_factor = rng_.rangeFloat(0.88f, 1.14f);
  fish.bubble_timer = rng_.rangeFloat(config::FISH_BUBBLE_MIN_SEC, config::FISH_BUBBLE_MAX_SEC);
  fish.glow_boost = 0.0f;
  fish.target_pellet = -1;
  pickNextSwimPace(fish.pace, fish.pace_timer);
  fish.pace_mult = paceTargetMultiplier(fish.pace);
  pickCruiseTarget(slot);
}

// Simulation — User feeding and water-tap interactions
uint8_t AquariumSim::feedAt(int16_t tap_x, int16_t tap_y) {
  const float drop_x = clampFloat(static_cast<float>(tap_x), 20.0f,
                                  static_cast<float>(config::TANK_WIDTH - 20));
  const float drop_y = clampFloat(static_cast<float>(tap_y),
                                  static_cast<float>(config::WATER_SURFACE_Y + 3),
                                  static_cast<float>(config::WATER_SURFACE_Y + 34));
  const uint8_t desired = static_cast<uint8_t>(
      rng_.rangeInt(config::PELLETS_PER_TAP_MIN, config::PELLETS_PER_TAP_MAX));

  uint8_t spawned = 0;
  for (uint8_t i = 0; i < config::MAX_PELLETS && spawned < desired; ++i) {
    if (!pellets_[i].active) {
      Pellet& p = pellets_[i];
      p = Pellet{};
      p.active = true;
      p.on_floor = false;
      p.x = clampFloat(drop_x + rng_.rangeFloat(-config::PELLET_SPAWN_SPREAD_X,
                                                config::PELLET_SPAWN_SPREAD_X),
                       14.0f, static_cast<float>(config::TANK_WIDTH - 14));
      p.y = drop_y + rng_.rangeFloat(-3.0f, 6.0f);
      p.vx = rng_.rangeFloat(-6.0f, 6.0f);
      p.vy = rng_.rangeFloat(config::PELLET_SINK_SPEED_MIN, config::PELLET_SINK_SPEED_MAX);
      p.drift_phase = rng_.rangeFloat(0.0f, kTwoPi);
      p.floor_age = 0.0f;
      p.radius = static_cast<uint8_t>(rng_.rangeInt(3, 4));
      ++spawned;
    }
  }

  // Always show a tactile water-surface splash directly aligned at tap X.
  spawnRipple(drop_x, static_cast<float>(config::WATER_SURFACE_Y + 3), 28.0f, 0.65f, true);
  if (spawned > 0) {
    spawnBubble(drop_x + rng_.rangeFloat(-6.0f, 6.0f), drop_y + 8.0f, 3);
    ++total_feeds_;
    state_dirty_ = true;
  }

  return spawned;
}

void AquariumSim::tapWaterAt(int16_t tap_x, int16_t tap_y) {
  const float rx = clampFloat(static_cast<float>(tap_x), 12.0f,
                              static_cast<float>(config::TANK_WIDTH - 12));
  const float ry = clampFloat(static_cast<float>(tap_y),
                              static_cast<float>(config::WATER_SURFACE_Y + 10),
                              static_cast<float>(config::SUBSTRATE_TOP_Y - 10));

  spawnRipple(rx, ry, 24.0f, 0.55f, false);

  for (auto& fish : fishes_) {
    if (!fish.active) {
      continue;
    }
    const float dx = fish.x - rx;
    const float dy = fish.y - ry;
    const float dist_sq = dx * dx + dy * dy;
    if (dist_sq < config::FISH_SCARE_RADIUS * config::FISH_SCARE_RADIUS && dist_sq > 1.0f) {
      const float dist = std::sqrt(dist_sq);
      const SpeciesDef& def = getSpeciesDef(fish.species);
      fish.state = FishState::Startled;
      fish.state_timer = rng_.rangeFloat(0.65f, 1.15f);
      fish.target_pellet = -1;
      fish.vx = (dx / dist) * def.chase_speed * 0.95f;
      fish.vy = (dy / dist) * def.chase_speed * 0.45f;
      if (std::fabs(fish.vx) > 2.0f) {
        fish.facing = (fish.vx >= 0.0f) ? 1 : -1;
      }
      spawnBubble(fish.x, fish.y - 4.0f, 2);
    }
  }

  // Cute playful sideways scuttle if user taps near an active floor crawler.
  if (crawler_.active) {
    const float dx = crawler_.x - rx;
    const float dy = crawler_.y - ry;
    if (dx * dx + dy * dy < 78.0f * 78.0f) {
      crawler_.dir = (dx >= 0.0f) ? 1 : -1;
      crawler_.pause_timer = 0.0f;
      crawler_.boost_timer = 0.95f;
      spawnBubble(crawler_.x, crawler_.y - 8.0f, 2);
    }
  }

  // Gentle water-pulse swirl gradually shifts nearby seashells when tapping near the tank floor.
  if (ry > static_cast<float>(config::SUBSTRATE_TOP_Y - 76)) {
    for (auto& s : shells_) {
      if (!s.active) {
        continue;
      }
      const float dx = s.x - rx;
      if (std::fabs(dx) < 88.0f) {
        s.vx += ((dx >= 0.0f) ? 1.0f : -1.0f) * rng_.rangeFloat(4.5f, 8.5f);
      }
    }
  }

  // Playful little shimmy if user taps near the active baby fish.
  if (baby_.active && baby_.stage != BabyStage::Departing) {
    const float dx = baby_.x - rx;
    const float dy = baby_.y - ry;
    const float dist_sq = dx * dx + dy * dy;
    if (dist_sq < 68.0f * 68.0f && dist_sq > 1.0f) {
      const float dist = std::sqrt(dist_sq);
      baby_.vx = (dx / dist) * 56.0f;
      baby_.vy = (dy / dist) * 32.0f;
      baby_.glow_boost = std::max(baby_.glow_boost, 0.55f);
      spawnBubble(baby_.x, baby_.y - 3.0f, 2);
    }
  }
}

// Simulation — Spawn a rare passing visitor cameo from off-screen left or right
bool AquariumSim::triggerVisitor(int8_t forced_kind) {
  if (activeVisitorCount() > 0) {
    return false;
  }

  const int8_t side_dir = (rng_.nextU32() & 1u) ? 1 : -1;
  const int32_t kind_idx =
      (forced_kind >= 0 && forced_kind <= 2) ? forced_kind : rng_.rangeInt(0, 2);
  const VisitorKind kind = static_cast<VisitorKind>(kind_idx);

  if (kind == VisitorKind::Minnow) {
    const float base_y = rng_.rangeFloat(66.0f, 195.0f);
    const float speed = rng_.rangeFloat(36.0f, 44.0f);
    const float start_x = (side_dir > 0) ? -22.0f : static_cast<float>(config::TANK_WIDTH + 22);
    for (uint8_t i = 0; i < config::MAX_VISITORS; ++i) {
      Visitor& v = visitors_[i];
      v = Visitor{};
      v.active = true;
      v.kind = VisitorKind::Minnow;
      v.facing = side_dir;
      v.x = start_x - static_cast<float>(side_dir) * static_cast<float>(i) * 20.0f;
      v.base_y = clampFloat(base_y + static_cast<float>(static_cast<int>(i) - 1) * 14.0f,
                            56.0f, 225.0f);
      v.y = v.base_y;
      v.vx = static_cast<float>(side_dir) * speed;
      v.vy = 0.0f;
      v.phase = rng_.rangeFloat(0.0f, kTwoPi);
      v.bob_amp = rng_.rangeFloat(4.0f, 7.0f);
    }
  } else if (kind == VisitorKind::MoonJelly) {
    Visitor& v = visitors_[0];
    v = Visitor{};
    v.active = true;
    v.kind = VisitorKind::MoonJelly;
    v.facing = side_dir;
    v.x = (side_dir > 0) ? -24.0f : static_cast<float>(config::TANK_WIDTH + 24);
    v.base_y = rng_.rangeFloat(100.0f, 210.0f);
    v.y = v.base_y;
    v.vx = static_cast<float>(side_dir) * rng_.rangeFloat(22.0f, 28.0f);
    v.vy = rng_.rangeFloat(-3.0f, 2.0f);
    v.phase = rng_.rangeFloat(0.0f, kTwoPi);
    v.bob_amp = rng_.rangeFloat(7.0f, 11.0f);
  } else {
    Visitor& v = visitors_[0];
    v = Visitor{};
    v.active = true;
    v.kind = VisitorKind::MantaRay;
    v.facing = side_dir;
    v.x = (side_dir > 0) ? -42.0f : static_cast<float>(config::TANK_WIDTH + 42);
    v.base_y = rng_.rangeFloat(64.0f, 138.0f);
    v.y = v.base_y;
    v.vx = static_cast<float>(side_dir) * rng_.rangeFloat(28.0f, 35.0f);
    v.vy = 0.0f;
    v.phase = rng_.rangeFloat(0.0f, kTwoPi);
    v.bob_amp = rng_.rangeFloat(5.0f, 8.0f);
  }

  return true;
}

// Simulation — Spawn a rare bottom crawler along the pebble floor
bool AquariumSim::triggerCrawler(int8_t forced_kind) {
  if (crawler_.active) {
    return false;
  }
  const int8_t dir = (rng_.nextU32() & 1u) ? 1 : -1;
  const int32_t kind_idx =
      (forced_kind >= 0 && forced_kind <= 1) ? forced_kind : rng_.rangeInt(0, 1);

  crawler_ = Crawler{};
  crawler_.active = true;
  crawler_.kind = static_cast<CrawlerKind>(kind_idx);
  crawler_.dir = dir;
  crawler_.x = (dir > 0) ? -20.0f : static_cast<float>(config::TANK_WIDTH + 20);
  crawler_.y = static_cast<float>(floorYAt(static_cast<int16_t>(crawler_.x)) - 5);
  crawler_.vx = static_cast<float>(dir) * rng_.rangeFloat(16.0f, 23.0f);
  crawler_.phase = rng_.rangeFloat(0.0f, kTwoPi);
  crawler_.pause_timer = 0.0f;
  crawler_.boost_timer = 0.0f;
  return true;
}

// Simulation — Hatch a single distinct-color child between the couple (1 child at a time)
bool AquariumSim::triggerBaby() {
  if (baby_.active || !fishes_[0].active || !fishes_[1].active) {
    return false;
  }

  // Pick a distinct neon hue different from the previous child (and never cyan/coral parent hues).
  uint8_t next_color = static_cast<uint8_t>(
      (last_baby_color_ + 1u + static_cast<uint8_t>(rng_.rangeInt(0, static_cast<int32_t>(kBabyPaletteCount) - 2))) %
      kBabyPaletteCount);
  last_baby_color_ = next_color;

  const float mid_x = clampFloat((fishes_[0].x + fishes_[1].x) * 0.5f, config::FISH_MARGIN_X,
                                 static_cast<float>(config::TANK_WIDTH) - config::FISH_MARGIN_X);
  const float mid_y = clampFloat((fishes_[0].y + fishes_[1].y) * 0.5f, config::FISH_MIN_Y + 8.0f,
                                 config::FISH_MAX_Y - 12.0f);

  baby_ = BabyFish{};
  baby_.active = true;
  baby_.stage = BabyStage::Hatchling;
  baby_.color_index = next_color;
  baby_.x = mid_x;
  baby_.y = mid_y;
  baby_.facing = fishes_[0].facing;
  baby_.depart_dir = (rng_.nextU32() & 1u) ? 1 : -1;
  baby_.vx = static_cast<float>(baby_.facing) * 16.0f;
  baby_.vy = -4.0f;
  baby_.target_x = mid_x;
  baby_.target_y = mid_y;
  baby_.age_sec = 0.0f;
  baby_.scale = 0.36f;
  baby_.swim_phase = rng_.rangeFloat(0.0f, kTwoPi);
  baby_.glow_boost = 0.90f;
  pickNextSwimPace(baby_.pace, baby_.pace_timer);
  baby_.pace_mult = paceTargetMultiplier(baby_.pace);

  // Warm proud shimmer on both parents + celebratory tiny bubbles.
  fishes_[0].glow_boost = std::max(fishes_[0].glow_boost, 0.78f);
  fishes_[1].glow_boost = std::max(fishes_[1].glow_boost, 0.78f);
  spawnBubble(mid_x - 6.0f, mid_y - 4.0f, 2);
  spawnBubble(mid_x + 5.0f, mid_y - 8.0f, 3);
  spawnBubble(mid_x, mid_y - 2.0f, 2);
  return true;
}

// Simulation — Send a resident fish gracefully up to the water surface to kiss/sip air & exhale bubbles
bool AquariumSim::triggerSurfaceKiss(int8_t fish_idx) {
  int8_t chosen = -1;
  if (fish_idx >= 0 && fish_idx < config::MAX_FISH && fishes_[fish_idx].active) {
    chosen = fish_idx;
  } else {
    const uint8_t first = (rng_.nextU32() & 1u) ? 1u : 0u;
    for (uint8_t step_i = 0; step_i < 2; ++step_i) {
      const uint8_t cand = first ^ step_i;
      if (fishes_[cand].active && fishes_[cand].state != FishState::Startled &&
          fishes_[cand].state != FishState::SeekFood &&
          fishes_[cand].state != FishState::SurfaceKiss &&
          fishes_[cand].state != FishState::Carouseling) {
        chosen = static_cast<int8_t>(cand);
        break;
      }
    }
  }
  if (chosen < 0) {
    return false;
  }

  Fish& f = fishes_[chosen];
  f.state = FishState::SurfaceKiss;
  f.companion_idx = -1;
  f.target_pellet = -1;
  f.target_x = clampFloat(f.x + static_cast<float>(f.facing) * rng_.rangeFloat(36.0f, 88.0f),
                          config::FISH_MARGIN_X + 10.0f,
                          static_cast<float>(config::TANK_WIDTH) - config::FISH_MARGIN_X - 10.0f);
  f.target_y = config::FISH_SURFACE_Y;
  f.state_timer = 8.0f;

  // Occasionally let the partner casually drift up nearby while keeping natural independence.
  if (chosen < 2) {
    const uint8_t mate_idx = static_cast<uint8_t>(chosen ^ 1);
    if (fishes_[mate_idx].active && fishes_[mate_idx].state == FishState::Cruise &&
        rng_.nextUnit() < 0.25f) {
      fishes_[mate_idx].state = FishState::SocialFollow;
      fishes_[mate_idx].companion_idx = chosen;
      fishes_[mate_idx].state_timer = rng_.rangeFloat(3.6f, 5.4f);
    }
  }
  return true;
}

// Simulation — Graceful French-Angelfish-style reunion carousel between the bonded couple
// Both fish meet in open water, circle opposite each other for 4-6 seconds, then part independently.
bool AquariumSim::triggerCarousel() {
  if (!fishes_[0].active || !fishes_[1].active) {
    return false;
  }
  for (uint8_t i = 0; i < 2; ++i) {
    const FishState st = fishes_[i].state;
    if (st == FishState::Startled || st == FishState::SeekFood ||
        st == FishState::SurfaceKiss || st == FishState::Carouseling) {
      return false;
    }
  }

  const float mx = clampFloat((fishes_[0].x + fishes_[1].x) * 0.5f, 118.0f, 362.0f);
  const float my = clampFloat((fishes_[0].y + fishes_[1].y) * 0.5f, 86.0f, 214.0f);
  const float duration = rng_.rangeFloat(config::CAROUSEL_DURATION_MIN_SEC,
                                         config::CAROUSEL_DURATION_MAX_SEC);
  const float base_angle = std::atan2(fishes_[0].y - my, fishes_[0].x - mx);

  for (uint8_t i = 0; i < 2; ++i) {
    Fish& f = fishes_[i];
    f.state = FishState::Carouseling;
    f.companion_idx = static_cast<int8_t>(i ^ 1u);
    f.target_pellet = -1;
    f.target_x = mx;
    f.target_y = my;
    f.state_timer = duration;
    f.carousel_angle = base_angle + (i == 1 ? kPi : 0.0f);
    f.glow_boost = std::max(f.glow_boost, 0.52f);
  }
  return true;
}

// Simulation — Trigger a gradual bottom-floor tide surge that slowly creeps seashells along the bed
void AquariumSim::triggerFloorCurrent(float strength) {
  float clamped = clampFloat(strength, -1.0f, 1.0f);
  if (std::fabs(clamped) < 0.35f) {
    clamped = (rng_.nextU32() & 1u) ? 0.85f : -0.85f;
  }
  target_current_ = clamped;
  // Let floor_current_ build gradually from its current value rather than snapping abruptly.
  floor_current_ += (clamped - floor_current_) * 0.25f;
  next_current_sec_ = rng_.rangeFloat(14.0f, 22.0f);
}

// Simulation — Switch between the 6 themed aquariums and spawn their native fish breed pair
bool AquariumSim::setTank(TankBiomeId id, bool show_banner) {
  const uint8_t raw = static_cast<uint8_t>(id);
  if (!isValidTankBiomeId(raw)) {
    return false;
  }

  active_tank_id_ = id;
  const TankThemeDef& theme = getTankThemeDef(id);

  // Clear transient entities so the new biome enters calm and clutter-free.
  for (auto& f : fishes_) f = Fish{};
  for (auto& p : pellets_) p = Pellet{};
  for (auto& b : bubbles_) b = Bubble{};
  for (auto& r : ripples_) r = Ripple{};
  for (auto& v : visitors_) v = Visitor{};
  crawler_ = Crawler{};
  baby_ = BabyFish{};
  for (auto& s : shells_) s = Shell{};
  initFireflies();

  initSeaweed();
  initShells();
  initMotes();

  spawnFishAtSlot(0, theme.species_a);
  spawnFishAtSlot(1, theme.species_b);
  // Start the new couple on naturally independent sides of their new habitat.
  fishes_[0].x = rng_.rangeFloat(100.0f, 190.0f);
  fishes_[1].x = rng_.rangeFloat(290.0f, 380.0f);
  pickCruiseTarget(0);
  pickCruiseTarget(1);

  const float b0x = (active_tank_id_ == TankBiomeId::IwagumiNature) ? 24.0f : theme.vent_x[0];
  spawnBubble(b0x, static_cast<float>(floorYAt(static_cast<int16_t>(b0x)) - 22), 2);
  spawnBubble(seaweeds_[4].base_x,
              static_cast<float>(floorYAt(static_cast<int16_t>(seaweeds_[4].base_x)) - 58), 3);

  next_social_sec_ = rng_.rangeFloat(12.0f, 24.0f);
  next_surface_kiss_sec_ = rng_.rangeFloat(10.0f, 20.0f);
  next_firefly_wave_sec_ = rng_.rangeFloat(1.6f, 3.2f);
  next_stray_firefly_sec_ = rng_.rangeFloat(4.5f, 9.0f);
  if (show_banner) {
    tank_banner_hold_ = config::TANK_BANNER_HOLD_SEC;
    tank_banner_alpha_ = 1.0f;
  }
  state_dirty_ = true;
  return true;
}

void AquariumSim::nextTank() {
  const uint8_t next_id =
      static_cast<uint8_t>((static_cast<uint8_t>(active_tank_id_) + 1u) % kTankCount);
  setTank(static_cast<TankBiomeId>(next_id), true);
}

void AquariumSim::prevTank() {
  const uint8_t prev_id = static_cast<uint8_t>(
      (static_cast<uint8_t>(active_tank_id_) + kTankCount - 1u) % kTankCount);
  setTank(static_cast<TankBiomeId>(prev_id), true);
}

// Simulation — Local species unlock and tank stocking (marketplace-ready hooks)
bool AquariumSim::unlockSpecies(SpeciesId id) {
  const uint8_t raw = static_cast<uint8_t>(id);
  if (!isValidSpeciesId(raw)) {
    return false;
  }
  const uint32_t bit = speciesBit(id);
  if ((unlocked_species_mask_ & bit) == 0u) {
    unlocked_species_mask_ |= bit;
    state_dirty_ = true;
  }
  return true;
}

bool AquariumSim::isSpeciesUnlocked(SpeciesId id) const {
  return (unlocked_species_mask_ & speciesBit(id)) != 0u;
}

bool AquariumSim::addFish(SpeciesId id) {
  if (!isSpeciesUnlocked(id)) {
    return false;
  }
  for (uint8_t i = 0; i < config::MAX_FISH; ++i) {
    if (!fishes_[i].active) {
      spawnFishAtSlot(i, id);
      state_dirty_ = true;
      return true;
    }
  }
  return false;
}

void AquariumSim::setBacklightLevel(uint8_t level, bool show_hud) {
  const uint8_t clamped = std::max(config::BACKLIGHT_MIN_LEVEL, level);
  backlight_norm_ = config::backlightPwmToNorm(clamped);
  if (backlight_level_ != clamped) {
    backlight_level_ = clamped;
    state_dirty_ = true;
  }
  if (show_hud) {
    brightness_hud_hold_ = config::BRIGHTNESS_HUD_HOLD_SEC;
    brightness_hud_alpha_ = 1.0f;
  }
}

uint8_t AquariumSim::adjustBacklightBySwipe(int16_t delta_y) {
  // Positive delta_y = swipe up (brighter), negative = swipe down (dimmer).
  // Perceptual gamma mapping gives ultra-fine dark-room control to eliminate IPS backlight bleed.
  backlight_norm_ = clampFloat(
      backlight_norm_ + static_cast<float>(delta_y) / config::BRIGHTNESS_SWIPE_SPAN_PX,
      0.0f, 1.0f);
  const uint8_t new_pwm = config::backlightNormToPwm(backlight_norm_);
  if (backlight_level_ != new_pwm) {
    backlight_level_ = new_pwm;
    state_dirty_ = true;
  }
  brightness_hud_hold_ = config::BRIGHTNESS_HUD_HOLD_SEC;
  brightness_hud_alpha_ = 1.0f;
  return backlight_level_;
}

AquariumSaveData AquariumSim::exportSaveData() const {
  AquariumSaveData data{};
  data.schema_version = config::SAVE_SCHEMA_VERSION;
  data.backlight_level = backlight_level_;
  data.active_tank_id = static_cast<uint8_t>(active_tank_id_);
  data.total_feeds = total_feeds_;
  data.pellets_eaten = pellets_eaten_;
  data.unlocked_species_mask = unlocked_species_mask_ | kStarterUnlockedMask;

  uint8_t count = 0;
  for (uint8_t i = 0; i < config::MAX_FISH; ++i) {
    if (fishes_[i].active) {
      data.active_species[count++] = static_cast<uint8_t>(fishes_[i].species);
    }
  }
  if (count == 0) {
    const TankThemeDef& theme = getTankThemeDef(active_tank_id_);
    data.active_species[0] = static_cast<uint8_t>(theme.species_a);
    count = 1;
  }
  data.active_fish_count = count;
  data.crc32 = computeSaveCrc32(data);
  return data;
}

// Simulation — Main deterministic tick
void AquariumSim::step(uint32_t dt_ms) {
  if (dt_ms == 0) {
    return;
  }
  const uint32_t clamped_ms = std::min(dt_ms, config::MAX_FRAME_DT_MS);
  const float dt = static_cast<float>(clamped_ms) * 0.001f;
  elapsed_sec_ += dt;

  // Fade away the left-edge brightness indicator bar cleanly back to 0 alpha after release.
  if (brightness_hud_hold_ > 0.0f) {
    brightness_hud_hold_ = std::max(0.0f, brightness_hud_hold_ - dt);
  } else if (brightness_hud_alpha_ > 0.0f) {
    brightness_hud_alpha_ =
        std::max(0.0f, brightness_hud_alpha_ - dt / config::BRIGHTNESS_HUD_FADE_SEC);
  }

  // Fade away the subtle top-center aquarium banner cleanly after switching biomes.
  if (tank_banner_hold_ > 0.0f) {
    tank_banner_hold_ = std::max(0.0f, tank_banner_hold_ - dt);
  } else if (tank_banner_alpha_ > 0.0f) {
    tank_banner_alpha_ =
        std::max(0.0f, tank_banner_alpha_ - dt / config::TANK_BANNER_FADE_SEC);
  }

  updateRipples(dt);
  updatePellets(dt);
  updateBubbles(dt);
  updateShells(dt);
  updateMotes(dt);
  updateFireflies(dt);
  updateVisitors(dt);
  updateCrawler(dt);
  updateSocialInteractions(dt);

  for (uint8_t i = 0; i < config::MAX_FISH; ++i) {
    if (fishes_[i].active) {
      updateFish(i, dt);
    }
  }
  updateBaby(dt);

  // Periodically let one of the couple fish naturally rise to kiss the water surface.
  next_surface_kiss_sec_ -= dt;
  if (next_surface_kiss_sec_ <= 0.0f) {
    next_surface_kiss_sec_ = rng_.rangeFloat(config::SURFACE_KISS_MIN_SEC,
                                             config::SURFACE_KISS_MAX_SEC);
    if (activePelletCount() == 0) {
      triggerSurfaceKiss(-1);
    }
  }

  const TankThemeDef& theme = getTankThemeDef(active_tank_id_);

  // Spawn gentle ambient bubbles from random swaying biome flora.
  next_ambient_bubble_sec_ -= dt;
  if (next_ambient_bubble_sec_ <= 0.0f) {
    const int32_t idx = rng_.rangeInt(0, config::MAX_SEAWEED - 1);
    const Seaweed& sw = seaweeds_[idx];
    const float bx = sw.base_x + rng_.rangeFloat(-5.0f, 5.0f);
    const float base_y = static_cast<float>(floorYAt(static_cast<int16_t>(bx)));
    const float by = base_y - sw.height * 0.62f;
    spawnBubble(bx, by, static_cast<uint8_t>(rng_.rangeInt(2, 3)));
    next_ambient_bubble_sec_ = rng_.rangeFloat(config::AMBIENT_BUBBLE_MIN_SEC,
                                               config::AMBIENT_BUBBLE_MAX_SEC);
  }

  // Biome-signature continuous micro-bubbles: glass CO2 diffuser (Iwagumi) or hydrothermal chimneys (Abyssal).
  next_diffuser_bubble_sec_ -= dt;
  if (next_diffuser_bubble_sec_ <= 0.0f) {
    if (active_tank_id_ == TankBiomeId::IwagumiNature) {
      next_diffuser_bubble_sec_ = rng_.rangeFloat(2.0f, 4.4f);
      const float dx = 24.0f + rng_.rangeFloat(-2.5f, 2.5f);
      const float dy = static_cast<float>(floorYAt(24) - 14);
      spawnBubble(dx, dy, 2);
    } else if (active_tank_id_ == TankBiomeId::AbyssalTrench) {
      next_diffuser_bubble_sec_ = rng_.rangeFloat(1.3f, 2.8f);
      const float vx = ((rng_.nextU32() & 1u) ? 104.0f : 374.0f) + rng_.rangeFloat(-3.0f, 3.0f);
      const float vy = static_cast<float>(floorYAt(static_cast<int16_t>(vx)) - 26);
      spawnBubble(vx, vy, 2);
    } else {
      next_diffuser_bubble_sec_ = rng_.rangeFloat(3.5f, 6.5f);
    }
  }

  // Occasional serene micro-vent bubble ribbon rising from biome-specific seabed crevices.
  next_vent_stream_sec_ -= dt;
  if (next_vent_stream_sec_ <= 0.0f) {
    next_vent_stream_sec_ = rng_.rangeFloat(14.0f, 24.0f);
    const float vx = theme.vent_x[rng_.rangeInt(0, 2)];
    const float base_y = static_cast<float>(floorYAt(static_cast<int16_t>(vx)));
    spawnBubble(vx, base_y - 5.0f, 2);
    spawnBubble(vx + rng_.rangeFloat(-3.0f, 3.0f), base_y - 16.0f, 3);
    spawnBubble(vx + rng_.rangeFloat(-4.0f, 4.0f), base_y - 28.0f, 2);
  }
}

void AquariumSim::updateMotes(float dt) {
  const float cur_vx = floor_current_ * 14.0f;
  for (auto& m : motes_) {
    m.phase += dt * 1.1f;
    if (m.phase > kTwoPi) {
      m.phase -= kTwoPi;
    }
    const float vx = cur_vx + ((m.bright != 0u) ? m.speed : -m.speed * 0.5f) * 0.35f;
    m.x += vx * dt;
    m.y += std::sin(m.phase) * 2.2f * dt;

    if (m.x < 4.0f) {
      m.x = static_cast<float>(config::TANK_WIDTH - 6);
    } else if (m.x > static_cast<float>(config::TANK_WIDTH - 4)) {
      m.x = 6.0f;
    }
    m.y = clampFloat(m.y, static_cast<float>(config::WATER_SURFACE_Y + 12),
                     static_cast<float>(config::SUBSTRATE_TOP_Y - 12));
  }
}

void AquariumSim::updateFireflies(float dt) {
  // Nocturnal coastal & sanctuary biomes welcome fireflies slightly more often,
  // while every environment receives organic random firefly drifts.
  const bool nocturnal_world =
      (active_tank_id_ == TankBiomeId::MidnightPier ||
       active_tank_id_ == TankBiomeId::ToriiShrine ||
       active_tank_id_ == TankBiomeId::SunkenRuins ||
       active_tank_id_ == TankBiomeId::CoastalCliffs ||
       active_tank_id_ == TankBiomeId::ZenKoiPond ||
       active_tank_id_ == TankBiomeId::BambooSanctuary);
  const float cadence_mult = nocturnal_world ? 0.72f : 1.0f;

  next_firefly_wave_sec_ -= dt;
  if (next_firefly_wave_sec_ <= 0.0f) {
    next_firefly_wave_sec_ =
        rng_.rangeFloat(config::FIREFLY_WAVE_MIN_SEC, config::FIREFLY_WAVE_MAX_SEC) * cadence_mult;
    triggerFireflies(static_cast<uint8_t>(rng_.rangeInt(3, config::MAX_FIREFLIES)));
  }

  next_stray_firefly_sec_ -= dt;
  if (next_stray_firefly_sec_ <= 0.0f) {
    next_stray_firefly_sec_ =
        rng_.rangeFloat(config::FIREFLY_STRAY_MIN_SEC, config::FIREFLY_STRAY_MAX_SEC) * cadence_mult;
    if (activeFireflyCount() < 3) {
      spawnFirefly();
    }
  }

  for (auto& ff : fireflies_) {
    if (!ff.active) {
      continue;
    }
    ff.age += dt;
    if (ff.age >= ff.lifetime) {
      ff.active = false;
      continue;
    }
    ff.blink_phase += dt * ff.blink_speed;
    if (ff.blink_phase > kTwoPi) {
      ff.blink_phase -= kTwoPi;
    }

    // Gentle organic floating curve with slight breeze wander
    const float sway_x = std::sin(ff.blink_phase * 0.75f + ff.age * 0.45f) * 3.2f;
    const float sway_y = std::cos(ff.blink_phase * 0.65f + ff.age * 0.55f) * 2.8f;
    ff.x += (ff.vx + sway_x + floor_current_ * 2.5f) * dt;
    ff.y += (ff.vy + sway_y) * dt;

    if (ff.x < 10.0f) {
      ff.x = 10.0f;
      ff.vx = std::fabs(ff.vx);
    } else if (ff.x > static_cast<float>(config::TANK_WIDTH - 10)) {
      ff.x = static_cast<float>(config::TANK_WIDTH - 10);
      ff.vx = -std::fabs(ff.vx);
    }
    if (ff.y < 6.0f) {
      ff.y = 6.0f;
      ff.vy = std::fabs(ff.vy);
    } else if (ff.y > static_cast<float>(config::SUBSTRATE_TOP_Y - 26)) {
      ff.y = static_cast<float>(config::SUBSTRATE_TOP_Y - 26);
      ff.vy = -std::fabs(ff.vy);
    }
  }
}

void AquariumSim::updateSocialInteractions(float dt) {
  if (greet_cooldown_sec_ > 0.0f) {
    greet_cooldown_sec_ = std::max(0.0f, greet_cooldown_sec_ - dt);
  }

  // Genuine warm recognition shimmer + single crisp bubble when independent paths cross closely.
  if (greet_cooldown_sec_ <= 0.0f && fishes_[0].active && fishes_[1].active) {
    const float dx = fishes_[0].x - fishes_[1].x;
    const float dy = fishes_[0].y - fishes_[1].y;
    if (dx * dx + dy * dy < 68.0f * 68.0f) {
      fishes_[0].glow_boost = std::max(fishes_[0].glow_boost, 0.50f);
      fishes_[1].glow_boost = std::max(fishes_[1].glow_boost, 0.50f);
      const float mx = (fishes_[0].x + fishes_[1].x) * 0.5f;
      const float my = (fishes_[0].y + fishes_[1].y) * 0.5f;
      spawnBubble(mx, my - 5.0f, 2);
      greet_cooldown_sec_ = rng_.rangeFloat(10.0f, 18.0f);

      // When the baby timer is nearly ready, a natural reunion pass hatches their child.
      if (!baby_.active && next_baby_sec_ <= 12.0f) {
        triggerBaby();
      }
    }
  }

  // Natural bonded-pair cadence: independent exploration most of the time, punctuated every
  // 18-36s by either a French-Angelfish reunion carousel or a relaxed parallel glide.
  next_social_sec_ -= dt;
  if (next_social_sec_ <= 0.0f) {
    next_social_sec_ = rng_.rangeFloat(config::SOCIAL_COOLDOWN_MIN_SEC,
                                       config::SOCIAL_COOLDOWN_MAX_SEC);
    if (fishes_[0].active && fishes_[1].active &&
        (fishes_[0].state == FishState::Cruise || fishes_[0].state == FishState::Pause) &&
        (fishes_[1].state == FishState::Cruise || fishes_[1].state == FishState::Pause)) {
      if (rng_.nextUnit() < 0.50f) {
        triggerCarousel();
      } else {
        const uint8_t follower = (rng_.nextU32() & 1u) ? 1u : 0u;
        const uint8_t leader = follower ^ 1u;
        fishes_[follower].state = FishState::SocialFollow;
        fishes_[follower].companion_idx = static_cast<int8_t>(leader);
        fishes_[follower].state_timer = rng_.rangeFloat(4.0f, 6.5f);
      }
    }
  }
}

void AquariumSim::updateBaby(float dt) {
  if (!baby_.active) {
    next_baby_sec_ -= dt;
    if (next_baby_sec_ <= 0.0f) {
      if (!triggerBaby()) {
        next_baby_sec_ = 4.0f;
      }
    }
    return;
  }

  baby_.age_sec += dt;
  if (baby_.glow_boost > 0.0f) {
    baby_.glow_boost = std::max(0.0f, baby_.glow_boost - dt * 1.3f);
  }

  // Smooth natural growth from crisp tiny hatchling (0.36) to strong young swimmer (0.78).
  const float growth_t = clampFloat(baby_.age_sec / config::BABY_DEPART_AGE_SEC, 0.0f, 1.0f);
  baby_.scale = 0.36f + growth_t * 0.42f;

  // Natural Slow / Average / Fast pace rhythm for the child as well.
  baby_.pace_timer -= dt;
  if (baby_.pace_timer <= 0.0f) {
    pickNextSwimPace(baby_.pace, baby_.pace_timer);
  }
  baby_.pace_mult += (paceTargetMultiplier(baby_.pace) - baby_.pace_mult) *
                     clampFloat(dt * 1.9f, 0.0f, 1.0f);

  // Stage transitions: Hatchling -> Juvenile -> Departing.
  if (baby_.stage != BabyStage::Departing && baby_.age_sec >= config::BABY_DEPART_AGE_SEC) {
    baby_.stage = BabyStage::Departing;
    baby_.depart_dir = (baby_.x >= config::TANK_WIDTH * 0.5f) ? 1 : -1;
    baby_.glow_boost = 0.85f;
    spawnBubble(baby_.x, baby_.y - 5.0f, 3);
    spawnBubble(baby_.x - static_cast<float>(baby_.depart_dir) * 8.0f, baby_.y - 9.0f, 2);
  } else if (baby_.stage == BabyStage::Hatchling &&
             baby_.age_sec >= config::BABY_HATCHLING_END_SEC) {
    baby_.stage = BabyStage::Juvenile;
    baby_.target_x = rng_.rangeFloat(config::FISH_MARGIN_X,
                                     static_cast<float>(config::TANK_WIDTH) - config::FISH_MARGIN_X);
    baby_.target_y = rng_.rangeFloat(config::FISH_MIN_Y + 12.0f, config::FISH_MAX_Y - 22.0f);
  }

  float desired_vx = baby_.vx;
  float desired_vy = baby_.vy;
  float steer_rate = 3.0f;

  if (baby_.stage == BabyStage::Departing) {
    // Grown child serenely glides out past the glass into the open ocean.
    const float exit_y = 110.0f + std::sin(elapsed_sec_ * 1.3f) * 18.0f;
    desired_vx = static_cast<float>(baby_.depart_dir) * 40.0f;
    desired_vy = clampFloat((exit_y - baby_.y) * 0.9f, -22.0f, 22.0f);
    steer_rate = 2.6f;
  } else if (baby_.stage == BabyStage::Hatchling && fishes_[0].active && fishes_[1].active) {
    // Tiny newborn stays playfully nestled near the affectionate parents.
    const float mid_x = (fishes_[0].x + fishes_[1].x) * 0.5f + std::sin(elapsed_sec_ * 0.9f) * 26.0f;
    const float mid_y = clampFloat((fishes_[0].y + fishes_[1].y) * 0.5f +
                                       std::cos(elapsed_sec_ * 1.2f) * 18.0f,
                                   config::FISH_MIN_Y + 8.0f, config::FISH_MAX_Y - 14.0f);
    const float dx = mid_x - baby_.x;
    const float dy = mid_y - baby_.y;
    const float dist = std::sqrt(dx * dx + dy * dy);
    if (dist > 6.0f) {
      const float speed = std::min(48.0f * baby_.pace_mult, dist * 1.25f + 10.0f);
      desired_vx = (dx / dist) * speed;
      desired_vy = (dy / dist) * speed;
    } else {
      desired_vx = (fishes_[0].vx + fishes_[1].vx) * 0.45f;
      desired_vy = std::sin(elapsed_sec_ * 2.2f) * 6.0f;
    }
    steer_rate = 3.2f;
  } else {
    // Juvenile explores curiously, chases falling pellets to grow faster, and visits parents.
    const int8_t pellet_idx = findBestPelletFor(baby_.x, baby_.y, 0.75f);
    if (pellet_idx >= 0) {
      Pellet& p = pellets_[pellet_idx];
      const float dx = p.x - baby_.x;
      const float dy = p.y - baby_.y;
      const float dist = std::sqrt(dx * dx + dy * dy);
      if (dist <= config::FISH_EAT_RADIUS * 0.9f) {
        p.active = false;
        ++pellets_eaten_;
        state_dirty_ = true;
        baby_.age_sec += config::BABY_FOOD_GROWTH_SEC;
        baby_.glow_boost = 1.0f;
        spawnBubble(baby_.x, baby_.y - 4.0f, 3);
      } else if (dist > 0.01f) {
        const float speed = 74.0f;
        desired_vx = (dx / dist) * speed;
        desired_vy = (dy / dist) * speed;
        steer_rate = 4.6f;
      }
    } else {
      const float dx = baby_.target_x - baby_.x;
      const float dy = baby_.target_y - baby_.y;
      const float dist = std::sqrt(dx * dx + dy * dy);
      if (dist < 20.0f) {
        if (fishes_[0].active && fishes_[1].active && rng_.nextUnit() < 0.48f) {
          baby_.target_x = clampFloat((fishes_[0].x + fishes_[1].x) * 0.5f +
                                          rng_.rangeFloat(-50.0f, 50.0f),
                                      config::FISH_MARGIN_X,
                                      static_cast<float>(config::TANK_WIDTH) - config::FISH_MARGIN_X);
          baby_.target_y = clampFloat((fishes_[0].y + fishes_[1].y) * 0.5f +
                                          rng_.rangeFloat(-30.0f, 30.0f),
                                      config::FISH_MIN_Y + 8.0f, config::FISH_MAX_Y - 14.0f);
        } else {
          baby_.target_x = rng_.rangeFloat(
              config::FISH_MARGIN_X,
              static_cast<float>(config::TANK_WIDTH) - config::FISH_MARGIN_X);
          baby_.target_y = rng_.rangeFloat(config::FISH_MIN_Y + 10.0f, config::FISH_MAX_Y - 18.0f);
        }
      } else {
        const float speed = 34.0f * baby_.pace_mult;
        desired_vx = (dx / dist) * speed;
        desired_vy = (dy / dist) * speed + std::sin(elapsed_sec_ * 2.0f + baby_.swim_phase) * 5.0f;
        steer_rate = 2.8f;
      }
    }
  }

  const float blend = clampFloat(steer_rate * dt, 0.0f, 1.0f);
  baby_.vx += (desired_vx - baby_.vx) * blend;
  baby_.vy += (desired_vy - baby_.vy) * blend;
  baby_.x += baby_.vx * dt;
  baby_.y += baby_.vy * dt;

  if (baby_.stage != BabyStage::Departing) {
    const float min_x = config::FISH_MARGIN_X * 0.7f;
    const float max_x = static_cast<float>(config::TANK_WIDTH) - min_x;
    baby_.x = clampFloat(baby_.x, min_x, max_x);
    baby_.y = clampFloat(baby_.y, config::FISH_MIN_Y, config::FISH_MAX_Y);
  } else {
    baby_.y = clampFloat(baby_.y, config::FISH_MIN_Y, config::FISH_MAX_Y);
    if (baby_.x < -52.0f || baby_.x > static_cast<float>(config::TANK_WIDTH + 52)) {
      baby_.active = false;
      baby_.stage = BabyStage::None;
      next_baby_sec_ = rng_.rangeFloat(config::BABY_COOLDOWN_MIN_SEC,
                                       config::BABY_COOLDOWN_MAX_SEC);
      return;
    }
  }

  if (baby_.vx > 3.0f) {
    baby_.facing = 1;
  } else if (baby_.vx < -3.0f) {
    baby_.facing = -1;
  }

  const float horiz = std::max(14.0f, std::fabs(baby_.vx));
  const float target_pitch = clampFloat(std::atan2(baby_.vy, horiz), -0.45f, 0.45f);
  baby_.pitch += (target_pitch - baby_.pitch) * clampFloat(6.0f * dt, 0.0f, 1.0f);

  const float speed_mag = std::sqrt(baby_.vx * baby_.vx + baby_.vy * baby_.vy);
  baby_.swim_phase += dt * (5.8f + speed_mag * 0.16f);
  if (baby_.swim_phase > kTwoPi) {
    baby_.swim_phase -= kTwoPi;
  }
}

void AquariumSim::updateShells(float dt) {
  // Shift gentle floor tide very gradually between calm lulls, soft drift, and rising tide surges.
  next_current_sec_ -= dt;
  if (next_current_sec_ <= 0.0f) {
    next_current_sec_ = rng_.rangeFloat(config::CURRENT_CHANGE_MIN_SEC + 6.0f,
                                        config::CURRENT_CHANGE_MAX_SEC + 12.0f);
    const float roll = rng_.nextUnit();
    const float dir = (rng_.nextU32() & 1u) ? 1.0f : -1.0f;
    if (roll < 0.28f) {
      target_current_ = dir * rng_.rangeFloat(0.68f, 0.96f);  // Gradual rising tide
    } else if (roll < 0.70f) {
      target_current_ = dir * rng_.rangeFloat(0.20f, 0.48f);  // Gentle underwater drift
    } else {
      target_current_ = rng_.rangeFloat(-0.10f, 0.10f);       // Tranquil calm bed
    }
  }

  // Slow organic tide ramp (~15-20s transition so nothing jerks suddenly).
  floor_current_ += (target_current_ - floor_current_) * clampFloat(dt * 0.18f, 0.0f, 1.0f);

  for (auto& s : shells_) {
    if (!s.active) {
      continue;
    }
    s.age += dt;
    if (s.age >= s.max_age) {
      s.active = false;
      continue;
    }

    // Softly uncover from sand (6s) and gradually bury/fade out (8s) before disappearing.
    const float fade_in = clampFloat(s.age / 6.0f, 0.0f, 1.0f);
    const float fade_out = clampFloat((s.max_age - s.age) / 8.0f, 0.0f, 1.0f);
    s.life = std::min(fade_in, fade_out);

    // Weighty sand static friction: shells stay settled during light drift and only creep
    // gradually (~2-4.5 px/sec) once a rising tide exceeds threshold.
    const float abs_cur = std::fabs(floor_current_);
    if (abs_cur > 0.52f) {
      const float excess = abs_cur - 0.52f;
      const float dir_sign = (floor_current_ >= 0.0f) ? 1.0f : -1.0f;
      const float size_factor = 4.8f + static_cast<float>(10 - std::min<uint8_t>(s.size, 9)) * 1.2f;
      const float push_vx = dir_sign * excess * size_factor;
      s.vx += (push_vx - s.vx) * clampFloat(dt * 0.45f, 0.0f, 1.0f);
    } else {
      s.vx *= std::max(0.0f, 1.0f - dt * 1.6f);
    }

    s.x += s.vx * dt;
    const float contour_y = static_cast<float>(floorYAt(static_cast<int16_t>(s.x))) + 5.0f;
    s.y += (contour_y - s.y) * clampFloat(dt * 1.5f, 0.0f, 1.0f);
    if (std::fabs(s.vx) > 0.35f) {
      s.tilt = clampFloat(s.tilt + s.vx * dt * 0.018f, -0.32f, 0.32f);
    } else {
      s.tilt *= std::max(0.0f, 1.0f - dt * 0.35f);
    }

    // Gradually drifted off the floor edge by sustained tide.
    if (s.x < -16.0f || s.x > static_cast<float>(config::TANK_WIDTH + 16)) {
      s.active = false;
    }
  }

  // Periodically uncover or slowly drift in a fresh shell so the bed evolves subtly over minutes.
  next_shell_sec_ -= dt;
  if (next_shell_sec_ <= 0.0f) {
    next_shell_sec_ = rng_.rangeFloat(config::SHELL_RESPAWN_MIN_SEC + 6.0f,
                                      config::SHELL_RESPAWN_MAX_SEC + 12.0f);
    const uint8_t count = activeShellCount();
    if (count < 2 || (count < config::MAX_SHELLS - 1 && rng_.nextUnit() < 0.60f)) {
      spawnShell(std::fabs(floor_current_) > 0.55f);
    }
  }
}

void AquariumSim::updateVisitors(float dt) {
  bool any_active = false;
  for (auto& v : visitors_) {
    if (!v.active) {
      continue;
    }
    v.phase += dt * ((v.kind == VisitorKind::Minnow) ? 7.0f : 2.6f);
    if (v.phase > kTwoPi) {
      v.phase -= kTwoPi;
    }

    if (v.kind == VisitorKind::MoonJelly) {
      // Gentle rhythmic jellyfish pulse thrust.
      const float pulse = 0.72f + 0.45f * std::max(0.0f, std::sin(v.phase));
      v.x += v.vx * pulse * dt;
      v.base_y = clampFloat(v.base_y + v.vy * dt, 58.0f, 225.0f);
      v.y = v.base_y + std::sin(v.phase) * v.bob_amp;
    } else {
      v.x += v.vx * dt;
      v.y = v.base_y + std::sin(v.phase * 0.6f) * v.bob_amp;
    }

    if (v.x < -78.0f || v.x > static_cast<float>(config::TANK_WIDTH + 78)) {
      v.active = false;
    } else {
      any_active = true;
    }
  }

  if (!any_active) {
    next_visitor_sec_ -= dt;
    if (next_visitor_sec_ <= 0.0f) {
      triggerVisitor(-1);
      next_visitor_sec_ = rng_.rangeFloat(config::VISITOR_COOLDOWN_MIN_SEC,
                                          config::VISITOR_COOLDOWN_MAX_SEC);
    }
  }
}

void AquariumSim::updateCrawler(float dt) {
  if (!crawler_.active) {
    next_crawler_sec_ -= dt;
    if (next_crawler_sec_ <= 0.0f) {
      triggerCrawler(-1);
      next_crawler_sec_ = rng_.rangeFloat(config::CRAWLER_COOLDOWN_MIN_SEC,
                                          config::CRAWLER_COOLDOWN_MAX_SEC);
    }
    return;
  }

  crawler_.y = static_cast<float>(floorYAt(static_cast<int16_t>(crawler_.x)) - 5);

  if (crawler_.boost_timer > 0.0f) {
    crawler_.boost_timer = std::max(0.0f, crawler_.boost_timer - dt);
  }

  // Look for a nearby fallen or low-sinking food pellet to happily scavenge.
  int8_t food_idx = -1;
  float best_dx = 96.0f;
  for (uint8_t i = 0; i < config::MAX_PELLETS; ++i) {
    const Pellet& p = pellets_[i];
    if (!p.active || p.y < static_cast<float>(config::SUBSTRATE_TOP_Y - 34)) {
      continue;
    }
    const float adx = std::fabs(p.x - crawler_.x);
    if (adx < best_dx) {
      best_dx = adx;
      food_idx = static_cast<int8_t>(i);
    }
  }

  if (food_idx >= 0) {
    Pellet& p = pellets_[food_idx];
    const float dx = p.x - crawler_.x;
    const float dy = p.y - crawler_.y;
    if (dx * dx + dy * dy <= config::CRAWLER_EAT_RADIUS * config::CRAWLER_EAT_RADIUS) {
      p.active = false;
      ++pellets_eaten_;
      state_dirty_ = true;
      crawler_.pause_timer = 0.8f;
      spawnBubble(crawler_.x, crawler_.y - 8.0f, 3);
    } else {
      crawler_.dir = (dx >= 0.0f) ? 1 : -1;
      crawler_.pause_timer = 0.0f;
      const float speed = 32.0f;
      crawler_.x += static_cast<float>(crawler_.dir) * speed * dt;
      crawler_.phase += dt * 11.0f;
    }
  } else if (crawler_.pause_timer > 0.0f) {
    crawler_.pause_timer -= dt;
    crawler_.phase += dt * 3.5f;  // Idle claw/antenna wiggle while resting
  } else {
    const float base_speed = (crawler_.kind == CrawlerKind::Crab) ? 18.0f : 22.0f;
    const float speed = (crawler_.boost_timer > 0.0f) ? (base_speed * 2.2f) : base_speed;
    crawler_.x += static_cast<float>(crawler_.dir) * speed * dt;
    crawler_.phase += dt * ((crawler_.boost_timer > 0.0f) ? 14.0f : 8.5f);

    // Occasional brief foraging pause on the pebble floor.
    if (crawler_.x > 40.0f && crawler_.x < static_cast<float>(config::TANK_WIDTH - 40) &&
        rng_.nextUnit() < 0.004f) {
      crawler_.pause_timer = rng_.rangeFloat(1.1f, 2.4f);
    }
  }

  if (crawler_.phase > kTwoPi) {
    crawler_.phase -= kTwoPi;
  }

  if (crawler_.x < -34.0f || crawler_.x > static_cast<float>(config::TANK_WIDTH + 34)) {
    crawler_.active = false;
  }
}

void AquariumSim::pickNextSwimPace(SwimPace& pace, float& pace_timer) {
  const float roll = rng_.nextUnit();
  if (roll < 0.40f) {
    pace = SwimPace::Slow;
    pace_timer = rng_.rangeFloat(3.5f, 7.5f);
  } else if (roll < 0.85f) {
    pace = SwimPace::Average;
    pace_timer = rng_.rangeFloat(3.0f, 6.5f);
  } else {
    pace = SwimPace::Fast;
    pace_timer = rng_.rangeFloat(1.4f, 2.8f);
  }
}

float AquariumSim::paceTargetMultiplier(SwimPace pace) {
  switch (pace) {
    case SwimPace::Slow:
      return config::PACE_SLOW_FACTOR;
    case SwimPace::Fast:
      return config::PACE_FAST_FACTOR;
    case SwimPace::Average:
    default:
      return config::PACE_AVG_FACTOR;
  }
}

void AquariumSim::pickCruiseTarget(uint8_t idx) {
  Fish& fish = fishes_[idx];
  const SpeciesDef& def = getSpeciesDef(fish.species);
  const float min_x = config::FISH_MARGIN_X;
  const float max_x = static_cast<float>(config::TANK_WIDTH) - config::FISH_MARGIN_X;

  // Natural bonded-pair independence: fish spend ~78% of their time exploring landmarks and open
  // water on their own, only occasionally drifting back toward a distant partner (~22% when >175 px apart).
  if (idx < 2 && fishes_[idx ^ 1u].active) {
    const Fish& mate = fishes_[idx ^ 1u];
    const float mdx = mate.x - fish.x;
    const float mdy = mate.y - fish.y;
    const float mate_dist_sq = mdx * mdx + mdy * mdy;
    if (mate_dist_sq > 175.0f * 175.0f && rng_.nextUnit() < 0.22f) {
      fish.target_x = clampFloat(mate.x + rng_.rangeFloat(-110.0f, 110.0f), min_x, max_x);
      fish.target_y = clampFloat(mate.y + rng_.rangeFloat(-48.0f, 48.0f),
                                 def.min_depth_y, def.max_depth_y);
      fish.state_timer = rng_.rangeFloat(3.8f, 7.2f);
      return;
    }
  }

  // ~30% chance to curiously inspect one of the active biome's authentic habitat landmarks!
  if (rng_.nextUnit() < 0.30f) {
    const TankThemeDef& theme = getTankThemeDef(active_tank_id_);
    const int32_t spot = rng_.rangeInt(0, 3);
    fish.target_x = clampFloat(theme.landmark_x[spot] + rng_.rangeFloat(-28.0f, 28.0f), min_x, max_x);
    fish.target_y = clampFloat(theme.landmark_y[spot] + rng_.rangeFloat(-18.0f, 18.0f),
                               def.min_depth_y, def.max_depth_y);
    fish.state_timer = rng_.rangeFloat(3.6f, 7.5f);
    return;
  }

  // Otherwise glide organically across the full 480 px glass with independent paths.
  const bool go_right = (fish.x < config::TANK_WIDTH * 0.34f)
                            ? true
                            : (fish.x > config::TANK_WIDTH * 0.66f)
                                  ? false
                                  : ((rng_.nextU32() & 1u) != 0u);

  if (go_right) {
    fish.target_x = rng_.rangeFloat(std::min(max_x, fish.x + 90.0f), max_x);
  } else {
    fish.target_x = rng_.rangeFloat(min_x, std::max(min_x, fish.x - 90.0f));
  }
  fish.target_y = rng_.rangeFloat(def.min_depth_y, def.max_depth_y);
  fish.state_timer = rng_.rangeFloat(4.0f, 8.5f);
}

int8_t AquariumSim::findBestPelletFor(float x, float y, float hunger) const {
  if (hunger < config::FISH_MIN_HUNGER_TO_CHASE) {
    return -1;
  }

  int8_t best_idx = -1;
  float best_score = config::FISH_FEED_DETECT_RADIUS * config::FISH_FEED_DETECT_RADIUS;

  for (uint8_t i = 0; i < config::MAX_PELLETS; ++i) {
    const Pellet& p = pellets_[i];
    if (!p.active) {
      continue;
    }
    const float dx = p.x - x;
    const float dy = p.y - y;
    float score = dx * dx + dy * dy;
    // Slight preference for mid-water falling pellets over settled floor pellets.
    if (p.on_floor) {
      score *= 1.35f;
    }
    if (score < best_score) {
      best_score = score;
      best_idx = static_cast<int8_t>(i);
    }
  }
  return best_idx;
}

void AquariumSim::updateFish(uint8_t idx, float dt) {
  Fish& fish = fishes_[idx];
  const SpeciesDef& def = getSpeciesDef(fish.species);

  fish.hunger = clampFloat(fish.hunger + config::FISH_HUNGER_GROW_PER_SEC * dt, 0.0f, 1.0f);
  if (fish.glow_boost > 0.0f) {
    fish.glow_boost = std::max(0.0f, fish.glow_boost - dt * 1.4f);
  }

  // Organic swimming rhythm: smoothly ease between Slow, Average, and brief Fast bursts.
  fish.pace_timer -= dt;
  if (fish.pace_timer <= 0.0f) {
    pickNextSwimPace(fish.pace, fish.pace_timer);
  }
  fish.pace_mult += (paceTargetMultiplier(fish.pace) - fish.pace_mult) *
                    clampFloat(dt * 1.8f, 0.0f, 1.0f);

  // Organic couple mouth bubbles: fish naturally exhale tiny crisp bubbles while swimming.
  fish.bubble_timer -= dt;
  if (fish.bubble_timer <= 0.0f) {
    fish.bubble_timer = rng_.rangeFloat(config::FISH_BUBBLE_MIN_SEC, config::FISH_BUBBLE_MAX_SEC);
    const float mx = fish.x + static_cast<float>(fish.facing) * (def.body_length_px * 0.46f);
    spawnBubble(mx, fish.y - 2.0f, 2);
    if (rng_.nextUnit() < 0.30f) {
      spawnBubble(mx + rng_.rangeFloat(-3.0f, 3.0f), fish.y - 7.0f, 2);
    }
  }

  // Decide whether to pursue falling food unless currently startled.
  if (fish.state != FishState::Startled) {
    const int8_t best_pellet = findBestPelletFor(fish.x, fish.y, fish.hunger);
    if (best_pellet >= 0) {
      fish.state = FishState::SeekFood;
      fish.target_pellet = best_pellet;
      fish.companion_idx = -1;
    } else if (fish.state == FishState::SeekFood) {
      fish.state = FishState::Cruise;
      fish.target_pellet = -1;
      pickCruiseTarget(idx);
    }
  }

  float desired_vx = fish.vx;
  float desired_vy = fish.vy;
  float steer_rate = 2.6f;

  if (fish.state == FishState::Startled) {
    fish.state_timer -= dt;
    desired_vx = fish.vx * 0.92f;
    desired_vy = fish.vy * 0.90f;
    steer_rate = 3.5f;
    if (fish.state_timer <= 0.0f) {
      fish.state = FishState::Cruise;
      pickCruiseTarget(idx);
    }
  } else if (fish.state == FishState::SurfaceKiss) {
    // Rise naturally up to the water surface like a true fish, kiss the crest, ripple & exhale bubbles.
    fish.state_timer -= dt;
    const float dx = fish.target_x - fish.x;
    const float dy = config::FISH_SURFACE_Y - fish.y;
    const float dist = std::sqrt(dx * dx + dy * dy);

    if (fish.y <= config::FISH_SURFACE_Y + 4.5f) {
      const float mouth_x = clampFloat(
          fish.x + static_cast<float>(fish.facing) * (def.body_length_px * 0.48f),
          18.0f, static_cast<float>(config::TANK_WIDTH - 18));
      spawnRipple(mouth_x, static_cast<float>(config::WATER_SURFACE_Y + 2), 25.0f, 0.68f, false);
      spawnBubble(mouth_x, static_cast<float>(config::WATER_SURFACE_Y + 8), 3);
      spawnBubble(mouth_x - static_cast<float>(fish.facing) * 6.0f,
                  static_cast<float>(config::WATER_SURFACE_Y + 13), 2);
      spawnBubble(mouth_x + rng_.rangeFloat(-5.0f, 5.0f),
                  static_cast<float>(config::WATER_SURFACE_Y + 16), 2);
      fish.glow_boost = std::max(fish.glow_boost, 0.55f);
      fish.vy = rng_.rangeFloat(20.0f, 30.0f);
      fish.state = FishState::Cruise;
      pickCruiseTarget(idx);
    } else if (fish.state_timer <= 0.0f) {
      fish.state = FishState::Cruise;
      pickCruiseTarget(idx);
    } else if (dist > 0.01f) {
      const float speed = def.cruise_speed * 1.18f;
      desired_vx = (dx / dist) * speed;
      desired_vy = (dy / dist) * speed;
      steer_rate = 3.2f;
    }
  } else if (fish.state == FishState::Carouseling) {
    // Graceful French-Angelfish-style reunion orbit: both fish circle smoothly on opposite sides
    // of a 38x18 px oval, then separate organically into independent exploration.
    fish.state_timer -= dt;
    fish.carousel_angle += dt * 1.45f;
    if (fish.carousel_angle > kTwoPi) {
      fish.carousel_angle -= kTwoPi;
    }

    if (fish.state_timer <= 0.0f) {
      spawnBubble(fish.x, fish.y - 4.0f, 2);
      fish.state = FishState::Cruise;
      fish.companion_idx = -1;
      // Separate gracefully toward opposite halves of the tank so independence feels authentic.
      const float min_x = config::FISH_MARGIN_X;
      const float max_x = static_cast<float>(config::TANK_WIDTH) - config::FISH_MARGIN_X;
      if (idx == 0) {
        fish.target_x = rng_.rangeFloat(min_x, config::TANK_WIDTH * 0.42f);
      } else {
        fish.target_x = rng_.rangeFloat(config::TANK_WIDTH * 0.58f, max_x);
      }
      fish.target_y = rng_.rangeFloat(def.min_depth_y, def.max_depth_y);
      fish.state_timer = rng_.rangeFloat(4.5f, 8.5f);
    } else {
      const float goal_x = fish.target_x + std::cos(fish.carousel_angle) * 38.0f;
      const float goal_y = clampFloat(fish.target_y + std::sin(fish.carousel_angle) * 18.0f,
                                      config::FISH_MIN_Y + 6.0f, config::FISH_MAX_Y - 10.0f);
      const float dx = goal_x - fish.x;
      const float dy = goal_y - fish.y;
      const float dist = std::sqrt(dx * dx + dy * dy);
      if (dist > 0.5f) {
        const float speed = std::min(def.cruise_speed * 1.45f, dist * 2.2f + 16.0f);
        desired_vx = (dx / dist) * speed;
        desired_vy = (dy / dist) * speed;
      }
      steer_rate = 3.8f;
    }
  } else if (fish.state == FishState::SeekFood && fish.target_pellet >= 0 &&
             pellets_[fish.target_pellet].active) {
    Pellet& p = pellets_[fish.target_pellet];
    const float dx = p.x - fish.x;
    const float dy = p.y - fish.y;
    const float dist = std::sqrt(dx * dx + dy * dy);

    if (dist <= config::FISH_EAT_RADIUS) {
      // Consume pellet, release happy bubble, and shimmer briefly.
      p.active = false;
      fish.target_pellet = -1;
      fish.hunger = std::max(0.0f, fish.hunger - config::FISH_EAT_SATIETY_GAIN);
      fish.glow_boost = 1.0f;
      ++pellets_eaten_;
      state_dirty_ = true;
      spawnBubble(fish.x + static_cast<float>(fish.facing) * (def.body_length_px * 0.4f),
                  fish.y - 3.0f, 3);
      fish.state = FishState::Cruise;
      pickCruiseTarget(idx);
    } else if (dist > 0.01f) {
      const float speed = def.chase_speed * fish.speed_factor * (0.85f + 0.25f * fish.hunger);
      desired_vx = (dx / dist) * speed;
      desired_vy = (dy / dist) * speed;
      steer_rate = 5.0f;
    }
  } else if (fish.state == FishState::SocialFollow && fish.companion_idx >= 0 &&
             fish.companion_idx < config::MAX_FISH && fishes_[fish.companion_idx].active) {
    fish.state_timer -= dt;
    const Fish& mate = fishes_[fish.companion_idx];
    // Respectful side-by-side parallel glide with comfortable breathing room.
    const float offset_x = -static_cast<float>(mate.facing) * 42.0f;
    const float offset_y = (idx == 0) ? -18.0f : 18.0f;
    const float dx = (mate.x + offset_x) - fish.x;
    const float dy = clampFloat(mate.y + offset_y, config::FISH_SURFACE_Y + 12.0f, config::FISH_MAX_Y) - fish.y;
    const float dist = std::sqrt(dx * dx + dy * dy);
    if (fish.state_timer <= 0.0f) {
      fish.state = FishState::Cruise;
      fish.companion_idx = -1;
      pickCruiseTarget(idx);
    } else if (dist > 10.0f) {
      const float pace_boost = std::max(0.90f, fish.pace_mult);
      const float speed = std::min(def.cruise_speed * 1.32f * pace_boost, dist * 1.05f + 6.0f);
      desired_vx = (dx / dist) * speed;
      desired_vy = (dy / dist) * speed;
      steer_rate = 2.9f;
    } else {
      desired_vx = mate.vx;
      desired_vy = mate.vy;
      steer_rate = 2.7f;
    }
  } else if (fish.state == FishState::Pause) {
    fish.state_timer -= dt;
    desired_vx = static_cast<float>(fish.facing) * 3.5f;
    desired_vy = std::sin(elapsed_sec_ * 2.0f + fish.swim_phase) * 5.0f;
    steer_rate = 2.2f;
    if (fish.state_timer <= 0.0f) {
      fish.state = FishState::Cruise;
      pickCruiseTarget(idx);
    }
  } else {
    // Relaxed Cruise state with natural Slow / Average / Fast pacing
    fish.state_timer -= dt;
    const float dx = fish.target_x - fish.x;
    const float dy = fish.target_y - fish.y;
    const float dist = std::sqrt(dx * dx + dy * dy);

    if (dist < 18.0f || fish.state_timer <= 0.0f) {
      // Occasionally hover peacefully beside a stone, driftwood, or open water before meandering on.
      if (rng_.nextUnit() < 0.30f) {
        fish.state = FishState::Pause;
        fish.state_timer = rng_.rangeFloat(1.6f, 3.6f);
      } else {
        pickCruiseTarget(idx);
      }
    } else {
      const float speed = def.cruise_speed * fish.speed_factor * fish.pace_mult;
      desired_vx = (dx / dist) * speed;
      desired_vy = (dy / dist) * speed + std::sin(elapsed_sec_ * 1.7f + fish.swim_phase) * 4.0f;
      steer_rate = (fish.pace == SwimPace::Fast) ? 3.4f : 2.3f;
    }
  }

  // Gentle personal-space cushion prevents resident fish from stacking or clipping awkwardly.
  if (fish.state != FishState::SeekFood && fish.state != FishState::Carouseling) {
    const float sep_r_sq = config::FISH_PERSONAL_SPACE_PX * config::FISH_PERSONAL_SPACE_PX;
    for (uint8_t other = 0; other < config::MAX_FISH; ++other) {
      if (other == idx || !fishes_[other].active) {
        continue;
      }
      const float sdx = fish.x - fishes_[other].x;
      const float sdy = fish.y - fishes_[other].y;
      const float d_sq = sdx * sdx + sdy * sdy;
      if (d_sq < sep_r_sq && d_sq > 0.25f) {
        const float d = std::sqrt(d_sq);
        const float push = (1.0f - d / config::FISH_PERSONAL_SPACE_PX) * 18.0f;
        desired_vx += (sdx / d) * push;
        desired_vy += (sdy / d) * push;
      }
    }
  }

  const float blend = clampFloat(steer_rate * dt, 0.0f, 1.0f);
  fish.vx += (desired_vx - fish.vx) * blend;
  fish.vy += (desired_vy - fish.vy) * blend;

  fish.x += fish.vx * dt;
  fish.y += fish.vy * dt;

  // Keep fish cleanly inside tank glass, water surface crest, and above substrate.
  const float min_x = config::FISH_MARGIN_X;
  const float max_x = static_cast<float>(config::TANK_WIDTH) - config::FISH_MARGIN_X;
  if (fish.x < min_x) {
    fish.x = min_x;
    if (fish.vx < 0.0f) {
      fish.vx = -fish.vx * 0.5f;
    }
  } else if (fish.x > max_x) {
    fish.x = max_x;
    if (fish.vx > 0.0f) {
      fish.vx = -fish.vx * 0.5f;
    }
  }

  if (fish.y < config::FISH_SURFACE_Y) {
    fish.y = config::FISH_SURFACE_Y;
    if (fish.vy < 0.0f) {
      fish.vy = 0.0f;
    }
  } else if (fish.y > config::FISH_MAX_Y) {
    fish.y = config::FISH_MAX_Y;
    if (fish.vy > 0.0f) {
      fish.vy = 0.0f;
    }
  }

  // Hysteresis prevents rapid left-right flicker when hovering nearly vertically.
  if (fish.vx > 4.0f) {
    fish.facing = 1;
  } else if (fish.vx < -4.0f) {
    fish.facing = -1;
  }

  // Smooth vertical pitch angle so kinetic bones tilt naturally when climbing/diving for surface or food.
  const float horiz = std::max(16.0f, std::fabs(fish.vx));
  const float target_pitch = clampFloat(std::atan2(fish.vy, horiz), -0.45f, 0.45f);
  fish.pitch += (target_pitch - fish.pitch) * clampFloat(6.0f * dt, 0.0f, 1.0f);

  const float speed_mag = std::sqrt(fish.vx * fish.vx + fish.vy * fish.vy);
  fish.swim_phase += dt * (4.2f + speed_mag * 0.14f);
  if (fish.swim_phase > kTwoPi) {
    fish.swim_phase -= kTwoPi;
  }
}

void AquariumSim::updatePellets(float dt) {
  for (auto& p : pellets_) {
    if (!p.active) {
      continue;
    }
    if (!p.on_floor) {
      p.drift_phase += dt * 2.4f;
      p.vx *= std::max(0.0f, 1.0f - dt * 1.8f);
      const float sway = std::sin(p.drift_phase) * config::PELLET_DRIFT_AMPLITUDE;
      p.x = clampFloat(p.x + (p.vx + sway) * dt, 10.0f,
                       static_cast<float>(config::TANK_WIDTH - 10));
      p.y += p.vy * dt;
      const float floor_y = static_cast<float>(floorYAt(static_cast<int16_t>(p.x)) - 3);
      if (p.y >= floor_y) {
        p.y = floor_y;
        p.on_floor = true;
        p.floor_age = 0.0f;
      }
    } else {
      p.floor_age += dt;
      if (p.floor_age >= config::PELLET_FLOOR_TTL_SEC) {
        p.active = false;
      }
    }
  }
}

void AquariumSim::updateBubbles(float dt) {
  for (auto& b : bubbles_) {
    if (!b.active) {
      continue;
    }
    b.wobble_phase += dt * 3.1f;
    const float drift = std::sin(b.wobble_phase) * 9.0f + floor_current_ * 8.0f;
    b.x = clampFloat(b.x + drift * dt, 8.0f, static_cast<float>(config::TANK_WIDTH - 8));
    b.y += b.vy * dt;
    if (b.y <= static_cast<float>(config::WATER_SURFACE_Y + 2)) {
      // Larger bubbles create a delicate micro surface-pop ring when breaking the crest.
      if (b.radius >= 3 && rng_.nextUnit() < 0.35f) {
        spawnRipple(b.x, static_cast<float>(config::WATER_SURFACE_Y + 2), 11.0f, 0.42f, false);
      }
      b.active = false;
    }
  }
}

void AquariumSim::updateRipples(float dt) {
  for (auto& r : ripples_) {
    if (!r.active) {
      continue;
    }
    r.age += dt;
    if (r.age >= r.duration) {
      r.active = false;
      continue;
    }
    const float t = r.age / r.duration;
    r.radius = 4.0f + (r.max_radius - 4.0f) * t;
  }
}

void AquariumSim::spawnBubble(float x, float y, uint8_t radius) {
  for (auto& b : bubbles_) {
    if (!b.active) {
      b.active = true;
      b.x = clampFloat(x, 8.0f, static_cast<float>(config::TANK_WIDTH - 8));
      b.y = clampFloat(y, static_cast<float>(config::WATER_SURFACE_Y + 6),
                       static_cast<float>(config::SUBSTRATE_TOP_Y - 4));
      b.vy = -rng_.rangeFloat(config::BUBBLE_SPEED_MIN, config::BUBBLE_SPEED_MAX);
      b.wobble_phase = rng_.rangeFloat(0.0f, kTwoPi);
      b.radius = radius;
      return;
    }
  }
}

void AquariumSim::spawnRipple(float x, float y, float max_radius, float duration,
                              bool is_feed_splash) {
  // Reuse an inactive slot, or recycle the oldest ripple if pool is full.
  uint8_t slot = 0;
  float oldest_age = -1.0f;
  for (uint8_t i = 0; i < config::MAX_RIPPLES; ++i) {
    if (!ripples_[i].active) {
      slot = i;
      break;
    }
    if (ripples_[i].age > oldest_age) {
      oldest_age = ripples_[i].age;
      slot = i;
    }
  }

  Ripple& r = ripples_[slot];
  r.active = true;
  r.is_feed_splash = is_feed_splash;
  r.x = x;
  r.y = y;
  r.radius = 4.0f;
  r.max_radius = max_radius;
  r.age = 0.0f;
  r.duration = duration;
}

void AquariumSim::markTileRect(uint16_t out_rows[config::TILE_ROWS], int16_t x_min, int16_t y_min,
                               int16_t x_max, int16_t y_max) {
  if (x_max < 0 || x_min >= config::TANK_WIDTH || y_max < 0 || y_min >= config::TANK_HEIGHT) {
    return;
  }
  const int16_t cx0 = std::max<int16_t>(0, x_min);
  const int16_t cx1 = std::min<int16_t>(config::TANK_WIDTH - 1, x_max);
  const int16_t cy0 = std::max<int16_t>(0, y_min);
  const int16_t cy1 = std::min<int16_t>(config::TANK_HEIGHT - 1, y_max);

  const uint8_t col0 = static_cast<uint8_t>(cx0 / config::TILE_WIDTH);
  const uint8_t col1 = static_cast<uint8_t>(cx1 / config::TILE_WIDTH);
  const uint8_t row0 = static_cast<uint8_t>(cy0 / config::TILE_HEIGHT);
  const uint8_t row1 = static_cast<uint8_t>(cy1 / config::TILE_HEIGHT);

  uint16_t col_bits = 0;
  for (uint8_t c = col0; c <= col1 && c < config::TILE_COLS; ++c) {
    col_bits |= static_cast<uint16_t>(1u << c);
  }
  for (uint8_t r = row0; r <= row1 && r < config::TILE_ROWS; ++r) {
    out_rows[r] |= col_bits;
  }
}

void AquariumSim::computeDirtyTiles(uint16_t out_rows[config::TILE_ROWS], bool include_kelp,
                                    bool include_surface) const {
  for (uint8_t r = 0; r < config::TILE_ROWS; ++r) {
    out_rows[r] = 0;
  }

  if (include_surface) {
    markTileRect(out_rows, 0, config::WATER_SURFACE_Y - 4, config::TANK_WIDTH - 1,
                 config::WATER_SURFACE_Y + 6);
  }

  if (include_kelp) {
    const float current_lean = std::fabs(floor_current_) * 14.0f;
    for (const auto& sw : seaweeds_) {
      const int16_t half_w = static_cast<int16_t>(sw.sway_amp + current_lean + 10.0f);
      const int16_t bx = static_cast<int16_t>(sw.base_x);
      const int16_t base_y = floorYAt(bx);
      const int16_t top = static_cast<int16_t>(base_y - sw.height - 8);
      markTileRect(out_rows, bx - half_w, top, bx + half_w, base_y + 6);
    }
    for (const auto& m : motes_) {
      const int16_t mx = static_cast<int16_t>(m.x);
      const int16_t my = static_cast<int16_t>(m.y);
      markTileRect(out_rows, mx - 2, my - 2, mx + 2, my + 2);
    }
  }

  for (const auto& s : shells_) {
    if (!s.active) {
      continue;
    }
    if (include_kelp || std::fabs(s.vx) > 0.15f || s.life < 0.99f) {
      const int16_t sx = static_cast<int16_t>(s.x);
      const int16_t sy = static_cast<int16_t>(s.y);
      markTileRect(out_rows, sx - 15, sy - 12, sx + 15, sy + 12);
    }
  }

  for (const auto& fish : fishes_) {
    if (!fish.active) {
      continue;
    }
    const SpeciesDef& def = getSpeciesDef(fish.species);
    // Generous envelope covering all 8 breed silhouettes (including RoyalAngel streamers & Swordtail tail).
    const float extra_x = (def.breed_style == FishBreedStyle::Swordtail) ? 28.0f : 18.0f;
    const float extra_y = (def.breed_style == FishBreedStyle::RoyalAngel) ? 24.0f : 12.0f;
    const int16_t pad_x = static_cast<int16_t>(def.body_length_px * 0.72f + extra_x);
    const int16_t pad_y = static_cast<int16_t>(def.body_height_px * 0.85f +
                                               def.body_length_px * 0.28f + extra_y);
    const int16_t fx = static_cast<int16_t>(fish.x);
    const int16_t fy = static_cast<int16_t>(fish.y);
    markTileRect(out_rows, fx - pad_x, fy - pad_y, fx + pad_x, fy + pad_y);
  }

  for (const auto& ff : fireflies_) {
    if (!ff.active) {
      continue;
    }
    const int16_t ffx = static_cast<int16_t>(ff.x);
    const int16_t ffy = static_cast<int16_t>(ff.y);
    markTileRect(out_rows, ffx - 7, ffy - 7, ffx + 7, ffy + 7);
  }

  if (baby_.active) {
    const float body_len = 58.0f * baby_.scale;
    const float body_h = 22.0f * baby_.scale;
    const int16_t pad_x = static_cast<int16_t>(body_len * 0.62f + 10.0f);
    const int16_t pad_y = static_cast<int16_t>(body_h * 0.72f + body_len * 0.28f + 10.0f);
    const int16_t bx = static_cast<int16_t>(baby_.x);
    const int16_t by = static_cast<int16_t>(baby_.y);
    markTileRect(out_rows, bx - pad_x, by - pad_y, bx + pad_x, by + pad_y);
  }

  for (const auto& p : pellets_) {
    if (!p.active) {
      continue;
    }
    const int16_t pad = static_cast<int16_t>(p.radius + 4);
    const int16_t px = static_cast<int16_t>(p.x);
    const int16_t py = static_cast<int16_t>(p.y);
    markTileRect(out_rows, px - pad, py - pad, px + pad, py + pad);
  }

  for (const auto& b : bubbles_) {
    if (!b.active) {
      continue;
    }
    const int16_t pad = static_cast<int16_t>(b.radius + 6);
    const int16_t bx = static_cast<int16_t>(b.x);
    const int16_t by = static_cast<int16_t>(b.y);
    markTileRect(out_rows, bx - pad, by - pad, bx + pad, by + pad);
  }

  for (const auto& r : ripples_) {
    if (!r.active) {
      continue;
    }
    const int16_t rx_pad = static_cast<int16_t>(r.max_radius + 5.0f);
    const int16_t ry_pad = static_cast<int16_t>(r.max_radius * 0.45f + 5.0f);
    const int16_t rx = static_cast<int16_t>(r.x);
    const int16_t ry = static_cast<int16_t>(r.y);
    markTileRect(out_rows, rx - rx_pad, ry - ry_pad, rx + rx_pad, ry + ry_pad);
  }

  for (const auto& v : visitors_) {
    if (!v.active) {
      continue;
    }
    int16_t pad_x = 22;
    int16_t pad_y = 14;
    if (v.kind == VisitorKind::MoonJelly) {
      pad_x = 24;
      pad_y = 30;
    } else if (v.kind == VisitorKind::MantaRay) {
      pad_x = 46;
      pad_y = 28;
    }
    const int16_t vx = static_cast<int16_t>(v.x);
    const int16_t vy = static_cast<int16_t>(v.y);
    markTileRect(out_rows, vx - pad_x, vy - pad_y, vx + pad_x, vy + pad_y);
  }

  if (crawler_.active) {
    const int16_t cx = static_cast<int16_t>(crawler_.x);
    const int16_t cy = static_cast<int16_t>(crawler_.y);
    markTileRect(out_rows, cx - 26, cy - 20, cx + 26, cy + 14);
  }

  if (brightness_hud_alpha_ > 0.01f) {
    // Narrow far-left strip enclosing sun icon + vertical brightness capsule (only tile col 0).
    markTileRect(out_rows, config::BRIGHTNESS_BAR_X - 10, config::BRIGHTNESS_BAR_TOP_Y - 22,
                 config::BRIGHTNESS_BAR_X + 10, config::BRIGHTNESS_BAR_BOTTOM_Y + 6);
  }

  if (tank_banner_alpha_ > 0.01f) {
    // Compact top-center fade-away biome banner + 10 page dots.
    markTileRect(out_rows, 130, 26, 350, 64);
  }
}

uint16_t AquariumSim::markBandRange(int16_t y_min, int16_t y_max) {
  if (y_max < 0 || y_min >= config::TANK_HEIGHT) {
    return 0;
  }
  const int16_t clamped_min = std::max<int16_t>(0, y_min);
  const int16_t clamped_max = std::min<int16_t>(config::TANK_HEIGHT - 1, y_max);
  const uint8_t first_band = static_cast<uint8_t>(clamped_min / config::BAND_HEIGHT);
  const uint8_t last_band = static_cast<uint8_t>(clamped_max / config::BAND_HEIGHT);

  uint16_t mask = 0;
  for (uint8_t b = first_band; b <= last_band && b < config::BAND_COUNT; ++b) {
    mask |= static_cast<uint16_t>(1u << b);
  }
  return mask;
}

uint16_t AquariumSim::computeDirtyBandMask() const {
  uint16_t tiles[config::TILE_ROWS]{};
  computeDirtyTiles(tiles, true, true);
  uint16_t band_mask = 0;
  for (uint8_t r = 0; r < config::TILE_ROWS; ++r) {
    if (tiles[r] != 0u) {
      band_mask |= static_cast<uint16_t>(1u << (r / 2));
    }
  }
  return band_mask;
}

uint8_t AquariumSim::activeFishCount() const {
  uint8_t count = 0;
  for (const auto& f : fishes_) {
    if (f.active) {
      ++count;
    }
  }
  return count;
}

uint8_t AquariumSim::activePelletCount() const {
  uint8_t count = 0;
  for (const auto& p : pellets_) {
    if (p.active) {
      ++count;
    }
  }
  return count;
}

uint8_t AquariumSim::activeBubbleCount() const {
  uint8_t count = 0;
  for (const auto& b : bubbles_) {
    if (b.active) {
      ++count;
    }
  }
  return count;
}

uint8_t AquariumSim::activeVisitorCount() const {
  uint8_t count = 0;
  for (const auto& v : visitors_) {
    if (v.active) {
      ++count;
    }
  }
  return count;
}

uint8_t AquariumSim::activeShellCount() const {
  uint8_t count = 0;
  for (const auto& s : shells_) {
    if (s.active) {
      ++count;
    }
  }
  return count;
}

uint8_t AquariumSim::activeFireflyCount() const {
  uint8_t count = 0;
  for (const auto& ff : fireflies_) {
    if (ff.active) {
      ++count;
    }
  }
  return count;
}

}  // namespace aquarium
