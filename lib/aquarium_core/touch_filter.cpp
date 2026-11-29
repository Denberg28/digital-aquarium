#include "touch_filter.h"

#include <algorithm>
#include <cstdlib>

#include "aquarium_config.h"

namespace aquarium {

namespace {

bool isWithinScreenBounds(int16_t x, int16_t y) {
  return x >= 0 && x < config::TANK_WIDTH && y >= 0 && y < config::TANK_HEIGHT;
}

int16_t clampDragStep(int16_t dy) {
  constexpr int16_t kMaxStep = 24;
  if (dy > kMaxStep) return kMaxStep;
  if (dy < -kMaxStep) return -kMaxStep;
  return dy;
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
  left_zone_pending_ = false;
  brightness_dragging_ = false;
  stable_count_ = 0;
  press_start_ms_ = 0;
  last_feed_ms_ = 0;
  last_ripple_ms_ = 0;
  has_fired_feed_ = false;
  has_fired_ripple_ = false;
  anchor_x_ = 0;
  anchor_y_ = 0;
  last_drag_y_ = 0;
  max_travel_ = 0;
  rejected_samples_ = 0;
}

TouchEvent TouchFilter::classifyTap(int16_t resolved_x, int16_t resolved_y, uint32_t now_ms) {
  TouchEvent ev{};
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

TouchEvent TouchFilter::update(bool pressed, int16_t x, int16_t y, uint32_t now_ms) {
  TouchEvent ev{};

  if (!pressed) {
    // Lift-confirmed tap: if the press met debounce, wasn't a swipe/drag, and didn't wander far,
    // classify cleanly into FeedUpperZone or RippleLowerTank (zero accidental drops during swipes!).
    if (pressing_ && !fired_this_press_ && !brightness_dragging_ && stable_count_ >= 1 &&
        max_travel_ <= config::TANK_TAP_MAX_MOVE_PX &&
        static_cast<uint32_t>(now_ms - press_start_ms_) >= config::TOUCH_DEBOUNCE_MS) {
      int16_t rx = samples_x_[0];
      int16_t ry = samples_y_[0];
      if (stable_count_ >= 3) {
        rx = median3(samples_x_[0], samples_x_[1], samples_x_[2]);
        ry = median3(samples_y_[0], samples_y_[1], samples_y_[2]);
      } else if (stable_count_ == 2) {
        rx = static_cast<int16_t>((static_cast<int32_t>(samples_x_[0]) + samples_x_[1]) / 2);
        ry = static_cast<int16_t>((static_cast<int32_t>(samples_y_[0]) + samples_y_[1]) / 2);
      }
      ev = classifyTap(rx, ry, now_ms);
    }
    pressing_ = false;
    fired_this_press_ = false;
    left_zone_pending_ = false;
    brightness_dragging_ = false;
    stable_count_ = 0;
    max_travel_ = 0;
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
    left_zone_pending_ = false;
    brightness_dragging_ = false;
    stable_count_ = 0;
    max_travel_ = 0;
    press_start_ms_ = now_ms;
    return ev;
  }

  if (fired_this_press_ && !brightness_dragging_) {
    return ev;
  }

  // Collect rolling window of up to 3 post-touchdown samples for median stability.
  if (stable_count_ < 3) {
    samples_x_[stable_count_] = x;
    samples_y_[stable_count_] = y;
    ++stable_count_;
    if (stable_count_ == 1) {
      anchor_x_ = x;
      anchor_y_ = y;
      last_drag_y_ = y;
      left_zone_pending_ = (x <= config::BRIGHTNESS_ZONE_MAX_X);
    }
  } else {
    samples_x_[0] = samples_x_[1];
    samples_x_[1] = samples_x_[2];
    samples_x_[2] = x;
    samples_y_[0] = samples_y_[1];
    samples_y_[1] = samples_y_[2];
    samples_y_[2] = y;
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

  // Active left-edge vertical brightness swipe: emit smooth relative vertical delta.
  if (brightness_dragging_) {
    const int16_t raw_dy = static_cast<int16_t>(last_drag_y_ - resolved_y);
    if (raw_dy != 0) {
      last_drag_y_ = resolved_y;
      ev.action = TouchAction::BrightnessDrag;
      ev.x = resolved_x;
      ev.y = resolved_y;
      ev.delta_y = clampDragStep(raw_dy);
    }
    return ev;
  }

  const int16_t dx = static_cast<int16_t>(resolved_x - anchor_x_);
  const int16_t dy = static_cast<int16_t>(anchor_y_ - resolved_y);  // Positive = upward
  const int16_t abs_dx = static_cast<int16_t>(std::abs(dx));
  const int16_t abs_dy = static_cast<int16_t>(std::abs(dy));
  const int16_t travel = std::max(abs_dx, abs_dy);
  if (travel > max_travel_) {
    max_travel_ = travel;
  }

  if (static_cast<uint32_t>(now_ms - press_start_ms_) < config::TOUCH_DEBOUNCE_MS) {
    return ev;
  }

  // 1) Left-edge vertical drag -> lock into smooth anti-bleed brightness adjustment.
  if (left_zone_pending_ && abs_dy >= config::BRIGHTNESS_SWIPE_THRESHOLD_PX && abs_dy >= abs_dx) {
    brightness_dragging_ = true;
    fired_this_press_ = true;
    last_drag_y_ = resolved_y;
    ev.action = TouchAction::BrightnessDrag;
    ev.x = resolved_x;
    ev.y = resolved_y;
    ev.delta_y = clampDragStep(dy);
    return ev;
  }

  // 2) Horizontal swipe across tank -> cycle through the 6 themed aquariums cleanly!
  if (abs_dx >= config::TANK_SWIPE_THRESHOLD_PX && abs_dx * 10 > abs_dy * 14) {
    fired_this_press_ = true;
    ev.action = (dx < 0) ? TouchAction::SwipeTankNext : TouchAction::SwipeTankPrev;
    ev.x = resolved_x;
    ev.y = resolved_y;
    return ev;
  }

  return ev;
}

}  // namespace aquarium
