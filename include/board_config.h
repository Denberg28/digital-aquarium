#pragma once

#include <cstdint>

// Fallback version macro when building outside PlatformIO (e.g. Arduino IDE)
#ifndef AQUARIUM_VERSION
#define AQUARIUM_VERSION "0.1.0-rc.8"
#endif

namespace board {

// Hardware — Display geometry and orientation
// Panel is native 320x480 portrait (ST7796S). Rotation 1 or 3 yields 480x320 landscape.
// Edit DISPLAY_ROTATION (1 or 3) if your enclosure mounts the USB-C port on the opposite side.
constexpr uint16_t PANEL_NATIVE_WIDTH = 320;
constexpr uint16_t PANEL_NATIVE_HEIGHT = 480;
constexpr uint8_t DISPLAY_ROTATION = 1;  // 1 = landscape (480x320), 3 = inverted landscape
constexpr uint16_t SCREEN_WIDTH = 480;
constexpr uint16_t SCREEN_HEIGHT = 320;
constexpr bool DISPLAY_INVERT_COLORS = false;  // Set true if panel colors appear inverted on a board revision
constexpr bool DISPLAY_RGB_ORDER = false;      // false = BGR (ST7796S default on E32R40T), true = RGB

// Hardware — Display and touch shared HSPI pins (LAFVIN / LCDWIKI E32R40T)
// Display (ST7796S) and resistive touch (XPT2046) share HSPI (GPIO 12/13/14).
// Only edit these if porting to a different ESP32 display PCB; verify against board schematic first.
constexpr int8_t PIN_SPI_SCK = 14;
constexpr int8_t PIN_SPI_MOSI = 13;
constexpr int8_t PIN_SPI_MISO = 12;
constexpr int8_t PIN_TFT_CS = 15;
constexpr int8_t PIN_TFT_DC = 2;
constexpr int8_t PIN_TFT_RST = -1;  // Shared with ESP32 EN/RESET on E32R40T
constexpr int8_t PIN_TFT_BL = 27;   // Active HIGH, PWM dimmable
constexpr int8_t PIN_TOUCH_CS = 33;
constexpr int8_t PIN_TOUCH_IRQ = 36;  // Input-only GPIO, active LOW when pressed

// Hardware — SPI bus frequencies (Hz)
// 55 MHz gives crisp smooth updates on native HSPI pins (12/13/14/15); drop to 40 MHz if any noise appears.
// Touch SPI must stay <= 2.5 MHz for reliable XPT2046 ADC conversions.
constexpr uint32_t TFT_SPI_WRITE_HZ = 55000000;
constexpr uint32_t TFT_SPI_READ_HZ = 16000000;
constexpr uint32_t TOUCH_SPI_HZ = 2500000;
constexpr uint32_t TOUCH_POLL_INTERVAL_MS = 16;  // ~60 Hz IRQ-gated polling avoids shared-SPI contention

// Hardware — Backlight PWM settings
// Edit BACKLIGHT_DEFAULT (20..255) to tune default room brightness; kept gentle for a relaxing desk tank.
constexpr uint32_t BACKLIGHT_PWM_FREQ_HZ = 5000;
constexpr uint8_t BACKLIGHT_PWM_CHANNEL = 0;
constexpr uint8_t BACKLIGHT_MIN = 20;
constexpr uint8_t BACKLIGHT_MAX = 255;
constexpr uint8_t BACKLIGHT_DEFAULT = 195;

// Hardware — Default resistive touch calibration bounds (raw 12-bit XPT2046 ADC values)
// On E32R40T in landscape rotation 1, raw Y maps to screen X and is inverted (3850 -> 260)
// so tapping left drops food left and tapping right drops food right out of the box.
// Hold BOOT for 3s on hardware anytime to run 4-corner calibration and persist exact bounds to NVS.
constexpr uint16_t TOUCH_RAW_X_MIN = 260;
constexpr uint16_t TOUCH_RAW_X_MAX = 3850;
constexpr uint16_t TOUCH_RAW_Y_MIN = 3850;
constexpr uint16_t TOUCH_RAW_Y_MAX = 260;
constexpr uint16_t TOUCH_Z_THRESHOLD = 350;  // Minimum resistive pressure threshold

// Hardware — Onboard status RGB LED (common anode: LOW = ON, HIGH = OFF)
// Kept OFF by default during aquarium display so LED glare does not distract from the screen.
constexpr int8_t PIN_LED_RED = 22;
constexpr int8_t PIN_LED_GREEN = 16;
constexpr int8_t PIN_LED_BLUE = 17;

// Hardware — Auxiliary onboard pins (documented to prevent accidental conflict)
// AMP_EN is driven HIGH at boot to keep the onboard speaker amp muted and silent.
constexpr int8_t PIN_BOOT_BUTTON = 0;   // Active LOW; short press feeds, 3s hold calibrates touch
constexpr int8_t PIN_AUDIO_AMP_EN = 4;  // Active LOW enable -> drive HIGH to mute

// Hardware — Safety and watchdog timing (milliseconds / seconds)
// Task watchdog resets the MCU if rendering or touch I/O ever stalls beyond WDT_TIMEOUT_SEC.
constexpr uint32_t WDT_TIMEOUT_SEC = 8;
constexpr uint32_t BOOT_HOLD_CALIBRATE_MS = 3000;
constexpr uint32_t BOOT_DEBOUNCE_MS = 50;

}  // namespace board
