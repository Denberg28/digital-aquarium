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
  drawMotes(dst, origin_x, origin_y, width, sim);
  drawSeaweeds(dst, origin_x, origin_y, width, sim);
  drawAquascapeForeground(dst, origin_x, origin_y, width);
  drawShells(dst, origin_x, origin_y, width, sim);
  drawVisitors(dst, origin_x, origin_y, width, sim);
  drawCrawler(dst, origin_x, origin_y, width, sim);
  drawRipples(dst, origin_x, origin_y, width, sim);
  drawBubbles(dst, origin_x, origin_y, width, sim);
  drawPellets(dst, origin_x, origin_y, width, sim);
  drawFishes(dst, origin_x, origin_y, width, sim);
  drawBabyFish(dst, origin_x, origin_y, width, sim);
  drawBrightnessBar(dst, origin_x, origin_y, width, sim);
}

// UI — Pure ink-black water backdrop, shimmering surface wave, spider driftwood, and sloped substrate
void AquariumRenderer::drawWaterBackdrop(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y,
                                         int16_t width, float elapsed_sec) {
  for (int16_t row = 0; row < config::TILE_HEIGHT; ++row) {
    const int16_t world_y = origin_y + row;
    dst.drawFastHLine(0, row, width, bg_row_colors_[world_y]);
  }

  // Crisp luminous surface wave with subtle traveling overhead light glints.
  if (origin_y <= config::WATER_SURFACE_Y + 4 &&
      origin_y + config::TILE_HEIGHT >= config::WATER_SURFACE_Y - 4) {
    const uint16_t line_col = rgb888To565(config::COLOR_SURFACE_LINE);
    const uint16_t glow_col = rgb888To565(config::COLOR_SURFACE_GLOW);
    const uint16_t glint_col = rgb888To565(0x9EEBFFu);
    const int16_t x_start = std::max<int16_t>(0, (origin_x / 16) * 16);
    const int16_t x_end = std::min<int16_t>(config::TANK_WIDTH, origin_x + width + 16);
    int16_t prev_x = x_start;
    int16_t prev_y = static_cast<int16_t>(
                         config::WATER_SURFACE_Y +
                         fastSin(static_cast<float>(x_start) * 0.025f + elapsed_sec * 1.4f) * 1.5f) -
                     origin_y;

    for (int16_t wx = x_start + 16; wx <= x_end; wx += 16) {
      const float s = fastSin(static_cast<float>(wx) * 0.025f + elapsed_sec * 1.4f);
      const int16_t sy = static_cast<int16_t>(config::WATER_SURFACE_Y + s * 1.5f) - origin_y;
      dst.drawLine(prev_x - origin_x, prev_y + 1, wx - origin_x, sy + 1, glow_col);
      dst.drawLine(prev_x - origin_x, prev_y, wx - origin_x, sy, line_col);
      if (s > 0.78f && wx - 4 >= origin_x && wx + 4 <= origin_x + width) {
        dst.drawFastHLine(wx - origin_x - 3, sy, 6, glint_col);
      }
      prev_x = wx;
      prev_y = sy;
    }
  }

  // Minimalist spider-driftwood branch arching cleanly behind the left Iwagumi stone cluster.
  if (origin_y + config::TILE_HEIGHT >= 198 && origin_x <= 152 && origin_x + width >= 44) {
    const uint16_t wood_col = rgb888To565(config::COLOR_WOOD_CORE);
    const uint16_t hi_col = rgb888To565(config::COLOR_WOOD_HIGHLIGHT);
    const int32_t root_y = config::floorSurfaceY(52);
    auto branch = [&](int32_t x0, int32_t y0, int32_t x1, int32_t y1, float r) {
      dst.drawWideLine(x0 - origin_x, y0 - origin_y, x1 - origin_x, y1 - origin_y, r, wood_col);
      dst.drawLine(x0 - origin_x, y0 - 1 - origin_y, x1 - origin_x, y1 - 1 - origin_y, hi_col);
    };
    branch(52, root_y, 74, 260, config::STROKE_MEDIUM_PX);
    branch(74, 260, 98, 232, config::STROKE_MEDIUM_PX);
    branch(98, 232, 134, 210, config::STROKE_FINE_PX);
    branch(98, 232, 82, 204, config::STROKE_FINE_PX);
    branch(84, 246, 118, 238, config::STROKE_FINE_PX);
    branch(118, 238, 144, 228, config::STROKE_FINE_PX);
  }

  // Natural Iwagumi sloped substrate contour (gentle rock mounds + open sandy valley).
  if (origin_y + config::TILE_HEIGHT >= 288) {
    const uint16_t sub_col = rgb888To565(config::COLOR_SUBSTRATE);
    const uint16_t peb_col = rgb888To565(config::COLOR_PEBBLE);
    for (int16_t lx = 0; lx < width; ++lx) {
      const int16_t fy = config::floorSurfaceY(origin_x + lx);
      if (fy < origin_y + config::TILE_HEIGHT) {
        const int16_t local_y = std::max<int16_t>(0, fy - origin_y);
        dst.drawFastVLine(lx, local_y, config::TILE_HEIGHT - local_y, sub_col);
        if (fy >= origin_y && fy < origin_y + config::TILE_HEIGHT) {
          dst.drawPixel(lx, fy - origin_y, peb_col);
        }
      }
    }

    // Subtle open-valley sand pebbles along the central negative space.
    constexpr int16_t kPebbleX[] = {224, 276, 326};
    for (int16_t px : kPebbleX) {
      if (px + 14 >= origin_x && px - 14 <= origin_x + width) {
        const int16_t py = config::floorSurfaceY(px) + 8;
        dst.drawEllipse(px - origin_x, py - origin_y, 11, 3, peb_col);
      }
    }
  }
}

