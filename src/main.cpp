#include <Arduino.h>
#include <esp_idf_version.h>
#include <esp_system.h>
#include <esp_task_wdt.h>

#include "aquarium_config.h"
#include "aquarium_renderer.h"
#include "aquarium_sim.h"
#include "board_config.h"
#include "display_driver.h"
#include "local_storage.h"
#include "serial_cli.h"
#include "touch_filter.h"

namespace {

// Runtime — Single-owner firmware subsystems
hw::AquariumDisplay g_display;
ui::AquariumRenderer g_renderer;
hw::LocalStorage g_storage;
hw::SerialCli g_cli;
aquarium::AquariumSim g_sim;
aquarium::TouchFilter g_touch_filter;

uint32_t g_last_frame_ms = 0;
uint32_t g_last_touch_poll_ms = 0;
uint32_t g_last_save_ms = 0;
uint32_t g_fps_window_start_ms = 0;
uint32_t g_fps_frame_count = 0;
uint32_t g_fps_x10 = 400;
bool g_touch_active_prev = false;

// Hardware — BOOT button (GPIO 0) fallback state
bool g_boot_pressed = false;
bool g_boot_cal_fired = false;
uint32_t g_boot_press_start_ms = 0;

// Hardware — Initialize deterministic safe outputs before bringing up peripherals
// Turns off bright common-anode RGB LED and mutes the onboard speaker amplifier.
void initSafeOutputs() {
  pinMode(board::PIN_LED_RED, OUTPUT);
  pinMode(board::PIN_LED_GREEN, OUTPUT);
  pinMode(board::PIN_LED_BLUE, OUTPUT);
  digitalWrite(board::PIN_LED_RED, HIGH);
  digitalWrite(board::PIN_LED_GREEN, HIGH);
  digitalWrite(board::PIN_LED_BLUE, HIGH);

  pinMode(board::PIN_AUDIO_AMP_EN, OUTPUT);
  digitalWrite(board::PIN_AUDIO_AMP_EN, HIGH);  // Active-LOW amp enable -> HIGH keeps silent

  pinMode(board::PIN_BOOT_BUTTON, INPUT_PULLUP);
  pinMode(board::PIN_TOUCH_IRQ, INPUT);         // XPT2046 PENIRQ (active LOW on press)
}

// Reliability — Portable ESP32 Task Watchdog init (supports Arduino-ESP32 Core 2.x and 3.x)
void initTaskWatchdog() {
#if ESP_IDF_VERSION_MAJOR >= 5
  esp_task_wdt_config_t cfg{};
  cfg.timeout_ms = board::WDT_TIMEOUT_SEC * 1000u;
  cfg.idle_core_mask = 0;
  cfg.trigger_panic = true;
  esp_task_wdt_reconfigure(&cfg);
#else
  esp_task_wdt_init(board::WDT_TIMEOUT_SEC, true);
#endif
  esp_task_wdt_add(nullptr);
}

// Hardware — Interactive 4-corner resistive touch calibration persisted to NVS
void runTouchCalibration() {
  esp_task_wdt_delete(nullptr);

  g_renderer.drawCalibrationPrompt(g_display);
  uint16_t cal_data[8] = {0};
  const uint16_t fg = g_display.color565(0x3C, 0xF6, 0xFF);
  const uint16_t bg = g_display.color565(0x02, 0x05, 0x0A);
  g_display.calibrateTouch(cal_data, fg, bg, 18);
  g_display.setTouchCalibrate(cal_data);

  if (g_storage.saveTouchCalibration(cal_data)) {
    Serial.println(F("[touch] calibration saved to NVS"));
  } else {
    Serial.println(F("[touch] warning: failed to persist calibration to NVS"));
  }

  g_touch_filter.reset();
  g_touch_active_prev = false;
  g_renderer.invalidateAll();
  g_last_frame_ms = millis();

  esp_task_wdt_add(nullptr);
}

// Hardware — Poll BOOT button: short press feeds tank, 3s hold enters touch calibration
void pollBootButton(uint32_t now_ms) {
  const bool pressed = (digitalRead(board::PIN_BOOT_BUTTON) == LOW);
  if (pressed && !g_boot_pressed) {
    g_boot_pressed = true;
    g_boot_cal_fired = false;
    g_boot_press_start_ms = now_ms;
  } else if (pressed && g_boot_pressed && !g_boot_cal_fired) {
    if (static_cast<uint32_t>(now_ms - g_boot_press_start_ms) >= board::BOOT_HOLD_CALIBRATE_MS) {
      g_boot_cal_fired = true;
      Serial.println(F("[boot] long-press detected -> launching touch calibration"));
      runTouchCalibration();
    }
  } else if (!pressed && g_boot_pressed) {
    const uint32_t held_ms = static_cast<uint32_t>(now_ms - g_boot_press_start_ms);
    g_boot_pressed = false;
    if (!g_boot_cal_fired && held_ms >= board::BOOT_DEBOUNCE_MS) {
      const uint8_t spawned = g_sim.feedAt(config::TANK_WIDTH / 2, 28);
      Serial.printf("[boot] short-press fallback feed -> %u pellets\n",
                    static_cast<unsigned>(spawned));
    }
  }
}

void persistStateIfDue(uint32_t now_ms, bool force_now) {
  if (!g_sim.isStateDirty()) {
    return;
  }
  if (!force_now && static_cast<uint32_t>(now_ms - g_last_save_ms) < config::SAVE_DEBOUNCE_MS) {
    return;
  }
  const aquarium::AquariumSaveData snapshot = g_sim.exportSaveData();
  if (g_storage.saveAquariumState(snapshot)) {
    g_sim.clearStateDirty();
    g_last_save_ms = now_ms;
  } else {
    Serial.println(F("[storage] warning: NVS save failed; will retry"));
    g_last_save_ms = now_ms;
  }
}

// Input — IRQ-gated shared-HSPI touch polling (~60 Hz max)
// Avoids locking/switching the shared HSPI bus when no touch is present.
void pollTouchInput(uint32_t now_ms) {
  if (static_cast<uint32_t>(now_ms - g_last_touch_poll_ms) < board::TOUCH_POLL_INTERVAL_MS) {
    return;
  }
  g_last_touch_poll_ms = now_ms;

  const bool irq_low = (digitalRead(board::PIN_TOUCH_IRQ) == LOW);
  if (!irq_low && !g_touch_active_prev) {
    return;
  }

  uint16_t raw_x = 0;
  uint16_t raw_y = 0;
  const bool touched = irq_low && g_display.getTouch(&raw_x, &raw_y);
  g_touch_active_prev = touched;

  const aquarium::TouchEvent ev = g_touch_filter.update(
      touched, static_cast<int16_t>(raw_x), static_cast<int16_t>(raw_y), now_ms);

  if (ev.action == aquarium::TouchAction::FeedUpperZone) {
    g_sim.feedAt(ev.x, ev.y);
  } else if (ev.action == aquarium::TouchAction::RippleLowerTank) {
    g_sim.tapWaterAt(ev.x, ev.y);
  } else if (ev.action == aquarium::TouchAction::BrightnessDrag) {
    const uint8_t level = g_sim.adjustBacklightBySwipe(ev.delta_y);
    g_display.setBrightness(level);
  } else if (ev.action == aquarium::TouchAction::SwipeTankNext) {
    g_sim.nextTank();
  } else if (ev.action == aquarium::TouchAction::SwipeTankPrev) {
    g_sim.prevTank();
  }
}

}  // namespace

