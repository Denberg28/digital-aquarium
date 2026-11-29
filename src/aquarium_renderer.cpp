#include "aquarium_renderer.h"

#include <algorithm>
#include <cmath>

#include "aquarium_catalog.h"
#include "aquarium_config.h"

namespace ui {

namespace {

constexpr uint16_t kAllBandsMask = (1u << config::BAND_COUNT) - 1u;

uint8_t channelR(uint32_t rgb) { return static_cast<uint8_t>((rgb >> 16) & 0xFFu); }
uint8_t channelG(uint32_t rgb) { return static_cast<uint8_t>((rgb >> 8) & 0xFFu); }
uint8_t channelB(uint32_t rgb) { return static_cast<uint8_t>(rgb & 0xFFu); }

}  // namespace

uint16_t AquariumRenderer::rgb888To565(uint32_t rgb) {
  const uint16_t r = static_cast<uint16_t>(channelR(rgb) >> 3);
  const uint16_t g = static_cast<uint16_t>(channelG(rgb) >> 2);
  const uint16_t b = static_cast<uint16_t>(channelB(rgb) >> 3);
  return static_cast<uint16_t>((r << 11) | (g << 5) | b);
}

uint16_t AquariumRenderer::blendRgb888To565(uint32_t from_rgb, uint32_t to_rgb, float t) {
  const float u = std::max(0.0f, std::min(1.0f, t));
  const uint8_t r = static_cast<uint8_t>(channelR(from_rgb) + (channelR(to_rgb) - channelR(from_rgb)) * u);
  const uint8_t g = static_cast<uint8_t>(channelG(from_rgb) + (channelG(to_rgb) - channelG(from_rgb)) * u);
  const uint8_t b = static_cast<uint8_t>(channelB(from_rgb) + (channelB(to_rgb) - channelB(from_rgb)) * u);
  return rgb888To565((static_cast<uint32_t>(r) << 16) | (static_cast<uint32_t>(g) << 8) | b);
}

bool AquariumRenderer::begin(hw::AquariumDisplay& display) {
  band_.setColorDepth(16);
  band_.setSwapBytes(false);
  ready_ = (band_.createSprite(config::TANK_WIDTH, config::BAND_HEIGHT) != nullptr);

  // Precompute vertical deep-water gradient lookup table once at boot.
  for (int16_t y = 0; y < config::TANK_HEIGHT; ++y) {
    const float t = static_cast<float>(y) / static_cast<float>(config::TANK_HEIGHT - 1);
    bg_row_colors_[y] = blendRgb888To565(config::COLOR_BG_TOP, config::COLOR_BG_BOTTOM, t);
  }

  prev_dirty_mask_ = kAllBandsMask;
  if (ready_) {
    display.fillScreen(rgb888To565(config::COLOR_BG_BOTTOM));
  }
  return ready_;
}

void AquariumRenderer::invalidateAll() {
  prev_dirty_mask_ = kAllBandsMask;
}

void AquariumRenderer::render(hw::AquariumDisplay& display, const aquarium::AquariumSim& sim) {
  if (!ready_) {
    return;
  }

  const uint16_t curr_dirty = sim.computeDirtyBandMask();
  const uint16_t flush_mask = static_cast<uint16_t>((prev_dirty_mask_ | curr_dirty) & kAllBandsMask);
  prev_dirty_mask_ = curr_dirty;

  display.startWrite();
  for (uint8_t b = 0; b < config::BAND_COUNT; ++b) {
    if ((flush_mask & (1u << b)) == 0u) {
      continue;
    }
    const int16_t band_y = static_cast<int16_t>(b * config::BAND_HEIGHT);
    drawWaterBackdrop(band_y, sim.elapsedSec());
    drawSeaweeds(band_y, sim);
    drawRipples(band_y, sim);
    drawBubbles(band_y, sim);
    drawPellets(band_y, sim);
    drawFishes(band_y, sim);
    band_.pushSprite(&display, 0, band_y);
  }
  display.endWrite();
}

// UI — Water backdrop, animated top shimmer, and subtle floor pebbles
void AquariumRenderer::drawWaterBackdrop(int16_t band_y, float elapsed_sec) {
  for (int16_t row = 0; row < config::BAND_HEIGHT; ++row) {
    const int16_t world_y = band_y + row;
    band_.drawFastHLine(0, row, config::TANK_WIDTH, bg_row_colors_[world_y]);
  }

  // Gentle undulating water surface line near top of tank.
  if (band_y <= config::WATER_SURFACE_Y + 4 &&
      band_y + config::BAND_HEIGHT >= config::WATER_SURFACE_Y - 4) {
    const uint16_t line_col = rgb888To565(config::COLOR_SURFACE_LINE);
    const uint16_t glow_col = rgb888To565(config::COLOR_SURFACE_GLOW);
    int16_t prev_x = 0;
    int16_t prev_y = config::WATER_SURFACE_Y - band_y;
    for (int16_t x = 0; x <= config::TANK_WIDTH; x += 16) {
      const float wave = std::sin(static_cast<float>(x) * 0.025f + elapsed_sec * 1.4f) * 1.6f;
      const int16_t sy = static_cast<int16_t>(config::WATER_SURFACE_Y + wave) - band_y;
      if (x > 0) {
        band_.drawLine(prev_x, prev_y + 1, x, sy + 1, glow_col);
        band_.drawLine(prev_x, prev_y, x, sy, line_col);
      }
      prev_x = x;
      prev_y = sy;
    }
  }

  // Dark minimalist substrate bed at bottom of tank.
  if (band_y + config::BAND_HEIGHT > config::SUBSTRATE_TOP_Y) {
    const int16_t start_row = std::max<int16_t>(0, config::SUBSTRATE_TOP_Y - band_y);
    const uint16_t sub_col = rgb888To565(config::COLOR_SUBSTRATE);
    const uint16_t peb_col = rgb888To565(config::COLOR_PEBBLE);
    band_.fillRect(0, start_row, config::TANK_WIDTH, config::BAND_HEIGHT - start_row, sub_col);
    band_.drawFastHLine(0, start_row, config::TANK_WIDTH, peb_col);

    // Subtle static pebbles along the floor contour.
    constexpr int16_t kPebbleX[] = {44, 152, 268, 318, 442};
    for (int16_t px : kPebbleX) {
      band_.fillEllipse(px, config::SUBSTRATE_TOP_Y + 8 - band_y, 14, 4, peb_col);
    }
  }
}

// UI — Swaying neon emerald kelp fronds along the bottom floor
void AquariumRenderer::drawSeaweeds(int16_t band_y, const aquarium::AquariumSim& sim) {
  const int16_t band_bottom = band_y + config::BAND_HEIGHT;
  const uint16_t glow_col = rgb888To565(config::COLOR_SEAWEED_GLOW);
  const uint16_t core_col = rgb888To565(config::COLOR_SEAWEED_CORE);
  const float t = sim.elapsedSec();

  for (uint8_t i = 0; i < config::MAX_SEAWEED; ++i) {
    const aquarium::Seaweed& sw = sim.seaweeds()[i];
    const int16_t top_y = static_cast<int16_t>(config::SUBSTRATE_TOP_Y - sw.height) - 4;
    if (band_bottom < top_y) {
      continue;
    }

    float prev_x = sw.base_x;
    float prev_y = static_cast<float>(config::SUBSTRATE_TOP_Y + 2);
    const uint8_t segs = sw.segments;

    for (uint8_t s = 1; s <= segs; ++s) {
      const float frac = static_cast<float>(s) / static_cast<float>(segs);
      const float sway = std::sin(t * sw.sway_speed + sw.phase_offset + frac * 2.3f) *
                         sw.sway_amp * frac;
      const float nx = sw.base_x + sway;
      const float ny = static_cast<float>(config::SUBSTRATE_TOP_Y + 2) - sw.height * frac;

      const int16_t x0 = static_cast<int16_t>(prev_x);
      const int16_t y0 = static_cast<int16_t>(prev_y) - band_y;
      const int16_t x1 = static_cast<int16_t>(nx);
      const int16_t y1 = static_cast<int16_t>(ny) - band_y;

      // Soft outer neon halo + crisp emerald center stem.
      band_.drawLine(x0 - 2, y0, x1 - 2, y1, glow_col);
      band_.drawLine(x0 + 2, y0, x1 + 2, y1, glow_col);
      band_.drawLine(x0 - 1, y0, x1 - 1, y1, glow_col);
      band_.drawLine(x0 + 1, y0, x1 + 1, y1, glow_col);
      band_.drawLine(x0, y0, x1, y1, core_col);

      prev_x = nx;
      prev_y = ny;
    }
  }
}

// UI — Expanding water ripples from taps
void AquariumRenderer::drawRipples(int16_t band_y, const aquarium::AquariumSim& sim) {
  const int16_t band_bottom = band_y + config::BAND_HEIGHT;

  for (uint8_t i = 0; i < config::MAX_RIPPLES; ++i) {
    const aquarium::Ripple& r = sim.ripples()[i];
    if (!r.active) {
      continue;
    }
    const int16_t ry = static_cast<int16_t>(r.y);
    const int16_t half_h = static_cast<int16_t>(r.radius * 0.45f) + 3;
    if (ry + half_h < band_y || ry - half_h > band_bottom) {
      continue;
    }

    const float fade = 1.0f - (r.age / r.duration);
    const uint32_t base_col = r.is_feed_splash ? config::COLOR_PELLET_CORE : config::COLOR_RIPPLE;
    const uint16_t col = blendRgb888To565(config::COLOR_BG_TOP, base_col, fade * 0.85f);
    const int16_t rx_rad = static_cast<int16_t>(r.radius);
    const int16_t ry_rad = std::max<int16_t>(2, static_cast<int16_t>(r.radius * 0.35f));
    band_.drawEllipse(static_cast<int16_t>(r.x), ry - band_y, rx_rad, ry_rad, col);
  }
}

// UI — Rising hollow neon bubbles
void AquariumRenderer::drawBubbles(int16_t band_y, const aquarium::AquariumSim& sim) {
  const int16_t band_bottom = band_y + config::BAND_HEIGHT;
  const uint16_t rim_col = rgb888To565(config::COLOR_BUBBLE_RIM);
  const uint16_t inner_col = rgb888To565(config::COLOR_BUBBLE_INNER);

  for (uint8_t i = 0; i < config::MAX_BUBBLES; ++i) {
    const aquarium::Bubble& b = sim.bubbles()[i];
    if (!b.active) {
      continue;
    }
    const int16_t by = static_cast<int16_t>(b.y);
    const int16_t rad = static_cast<int16_t>(b.radius);
    if (by + rad + 1 < band_y || by - rad - 1 > band_bottom) {
      continue;
    }

    const int16_t bx = static_cast<int16_t>(b.x);
    const int16_t ly = by - band_y;
    band_.fillCircle(bx, ly, std::max<int16_t>(1, rad - 1), inner_col);
    band_.drawCircle(bx, ly, rad, rim_col);
    band_.drawPixel(bx - 1, ly - 1, 0xFFFFu);  // Subtle specular glint
  }
}

// UI — Falling glowing amber food pellets
void AquariumRenderer::drawPellets(int16_t band_y, const aquarium::AquariumSim& sim) {
  const int16_t band_bottom = band_y + config::BAND_HEIGHT;

  for (uint8_t i = 0; i < config::MAX_PELLETS; ++i) {
    const aquarium::Pellet& p = sim.pellets()[i];
    if (!p.active) {
      continue;
    }
    const int16_t py = static_cast<int16_t>(p.y);
    const int16_t r = static_cast<int16_t>(p.radius);
    if (py + r + 3 < band_y || py - r - 3 > band_bottom) {
      continue;
    }

    float brightness = 1.0f;
    if (p.on_floor) {
      brightness = std::max(0.15f, 1.0f - (p.floor_age / config::PELLET_FLOOR_TTL_SEC));
    }
    const uint16_t glow_col = blendRgb888To565(config::COLOR_BG_BOTTOM, config::COLOR_PELLET_GLOW, brightness);
    const uint16_t core_col = blendRgb888To565(config::COLOR_BG_BOTTOM, config::COLOR_PELLET_CORE, brightness);

    const int16_t px = static_cast<int16_t>(p.x);
    const int16_t ly = py - band_y;
    band_.drawCircle(px, ly, r + 2, glow_col);
    band_.fillCircle(px, ly, r, core_col);
    band_.drawPixel(px - 1, ly - 1, 0xFFFFu);
  }
}

// UI — Luminous stylized neon fish (inspired by minimalist neon desk aquarium)
void AquariumRenderer::drawFishes(int16_t band_y, const aquarium::AquariumSim& sim) {
  const int16_t band_bottom = band_y + config::BAND_HEIGHT;

  for (uint8_t i = 0; i < config::MAX_FISH; ++i) {
    const aquarium::Fish& fish = sim.fishes()[i];
    if (!fish.active) {
      continue;
    }
    const aquarium::SpeciesDef& def = aquarium::getSpeciesDef(fish.species);
    const int16_t half_h = static_cast<int16_t>(def.body_height_px * 0.9f) + 10;
    const int16_t fy = static_cast<int16_t>(fish.y);
    if (fy + half_h < band_y || fy - half_h > band_bottom) {
      continue;
    }
    drawSingleFish(band_y, fish, sim.elapsedSec());
  }
}

void AquariumRenderer::drawSingleFish(int16_t band_y, const aquarium::Fish& fish, float elapsed_sec) {
  const aquarium::SpeciesDef& def = aquarium::getSpeciesDef(fish.species);
  const float dir = static_cast<float>(fish.facing);
  const int16_t cx = static_cast<int16_t>(fish.x);
  const int16_t cy = static_cast<int16_t>(fish.y) - band_y;

  const uint16_t glow_col = rgb888To565(def.glow_color);
  const uint16_t core_col = (fish.glow_boost > 0.05f)
                                ? blendRgb888To565(def.core_color, 0xFFFFFFu, fish.glow_boost * 0.55f)
                                : rgb888To565(def.core_color);
  const uint16_t accent_col = rgb888To565(def.accent_color);

  const float wag = std::sin(fish.swim_phase) * 4.5f;

  if (fish.species == aquarium::SpeciesId::MoonJelly) {
    // Bioluminescent jellyfish bell + trailing pulsing tentacles.
    const int16_t pulse = static_cast<int16_t>(std::sin(elapsed_sec * 3.0f + fish.swim_phase) * 2.0f);
    band_.drawEllipse(cx, cy - 3, 12 + pulse, 8, glow_col);
    band_.drawEllipse(cx, cy - 3, 10 + pulse, 7, core_col);
    band_.drawFastHLine(cx - 8, cy + 1, 16, accent_col);
    for (int16_t tx = -6; tx <= 6; tx += 4) {
      const int16_t sway = static_cast<int16_t>(std::sin(fish.swim_phase + tx) * 3.0f);
      band_.drawLine(cx + tx, cy + 2, cx + tx + sway, cy + 13, glow_col);
      band_.drawLine(cx + tx, cy + 2, cx + tx + sway / 2, cy + 10, core_col);
    }
    return;
  }

  // Stylized luminous neon rib-fish geometry (`><(((o>` aesthetic in crisp vector strokes).
  const float half_len = def.body_length_px * 0.5f;
  const float half_h = def.body_height_px * 0.5f;

  const int16_t nose_x = static_cast<int16_t>(cx + dir * half_len);
  const int16_t mid_x = static_cast<int16_t>(cx + dir * (half_len * 0.15f));
  const int16_t tail_base_x = static_cast<int16_t>(cx - dir * (half_len * 0.62f));
  const int16_t tail_tip_x = static_cast<int16_t>(cx - dir * (half_len * 1.12f));
  const int16_t tail_wag = static_cast<int16_t>(wag);

  const int16_t top_y = cy - static_cast<int16_t>(half_h);
  const int16_t bot_y = cy + static_cast<int16_t>(half_h);

  // Outer soft glow pass (offset strokes for neon tube bloom without heavy alpha blending).
  band_.drawLine(nose_x, cy - 1, mid_x, top_y - 1, glow_col);
  band_.drawLine(nose_x, cy + 1, mid_x, bot_y + 1, glow_col);
  band_.drawLine(mid_x, top_y - 1, tail_base_x, cy - 2, glow_col);
  band_.drawLine(mid_x, bot_y + 1, tail_base_x, cy + 2, glow_col);
  band_.drawLine(tail_base_x, cy, tail_tip_x, cy - static_cast<int16_t>(half_h * 0.95f) + tail_wag, glow_col);
  band_.drawLine(tail_base_x, cy, tail_tip_x, cy + static_cast<int16_t>(half_h * 0.95f) + tail_wag, glow_col);

  // Crisp luminous neon body contour (upper & lower arcs + animated tail chevron).
  band_.drawLine(nose_x, cy, mid_x, top_y, core_col);
  band_.drawLine(nose_x, cy, mid_x, bot_y, core_col);
  band_.drawLine(mid_x, top_y, tail_base_x, cy, core_col);
  band_.drawLine(mid_x, bot_y, tail_base_x, cy, core_col);

  // Subtle glowing inner body ribs (`(((` motif inspired by the reference tank).
  for (int8_t r = 0; r < 3; ++r) {
    const float frac = 0.25f - static_cast<float>(r) * 0.24f;
    const int16_t rx = static_cast<int16_t>(cx + dir * (half_len * frac));
    const int16_t rh = static_cast<int16_t>(half_h * (0.72f - r * 0.14f));
    band_.drawLine(rx, cy - rh, rx - static_cast<int16_t>(dir * 2.0f), cy, core_col);
    band_.drawLine(rx - static_cast<int16_t>(dir * 2.0f), cy, rx, cy + rh, core_col);
  }

  // Animated waving tail fin.
  const int16_t t_top_y = cy - static_cast<int16_t>(half_h * 0.85f) + tail_wag;
  const int16_t t_bot_y = cy + static_cast<int16_t>(half_h * 0.85f) + tail_wag;
  band_.drawLine(tail_base_x, cy, tail_tip_x, t_top_y, core_col);
  band_.drawLine(tail_base_x, cy, tail_tip_x, t_bot_y, core_col);

  // Bright expressive eye ring near head.
  const int16_t eye_x = static_cast<int16_t>(cx + dir * (half_len * 0.56f));
  const int16_t eye_y = cy - 1;
  band_.drawCircle(eye_x, eye_y, 2, accent_col);
  band_.drawPixel(eye_x, eye_y, 0xFFFFu);
}

void AquariumRenderer::drawCalibrationPrompt(hw::AquariumDisplay& display) {
  display.fillScreen(rgb888To565(config::COLOR_BG_BOTTOM));
  display.setTextColor(rgb888To565(0x3BF4FF), rgb888To565(config::COLOR_BG_BOTTOM));
  display.setTextDatum(lgfx::middle_center);
  display.setTextSize(2);
  display.drawString("Touch Calibration", config::TANK_WIDTH / 2, config::TANK_HEIGHT / 2 - 14);
  display.setTextSize(1);
  display.setTextColor(rgb888To565(0xA8C8D8), rgb888To565(config::COLOR_BG_BOTTOM));
  display.drawString("Tap each illuminated corner arrow firmly with stylus or finger",
                     config::TANK_WIDTH / 2, config::TANK_HEIGHT / 2 + 16);
}

}  // namespace ui