// UI — Iwagumi 3-stone Seiryu hardscape (Oyaishi, Fukuishi, Soeishi), Dwarf Hairgrass, & glass CO2 diffuser
// Drawn directly over Vallisneria roots for authentic front-to-back depth at 0 bytes extra RAM.
void AquariumRenderer::drawAquascapeForeground(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y,
                                               int16_t width) {
  if (origin_y + config::TILE_HEIGHT < 240) {
    return;
  }

  const int16_t region_right = origin_x + width;
  const uint16_t fill_col = rgb888To565(config::COLOR_STONE_FILL);
  const uint16_t edge_col = rgb888To565(config::COLOR_STONE_EDGE);
  const uint16_t ridge_col = rgb888To565(config::COLOR_STONE_RIDGE);

  auto drawStone5 = [&](int16_t x0, int16_t y0, int16_t x1, int16_t y1, int16_t x2, int16_t y2,
                        int16_t x3, int16_t y3, int16_t x4, int16_t y4, int16_t rx0, int16_t ry0,
                        int16_t rx1, int16_t ry1) {
    const int16_t min_x = std::min(x0, x1);
    const int16_t max_x = std::max(x3, x4);
    if (max_x < origin_x || min_x > region_right) {
      return;
    }
    const int32_t lx0 = x0 - origin_x, ly0 = y0 - origin_y;
    const int32_t lx1 = x1 - origin_x, ly1 = y1 - origin_y;
    const int32_t lx2 = x2 - origin_x, ly2 = y2 - origin_y;
    const int32_t lx3 = x3 - origin_x, ly3 = y3 - origin_y;
    const int32_t lx4 = x4 - origin_x, ly4 = y4 - origin_y;

    dst.fillTriangle(lx0, ly0, lx1, ly1, lx2, ly2, fill_col);
    dst.fillTriangle(lx0, ly0, lx2, ly2, lx4, ly4, fill_col);
    dst.fillTriangle(lx2, ly2, lx3, ly3, lx4, ly4, fill_col);

    // Crisp Seiryu stone facet lines and silhouette edges.
    dst.drawLine(lx2, ly2, rx0 - origin_x, ry0 - origin_y, ridge_col);
    dst.drawLine(rx0 - origin_x, ry0 - origin_y, rx1 - origin_x, ry1 - origin_y, ridge_col);
    dst.drawLine(lx0, ly0, lx1, ly1, edge_col);
    dst.drawLine(lx1, ly1, lx2, ly2, edge_col);
    dst.drawLine(lx2, ly2, lx3, ly3, edge_col);
    dst.drawLine(lx3, ly3, lx4, ly4, edge_col);
  };

  // 1) Fukuishi (Supporting secondary stone, left of Oyaishi)
  drawStone5(78, 296, 88, 276, 110, 267, 122, 280, 126, 294, 102, 282, 98, 292);
  // 2) Oyaishi (Hero focal Seiryu stone at golden-ratio left third, angled smoothly rightward)
  drawStone5(116, 294, 128, 266, 164, 246, 178, 268, 186, 295, 148, 274, 140, 292);
  // 3) Soeishi (Balancing accent stone on right third, leaning subtly toward open center valley)
  drawStone5(346, 296, 356, 276, 372, 265, 394, 274, 406, 294, 375, 281, 378, 292);

  // Low foreground Dwarf Hairgrass tufts nestled cleanly at the rock bases.
  const uint16_t grass_col = rgb888To565(config::COLOR_GRASS);
  constexpr int16_t kTuftX[] = {76, 122, 188, 344, 408};
  for (int16_t tx : kTuftX) {
    if (tx + 12 < origin_x || tx - 12 > region_right) {
      continue;
    }
    const int32_t bx = tx - origin_x;
    const int32_t by = config::floorSurfaceY(tx) + 1 - origin_y;
    dst.drawLine(bx - 1, by, bx - 7, by - 11, grass_col);
    dst.drawLine(bx, by, bx - 3, by - 15, grass_col);
    dst.drawLine(bx, by, bx + 2, by - 14, grass_col);
    dst.drawLine(bx + 1, by, bx + 7, by - 10, grass_col);
  }

  // Minimalist glass CO2 diffuser cup tucked discreetly at far-left corner (x=24).
  if (origin_x <= 34 && region_right >= 12) {
    const uint16_t glass_col = rgb888To565(0x2D7596u);
    const uint16_t disc_col = rgb888To565(0x9EEBFFu);
    const int32_t fy = config::floorSurfaceY(24) - origin_y;
    const int32_t cx = 24 - origin_x;
    // Delicate glass J-stem & cylindrical cup
    dst.drawFastVLine(cx - 8, fy - 24, 21, glass_col);
    dst.drawFastHLine(cx - 8, fy - 3, 9, glass_col);
    dst.drawFastVLine(cx, fy - 8, 6, glass_col);
    dst.drawFastVLine(cx - 5, fy - 14, 7, glass_col);
    dst.drawFastVLine(cx + 5, fy - 14, 7, glass_col);
    dst.drawFastHLine(cx - 5, fy - 8, 11, glass_col);
    // Crisp glowing ceramic CO2 disc at top of cup
    dst.drawFastHLine(cx - 4, fy - 12, 9, disc_col);
  }
}

