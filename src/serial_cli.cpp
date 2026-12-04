#include "serial_cli.h"

#include <Arduino.h>

#include <cstdio>
#include <cstdlib>
#include <cstring>

#include "aquarium_catalog.h"
#include "board_config.h"

namespace hw {

namespace {

// Security — Strict bounded integer parser rejecting garbage/overflow instead of silent atoi() 0.
bool parseIntSafe(const char* str, int min_val, int max_val, int& out_val) {
  if (str == nullptr || *str == '\0') {
    return false;
  }
  char* end = nullptr;
  const long val = std::strtol(str, &end, 10);
  if (end == str || (*end != '\0' && *end != ' ')) {
    return false;
  }
  if (val < min_val || val > max_val) {
    return false;
  }
  out_val = static_cast<int>(val);
  return true;
}

}  // namespace

void SerialCli::poll(aquarium::AquariumSim& sim, const aquarium::TouchFilter& touch_filter,
                     uint32_t fps_x10, uint32_t free_heap, CliActions& out_actions) {
  out_actions = CliActions{};
  while (Serial.available() > 0) {
    const int ch = Serial.read();
    if (ch < 0) {
      break;
    }
    if (ch == '\r' || ch == '\n') {
      if (len_ > 0) {
        buf_[len_] = '\0';
        handleLine(buf_, sim, touch_filter, fps_x10, free_heap, out_actions);
        len_ = 0;
      }
      continue;
    }
    // Security — Discard non-printable control characters cleanly.
    if (ch < 0x20 || ch > 0x7E) {
      continue;
    }
    if (len_ + 1 < kBufSize) {
      buf_[len_++] = static_cast<char>(ch);
    } else {
      len_ = 0;
      Serial.println(F("[cli] error: command too long"));
    }
  }
}

void SerialCli::printHelp() {
  Serial.println(F("Pixel Pond CLI commands:"));
  Serial.println(F("  status            - print firmware, tank, FPS, heap, fish, pellets, counters"));
  Serial.println(F("  tank <0-9>        - switch aquarium (0..5 classic, 6=pier, 7=torii, 8=ruins, 9=cliffs)"));
  Serial.println(F("  next              - advance to next aquarium biome (same as horizontal swipe)"));
  Serial.println(F("  feed [x]          - drop food cluster at optional X (default 240)"));
  Serial.println(F("  tap <x> <y>       - simulate water tap at (x, y)"));
  Serial.println(F("  bright <8-255>    - set PWM backlight brightness (also left-edge swipe)"));
  Serial.println(F("  cal               - run interactive 4-corner touch calibration"));
  Serial.println(F("  unlock <0-19>     - unlock species locally (marketplace hook test)"));
  Serial.println(F("  add <0-19>        - add unlocked species fish to tank"));
  Serial.println(F("  visit [0-2]       - summon passing visitor (0=minnows, 1=jelly, 2=manta)"));
  Serial.println(F("  crawl [0-1]       - summon bottom crawler (0=crab, 1=shrimp)"));
  Serial.println(F("  fireflies         - summon a random glowing nocturnal firefly drift"));
  Serial.println(F("  baby              - hatch a distinct-color child fish between the couple"));
  Serial.println(F("  surface           - send a couple fish up to kiss the water surface & bubble"));
  Serial.println(F("  dance             - trigger a graceful couple reunion carousel dance"));
  Serial.println(F("  current [-1..1]   - trigger gradual bottom tide surge to drift seashells"));
  Serial.println(F("  reset_save        - clear NVS tank state and restore starter defaults"));
}

void SerialCli::printStatus(const aquarium::AquariumSim& sim,
                            const aquarium::TouchFilter& touch_filter, uint32_t fps_x10,
                            uint32_t free_heap) {
  const aquarium::TankThemeDef& theme = aquarium::getTankThemeDef(sim.activeTank());
  Serial.printf("[status] ver=%s tank=%u(%s) fps=%lu.%lu heap=%lu fish=%u baby=%u shells=%u "
                "visitors=%u crawler=%u fireflies=%u pellets=%u bubbles=%u feeds=%lu eaten=%lu "
                "bright=%u mask=0x%lX rejected_touch=%lu\n",
                AQUARIUM_VERSION,
                static_cast<unsigned>(sim.activeTank()),
                theme.slug,
                static_cast<unsigned long>(fps_x10 / 10),
                static_cast<unsigned long>(fps_x10 % 10),
                static_cast<unsigned long>(free_heap),
                static_cast<unsigned>(sim.activeFishCount()),
                static_cast<unsigned>(sim.baby().stage),
                static_cast<unsigned>(sim.activeShellCount()),
                static_cast<unsigned>(sim.activeVisitorCount()),
                static_cast<unsigned>(sim.crawler().active ? 1 : 0),
                static_cast<unsigned>(sim.activeFireflyCount()),
                static_cast<unsigned>(sim.activePelletCount()),
                static_cast<unsigned>(sim.activeBubbleCount()),
                static_cast<unsigned long>(sim.totalFeeds()),
                static_cast<unsigned long>(sim.pelletsEaten()),
                static_cast<unsigned>(sim.backlightLevel()),
                static_cast<unsigned long>(sim.unlockedSpeciesMask()),
                static_cast<unsigned long>(touch_filter.rejectedSampleCount()));
}

void SerialCli::handleLine(const char* line, aquarium::AquariumSim& sim,
                           const aquarium::TouchFilter& touch_filter, uint32_t fps_x10,
                           uint32_t free_heap, CliActions& out_actions) {
  if (std::strcmp(line, "help") == 0) {
    printHelp();
    return;
  }
  if (std::strcmp(line, "status") == 0) {
    printStatus(sim, touch_filter, fps_x10, free_heap);
    return;
  }
  if (std::strcmp(line, "next") == 0) {
    sim.nextTank();
    out_actions.request_save_now = true;
    const aquarium::TankThemeDef& theme = aquarium::getTankThemeDef(sim.activeTank());
    Serial.printf("[cli] switched to tank %u (%s)\n", static_cast<unsigned>(sim.activeTank()),
                  theme.display_name);
    return;
  }
  if (std::strncmp(line, "tank ", 5) == 0) {
    int id = 0;
    if (parseIntSafe(line + 5, 0, static_cast<int>(aquarium::kTankCount) - 1, id)) {
      sim.setTank(static_cast<aquarium::TankBiomeId>(id), true);
      out_actions.request_save_now = true;
      const aquarium::TankThemeDef& theme = aquarium::getTankThemeDef(sim.activeTank());
      Serial.printf("[cli] switched to tank %d (%s)\n", id, theme.display_name);
    } else {
      Serial.println(F("[cli] usage: tank <0-9>"));
    }
    return;
  }
  if (std::strcmp(line, "fireflies") == 0) {
    const uint8_t spawned = sim.triggerFireflies(0);
    Serial.printf("[cli] summoned %u fireflies (active=%u)\n", static_cast<unsigned>(spawned),
                  static_cast<unsigned>(sim.activeFireflyCount()));
    return;
  }
  if (std::strcmp(line, "cal") == 0) {
    out_actions.request_calibrate = true;
    Serial.println(F("[cli] starting touch calibration"));
    return;
  }
  if (std::strcmp(line, "reset_save") == 0) {
    out_actions.request_reset_save = true;
    Serial.println(F("[cli] resetting NVS state to starter defaults"));
    return;
  }
  if (std::strcmp(line, "baby") == 0) {
    if (sim.triggerBaby()) {
      Serial.printf("[cli] hatched child fish (color=%u)\n",
                    static_cast<unsigned>(sim.baby().color_index));
    } else {
      Serial.println(F("[cli] child fish already active"));
    }
    return;
  }
  if (std::strcmp(line, "surface") == 0) {
    if (sim.triggerSurfaceKiss(-1)) {
      Serial.println(F("[cli] fish rising to kiss water surface"));
    } else {
      Serial.println(F("[cli] no fish available for surface kiss"));
    }
    return;
  }
  if (std::strcmp(line, "dance") == 0) {
    if (sim.triggerCarousel()) {
      Serial.println(F("[cli] couple started graceful reunion carousel"));
    } else {
      Serial.println(F("[cli] couple busy (feeding/surface/already dancing)"));
    }
    return;
  }
  if (std::strncmp(line, "current", 7) == 0) {
    float strength = 0.85f;
    if (line[7] == ' ') {
      char* end = nullptr;
      const float parsed = std::strtof(line + 8, &end);
      if (end != line + 8 && parsed >= -1.0f && parsed <= 1.0f) {
        strength = parsed;
      } else {
        Serial.println(F("[cli] usage: current [-1.0..1.0]"));
        return;
      }
    }
    sim.triggerFloorCurrent(strength);
    Serial.printf("[cli] gradual floor tide triggered (cur=%.2f)\n",
                  static_cast<double>(sim.floorCurrent()));
    return;
  }
  if (std::strncmp(line, "visit", 5) == 0) {
    int kind = -1;
    if (line[5] == ' ' && !parseIntSafe(line + 6, 0, 2, kind)) {
      Serial.println(F("[cli] usage: visit [0-2]"));
      return;
    }
    if (sim.triggerVisitor(static_cast<int8_t>(kind))) {
      Serial.println(F("[cli] spawned passing visitor"));
    } else {
      Serial.println(F("[cli] visitor already active"));
    }
    return;
  }
  if (std::strncmp(line, "crawl", 5) == 0) {
    int kind = -1;
    if (line[5] == ' ' && !parseIntSafe(line + 6, 0, 1, kind)) {
      Serial.println(F("[cli] usage: crawl [0-1]"));
      return;
    }
    if (sim.triggerCrawler(static_cast<int8_t>(kind))) {
      Serial.println(F("[cli] spawned bottom crawler"));
    } else {
      Serial.println(F("[cli] crawler already active"));
    }
    return;
  }
  if (std::strncmp(line, "feed", 4) == 0) {
    int x = config::TANK_WIDTH / 2;
    if (line[4] == ' ' && !parseIntSafe(line + 5, 0, config::TANK_WIDTH - 1, x)) {
      Serial.println(F("[cli] usage: feed [0-479]"));
      return;
    }
    const uint8_t n = sim.feedAt(static_cast<int16_t>(x), 30);
    Serial.printf("[cli] dropped %u pellets at x=%d\n", static_cast<unsigned>(n), x);
    return;
  }
  if (std::strncmp(line, "tap ", 4) == 0) {
    int x = 0, y = 0;
    if (std::sscanf(line + 4, "%d %d", &x, &y) == 2 &&
        x >= 0 && x < config::TANK_WIDTH && y >= 0 && y < config::TANK_HEIGHT) {
      if (y <= config::FEED_ZONE_MAX_Y) {
        const uint8_t n = sim.feedAt(static_cast<int16_t>(x), static_cast<int16_t>(y));
        Serial.printf("[cli] upper tap (%d,%d) -> %u pellets\n", x, y, static_cast<unsigned>(n));
      } else {
        sim.tapWaterAt(static_cast<int16_t>(x), static_cast<int16_t>(y));
        Serial.printf("[cli] lower tap (%d,%d) -> ripple\n", x, y);
      }
      return;
    }
    Serial.println(F("[cli] usage: tap <0-479> <0-319>"));
    return;
  }
  if (std::strncmp(line, "bright ", 7) == 0) {
    int val = 0;
    if (!parseIntSafe(line + 7, board::BACKLIGHT_MIN, board::BACKLIGHT_MAX, val)) {
      Serial.printf("[cli] usage: bright <%u-%u>\n", static_cast<unsigned>(board::BACKLIGHT_MIN),
                    static_cast<unsigned>(board::BACKLIGHT_MAX));
      return;
    }
    out_actions.backlight_changed = true;
    out_actions.new_backlight = static_cast<uint8_t>(val);
    Serial.printf("[cli] backlight=%d\n", val);
    return;
  }
  if (std::strncmp(line, "unlock ", 7) == 0) {
    int id = 0;
    if (parseIntSafe(line + 7, 0, static_cast<int>(aquarium::kSpeciesCount) - 1, id)) {
      sim.unlockSpecies(static_cast<aquarium::SpeciesId>(id));
      out_actions.request_save_now = true;
      Serial.printf("[cli] unlocked species %d\n", id);
    } else {
      Serial.println(F("[cli] invalid species id (0-19)"));
    }
    return;
  }
  if (std::strncmp(line, "add ", 4) == 0) {
    int id = 0;
    if (parseIntSafe(line + 4, 0, static_cast<int>(aquarium::kSpeciesCount) - 1, id)) {
      const bool ok = sim.addFish(static_cast<aquarium::SpeciesId>(id));
      if (ok) {
        out_actions.request_save_now = true;
        Serial.printf("[cli] added species %d (fish=%u)\n", id,
                      static_cast<unsigned>(sim.activeFishCount()));
      } else {
        Serial.println(F("[cli] cannot add (species locked or tank full)"));
      }
    } else {
      Serial.println(F("[cli] invalid species id (0-19)"));
    }
    return;
  }

  Serial.println(F("[cli] unknown command (type 'help')"));
}

}  // namespace hw
