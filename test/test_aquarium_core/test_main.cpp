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

  // Valid upper-zone tap fires once after TOUCH_DEBOUNCE_MS and does not re-fire while held.
  filter.update(true, 210, 60, 300);
  ev = filter.update(true, 212, 62, 300 + config::TOUCH_DEBOUNCE_MS);
  TEST_ASSERT_EQUAL_UINT8(static_cast<uint8_t>(TouchAction::FeedUpperZone),
                          static_cast<uint8_t>(ev.action));

  // Holding past cooldown must still NOT spam feed until finger releases.
  ev = filter.update(true, 212, 62, 300 + config::TOUCH_DEBOUNCE_MS + config::FEED_TAP_COOLDOWN_MS + 50);
  TEST_ASSERT_EQUAL_UINT8(static_cast<uint8_t>(TouchAction::None), static_cast<uint8_t>(ev.action));

  // Release then re-tap immediately inside cooldown must be blocked.
  const uint32_t first_fire_ms = 300 + config::TOUCH_DEBOUNCE_MS;
  filter.update(false, 0, 0, first_fire_ms + 50);
  filter.update(true, 180, 50, first_fire_ms + 60);
  ev = filter.update(true, 180, 50, first_fire_ms + 60 + config::TOUCH_DEBOUNCE_MS);
  TEST_ASSERT_EQUAL_UINT8(static_cast<uint8_t>(TouchAction::None), static_cast<uint8_t>(ev.action));

  // Release then tap lower tank zone -> RippleLowerTank.
  filter.update(false, 0, 0, 1000);
  filter.update(true, 300, 220, 1100);
  ev = filter.update(true, 300, 220, 1100 + config::TOUCH_DEBOUNCE_MS);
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

  // Every active fish must remain finite and within glass margins.
  for (uint8_t i = 0; i < config::MAX_FISH; ++i) {
    const Fish& f = sim.fishes()[i];
    if (!f.active) {
      continue;
    }
    TEST_ASSERT_FALSE(std::isnan(f.x));
    TEST_ASSERT_FALSE(std::isnan(f.y));
    TEST_ASSERT_TRUE(f.x >= config::FISH_MARGIN_X - 0.1f);
    TEST_ASSERT_TRUE(f.x <= config::TANK_WIDTH - config::FISH_MARGIN_X + 0.1f);
    TEST_ASSERT_TRUE(f.y >= config::FISH_MIN_Y - 0.1f);
    TEST_ASSERT_TRUE(f.y <= config::FISH_MAX_Y + 0.1f);
  }

  // Dirty-band mask must always be non-zero and fit within BAND_COUNT bits.
  const uint16_t mask = sim.computeDirtyBandMask();
  TEST_ASSERT_TRUE(mask != 0u);
  TEST_ASSERT_EQUAL_UINT16(0u, mask & static_cast<uint16_t>(~((1u << config::BAND_COUNT) - 1u)));
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_boot_initializes_starter_fauna);
  RUN_TEST(test_feeding_spawns_falling_pellets_and_fish_eats);
  RUN_TEST(test_uneaten_pellets_dissolve_cleanly);
  RUN_TEST(test_pellet_pool_bounded_under_spam);
  RUN_TEST(test_touch_filter_zones_debounce_and_fault_rejection);
  RUN_TEST(test_save_roundtrip_corruption_recovery_and_unlock);
  RUN_TEST(test_endurance_and_large_dt_clamping);
  return UNITY_END();
}