// UI — Crisp 1 px floating plankton motes drifting gently with the live underwater tide
void AquariumRenderer::drawMotes(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y,
                                 int16_t width, const aquarium::AquariumSim& sim) {
  const int16_t region_bottom = origin_y + config::TILE_HEIGHT;
  const int16_t region_right = origin_x + width;
  const uint16_t bright_col = rgb888To565(config::COLOR_MOTE);
  const uint16_t dim_col = blendRgb888To565(config::COLOR_BG_BOTTOM, config::COLOR_MOTE, 0.55f);

  for (uint8_t i = 0; i < config::MAX_MOTES; ++i) {
    const aquarium::Mote& m = sim.motes()[i];
    const int16_t mx = static_cast<int16_t>(m.x);
    const int16_t my = static_cast<int16_t>(m.y);
    if (my < origin_y || my >= region_bottom || mx < origin_x || mx >= region_right) {
      continue;
    }
    dst.drawPixel(mx - origin_x, my - origin_y, (m.bright != 0u) ? bright_col : dim_col);
  }
}

// UI — Crisp pearlescent bottom seashells tumbled and swept away by floor currents
void AquariumRenderer::drawShells(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y,
                                  int16_t width, const aquarium::AquariumSim& sim) {
  const int16_t region_bottom = origin_y + config::TILE_HEIGHT;
  const int16_t region_right = origin_x + width;
  if (region_bottom < config::SUBSTRATE_TOP_Y - 12) {
    return;
  }

  for (uint8_t i = 0; i < config::MAX_SHELLS; ++i) {
    const aquarium::Shell& s = sim.shells()[i];
    if (!s.active || s.life <= 0.05f) {
      continue;
    }
    const int16_t sx_w = static_cast<int16_t>(s.x);
    const int16_t sy_w = static_cast<int16_t>(s.y);
    if (sy_w + 12 < origin_y || sy_w - 12 > region_bottom ||
        sx_w + 15 < origin_x || sx_w - 15 > region_right) {
      continue;
    }

    const uint32_t shell_rgb = aquarium::kShellColors[s.color_index % aquarium::kShellColorCount];
    const uint16_t rim_col = blendRgb888To565(config::COLOR_SUBSTRATE, shell_rgb, s.life * 0.95f);
    const uint16_t rib_col = blendRgb888To565(config::COLOR_SUBSTRATE, shell_rgb, s.life * 0.65f);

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
      dst.drawLine(hx, hy, p1x, p1y, rib_col);
      dst.drawLine(hx, hy, p2x, p2y, rib_col);
      dst.drawLine(hx, hy, p3x, p3y, rib_col);
      dst.drawLine(hx, hy, p0x, p0y, rim_col);
      dst.drawLine(p0x, p0y, p1x, p1y, rim_col);
      dst.drawLine(p1x, p1y, p2x, p2y, rim_col);
      dst.drawLine(p2x, p2y, p3x, p3y, rim_col);
      dst.drawLine(p3x, p3y, p4x, p4y, rim_col);
      dst.drawLine(p4x, p4y, hx, hy, rim_col);
    } else if (s.kind == aquarium::ShellKind::Spiral) {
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
      dst.drawLine(a4x, a4y, a5x, a5y, rib_col);
      dst.drawLine(a0x, a0y, a3x, a3y, rib_col);
    } else {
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
      dst.drawLine(c0x, c0y, c3x, c3y, rib_col);
    }
  }
}

