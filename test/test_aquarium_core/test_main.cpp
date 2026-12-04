#include <unity.h>

#include <cmath>
#include <cstdint>

#include "aquarium_catalog.h"
#include "aquarium_config.h"
#include "aquarium_sim.h"
#include "touch_filter.h"

using namespace aquarium;

void setUp() {}
void tearDown() {}

// Behavior — Boot initializes minimal starter fauna inside tank bounds
void test_boot_initializes_starter_fauna() {
  AquariumSim sim;
  sim.init(12345u, 190);

  TEST_ASSERT_EQUAL_UINT8(config::STARTER_FISH_COUNT, sim.activeFishCount());
  TEST_ASSERT_EQUAL_UINT8(0, sim.activePelletCount());
  TEST_ASSERT_TRUE(sim.isSpeciesUnlocked(SpeciesId::NeonDrift));
  TEST_ASSERT_TRUE(sim.isSpeciesUnlocked(SpeciesId::EmberTetra));
  TEST_ASSERT_FALSE(sim.isSpeciesUnlocked(SpeciesId::MoonJelly));
  TEST_ASSERT_FALSE(sim.isSpeciesUnlocked(SpeciesId::JadeLoach));
  TEST_ASSERT_FALSE(sim.isStateDirty());

  for (uint8_t i = 0; i < config::MAX_FISH; ++i) {
    const Fish& f = sim.fishes()[i];
    if (!f.active) {
      continue;
    }
    TEST_ASSERT_TRUE(f.x >= config::FISH_MARGIN_X);
    TEST_ASSERT_TRUE(f.x <= config::TANK_WIDTH - config::FISH_MARGIN_X);
    TEST_ASSERT_TRUE(f.y >= config::FISH_MIN_Y);
    TEST_ASSERT_TRUE(f.y <= config::FISH_MAX_Y);
  }
}

// Behavior — Upper tap spawns bounded food cluster that sinks and gets eaten by fish
void test_feeding_spawns_falling_pellets_and_fish_eats() {
  AquariumSim sim;
  sim.init(4242u, 190);

  const uint8_t spawned = sim.feedAt(240, 40);
  TEST_ASSERT_TRUE(spawned >= config::PELLETS_PER_TAP_MIN);
  TEST_ASSERT_TRUE(spawned <= config::PELLETS_PER_TAP_MAX);
  TEST_ASSERT_EQUAL_UINT8(spawned, sim.activePelletCount());
  TEST_ASSERT_EQUAL_UINT32(1u, sim.totalFeeds());
  TEST_ASSERT_TRUE(sim.isStateDirty());

  // Record initial pellet depth, then simulate 15 seconds at 30 FPS (450 frames).
  float initial_y = 0.0f;
  for (uint8_t i = 0; i < config::MAX_PELLETS; ++i) {
    if (sim.pellets()[i].active) {
      initial_y = sim.pellets()[i].y;
      break;
    }
  }

  sim.step(33);
  sim.step(33);
  sim.step(33);
  float later_y = 0.0f;
  for (uint8_t i = 0; i < config::MAX_PELLETS; ++i) {
    if (sim.pellets()[i].active) {
      later_y = sim.pellets()[i].y;
      break;
    }
  }
  TEST_ASSERT_TRUE(later_y > initial_y);

  // Feed again near fish and simulate enough frames for fish to swim and eat.
  const Fish& first_fish = sim.fishes()[0];
  sim.feedAt(static_cast<int16_t>(first_fish.x), 35);

  for (int frame = 0; frame < 450; ++frame) {
    sim.step(33);
  }

  TEST_ASSERT_TRUE(sim.pelletsEaten() > 0u);
}

// Behavior — Uneaten pellets dissolve cleanly after resting on floor
void test_uneaten_pellets_dissolve_cleanly() {
  AquariumSim sim;
  sim.init(99u, 190);

  sim.feedAt(240, 30);
  TEST_ASSERT_TRUE(sim.activePelletCount() > 0);

  // Simulate 25 seconds without further taps; all pellets must be eaten or dissolved.
  for (int frame = 0; frame < 750; ++frame) {
    sim.step(33);
  }

  TEST_ASSERT_EQUAL_UINT8(0, sim.activePelletCount());
}

// Behavior — Pellet pool stays strictly bounded under rapid feed stress
void test_pellet_pool_bounded_under_spam() {
  AquariumSim sim;
  sim.init(777u, 190);

  for (int i = 0; i < 40; ++i) {
    sim.feedAt(static_cast<int16_t>(40 + (i * 11) % 400), 30);
  }

  TEST_ASSERT_EQUAL_UINT8(config::MAX_PELLETS, sim.activePelletCount());
  TEST_ASSERT_TRUE(sim.totalFeeds() <= config::MAX_PELLETS);
}

