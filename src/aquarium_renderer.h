#pragma once

#include <LovyanGFX.hpp>
#include <cstdint>

#include "aquarium_sim.h"
#include "display_driver.h"

namespace ui {

// UI — Band-buffered neon vector renderer
// Uses a single static 480x32 RGB565 LGFX_Sprite (~30 KB SRAM) and dirty-band tracking
// to achieve flicker-free 30 FPS rendering on ESP32-32E without PSRAM.
class AquariumRenderer {
 public:
  bool begin(hw::AquariumDisplay& display);
  void invalidateAll();
  void render(hw::AquariumDisplay& display, const aquarium::AquariumSim& sim);

  // Draws clear instructions for interactive 4-corner resistive touch calibration.
  void drawCalibrationPrompt(hw::AquariumDisplay& display);

 private:
  void drawWaterBackdrop(int16_t band_y, float elapsed_sec);
  void drawSeaweeds(int16_t band_y, const aquarium::AquariumSim& sim);
  void drawRipples(int16_t band_y, const aquarium::AquariumSim& sim);
  void drawBubbles(int16_t band_y, const aquarium::AquariumSim& sim);
  void drawPellets(int16_t band_y, const aquarium::AquariumSim& sim);
  void drawFishes(int16_t band_y, const aquarium::AquariumSim& sim);
  void drawSingleFish(int16_t band_y, const aquarium::Fish& fish, float elapsed_sec);

  static uint16_t rgb888To565(uint32_t rgb);
  static uint16_t blendRgb888To565(uint32_t from_rgb, uint32_t to_rgb, float t);

  LGFX_Sprite band_;
  bool ready_ = false;
  uint16_t prev_dirty_mask_ = 0x03FFu;
  uint16_t bg_row_colors_[config::TANK_HEIGHT]{};
};

}  // namespace ui