// UI — Crisp single-pass continuous neon emerald kelp fronds bending gently with live tide
void AquariumRenderer::drawSeaweeds(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y,
                                    int16_t width, const aquarium::AquariumSim& sim) {
  const int16_t region_bottom = origin_y + config::TILE_HEIGHT;
  const int16_t region_right = origin_x + width;
  const uint16_t core_col = rgb888To565(config::COLOR_SEAWEED_CORE);
  const float t = sim.elapsedSec();
  const float tide_lean = sim.floorCurrent() * 12.0f;

  for (uint8_t i = 0; i < config::MAX_SEAWEED; ++i) {
    const aquarium::Seaweed& sw = sim.seaweeds()[i];
    const int16_t base_y = config::floorSurfaceY(static_cast<int16_t>(sw.base_x)) + 2;
    const int16_t top_y = static_cast<int16_t>(base_y - sw.height) - 6;
    const int16_t half_w = static_cast<int16_t>(sw.sway_amp + std::fabs(tide_lean) + 10.0f);
    if (region_bottom < top_y || sw.base_x + half_w < origin_x || sw.base_x - half_w > region_right) {
      continue;
    }

    const uint8_t segs = std::min<uint8_t>(sw.segments, 8);
    int32_t prev_x = static_cast<int32_t>(sw.base_x) - origin_x;
    int32_t prev_y = static_cast<int32_t>(base_y) - origin_y;

    for (uint8_t s = 1; s <= segs; ++s) {
      const float frac = static_cast<float>(s) / static_cast<float>(segs);
      const float sway = fastSin(t * sw.sway_speed + sw.phase_offset + frac * 2.4f) *
                             sw.sway_amp * frac +
                         tide_lean * frac * frac;
      const int32_t nx = static_cast<int32_t>(sw.base_x + sway) - origin_x;
      const int32_t ny = static_cast<int32_t>(base_y - sw.height * frac) - origin_y;
      dst.drawWideLine(prev_x, prev_y, nx, ny, config::STROKE_MEDIUM_PX, core_col);
      prev_x = nx;
      prev_y = ny;
    }
  }
}

// UI — Standardized crisp passing visitors (minnows reuse drawStandardBoneFish)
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

    if (v.kind == aquarium::VisitorKind::Minnow) {
      // Standardized micro Bold Kinetic-Bone fish matching the couple and child!
      drawStandardBoneFish(dst, origin_x, origin_y, v.x, v.y, v.facing, 0.0f, v.phase,
                           21.0f, 8.5f, 2, config::STROKE_FINE_PX,
                           config::COLOR_VISITOR_MINNOW, 0xE6FFF8u, 0.0f);
    } else if (v.kind == aquarium::VisitorKind::MoonJelly) {
      const int32_t cx = vx - origin_x;
      const int32_t cy = vy - origin_y;
      const int32_t dir = static_cast<int32_t>(v.facing);
      const uint16_t core_col = rgb888To565(config::COLOR_VISITOR_JELLY);
      const int32_t pulse = static_cast<int32_t>(fastSin(v.phase) * 3.0f);
      const int32_t bell_w = 12 + pulse;
      dst.drawWideLine(cx - bell_w, cy, cx - bell_w / 2, cy - 10, config::STROKE_MEDIUM_PX, core_col);
      dst.drawWideLine(cx - bell_w / 2, cy - 10, cx + bell_w / 2, cy - 10, config::STROKE_MEDIUM_PX, core_col);
      dst.drawWideLine(cx + bell_w / 2, cy - 10, cx + bell_w, cy, config::STROKE_MEDIUM_PX, core_col);
      for (int32_t tx = -6; tx <= 6; tx += 6) {
        const int32_t s1 = static_cast<int32_t>(fastSin(v.phase + tx * 0.4f) * 3.5f);
        const int32_t s2 = static_cast<int32_t>(fastSin(v.phase - 1.2f + tx * 0.4f) * 5.0f);
        dst.drawWideLine(cx + tx, cy + 2, cx + tx - dir * 2 + s1, cy + 12, config::STROKE_FINE_PX, core_col);
        dst.drawWideLine(cx + tx - dir * 2 + s1, cy + 12, cx + tx - dir * 5 + s2, cy + 22,
                         config::STROKE_FINE_PX, core_col);
      }
    } else {
      const int32_t cx = vx - origin_x;
      const int32_t cy = vy - origin_y;
      const int32_t dir = static_cast<int32_t>(v.facing);
      const uint16_t core_col = rgb888To565(config::COLOR_VISITOR_MANTA);
      const int32_t flap = static_cast<int32_t>(fastSin(v.phase) * 7.0f);
      const int32_t tail_sway = static_cast<int32_t>(fastSin(v.phase - 1.5f) * 4.0f);
      dst.drawWideLine(cx + dir * 22, cy, cx + dir * 4, cy - 14 + flap, config::STROKE_MEDIUM_PX, core_col);
      dst.drawWideLine(cx + dir * 4, cy - 14 + flap, cx - dir * 12, cy - 2, config::STROKE_MEDIUM_PX, core_col);
      dst.drawWideLine(cx + dir * 22, cy, cx + dir * 4, cy + 14 - flap / 2, config::STROKE_MEDIUM_PX, core_col);
      dst.drawWideLine(cx + dir * 4, cy + 14 - flap / 2, cx - dir * 12, cy + 2, config::STROKE_MEDIUM_PX, core_col);
      dst.drawWideLine(cx - dir * 12, cy, cx - dir * 26, cy + tail_sway / 2, config::STROKE_FINE_PX, core_col);
      dst.drawWideLine(cx - dir * 26, cy + tail_sway / 2, cx - dir * 38, cy + tail_sway,
                       config::STROKE_FINE_PX, core_col);
    }
  }
}