// Input — TouchFilter enforces debounce, release re-arm, cooldown, zone split, and fault rejection
void test_touch_filter_zones_debounce_and_fault_rejection() {
  TouchFilter filter;
  filter.reset();

  // Out-of-bounds / saturated ADC fault must be rejected and counted.
  TouchEvent ev = filter.update(true, -10, 50, 100);
  TEST_ASSERT_EQUAL_UINT8(static_cast<uint8_t>(TouchAction::None), static_cast<uint8_t>(ev.action));
  ev = filter.update(true, 999, 50, 120);
  TEST_ASSERT_EQUAL_UINT8(static_cast<uint8_t>(TouchAction::None), static_cast<uint8_t>(ev.action));
  TEST_ASSERT_EQUAL_UINT32(2u, filter.rejectedSampleCount());

  // Short noise spike below TOUCH_DEBOUNCE_MS must not fire.
  ev = filter.update(true, 200, 50, 200);
  TEST_ASSERT_EQUAL_UINT8(static_cast<uint8_t>(TouchAction::None), static_cast<uint8_t>(ev.action));
  ev = filter.update(true, 202, 52, 220);
  TEST_ASSERT_EQUAL_UINT8(static_cast<uint8_t>(TouchAction::None), static_cast<uint8_t>(ev.action));
  ev = filter.update(false, 0, 0, 230);
  TEST_ASSERT_EQUAL_UINT8(static_cast<uint8_t>(TouchAction::None), static_cast<uint8_t>(ev.action));

  // Valid upper-zone tap with wild initial pen-down spike (x=40) followed by stable samples (~240).
  // Drop-first + median-of-3 + lift-confirmed tap must ignore x=40 and align accurately at x=240.
  filter.update(true, 40, 60, 300);
  filter.update(true, 240, 60, 315);
  filter.update(true, 242, 62, 330);
  ev = filter.update(true, 239, 61, 300 + config::TOUCH_DEBOUNCE_MS + 5);
  TEST_ASSERT_EQUAL_UINT8(static_cast<uint8_t>(TouchAction::None), static_cast<uint8_t>(ev.action));
  // Holding still must never spam feed.
  ev = filter.update(true, 240, 61,
                     300 + config::TOUCH_DEBOUNCE_MS + config::FEED_TAP_COOLDOWN_MS + 50);
  TEST_ASSERT_EQUAL_UINT8(static_cast<uint8_t>(TouchAction::None), static_cast<uint8_t>(ev.action));
  // Lifting confirms the clean tap at median (240, 61).
  const uint32_t first_fire_ms =
      300 + config::TOUCH_DEBOUNCE_MS + config::FEED_TAP_COOLDOWN_MS + 60;
  ev = filter.update(false, 0, 0, first_fire_ms);
  TEST_ASSERT_EQUAL_UINT8(static_cast<uint8_t>(TouchAction::FeedUpperZone),
                          static_cast<uint8_t>(ev.action));
  TEST_ASSERT_EQUAL_INT16(240, ev.x);
  TEST_ASSERT_EQUAL_INT16(61, ev.y);

  // Re-tapping immediately inside cooldown must be blocked on lift too.
  filter.update(true, 180, 50, first_fire_ms + 30);
  filter.update(true, 180, 50, first_fire_ms + 50);
  filter.update(true, 180, 50, first_fire_ms + 30 + config::TOUCH_DEBOUNCE_MS);
  ev = filter.update(false, 0, 0, first_fire_ms + 30 + config::TOUCH_DEBOUNCE_MS + 10);
  TEST_ASSERT_EQUAL_UINT8(static_cast<uint8_t>(TouchAction::None), static_cast<uint8_t>(ev.action));

  // Tap lower tank zone + lift -> RippleLowerTank.
  filter.update(true, 300, 220, 1400);
  filter.update(true, 302, 222, 1420);
  filter.update(true, 301, 221, 1400 + config::TOUCH_DEBOUNCE_MS + 5);
  ev = filter.update(false, 0, 0, 1400 + config::TOUCH_DEBOUNCE_MS + 15);
  TEST_ASSERT_EQUAL_UINT8(static_cast<uint8_t>(TouchAction::RippleLowerTank),
                          static_cast<uint8_t>(ev.action));
}

// Storage & Marketplace — Local save round-trip, CRC corruption recovery, and species unlock
void test_save_roundtrip_corruption_recovery_and_unlock() {
  AquariumSim sim;
  sim.init(1001u, 180);

  // Cannot add a locked marketplace species before unlocking it.
  TEST_ASSERT_FALSE(sim.addFish(SpeciesId::MoonJelly));
  TEST_ASSERT_TRUE(sim.unlockSpecies(SpeciesId::MoonJelly));
  TEST_ASSERT_TRUE(sim.addFish(SpeciesId::MoonJelly));
  TEST_ASSERT_EQUAL_UINT8(config::STARTER_FISH_COUNT + 1, sim.activeFishCount());

  sim.feedAt(160, 40);
  sim.setBacklightLevel(140);
  const AquariumSaveData saved = sim.exportSaveData();
  TEST_ASSERT_TRUE(isSaveDataValid(saved));

  // Restore into a fresh simulation instance.
  AquariumSim restored;
  TEST_ASSERT_TRUE(restored.initFromSave(saved, 2002u, 190));
  TEST_ASSERT_EQUAL_UINT8(config::STARTER_FISH_COUNT + 1, restored.activeFishCount());
  TEST_ASSERT_EQUAL_UINT32(1u, restored.totalFeeds());
  TEST_ASSERT_EQUAL_UINT8(140, restored.backlightLevel());
  TEST_ASSERT_TRUE(restored.isSpeciesUnlocked(SpeciesId::MoonJelly));

  // Corrupt CRC -> must safely fall back to starter defaults without crashing.
  AquariumSaveData corrupt = saved;
  corrupt.total_feeds = 999999u;  // Breaks CRC32
  TEST_ASSERT_FALSE(isSaveDataValid(corrupt));

  AquariumSim recovered;
  TEST_ASSERT_FALSE(recovered.initFromSave(corrupt, 3003u, 190));
  TEST_ASSERT_EQUAL_UINT8(config::STARTER_FISH_COUNT, recovered.activeFishCount());
  TEST_ASSERT_EQUAL_UINT32(0u, recovered.totalFeeds());
  TEST_ASSERT_EQUAL_UINT8(190, recovered.backlightLevel());
  TEST_ASSERT_TRUE(recovered.isStateDirty());
}

