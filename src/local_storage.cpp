#include "local_storage.h"

#include <Preferences.h>

namespace hw {

namespace {

constexpr const char* kNamespace = "aquarium";
constexpr const char* kStateKey = "state_v1";
constexpr const char* kTouchCalKey = "tcal_v1";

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
  const size_t expected = sizeof(aquarium::AquariumSaveData);
  if (g_prefs.getBytesLength(kStateKey) != expected) {
    return false;
  }
  aquarium::AquariumSaveData candidate{};
  if (g_prefs.getBytes(kStateKey, &candidate, expected) != expected) {
    return false;
  }
  if (!aquarium::isSaveDataValid(candidate)) {
    return false;
  }
  out_data = candidate;
  return true;
}

bool LocalStorage::saveAquariumState(const aquarium::AquariumSaveData& data) {
  if (!ready_ || !aquarium::isSaveDataValid(data)) {
    return false;
  }
  const size_t written = g_prefs.putBytes(kStateKey, &data, sizeof(data));
  return written == sizeof(data);
}

bool LocalStorage::clearAquariumState() {
  if (!ready_) {
    return false;
  }
  return g_prefs.remove(kStateKey);
}

bool LocalStorage::loadTouchCalibration(uint16_t out_cal[8]) {
  if (!ready_) {
    return false;
  }
  const size_t expected = sizeof(uint16_t) * 8;
  if (g_prefs.getBytesLength(kTouchCalKey) != expected) {
    return false;
  }
  return g_prefs.getBytes(kTouchCalKey, out_cal, expected) == expected;
}

bool LocalStorage::saveTouchCalibration(const uint16_t cal[8]) {
  if (!ready_) {
    return false;
  }
  const size_t expected = sizeof(uint16_t) * 8;
  return g_prefs.putBytes(kTouchCalKey, cal, expected) == expected;
}

bool LocalStorage::clearTouchCalibration() {
  if (!ready_) {
    return false;
  }
  return g_prefs.remove(kTouchCalKey);
}

}  // namespace hw
