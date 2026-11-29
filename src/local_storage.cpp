#include "local_storage.h"

#include <Preferences.h>

namespace hw {

namespace {

constexpr const char* kNamespace = "aquarium";
constexpr const char* kStateKeyV1 = "state_v1";
constexpr const char* kStateKeyV2 = "state_v2";
constexpr const char* kTouchCalKeyV1 = "tcal_v1";
constexpr const char* kTouchCalKeyV2 = "tcal_v2";

Preferences g_prefs;

}  // namespace

bool LocalStorage::begin() {
  ready_ = g_prefs.begin(kNamespace, false);
  return ready_;
}

bool LocalStorage::loadAquariumState(aquarium::AquariumSaveData& out_data) {
  if (!ready_) {
    return false;
  }

  // Primary path: schema v2 with active_tank_id and IEEE CRC32 integrity check.
  const size_t expected_v2 = sizeof(aquarium::AquariumSaveData);
  if (g_prefs.getBytesLength(kStateKeyV2) == expected_v2) {
    aquarium::AquariumSaveData candidate{};
    if (g_prefs.getBytes(kStateKeyV2, &candidate, expected_v2) == expected_v2 &&
        aquarium::isSaveDataValid(candidate)) {
      out_data = candidate;
      return true;
    }
  }

  // Backward-compatible upgrade path: migrate legacy v1 save cleanly without losing user counters.
  const size_t expected_v1 = sizeof(aquarium::AquariumSaveDataV1);
  if (g_prefs.getBytesLength(kStateKeyV1) == expected_v1) {
    aquarium::AquariumSaveDataV1 legacy{};
    if (g_prefs.getBytes(kStateKeyV1, &legacy, expected_v1) == expected_v1 &&
        aquarium::migrateSaveV1ToV2(legacy, out_data)) {
      saveAquariumState(out_data);
      g_prefs.remove(kStateKeyV1);
      return true;
    }
  }

  return false;
}

bool LocalStorage::saveAquariumState(const aquarium::AquariumSaveData& data) {
  if (!ready_ || !aquarium::isSaveDataValid(data)) {
    return false;
  }
  const size_t written = g_prefs.putBytes(kStateKeyV2, &data, sizeof(data));
  return written == sizeof(data);
}

bool LocalStorage::clearAquariumState() {
  if (!ready_) {
    return false;
  }
  const bool r1 = g_prefs.remove(kStateKeyV1);
  const bool r2 = g_prefs.remove(kStateKeyV2);
  return r1 || r2;
}

bool LocalStorage::loadTouchCalibration(uint16_t out_cal[8]) {
  if (!ready_) {
    return false;
  }
  // Security — Validate CRC32 and non-degenerate ADC span before applying NVS touch calibration.
  const size_t expected_v2 = sizeof(aquarium::TouchCalRecord);
  if (g_prefs.getBytesLength(kTouchCalKeyV2) == expected_v2) {
    aquarium::TouchCalRecord rec{};
    if (g_prefs.getBytes(kTouchCalKeyV2, &rec, expected_v2) == expected_v2 &&
        aquarium::isTouchCalRecordValid(rec)) {
      for (int i = 0; i < 8; ++i) {
        out_cal[i] = rec.cal[i];
      }
      return true;
    }
  }
  return false;
}

bool LocalStorage::saveTouchCalibration(const uint16_t cal[8]) {
  if (!ready_) {
    return false;
  }
  const aquarium::TouchCalRecord rec = aquarium::makeTouchCalRecord(cal);
  if (!aquarium::isTouchCalRecordValid(rec)) {
    return false;
  }
  g_prefs.remove(kTouchCalKeyV1);
  return g_prefs.putBytes(kTouchCalKeyV2, &rec, sizeof(rec)) == sizeof(rec);
}

bool LocalStorage::clearTouchCalibration() {
  if (!ready_) {
    return false;
  }
  const bool r1 = g_prefs.remove(kTouchCalKeyV1);
  const bool r2 = g_prefs.remove(kTouchCalKeyV2);
  return r1 || r2;
}

}  // namespace hw