// Rendering & Alignment — Tight horizontal feed drop and sparse 32x16 dirty tile grid
void test_feed_alignment_and_dirty_tile_grid() {
  AquariumSim sim;
  sim.init(8080u, 195);

  const int16_t tap_x = 360;
  const uint8_t spawned = sim.feedAt(tap_x, 38);
  TEST_ASSERT_TRUE(spawned >= config::PELLETS_PER_TAP_MIN);

  for (uint8_t i = 0; i < config::MAX_PELLETS; ++i) {
    const Pellet& p = sim.pellets()[i];
    if (!p.active) {
      continue;
    }
    TEST_ASSERT_TRUE(std::fabs(p.x - static_cast<float>(tap_x)) <=
                     config::PELLET_SPAWN_SPREAD_X + 0.5f);
  }

  uint16_t tiles[config::TILE_ROWS]{};
  sim.computeDirtyTiles(tiles, false, false);

  uint16_t dirty_count = 0;
  const uint16_t valid_cols_mask = static_cast<uint16_t>((1u << config::TILE_COLS) - 1u);
  for (uint8_t r = 0; r < config::TILE_ROWS; ++r) {
    TEST_ASSERT_EQUAL_UINT16(0u, tiles[r] & static_cast<uint16_t>(~valid_cols_mask));
    for (uint8_t c = 0; c < config::TILE_COLS; ++c) {
      if ((tiles[r] & (1u << c)) != 0u) {
        ++dirty_count;
      }
    }
  }
  // Dirty tiles must be non-empty and far smaller than full 300-tile screen (sparse update).
  TEST_ASSERT_TRUE(dirty_count > 0u);
  TEST_ASSERT_TRUE(dirty_count < 160u);
}

// Reliability — Long endurance simulation (10 minutes simulated, large dt clamps, bounds safety)
void test_endurance_and_large_dt_clamping() {
  AquariumSim sim;
  sim.init(55555u, 190);

  // Inject large pause spikes (e.g. 5000 ms stall) and verify fish stay strictly in bounds.
  sim.step(5000);
  sim.tapWaterAt(240, 180);
  sim.step(5000);

  // Simulate 10 minutes (18,000 frames @ 33 ms) with periodic feeding and water taps.
  for (int frame = 0; frame < 18000; ++frame) {
    if (frame % 900 == 0) {
      sim.feedAt(static_cast<int16_t>(60 + (frame % 360)), 35);
    }
    if (frame % 1500 == 750) {
      sim.tapWaterAt(static_cast<int16_t>(80 + (frame % 320)), 210);
    }
    sim.step(33);
  }

  // Every active fish must remain finite, bounded in pitch, and within glass margins.
  for (uint8_t i = 0; i < config::MAX_FISH; ++i) {
    const Fish& f = sim.fishes()[i];
    if (!f.active) {
      continue;
    }
    TEST_ASSERT_FALSE(std::isnan(f.x));
    TEST_ASSERT_FALSE(std::isnan(f.y));
    TEST_ASSERT_FALSE(std::isnan(f.pitch));
    TEST_ASSERT_TRUE(f.pitch >= -0.46f && f.pitch <= 0.46f);
    TEST_ASSERT_TRUE(f.x >= config::FISH_MARGIN_X - 0.1f);
    TEST_ASSERT_TRUE(f.x <= config::TANK_WIDTH - config::FISH_MARGIN_X + 0.1f);
    TEST_ASSERT_TRUE(f.y >= config::FISH_SURFACE_Y - 0.1f);
    TEST_ASSERT_TRUE(f.y <= config::FISH_MAX_Y + 0.1f);
  }

  // Dirty-band mask must always be non-zero and fit within BAND_COUNT bits.
  const uint16_t mask = sim.computeDirtyBandMask();
  TEST_ASSERT_TRUE(mask != 0u);
  TEST_ASSERT_EQUAL_UINT16(0u, mask & static_cast<uint16_t>(~((1u << config::BAND_COUNT) - 1u)));
}

// Behavior — Passing visitors & bottom crawlers enter/exit cleanly and remain rare overall
void test_passing_visitors_and_crawlers_lifecycle_and_rarity() {
  AquariumSim sim;
  sim.init(9090u, 195);

  // Tank starts peacefully with only the couple fish (no visitors or crawlers at boot).
  TEST_ASSERT_EQUAL_UINT8(0, sim.activeVisitorCount());
  TEST_ASSERT_FALSE(sim.crawler().active);

  // On-demand Minnow trio spawns 3 visitors and exits cleanly within 30 simulated seconds.
  TEST_ASSERT_TRUE(sim.triggerVisitor(0));
  TEST_ASSERT_EQUAL_UINT8(config::MAX_VISITORS, sim.activeVisitorCount());
  TEST_ASSERT_FALSE(sim.triggerVisitor(1));  // Only one cameo at a time

  for (int f = 0; f < 900; ++f) {
    sim.step(33);
  }
  TEST_ASSERT_EQUAL_UINT8(0, sim.activeVisitorCount());

  // On-demand bottom Crab reacts to nearby lower tap and exits cleanly.
  TEST_ASSERT_TRUE(sim.triggerCrawler(0));
  TEST_ASSERT_TRUE(sim.crawler().active);
  for (int f = 0; f < 150; ++f) {
    sim.step(33);
  }
  const int16_t crab_x = static_cast<int16_t>(sim.crawler().x);
  const int16_t crab_y = static_cast<int16_t>(sim.crawler().y);
  sim.tapWaterAt(crab_x, crab_y);
  TEST_ASSERT_TRUE(sim.crawler().boost_timer > 0.5f);

  // Over 5 simulated minutes (9000 frames), verify cameos appear naturally AND stay rare.
  uint32_t quiet_frames = 0;
  uint32_t visitor_frames = 0;
  uint32_t crawler_frames = 0;
  uint32_t social_frames = 0;

  for (int f = 0; f < 9000; ++f) {
    sim.step(33);
    const bool has_v = (sim.activeVisitorCount() > 0);
    const bool has_c = sim.crawler().active;
    if (has_v) ++visitor_frames;
    if (has_c) ++crawler_frames;
    if (!has_v && !has_c) ++quiet_frames;
    if (sim.fishes()[0].state == FishState::SocialFollow ||
        sim.fishes()[1].state == FishState::SocialFollow ||
        sim.fishes()[0].state == FishState::Carouseling ||
        sim.fishes()[1].state == FishState::Carouseling) {
      ++social_frames;
    }
  }

  TEST_ASSERT_TRUE(visitor_frames > 0u);
  TEST_ASSERT_TRUE(crawler_frames > 0u);
  TEST_ASSERT_TRUE(social_frames > 0u);
  // Most of the time, only the resident couple fish are in the tank.
  TEST_ASSERT_TRUE(quiet_frames > 4500u);
}