// UI — Standardized crisp single-pass bottom crawlers (mini neon crab & glass shrimp)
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
    const uint16_t core_col = rgb888To565(config::COLOR_CRAWLER_CRAB);
    const int32_t step_a = static_cast<int32_t>(fastSin(cr.phase) * 2.5f);
    const int32_t step_b = -step_a;
    const int32_t pinch = static_cast<int32_t>(fastSin(cr.phase * 0.7f) * 2.0f);

    dst.drawWideLine(cx - 9, cy - 2, cx - 5, cy - 7, config::STROKE_MEDIUM_PX, core_col);
    dst.drawWideLine(cx - 5, cy - 7, cx + 5, cy - 7, config::STROKE_MEDIUM_PX, core_col);
    dst.drawWideLine(cx + 5, cy - 7, cx + 9, cy - 2, config::STROKE_MEDIUM_PX, core_col);
    dst.drawWideLine(cx - 8, cy - 4, cx - 14, cy - 10 + pinch, config::STROKE_FINE_PX, core_col);
    dst.drawWideLine(cx - 14, cy - 10 + pinch, cx - 11, cy - 13 + pinch, config::STROKE_FINE_PX, core_col);
    dst.drawWideLine(cx + 8, cy - 4, cx + 14, cy - 10 - pinch, config::STROKE_FINE_PX, core_col);
    dst.drawWideLine(cx + 14, cy - 10 - pinch, cx + 11, cy - 13 - pinch, config::STROKE_FINE_PX, core_col);
    dst.drawWideLine(cx - 7, cy - 1, cx - 13, cy + 4 + step_a, config::STROKE_FINE_PX, core_col);
    dst.drawWideLine(cx - 4, cy - 1, cx - 8, cy + 5 + step_b, config::STROKE_FINE_PX, core_col);
    dst.drawWideLine(cx + 4, cy - 1, cx + 8, cy + 5 + step_a, config::STROKE_FINE_PX, core_col);
    dst.drawWideLine(cx + 7, cy - 1, cx + 13, cy + 4 + step_b, config::STROKE_FINE_PX, core_col);
    dst.fillCircle(cx - 3, cy - 9, 1, 0xFFFFu);
    dst.fillCircle(cx + 3, cy - 9, 1, 0xFFFFu);
  } else {
    const uint16_t core_col = rgb888To565(config::COLOR_CRAWLER_SHRIMP);
    const int32_t d = static_cast<int32_t>(cr.dir);
    const int32_t leg = static_cast<int32_t>(fastSin(cr.phase) * 2.0f);
    const int32_t ant = static_cast<int32_t>(fastSin(cr.phase * 0.6f) * 3.0f);

    dst.drawWideLine(cx + d * 10, cy - 4, cx + d * 2, cy - 8, config::STROKE_MEDIUM_PX, core_col);
    dst.drawWideLine(cx + d * 2, cy - 8, cx - d * 7, cy - 4, config::STROKE_MEDIUM_PX, core_col);
    dst.drawWideLine(cx - d * 7, cy - 4, cx - d * 13, cy - 1, config::STROKE_FINE_PX, core_col);
    dst.drawWideLine(cx + d * 10, cy - 5, cx + d * 3, cy - 13 + ant, config::STROKE_FINE_PX, core_col);
    dst.drawWideLine(cx + d * 3, cy - 13 + ant, cx - d * 6, cy - 14 + ant, config::STROKE_FINE_PX, core_col);
    dst.drawWideLine(cx + d * 4, cy - 3, cx + d * 6, cy + 4 + leg, config::STROKE_FINE_PX, core_col);
    dst.drawWideLine(cx, cy - 3, cx + d * 1, cy + 4 - leg, config::STROKE_FINE_PX, core_col);
    dst.drawWideLine(cx - d * 4, cy - 2, cx - d * 4, cy + 4 + leg, config::STROKE_FINE_PX, core_col);
    dst.fillCircle(cx + d * 9, cy - 5, 1, 0xFFFFu);
  }
}

