#include "aquarium_renderer.h"

#include <esp_heap_caps.h>

#include <algorithm>
#include <cmath>

#include "aquarium_catalog.h"
#include "aquarium_config.h"

namespace ui {

namespace {

constexpr float kTwoPi = 6.28318530f;
constexpr float kRadToLut = 256.0f / kTwoPi;
constexpr uint16_t kAllColsMask = (1u << config::TILE_COLS) - 1u;

uint8_t channelR(uint32_t rgb) { return static_cast<uint8_t>((rgb >> 16) & 0xFFu); }
uint8_t channelG(uint32_t rgb) { return static_cast<uint8_t>((rgb >> 8) & 0xFFu); }
uint8_t channelB(uint32_t rgb) { return static_cast<uint8_t>(rgb & 0xFFu); }

}  // namespace

AquariumRenderer::~AquariumRenderer() {
  for (int i = 0; i < 2; ++i) {
    if (dma_buf_[i] != nullptr) {
      heap_caps_free(dma_buf_[i]);
      dma_buf_[i] = nullptr;
    }
  }
}

uint16_t AquariumRenderer::rgb888To565(uint32_t rgb) {
  const uint16_t r = static_cast<uint16_t>(channelR(rgb) >> 3);
  const uint16_t g = static_cast<uint16_t>(channelG(rgb) >> 2);
  const uint16_t b = static_cast<uint16_t>(channelB(rgb) >> 3);
  return static_cast<uint16_t>((r << 11) | (g << 5) | b);
}

uint16_t AquariumRenderer::blendRgb888To565(uint32_t from_rgb, uint32_t to_rgb, float t) {
  const float u = std::max(0.0f, std::min(1.0f, t));
  const uint8_t r =
      static_cast<uint8_t>(channelR(from_rgb) + (channelR(to_rgb) - channelR(from_rgb)) * u);
  const uint8_t g =
      static_cast<uint8_t>(channelG(from_rgb) + (channelG(to_rgb) - channelG(from_rgb)) * u);
  const uint8_t b =
      static_cast<uint8_t>(channelB(from_rgb) + (channelB(to_rgb) - channelB(from_rgb)) * u);
  return rgb888To565((static_cast<uint32_t>(r) << 16) | (static_cast<uint32_t>(g) << 8) | b);
}

float AquariumRenderer::fastSin(float rad) const {
  const int32_t idx = static_cast<int32_t>(std::floor(rad * kRadToLut)) & 255;
  return sin_lut_[idx];
}

bool AquariumRenderer::begin(hw::AquariumDisplay& display) {
  const size_t strip_bytes =
      static_cast<size_t>(config::TANK_WIDTH) * config::TILE_HEIGHT * sizeof(uint16_t);

  for (int i = 0; i < 2; ++i) {
    dma_buf_[i] = static_cast<uint16_t*>(heap_caps_malloc(strip_bytes, MALLOC_CAP_DMA));
    if (dma_buf_[i] == nullptr) {
      ready_ = false;
      return false;
    }
    sprites_[i].setColorDepth(16);
    sprites_[i].setBuffer(dma_buf_[i], config::TANK_WIDTH, config::TILE_HEIGHT, 16);
  }

  for (int i = 0; i < 256; ++i) {
    sin_lut_[i] = std::sin(static_cast<float>(i) * (kTwoPi / 256.0f));
  }

  for (int16_t y = 0; y < config::TANK_HEIGHT; ++y) {
    const float t = static_cast<float>(y) / static_cast<float>(config::TANK_HEIGHT - 1);
    bg_row_colors_[y] = blendRgb888To565(config::COLOR_BG_TOP, config::COLOR_BG_BOTTOM, t);
  }

  invalidateAll();
  ready_ = true;
  display.fillScreen(rgb888To565(config::COLOR_BG_BOTTOM));
  return true;
}

void AquariumRenderer::invalidateAll() {
  force_full_redraw_ = true;
  for (uint8_t r = 0; r < config::TILE_ROWS; ++r) {
    prev_tiles_[r] = kAllColsMask;
  }
}

void AquariumRenderer::render(hw::AquariumDisplay& display, const aquarium::AquariumSim& sim) {
  if (!ready_) {
    return;
  }

  ++frame_counter_;
  const bool update_kelp = force_full_redraw_ || ((frame_counter_ & 1u) == 0u);
  const bool update_surface = force_full_redraw_ || ((frame_counter_ % 3u) == 0u);

  uint16_t curr_tiles[config::TILE_ROWS]{};
  sim.computeDirtyTiles(curr_tiles, update_kelp, update_surface);

  uint16_t flush_tiles[config::TILE_ROWS]{};
  for (uint8_t r = 0; r < config::TILE_ROWS; ++r) {
    if (force_full_redraw_) {
      flush_tiles[r] = kAllColsMask;
    } else {
      flush_tiles[r] = static_cast<uint16_t>((prev_tiles_[r] | curr_tiles[r]) & kAllColsMask);
    }
    prev_tiles_[r] = curr_tiles[r];
  }
  force_full_redraw_ = false;

  // Ping-pong DMA flush: CPU renders into buf[next] while SPI DMA transmits buf[curr].
  // Waiting before launching the next DMA guarantees buf[next] is always idle (zero stripes).
  uint8_t buf_idx = 0;
  display.startWrite();
  for (uint8_t r = 0; r < config::TILE_ROWS; ++r) {
    const uint16_t row_mask = flush_tiles[r];
    if (row_mask == 0u) {
      continue;
    }

    const int16_t row_y = static_cast<int16_t>(r * config::TILE_HEIGHT);
    uint8_t c = 0;
    while (c < config::TILE_COLS) {
      if ((row_mask & (1u << c)) == 0u) {
        ++c;
        continue;
      }
      const uint8_t run_start = c;
      while (c < config::TILE_COLS && (row_mask & (1u << c)) != 0u) {
        ++c;
      }
      const int16_t x0 = static_cast<int16_t>(run_start * config::TILE_WIDTH);
      const int16_t run_w = static_cast<int16_t>((c - run_start) * config::TILE_WIDTH);

      LGFX_Sprite& dst = sprites_[buf_idx];
      dst.setBuffer(dma_buf_[buf_idx], run_w, config::TILE_HEIGHT, 16);
      renderRegion(dst, x0, row_y, run_w, sim);

      display.waitDMA();
      display.pushImageDMA(x0, row_y, run_w, config::TILE_HEIGHT,
                           reinterpret_cast<const lgfx::swap565_t*>(dma_buf_[buf_idx]));
      buf_idx ^= 1u;
    }
  }
  display.waitDMA();
  display.endWrite();
}

void AquariumRenderer::renderRegion(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y,
                                    int16_t width, const aquarium::AquariumSim& sim) {
  drawWaterBackdrop(dst, origin_x, origin_y, width, sim.elapsedSec());
  drawSeaweeds(dst, origin_x, origin_y, width, sim);
  drawRipples(dst, origin_x, origin_y, width, sim);
  drawBubbles(dst, origin_x, origin_y, width, sim);
  drawPellets(dst, origin_x, origin_y, width, sim);
  drawFishes(dst, origin_x, origin_y, width, sim);
}

// UI — Smoked-glass water backdrop, subtle animated surface line, and minimal floor
void AquariumRenderer::drawWaterBackdrop(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y,
                                         int16_t width, float elapsed_sec) {
  for (int16_t row = 0; row < config::TILE_HEIGHT; ++row) {
    const int16_t world_y = origin_y + row;
    dst.drawFastHLine(0, row, width, bg_row_colors_[world_y]);
  }

  // Subtle luminous surface wave near top of tank.
  if (origin_y <= config::WATER_SURFACE_Y + 4 &&
      origin_y + config::TILE_HEIGHT >= config::WATER_SURFACE_Y - 4) {
    const uint16_t line_col = rgb888To565(config::COLOR_SURFACE_LINE);
    const uint16_t glow_col = rgb888To565(config::COLOR_SURFACE_GLOW);
    const int16_t x_start = std::max<int16_t>(0, (origin_x / 16) * 16);
    const int16_t x_end = std::min<int16_t>(config::TANK_WIDTH, origin_x + width + 16);
    int16_t prev_x = x_start;
    int16_t prev_y = static_cast<int16_t>(
                         config::WATER_SURFACE_Y +
                         fastSin(static_cast<float>(x_start) * 0.025f + elapsed_sec * 1.4f) * 1.5f) -
                     origin_y;

    for (int16_t wx = x_start + 16; wx <= x_end; wx += 16) {
      const float wave = fastSin(static_cast<float>(wx) * 0.025f + elapsed_sec * 1.4f) * 1.5f;
      const int16_t sy = static_cast<int16_t>(config::WATER_SURFACE_Y + wave) - origin_y;
      dst.drawLine(prev_x - origin_x, prev_y + 1, wx - origin_x, sy + 1, glow_col);
      dst.drawLine(prev_x - origin_x, prev_y, wx - origin_x, sy, line_col);
      prev_x = wx;
      prev_y = sy;
    }
  }

  // Dark minimalist floor bed.
  if (origin_y + config::TILE_HEIGHT > config::SUBSTRATE_TOP_Y) {
    const int16_t start_row = std::max<int16_t>(0, config::SUBSTRATE_TOP_Y - origin_y);
    const uint16_t sub_col = rgb888To565(config::COLOR_SUBSTRATE);
    const uint16_t peb_col = rgb888To565(config::COLOR_PEBBLE);
    dst.fillRect(0, start_row, width, config::TILE_HEIGHT - start_row, sub_col);
    dst.drawFastHLine(0, start_row, width, peb_col);

    constexpr int16_t kPebbleX[] = {44, 152, 268, 318, 442};
    for (int16_t px : kPebbleX) {
      if (px + 16 >= origin_x && px - 16 <= origin_x + width) {
        dst.fillEllipse(px - origin_x, config::SUBSTRATE_TOP_Y + 8 - origin_y, 14, 4, peb_col);
      }
    }
  }
}

// UI — Bold rounded glowing emerald kelp fronds along tank floor
void AquariumRenderer::drawSeaweeds(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y,
                                    int16_t width, const aquarium::AquariumSim& sim) {
  const int16_t region_bottom = origin_y + config::TILE_HEIGHT;
  const int16_t region_right = origin_x + width;
  const uint16_t glow_col = rgb888To565(config::COLOR_SEAWEED_GLOW);
  const uint16_t core_col = rgb888To565(config::COLOR_SEAWEED_CORE);
  const float t = sim.elapsedSec();

  for (uint8_t i = 0; i < config::MAX_SEAWEED; ++i) {
    const aquarium::Seaweed& sw = sim.seaweeds()[i];
    const int16_t top_y = static_cast<int16_t>(config::SUBSTRATE_TOP_Y - sw.height) - 6;
    const int16_t half_w = static_cast<int16_t>(sw.sway_amp + 10.0f);
    if (region_bottom < top_y || sw.base_x + half_w < origin_x || sw.base_x - half_w > region_right) {
      continue;
    }

    float prev_x = sw.base_x;
    float prev_y = static_cast<float>(config::SUBSTRATE_TOP_Y + 2);
    const uint8_t segs = sw.segments;

    for (uint8_t s = 1; s <= segs; ++s) {
      const float frac = static_cast<float>(s) / static_cast<float>(segs);
      const float sway = fastSin(t * sw.sway_speed + sw.phase_offset + frac * 2.4f) *
                         sw.sway_amp * frac;
      const float nx = sw.base_x + sway;
      const float ny = static_cast<float>(config::SUBSTRATE_TOP_Y + 2) - sw.height * frac;

      const int32_t x0 = static_cast<int32_t>(prev_x) - origin_x;
      const int32_t y0 = static_cast<int32_t>(prev_y) - origin_y;
      const int32_t x1 = static_cast<int32_t>(nx) - origin_x;
      const int32_t y1 = static_cast<int32_t>(ny) - origin_y;

      dst.drawWideLine(x0, y0, x1, y1, 3.0f, glow_col);
      dst.drawWideLine(x0, y0, x1, y1, 1.5f, core_col);

      prev_x = nx;
      prev_y = ny;
    }
  }
}

// UI — Expanding translucent tap ripples
void AquariumRenderer::drawRipples(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y,
                                   int16_t width, const aquarium::AquariumSim& sim) {
  const int16_t region_bottom = origin_y + config::TILE_HEIGHT;
  const int16_t region_right = origin_x + width;

  for (uint8_t i = 0; i < config::MAX_RIPPLES; ++i) {
    const aquarium::Ripple& r = sim.ripples()[i];
    if (!r.active) {
      continue;
    }
    const int16_t rx = static_cast<int16_t>(r.x);
    const int16_t ry = static_cast<int16_t>(r.y);
    const int16_t rx_rad = static_cast<int16_t>(r.radius);
    const int16_t ry_rad = std::max<int16_t>(2, static_cast<int16_t>(r.radius * 0.35f));

    if (ry + ry_rad + 2 < origin_y || ry - ry_rad - 2 > region_bottom ||
        rx + rx_rad + 2 < origin_x || rx - rx_rad - 2 > region_right) {
      continue;
    }

    const float fade = 1.0f - (r.age / r.duration);
    const uint32_t base_col = r.is_feed_splash ? config::COLOR_PELLET_CORE : config::COLOR_RIPPLE;
    const uint16_t col = blendRgb888To565(config::COLOR_BG_TOP, base_col, fade * 0.85f);
    dst.drawEllipse(rx - origin_x, ry - origin_y, rx_rad, ry_rad, col);
  }
}

// UI — Bold glowing hollow cyan bubbles (`o` rings)
void AquariumRenderer::drawBubbles(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y,
                                   int16_t width, const aquarium::AquariumSim& sim) {
  const int16_t region_bottom = origin_y + config::TILE_HEIGHT;
  const int16_t region_right = origin_x + width;
  const uint16_t rim_col = rgb888To565(config::COLOR_BUBBLE_RIM);
  const uint16_t inner_col = rgb888To565(config::COLOR_BUBBLE_INNER);

  for (uint8_t i = 0; i < config::MAX_BUBBLES; ++i) {
    const aquarium::Bubble& b = sim.bubbles()[i];
    if (!b.active) {
      continue;
    }
    const int16_t bx = static_cast<int16_t>(b.x);
    const int16_t by = static_cast<int16_t>(b.y);
    const int16_t rad = static_cast<int16_t>(b.radius);
    if (by + rad + 2 < origin_y || by - rad - 2 > region_bottom ||
        bx + rad + 2 < origin_x || bx - rad - 2 > region_right) {
      continue;
    }

    const int16_t lx = bx - origin_x;
    const int16_t ly = by - origin_y;
    dst.fillSmoothCircle(lx, ly, rad + 1, rim_col);
    dst.fillSmoothCircle(lx, ly, std::max<int16_t>(1, rad - 1), inner_col);
    dst.drawPixel(lx - 1, ly - 1, 0xFFFFu);
  }
}

// UI — Bold glowing amber/gold falling food pellets (hollow neon ring aesthetic)
void AquariumRenderer::drawPellets(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y,
                                   int16_t width, const aquarium::AquariumSim& sim) {
  const int16_t region_bottom = origin_y + config::TILE_HEIGHT;
  const int16_t region_right = origin_x + width;

  for (uint8_t i = 0; i < config::MAX_PELLETS; ++i) {
    const aquarium::Pellet& p = sim.pellets()[i];
    if (!p.active) {
      continue;
    }
    const int16_t px = static_cast<int16_t>(p.x);
    const int16_t py = static_cast<int16_t>(p.y);
    const int16_t r = static_cast<int16_t>(p.radius);
    if (py + r + 4 < origin_y || py - r - 4 > region_bottom ||
        px + r + 4 < origin_x || px - r - 4 > region_right) {
      continue;
    }

    float brightness = 1.0f;
    if (p.on_floor) {
      brightness = std::max(0.15f, 1.0f - (p.floor_age / config::PELLET_FLOOR_TTL_SEC));
    }
    const uint16_t glow_col =
        blendRgb888To565(config::COLOR_BG_BOTTOM, config::COLOR_PELLET_GLOW, brightness);
    const uint16_t core_col =
        blendRgb888To565(config::COLOR_BG_BOTTOM, config::COLOR_PELLET_CORE, brightness);
    const uint16_t center_col = rgb888To565(config::COLOR_BG_TOP);

    const int16_t lx = px - origin_x;
    const int16_t ly = py - origin_y;
    dst.fillSmoothCircle(lx, ly, r + 2, glow_col);
    dst.fillSmoothCircle(lx, ly, r, core_col);
    if (r >= 3) {
      dst.fillCircle(lx, ly, r - 2, center_col);  // Crisp glowing amber ring look
    }
  }
}

// UI — Modern bold kinetic-bone fish (no outer body outline; pure flowing bones)
void AquariumRenderer::drawFishes(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y,
                                  int16_t width, const aquarium::AquariumSim& sim) {
  const int16_t region_bottom = origin_y + config::TILE_HEIGHT;
  const int16_t region_right = origin_x + width;

  for (uint8_t i = 0; i < config::MAX_FISH; ++i) {
    const aquarium::Fish& fish = sim.fishes()[i];
    if (!fish.active) {
      continue;
    }
    const aquarium::SpeciesDef& def = aquarium::getSpeciesDef(fish.species);
    const int16_t pad_x = static_cast<int16_t>(def.body_length_px * 0.72f + 14.0f);
    const int16_t pad_y =
        static_cast<int16_t>(def.body_height_px * 0.75f + def.body_length_px * 0.30f + 12.0f);
    const int16_t fx = static_cast<int16_t>(fish.x);
    const int16_t fy = static_cast<int16_t>(fish.y);

    if (fy + pad_y < origin_y || fy - pad_y > region_bottom ||
        fx + pad_x < origin_x || fx - pad_x > region_right) {
      continue;
    }
    drawBoneFish(dst, origin_x, origin_y, fish, sim.elapsedSec());
  }
}

void AquariumRenderer::drawBoneFish(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y,
                                    const aquarium::Fish& fish, float elapsed_sec) {
  const aquarium::SpeciesDef& def = aquarium::getSpeciesDef(fish.species);
  const float dir = static_cast<float>(fish.facing);
  const float cp = std::cos(fish.pitch);
  const float sp = std::sin(fish.pitch);

  const uint16_t glow_col = rgb888To565(def.glow_color);
  const uint16_t core_col = (fish.glow_boost > 0.05f)
                                ? blendRgb888To565(def.core_color, 0xFFFFFFu, fish.glow_boost * 0.55f)
                                : rgb888To565(def.core_color);
  const uint16_t accent_col = rgb888To565(def.accent_color);
  const uint16_t eye_hole = rgb888To565(config::COLOR_BG_BOTTOM);

  const float core_r = def.stroke_radius_px;
  const float glow_r = core_r + 1.45f;

  auto toX = [&](float lx, float ly) -> int32_t {
    return static_cast<int32_t>(std::lround(fish.x + dir * (lx * cp - ly * sp))) - origin_x;
  };
  auto toY = [&](float lx, float ly) -> int32_t {
    return static_cast<int32_t>(std::lround(fish.y + (lx * sp + ly * cp))) - origin_y;
  };
  auto drawGlowStroke = [&](float x0, float y0, float x1, float y1, float r_core) {
    const int32_t sx0 = toX(x0, y0);
    const int32_t sy0 = toY(x0, y0);
    const int32_t sx1 = toX(x1, y1);
    const int32_t sy1 = toY(x1, y1);
    dst.drawWideLine(sx0, sy0, sx1, sy1, r_core + 1.45f, glow_col);
    dst.drawWideLine(sx0, sy0, sx1, sy1, r_core, core_col);
  };

  if (fish.species == aquarium::SpeciesId::MoonJelly) {
    const float pulse = fastSin(elapsed_sec * 3.0f + fish.swim_phase) * 2.5f;
    const int32_t cx = static_cast<int32_t>(fish.x) - origin_x;
    const int32_t cy = static_cast<int32_t>(fish.y) - origin_y;
    dst.drawWideLine(cx - 10 - static_cast<int32_t>(pulse), cy, cx, cy - 10, glow_r, glow_col);
    dst.drawWideLine(cx, cy - 10, cx + 10 + static_cast<int32_t>(pulse), cy, glow_r, glow_col);
    dst.drawWideLine(cx - 10 - static_cast<int32_t>(pulse), cy, cx, cy - 10, core_r, core_col);
    dst.drawWideLine(cx, cy - 10, cx + 10 + static_cast<int32_t>(pulse), cy, core_r, core_col);
    for (int16_t tx = -6; tx <= 6; tx += 6) {
      const int32_t sway = static_cast<int32_t>(fastSin(fish.swim_phase + tx * 0.5f) * 4.0f);
      dst.drawWideLine(cx + tx, cy + 2, cx + tx + sway, cy + 15, core_r * 0.75f, core_col);
    }
    return;
  }

  // Traveling wave along the articulated spine (u = 0 at snout -> 1 at tail tip).
  const float half_len = def.body_length_px * 0.5f;
  const float half_h = def.body_height_px * 0.5f;
  auto spineWave = [&](float u) -> float {
    return fastSin(fish.swim_phase - u * 3.2f) * (1.1f + u * 5.0f);
  };

  // 1) Bold open nose chevron `>` at front (no connecting outer shell lines).
  const float nose_y = spineWave(0.0f);
  const float nose_x = half_len;
  const float brow_x = half_len * 0.62f;
  const float brow_h = half_h * 0.46f;
  drawGlowStroke(nose_x, nose_y, brow_x, nose_y - brow_h, core_r);
  drawGlowStroke(nose_x, nose_y, brow_x, nose_y + brow_h, core_r);

  // 2) Bold glowing hollow ring eye `o` riding the front spine node.
  const float eye_lx = half_len * 0.40f;
  const float eye_ly = spineWave(0.18f);
  const int32_t ex = toX(eye_lx, eye_ly);
  const int32_t ey = toY(eye_lx, eye_ly);
  const int32_t eye_rad = (def.body_height_px >= 16.0f) ? 4 : 3;
  dst.fillSmoothCircle(ex, ey, eye_rad + 2, glow_col);
  dst.fillSmoothCircle(ex, ey, eye_rad, accent_col);
  dst.fillCircle(ex, ey, std::max<int32_t>(1, eye_rad - 2), eye_hole);

  // 3) Floating bold curved rib-bone arcs `(((` undulating sequentially along the spine.
  const uint8_t ribs = def.rib_count;
  const float rib_front_x = half_len * 0.14f;
  const float rib_back_x = -half_len * 0.46f;
  for (uint8_t r = 0; r < ribs; ++r) {
    const float t_rib = (ribs > 1) ? (static_cast<float>(r) / static_cast<float>(ribs - 1)) : 0.5f;
    const float rx = rib_front_x + (rib_back_x - rib_front_x) * t_rib;
    const float u = 0.28f + t_rib * 0.44f;
    const float wy = spineWave(u);

    // Taper rib height smoothly toward the tail; curve each bone backward like a modern `(`.
    const float height_scale = 0.96f - t_rib * 0.36f;
    const float rh = half_h * height_scale;
    const float curve_dx = 3.6f * height_scale;
    const float tilt_dx = fastSin(fish.swim_phase - u * 3.2f + 1.2f) * 1.3f;

    // Upper bone arc + lower bone arc meeting cleanly at the curved mid-spine crest.
    drawGlowStroke(rx - curve_dx + tilt_dx, wy - rh, rx, wy, core_r);
    drawGlowStroke(rx, wy, rx - curve_dx - tilt_dx, wy + rh, core_r);
  }

  // 4) Articulated bold open tail collar `<` and sweeping forked tail `>`.
  const float collar_x = -half_len * 0.66f;
  const float collar_y = spineWave(0.76f);
  const float fork_tip_x = -half_len * 1.08f;
  const float fork_tip_y = spineWave(1.0f);
  const float fork_h = half_h * 0.88f;

  // Tail chevron `>` sweeping with peak wave amplitude for lively propulsion.
  drawGlowStroke(collar_x, collar_y, fork_tip_x, fork_tip_y - fork_h, core_r);
  drawGlowStroke(collar_x, collar_y, fork_tip_x, fork_tip_y + fork_h, core_r);
}

void AquariumRenderer::drawCalibrationPrompt(hw::AquariumDisplay& display) {
  display.fillScreen(rgb888To565(config::COLOR_BG_BOTTOM));
  display.setTextColor(rgb888To565(0x3CF6FF), rgb888To565(config::COLOR_BG_BOTTOM));
  display.setTextDatum(lgfx::middle_center);
  display.setTextSize(2);
  display.drawString("Touch Calibration", config::TANK_WIDTH / 2, config::TANK_HEIGHT / 2 - 14);
  display.setTextSize(1);
  display.setTextColor(rgb888To565(0xA8C8D8), rgb888To565(config::COLOR_BG_BOTTOM));
  display.drawString("Tap each illuminated corner arrow firmly with stylus or finger",
                     config::TANK_WIDTH / 2, config::TANK_HEIGHT / 2 + 16);
}

}  // namespace ui