// Behavior — Single distinct-color child grows & departs, couple enjoys healthy independence
// punctuated by genuine reunion carousels & glides, shells drift gradually, and swim paces vary
void test_affectionate_couple_baby_lifecycle_shells_and_swim_paces() {
  AquariumSim sim;
  sim.init(31415u, 195);

  // Subtle bottom seashells exist at boot and stay bounded by MAX_SHELLS.
  const uint8_t initial_shells = sim.activeShellCount();
  TEST_ASSERT_TRUE(initial_shells >= 2u && initial_shells <= config::MAX_SHELLS);

  // Verify on-demand Reunion Carousel transitions both couple fish cleanly and parts them afterward.
  TEST_ASSERT_TRUE(sim.triggerCarousel());
  TEST_ASSERT_EQUAL_UINT8(static_cast<uint8_t>(FishState::Carouseling),
                          static_cast<uint8_t>(sim.fishes()[0].state));
  TEST_ASSERT_EQUAL_UINT8(static_cast<uint8_t>(FishState::Carouseling),
                          static_cast<uint8_t>(sim.fishes()[1].state));
  for (int f = 0; f < 240; ++f) {
    sim.step(33);
  }
  TEST_ASSERT_NOT_EQUAL_UINT8(static_cast<uint8_t>(FishState::Carouseling),
                              static_cast<uint8_t>(sim.fishes()[0].state));

  // Hatch 1 child fish on demand; cannot hatch a second while one is already active.
  TEST_ASSERT_FALSE(sim.baby().active);
  TEST_ASSERT_TRUE(sim.triggerBaby());
  TEST_ASSERT_TRUE(sim.baby().active);
  TEST_ASSERT_EQUAL_UINT8(static_cast<uint8_t>(BabyStage::Hatchling),
                          static_cast<uint8_t>(sim.baby().stage));
  TEST_ASSERT_FALSE(sim.triggerBaby());  // Strictly 1 child at a time

  // Child color palette must be distinct from both Cyan NeonDrift and Coral EmberTetra parents.
  const BabyPalette& baby_pal = getBabyPalette(sim.baby().color_index);
  const SpeciesDef& parent0 = getSpeciesDef(SpeciesId::NeonDrift);
  const SpeciesDef& parent1 = getSpeciesDef(SpeciesId::EmberTetra);
  TEST_ASSERT_NOT_EQUAL_UINT32(parent0.core_color, baby_pal.core_color);
  TEST_ASSERT_NOT_EQUAL_UINT32(parent1.core_color, baby_pal.core_color);

  const float start_scale = sim.baby().scale;
  bool saw_juvenile = false;
  bool saw_departing = false;
  bool baby_departed = false;
  bool saw_slow = false;
  bool saw_avg = false;
  bool saw_fast = false;
  uint32_t bond_frames = 0;
  uint32_t independent_frames = 0;

  // Trigger a strong floor current surge and verify at least one initial shell drifts/vanishes.
  const float first_shell_x = sim.shells()[0].x;
  sim.triggerFloorCurrent(0.95f);
  bool shell_moved_or_swept = false;

  // Simulate ~120 seconds (3600 frames @ 33 ms) so child matures & departs naturally.
  for (int f = 0; f < 3600; ++f) {
    if (f == 900 && sim.baby().active) {
      // Drop food near the growing juvenile so it can eat and grow.
      sim.feedAt(static_cast<int16_t>(sim.baby().x), 35);
    }
    sim.step(33);

    if (!sim.shells()[0].active || std::fabs(sim.shells()[0].x - first_shell_x) > 15.0f) {
      shell_moved_or_swept = true;
    }
    TEST_ASSERT_TRUE(sim.activeShellCount() <= config::MAX_SHELLS);

    if (sim.baby().active) {
      if (sim.baby().stage == BabyStage::Juvenile) {
        saw_juvenile = true;
        TEST_ASSERT_TRUE(sim.baby().scale > start_scale + 0.08f);
      } else if (sim.baby().stage == BabyStage::Departing) {
        saw_departing = true;
      }
    } else if (saw_departing) {
      baby_departed = true;
    }

    // Track natural Slow / Average / Fast swim paces on the couple.
    for (uint8_t i = 0; i < 2; ++i) {
      const SwimPace p = sim.fishes()[i].pace;
      if (p == SwimPace::Slow) saw_slow = true;
      if (p == SwimPace::Average) saw_avg = true;
      if (p == SwimPace::Fast) saw_fast = true;
    }

    // Track BOTH genuine reunion moments AND healthy independent exploration!
    const float dx = sim.fishes()[0].x - sim.fishes()[1].x;
    const float dy = sim.fishes()[0].y - sim.fishes()[1].y;
    const float dist_sq = dx * dx + dy * dy;
    const bool in_social = (sim.fishes()[0].state == FishState::SocialFollow ||
                            sim.fishes()[1].state == FishState::SocialFollow ||
                            sim.fishes()[0].state == FishState::Carouseling ||
                            sim.fishes()[1].state == FishState::Carouseling);
    if (in_social || dist_sq < 95.0f * 95.0f) {
      ++bond_frames;
    } else if (dist_sq > 100.0f * 100.0f) {
      ++independent_frames;
    }
  }

  TEST_ASSERT_TRUE(saw_juvenile);
  TEST_ASSERT_TRUE(saw_departing);
  TEST_ASSERT_TRUE(baby_departed);
  TEST_ASSERT_TRUE(shell_moved_or_swept);
  TEST_ASSERT_TRUE(saw_slow);
  TEST_ASSERT_TRUE(saw_avg);
  TEST_ASSERT_TRUE(saw_fast);
  // Couple must enjoy genuine independent exploration AND meaningful reunion bonding.
  TEST_ASSERT_TRUE(independent_frames > 1000u);
  TEST_ASSERT_TRUE(bond_frames > 150u);
}

