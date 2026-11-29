#pragma once

#include <cstdint>

namespace aquarium {

// Input — Classified touch action returned by TouchFilter::update()
enum class TouchAction : uint8_t {
  None = 0,
  FeedUpperZone = 1,   // Tap in upper feeding zone -> drop food pellets
  RippleLowerTank = 2  // Tap below feeding zone -> gentle water ripple
};

struct TouchEvent {
  TouchAction action = TouchAction::None;
  int16_t x = 0;
  int16_t y = 0;
};

// Input — Resistive touch debouncer, noise filter, and feeding-zone classifier
// Rejects out-of-bounds/fault coordinates, filters EMI spikes below TOUCH_DEBOUNCE_MS,
// enforces cooldowns, and requires release before triggering another tap.
class TouchFilter {
 public:
  void reset();

  TouchEvent update(bool pressed, int16_t x, int16_t y, uint32_t now_ms);

  uint32_t rejectedSampleCount() const { return rejected_samples_; }

 private:
  bool pressing_ = false;
  bool fired_this_press_ = false;
  uint32_t press_start_ms_ = 0;
  uint32_t last_feed_ms_ = 0;
  uint32_t last_ripple_ms_ = 0;
  bool has_fired_feed_ = false;
  bool has_fired_ripple_ = false;
  int16_t filtered_x_ = 0;
  int16_t filtered_y_ = 0;
  uint32_t rejected_samples_ = 0;
};

}  // namespace aquarium
