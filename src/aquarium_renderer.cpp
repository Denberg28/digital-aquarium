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
  drawShells(dst, origin_x, origin_y, width, sim);
  drawSeaweeds(dst, origin_x, origin_y, width, sim);
  drawVisitors(dst, origin_x, origin_y, width, sim);
  drawCrawler(dst, origin_x, origin_y, width, sim);
  drawRipples(dst, origin_x, origin_y, width, sim);
  drawBubbles(dst, origin_x, origin_y, width, sim);
  drawPellets(dst, origin_x, origin_y, width, sim);
  drawFishes(dst, origin_x, origin_y, width, sim);
  drawBabyFish(dst, origin_x, origin_y, width, sim);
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

// UI — Subtle pearlescent bottom seashells tumbled and swept away by floor currents
void AquariumRenderer::drawShells(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y,
                                  int16_t width, const aquarium::AquariumSim& sim) {
  const int16_t region_bottom = origin_y + config::TILE_HEIGHT;
  const int16_t region_right = origin_x + width;
  if (region_bottom < config::SUBSTRATE_TOP_Y - 12) {
    return;
  }

  for (uint8_t i = 0; i < config::MAX_SHELLS; ++i) {
    const aquarium::Shell& s = sim.shells()[i];
    if (!s.active || s.life <= 0.03f) {
      continue;
    }
    const int16_t sx_w = static_cast<int16_t>(s.x);
    const int16_t sy_w = static_cast<int16_t>(s.y);
    if (sy_w + 12 < origin_y || sy_w - 12 > region_bottom ||
        sx_w + 15 < origin_x || sx_w - 15 > region_right) {
      continue;
    }

    const uint32_t shell_rgb = aquarium::kShellColors[s.color_index % aquarium::kShellColorCount];
    const uint16_t rim_col = blendRgb888To565(config::COLOR_SUBSTRATE, shell_rgb, s.life * 0.85f);
    const uint16_t soft_col = blendRgb888To565(config::COLOR_SUBSTRATE, shell_rgb, s.life * 0.42f);

    const float ct = std::cos(s.tilt);
    const float st = std::sin(s.tilt);
    const float r = static_cast<float>(s.size);
    auto rx = [&](float lx, float ly) -> int32_t {
      return static_cast<int32_t>(std::lround(s.x + (lx * ct - ly * st))) - origin_x;
    };
    auto ry = [&](float lx, float ly) -> int32_t {
      return static_cast<int32_t>(std::lround(s.y + (lx * st + ly * ct))) - origin_y;
    };

    if (s.kind == aquarium::ShellKind::Scallop) {
      // Delicate fan-shaped scallop shell
      const int32_t hx = rx(0.0f, r * 0.45f);
      const int32_t hy = ry(0.0f, r * 0.45f);
      const int32_t p0x = rx(-r * 0.95f, -r * 0.20f);
      const int32_t p0y = ry(-r * 0.95f, -r * 0.20f);
      const int32_t p1x = rx(-r * 0.45f, -r * 0.72f);
      const int32_t p1y = ry(-r * 0.45f, -r * 0.72f);
      const int32_t p2x = rx(0.0f, -r * 0.85f);
      const int32_t p2y = ry(0.0f, -r * 0.85f);
      const int32_t p3x = rx(r * 0.45f, -r * 0.72f);
      const int32_t p3y = ry(r * 0.45f, -r * 0.72f);
      const int32_t p4x = rx(r * 0.95f, -r * 0.20f);
      const int32_t p4y = ry(r * 0.95f, -r * 0.20f);
      dst.drawLine(hx, hy, p1x, p1y, soft_col);
      dst.drawLine(hx, hy, p2x, p2y, soft_col);
      dst.drawLine(hx, hy, p3x, p3y, soft_col);
      dst.drawLine(hx, hy, p0x, p0y, rim_col);
      dst.drawLine(p0x, p0y, p1x, p1y, rim_col);
      dst.drawLine(p1x, p1y, p2x, p2y, rim_col);
      dst.drawLine(p2x, p2y, p3x, p3y, rim_col);
      dst.drawLine(p3x, p3y, p4x, p4y, rim_col);
      dst.drawLine(p4x, p4y, hx, hy, rim_col);
    } else if (s.kind == aquarium::ShellKind::Spiral) {
      // Minimalist coiled conch / nautilus line art
      const int32_t a0x = rx(-r * 0.9f, r * 0.35f);
      const int32_t a0y = ry(-r * 0.9f, r * 0.35f);
      const int32_t a1x = rx(-r * 0.3f, -r * 0.65f);
      const int32_t a1y = ry(-r * 0.3f, -r * 0.65f);
      const int32_t a2x = rx(r * 0.65f, -r * 0.45f);
      const int32_t a2y = ry(r * 0.65f, -r * 0.45f);
      const int32_t a3x = rx(r * 0.85f, r * 0.35f);
      const int32_t a3y = ry(r * 0.85f, r * 0.35f);
      const int32_t a4x = rx(0.0f, r * 0.35f);
      const int32_t a4y = ry(0.0f, r * 0.35f);
      const int32_t a5x = rx(r * 0.18f, -r * 0.12f);
      const int32_t a5y = ry(r * 0.18f, -r * 0.12f);
      dst.drawLine(a0x, a0y, a1x, a1y, rim_col);
      dst.drawLine(a1x, a1y, a2x, a2y, rim_col);
      dst.drawLine(a2x, a2y, a3x, a3y, rim_col);
      dst.drawLine(a3x, a3y, a4x, a4y, rim_col);
      dst.drawLine(a4x, a4y, a5x, a5y, soft_col);
      dst.drawLine(a0x, a0y, a3x, a3y, soft_col);
    } else {
      // Smooth curved bivalve clam silhouette
      const int32_t c0x = rx(-r * 0.95f, r * 0.25f);
      const int32_t c0y = ry(-r * 0.95f, r * 0.25f);
      const int32_t c1x = rx(-r * 0.45f, -r * 0.60f);
      const int32_t c1y = ry(-r * 0.45f, -r * 0.60f);
      const int32_t c2x = rx(r * 0.45f, -r * 0.60f);
      const int32_t c2y = ry(r * 0.45f, -r * 0.60f);
      const int32_t c3x = rx(r * 0.95f, r * 0.25f);
      const int32_t c3y = ry(r * 0.95f, r * 0.25f);
      dst.drawLine(c0x, c0y, c1x, c1y, rim_col);
      dst.drawLine(c1x, c1y, c2x, c2y, rim_col);
      dst.drawLine(c2x, c2y, c3x, c3y, rim_col);
      dst.drawLine(c0x, c0y, c3x, c3y, soft_col);
    }
  }
}