// Behavior — Couple fish naturally reach water surface to kiss & ripple, produce mouth bubbles,
// seashells creep only gradually under strong tides, and plankton motes drift cleanly in bounds
void test_surface_kiss_mouth_bubbles_and_living_motes() {
  AquariumSim sim;
  sim.init(77889u, 195);

  // Trigger fish 0 to rise gracefully to the water surface.
  TEST_ASSERT_TRUE(sim.triggerSurfaceKiss(0));
  TEST_ASSERT_EQUAL_UINT8(static_cast<uint8_t>(FishState::SurfaceKiss),
                          static_cast<uint8_t>(sim.fishes()[0].state));

  bool reached_surface = false;
  bool surface_ripple_seen = false;
  bool returned_to_cruise = false;
  float max_shell_speed = 0.0f;

  // Simulate 10 seconds (300 frames @ 33 ms).
  for (int f = 0; f < 300; ++f) {
    sim.step(33);
    if (sim.fishes()[0].y <= config::FISH_SURFACE_Y + 6.0f) {
      reached_surface = true;
    }
    if (reached_surface && sim.fishes()[0].state == FishState::Cruise) {
      returned_to_cruise = true;
    }
    for (uint8_t r = 0; r < config::MAX_RIPPLES; ++r) {
      if (sim.ripples()[r].active && sim.ripples()[r].y <= config::WATER_SURFACE_Y + 6.0f) {
        surface_ripple_seen = true;
      }
    }
  }

  TEST_ASSERT_TRUE(reached_surface);
  TEST_ASSERT_TRUE(surface_ripple_seen);
  TEST_ASSERT_TRUE(returned_to_cruise);
  TEST_ASSERT_TRUE(sim.activeBubbleCount() > 0u);

  // Trigger a strong rising tide and confirm seashells creep gradually (never darting fast).
  sim.triggerFloorCurrent(0.95f);
  const float mote0_start_x = sim.motes()[0].x;
  for (int f = 0; f < 300; ++f) {
    sim.step(33);
    for (uint8_t i = 0; i < config::MAX_SHELLS; ++i) {
      if (sim.shells()[i].active) {
        max_shell_speed = std::max(max_shell_speed, std::fabs(sim.shells()[i].vx));
      }
    }
  }

  // Peak shell creep speed must stay genuinely gradual (<= 6.5 px/sec).
  TEST_ASSERT_TRUE(max_shell_speed > 0.3f);
  TEST_ASSERT_TRUE(max_shell_speed <= 6.5f);

  // Floating water motes must drift and stay strictly within tank bounds.
  TEST_ASSERT_TRUE(std::fabs(sim.motes()[0].x - mote0_start_x) > 1.0f);
  for (uint8_t i = 0; i < config::MAX_MOTES; ++i) {
    TEST_ASSERT_TRUE(sim.motes()[i].x >= 0.0f && sim.motes()[i].x <= config::TANK_WIDTH);
    TEST_ASSERT_TRUE(sim.motes()[i].y >= config::WATER_SURFACE_Y &&
                     sim.motes()[i].y <= config::SUBSTRATE_TOP_Y);
  }
}

