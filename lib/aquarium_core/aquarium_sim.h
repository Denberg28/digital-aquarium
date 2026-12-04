#pragma once

#include <cstdint>

#include "aquarium_config.h"
#include "aquarium_rng.h"
#include "aquarium_types.h"

namespace aquarium {

// Simulation — Core aquarium state machine and physics engine
// Pure portable C++17 (no Arduino/ESP dependencies). Owns all bounded entity pools,
// fish steering/hunger AI, feeding pellets, ambient bubbles, ripples, seaweed sway,
// dirty-band tracking, and local marketplace-ready fauna inventory state.
class AquariumSim {
 public:
  void init(uint32_t rng_seed, uint8_t default_backlight = 190);
  bool initFromSave(const AquariumSaveData& save, uint32_t rng_seed, uint8_t default_backlight = 190);

  void step(uint32_t dt_ms);

  // User interactions & ambient cameo triggers (also used by Serial CLI / tests)
  uint8_t feedAt(int16_t tap_x, int16_t tap_y);
  void tapWaterAt(int16_t tap_x, int16_t tap_y);
  bool triggerVisitor(int8_t forced_kind = -1);
  bool triggerCrawler(int8_t forced_kind = -1);
  bool triggerBaby();
  bool triggerSurfaceKiss(int8_t fish_idx = -1);
  bool triggerCarousel();
  void triggerFloorCurrent(float strength = 0.85f);
  uint8_t triggerFireflies(uint8_t count = 0);

  // Aquarium biome switching (10 themed environments with native fish breed pairs)
  TankBiomeId activeTank() const { return active_tank_id_; }
  bool setTank(TankBiomeId id, bool show_banner = true);
  void nextTank();
  void prevTank();
  float tankBannerAlpha() const { return tank_banner_alpha_; }
  int16_t floorYAt(int16_t x) const {
    return config::floorSurfaceY(x, static_cast<uint8_t>(active_tank_id_));
  }

  // Local inventory / future Wi-Fi marketplace hooks
  bool unlockSpecies(SpeciesId id);
  bool isSpeciesUnlocked(SpeciesId id) const;
  bool addFish(SpeciesId id);

  // Persistence & brightness HUD helpers
  AquariumSaveData exportSaveData() const;
  bool isStateDirty() const { return state_dirty_; }
  void clearStateDirty() { state_dirty_ = false; }
  void setBacklightLevel(uint8_t level, bool show_hud = false);
  uint8_t adjustBacklightBySwipe(int16_t delta_y);
  uint8_t backlightLevel() const { return backlight_level_; }
  float backlightNorm() const { return backlight_norm_; }
  float brightnessHudAlpha() const { return brightness_hud_alpha_; }

  // Rendering helpers
  void computeDirtyTiles(uint16_t out_rows[config::TILE_ROWS], bool include_kelp = true,
                         bool include_surface = true) const;
  uint16_t computeDirtyBandMask() const;
  float elapsedSec() const { return elapsed_sec_; }
  float floorCurrent() const { return floor_current_; }

  // Read-only pool accessors for renderer and tests
  const Fish* fishes() const { return fishes_; }
  uint8_t activeFishCount() const;
  const Pellet* pellets() const { return pellets_; }
  uint8_t activePelletCount() const;
  const Bubble* bubbles() const { return bubbles_; }
  uint8_t activeBubbleCount() const;
  const Ripple* ripples() const { return ripples_; }
  const Seaweed* seaweeds() const { return seaweeds_; }
  const Visitor* visitors() const { return visitors_; }
  uint8_t activeVisitorCount() const;
  const Crawler& crawler() const { return crawler_; }
  const BabyFish& baby() const { return baby_; }
  const Shell* shells() const { return shells_; }
  uint8_t activeShellCount() const;
  const Mote* motes() const { return motes_; }
  const Firefly* fireflies() const { return fireflies_; }
  uint8_t activeFireflyCount() const;

  // Lifetime counters
  uint32_t totalFeeds() const { return total_feeds_; }
  uint32_t pelletsEaten() const { return pellets_eaten_; }
  uint32_t unlockedSpeciesMask() const { return unlocked_species_mask_; }

 private:
  void initSeaweed();
  void initShells();
  void initMotes();
  void initFireflies();
  bool spawnFirefly();
  void spawnShell(bool from_edge);
  void spawnFishAtSlot(uint8_t slot, SpeciesId species);
  void pickCruiseTarget(uint8_t idx);
  void pickNextSwimPace(SwimPace& pace, float& pace_timer);
  static float paceTargetMultiplier(SwimPace pace);
  int8_t findBestPelletFor(float x, float y, float hunger) const;
  void updateFish(uint8_t idx, float dt);
  void updateBaby(float dt);
  void updateShells(float dt);
  void updateMotes(float dt);
  void updateFireflies(float dt);
  void updateSocialInteractions(float dt);
  void updateVisitors(float dt);
  void updateCrawler(float dt);
  void updatePellets(float dt);
  void updateBubbles(float dt);
  void updateRipples(float dt);
  void spawnBubble(float x, float y, uint8_t radius);
  void spawnRipple(float x, float y, float max_radius, float duration, bool is_feed_splash);
  static void markTileRect(uint16_t out_rows[config::TILE_ROWS], int16_t x_min, int16_t y_min,
                           int16_t x_max, int16_t y_max);
  static uint16_t markBandRange(int16_t y_min, int16_t y_max);

  Rng rng_;
  TankBiomeId active_tank_id_ = TankBiomeId::IwagumiNature;
  float elapsed_sec_ = 0.0f;
  float next_ambient_bubble_sec_ = 1.2f;
  float next_vent_stream_sec_ = 14.0f;
  float next_diffuser_bubble_sec_ = 2.5f;
  float next_surface_kiss_sec_ = 18.0f;
  float next_visitor_sec_ = 22.0f;
  float next_crawler_sec_ = 30.0f;
  float next_social_sec_ = 5.0f;
  float next_baby_sec_ = 36.0f;
  float next_firefly_wave_sec_ = 2.6f;
  float next_stray_firefly_sec_ = 7.0f;
  float greet_cooldown_sec_ = 0.0f;
  float floor_current_ = 0.0f;
  float target_current_ = 0.0f;
  float next_current_sec_ = 18.0f;
  float next_shell_sec_ = 14.0f;
  uint8_t last_baby_color_ = 0;

  uint8_t backlight_level_ = 150;
  float backlight_norm_ = 0.72f;
  float brightness_hud_hold_ = 0.0f;
  float brightness_hud_alpha_ = 0.0f;
  float tank_banner_hold_ = 0.0f;
  float tank_banner_alpha_ = 0.0f;
  uint32_t total_feeds_ = 0;
  uint32_t pellets_eaten_ = 0;
  uint32_t unlocked_species_mask_ = kStarterUnlockedMask;
  bool state_dirty_ = false;

  Fish fishes_[config::MAX_FISH]{};
  Pellet pellets_[config::MAX_PELLETS]{};
  Bubble bubbles_[config::MAX_BUBBLES]{};
  Ripple ripples_[config::MAX_RIPPLES]{};
  Seaweed seaweeds_[config::MAX_SEAWEED]{};
  Visitor visitors_[config::MAX_VISITORS]{};
  Crawler crawler_{};
  BabyFish baby_{};
  Shell shells_[config::MAX_SHELLS]{};
  Mote motes_[config::MAX_MOTES]{};
  Firefly fireflies_[config::MAX_FIREFLIES]{};
};

}  // namespace aquarium
