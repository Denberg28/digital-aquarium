#pragma once

#include <cstdint>

#include "aquarium_sim.h"
#include "touch_filter.h"

namespace hw {

// Diagnostics — Action flags requested by the non-blocking Serial CLI (115200 baud)
struct CliActions {
  bool request_calibrate = false;
  bool request_reset_save = false;
  bool request_save_now = false;
  bool backlight_changed = false;
  uint8_t new_backlight = 190;
};

// Diagnostics — Non-blocking Serial CLI for hardware verification and HIL testing
// Commands: help, status, feed [x], tap <x> <y>, bright <20-255>, cal, unlock <id>, add <id>, reset_save
class SerialCli {
 public:
  void poll(aquarium::AquariumSim& sim, const aquarium::TouchFilter& touch_filter,
            uint32_t fps_x10, uint32_t free_heap, CliActions& out_actions);

 private:
  void handleLine(const char* line, aquarium::AquariumSim& sim,
                  const aquarium::TouchFilter& touch_filter, uint32_t fps_x10,
                  uint32_t free_heap, CliActions& out_actions);
  void printStatus(const aquarium::AquariumSim& sim, const aquarium::TouchFilter& touch_filter,
                   uint32_t fps_x10, uint32_t free_heap);
  void printHelp();

  static constexpr uint8_t kBufSize = 64;
  char buf_[kBufSize]{};
  uint8_t len_ = 0;
};

}  // namespace hw