// Input & UI — Left-edge vertical swipe adjusts gamma-curved brightness, wakes fade-away HUD,
// preserves normal left-side tap feeding when not swiping, and fades cleanly back to 0 alpha
void test_left_edge_brightness_swipe_and_hud_fade() {
  AquariumSim sim;
  sim.init(11223u, 150);
  TouchFilter filter;
  filter.reset();

  // HUD starts hidden at boot (zero glare/bleed).
  TEST_ASSERT_FLOAT_WITHIN(0.001f, 0.0f, sim.brightnessHudAlpha());
  const uint8_t start_bl = sim.backlightLevel();

  // 1) Quick tap inside left edge (x=30, y=50) without vertical swipe -> feeds cleanly on lift!
  filter.update(true, 30, 50, 100);  // Sample #0 discarded
  filter.update(true, 30, 50, 115);
  filter.update(true, 31, 51, 130);
  TouchEvent ev = filter.update(true, 30, 50, 160);
  TEST_ASSERT_EQUAL_UINT8(static_cast<uint8_t>(TouchAction::None), static_cast<uint8_t>(ev.action));
  ev = filter.update(false, 0, 0, 180);
  TEST_ASSERT_EQUAL_UINT8(static_cast<uint8_t>(TouchAction::FeedUpperZone),
                          static_cast<uint8_t>(ev.action));
  TEST_ASSERT_FLOAT_WITHIN(0.001f, 0.0f, sim.brightnessHudAlpha());

  // 2) Vertical swipe DOWN along left edge (y=80 -> y=240) -> locks into BrightnessDrag & dims smoothly!
  filter.update(true, 22, 80, 500);  // Sample #0 discarded
  filter.update(true, 22, 80, 516);
  filter.update(true, 22, 82, 532);
  bool saw_drag = false;
  for (int step_i = 1; step_i <= 16; ++step_i) {
    const int16_t sy = static_cast<int16_t>(80 + step_i * 10);
    ev = filter.update(true, 24, sy, static_cast<uint32_t>(540 + step_i * 16));
    if (ev.action == TouchAction::BrightnessDrag) {
      saw_drag = true;
      sim.adjustBacklightBySwipe(ev.delta_y);
    }
    // Must NEVER accidentally emit FeedUpperZone or RippleLowerTank while dragging!
    TEST_ASSERT_NOT_EQUAL_UINT8(static_cast<uint8_t>(TouchAction::FeedUpperZone),
                                static_cast<uint8_t>(ev.action));
    TEST_ASSERT_NOT_EQUAL_UINT8(static_cast<uint8_t>(TouchAction::RippleLowerTank),
                                static_cast<uint8_t>(ev.action));
  }
  ev = filter.update(false, 0, 0, 900);
  TEST_ASSERT_EQUAL_UINT8(static_cast<uint8_t>(TouchAction::None), static_cast<uint8_t>(ev.action));

  TEST_ASSERT_TRUE(saw_drag);
  TEST_ASSERT_TRUE(sim.backlightLevel() < start_bl);
  TEST_ASSERT_TRUE(sim.backlightLevel() >= config::BACKLIGHT_MIN_LEVEL);
  TEST_ASSERT_FLOAT_WITHIN(0.01f, 1.0f, sim.brightnessHudAlpha());
  TEST_ASSERT_TRUE(sim.isStateDirty());

  // Verify HUD marks col 0 dirty tiles while visible.
  uint16_t hud_tiles[config::TILE_ROWS]{};
  sim.computeDirtyTiles(hud_tiles, false, false);
  bool col0_marked = false;
  for (uint8_t r = 4; r <= 14; ++r) {
    if ((hud_tiles[r] & 1u) != 0u) {
      col0_marked = true;
    }
  }
  TEST_ASSERT_TRUE(col0_marked);

  // 3) Vertical swipe UP increases brightness cleanly back up.
  const uint8_t dimmed_bl = sim.backlightLevel();
  sim.adjustBacklightBySwipe(90);
  TEST_ASSERT_TRUE(sim.backlightLevel() > dimmed_bl);

  // 4) After hold + fade time (~2.6 s), HUD fades cleanly to 0.0f leaving zero screen residue.
  for (int f = 0; f < 90; ++f) {
    sim.step(33);
  }
  TEST_ASSERT_FLOAT_WITHIN(0.001f, 0.0f, sim.brightnessHudAlpha());
}