void setup() {
  initSafeOutputs();

  Serial.begin(115200);
  delay(150);
  Serial.printf("\n[boot] Digital Aquarium v%s (ESP32-32E / E32R40T)\n", AQUARIUM_VERSION);

  // Storage — Mount NVS and hydrate saved state (with safe fallback on fresh/corrupt flash)
  const bool nvs_ok = g_storage.begin();
  aquarium::AquariumSaveData saved{};
  const uint32_t entropy_seed = esp_random();
  if (nvs_ok && g_storage.loadAquariumState(saved)) {
    g_sim.initFromSave(saved, entropy_seed, board::BACKLIGHT_DEFAULT);
    Serial.printf("[storage] restored tank: fish=%u feeds=%lu eaten=%lu\n",
                  static_cast<unsigned>(g_sim.activeFishCount()),
                  static_cast<unsigned long>(g_sim.totalFeeds()),
                  static_cast<unsigned long>(g_sim.pelletsEaten()));
  } else {
    g_sim.init(entropy_seed, board::BACKLIGHT_DEFAULT);
    Serial.println(F("[storage] starting fresh default starter tank"));
  }

  // Hardware — Bring up ST7796S display, backlight PWM, and XPT2046 resistive touch
  g_display.init();
  g_display.setRotation(board::DISPLAY_ROTATION);
  g_display.setBrightness(g_sim.backlightLevel());

  uint16_t cal_data[8] = {0};
  if (nvs_ok && g_storage.loadTouchCalibration(cal_data)) {
    g_display.setTouchCalibrate(cal_data);
    Serial.println(F("[touch] loaded calibration from NVS"));
  } else {
    Serial.println(F("[touch] using calibrated E32R40T landscape bounds (hold BOOT 3s to recalibrate)"));
  }

  if (!g_renderer.begin(g_display)) {
    Serial.println(F("[render] FATAL: failed to allocate ping-pong DMA strip buffers"));
  } else {
    g_renderer.render(g_display, g_sim);
  }

  // Reliability — Enable ESP32 Task Watchdog Timer to auto-recover from any lockup
  initTaskWatchdog();

  g_last_frame_ms = millis();
  g_last_touch_poll_ms = g_last_frame_ms;
  g_last_save_ms = g_last_frame_ms;
  g_fps_window_start_ms = g_last_frame_ms;
  Serial.printf("[boot] ready. free_heap=%lu bytes (type 'help' for CLI)\n",
                static_cast<unsigned long>(ESP.getFreeHeap()));
}

