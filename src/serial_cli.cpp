#include "serial_cli.h"

#include <Arduino.h>

#include <cstdio>
#include <cstdlib>
#include <cstring>

#include "aquarium_catalog.h"
#include "board_config.h"

namespace hw {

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
    if (len_ + 1 < kBufSize) {
      buf_[len_++] = static_cast<char>(ch);
    } else {
      // Bounded buffer: discard overly long malformed line cleanly.
      len_ = 0;
      Serial.println(F("[cli] error: command too long"));
    }
  }
}

void SerialCli::printHelp() {
  Serial.println(F("Digital Aquarium CLI commands:"));
  Serial.println(F("  status            - print firmware, FPS, heap, fish, pellets, counters"));
  Serial.println(F("  feed [x]          - drop food cluster at optional X (default 240)"));
  Serial.println(F("  tap <x> <y>       - simulate water tap at (x, y)"));
  Serial.println(F("  bright <8-255>    - set PWM backlight brightness (also left-edge swipe)"));
  Serial.println(F("  cal               - run interactive 4-corner touch calibration"));
  Serial.println(F("  unlock <0-3>      - unlock species locally (marketplace hook test)"));
  Serial.println(F("  add <0-3>         - add unlocked species fish to tank"));
  Serial.println(F("  visit [0-2]       - summon passing visitor (0=minnows, 1=jelly, 2=manta)"));
  Serial.println(F("  crawl [0-1]       - summon bottom crawler (0=crab, 1=shrimp)"));
  Serial.println(F("  baby              - hatch a distinct-color child fish between the couple"));
  Serial.println(F("  surface           - send a couple fish up to kiss the water surface & bubble"));
  Serial.println(F("  dance             - trigger a graceful couple reunion carousel dance"));
  Serial.println(F("  current [-1..1]   - trigger gradual bottom tide surge to drift seashells"));
  Serial.println(F("  reset_save        - clear NVS tank state and restore starter defaults"));
}

void SerialCli::printStatus(const aquarium::AquariumSim& sim,
                            const aquarium::TouchFilter& touch_filter, uint32_t fps_x10,
                            uint32_t free_heap) {
  Serial.printf("[status] ver=%s fps=%lu.%lu heap=%lu fish=%u baby=%u shells=%u visitors=%u "
                "crawler=%u pellets=%u bubbles=%u feeds=%lu eaten=%lu bright=%u mask=0x%lX "
                "rejected_touch=%lu\n",
                AQUARIUM_VERSION,
                static_cast<unsigned long>(fps_x10 / 10),
                static_cast<unsigned long>(fps_x10 % 10),
                static_cast<unsigned long>(free_heap),
                static_cast<unsigned>(sim.activeFishCount()),
                static_cast<unsigned>(sim.baby().stage),
                static_cast<unsigned>(sim.activeShellCount()),
                static_cast<unsigned>(sim.activeVisitorCount()),
                static_cast<unsigned>(sim.crawler().active ? 1 : 0),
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
      strength = static_cast<float>(std::atof(line + 8));
    }
    sim.triggerFloorCurrent(strength);
    Serial.printf("[cli] gradual floor tide triggered (cur=%.2f)\n",
                  static_cast<double>(sim.floorCurrent()));
    return;
  }
  if (std::strncmp(line, "visit", 5) == 0) {
    int8_t kind = -1;
    if (line[5] == ' ') {
      kind = static_cast<int8_t>(std::atoi(line + 6));
    }
    if (sim.triggerVisitor(kind)) {
      Serial.println(F("[cli] spawned passing visitor"));
    } else {
      Serial.println(F("[cli] visitor already active"));
    }
    return;
  }
  if (std::strncmp(line, "crawl", 5) == 0) {
    int8_t kind = -1;
    if (line[5] == ' ') {
      kind = static_cast<int8_t>(std::atoi(line + 6));
    }
    if (sim.triggerCrawler(kind)) {
      Serial.println(F("[cli] spawned bottom crawler"));
    } else {
      Serial.println(F("[cli] crawler already active"));
    }
    return;
  }
  if (std::strncmp(line, "feed", 4) == 0) {
    int x = config::TANK_WIDTH / 2;
    if (line[4] == ' ') {
      x = std::atoi(line + 5);
    }
    const uint8_t n = sim.feedAt(static_cast<int16_t>(x), 30);
    Serial.printf("[cli] dropped %u pellets at x=%d\n", static_cast<unsigned>(n), x);
    return;
  }
  if (std::strncmp(line, "tap ", 4) == 0) {
    int x = 0;
    int y = 0;
    if (std::sscanf(line + 4, "%d %d", &x, &y) == 2) {
      if (y <= config::FEED_ZONE_MAX_Y) {
        const uint8_t n = sim.feedAt(static_cast<int16_t>(x), static_cast<int16_t>(y));
        Serial.printf("[cli] upper tap (%d,%d) -> %u pellets\n", x, y, static_cast<unsigned>(n));
      } else {
        sim.tapWaterAt(static_cast<int16_t>(x), static_cast<int16_t>(y));
        Serial.printf("[cli] lower tap (%d,%d) -> ripple\n", x, y);
      }
      return;
    }
    Serial.println(F("[cli] usage: tap <x> <y>"));
    return;
  }
  if (std::strncmp(line, "bright ", 7) == 0) {
    int val = std::atoi(line + 7);
    if (val < board::BACKLIGHT_MIN) {
      val = board::BACKLIGHT_MIN;
    } else if (val > board::BACKLIGHT_MAX) {
      val = board::BACKLIGHT_MAX;
    }
    out_actions.backlight_changed = true;
    out_actions.new_backlight = static_cast<uint8_t>(val);
    Serial.printf("[cli] backlight=%d\n", val);
    return;
  }
  if (std::strncmp(line, "unlock ", 7) == 0) {
    const int id = std::atoi(line + 7);
    if (id >= 0 && aquarium::isValidSpeciesId(static_cast<uint8_t>(id))) {
      sim.unlockSpecies(static_cast<aquarium::SpeciesId>(id));
      out_actions.request_save_now = true;
      Serial.printf("[cli] unlocked species %d\n", id);
    } else {
      Serial.println(F("[cli] invalid species id (0-3)"));
    }
    return;
  }
  if (std::strncmp(line, "add ", 4) == 0) {
    const int id = std::atoi(line + 4);
    if (id >= 0 && aquarium::isValidSpeciesId(static_cast<uint8_t>(id))) {
      const bool ok = sim.addFish(static_cast<aquarium::SpeciesId>(id));
      if (ok) {
        out_actions.request_save_now = true;
        Serial.printf("[cli] added species %d (fish=%u)\n", id,
                      static_cast<unsigned>(sim.activeFishCount()));
      } else {
        Serial.println(F("[cli] cannot add (species locked or tank full)"));
      }
    } else {
      Serial.println(F("[cli] invalid species id (0-3)"));
    }
    return;
  }

  Serial.println(F("[cli] unknown command (type 'help')"));
}

}  // namespace hw