// Behavior — All 6 themed aquariums, unique fish breed pairs, horizontal swipe switching, and banner fade
void test_six_aquariums_breeds_horizontal_swipe_and_banner_fade() {
  AquariumSim sim;
  sim.init(98765u, 150);
  TouchFilter filter;
  filter.reset();

  TEST_ASSERT_EQUAL_UINT8(static_cast<uint8_t>(TankBiomeId::IwagumiNature),
                          static_cast<uint8_t>(sim.activeTank()));
  TEST_ASSERT_FLOAT_WITHIN(0.001f, 0.0f, sim.tankBannerAlpha());

  // 1) Horizontal swipe LEFT (x=340 -> x=240) fires SwipeTankNext without stray feed/ripple!
  filter.update(true, 340, 160, 100);  // Sample #0 discarded
  filter.update(true, 340, 160, 116);
  filter.update(true, 315, 161, 132);
  filter.update(true, 285, 162, 148);
  TouchEvent ev = filter.update(true, 240, 160, 164);
  TEST_ASSERT_EQUAL_UINT8(static_cast<uint8_t>(TouchAction::SwipeTankNext),
                          static_cast<uint8_t>(ev.action));
  // Lifting after swipe must NOT emit a stray tap!
  ev = filter.update(false, 0, 0, 180);
  TEST_ASSERT_EQUAL_UINT8(static_cast<uint8_t>(TouchAction::None), static_cast<uint8_t>(ev.action));

  sim.nextTank();
  TEST_ASSERT_EQUAL_UINT8(static_cast<uint8_t>(TankBiomeId::ZenKoiPond),
                          static_cast<uint8_t>(sim.activeTank()));
  TEST_ASSERT_FLOAT_WITHIN(0.01f, 1.0f, sim.tankBannerAlpha());

  // 2) Horizontal swipe RIGHT (x=140 -> x=240) fires SwipeTankPrev cleanly.
  filter.update(true, 140, 160, 400);
  filter.update(true, 140, 160, 416);
  filter.update(true, 175, 161, 432);
  filter.update(true, 205, 160, 448);
  ev = filter.update(true, 245, 162, 464);
  TEST_ASSERT_EQUAL_UINT8(static_cast<uint8_t>(TouchAction::SwipeTankPrev),
                          static_cast<uint8_t>(ev.action));
  filter.update(false, 0, 0, 480);

  // 3) Cycle through all 6 aquariums, verify unique native breed pair, floor LUT bounds & simulation stability!
  for (uint8_t t = 0; t < kTankCount; ++t) {
    const TankBiomeId biome = static_cast<TankBiomeId>(t);
    const TankThemeDef& theme = getTankThemeDef(biome);
    TEST_ASSERT_TRUE(sim.setTank(biome, true));
    TEST_ASSERT_EQUAL_UINT8(t, static_cast<uint8_t>(sim.activeTank()));
    TEST_ASSERT_EQUAL_UINT8(2u, sim.activeFishCount());
    TEST_ASSERT_EQUAL_UINT8(static_cast<uint8_t>(theme.species_a),
                            static_cast<uint8_t>(sim.fishes()[0].species));
    TEST_ASSERT_EQUAL_UINT8(static_cast<uint8_t>(theme.species_b),
                            static_cast<uint8_t>(sim.fishes()[1].species));

    // Verify floor contour stays safe across entire width.
    for (int16_t x = 0; x < config::TANK_WIDTH; x += 16) {
      const int16_t fy = sim.floorYAt(x);
      TEST_ASSERT_TRUE(fy >= 265 && fy <= 310);
    }

    // Step 3 seconds in each biome and confirm banner fades completely to 0.0f.
    for (int f = 0; f < 95; ++f) {
      sim.step(33);
    }
    TEST_ASSERT_FLOAT_WITHIN(0.001f, 0.0f, sim.tankBannerAlpha());
  }

  // 4) Active tank persists cleanly through save/restore round-trip!
  sim.setTank(TankBiomeId::AbyssalTrench, true);
  const AquariumSaveData saved = sim.exportSaveData();
  TEST_ASSERT_TRUE(isSaveDataValid(saved));
  TEST_ASSERT_EQUAL_UINT8(static_cast<uint8_t>(TankBiomeId::AbyssalTrench), saved.active_tank_id);

  AquariumSim restored;
  TEST_ASSERT_TRUE(restored.initFromSave(saved, 555u, 150));
  TEST_ASSERT_EQUAL_UINT8(static_cast<uint8_t>(TankBiomeId::AbyssalTrench),
                          static_cast<uint8_t>(restored.activeTank()));
  TEST_ASSERT_EQUAL_UINT8(static_cast<uint8_t>(SpeciesId::LanternAngler),
                          static_cast<uint8_t>(restored.fishes()[0].species));
}

// Security — Legacy v1 -> v2 NVS save migration and CRC32 touch calibration integrity checks
void test_security_v1_migration_and_touch_cal_crc() {
  // 1) Valid legacy v1 save migrates cleanly to v2 without losing counters or brightness.
  AquariumSaveDataV1 v1{};
  v1.schema_version = 1;
  v1.backlight_level = 132;
  v1.active_fish_count = 2;
  v1.total_feeds = 42;
  v1.pellets_eaten = 128;
  v1.unlocked_species_mask = 0x3u;
  v1.active_species[0] = static_cast<uint8_t>(SpeciesId::NeonDrift);
  v1.active_species[1] = static_cast<uint8_t>(SpeciesId::EmberTetra);
  v1.crc32 = computeSaveV1Crc32(v1);

  AquariumSaveData migrated{};
  TEST_ASSERT_TRUE(migrateSaveV1ToV2(v1, migrated));
  TEST_ASSERT_TRUE(isSaveDataValid(migrated));
  TEST_ASSERT_EQUAL_UINT16(config::SAVE_SCHEMA_VERSION, migrated.schema_version);
  TEST_ASSERT_EQUAL_UINT8(132, migrated.backlight_level);
  TEST_ASSERT_EQUAL_UINT32(42u, migrated.total_feeds);
  TEST_ASSERT_EQUAL_UINT32(128u, migrated.pellets_eaten);
  TEST_ASSERT_EQUAL_UINT8(0u, migrated.active_tank_id);

  // Corrupt v1 save must be rejected.
  v1.total_feeds = 9999u;
  TEST_ASSERT_FALSE(migrateSaveV1ToV2(v1, migrated));

  // 2) Valid 4-corner touch calibration passes CRC32 & span checks; tampered/degenerate fails.
  const uint16_t good_cal[8] = {280, 3820, 290, 270, 3810, 3800, 3820, 260};
  TouchCalRecord rec = makeTouchCalRecord(good_cal);
  TEST_ASSERT_TRUE(isTouchCalRecordValid(rec));

  TouchCalRecord tampered = rec;
  tampered.cal[0] = 300;
  TEST_ASSERT_FALSE(isTouchCalRecordValid(tampered));

  const uint16_t zero_cal[8] = {0, 0, 0, 0, 0, 0, 0, 0};
  TEST_ASSERT_FALSE(isTouchCalRecordValid(makeTouchCalRecord(zero_cal)));

  const uint16_t overflow_cal[8] = {5000, 3800, 300, 300, 3800, 3800, 3800, 300};
  TEST_ASSERT_FALSE(isTouchCalRecordValid(makeTouchCalRecord(overflow_cal)));
}

