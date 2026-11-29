#pragma once

#include <cstdint>

namespace aquarium {

// Randomness — Deterministic PRNG (xorshift32)
// Seeded from hardware entropy (esp_random()) on ESP32 and fixed seeds in native tests.
// Guarantees organic liveliness on device and repeatable verification in CI.
class Rng {
 public:
  explicit Rng(uint32_t seed = 0x51A7C0DEu) : state_(seed == 0 ? 0x51A7C0DEu : seed) {}

  void seed(uint32_t value) {
    state_ = (value == 0) ? 0x51A7C0DEu : value;
  }

  uint32_t nextU32() {
    uint32_t x = state_;
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    state_ = x;
    return x;
  }

  float nextUnit() {
    // Convert top 24 bits to [0.0, 1.0)
    return static_cast<float>(nextU32() >> 8) * (1.0f / 16777216.0f);
  }

  float rangeFloat(float min_val, float max_val) {
    if (max_val <= min_val) {
      return min_val;
    }
    return min_val + (max_val - min_val) * nextUnit();
  }

  int32_t rangeInt(int32_t min_val, int32_t max_val) {
    if (max_val <= min_val) {
      return min_val;
    }
    const uint32_t span = static_cast<uint32_t>(max_val - min_val) + 1u;
    return min_val + static_cast<int32_t>(nextU32() % span);
  }

 private:
  uint32_t state_;
};

}  // namespace aquarium