// UI — Crisp expanding tap ripples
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
    const uint16_t col = blendRgb888To565(config::COLOR_BG_BOTTOM, base_col, fade * 0.92f);
    dst.drawEllipse(rx - origin_x, ry - origin_y, rx_rad, ry_rad, col);
  }
}

// UI — Razor-crisp hollow cyan bubbles (`o` rings, zero foggy blur)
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
    dst.fillCircle(lx, ly, rad, rim_col);
    dst.fillCircle(lx, ly, std::max<int16_t>(1, rad - 1), inner_col);
    dst.drawPixel(lx - 1, ly - 1, 0xFFFFu);
  }
}

// UI — Crisp glowing amber-gold food pellets (sharp hollow ring, zero muddy brown halo)
void AquariumRenderer::drawPellets(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y,
                                   int16_t width, const aquarium::AquariumSim& sim) {
  const int16_t region_bottom = origin_y + config::TILE_HEIGHT;
  const int16_t region_right = origin_x + width;
  const uint16_t center_col = rgb888To565(config::COLOR_BG_BOTTOM);

  for (uint8_t i = 0; i < config::MAX_PELLETS; ++i) {
    const aquarium::Pellet& p = sim.pellets()[i];
    if (!p.active) {
      continue;
    }
    const int16_t px = static_cast<int16_t>(p.x);
    const int16_t py = static_cast<int16_t>(p.y);
    const int16_t r = static_cast<int16_t>(p.radius);
    if (py + r + 3 < origin_y || py - r - 3 > region_bottom ||
        px + r + 3 < origin_x || px - r - 3 > region_right) {
      continue;
    }

    float brightness = 1.0f;
    if (p.on_floor) {
      brightness = std::max(0.18f, 1.0f - (p.floor_age / config::PELLET_FLOOR_TTL_SEC));
    }
    const uint16_t core_col =
        blendRgb888To565(config::COLOR_BG_BOTTOM, config::COLOR_PELLET_CORE, brightness);

    const int16_t lx = px - origin_x;
    const int16_t ly = py - origin_y;
    dst.fillCircle(lx, ly, r, core_col);
    if (r >= 3) {
      dst.fillCircle(lx, ly, r - 2, center_col);
    }
  }
}

// UI — Resident couple & marketplace fish using the unified Bold Kinetic-Bone design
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
    const int16_t pad_x = static_cast<int16_t>(def.body_length_px * 0.62f + 10.0f);
    const int16_t pad_y =
        static_cast<int16_t>(def.body_height_px * 0.72f + def.body_length_px * 0.28f + 10.0f);
    const int16_t fx = static_cast<int16_t>(fish.x);
    const int16_t fy = static_cast<int16_t>(fish.y);

    if (fy + pad_y < origin_y || fy - pad_y > region_bottom ||
        fx + pad_x < origin_x || fx - pad_x > region_right) {
      continue;
    }

    if (fish.species == aquarium::SpeciesId::MoonJelly) {
      const uint16_t core_col = rgb888To565(def.core_color);
      const float pulse = fastSin(sim.elapsedSec() * 3.0f + fish.swim_phase) * 2.5f;
      const int32_t cx = fx - origin_x;
      const int32_t cy = fy - origin_y;
      dst.drawWideLine(cx - 12 - static_cast<int32_t>(pulse), cy, cx, cy - 12,
                       config::STROKE_MEDIUM_PX, core_col);
      dst.drawWideLine(cx, cy - 12, cx + 12 + static_cast<int32_t>(pulse), cy,
                       config::STROKE_MEDIUM_PX, core_col);
      for (int16_t tx = -7; tx <= 7; tx += 7) {
        const int32_t sway = static_cast<int32_t>(fastSin(fish.swim_phase + tx * 0.5f) * 4.5f);
        dst.drawWideLine(cx + tx, cy + 2, cx + tx + sway, cy + 17, config::STROKE_FINE_PX, core_col);
      }
      continue;
    }

    drawStandardBoneFish(dst, origin_x, origin_y, fish.x, fish.y, fish.facing, fish.pitch,
                         fish.swim_phase, def.body_length_px, def.body_height_px, def.rib_count,
                         def.stroke_radius_px, def.core_color, def.accent_color, fish.glow_boost);
  }
}