// Behavior — 10 biomes, 20 species (RoyalAngel & Swordtail), v2 upgrade compatibility & random fireflies
void test_new_biomes_new_breeds_and_random_fireflies() {
  TEST_ASSERT_EQUAL_UINT32(10u, static_cast<uint32_t>(kTankCount));
  TEST_ASSERT_EQUAL_UINT32(20u, static_cast<uint32_t>(kSpeciesCount));

  AquariumSim sim;
  sim.init(778899u, 150);

  // Verify the 4 new Melancholy Tide environments and their native pairs
  TEST_ASSERT_TRUE(sim.setTank(TankBiomeId::MidnightPier, true));
  TEST_ASSERT_EQUAL_UINT8(static_cast<uint8_t>(SpeciesId::RoyalEmberAngel),
                          static_cast<uint8_t>(sim.fishes()[0].species));
  TEST_ASSERT_EQUAL_UINT8(static_cast<uint8_t>(FishBreedStyle::RoyalAngel),
                          static_cast<uint8_t>(getSpeciesDef(sim.fishes()[0].species).breed_style));

  TEST_ASSERT_TRUE(sim.setTank(TankBiomeId::SunkenRuins, true));
  TEST_ASSERT_EQUAL_UINT8(static_cast<uint8_t>(SpeciesId::SapphireSwordtail),
                          static_cast<uint8_t>(sim.fishes()[0].species));
  TEST_ASSERT_EQUAL_UINT8(static_cast<uint8_t>(FishBreedStyle::Swordtail),
                          static_cast<uint8_t>(getSpeciesDef(sim.fishes()[0].species).breed_style));

  TEST_ASSERT_TRUE(sim.setTank(TankBiomeId::ToriiShrine, true));
  TEST_ASSERT_TRUE(sim.setTank(TankBiomeId::CoastalCliffs, true));

  // Verify manual + organic random firefly effect spawns, stays bounded, marks dirty tiles, and fades out
  TEST_ASSERT_EQUAL_UINT8(0u, sim.activeFireflyCount());
  const uint8_t spawned = sim.triggerFireflies(5);
  TEST_ASSERT_EQUAL_UINT8(5u, spawned);
  TEST_ASSERT_EQUAL_UINT8(5u, sim.activeFireflyCount());

  uint16_t tiles[config::TILE_ROWS]{};
  sim.computeDirtyTiles(tiles, false, false);
  bool any_dirty = false;
  for (uint8_t r = 0; r < config::TILE_ROWS; ++r) {
    if (tiles[r] != 0u) any_dirty = true;
  }
  TEST_ASSERT_TRUE(any_dirty);

  // Step 16 seconds: fireflies move inside tank bounds and new random waves/strays keep arriving safely
  for (int f = 0; f < 480; ++f) {
    sim.step(33);
    for (uint8_t i = 0; i < config::MAX_FIREFLIES; ++i) {
      const Firefly& ff = sim.fireflies()[i];
      if (!ff.active) continue;
      TEST_ASSERT_TRUE(ff.x >= 8.0f && ff.x <= static_cast<float>(config::TANK_WIDTH - 8));
      TEST_ASSERT_TRUE(ff.y >= 4.0f && ff.y <= static_cast<float>(config::SUBSTRATE_TOP_Y));
    }
  }
  TEST_ASSERT_TRUE(sim.activeFireflyCount() <= config::MAX_FIREFLIES);

  // Verify pre-rc.15 legacy v2 save (with only old starter bits) loads cleanly without losing progress
  AquariumSaveData legacy_v2{};
  legacy_v2.schema_version = config::SAVE_SCHEMA_VERSION;
  legacy_v2.backlight_level = 142;
  legacy_v2.active_fish_count = 2;
  legacy_v2.active_tank_id = static_cast<uint8_t>(TankBiomeId::ZenKoiPond);
  legacy_v2.total_feeds = 19;
  legacy_v2.pellets_eaten = 57;
  legacy_v2.unlocked_species_mask = 0x3FF3u;  // rc.14 starter mask (bits 0,1,4..13)
  legacy_v2.active_species[0] = static_cast<uint8_t>(SpeciesId::KohakuKoi);
  legacy_v2.active_species[1] = static_cast<uint8_t>(SpeciesId::YamabukiKoi);
  legacy_v2.crc32 = computeSaveCrc32(legacy_v2);
  TEST_ASSERT_TRUE(isSaveDataValid(legacy_v2));

  AquariumSim upgraded;
  TEST_ASSERT_TRUE(upgraded.initFromSave(legacy_v2, 321u, 150));
  TEST_ASSERT_EQUAL_UINT32(19u, upgraded.totalFeeds());
  TEST_ASSERT_TRUE(upgraded.isSpeciesUnlocked(SpeciesId::RoyalEmberAngel));
  TEST_ASSERT_TRUE(upgraded.isSpeciesUnlocked(SpeciesId::SapphireSwordtail));
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_boot_initializes_starter_fauna);
  RUN_TEST(test_feeding_spawns_falling_pellets_and_fish_eats);
  RUN_TEST(test_uneaten_pellets_dissolve_cleanly);
  RUN_TEST(test_pellet_pool_bounded_under_spam);
  RUN_TEST(test_touch_filter_zones_debounce_and_fault_rejection);
  RUN_TEST(test_save_roundtrip_corruption_recovery_and_unlock);
  RUN_TEST(test_feed_alignment_and_dirty_tile_grid);
  RUN_TEST(test_passing_visitors_and_crawlers_lifecycle_and_rarity);
  RUN_TEST(test_affectionate_couple_baby_lifecycle_shells_and_swim_paces);
  RUN_TEST(test_surface_kiss_mouth_bubbles_and_living_motes);
  RUN_TEST(test_left_edge_brightness_swipe_and_hud_fade);
  RUN_TEST(test_six_aquariums_breeds_horizontal_swipe_and_banner_fade);
  RUN_TEST(test_security_v1_migration_and_touch_cal_crc);
  RUN_TEST(test_new_biomes_new_breeds_and_random_fireflies);
  RUN_TEST(test_endurance_and_large_dt_clamping);
  return UNITY_END();
}
