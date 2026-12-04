#include "eman/face/motion.hpp"

#include <algorithm>
#include <cmath>

namespace eman::face {

float smoothstep(float t) {
    t = std::clamp(t, 0.f, 1.f);
    return t * t * (3 - 2 * t);
}

float ease_in_out(float t) {
    t = std::clamp(t, 0.f, 1.f);
    return t < 0.5f ? 4 * t * t * t : 1 - std::pow(-2 * t + 2, 3.f) / 2;
}

float ease_out_back(float t) {
    t = std::clamp(t, 0.f, 1.f) - 1;
    return 1 + 2.4f * t * t * t + 1.4f * t * t;
}

namespace {
float to_linear(float c) { return c <= 0.04045f ? c / 12.92f : std::pow((c + 0.055f) / 1.055f, 2.4f); }
float to_srgb(float c) {
    c = std::clamp(c, 0.f, 1.f);
    return c <= 0.0031308f ? c * 12.92f : 1.055f * std::pow(c, 1 / 2.4f) - 0.055f;
}
Colour to_oklab(const Colour& s) {
    const float r = to_linear(s[0]), g = to_linear(s[1]), b = to_linear(s[2]);
    const float l = std::cbrt(0.4122214708f * r + 0.5363325363f * g + 0.0514459929f * b);
    const float m = std::cbrt(0.2119034982f * r + 0.6806995451f * g + 0.1073969566f * b);
    const float q = std::cbrt(0.0883024619f * r + 0.2817188376f * g + 0.6299787005f * b);
    return {0.2104542553f * l + 0.7936177850f * m - 0.0040720468f * q,
            1.9779984951f * l - 2.4285922050f * m + 0.4505937099f * q,
            0.0259040371f * l + 0.7827717662f * m - 0.8086757660f * q};
}
Colour from_oklab(const Colour& k) {
    const float l = std::pow(k[0] + 0.3963377774f * k[1] + 0.2158037573f * k[2], 3.f);
    const float m = std::pow(k[0] - 0.1055613458f * k[1] - 0.0638541728f * k[2], 3.f);
    const float q = std::pow(k[0] - 0.0894841775f * k[1] - 1.2914855480f * k[2], 3.f);
    return {to_srgb(4.0767416621f * l - 3.3077115913f * m + 0.2309699292f * q),
            to_srgb(-1.2684380046f * l + 2.6097574011f * m - 0.3413193965f * q),
            to_srgb(-0.0041960863f * l - 0.7034186147f * m + 1.7076147010f * q)};
}
}  // namespace

Colour mix_oklab(const Colour& a, const Colour& b, float t) {
    if (t <= 0.f) return a;
    if (t >= 1.f) return b;
    const Colour x = to_oklab(a), y = to_oklab(b);
    return from_oklab({x[0] + (y[0] - x[0]) * t, x[1] + (y[1] - x[1]) * t, x[2] + (y[2] - x[2]) * t});
}

Blink::Blink(const BlinkSettings& settings, Random& random)
    : s_(settings), wait_(random.range(settings.min_interval, settings.max_interval)) {}

void Blink::trigger() {
    if (!active()) phase_ = 0.f;
}

void Blink::update(float dt, Random& random, bool automatic) {
    if (active()) {
        phase_ += dt / s_.duration;
        if (phase_ < 1.f) return;
        phase_ = -1.f;
        const bool again = !doubled_ && random.range(0, 1) < s_.double_chance;
        doubled_ = again;
        wait_ = again ? 0.09f : random.range(s_.min_interval, s_.max_interval);
    } else if (automatic && (wait_ -= dt) <= 0.f) {
        phase_ = 0.f;
    }
}

float Blink::closure() const {
    if (!active()) return 0.f;
    // 35 % closing (accelerating), 15 % closed, 50 % opening (decelerating).
    if (phase_ < 0.35f) return std::pow(phase_ / 0.35f, 2.f);
    if (phase_ < 0.50f) return 1.f;
    return std::pow(1.f - (phase_ - 0.50f) / 0.50f, 2.f);
}

void Spring::update(float target, float dt, float stiffness, float damping) {
    constexpr float step = 1.f / 240.f;
    while (dt > 0.f) {
        const float h = std::min(dt, step);
        velocity += (stiffness * stiffness * (target - value) - 2 * damping * stiffness * velocity) * h;
        value += velocity * h;
        dt -= h;
    }
}

}  // namespace eman::face
