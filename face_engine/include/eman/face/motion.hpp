// Time-based motion primitives. All are deterministic for a given seed.
#pragma once
#include <random>

#include "eman/face/image.hpp"

namespace eman::face {

float smoothstep(float t);            // clamps to 0..1
float ease_in_out(float t);           // cubic
float ease_out_back(float t);         // small overshoot, ends exactly at 1
Colour mix_oklab(const Colour& a, const Colour& b, float t);  // sRGB in and out

class Random {
public:
    explicit Random(unsigned seed) : engine_(seed) {}
    float range(float lo, float hi) { return lo + (hi - lo) * float(engine_() / 4294967296.0); }

private:
    std::mt19937 engine_;
};

struct BlinkSettings {
    float min_interval = 2.5f, max_interval = 6.0f, duration = 0.18f;  // seconds
    float double_chance = 0.12f;
};

// Open -> closing -> closed -> opening -> open.
class Blink {
public:
    Blink(const BlinkSettings& settings, Random& random);
    void update(float dt, Random& random, bool automatic);
    void trigger();
    float closure() const;  // 0 open .. 1 closed
    bool active() const { return phase_ >= 0.f; }

private:
    BlinkSettings s_;
    float wait_, phase_ = -1.f;
    bool doubled_ = false;
};

// Damped spring, used for gaze so movement starts fast and settles softly.
struct Spring {
    float value = 0, velocity = 0;
    void update(float target, float dt, float stiffness = 20.f, float damping = 0.85f);
};

}  // namespace eman::face
