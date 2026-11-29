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

// Input — Resistive touch debouncer, drop-first median-of-3 filter, and zone classifier
// Discards the noisy initial resistive touchdown sample, collects stable coordinates,
// rejects out-of-bounds ADC faults, enforces cooldowns, and requires release before re-triggering.
class TouchFilter {
 public:
  void reset();

  TouchEvent update(bool pressed, int16_t x, int16_t y, uint32_t now_ms);

  uint32_t rejectedSampleCount() const { return rejected_samples_; }

 private:
  static int16_t median3(int16_t a, int16_t b, int16_t c);

  bool pressing_ = false;
  bool fired_this_press_ = false;
  uint8_t stable_count_ = 0;
  uint32_t press_start_ms_ = 0;
  uint32_t last_feed_ms_ = 0;
  uint32_t last_ripple_ms_ = 0;
  bool has_fired_feed_ = false;
  bool has_fired_ripple_ = false;
  int16_t samples_x_[3]{};
  int16_t samples_y_[3]{};
  uint32_t rejected_samples_ = 0;
};

}  // namespace aquarium
