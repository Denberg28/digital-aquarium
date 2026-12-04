#pragma once

#include <LovyanGFX.hpp>
#include <cstdint>

#include "aquarium_catalog.h"
#include "aquarium_config.h"
#include "aquarium_sim.h"
#include "display_driver.h"

namespace ui {

// UI — Ping-pong DMA dirty-tile neon renderer (10 aquariums, 8 fish breed styles, 0 B extra framebuffer)
// Uses two pre-allocated static DMA strip buffers (480x16x2 B each = 30 KB total),
// a precomputed 480-entry floor contour LUT (960 B), and a 15x20 dirty tile grid (prev | curr).
class AquariumRenderer {
 public:
  ~AquariumRenderer();

  bool begin(hw::AquariumDisplay& display);
  void invalidateAll();
  void render(hw::AquariumDisplay& display, const aquarium::AquariumSim& sim);

  // Draws clear instructions for interactive 4-corner resistive touch calibration.
  void drawCalibrationPrompt(hw::AquariumDisplay& display);

 private:
  void rebuildThemeLuts(aquarium::TankBiomeId tank_id);
  void renderRegion(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y, int16_t width,
                    const aquarium::AquariumSim& sim);
  void drawWaterBackdrop(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y, int16_t width,
                         const aquarium::AquariumSim& sim);
  void drawAquascapeForeground(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y, int16_t width,
                               const aquarium::AquariumSim& sim);
  void drawMotes(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y, int16_t width,
                 const aquarium::AquariumSim& sim);
  void drawFireflies(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y, int16_t width,
                     const aquarium::AquariumSim& sim);
  void drawShells(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y, int16_t width,
                  const aquarium::AquariumSim& sim);
  void drawSeaweeds(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y, int16_t width,
                    const aquarium::AquariumSim& sim);
  void drawVisitors(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y, int16_t width,
                    const aquarium::AquariumSim& sim);
  void drawCrawler(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y, int16_t width,
                   const aquarium::AquariumSim& sim);
  void drawRipples(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y, int16_t width,
                   const aquarium::AquariumSim& sim);
  void drawBubbles(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y, int16_t width,
                   const aquarium::AquariumSim& sim);
  void drawPellets(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y, int16_t width,
                   const aquarium::AquariumSim& sim);
  void drawFishes(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y, int16_t width,
                  const aquarium::AquariumSim& sim);
  void drawBabyFish(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y, int16_t width,
                    const aquarium::AquariumSim& sim);
  void drawBrightnessBar(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y, int16_t width,
                         const aquarium::AquariumSim& sim);
  void drawTankBanner(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y, int16_t width,
                      const aquarium::AquariumSim& sim);
  void drawStandardBoneFish(LGFX_Sprite& dst, int16_t origin_x, int16_t origin_y,
                            float world_x, float world_y, int8_t facing, float pitch,
                            float swim_phase, float body_length_px, float body_height_px,
                            uint8_t rib_count, float stroke_r, aquarium::FishBreedStyle breed,
                            uint32_t core_rgb, uint32_t secondary_rgb, uint32_t accent_rgb,
                            float glow_boost);

  float fastSin(float rad) const;
  static uint16_t rgb888To565(uint32_t rgb);
  static uint16_t blendRgb888To565(uint32_t from_rgb, uint32_t to_rgb, float t);

  uint16_t* dma_buf_[2] = {nullptr, nullptr};
  LGFX_Sprite sprites_[2];
  bool ready_ = false;
  bool force_full_redraw_ = true;
  uint32_t frame_counter_ = 0;
  aquarium::TankBiomeId rendered_tank_id_ = aquarium::TankBiomeId::Count;

  uint16_t prev_tiles_[config::TILE_ROWS]{};
  uint16_t bg_row_colors_[config::TANK_HEIGHT]{};
  int16_t floor_y_lut_[config::TANK_WIDTH]{};
  float sin_lut_[256]{};
};

}  // namespace ui