void loop() {
  esp_task_wdt_reset();

  const uint32_t now_ms = millis();

  // Diagnostics — Handle non-blocking serial commands
  hw::CliActions cli_actions{};
  g_cli.poll(g_sim, g_touch_filter, g_fps_x10, ESP.getFreeHeap(), cli_actions);
  if (cli_actions.backlight_changed) {
    g_sim.setBacklightLevel(cli_actions.new_backlight, true);
    g_display.setBrightness(g_sim.backlightLevel());
  }
  if (cli_actions.request_reset_save) {
    g_storage.clearAquariumState();
    g_storage.clearTouchCalibration();
    g_sim.init(esp_random(), board::BACKLIGHT_DEFAULT);
    g_display.setBrightness(g_sim.backlightLevel());
    g_renderer.invalidateAll();
  }
  if (cli_actions.request_calibrate) {
    runTouchCalibration();
  }
  if (cli_actions.request_save_now) {
    persistStateIfDue(now_ms, true);
  }

  // Hardware fallback — BOOT button short press feeds, 3s hold calibrates touch
  pollBootButton(now_ms);

  // Input — IRQ-gated resistive touch polling
  pollTouchInput(now_ms);

  // Simulation & Rendering — Paced ~40 FPS loop with clamped dt and ping-pong DMA tiles
  const uint32_t dt_ms = static_cast<uint32_t>(now_ms - g_last_frame_ms);
  if (dt_ms >= config::TARGET_FRAME_MS) {
    g_last_frame_ms = now_ms;
    g_sim.step(dt_ms);
    g_renderer.render(g_display, g_sim);

    ++g_fps_frame_count;
    const uint32_t fps_elapsed = static_cast<uint32_t>(now_ms - g_fps_window_start_ms);
    if (fps_elapsed >= 2000) {
      g_fps_x10 = (g_fps_frame_count * 10000u) / fps_elapsed;
      g_fps_frame_count = 0;
      g_fps_window_start_ms = now_ms;
    }

    persistStateIfDue(now_ms, false);
  } else {
    delay(1);
  }
}