// UI — Two-pass continuous glowing emerald kelp fronds (zero beaded joint seams)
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

    const uint8_t segs = std::min<uint8_t>(sw.segments, 8);
    int32_t px[9];
    int32_t py[9];
    px[0] = static_cast<int32_t>(sw.base_x) - origin_x;
    py[0] = static_cast<int32_t>(config::SUBSTRATE_TOP_Y + 2) - origin_y;

    for (uint8_t s = 1; s <= segs; ++s) {
      const float frac = static_cast<float>(s) / static_cast<float>(segs);
      const float sway = fastSin(t * sw.sway_speed + sw.phase_offset + frac * 2.4f) *
                         sw.sway_amp * frac;
      px[s] = static_cast<int32_t>(sw.base_x + sway) - origin_x;
      py[s] = static_cast<int32_t>(config::SUBSTRATE_TOP_Y + 2 - sw.height * frac) - origin_y;
    }

    // Pass 1: continuous outer bloom; Pass 2: continuous bright emerald core on top.
    for (uint8_t s = 0; s < segs; ++s) {
      dst.drawWideLine(px[s], py[s], px[s + 1], py[s + 1], 2.8f, glow_col);
    }
    for (uint8_t s = 0; s < segs; ++s) {
      dst.drawWideLine(px[s], py[s], px[s + 1], py[s + 1], 1.4f, core_col);
    }
  }
}

