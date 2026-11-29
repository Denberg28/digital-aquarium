#pragma once

#include <cstdint>

#include "aquarium_types.h"

namespace hw {

// Storage — Local ESP32 NVS persistence for tank state and touch calibration
// Uses Preferences namespace "aquarium". Validates CRC32 on load and falls back cleanly.
class LocalStorage {
 public:
  bool begin();

  bool loadAquariumState(aquarium::AquariumSaveData& out_data);
  bool saveAquariumState(const aquarium::AquariumSaveData& data);
  bool clearAquariumState();

  bool loadTouchCalibration(uint16_t out_cal[8]);
  bool saveTouchCalibration(const uint16_t cal[8]);
  bool clearTouchCalibration();

 private:
  bool ready_ = false;
};

}  // namespace hw