// UI — Growing distinct-color child fish using the exact same standardized Bold Kinetic-Bone design
void AquariumRenderer::drawBabyFish(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y,
                                    int16_t width, const aquarium::AquariumSim& sim) {
  const aquarium::BabyFish& baby = sim.baby();
  if (!baby.active) {
    return;
  }

  const float body_len = 58.0f * baby.scale;
  const float body_h = 22.0f * baby.scale;
  const int16_t pad_x = static_cast<int16_t>(body_len * 0.62f + 10.0f);
  const int16_t pad_y = static_cast<int16_t>(body_h * 0.72f + body_len * 0.28f + 10.0f);
  const int16_t bx = static_cast<int16_t>(baby.x);
  const int16_t by = static_cast<int16_t>(baby.y);
  if (by + pad_y < origin_y || by - pad_y > origin_y + config::TILE_HEIGHT ||
      bx + pad_x < origin_x || bx - pad_x > origin_x + width) {
    return;
  }

  const aquarium::BabyPalette& pal = aquarium::getBabyPalette(baby.color_index);
  const uint8_t ribs = (baby.scale < 0.50f) ? 2u : 3u;
  const float stroke_r = std::max(config::STROKE_FINE_PX,
                                  std::min(config::STROKE_MEDIUM_PX, baby.scale * config::STROKE_HERO_PX));
  drawStandardBoneFish(dst, origin_x, origin_y, baby.x, baby.y, baby.facing, baby.pitch,
                       baby.swim_phase, body_len, body_h, ribs, stroke_r,
                       pal.core_color, pal.accent_color, baby.glow_boost);
}

// UI — Unified Bold Kinetic-Bone Fish (`> o ((( >`)
// Single-pass crisp rounded strokes against pure ink-black water: zero foggy halo,
// wide clean spacing between ribs so bones never fuse, 2x faster rendering.
void AquariumRenderer::drawStandardBoneFish(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y,
                                            float world_x, float world_y, int8_t facing,
                                            float pitch, float swim_phase, float body_length_px,
                                            float body_height_px, uint8_t rib_count, float stroke_r,
                                            uint32_t core_rgb, uint32_t accent_rgb,
                                            float glow_boost) {
  const float dir = static_cast<float>(facing);
  const float cp = std::cos(pitch);
  const float sp = std::sin(pitch);

  const uint16_t core_col = (glow_boost > 0.05f)
                                ? blendRgb888To565(core_rgb, 0xFFFFFFu, glow_boost * 0.65f)
                                : rgb888To565(core_rgb);
  const uint16_t accent_col = rgb888To565(accent_rgb);
  const uint16_t eye_hole = rgb888To565(config::COLOR_BG_BOTTOM);

  auto toX = [&](float lx, float ly) -> int32_t {
    return static_cast<int32_t>(std::lround(world_x + dir * (lx * cp - ly * sp))) - origin_x;
  };
  auto toY = [&](float lx, float ly) -> int32_t {
    return static_cast<int32_t>(std::lround(world_y + (lx * sp + ly * cp))) - origin_y;
  };
  auto stroke = [&](float x0, float y0, float x1, float y1) {
    dst.drawWideLine(toX(x0, y0), toY(x0, y0), toX(x1, y1), toY(x1, y1), stroke_r, core_col);
  };

  const float half_len = body_length_px * 0.5f;
  const float half_h = body_height_px * 0.5f;
  const float scale = body_length_px / 58.0f;
  auto spineWave = [&](float u) -> float {
    return fastSin(swim_phase - u * 3.1f) * (1.0f + u * 4.8f) * scale;
  };

  // 1) Crisp open nose chevron `>` at front (no outer outline).
  const float nose_y = spineWave(0.0f);
  const float nose_x = half_len;
  const float brow_x = half_len * 0.60f;
  const float brow_h = half_h * 0.50f;
  stroke(nose_x, nose_y, brow_x, nose_y - brow_h);
  stroke(nose_x, nose_y, brow_x, nose_y + brow_h);

  // 2) Generously spaced floating bold curved rib-bones `(((` riding the spine wave.
  const float rib_front_x = half_len * 0.10f;
  const float rib_back_x = -half_len * 0.44f;
  for (uint8_t r = 0; r < rib_count; ++r) {
    const float t_rib =
        (rib_count > 1) ? (static_cast<float>(r) / static_cast<float>(rib_count - 1)) : 0.5f;
    const float rx = rib_front_x + (rib_back_x - rib_front_x) * t_rib;
    const float u = 0.28f + t_rib * 0.42f;
    const float wy = spineWave(u);
    const float height_scale = 0.96f - t_rib * 0.34f;
    const float rh = half_h * height_scale;
    const float curve_dx = 3.8f * scale * height_scale;
    const float tilt_dx = fastSin(swim_phase - u * 3.1f + 1.2f) * 1.2f * scale;

    stroke(rx - curve_dx + tilt_dx, wy - rh, rx, wy);
    stroke(rx, wy, rx - curve_dx - tilt_dx, wy + rh);
  }

  // 3) Sweeping open forked tail chevron `>` trailing with peak wave motion.
  const float collar_x = -half_len * 0.68f;
  const float collar_y = spineWave(0.76f);
  const float fork_tip_x = -half_len * 1.08f;
  const float fork_tip_y = spineWave(1.0f);
  const float fork_h = half_h * 0.88f;
  stroke(collar_x, collar_y, fork_tip_x, fork_tip_y - fork_h);
  stroke(collar_x, collar_y, fork_tip_x, fork_tip_y + fork_h);

  // 4) Sharp hollow ring eye `o` on top (zero muddy glow fringe).
  const int32_t ex = toX(half_len * 0.36f, spineWave(0.16f));
  const int32_t ey = toY(half_len * 0.36f, spineWave(0.16f));
  const int32_t eye_rad = (body_height_px >= 19.0f) ? 4 : (body_height_px >= 12.0f ? 3 : 2);
  dst.fillCircle(ex, ey, eye_rad, accent_col);
  if (eye_rad >= 3) {
    dst.fillCircle(ex, ey, eye_rad - 2, eye_hole);
  }
}