// UI — Rare passing visitors (minnow school, bioluminescent jelly, serene manta ray)
void AquariumRenderer::drawVisitors(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y,
                                    int16_t width, const aquarium::AquariumSim& sim) {
  const int16_t region_bottom = origin_y + config::TILE_HEIGHT;
  const int16_t region_right = origin_x + width;

  for (uint8_t i = 0; i < config::MAX_VISITORS; ++i) {
    const aquarium::Visitor& v = sim.visitors()[i];
    if (!v.active) {
      continue;
    }

    int16_t pad_x = 22;
    int16_t pad_y = 14;
    if (v.kind == aquarium::VisitorKind::MoonJelly) {
      pad_x = 24;
      pad_y = 30;
    } else if (v.kind == aquarium::VisitorKind::MantaRay) {
      pad_x = 46;
      pad_y = 28;
    }

    const int16_t vx = static_cast<int16_t>(v.x);
    const int16_t vy = static_cast<int16_t>(v.y);
    if (vy + pad_y < origin_y || vy - pad_y > region_bottom ||
        vx + pad_x < origin_x || vx - pad_x > region_right) {
      continue;
    }

    const int32_t cx = vx - origin_x;
    const int32_t cy = vy - origin_y;
    const int32_t dir = static_cast<int32_t>(v.facing);

    if (v.kind == aquarium::VisitorKind::Minnow) {
      const uint16_t glow_col = blendRgb888To565(config::COLOR_BG_BOTTOM, config::COLOR_VISITOR_MINNOW, 0.35f);
      const uint16_t core_col = rgb888To565(config::COLOR_VISITOR_MINNOW);
      const int32_t wag = static_cast<int32_t>(fastSin(v.phase) * 3.0f);
      for (int pass = 0; pass < 2; ++pass) {
        const uint16_t col = (pass == 0) ? glow_col : core_col;
        const float r = (pass == 0) ? 2.0f : 1.0f;
        // Sleek tiny glowing dart: curved brow + micro rib + swinging tail
        dst.drawWideLine(cx + dir * 9, cy, cx + dir * 3, cy - 3, r, col);
        dst.drawWideLine(cx + dir * 9, cy, cx + dir * 3, cy + 3, r, col);
        dst.drawWideLine(cx - dir * 1, cy - 3, cx - dir * 3, cy, r, col);
        dst.drawWideLine(cx - dir * 3, cy, cx - dir * 1, cy + 3, r, col);
        dst.drawWideLine(cx - dir * 6, cy, cx - dir * 12, cy - 4 + wag, r, col);
        dst.drawWideLine(cx - dir * 6, cy, cx - dir * 12, cy + 4 + wag, r, col);
      }
    } else if (v.kind == aquarium::VisitorKind::MoonJelly) {
      const uint16_t glow_col = blendRgb888To565(config::COLOR_BG_BOTTOM, config::COLOR_VISITOR_JELLY, 0.38f);
      const uint16_t core_col = rgb888To565(config::COLOR_VISITOR_JELLY);
      const int32_t pulse = static_cast<int32_t>(fastSin(v.phase) * 3.0f);
      const int32_t bell_w = 12 + pulse;
      for (int pass = 0; pass < 2; ++pass) {
        const uint16_t col = (pass == 0) ? glow_col : core_col;
        const float r = (pass == 0) ? 2.4f : 1.2f;
        // Soft curved bell dome
        dst.drawWideLine(cx - bell_w, cy, cx - bell_w / 2, cy - 10, r, col);
        dst.drawWideLine(cx - bell_w / 2, cy - 10, cx + bell_w / 2, cy - 10, r, col);
        dst.drawWideLine(cx + bell_w / 2, cy - 10, cx + bell_w, cy, r, col);
        // 3 trailing undulating tentacles
        for (int32_t tx = -6; tx <= 6; tx += 6) {
          const int32_t s1 = static_cast<int32_t>(fastSin(v.phase + tx * 0.4f) * 3.5f);
          const int32_t s2 = static_cast<int32_t>(fastSin(v.phase - 1.2f + tx * 0.4f) * 5.0f);
          dst.drawWideLine(cx + tx, cy + 2, cx + tx - dir * 2 + s1, cy + 12, r * 0.8f, col);
          dst.drawWideLine(cx + tx - dir * 2 + s1, cy + 12, cx + tx - dir * 5 + s2, cy + 22, r * 0.7f, col);
        }
      }
    } else {
      // Serene wide-winged neon manta ray gliding smoothly across upper water
      const uint16_t glow_col = blendRgb888To565(config::COLOR_BG_BOTTOM, config::COLOR_VISITOR_MANTA, 0.35f);
      const uint16_t core_col = rgb888To565(config::COLOR_VISITOR_MANTA);
      const int32_t flap = static_cast<int32_t>(fastSin(v.phase) * 7.0f);
      const int32_t tail_sway = static_cast<int32_t>(fastSin(v.phase - 1.5f) * 4.0f);
      for (int pass = 0; pass < 2; ++pass) {
        const uint16_t col = (pass == 0) ? glow_col : core_col;
        const float r = (pass == 0) ? 2.3f : 1.15f;
        // Sweeping upper and lower wing arcs (minimalist open silhouette)
        dst.drawWideLine(cx + dir * 22, cy, cx + dir * 4, cy - 14 + flap, r, col);
        dst.drawWideLine(cx + dir * 4, cy - 14 + flap, cx - dir * 12, cy - 2, r, col);
        dst.drawWideLine(cx + dir * 22, cy, cx + dir * 4, cy + 14 - flap / 2, r, col);
        dst.drawWideLine(cx + dir * 4, cy + 14 - flap / 2, cx - dir * 12, cy + 2, r, col);
        // Slender trailing whip tail
        dst.drawWideLine(cx - dir * 12, cy, cx - dir * 26, cy + tail_sway / 2, r * 0.8f, col);
        dst.drawWideLine(cx - dir * 26, cy + tail_sway / 2, cx - dir * 38, cy + tail_sway, r * 0.7f, col);
      }
    }
  }
}

