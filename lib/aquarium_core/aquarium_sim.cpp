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

  initSeaweed();

  const bool valid = isSaveDataValid(save);
  const AquariumSaveData effective = valid ? save : makeDefaultSaveData(default_backlight);

  backlight_level_ = effective.backlight_level;
  total_feeds_ = effective.total_feeds;
  pellets_eaten_ = effective.pellets_eaten;
  unlocked_species_mask_ = effective.unlocked_species_mask | kStarterUnlockedMask;
  state_dirty_ = !valid;

  for (uint8_t i = 0; i < effective.active_fish_count && i < config::MAX_FISH; ++i) {
    spawnFishAtSlot(i, static_cast<SpeciesId>(effective.active_species[i]));
  }

  // Seed two calm initial bubbles so the tank feels alive right at boot.
  spawnBubble(seaweeds_[1].base_x, static_cast<float>(config::SUBSTRATE_TOP_Y - 40), 3);
  spawnBubble(seaweeds_[3].base_x, static_cast<float>(config::SUBSTRATE_TOP_Y - 95), 2);

  return valid;
}

void AquariumSim::initSeaweed() {
  // Balanced minimalist kelp placement across the 480 px tank floor.
  constexpr float kBaseX[config::MAX_SEAWEED] = {64.0f, 118.0f, 224.0f, 356.0f, 412.0f};
  constexpr float kHeight[config::MAX_SEAWEED] = {74.0f, 52.0f, 62.0f, 58.0f, 78.0f};

  for (uint8_t i = 0; i < config::MAX_SEAWEED; ++i) {
    seaweeds_[i].base_x = kBaseX[i] + rng_.rangeFloat(-8.0f, 8.0f);
    seaweeds_[i].height = kHeight[i] + rng_.rangeFloat(-6.0f, 6.0f);
    seaweeds_[i].phase_offset = rng_.rangeFloat(0.0f, kTwoPi);
    seaweeds_[i].sway_speed = rng_.rangeFloat(0.85f, 1.35f);
    seaweeds_[i].sway_amp = rng_.rangeFloat(5.5f, 9.0f);
    seaweeds_[i].segments = 6;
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
  fish.glow_boost = 0.0f;
  fish.target_pellet = -1;
  pickCruiseTarget(fish);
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

void AquariumSim::setBacklightLevel(uint8_t level) {
  const uint8_t clamped = std::max<uint8_t>(20, level);
  if (backlight_level_ != clamped) {
    backlight_level_ = clamped;
    state_dirty_ = true;
  }
}

AquariumSaveData AquariumSim::exportSaveData() const {
  AquariumSaveData data{};
  data.schema_version = config::SAVE_SCHEMA_VERSION;
  data.backlight_level = backlight_level_;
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
    data.active_species[0] = static_cast<uint8_t>(SpeciesId::NeonDrift);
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

  updateRipples(dt);
  updatePellets(dt);
  updateBubbles(dt);

  for (auto& fish : fishes_) {
    if (fish.active) {
      updateFish(fish, dt);
    }
  }

  // Spawn gentle ambient bubbles from random kelp fronds.
  next_ambient_bubble_sec_ -= dt;
  if (next_ambient_bubble_sec_ <= 0.0f) {
    const int32_t idx = rng_.rangeInt(0, config::MAX_SEAWEED - 1);
    const Seaweed& sw = seaweeds_[idx];
    const float bx = sw.base_x + rng_.rangeFloat(-6.0f, 6.0f);
    const float by = static_cast<float>(config::SUBSTRATE_TOP_Y) - sw.height * 0.65f;
    spawnBubble(bx, by, static_cast<uint8_t>(rng_.rangeInt(2, 4)));
    next_ambient_bubble_sec_ = rng_.rangeFloat(config::AMBIENT_BUBBLE_MIN_SEC,
                                               config::AMBIENT_BUBBLE_MAX_SEC);
  }
}

void AquariumSim::pickCruiseTarget(Fish& fish) {
  const SpeciesDef& def = getSpeciesDef(fish.species);
  const float min_x = config::FISH_MARGIN_X;
  const float max_x = static_cast<float>(config::TANK_WIDTH) - config::FISH_MARGIN_X;

  // Prefer swimming across the tank rather than tiny jittering hops.
  const bool go_right = (fish.x < config::TANK_WIDTH * 0.35f)
                            ? true
                            : (fish.x > config::TANK_WIDTH * 0.65f)
                                  ? false
                                  : ((rng_.nextU32() & 1u) != 0u);

  if (go_right) {
    fish.target_x = rng_.rangeFloat(std::min(max_x, fish.x + 80.0f), max_x);
  } else {
    fish.target_x = rng_.rangeFloat(min_x, std::max(min_x, fish.x - 80.0f));
  }
  fish.target_y = rng_.rangeFloat(def.min_depth_y, def.max_depth_y);
  fish.state_timer = rng_.rangeFloat(3.5f, 8.0f);
}

int8_t AquariumSim::findBestPelletFor(const Fish& fish) const {
  if (fish.hunger < config::FISH_MIN_HUNGER_TO_CHASE) {
    return -1;
  }

  int8_t best_idx = -1;
  float best_score = config::FISH_FEED_DETECT_RADIUS * config::FISH_FEED_DETECT_RADIUS;

  for (uint8_t i = 0; i < config::MAX_PELLETS; ++i) {
    const Pellet& p = pellets_[i];
    if (!p.active) {
      continue;
    }
    const float dx = p.x - fish.x;
    const float dy = p.y - fish.y;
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

void AquariumSim::updateFish(Fish& fish, float dt) {
  const SpeciesDef& def = getSpeciesDef(fish.species);

  fish.hunger = clampFloat(fish.hunger + config::FISH_HUNGER_GROW_PER_SEC * dt, 0.0f, 1.0f);
  if (fish.glow_boost > 0.0f) {
    fish.glow_boost = std::max(0.0f, fish.glow_boost - dt * 1.4f);
  }

  // Decide whether to pursue falling food unless currently startled.
  if (fish.state != FishState::Startled) {
    const int8_t best_pellet = findBestPelletFor(fish);
    if (best_pellet >= 0) {
      fish.state = FishState::SeekFood;
      fish.target_pellet = best_pellet;
    } else if (fish.state == FishState::SeekFood) {
      fish.state = FishState::Cruise;
      fish.target_pellet = -1;
      pickCruiseTarget(fish);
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
      pickCruiseTarget(fish);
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
      pickCruiseTarget(fish);
    } else if (dist > 0.01f) {
      const float speed = def.chase_speed * fish.speed_factor * (0.85f + 0.25f * fish.hunger);
      desired_vx = (dx / dist) * speed;
      desired_vy = (dy / dist) * speed;
      steer_rate = 5.0f;
    }
  } else if (fish.state == FishState::Pause) {
    fish.state_timer -= dt;
    desired_vx = static_cast<float>(fish.facing) * 3.5f;
    desired_vy = std::sin(elapsed_sec_ * 2.0f + fish.swim_phase) * 5.0f;
    steer_rate = 2.2f;
    if (fish.state_timer <= 0.0f) {
      fish.state = FishState::Cruise;
      pickCruiseTarget(fish);
    }
  } else {
    // Relaxed Cruise state
    fish.state_timer -= dt;
    const float dx = fish.target_x - fish.x;
    const float dy = fish.target_y - fish.y;
    const float dist = std::sqrt(dx * dx + dy * dy);

    if (dist < 18.0f || fish.state_timer <= 0.0f) {
      // Occasionally hover peacefully before meandering onward.
      if (rng_.nextUnit() < 0.30f) {
        fish.state = FishState::Pause;
        fish.state_timer = rng_.rangeFloat(1.4f, 3.2f);
      } else {
        pickCruiseTarget(fish);
      }
    } else {
      const float speed = def.cruise_speed * fish.speed_factor;
      desired_vx = (dx / dist) * speed;
      desired_vy = (dy / dist) * speed + std::sin(elapsed_sec_ * 1.7f + fish.swim_phase) * 4.0f;
      steer_rate = 2.4f;
    }
  }

  const float blend = clampFloat(steer_rate * dt, 0.0f, 1.0f);
  fish.vx += (desired_vx - fish.vx) * blend;
  fish.vy += (desired_vy - fish.vy) * blend;

  fish.x += fish.vx * dt;
  fish.y += fish.vy * dt;

  // Keep fish cleanly inside tank glass and above substrate.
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

  if (fish.y < config::FISH_MIN_Y) {
    fish.y = config::FISH_MIN_Y;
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

  // Smooth vertical pitch angle so kinetic bones tilt naturally when climbing/diving for food.
  const float horiz = std::max(16.0f, std::fabs(fish.vx));
  const float target_pitch = clampFloat(std::atan2(fish.vy, horiz), -0.45f, 0.45f);
  fish.pitch += (target_pitch - fish.pitch) * clampFloat(6.0f * dt, 0.0f, 1.0f);

  const float speed_mag = std::sqrt(fish.vx * fish.vx + fish.vy * fish.vy);
  fish.swim_phase += dt * (4.6f + speed_mag * 0.14f);
  if (fish.swim_phase > kTwoPi) {
    fish.swim_phase -= kTwoPi;
  }
}

void AquariumSim::updatePellets(float dt) {
  const float floor_y = static_cast<float>(config::SUBSTRATE_TOP_Y - 3);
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
    b.x = clampFloat(b.x + std::sin(b.wobble_phase) * 9.0f * dt, 8.0f,
                     static_cast<float>(config::TANK_WIDTH - 8));
    b.y += b.vy * dt;
    if (b.y <= static_cast<float>(config::WATER_SURFACE_Y + 2)) {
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
    for (const auto& sw : seaweeds_) {
      const int16_t half_w = static_cast<int16_t>(sw.sway_amp + 10.0f);
      const int16_t bx = static_cast<int16_t>(sw.base_x);
      const int16_t top = static_cast<int16_t>(config::SUBSTRATE_TOP_Y - sw.height - 8);
      markTileRect(out_rows, bx - half_w, top, bx + half_w, config::SUBSTRATE_TOP_Y + 6);
    }
  }

  for (const auto& fish : fishes_) {
    if (!fish.active) {
      continue;
    }
    const SpeciesDef& def = getSpeciesDef(fish.species);
    // Generous envelope covering Option D open head, ribs, floating dorsal fin, crescent tail, and pitch tilt.
    const int16_t pad_x = static_cast<int16_t>(def.body_length_px * 0.62f + 14.0f);
    const int16_t pad_y = static_cast<int16_t>(def.body_height_px * 0.85f +
                                               def.body_length_px * 0.36f + 12.0f);
    const int16_t fx = static_cast<int16_t>(fish.x);
    const int16_t fy = static_cast<int16_t>(fish.y);
    markTileRect(out_rows, fx - pad_x, fy - pad_y, fx + pad_x, fy + pad_y);
  }

  for (const auto& p : pellets_) {
    if (!p.active) {
      continue;
    }
    const int16_t pad = static_cast<int16_t>(p.radius + 7);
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

}  // namespace aquarium