// UI — Minimal anti-bleed fade-away left-edge brightness bar & sun icon
// Renders strictly inside dirty tile col 0 while fading; vanishes to 0 pixels on pure black water.
void AquariumRenderer::drawBrightnessBar(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y,
                                         int16_t width, const aquarium::AquariumSim& sim) {
  const float alpha = sim.brightnessHudAlpha();
  if (alpha <= 0.01f) {
    return;
  }

  const int16_t region_bottom = origin_y + config::TILE_HEIGHT;
  const int16_t region_right = origin_x + width;
  const int16_t cx_w = config::BRIGHTNESS_BAR_X;
  const int16_t top_w = config::BRIGHTNESS_BAR_TOP_Y;
  const int16_t bot_w = config::BRIGHTNESS_BAR_BOTTOM_Y;

  if (region_right < cx_w - 10 || origin_x > cx_w + 10 ||
      region_bottom < top_w - 22 || origin_y > bot_w + 6) {
    return;
  }

  const uint16_t track_col = blendRgb888To565(config::COLOR_BG_BOTTOM, config::COLOR_HUD_TRACK, alpha);
  const uint16_t border_col = blendRgb888To565(config::COLOR_BG_BOTTOM, config::COLOR_HUD_BORDER, alpha);
  const uint16_t fill_col = blendRgb888To565(config::COLOR_BG_BOTTOM, config::COLOR_HUD_FILL, alpha);
  const uint16_t cap_col = blendRgb888To565(config::COLOR_BG_BOTTOM, 0xE8FFFFu, alpha);

  const int32_t cx = cx_w - origin_x;
  const int32_t top = top_w - origin_y;
  const int32_t bar_h = bot_w - top_w;

  // 1) Minimalist sun ring icon cleanly above the capsule.
  const int32_t sun_y = top - 12;
  dst.drawCircle(cx, sun_y, 3, fill_col);
  dst.drawFastVLine(cx, sun_y - 6, 2, border_col);
  dst.drawFastVLine(cx, sun_y + 5, 2, border_col);
  dst.drawFastHLine(cx - 6, sun_y, 2, border_col);
  dst.drawFastHLine(cx + 5, sun_y, 2, border_col);

  // 2) Recessed dark capsule & thin outline (zero bright glare/bleed).
  dst.fillRoundRect(cx - 4, top, 9, bar_h, 4, track_col);
  dst.drawRoundRect(cx - 4, top, 9, bar_h, 4, border_col);

  // 3) Crisp neon cyan level fill rising proportionally to perceptual backlightNorm().
  const int32_t inner_h = bar_h - 4;
  const int32_t fill_h = static_cast<int32_t>(std::lround(sim.backlightNorm() * static_cast<float>(inner_h)));
  if (fill_h > 0) {
    const int32_t fill_y = (bot_w - 2 - fill_h) - origin_y;
    dst.fillRoundRect(cx - 2, fill_y, 5, fill_h, 2, fill_col);
    dst.drawFastHLine(cx - 1, fill_y, 3, cap_col);
  }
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