// UI — Rare bottom crawlers (mini neon crab & glowing glass shrimp along pebble floor)
void AquariumRenderer::drawCrawler(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y,
                                   int16_t width, const aquarium::AquariumSim& sim) {
  const aquarium::Crawler& cr = sim.crawler();
  if (!cr.active) {
    return;
  }

  const int16_t region_bottom = origin_y + config::TILE_HEIGHT;
  const int16_t region_right = origin_x + width;
  const int16_t cx_w = static_cast<int16_t>(cr.x);
  const int16_t cy_w = static_cast<int16_t>(cr.y);
  if (cy_w + 14 < origin_y || cy_w - 20 > region_bottom ||
      cx_w + 26 < origin_x || cx_w - 26 > region_right) {
    return;
  }

  const int32_t cx = cx_w - origin_x;
  const int32_t cy = cy_w - origin_y;

  if (cr.kind == aquarium::CrawlerKind::Crab) {
    const uint16_t glow_col = blendRgb888To565(config::COLOR_BG_BOTTOM, config::COLOR_CRAWLER_CRAB, 0.38f);
    const uint16_t core_col = rgb888To565(config::COLOR_CRAWLER_CRAB);
    const int32_t step_a = static_cast<int32_t>(fastSin(cr.phase) * 2.5f);
    const int32_t step_b = -step_a;
    const int32_t pinch = static_cast<int32_t>(fastSin(cr.phase * 0.7f) * 2.0f);

    for (int pass = 0; pass < 2; ++pass) {
      const uint16_t col = (pass == 0) ? glow_col : core_col;
      const float r = (pass == 0) ? 2.2f : 1.15f;
      // Curved crab shell dome (open bottom modern line art)
      dst.drawWideLine(cx - 9, cy - 2, cx - 5, cy - 7, r, col);
      dst.drawWideLine(cx - 5, cy - 7, cx + 5, cy - 7, r, col);
      dst.drawWideLine(cx + 5, cy - 7, cx + 9, cy - 2, r, col);
      // Raised playful pinchers
      dst.drawWideLine(cx - 8, cy - 4, cx - 14, cy - 10 + pinch, r * 0.9f, col);
      dst.drawWideLine(cx - 14, cy - 10 + pinch, cx - 11, cy - 13 + pinch, r * 0.85f, col);
      dst.drawWideLine(cx + 8, cy - 4, cx + 14, cy - 10 - pinch, r * 0.9f, col);
      dst.drawWideLine(cx + 14, cy - 10 - pinch, cx + 11, cy - 13 - pinch, r * 0.85f, col);
      // Scuttling animated legs
      dst.drawWideLine(cx - 7, cy - 1, cx - 13, cy + 4 + step_a, r * 0.75f, col);
      dst.drawWideLine(cx - 4, cy - 1, cx - 8, cy + 5 + step_b, r * 0.75f, col);
      dst.drawWideLine(cx + 4, cy - 1, cx + 8, cy + 5 + step_a, r * 0.75f, col);
      dst.drawWideLine(cx + 7, cy - 1, cx + 13, cy + 4 + step_b, r * 0.75f, col);
    }
    // Crisp tiny eye dots
    dst.fillCircle(cx - 3, cy - 9, 1, 0xFFFFu);
    dst.fillCircle(cx + 3, cy - 9, 1, 0xFFFFu);
  } else {
    // Delicate glowing golden glass shrimp gliding along floor
    const uint16_t glow_col = blendRgb888To565(config::COLOR_BG_BOTTOM, config::COLOR_CRAWLER_SHRIMP, 0.38f);
    const uint16_t core_col = rgb888To565(config::COLOR_CRAWLER_SHRIMP);
    const int32_t d = static_cast<int32_t>(cr.dir);
    const int32_t leg = static_cast<int32_t>(fastSin(cr.phase) * 2.0f);
    const int32_t ant = static_cast<int32_t>(fastSin(cr.phase * 0.6f) * 3.0f);

    for (int pass = 0; pass < 2; ++pass) {
      const uint16_t col = (pass == 0) ? glow_col : core_col;
      const float r = (pass == 0) ? 2.1f : 1.05f;
      // Graceful arched shrimp spine
      dst.drawWideLine(cx + d * 10, cy - 4, cx + d * 2, cy - 8, r, col);
      dst.drawWideLine(cx + d * 2, cy - 8, cx - d * 7, cy - 4, r, col);
      dst.drawWideLine(cx - d * 7, cy - 4, cx - d * 13, cy - 1, r * 0.9f, col);
      // Sweeping curved antennae trailing above
      dst.drawWideLine(cx + d * 10, cy - 5, cx + d * 3, cy - 13 + ant, r * 0.7f, col);
      dst.drawWideLine(cx + d * 3, cy - 13 + ant, cx - d * 6, cy - 14 + ant, r * 0.65f, col);
      // Fluttering floor legs
      dst.drawWideLine(cx + d * 4, cy - 3, cx + d * 6, cy + 4 + leg, r * 0.7f, col);
      dst.drawWideLine(cx, cy - 3, cx + d * 1, cy + 4 - leg, r * 0.7f, col);
      dst.drawWideLine(cx - d * 4, cy - 2, cx - d * 4, cy + 4 + leg, r * 0.7f, col);
    }
    dst.fillCircle(cx + d * 9, cy - 5, 1, 0xFFFFu);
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
      dst.fillCircle(lx, ly, r - 2, center_col);
    }
  }
}

