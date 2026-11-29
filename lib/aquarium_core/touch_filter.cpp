#include "touch_filter.h"

#include "aquarium_config.h"

namespace aquarium {

namespace {

bool isWithinScreenBounds(int16_t x, int16_t y) {
  return x >= 0 && x < config::TANK_WIDTH && y >= 0 && y < config::TANK_HEIGHT;
}

}  // namespace

void TouchFilter::reset() {
  pressing_ = false;
  fired_this_press_ = false;
  press_start_ms_ = 0;
  last_feed_ms_ = 0;
  last_ripple_ms_ = 0;
  has_fired_feed_ = false;
  has_fired_ripple_ = false;
  filtered_x_ = 0;
  filtered_y_ = 0;
  rejected_samples_ = 0;
}

TouchEvent TouchFilter::update(bool pressed, int16_t x, int16_t y, uint32_t now_ms) {
  TouchEvent ev{};

  if (!pressed) {
    pressing_ = false;
    fired_this_press_ = false;
    return ev;
  }

  // Reject out-of-range or saturated ADC samples without latching a phantom tap.
  if (!isWithinScreenBounds(x, y)) {
    ++rejected_samples_;
    return ev;
  }

  if (!pressing_) {
    pressing_ = true;
    fired_this_press_ = false;
    press_start_ms_ = now_ms;
    filtered_x_ = x;
    filtered_y_ = y;
    return ev;
  }

  // Smooth slight resistive jitter while waiting for debounce confirmation.
  filtered_x_ = static_cast<int16_t>((static_cast<int32_t>(filtered_x_) * 3 + x) / 4);
  filtered_y_ = static_cast<int16_t>((static_cast<int32_t>(filtered_y_) * 3 + y) / 4);

  if (fired_this_press_) {
    return ev;
  }

  if (static_cast<uint32_t>(now_ms - press_start_ms_) < config::TOUCH_DEBOUNCE_MS) {
    return ev;
  }

  // Classify upper feeding zone vs lower ambient tank interaction.
  if (filtered_y_ <= config::FEED_ZONE_MAX_Y) {
    if (!has_fired_feed_ ||
        static_cast<uint32_t>(now_ms - last_feed_ms_) >= config::FEED_TAP_COOLDOWN_MS) {
      ev.action = TouchAction::FeedUpperZone;
      ev.x = filtered_x_;
      ev.y = filtered_y_;
      last_feed_ms_ = now_ms;
      has_fired_feed_ = true;
      fired_this_press_ = true;
    }
  } else {
    if (!has_fired_ripple_ ||
        static_cast<uint32_t>(now_ms - last_ripple_ms_) >= config::RIPPLE_TAP_COOLDOWN_MS) {
      ev.action = TouchAction::RippleLowerTank;
      ev.x = filtered_x_;
      ev.y = filtered_y_;
      last_ripple_ms_ = now_ms;
      has_fired_ripple_ = true;
      fired_this_press_ = true;
    }
  }

  return ev;
}

}  // namespace aquarium
