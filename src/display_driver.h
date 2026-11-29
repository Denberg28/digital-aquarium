#pragma once

#include <LovyanGFX.hpp>

#include "board_config.h"

namespace hw {

// Hardware — LovyanGFX driver for LAFVIN / LCDWIKI 4.0" ESP32-32E (E32R40T)
// Configures ST7796S (320x480 SPI) and XPT2046 resistive touch on shared HSPI,
// plus PWM backlight control. Pin numbers come solely from include/board_config.h.
class AquariumDisplay : public lgfx::LGFX_Device {
 public:
  AquariumDisplay() {
    // SPI bus — Shared HSPI for ST7796S LCD and XPT2046 touch
    {
      auto cfg = bus_.config();
      cfg.spi_host = HSPI_HOST;
      cfg.spi_mode = 0;
      cfg.freq_write = board::TFT_SPI_WRITE_HZ;
      cfg.freq_read = board::TFT_SPI_READ_HZ;
      cfg.spi_3wire = false;
      cfg.use_lock = true;
      cfg.dma_channel = SPI_DMA_CH_AUTO;
      cfg.pin_sclk = board::PIN_SPI_SCK;
      cfg.pin_mosi = board::PIN_SPI_MOSI;
      cfg.pin_miso = board::PIN_SPI_MISO;
      cfg.pin_dc = board::PIN_TFT_DC;
      bus_.config(cfg);
      panel_.setBus(&bus_);
    }

    // Panel — Sitronix ST7796S 320x480 native portrait
    {
      auto cfg = panel_.config();
      cfg.pin_cs = board::PIN_TFT_CS;
      cfg.pin_rst = board::PIN_TFT_RST;
      cfg.pin_busy = -1;
      cfg.panel_width = board::PANEL_NATIVE_WIDTH;
      cfg.panel_height = board::PANEL_NATIVE_HEIGHT;
      cfg.offset_x = 0;
      cfg.offset_y = 0;
      cfg.offset_rotation = 0;
      cfg.dummy_read_pixel = 8;
      cfg.dummy_read_bits = 1;
      cfg.readable = true;
      cfg.invert = board::DISPLAY_INVERT_COLORS;
      cfg.rgb_order = board::DISPLAY_RGB_ORDER;
      cfg.dlen_16bit = false;
      cfg.bus_shared = true;
      panel_.config(cfg);
    }

    // Backlight — PWM on GPIO 27 (active HIGH)
    {
      auto cfg = light_.config();
      cfg.pin_bl = board::PIN_TFT_BL;
      cfg.invert = false;
      cfg.freq = board::BACKLIGHT_PWM_FREQ_HZ;
      cfg.pwm_channel = board::BACKLIGHT_PWM_CHANNEL;
      light_.config(cfg);
      panel_.setLight(&light_);
    }

    // Touch — XPT2046 resistive controller sharing HSPI bus
    {
      auto cfg = touch_.config();
      cfg.x_min = board::TOUCH_RAW_X_MIN;
      cfg.x_max = board::TOUCH_RAW_X_MAX;
      cfg.y_min = board::TOUCH_RAW_Y_MIN;
      cfg.y_max = board::TOUCH_RAW_Y_MAX;
      cfg.pin_int = board::PIN_TOUCH_IRQ;
      cfg.bus_shared = true;
      cfg.offset_rotation = 0;
      cfg.spi_host = HSPI_HOST;
      cfg.freq = board::TOUCH_SPI_HZ;
      cfg.pin_sclk = board::PIN_SPI_SCK;
      cfg.pin_mosi = board::PIN_SPI_MOSI;
      cfg.pin_miso = board::PIN_SPI_MISO;
      cfg.pin_cs = board::PIN_TOUCH_CS;
      touch_.config(cfg);
      panel_.setTouch(&touch_);
    }

    setPanel(&panel_);
  }

 private:
  lgfx::Bus_SPI bus_;
  lgfx::Panel_ST7796 panel_;
  lgfx::Light_PWM light_;
  lgfx::Touch_XPT2046 touch_;
};

}  // namespace hw
