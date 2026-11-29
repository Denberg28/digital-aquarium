#include "touch_filter.h"

#include <algorithm>

#include "aquarium_config.h"

namespace aquarium {

namespace {

bool isWithinScreenBounds(int16_t x, int16_t y) {
  return x >= 0 && x < config::TANK_WIDTH && y >= 0 && y < config::TANK_HEIGHT;
}

}  // namespace

int16_t TouchFilter::median3(int16_t a, int16_t b, int16_t c) {
  if (a > b) std::swap(a, b);
  if (b > c) std::swap(b, c);
  if (a > b) std::swap(a, b);
  return b;
}

void TouchFilter::reset() {
  pressing_ = false;
  fired_this_press_ = false;
  stable_count_ = 0;
  press_start_ms_ = 0;
  last_feed_ms_ = 0;
  last_ripple_ms_ = 0;
  has_fired_feed_ = false;
  has_fired_ripple_ = false;
  rejected_samples_ = 0;
}

TouchEvent TouchFilter::update(bool pressed, int16_t x, int16_t y, uint32_t now_ms) {
  TouchEvent ev{};

  if (!pressed) {
    pressing_ = false;
    fired_this_press_ = false;
    stable_count_ = 0;
    return ev;
  }

  // Reject out-of-range or saturated ADC samples without latching a phantom tap.
  if (!isWithinScreenBounds(x, y)) {
    ++rejected_samples_;
    return ev;
  }

  if (!pressing_) {
    // Discard sample #0 on initial resistive touchdown (high contact resistance jump).
    pressing_ = true;
    fired_this_press_ = false;
    stable_count_ = 0;
    press_start_ms_ = now_ms;
    return ev;
  }

  if (fired_this_press_) {
    return ev;
  }

  // Collect rolling window of up to 3 post-touchdown samples for median stability.
  if (stable_count_ < 3) {
    samples_x_[stable_count_] = x;
    samples_y_[stable_count_] = y;
    ++stable_count_;
  } else {
    samples_x_[0] = samples_x_[1];
    samples_x_[1] = samples_x_[2];
    samples_x_[2] = x;
    samples_y_[0] = samples_y_[1];
    samples_y_[1] = samples_y_[2];
    samples_y_[2] = y;
  }

  if (static_cast<uint32_t>(now_ms - press_start_ms_) < config::TOUCH_DEBOUNCE_MS) {
    return ev;
  }

  int16_t resolved_x = x;
  int16_t resolved_y = y;
  if (stable_count_ >= 3) {
    resolved_x = median3(samples_x_[0], samples_x_[1], samples_x_[2]);
    resolved_y = median3(samples_y_[0], samples_y_[1], samples_y_[2]);
  } else if (stable_count_ == 2) {
    resolved_x = static_cast<int16_t>((static_cast<int32_t>(samples_x_[0]) + samples_x_[1]) / 2);
    resolved_y = static_cast<int16_t>((static_cast<int32_t>(samples_y_[0]) + samples_y_[1]) / 2);
  }

  // Classify upper feeding zone vs lower ambient tank interaction.
  if (resolved_y <= config::FEED_ZONE_MAX_Y) {
    if (!has_fired_feed_ ||
        static_cast<uint32_t>(now_ms - last_feed_ms_) >= config::FEED_TAP_COOLDOWN_MS) {
      ev.action = TouchAction::FeedUpperZone;
      ev.x = resolved_x;
      ev.y = resolved_y;
      last_feed_ms_ = now_ms;
      has_fired_feed_ = true;
      fired_this_press_ = true;
    }
  } else {
    if (!has_fired_ripple_ ||
        static_cast<uint32_t>(now_ms - last_ripple_ms_) >= config::RIPPLE_TAP_COOLDOWN_MS) {
      ev.action = TouchAction::RippleLowerTank;
      ev.x = resolved_x;
      ev.y = resolved_y;
      last_ripple_ms_ = now_ms;
      has_fired_ripple_ = true;
      fired_this_press_ = true;
    }
  }

  return ev;
}

}  // namespace aquarium
