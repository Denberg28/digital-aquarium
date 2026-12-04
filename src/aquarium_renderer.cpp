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

void AquariumRenderer::rebuildThemeLuts(aquarium::TankBiomeId tank_id) {
  const aquarium::TankThemeDef& theme = aquarium::getTankThemeDef(tank_id);
  const uint8_t raw_id = static_cast<uint8_t>(theme.id);
  rendered_tank_id_ = theme.id;

  // Precompute pure-ink-black-anchored background gradient (zero TFT fog, maximum neon contrast).
  for (int16_t y = 0; y < config::TANK_HEIGHT; ++y) {
    const float t = std::min(1.0f, (static_cast<float>(y) / static_cast<float>(config::TANK_HEIGHT - 1)) * 1.45f);
    bg_row_colors_[y] = blendRgb888To565(theme.bg_top_rgb, config::COLOR_BG_BOTTOM, t);
  }
  // Precompute O(1) floor contour LUT (eliminates floating-point math during tile rendering).
  for (int16_t x = 0; x < config::TANK_WIDTH; ++x) {
    floor_y_lut_[x] = config::floorSurfaceY(x, raw_id);
  }
  invalidateAll();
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

  rebuildThemeLuts(aquarium::TankBiomeId::IwagumiNature);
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

  if (rendered_tank_id_ != sim.activeTank()) {
    rebuildThemeLuts(sim.activeTank());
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
  drawWaterBackdrop(dst, origin_x, origin_y, width, sim);
  drawMotes(dst, origin_x, origin_y, width, sim);
  drawSeaweeds(dst, origin_x, origin_y, width, sim);
  drawAquascapeForeground(dst, origin_x, origin_y, width, sim);
  drawShells(dst, origin_x, origin_y, width, sim);
  drawVisitors(dst, origin_x, origin_y, width, sim);
  drawCrawler(dst, origin_x, origin_y, width, sim);
  drawRipples(dst, origin_x, origin_y, width, sim);
  drawBubbles(dst, origin_x, origin_y, width, sim);
  drawPellets(dst, origin_x, origin_y, width, sim);
  drawFishes(dst, origin_x, origin_y, width, sim);
  drawBabyFish(dst, origin_x, origin_y, width, sim);
  drawFireflies(dst, origin_x, origin_y, width, sim);
  drawBrightnessBar(dst, origin_x, origin_y, width, sim);
  drawTankBanner(dst, origin_x, origin_y, width, sim);
}

// UI — Pure ink-black water backdrop, shimmering surface wave, biome background hardscape & LUT seabed
void AquariumRenderer::drawWaterBackdrop(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y,
                                         int16_t width, const aquarium::AquariumSim& sim) {
  const aquarium::TankBiomeId tank = sim.activeTank();
  const aquarium::TankThemeDef& theme = aquarium::getTankThemeDef(tank);
  const float elapsed_sec = sim.elapsedSec();
  const int16_t region_bottom = origin_y + config::TILE_HEIGHT;
  const int16_t region_right = origin_x + width;

  for (int16_t row = 0; row < config::TILE_HEIGHT; ++row) {
    const int16_t world_y = origin_y + row;
    dst.drawFastHLine(0, row, width, bg_row_colors_[world_y]);
  }

  // Crisp luminous surface wave with subtle traveling overhead light glints.
  if (origin_y <= config::WATER_SURFACE_Y + 4 && region_bottom >= config::WATER_SURFACE_Y - 4) {
    const uint16_t line_col = rgb888To565(theme.surface_line_rgb);
    const uint16_t glow_col = rgb888To565(theme.surface_glow_rgb);
    const uint16_t glint_col = blendRgb888To565(theme.surface_line_rgb, 0xFFFFFFu, 0.55f);
    const int16_t x_start = std::max<int16_t>(0, (origin_x / 16) * 16);
    const int16_t x_end = std::min<int16_t>(config::TANK_WIDTH, region_right + 16);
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
      if (s > 0.78f && wx - 4 >= origin_x && wx + 4 <= region_right) {
        dst.drawFastHLine(wx - origin_x - 3, sy, 6, glint_col);
      }
      prev_x = wx;
      prev_y = sy;
    }
  }

  // Biome-specific mid/upper background hardscape (zero extra RAM, zero fog).
  if (tank == aquarium::TankBiomeId::IwagumiNature) {
    // Minimalist spider-driftwood branch arching cleanly behind the left Seiryu stone cluster.
    if (region_bottom >= 198 && origin_x <= 152 && region_right >= 44) {
      const uint16_t wood_col = rgb888To565(config::COLOR_WOOD_CORE);
      const uint16_t hi_col = rgb888To565(config::COLOR_WOOD_HIGHLIGHT);
      const int32_t root_y = floor_y_lut_[52];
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
  } else if (tank == aquarium::TankBiomeId::ZenKoiPond) {
    // Floating emerald lily pads & crisp pink lotus flower resting on the pond surface!
    if (origin_y <= 40 && region_bottom >= 8) {
      const uint16_t pad_fill = rgb888To565(0x062418u);
      const uint16_t pad_edge = rgb888To565(0x2BE87Au);
      const uint16_t lotus_col = rgb888To565(theme.accent_a_rgb);
      const uint16_t lotus_hi = rgb888To565(0xFFD6E6u);

      auto drawPad = [&](int16_t px, int16_t rx, bool with_lotus) {
        if (px + rx + 8 < origin_x || px - rx - 8 > region_right) return;
        const int32_t lx = px - origin_x;
        const int32_t ly = config::WATER_SURFACE_Y + 2 - origin_y;
        dst.fillEllipse(lx, ly, rx, 4, pad_fill);
        dst.drawEllipse(lx, ly, rx, 4, pad_edge);
        if (with_lotus) {
          dst.drawLine(lx - 10, ly - 1, lx - 5, ly - 8, lotus_col);
          dst.drawLine(lx - 5, ly - 8, lx, ly - 2, lotus_col);
          dst.drawLine(lx + 10, ly - 1, lx + 5, ly - 8, lotus_col);
          dst.drawLine(lx + 5, ly - 8, lx, ly - 2, lotus_col);
          dst.drawLine(lx - 4, ly - 2, lx, ly - 11, lotus_hi);
          dst.drawLine(lx + 4, ly - 2, lx, ly - 11, lotus_hi);
        }
      };
      drawPad(124, 26, true);
      drawPad(168, 16, false);
      drawPad(348, 24, false);
      drawPad(386, 14, true);
    }
  } else if (tank == aquarium::TankBiomeId::CoralReefLagoon) {
    // Tall branching neon Staghorn coral silhouettes rising from both reef shelves.
    if (region_bottom >= 180) {
      const uint16_t pink_col = rgb888To565(theme.accent_a_rgb);
      const uint16_t lav_col = rgb888To565(theme.accent_b_rgb);
      auto coral = [&](int32_t x0, int32_t y0, int32_t x1, int32_t y1, uint16_t col, float r) {
        dst.drawWideLine(x0 - origin_x, y0 - origin_y, x1 - origin_x, y1 - origin_y, r, col);
      };
      if (origin_x <= 156 && region_right >= 48) {
        coral(68, floor_y_lut_[68], 64, 232, pink_col, config::STROKE_MEDIUM_PX);
        coral(64, 232, 52, 204, pink_col, config::STROKE_FINE_PX);
        coral(64, 232, 78, 200, pink_col, config::STROKE_FINE_PX);
        coral(78, 200, 92, 186, pink_col, config::STROKE_FINE_PX);
        coral(136, floor_y_lut_[136], 138, 244, lav_col, config::STROKE_MEDIUM_PX);
        coral(138, 244, 124, 218, lav_col, config::STROKE_FINE_PX);
        coral(138, 244, 152, 222, lav_col, config::STROKE_FINE_PX);
      }
      if (origin_x <= 440 && region_right >= 340) {
        coral(414, floor_y_lut_[414], 418, 226, pink_col, config::STROKE_MEDIUM_PX);
        coral(418, 226, 402, 198, pink_col, config::STROKE_FINE_PX);
        coral(418, 226, 434, 196, pink_col, config::STROKE_FINE_PX);
        coral(354, floor_y_lut_[354], 350, 242, lav_col, config::STROKE_MEDIUM_PX);
        coral(350, 242, 338, 218, lav_col, config::STROKE_FINE_PX);
        coral(350, 242, 364, 220, lav_col, config::STROKE_FINE_PX);
      }
    }
  } else if (tank == aquarium::TankBiomeId::BambooSanctuary) {
    // Tall serene segmented underwater bamboo culms with horizontal nodes and crisp leaf shoots.
    const uint16_t stalk_col = rgb888To565(0x0D5E38u);
    const uint16_t node_col = rgb888To565(theme.accent_a_rgb);
    const uint16_t leaf_col = rgb888To565(theme.flora_core_rgb);
    constexpr int16_t kStalks[4][2] = {{46, 52}, {84, 78}, {396, 70}, {434, 46}};
    for (int i = 0; i < 4; ++i) {
      const int16_t sx = kStalks[i][0];
      const int16_t top_y = kStalks[i][1];
      if (sx + 26 < origin_x || sx - 26 > region_right || region_bottom < top_y) continue;
      const int32_t lx = sx - origin_x;
      const int32_t bot_y = floor_y_lut_[sx];
      dst.drawWideLine(lx, top_y - origin_y, lx, bot_y - origin_y, 2.0f, stalk_col);
      for (int16_t ny = top_y + 28; ny < bot_y - 12; ny += 44) {
        if (ny + 18 >= origin_y && ny - 18 <= region_bottom) {
          dst.drawFastHLine(lx - 3, ny - origin_y, 7, node_col);
          const int32_t dir = ((i + (ny / 44)) & 1) ? 1 : -1;
          dst.drawLine(lx, ny - origin_y, lx + dir * 16, ny - 9 - origin_y, leaf_col);
          dst.drawLine(lx, ny - origin_y, lx + dir * 12, ny - 14 - origin_y, node_col);
        }
      }
    }
  } else if (tank == aquarium::TankBiomeId::AbyssalTrench) {
    // Jagged deep volcanic basalt spires rising along far-left and far-right canyon walls.
    if (region_bottom >= 175) {
      const uint16_t fill_col = rgb888To565(0x060512u);
      const uint16_t edge_col = rgb888To565(0x2F2966u);
      auto spire = [&](int16_t x0, int16_t y0, int16_t x1, int16_t y1, int16_t x2, int16_t y2) {
        if (x2 < origin_x || x0 > region_right) return;
        dst.fillTriangle(x0 - origin_x, y0 - origin_y, x1 - origin_x, y1 - origin_y,
                         x2 - origin_x, y2 - origin_y, fill_col);
        dst.drawLine(x0 - origin_x, y0 - origin_y, x1 - origin_x, y1 - origin_y, edge_col);
        dst.drawLine(x1 - origin_x, y1 - origin_y, x2 - origin_x, y2 - origin_y, edge_col);
      };
      spire(0, 294, 38, 184, 72, 292);
      spire(410, 292, 446, 178, 479, 294);
    }
  } else if (tank == aquarium::TankBiomeId::AmazonBlackwater) {
    // Dramatic overhanging Amazon cypress root arches descending from the surface into mid-water!
    if (origin_y <= 190) {
      const uint16_t root_col = rgb888To565(theme.accent_a_rgb);
      const uint16_t hi_col = rgb888To565(theme.accent_b_rgb);
      auto root = [&](int32_t x0, int32_t y0, int32_t x1, int32_t y1, float r) {
        dst.drawWideLine(x0 - origin_x, y0 - origin_y, x1 - origin_x, y1 - origin_y, r, root_col);
        dst.drawLine(x0 - origin_x, y0 - 1 - origin_y, x1 - origin_x, y1 - 1 - origin_y, hi_col);
      };
      if (origin_x <= 210) {
        root(44, config::WATER_SURFACE_Y, 64, 78, config::STROKE_HERO_PX);
        root(64, 78, 108, 134, config::STROKE_MEDIUM_PX);
        root(108, 134, 152, 168, config::STROKE_FINE_PX);
        root(64, 78, 42, 146, config::STROKE_FINE_PX);
        root(92, 114, 136, 118, config::STROKE_FINE_PX);
      }
      if (region_right >= 330) {
        root(428, config::WATER_SURFACE_Y, 404, 82, config::STROKE_HERO_PX);
        root(404, 82, 366, 138, config::STROKE_MEDIUM_PX);
        root(366, 138, 342, 172, config::STROKE_FINE_PX);
        root(404, 82, 434, 148, config::STROKE_FINE_PX);
      }
    }
  } else if (tank == aquarium::TankBiomeId::MidnightPier) {
    // Sunken wooden harbor pier pilings, cross-bracing, hanging warm lantern & crescent moon!
    const uint16_t pil_fill = rgb888To565(0x0B101Eu);
    const uint16_t pil_edge = rgb888To565(theme.accent_a_rgb);
    const uint16_t pil_hi = rgb888To565(0x7898C6u);
    const uint16_t lantern_col = rgb888To565(theme.accent_b_rgb);
    const uint16_t moon_col = rgb888To565(0xECE6D4u);

    if (origin_x <= 156) {
      constexpr int16_t kPilings[3] = {28, 72, 116};
      for (int16_t px_u : kPilings) {
        if (px_u + 8 < origin_x || px_u - 8 > region_right) continue;
        const int16_t top_y = config::WATER_SURFACE_Y - 6;
        const int16_t bot_y = floor_y_lut_[px_u] + 2;
        dst.fillRect(px_u - 4 - origin_x, top_y - origin_y, 9, bot_y - top_y, pil_fill);
        dst.drawFastVLine(px_u - 4 - origin_x, top_y - origin_y, bot_y - top_y, pil_hi);
        dst.drawFastVLine(px_u + 4 - origin_x, top_y - origin_y, bot_y - top_y, pil_edge);
      }
      if (origin_y <= config::WATER_SURFACE_Y + 60) {
        dst.fillRect(0 - origin_x, config::WATER_SURFACE_Y - 9 - origin_y, 142, 4, pil_edge);
        dst.drawFastHLine(0 - origin_x, config::WATER_SURFACE_Y - 9 - origin_y, 142, pil_hi);
        dst.drawLine(28 - origin_x, 42 - origin_y, 72 - origin_x, 78 - origin_y, pil_edge);
        dst.drawLine(72 - origin_x, 78 - origin_y, 116 - origin_x, 42 - origin_y, pil_edge);
        // Hanging warm pier lantern at x=138 + soft reflection ripples
        dst.drawFastVLine(138 - origin_x, 4 - origin_y, 9, pil_hi);
        dst.fillRoundRect(134 - origin_x, 11 - origin_y, 9, 8, 2, lantern_col);
        dst.drawFastHLine(132 - origin_x, 26 - origin_y, 13, blendRgb888To565(0x000000u, theme.accent_b_rgb, 0.55f));
        dst.drawFastHLine(134 - origin_x, 32 - origin_y, 9, blendRgb888To565(0x000000u, theme.accent_b_rgb, 0.35f));
      }
    }
    // Crisp crescent moon in upper-right night sky
    if (origin_y <= 22 && region_right >= 412 && origin_x <= 448) {
      dst.fillCircle(428 - origin_x, 10 - origin_y, 7, moon_col);
      dst.fillCircle(431 - origin_x, 9 - origin_y, 6, bg_row_colors_[10]);
    }
  } else if (tank == aquarium::TankBiomeId::ToriiShrine) {
    // Floating crimson Torii shrine gate standing in still water + warm paper lantern + moon!
    const uint16_t gate_fill = rgb888To565(0x4A1B20u);
    const uint16_t gate_hi = rgb888To565(theme.accent_a_rgb);
    const uint16_t lan_col = rgb888To565(theme.accent_b_rgb);
    const uint16_t moon_col = rgb888To565(0xF6E6C6u);

    if (origin_y <= 68 && region_right >= 166 && origin_x <= 314) {
      // Twin Torii pillars emerging from the water + faint submerged reflections
      for (int16_t tx : {198, 282}) {
        dst.fillRect(tx - 4 - origin_x, 4 - origin_y, 9, 20, gate_fill);
        dst.drawRect(tx - 4 - origin_x, 4 - origin_y, 9, 20, gate_hi);
        dst.fillRect(tx - 3 - origin_x, 24 - origin_y, 7, 36, rgb888To565(0x1A0B0Eu));
      }
      // Upper curved kasagi lintel & lower nuki beam
      dst.fillRect(172 - origin_x, 3 - origin_y, 136, 4, gate_fill);
      dst.drawRect(172 - origin_x, 3 - origin_y, 136, 4, gate_hi);
      dst.fillRect(184 - origin_x, 11 - origin_y, 112, 3, gate_hi);
      // Warm floating paper lantern centered between Torii pillars + shimmer reflection
      dst.fillRoundRect(235 - origin_x, 13 - origin_y, 10, 9, 2, lan_col);
      dst.drawFastHLine(232 - origin_x, 26 - origin_y, 16, blendRgb888To565(0x000000u, theme.accent_b_rgb, 0.55f));
      dst.drawFastHLine(234 - origin_x, 32 - origin_y, 12, blendRgb888To565(0x000000u, theme.accent_b_rgb, 0.35f));
      dst.drawFastHLine(236 - origin_x, 38 - origin_y, 8, blendRgb888To565(0x000000u, theme.accent_b_rgb, 0.22f));
    }
    if (origin_y <= 22 && region_right >= 406 && origin_x <= 442) {
      dst.fillCircle(422 - origin_x, 10 - origin_y, 7, moon_col);
      dst.fillCircle(425 - origin_x, 9 - origin_y, 6, bg_row_colors_[10]);
    }
  } else if (tank == aquarium::TankBiomeId::SunkenRuins) {
    // Submerged ancient fluted stone temple columns & broken lintel architrave
    if (region_bottom >= 152) {
      const uint16_t col_fill = rgb888To565(0x0A1B18u);
      const uint16_t col_edge = rgb888To565(theme.accent_a_rgb);
      const uint16_t col_hi = rgb888To565(theme.accent_b_rgb);
      constexpr int16_t kCols[4][3] = {{64, 162, 1}, {116, 204, 0}, {364, 198, 0}, {416, 158, 1}};
      for (int i = 0; i < 4; ++i) {
        const int16_t cx = kCols[i][0];
        const int16_t ty = kCols[i][1];
        const bool has_cap = (kCols[i][2] != 0);
        if (cx + 16 < origin_x || cx - 16 > region_right) continue;
        const int16_t by = floor_y_lut_[cx] + 2;
        dst.fillRect(cx - 8 - origin_x, ty - origin_y, 17, by - ty, col_fill);
        dst.drawRect(cx - 8 - origin_x, ty - origin_y, 17, by - ty, col_edge);
        dst.drawFastVLine(cx - 3 - origin_x, ty + 4 - origin_y, by - ty - 8, col_hi);
        dst.drawFastVLine(cx + 3 - origin_x, ty + 4 - origin_y, by - ty - 8, col_hi);
        if (has_cap) {
          dst.fillRect(cx - 12 - origin_x, ty - 5 - origin_y, 25, 6, col_edge);
          dst.drawFastHLine(cx - 12 - origin_x, ty - 5 - origin_y, 25, col_hi);
        }
      }
      if (origin_y <= 162 && region_bottom >= 150 && origin_x <= 132) {
        dst.drawWideLine(52 - origin_x, 155 - origin_y, 128 - origin_x, 155 - origin_y, 1.8f, col_hi);
      }
    }
  } else if (tank == aquarium::TankBiomeId::CoastalCliffs) {
    // Terraced basalt coastal stone cliffs on left + lonely lighthouse on right + constellation stars
    const uint16_t cliff_fill = rgb888To565(0x0B1222u);
    const uint16_t cliff_edge = rgb888To565(theme.accent_a_rgb);
    const uint16_t cliff_hi = rgb888To565(0x7EA4D6u);
    const uint16_t light_col = rgb888To565(theme.accent_b_rgb);

    if (origin_x <= 122) {
      // Stepped submerged cliff ledges descending from surface into deep sea
      dst.fillRect(0 - origin_x, 6 - origin_y, 44, 240, cliff_fill);
      dst.fillRect(44 - origin_x, 14 - origin_y, 32, 165, cliff_fill);
      dst.drawFastHLine(0 - origin_x, 6 - origin_y, 44, cliff_hi);
      dst.drawFastHLine(44 - origin_x, 14 - origin_y, 32, cliff_hi);
      dst.drawLine(76 - origin_x, 14 - origin_y, 44 - origin_x, 246 - origin_y, cliff_edge);
    }
    if (origin_y <= 24 && region_right >= 390) {
      // Lonely lighthouse silhouette on right cliff
      dst.fillTriangle(396 - origin_x, 20 - origin_y, 434 - origin_x, 13 - origin_y,
                       479 - origin_x, 20 - origin_y, cliff_edge);
      dst.fillRect(429 - origin_x, 4 - origin_y, 7, 12, cliff_hi);
      dst.fillRect(430 - origin_x, 2 - origin_y, 5, 4, light_col);
      // Soft horizontal lighthouse beacon glint
      dst.drawFastHLine(368 - origin_x, 4 - origin_y, 60, blendRgb888To565(0x000000u, theme.accent_b_rgb, 0.36f));
    }
    if (origin_y <= 16) {
      // Subtle constellation star dots across midnight sky
      constexpr int16_t kStars[5][2] = {{142, 7}, {178, 4}, {216, 9}, {258, 5}, {296, 10}};
      for (int i = 0; i < 5; ++i) {
        if (kStars[i][0] >= origin_x && kStars[i][0] < region_right &&
            kStars[i][1] >= origin_y && kStars[i][1] < region_bottom) {
          dst.drawPixel(kStars[i][0] - origin_x, kStars[i][1] - origin_y, light_col);
        }
      }
    }
  }

  // O(1) LUT sloped seabed contour for all 6 biomes.
  if (region_bottom >= 278) {
    const uint16_t sub_col = rgb888To565(theme.substrate_rgb);
    const uint16_t peb_col = rgb888To565(theme.pebble_rgb);
    for (int16_t lx = 0; lx < width; ++lx) {
      const int16_t fy = floor_y_lut_[origin_x + lx];
      if (fy < region_bottom) {
        const int16_t local_y = std::max<int16_t>(0, fy - origin_y);
        dst.drawFastVLine(lx, local_y, config::TILE_HEIGHT - local_y, sub_col);
        if (fy >= origin_y && fy < region_bottom) {
          dst.drawPixel(lx, fy - origin_y, peb_col);
        }
      }
    }

    constexpr int16_t kPebbleX[] = {224, 276, 326};
    for (int16_t px : kPebbleX) {
      if (px + 14 >= origin_x && px - 14 <= region_right) {
        const int16_t py = floor_y_lut_[px] + 8;
        dst.drawEllipse(px - origin_x, py - origin_y, 11, 3, peb_col);
      }
    }
  }
}

// UI — Per-biome foreground hardscape drawn cleanly over flora roots (zero extra RAM, zero fog)
void AquariumRenderer::drawAquascapeForeground(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y,
                                               int16_t width, const aquarium::AquariumSim& sim) {
  const int16_t region_bottom = origin_y + config::TILE_HEIGHT;
  if (region_bottom < 236) {
    return;
  }

  const aquarium::TankBiomeId tank = sim.activeTank();
  const aquarium::TankThemeDef& theme = aquarium::getTankThemeDef(tank);
  const int16_t region_right = origin_x + width;

  auto drawStone5 = [&](int16_t x0, int16_t y0, int16_t x1, int16_t y1, int16_t x2, int16_t y2,
                        int16_t x3, int16_t y3, int16_t x4, int16_t y4, int16_t rx0, int16_t ry0,
                        int16_t rx1, int16_t ry1, uint16_t fill_col, uint16_t edge_col,
                        uint16_t ridge_col) {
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

    dst.drawLine(lx2, ly2, rx0 - origin_x, ry0 - origin_y, ridge_col);
    dst.drawLine(rx0 - origin_x, ry0 - origin_y, rx1 - origin_x, ry1 - origin_y, ridge_col);
    dst.drawLine(lx0, ly0, lx1, ly1, edge_col);
    dst.drawLine(lx1, ly1, lx2, ly2, edge_col);
    dst.drawLine(lx2, ly2, lx3, ly3, edge_col);
    dst.drawLine(lx3, ly3, lx4, ly4, edge_col);
  };

  if (tank == aquarium::TankBiomeId::IwagumiNature) {
    const uint16_t fill_col = rgb888To565(config::COLOR_STONE_FILL);
    const uint16_t edge_col = rgb888To565(config::COLOR_STONE_EDGE);
    const uint16_t ridge_col = rgb888To565(config::COLOR_STONE_RIDGE);

    drawStone5(78, 296, 88, 276, 110, 267, 122, 280, 126, 294, 102, 282, 98, 292, fill_col, edge_col, ridge_col);
    drawStone5(116, 294, 128, 266, 164, 246, 178, 268, 186, 295, 148, 274, 140, 292, fill_col, edge_col, ridge_col);
    drawStone5(346, 296, 356, 276, 372, 265, 394, 274, 406, 294, 375, 281, 378, 292, fill_col, edge_col, ridge_col);

    const uint16_t grass_col = rgb888To565(config::COLOR_GRASS);
    constexpr int16_t kTuftX[] = {76, 122, 188, 344, 408};
    for (int16_t tx : kTuftX) {
      if (tx + 12 < origin_x || tx - 12 > region_right) continue;
      const int32_t bx = tx - origin_x;
      const int32_t by = floor_y_lut_[tx] + 1 - origin_y;
      dst.drawLine(bx - 1, by, bx - 7, by - 11, grass_col);
      dst.drawLine(bx, by, bx - 3, by - 15, grass_col);
      dst.drawLine(bx, by, bx + 2, by - 14, grass_col);
      dst.drawLine(bx + 1, by, bx + 7, by - 10, grass_col);
    }

    // Far-left corner minimalist glass CO2 diffuser cup (x=24).
    if (origin_x <= 34 && region_right >= 12) {
      const uint16_t glass_col = rgb888To565(0x2D7596u);
      const uint16_t disc_col = rgb888To565(0x9EEBFFu);
      const int32_t fy = floor_y_lut_[24] - origin_y;
      const int32_t cx = 24 - origin_x;
      dst.drawFastVLine(cx - 8, fy - 24, 21, glass_col);
      dst.drawFastHLine(cx - 8, fy - 3, 9, glass_col);
      dst.drawFastVLine(cx, fy - 8, 6, glass_col);
      dst.drawFastVLine(cx - 5, fy - 14, 7, glass_col);
      dst.drawFastVLine(cx + 5, fy - 14, 7, glass_col);
      dst.drawFastHLine(cx - 5, fy - 8, 11, glass_col);
      dst.drawFastHLine(cx - 4, fy - 12, 9, disc_col);
    }
  } else if (tank == aquarium::TankBiomeId::ZenKoiPond) {
    // Smooth rounded river boulders nestled on terraced pond banks.
    const uint16_t rock_fill = rgb888To565(0x061214u);
    const uint16_t rock_edge = rgb888To565(theme.accent_b_rgb);
    const uint16_t moss_col = rgb888To565(theme.flora_core_rgb);
    constexpr int16_t kRiverRocks[4][4] = {
        {64, 294, 34, 14}, {112, 298, 24, 10}, {376, 298, 26, 11}, {422, 294, 32, 14}};
    for (int i = 0; i < 4; ++i) {
      const int16_t rx = kRiverRocks[i][0], ry = kRiverRocks[i][1];
      const int16_t rw = kRiverRocks[i][2], rh = kRiverRocks[i][3];
      if (rx + rw < origin_x || rx - rw > region_right) continue;
      dst.fillEllipse(rx - origin_x, ry - origin_y, rw, rh, rock_fill);
      dst.drawEllipse(rx - origin_x, ry - origin_y, rw, rh, rock_edge);
      dst.drawLine(rx - rw / 2 - origin_x, ry - rh + 2 - origin_y,
                   rx + rw / 3 - origin_x, ry - rh + 2 - origin_y, moss_col);
    }
  } else if (tank == aquarium::TankBiomeId::CoralReefLagoon) {
    // Sculpted reef rock shelves + vivid sea anemone crown tufts.
    const uint16_t fill_col = rgb888To565(0x07101Cu);
    const uint16_t edge_col = rgb888To565(0x285A82u);
    const uint16_t ridge_col = rgb888To565(0x3B82B8u);
    drawStone5(54, 296, 74, 272, 106, 264, 142, 274, 158, 296, 106, 279, 98, 292, fill_col, edge_col, ridge_col);
    drawStone5(330, 296, 348, 274, 384, 264, 416, 272, 434, 296, 384, 279, 392, 292, fill_col, edge_col, ridge_col);

    // Vivid swaying sea anemone crown tips nestled along reef shelves.
    const uint16_t tip_col = rgb888To565(0x5CFFC4u);
    const uint16_t stem_col = rgb888To565(theme.accent_a_rgb);
    constexpr int16_t kAnemX[] = {104, 148, 346, 386};
    for (int16_t ax : kAnemX) {
      if (ax + 12 < origin_x || ax - 12 > region_right) continue;
      const int32_t bx = ax - origin_x;
      const int32_t by = floor_y_lut_[ax] - 2 - origin_y;
      const int32_t sway = static_cast<int32_t>(fastSin(sim.elapsedSec() * 2.2f + ax * 0.1f) * 3.0f);
      for (int32_t dx = -6; dx <= 6; dx += 4) {
        dst.drawLine(bx + dx / 2, by, bx + dx + sway, by - 12, stem_col);
        dst.drawPixel(bx + dx + sway, by - 13, tip_col);
      }
    }
  } else if (tank == aquarium::TankBiomeId::BambooSanctuary) {
    // Layered zen temple stepping slate slabs + delicate moss tufts.
    const uint16_t fill_col = rgb888To565(0x051210u);
    const uint16_t edge_col = rgb888To565(theme.accent_b_rgb);
    const uint16_t hi_col = rgb888To565(theme.accent_a_rgb);
    auto slab = [&](int16_t x, int16_t y, int16_t w, int16_t h) {
      if (x + w < origin_x || x > region_right) return;
      dst.fillRoundRect(x - origin_x, y - origin_y, w, h, 3, fill_col);
      dst.drawRoundRect(x - origin_x, y - origin_y, w, h, 3, edge_col);
      dst.drawFastHLine(x + 4 - origin_x, y - origin_y, w - 8, hi_col);
    };
    slab(56, 286, 68, 12);
    slab(72, 276, 44, 10);
    slab(356, 286, 72, 12);
    slab(372, 276, 42, 10);
  } else if (tank == aquarium::TankBiomeId::AbyssalTrench) {
    // Twin glowing volcanic hydrothermal vent chimneys + bioluminescent tube-worm tufts.
    const uint16_t fill_col = rgb888To565(0x070614u);
    const uint16_t edge_col = rgb888To565(0x3D357Au);
    const uint16_t glow_a = rgb888To565(theme.accent_a_rgb);
    const uint16_t glow_b = rgb888To565(theme.accent_b_rgb);
    auto vent = [&](int16_t cx, uint16_t rim_col) {
      if (cx + 26 < origin_x || cx - 26 > region_right) return;
      const int16_t by = floor_y_lut_[cx] + 6;
      const int16_t ty = by - 30;
      dst.fillTriangle(cx - 22 - origin_x, by - origin_y, cx - 8 - origin_x, ty - origin_y,
                       cx + 8 - origin_x, ty - origin_y, fill_col);
      dst.fillTriangle(cx - 22 - origin_x, by - origin_y, cx + 8 - origin_x, ty - origin_y,
                       cx + 22 - origin_x, by - origin_y, fill_col);
      dst.drawLine(cx - 22 - origin_x, by - origin_y, cx - 8 - origin_x, ty - origin_y, edge_col);
      dst.drawLine(cx + 22 - origin_x, by - origin_y, cx + 8 - origin_x, ty - origin_y, edge_col);
      dst.drawFastHLine(cx - 8 - origin_x, ty - origin_y, 17, rim_col);
      dst.drawFastHLine(cx - 5 - origin_x, ty - 1 - origin_y, 11, 0xFFFFu);
    };
    vent(104, glow_a);
    vent(374, glow_b);
  } else if (tank == aquarium::TankBiomeId::AmazonBlackwater) {
    // Sunken driftwood log + ribbed broad Amazon sword rosettes on left & right.
    const uint16_t wood_col = rgb888To565(theme.accent_a_rgb);
    const uint16_t hi_col = rgb888To565(theme.accent_b_rgb);
    const uint16_t leaf_col = rgb888To565(theme.flora_core_rgb);
    if (origin_x <= 200 && region_right >= 64) {
      const int32_t y0 = floor_y_lut_[78] - 4 - origin_y;
      const int32_t y1 = floor_y_lut_[176] - origin_y;
      dst.drawWideLine(78 - origin_x, y0, 176 - origin_x, y1, 2.4f, wood_col);
      dst.drawLine(78 - origin_x, y0 - 2, 176 - origin_x, y1 - 2, hi_col);
    }
    constexpr int16_t kSwordX[] = {94, 152, 376};
    for (int16_t sx : kSwordX) {
      if (sx + 16 < origin_x || sx - 16 > region_right) continue;
      const int32_t bx = sx - origin_x;
      const int32_t by = floor_y_lut_[sx] + 1 - origin_y;
      dst.drawLine(bx, by, bx - 12, by - 16, leaf_col);
      dst.drawLine(bx, by, bx - 4, by - 22, leaf_col);
      dst.drawLine(bx, by, bx + 5, by - 20, leaf_col);
      dst.drawLine(bx, by, bx + 13, by - 14, leaf_col);
    }
  }
}

// UI — Crisp 1 px floating plankton motes drifting gently with the live underwater tide
void AquariumRenderer::drawMotes(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y,
                                 int16_t width, const aquarium::AquariumSim& sim) {
  const aquarium::TankThemeDef& theme = aquarium::getTankThemeDef(sim.activeTank());
  const int16_t region_bottom = origin_y + config::TILE_HEIGHT;
  const int16_t region_right = origin_x + width;
  const uint16_t bright_col = rgb888To565(theme.mote_rgb);
  const uint16_t dim_col = blendRgb888To565(config::COLOR_BG_BOTTOM, theme.mote_rgb, 0.55f);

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

// UI — Random nocturnal bioluminescent fireflies (warm amber-gold & pale silver-aqua)
void AquariumRenderer::drawFireflies(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y,
                                     int16_t width, const aquarium::AquariumSim& sim) {
  const int16_t region_bottom = origin_y + config::TILE_HEIGHT;
  const int16_t region_right = origin_x + width;

  for (uint8_t i = 0; i < config::MAX_FIREFLIES; ++i) {
    const aquarium::Firefly& ff = sim.fireflies()[i];
    if (!ff.active) {
      continue;
    }
    const int16_t fx = static_cast<int16_t>(ff.x);
    const int16_t fy = static_cast<int16_t>(ff.y);
    if (fy + 6 < origin_y || fy - 6 > region_bottom ||
        fx + 6 < origin_x || fx - 6 > region_right) {
      continue;
    }

    // Smooth fade-in (1.4s), gentle breathing blink, and soft fade-out (1.8s)
    float env = 1.0f;
    if (ff.age < 1.4f) {
      env = ff.age / 1.4f;
    } else if (ff.age > ff.lifetime - 1.8f) {
      env = std::max(0.0f, (ff.lifetime - ff.age) / 1.8f);
    }
    const float s = 0.5f + 0.5f * fastSin(ff.blink_phase);
    const float glow = env * (0.28f + 0.72f * s * s);
    if (glow <= 0.04f) {
      continue;
    }

    const uint32_t base_rgb =
        (ff.warm_gold != 0u) ? config::COLOR_FIREFLY_GOLD : config::COLOR_FIREFLY_SILVER;
    const uint16_t halo_col = blendRgb888To565(config::COLOR_BG_BOTTOM, base_rgb, glow * 0.28f);
    const uint16_t mid_col = blendRgb888To565(config::COLOR_BG_BOTTOM, base_rgb, glow * 0.85f);
    const uint16_t core_col = blendRgb888To565(base_rgb, 0xFFFFFFu, glow * 0.75f);

    const int16_t lx = fx - origin_x;
    const int16_t ly = fy - origin_y;
    const int16_t r = static_cast<int16_t>(ff.radius);
    dst.drawCircle(lx, ly, r + 2, halo_col);
    dst.fillCircle(lx, ly, r, mid_col);
    dst.drawPixel(lx, ly, core_col);
  }
}

// UI — Crisp pearlescent bottom seashells tumbled and swept away by floor currents
void AquariumRenderer::drawShells(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y,
                                  int16_t width, const aquarium::AquariumSim& sim) {
  const int16_t region_bottom = origin_y + config::TILE_HEIGHT;
  const int16_t region_right = origin_x + width;
  if (region_bottom < config::SUBSTRATE_TOP_Y - 22) {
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
      const int32_t hx = rx(0.0f, r * 0.45f), hy = ry(0.0f, r * 0.45f);
      const int32_t p0x = rx(-r * 0.95f, -r * 0.20f), p0y = ry(-r * 0.95f, -r * 0.20f);
      const int32_t p1x = rx(-r * 0.45f, -r * 0.72f), p1y = ry(-r * 0.45f, -r * 0.72f);
      const int32_t p2x = rx(0.0f, -r * 0.85f), p2y = ry(0.0f, -r * 0.85f);
      const int32_t p3x = rx(r * 0.45f, -r * 0.72f), p3y = ry(r * 0.45f, -r * 0.72f);
      const int32_t p4x = rx(r * 0.95f, -r * 0.20f), p4y = ry(r * 0.95f, -r * 0.20f);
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
      const int32_t a0x = rx(-r * 0.9f, r * 0.35f), a0y = ry(-r * 0.9f, r * 0.35f);
      const int32_t a1x = rx(-r * 0.3f, -r * 0.65f), a1y = ry(-r * 0.3f, -r * 0.65f);
      const int32_t a2x = rx(r * 0.65f, -r * 0.45f), a2y = ry(r * 0.65f, -r * 0.45f);
      const int32_t a3x = rx(r * 0.85f, r * 0.35f), a3y = ry(r * 0.85f, r * 0.35f);
      const int32_t a4x = rx(0.0f, r * 0.35f), a4y = ry(0.0f, r * 0.35f);
      const int32_t a5x = rx(r * 0.18f, -r * 0.12f), a5y = ry(r * 0.18f, -r * 0.12f);
      dst.drawLine(a0x, a0y, a1x, a1y, rim_col);
      dst.drawLine(a1x, a1y, a2x, a2y, rim_col);
      dst.drawLine(a2x, a2y, a3x, a3y, rim_col);
      dst.drawLine(a3x, a3y, a4x, a4y, rim_col);
      dst.drawLine(a4x, a4y, a5x, a5y, rib_col);
      dst.drawLine(a0x, a0y, a3x, a3y, rib_col);
    } else {
      const int32_t c0x = rx(-r * 0.95f, r * 0.25f), c0y = ry(-r * 0.95f, r * 0.25f);
      const int32_t c1x = rx(-r * 0.45f, -r * 0.60f), c1y = ry(-r * 0.45f, -r * 0.60f);
      const int32_t c2x = rx(r * 0.45f, -r * 0.60f), c2y = ry(r * 0.45f, -r * 0.60f);
      const int32_t c3x = rx(r * 0.95f, r * 0.25f), c3y = ry(r * 0.95f, r * 0.25f);
      dst.drawLine(c0x, c0y, c1x, c1y, rim_col);
      dst.drawLine(c1x, c1y, c2x, c2y, rim_col);
      dst.drawLine(c2x, c2y, c3x, c3y, rim_col);
      dst.drawLine(c0x, c0y, c3x, c3y, rib_col);
    }
  }
}

// UI — Crisp single-pass swaying biome flora (Vallisneria, reeds, coral fronds, tube-worms, swords)
void AquariumRenderer::drawSeaweeds(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y,
                                    int16_t width, const aquarium::AquariumSim& sim) {
  const aquarium::TankThemeDef& theme = aquarium::getTankThemeDef(sim.activeTank());
  const int16_t region_bottom = origin_y + config::TILE_HEIGHT;
  const int16_t region_right = origin_x + width;
  const uint16_t core_col = rgb888To565(theme.flora_core_rgb);
  const float t = sim.elapsedSec();
  const float tide_lean = sim.floorCurrent() * 12.0f;

  for (uint8_t i = 0; i < config::MAX_SEAWEED; ++i) {
    const aquarium::Seaweed& sw = sim.seaweeds()[i];
    const int16_t clamped_bx = std::max<int16_t>(0, std::min<int16_t>(config::TANK_WIDTH - 1,
                                                                      static_cast<int16_t>(sw.base_x)));
    const int16_t base_y = floor_y_lut_[clamped_bx] + 2;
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
    if (!v.active) continue;

    int16_t pad_x = 22, pad_y = 14;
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
      drawStandardBoneFish(dst, origin_x, origin_y, v.x, v.y, v.facing, 0.0f, v.phase,
                           21.0f, 8.5f, 2, config::STROKE_FINE_PX,
                           aquarium::FishBreedStyle::SleekTetra,
                           config::COLOR_VISITOR_MINNOW, config::COLOR_VISITOR_MINNOW,
                           0xE6FFF8u, 0.0f);
    } else if (v.kind == aquarium::VisitorKind::MoonJelly) {
      const int32_t cx = vx - origin_x, cy = vy - origin_y, dir = static_cast<int32_t>(v.facing);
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
      const int32_t cx = vx - origin_x, cy = vy - origin_y, dir = static_cast<int32_t>(v.facing);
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
  if (!cr.active) return;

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
  const aquarium::TankThemeDef& theme = aquarium::getTankThemeDef(sim.activeTank());
  const int16_t region_bottom = origin_y + config::TILE_HEIGHT;
  const int16_t region_right = origin_x + width;

  for (uint8_t i = 0; i < config::MAX_RIPPLES; ++i) {
    const aquarium::Ripple& r = sim.ripples()[i];
    if (!r.active) continue;
    const int16_t rx = static_cast<int16_t>(r.x);
    const int16_t ry = static_cast<int16_t>(r.y);
    const int16_t rx_rad = static_cast<int16_t>(r.radius);
    const int16_t ry_rad = std::max<int16_t>(2, static_cast<int16_t>(r.radius * 0.35f));

    if (ry + ry_rad + 2 < origin_y || ry - ry_rad - 2 > region_bottom ||
        rx + rx_rad + 2 < origin_x || rx - rx_rad - 2 > region_right) {
      continue;
    }

    const float fade = 1.0f - (r.age / r.duration);
    const uint32_t base_col = r.is_feed_splash ? config::COLOR_PELLET_CORE : theme.surface_line_rgb;
    const uint16_t col = blendRgb888To565(config::COLOR_BG_BOTTOM, base_col, fade * 0.92f);
    dst.drawEllipse(rx - origin_x, ry - origin_y, rx_rad, ry_rad, col);
  }
}

// UI — Razor-crisp hollow bubbles (`o` rings tinted to active biome, zero foggy blur)
void AquariumRenderer::drawBubbles(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y,
                                   int16_t width, const aquarium::AquariumSim& sim) {
  const aquarium::TankThemeDef& theme = aquarium::getTankThemeDef(sim.activeTank());
  const int16_t region_bottom = origin_y + config::TILE_HEIGHT;
  const int16_t region_right = origin_x + width;
  const uint16_t rim_col = rgb888To565(theme.bubble_rim_rgb);
  const uint16_t inner_col = rgb888To565(config::COLOR_BUBBLE_INNER);

  for (uint8_t i = 0; i < config::MAX_BUBBLES; ++i) {
    const aquarium::Bubble& b = sim.bubbles()[i];
    if (!b.active) continue;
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
    if (!p.active) continue;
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

// UI — Resident couple & marketplace fish using unified Bold Kinetic-Bone breed styles
void AquariumRenderer::drawFishes(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y,
                                  int16_t width, const aquarium::AquariumSim& sim) {
  const int16_t region_bottom = origin_y + config::TILE_HEIGHT;
  const int16_t region_right = origin_x + width;

  for (uint8_t i = 0; i < config::MAX_FISH; ++i) {
    const aquarium::Fish& fish = sim.fishes()[i];
    if (!fish.active) continue;
    const aquarium::SpeciesDef& def = aquarium::getSpeciesDef(fish.species);
    const float extra_x = (def.breed_style == aquarium::FishBreedStyle::Swordtail) ? 28.0f : 18.0f;
    const float extra_y = (def.breed_style == aquarium::FishBreedStyle::RoyalAngel) ? 24.0f : 12.0f;
    const int16_t pad_x = static_cast<int16_t>(def.body_length_px * 0.72f + extra_x);
    const int16_t pad_y = static_cast<int16_t>(def.body_height_px * 0.85f +
                                               def.body_length_px * 0.28f + extra_y);
    const int16_t fx = static_cast<int16_t>(fish.x);
    const int16_t fy = static_cast<int16_t>(fish.y);

    if (fy + pad_y < origin_y || fy - pad_y > region_bottom ||
        fx + pad_x < origin_x || fx - pad_x > region_right) {
      continue;
    }

    if (fish.species == aquarium::SpeciesId::MoonJelly) {
      const uint16_t core_col = rgb888To565(def.core_color);
      const float pulse = fastSin(sim.elapsedSec() * 3.0f + fish.swim_phase) * 2.5f;
      const int32_t cx = fx - origin_x, cy = fy - origin_y;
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
                         def.stroke_radius_px, def.breed_style, def.core_color, def.glow_color,
                         def.accent_color, fish.glow_boost);
  }
}

// UI — Growing distinct-color child fish using the active biome's parent breed morphology
void AquariumRenderer::drawBabyFish(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y,
                                    int16_t width, const aquarium::AquariumSim& sim) {
  const aquarium::BabyFish& baby = sim.baby();
  if (!baby.active) return;

  const aquarium::TankThemeDef& theme = aquarium::getTankThemeDef(sim.activeTank());
  const aquarium::SpeciesDef& parent_def = aquarium::getSpeciesDef(theme.species_a);

  const float body_len = 58.0f * baby.scale;
  const bool tall_breed = (parent_def.breed_style == aquarium::FishBreedStyle::AmazonDiscus ||
                           parent_def.breed_style == aquarium::FishBreedStyle::RoyalAngel);
  const float body_h = (tall_breed ? 28.0f : 22.0f) * baby.scale;
  const int16_t pad_x = static_cast<int16_t>(body_len * 0.85f + 16.0f);
  const int16_t pad_y = static_cast<int16_t>(body_h * 1.15f + body_len * 0.28f + 14.0f);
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
                       parent_def.breed_style, pal.core_color, pal.accent_color,
                       pal.accent_color, baby.glow_boost);
}

// UI — Unified Bold Kinetic-Bone Fish (`> o ((( >`) with 8 authentic breed silhouettes
void AquariumRenderer::drawStandardBoneFish(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y,
                                            float world_x, float world_y, int8_t facing,
                                            float pitch, float swim_phase, float body_length_px,
                                            float body_height_px, uint8_t rib_count, float stroke_r,
                                            aquarium::FishBreedStyle breed, uint32_t core_rgb,
                                            uint32_t secondary_rgb, uint32_t accent_rgb,
                                            float glow_boost) {
  const float dir = static_cast<float>(facing);
  const float cp = std::cos(pitch);
  const float sp = std::sin(pitch);

  const uint16_t core_col = (glow_boost > 0.05f)
                                ? blendRgb888To565(core_rgb, 0xFFFFFFu, glow_boost * 0.65f)
                                : rgb888To565(core_rgb);
  const uint16_t sec_col = (glow_boost > 0.05f)
                               ? blendRgb888To565(secondary_rgb, 0xFFFFFFu, glow_boost * 0.55f)
                               : rgb888To565(secondary_rgb);
  const uint16_t accent_col = rgb888To565(accent_rgb);
  const uint16_t eye_hole = rgb888To565(config::COLOR_BG_BOTTOM);

  auto toX = [&](float lx, float ly) -> int32_t {
    return static_cast<int32_t>(std::lround(world_x + dir * (lx * cp - ly * sp))) - origin_x;
  };
  auto toY = [&](float lx, float ly) -> int32_t {
    return static_cast<int32_t>(std::lround(world_y + (lx * sp + ly * cp))) - origin_y;
  };
  auto strokeCol = [&](float x0, float y0, float x1, float y1, float r, uint16_t col) {
    dst.drawWideLine(toX(x0, y0), toY(x0, y0), toX(x1, y1), toY(x1, y1), r, col);
  };

  const float half_len = body_length_px * 0.5f;
  const float half_h = body_height_px * 0.5f;
  const float scale = body_length_px / 58.0f;
  auto spineWave = [&](float u) -> float {
    return fastSin(swim_phase - u * 3.1f) * (1.0f + u * 4.8f) * scale;
  };

  // Special regal silhouette: tall diamond Royal Angelfish with sweeping dorsal & ventral streamers
  if (breed == aquarium::FishBreedStyle::RoyalAngel) {
    const float sway = fastSin(swim_phase) * 3.2f * scale;
    const float sway2 = fastSin(swim_phase - 1.2f) * 5.0f * scale;
    const float nx = half_len * 0.96f;
    const float tx = -half_len * 0.86f;
    const float top_y = -half_h * 0.95f;
    const float bot_y = half_h * 0.95f;
    // Crisp regal diamond body outline
    strokeCol(nx, 0.0f, half_len * 0.08f, top_y, stroke_r, core_col);
    strokeCol(half_len * 0.08f, top_y, tx, 0.0f, stroke_r, core_col);
    strokeCol(nx, 0.0f, half_len * 0.08f, bot_y, stroke_r, core_col);
    strokeCol(half_len * 0.08f, bot_y, tx, 0.0f, stroke_r, core_col);
    // Vertical zebra-gold body stripes
    strokeCol(half_len * 0.26f, -half_h * 0.68f, half_len * 0.26f, half_h * 0.68f, config::STROKE_FINE_PX, sec_col);
    strokeCol(-half_len * 0.14f, -half_h * 0.72f, -half_len * 0.14f, half_h * 0.72f, config::STROKE_FINE_PX, accent_col);
    strokeCol(-half_len * 0.48f, -half_h * 0.44f, -half_len * 0.48f, half_h * 0.44f, config::STROKE_FINE_PX, sec_col);
    // Sweeping crescent dorsal & ventral angel streamers
    strokeCol(half_len * 0.08f, top_y, -half_len * 0.68f, -half_h * 1.75f + sway * 0.5f, stroke_r * 0.85f, sec_col);
    strokeCol(-half_len * 0.68f, -half_h * 1.75f + sway * 0.5f, -half_len * 1.22f, -half_h * 1.98f + sway2, config::STROKE_FINE_PX, accent_col);
    strokeCol(half_len * 0.08f, bot_y, -half_len * 0.68f, half_h * 1.75f - sway * 0.5f, stroke_r * 0.85f, sec_col);
    strokeCol(-half_len * 0.68f, half_h * 1.75f - sway * 0.5f, -half_len * 1.22f, half_h * 1.98f - sway2, config::STROKE_FINE_PX, accent_col);
    // Delicate triple-ray veil tail
    strokeCol(tx, 0.0f, -half_len * 1.42f, -half_h * 0.52f + sway, config::STROKE_FINE_PX, core_col);
    strokeCol(tx, 0.0f, -half_len * 1.32f, sway * 0.6f, config::STROKE_FINE_PX, accent_col);
    strokeCol(tx, 0.0f, -half_len * 1.42f, half_h * 0.52f + sway, config::STROKE_FINE_PX, core_col);
    // Hollow ring eye
    const int32_t ex = toX(half_len * 0.52f, -half_h * 0.16f);
    const int32_t ey = toY(half_len * 0.52f, -half_h * 0.16f);
    const int32_t er = (body_height_px >= 20.0f) ? 3 : 2;
    dst.fillCircle(ex, ey, er, accent_col);
    if (er >= 3) dst.fillCircle(ex, ey, er - 2, eye_hole);
    return;
  }

  // 1) Crisp open nose chevron `>` at front.
  const float nose_y = spineWave(0.0f);
  const float nose_x = half_len;
  const float brow_x = half_len * (breed == aquarium::FishBreedStyle::AmazonDiscus ? 0.54f : 0.60f);
  const float brow_h = half_h * (breed == aquarium::FishBreedStyle::ReefClown ? 0.58f : 0.50f);
  strokeCol(nose_x, nose_y, brow_x, nose_y - brow_h, stroke_r, core_col);
  strokeCol(nose_x, nose_y, brow_x, nose_y + brow_h, stroke_r, core_col);

  // Breed-specific front feature: Koi twin whisker barbels OR Abyssal bioluminescent angler lure!
  if (breed == aquarium::FishBreedStyle::RoyalKoi) {
    const float w_wave = fastSin(swim_phase + 0.8f) * 2.0f * scale;
    strokeCol(nose_x, nose_y + 1.5f * scale, nose_x + 6.5f * scale, nose_y + 5.0f * scale + w_wave,
              config::STROKE_FINE_PX, sec_col);
    strokeCol(nose_x, nose_y - 1.5f * scale, nose_x + 5.5f * scale, nose_y - 4.5f * scale - w_wave,
              config::STROKE_FINE_PX, sec_col);
  } else if (breed == aquarium::FishBreedStyle::DeepAngler) {
    const float lure_bob = fastSin(swim_phase * 0.85f) * 2.5f * scale;
    const float stem_mid_x = nose_x + 3.0f * scale;
    const float stem_mid_y = nose_y - half_h * 0.92f;
    const float lure_x = nose_x + 11.5f * scale;
    const float lure_y = nose_y - half_h * 0.35f + lure_bob;
    strokeCol(brow_x, nose_y - brow_h, stem_mid_x, stem_mid_y, config::STROKE_FINE_PX, sec_col);
    strokeCol(stem_mid_x, stem_mid_y, lure_x, lure_y, config::STROKE_FINE_PX, sec_col);
    dst.fillCircle(toX(lure_x, lure_y), toY(lure_x, lure_y), 3, accent_col);
  } else if (breed == aquarium::FishBreedStyle::Swordtail) {
    // Sweeping dorsal banner fin riding along upper spine
    const float banner_sway = fastSin(swim_phase - 1.1f) * 2.0f * scale;
    strokeCol(half_len * 0.16f, spineWave(0.28f) - half_h * 0.88f,
              -half_len * 0.34f, spineWave(0.54f) - half_h * 1.75f + banner_sway, config::STROKE_FINE_PX, sec_col);
    strokeCol(-half_len * 0.34f, spineWave(0.54f) - half_h * 1.75f + banner_sway,
              -half_len * 0.62f, spineWave(0.70f) - half_h * 0.72f, config::STROKE_FINE_PX, accent_col);
  }

  // 2) Generously spaced floating curved rib-bones `(((` riding the spine wave.
  const float rib_front_x = half_len * 0.12f;
  const float rib_back_x = -half_len * 0.44f;
  for (uint8_t r = 0; r < rib_count; ++r) {
    const float t_rib =
        (rib_count > 1) ? (static_cast<float>(r) / static_cast<float>(rib_count - 1)) : 0.5f;
    const float rx = rib_front_x + (rib_back_x - rib_front_x) * t_rib;
    const float u = 0.28f + t_rib * 0.42f;
    const float wy = spineWave(u);
    float height_scale = 0.96f - t_rib * 0.34f;
    if (breed == aquarium::FishBreedStyle::AmazonDiscus) {
      // Noble round disc silhouette: tallest in center ribs.
      height_scale = 1.06f - std::fabs(t_rib - 0.42f) * 0.65f;
    } else if (breed == aquarium::FishBreedStyle::ReefClown) {
      height_scale = 1.02f - t_rib * 0.24f;
    }
    const float rh = half_h * height_scale;
    const float curve_dx = (breed == aquarium::FishBreedStyle::AmazonDiscus ? 5.2f : 3.8f) * scale * height_scale;
    const float tilt_dx = fastSin(swim_phase - u * 3.1f + 1.2f) * 1.2f * scale;

    uint16_t rib_col = core_col;
    if ((breed == aquarium::FishBreedStyle::RoyalKoi && r == 1) ||
        (breed == aquarium::FishBreedStyle::ReefClown && r == 1) ||
        (breed == aquarium::FishBreedStyle::Swordtail && r == 1) ||
        (breed == aquarium::FishBreedStyle::AmazonDiscus && (r & 1u) == 1u)) {
      rib_col = sec_col;
    }

    strokeCol(rx - curve_dx + tilt_dx, wy - rh, rx, wy, stroke_r, rib_col);
    strokeCol(rx, wy, rx - curve_dx - tilt_dx, wy + rh, stroke_r, rib_col);
  }

  // 3) Sweeping tail geometry tailored to breed morphology.
  const float collar_x = -half_len * 0.68f;
  const float collar_y = spineWave(0.76f);
  const float fork_tip_y = spineWave(1.0f);
  if (breed == aquarium::FishBreedStyle::VeilBetta) {
    // Dramatic flowing silk triple-ray halfmoon veil tail + dorsal silk ribbon!
    const float veil_x = -half_len * 1.28f;
    const float veil_h = half_h * 1.15f;
    const float silk_wave = fastSin(swim_phase - 3.6f) * 3.2f * scale;
    strokeCol(collar_x, collar_y, veil_x, fork_tip_y - veil_h + silk_wave, stroke_r * 0.9f, core_col);
    strokeCol(collar_x, collar_y, veil_x - 3.0f * scale, fork_tip_y + silk_wave * 0.6f,
              config::STROKE_FINE_PX, sec_col);
    strokeCol(collar_x, collar_y, veil_x, fork_tip_y + veil_h - silk_wave, stroke_r * 0.9f, core_col);
    // Flowing upper silk dorsal fin ray
    strokeCol(half_len * 0.05f, spineWave(0.32f) - half_h * 1.05f,
              -half_len * 0.62f, collar_y - half_h * 1.15f, config::STROKE_FINE_PX, sec_col);
  } else if (breed == aquarium::FishBreedStyle::Swordtail) {
    // Crisp upper fork + signature elongated glowing lower sword extension!
    const float sword_wave = fastSin(swim_phase - 3.8f) * 4.5f * scale;
    const float fork_x = -half_len * 1.12f;
    const float fork_h = half_h * 0.85f;
    strokeCol(collar_x, collar_y, fork_x, fork_tip_y - fork_h, stroke_r, core_col);
    strokeCol(collar_x, collar_y, fork_x, fork_tip_y + fork_h * 0.85f, stroke_r, sec_col);
    strokeCol(fork_x, fork_tip_y + fork_h * 0.85f, -half_len * 1.82f, fork_tip_y + fork_h + sword_wave,
              config::STROKE_FINE_PX, accent_col);
  } else {
    const float fork_tip_x = -half_len * (breed == aquarium::FishBreedStyle::RoyalKoi ? 1.16f : 1.08f);
    const float fork_h = half_h * (breed == aquarium::FishBreedStyle::AmazonDiscus ? 0.72f : 0.88f);
    const uint16_t tail_col = (breed == aquarium::FishBreedStyle::ReefClown) ? sec_col : core_col;
    strokeCol(collar_x, collar_y, fork_tip_x, fork_tip_y - fork_h, stroke_r, tail_col);
    strokeCol(collar_x, collar_y, fork_tip_x, fork_tip_y + fork_h, stroke_r, tail_col);
  }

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
void AquariumRenderer::drawBrightnessBar(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y,
                                         int16_t width, const aquarium::AquariumSim& sim) {
  const float alpha = sim.brightnessHudAlpha();
  if (alpha <= 0.01f) return;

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

  const int32_t sun_y = top - 12;
  dst.drawCircle(cx, sun_y, 3, fill_col);
  dst.drawFastVLine(cx, sun_y - 6, 2, border_col);
  dst.drawFastVLine(cx, sun_y + 5, 2, border_col);
  dst.drawFastHLine(cx - 6, sun_y, 2, border_col);
  dst.drawFastHLine(cx + 5, sun_y, 2, border_col);

  dst.fillRoundRect(cx - 4, top, 9, bar_h, 4, track_col);
  dst.drawRoundRect(cx - 4, top, 9, bar_h, 4, border_col);

  const int32_t inner_h = bar_h - 4;
  const int32_t fill_h = static_cast<int32_t>(std::lround(sim.backlightNorm() * static_cast<float>(inner_h)));
  if (fill_h > 0) {
    const int32_t fill_y = (bot_w - 2 - fill_h) - origin_y;
    dst.fillRoundRect(cx - 2, fill_y, 5, fill_h, 2, fill_col);
    dst.drawFastHLine(cx - 1, fill_y, 3, cap_col);
  }
}

// UI — Minimal anti-bleed fade-away top-center aquarium biome banner + dynamic page dots
void AquariumRenderer::drawTankBanner(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y,
                                      int16_t width, const aquarium::AquariumSim& sim) {
  const float alpha = sim.tankBannerAlpha();
  if (alpha <= 0.01f) return;

  const int16_t region_bottom = origin_y + config::TILE_HEIGHT;
  const int16_t region_right = origin_x + width;
  if (region_right < 130 || origin_x > 350 || region_bottom < 26 || origin_y > 64) {
    return;
  }

  const aquarium::TankThemeDef& theme = aquarium::getTankThemeDef(sim.activeTank());
  const uint16_t bg_col = blendRgb888To565(config::COLOR_BG_BOTTOM, config::COLOR_HUD_TRACK, alpha);
  const uint16_t border_col = blendRgb888To565(config::COLOR_BG_BOTTOM, theme.surface_line_rgb, alpha * 0.72f);
  const uint16_t text_col = blendRgb888To565(config::COLOR_BG_BOTTOM, 0xEAF8FFu, alpha);
  const uint16_t dot_on = blendRgb888To565(config::COLOR_BG_BOTTOM, theme.surface_line_rgb, alpha);
  const uint16_t dot_off = blendRgb888To565(config::COLOR_BG_BOTTOM, config::COLOR_HUD_BORDER, alpha * 0.75f);

  dst.fillRoundRect(138 - origin_x, 28 - origin_y, 204, 32, 8, bg_col);
  dst.drawRoundRect(138 - origin_x, 28 - origin_y, 204, 32, 8, border_col);

  dst.setTextDatum(lgfx::middle_center);
  dst.setTextSize(1);
  dst.setTextColor(text_col);
  dst.drawString(theme.display_name, 240 - origin_x, 39 - origin_y);

  // Centered page indicator dots across all active biomes (1 active, N-1 dim).
  const uint8_t active_idx = static_cast<uint8_t>(sim.activeTank());
  const int32_t dot_step = 11;
  const int32_t dot_start_x = 240 - (static_cast<int32_t>(aquarium::kTankCount - 1) * dot_step) / 2;
  for (uint8_t i = 0; i < aquarium::kTankCount; ++i) {
    const int32_t dx = (dot_start_x + i * dot_step) - origin_x;
    const int32_t dy = 52 - origin_y;
    if (i == active_idx) {
      dst.fillCircle(dx, dy, 2, dot_on);
    } else {
      dst.drawPixel(dx, dy, dot_off);
      dst.drawPixel(dx + 1, dy, dot_off);
    }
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