// UI — Option D Hybrid Fish: spaced curved kinetic ribs + detached floating dorsal fin + crescent tail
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
    const int16_t pad_x = static_cast<int16_t>(def.body_length_px * 0.62f + 14.0f);
    const int16_t pad_y =
        static_cast<int16_t>(def.body_height_px * 0.85f + def.body_length_px * 0.36f + 12.0f);
    const int16_t fx = static_cast<int16_t>(fish.x);
    const int16_t fy = static_cast<int16_t>(fish.y);

    if (fy + pad_y < origin_y || fy - pad_y > region_bottom ||
        fx + pad_x < origin_x || fx - pad_x > region_right) {
      continue;
    }
    drawBoneFish(dst, origin_x, origin_y, fish, sim.elapsedSec());
  }
}

// UI — Growing distinct-color child fish in matching Option D curved-rib neon aesthetic
void AquariumRenderer::drawBabyFish(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y,
                                    int16_t width, const aquarium::AquariumSim& sim) {
  const aquarium::BabyFish& baby = sim.baby();
  if (!baby.active) {
    return;
  }

  const float S = baby.scale;
  const int16_t pad_x = static_cast<int16_t>(68.0f * S * 0.64f + 12.0f);
  const int16_t pad_y = static_cast<int16_t>((24.0f * 0.85f + 68.0f * 0.36f) * S + 12.0f);
  const int16_t bx = static_cast<int16_t>(baby.x);
  const int16_t by = static_cast<int16_t>(baby.y);
  if (by + pad_y < origin_y || by - pad_y > origin_y + config::TILE_HEIGHT ||
      bx + pad_x < origin_x || bx - pad_x > origin_x + width) {
    return;
  }

  const aquarium::BabyPalette& pal = aquarium::getBabyPalette(baby.color_index);
  const float dir = static_cast<float>(baby.facing);
  const float cp = std::cos(baby.pitch);
  const float sp = std::sin(baby.pitch);

  const uint16_t glow_col = rgb888To565(pal.glow_color);
  const uint16_t core_col = (baby.glow_boost > 0.05f)
                                ? blendRgb888To565(pal.core_color, 0xFFFFFFu, baby.glow_boost * 0.55f)
                                : rgb888To565(pal.core_color);
  const uint16_t accent_col = rgb888To565(pal.accent_color);
  const uint16_t eye_hole = rgb888To565(config::COLOR_BG_BOTTOM);

  const float core_r = std::max(0.85f, 1.32f * S);
  const float glow_r = core_r + 1.05f;

  auto toX = [&](float lx, float ly) -> int32_t {
    return static_cast<int32_t>(std::lround(baby.x + dir * (lx * cp - ly * sp))) - origin_x;
  };
  auto toY = [&](float lx, float ly) -> int32_t {
    return static_cast<int32_t>(std::lround(baby.y + (lx * sp + ly * cp))) - origin_y;
  };

  auto drawQuadCurve = [&](float x0, float y0, float cx, float cy, float x1, float y1,
                           float radius, uint16_t color) {
    int32_t px = toX(x0, y0);
    int32_t py = toY(x0, y0);
    for (int step = 1; step <= 4; ++step) {
      const float t = static_cast<float>(step) * 0.25f;
      const float inv = 1.0f - t;
      const float qx = inv * inv * x0 + 2.0f * inv * t * cx + t * t * x1;
      const float qy = inv * inv * y0 + 2.0f * inv * t * cy + t * t * y1;
      const int32_t nx = toX(qx, qy);
      const int32_t ny = toY(qx, qy);
      dst.drawWideLine(px, py, nx, ny, radius, color);
      px = nx;
      py = ny;
    }
  };

  auto spineWave = [&](float u) -> float {
    return fastSin(baby.swim_phase - u * 3.1f) * (1.2f + u * 5.6f) * S;
  };

  const float ny = spineWave(0.0f);
  const float dorsal_y = spineWave(0.42f);
  const float py = spineWave(0.78f);
  const float ty = spineWave(1.02f);
  const uint8_t ribs = (S < 0.48f) ? 2u : 3u;

  for (int pass = 0; pass < 2; ++pass) {
    const uint16_t col = (pass == 0) ? glow_col : core_col;
    const float r_main = (pass == 0) ? glow_r : core_r;
    const float r_fin = (pass == 0) ? (core_r * 0.85f + 0.95f) : (core_r * 0.85f);

    drawQuadCurve(22.0f * S, ny - 7.5f * S, 36.0f * S, ny, 22.0f * S, ny + 7.5f * S, r_main, col);

    for (uint8_t i = 0; i < ribs; ++i) {
      const float t_rib = (ribs > 1) ? (static_cast<float>(i) / static_cast<float>(ribs - 1)) : 0.5f;
      const float rx = (8.0f - 22.0f * t_rib) * S;
      const float u = 0.30f + t_rib * 0.36f;
      const float wy = spineWave(u);
      const float rh = (9.8f - t_rib * 3.4f) * S;
      const float curve_back = 4.6f * S;
      drawQuadCurve(rx, wy - rh, rx - curve_back, wy, rx, wy + rh, r_main, col);
    }

    drawQuadCurve(10.0f * S, dorsal_y - 13.5f * S, -2.0f * S, dorsal_y - 18.0f * S,
                  -14.0f * S, dorsal_y - 11.2f * S, r_fin, col);
    drawQuadCurve(-36.0f * S, ty - 10.5f * S, -21.0f * S, py, -36.0f * S, ty + 10.5f * S,
                  r_main, col);
  }

  const int32_t ex = toX(19.0f * S, spineWave(0.12f) - 1.0f * S);
  const int32_t ey = toY(19.0f * S, spineWave(0.12f) - 1.0f * S);
  const int32_t eye_rad = (S >= 0.55f) ? 3 : 2;
  dst.fillSmoothCircle(ex, ey, eye_rad + 1, glow_col);
  dst.fillSmoothCircle(ex, ey, eye_rad, accent_col);
  if (eye_rad >= 3) {
    dst.fillCircle(ex, ey, 1, eye_hole);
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
  const float glow_r = core_r + 1.35f;

  auto toX = [&](float lx, float ly) -> int32_t {
    return static_cast<int32_t>(std::lround(fish.x + dir * (lx * cp - ly * sp))) - origin_x;
  };
  auto toY = [&](float lx, float ly) -> int32_t {
    return static_cast<int32_t>(std::lround(fish.y + (lx * sp + ly * cp))) - origin_y;
  };

  // Smooth 4-segment quadratic Bezier curve helper in fish-local coordinates.
  auto drawQuadCurve = [&](float x0, float y0, float cx, float cy, float x1, float y1,
                           float radius, uint16_t color) {
    int32_t px = toX(x0, y0);
    int32_t py = toY(x0, y0);
    for (int step = 1; step <= 4; ++step) {
      const float t = static_cast<float>(step) * 0.25f;
      const float inv = 1.0f - t;
      const float qx = inv * inv * x0 + 2.0f * inv * t * cx + t * t * x1;
      const float qy = inv * inv * y0 + 2.0f * inv * t * cy + t * t * y1;
      const int32_t nx = toX(qx, qy);
      const int32_t ny = toY(qx, qy);
      dst.drawWideLine(px, py, nx, ny, radius, color);
      px = nx;
      py = ny;
    }
  };

  if (fish.species == aquarium::SpeciesId::MoonJelly) {
    const float pulse = fastSin(elapsed_sec * 3.0f + fish.swim_phase) * 2.5f;
    const int32_t cx = static_cast<int32_t>(fish.x) - origin_x;
    const int32_t cy = static_cast<int32_t>(fish.y) - origin_y;
    for (int pass = 0; pass < 2; ++pass) {
      const uint16_t col = (pass == 0) ? glow_col : core_col;
      const float r = (pass == 0) ? glow_r : core_r;
      dst.drawWideLine(cx - 12 - static_cast<int32_t>(pulse), cy, cx, cy - 12, r, col);
      dst.drawWideLine(cx, cy - 12, cx + 12 + static_cast<int32_t>(pulse), cy, r, col);
      for (int16_t tx = -7; tx <= 7; tx += 7) {
        const int32_t sway = static_cast<int32_t>(fastSin(fish.swim_phase + tx * 0.5f) * 4.5f);
        dst.drawWideLine(cx + tx, cy + 2, cx + tx + sway, cy + 17, r * 0.78f, col);
      }
    }
    return;
  }

  // Normalized scale S = 1.0 for 68 px hero Neon Drift, ~0.68 for 46 px Ember Tetra.
  const float S = def.body_length_px / 68.0f;
  auto spineWave = [&](float u) -> float {
    return fastSin(fish.swim_phase - u * 3.1f) * (1.2f + u * 5.8f) * S;
  };

  const float ny = spineWave(0.0f);
  const float dorsal_y = spineWave(0.42f);
  const float py = spineWave(0.78f);
  const float ty = spineWave(1.02f);
  const uint8_t ribs = def.rib_count;

  // Two-pass rendering: Pass 0 paints ALL soft outer blooms; Pass 1 paints ALL crisp cores on top.
  // Eliminates dark bloom notches where curves approach each other.
  for (int pass = 0; pass < 2; ++pass) {
    const uint16_t col = (pass == 0) ? glow_col : core_col;
    const float r_main = (pass == 0) ? glow_r : core_r;
    const float r_fin = (pass == 0) ? (core_r * 0.85f + 1.2f) : (core_r * 0.85f);

    // 1) Smooth curved open head arc (snout curve, no closed box).
    drawQuadCurve(22.0f * S, ny - 7.5f * S, 36.0f * S, ny, 22.0f * S, ny + 7.5f * S, r_main, col);

    // 2) Generously spaced curved kinetic rib-bone arcs `(((` (11*S px spacing -> zero fusion).
    for (uint8_t i = 0; i < ribs; ++i) {
      const float t_rib = (ribs > 1) ? (static_cast<float>(i) / static_cast<float>(ribs - 1)) : 0.5f;
      const float rx = (8.0f - 22.0f * t_rib) * S;
      const float u = 0.30f + t_rib * 0.36f;
      const float wy = spineWave(u);
      const float rh = (9.8f - t_rib * 3.4f) * S;
      const float curve_back = 4.6f * S;
      drawQuadCurve(rx, wy - rh, rx - curve_back, wy, rx, wy + rh, r_main, col);
    }

    // 3) Detached floating dorsal fin arc softly accentuating fish silhouette without closing outline.
    drawQuadCurve(10.0f * S, dorsal_y - 13.5f * S, -2.0f * S, dorsal_y - 18.0f * S,
                  -14.0f * S, dorsal_y - 11.2f * S, r_fin, col);

    // 4) Graceful sweeping crescent tail flowing with peak spine wave.
    drawQuadCurve(-36.0f * S, ty - 10.5f * S, -21.0f * S, py, -36.0f * S, ty + 10.5f * S,
                  r_main, col);
  }

  // 5) Crisp glowing hollow ring eye `o` drawn cleanly on top.
  const int32_t ex = toX(19.0f * S, spineWave(0.12f) - 1.0f * S);
  const int32_t ey = toY(19.0f * S, spineWave(0.12f) - 1.0f * S);
  const int32_t eye_rad = (S >= 0.85f) ? 4 : 3;
  dst.fillSmoothCircle(ex, ey, eye_rad + 1, glow_col);
  dst.fillSmoothCircle(ex, ey, eye_rad, accent_col);
  dst.fillCircle(ex, ey, std::max<int32_t>(1, eye_rad - 2), eye_hole);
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
