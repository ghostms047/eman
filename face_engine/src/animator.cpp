#include "eman/face/animator.hpp"

#include <algorithm>
#include <cmath>
#include <stdexcept>

namespace eman::face {
namespace {

constexpr float kTau = 6.28318530718f;

bool is_eye(const std::string& id) { return id.rfind("eye_", 0) == 0; }
bool is_effect(const std::string& id) { return id.rfind("fx_", 0) == 0; }
float lerp(float a, float b, float t) { return a + (b - a) * t; }

// How unlike two shapes are once both are scaled to the same box.
float shape_difference(const Sprite& a, const Sprite& b) {
    constexpr int n = 32;
    auto alpha = [](const Sprite& s, int i, int j) {
        const int x = 1 + int((i + 0.5f) / n * s.box.w), y = 1 + int((j + 0.5f) / n * s.box.h);
        return s.image.at(x, y)[3];
    };
    float different = 0, covered = 0;
    for (int j = 0; j < n; ++j)
        for (int i = 0; i < n; ++i) {
            const float p = alpha(a, i, j), q = alpha(b, i, j);
            different += std::fabs(p - q);
            covered += std::max(p, q);
        }
    const float shape = covered > 0 ? different / covered : 0.f;
    const float aspect = std::fabs(std::log((a.box.w / a.box.h) / (b.box.w / b.box.h)));
    return std::clamp(shape * 1.6f + aspect * 0.5f, 0.f, 1.f);
}

}  // namespace

Animator::Animator(const Assets& assets, Settings settings, unsigned seed)
    : assets_(assets), settings_(std::move(settings)), random_(seed), blink_(settings_.blink, random_),
      current_(settings_.default_expression), scratch_(assets.width, assets.height) {
    const auto it = assets_.expressions.find(current_);
    if (it == assets_.expressions.end()) throw std::runtime_error("unknown default expression: " + current_);
    for (const Layer& l : it->second) parts_.push_back({l.id, &l.sprite, &l.sprite, 0.f});
}

const Behaviour& Animator::behaviour() const {
    static const Behaviour standard;
    const auto it = settings_.behaviours.find(current_);
    return it == settings_.behaviours.end() ? standard : it->second;
}

void Animator::set_expression(const std::string& name, float seconds) {
    const auto it = assets_.expressions.find(name);
    if (it == assets_.expressions.end()) throw std::invalid_argument("unknown expression: " + name);
    if (name == current_) return;

    // What is on screen now becomes the starting point.
    std::map<std::string, const Sprite*> shown;
    std::map<std::string, Sprite> snapshot;
    for (const Part& part : parts_) {
        if (!transitioning()) {
            if (part.to) shown[part.id] = part.to;
            continue;
        }
        const Drawn d = transition_state(part);
        Image frame(assets_.width, assets_.height);
        draw(frame, part, d, d.box);
        Sprite sprite = make_sprite(frame);
        if (!sprite.empty()) snapshot[part.id] = std::move(sprite);
    }
    frozen_ = std::move(snapshot);
    for (const auto& [id, sprite] : frozen_) shown[id] = &sprite;

    std::vector<Part> next;
    for (const Layer& l : it->second) {  // manifest order is the draw order
        Part part{l.id, nullptr, &l.sprite, 0.f};
        if (const auto old = shown.find(l.id); old != shown.end()) {
            part.from = old->second;
            part.difference = shape_difference(*part.from, *part.to);
            shown.erase(old);
        }
        next.push_back(part);
    }
    for (const auto& [id, sprite] : shown) next.push_back({id, sprite, nullptr, 0.f});
    parts_ = std::move(next);
    current_ = name;
    duration_ = seconds >= 0.f ? std::max(seconds, 0.001f) : settings_.transition;
    progress_ = 0.f;
}

Animator::Drawn Animator::transition_state(const Part& part) const {
    Drawn d;
    const float t = progress_;
    if (t >= 1.f) {
        if (part.to) { d.box = part.to->box; d.to_weight = 1.f; }
        return d;
    }
    // Eyes lead; the mouth and effects follow slightly later.
    const float lead = is_eye(part.id) ? 0.f : 0.14f;
    const float local = std::clamp((t - lead) / (1.f - lead), 0.f, 1.f);

    if (part.from && part.to) {
        const Box &a = part.from->box, &b = part.to->box;
        const float move = ease_in_out(local), settle = ease_out_back(local);
        d.box = {lerp(a.cx, b.cx, move), lerp(a.cy, b.cy, move), lerp(a.w, b.w, settle), lerp(a.h, b.h, settle)};
        // Unlike shapes squash flat and swap quickly; similar shapes dissolve slowly.
        const float dip = std::pow(std::sin(local * kTau / 2), 2.f);
        d.box.h *= 1.f - dip * part.difference * (is_eye(part.id) ? 0.88f : 0.72f);
        d.box.w *= 1.f + dip * part.difference * 0.06f;
        const float window = lerp(0.9f, 0.22f, part.difference);
        d.to_weight = smoothstep((local - 0.5f) / window + 0.5f);
        if (local <= 0.f) d.to_weight = 0.f;
        d.from_weight = 1.f - d.to_weight;
        // Both shapes share one colour that travels across the whole transition.
        const Colour now = mix_oklab(part.from->mean, part.to->mean, ease_in_out(t));
        for (int c = 0; c < 3; ++c) {
            d.from_tint[c] = now[c] - part.from->mean[c];
            d.to_tint[c] = now[c] - part.to->mean[c];
        }
    } else if (part.to) {  // appearing
        const float in = std::clamp((t - 0.4f) / 0.6f, 0.f, 1.f);
        const float size = lerp(0.6f, 1.f, ease_out_back(in));
        d.box = {part.to->box.cx, part.to->box.cy, part.to->box.w * size, part.to->box.h * size};
        d.to_weight = smoothstep(in);
    } else if (part.from) {  // leaving
        const float out = std::clamp(t / 0.6f, 0.f, 1.f);
        const float size = lerp(1.f, 0.7f, ease_in_out(out));
        d.box = {part.from->box.cx, part.from->box.cy, part.from->box.w * size, part.from->box.h * size};
        d.from_weight = 1.f - smoothstep(out);
    }
    return d;
}

void Animator::draw(Image& layer, const Part& part, const Drawn& d, const Box& box) const {
    if (part.from) accumulate(layer, *part.from, box, d.from_weight, d.from_tint);
    if (part.to) accumulate(layer, *part.to, box, d.to_weight, d.to_tint);
}

void Animator::look_at(float x, float y) {
    tracking_ = true;
    target_x_ = std::clamp(x, -1.f, 1.f);
    target_y_ = std::clamp(y, -1.f, 1.f);
}

void Animator::release_gaze() {
    tracking_ = false;
    gaze_wait_ = 0.f;
}

void Animator::blink() {
    if (behaviour().blink != "none") blink_.trigger();
}

void Animator::set_idle(bool enabled) {
    idle_ = enabled;
    if (!enabled && !tracking_) target_x_ = target_y_ = 0.f;
}

void Animator::update(float dt) {
    dt = std::clamp(dt, 0.f, 0.1f);  // a stalled frame must not make the face jump
    time_ += dt;
    breath_phase_ = std::fmod(breath_phase_ + dt / behaviour().breath_period, 1.f);
    if (progress_ < 1.f) {
        progress_ = std::min(1.f, progress_ + dt / duration_);
        if (progress_ >= 1.f) {
            parts_.erase(std::remove_if(parts_.begin(), parts_.end(), [](const Part& p) { return !p.to; }),
                         parts_.end());
            for (Part& p : parts_) p.from = p.to;
            frozen_.clear();
        }
    }
    blink_.update(dt, random_, idle_ && behaviour().blink != "none");
    if (idle_ && !tracking_ && (gaze_wait_ -= dt) <= 0.f) {
        gaze_wait_ = random_.range(settings_.gaze_min, settings_.gaze_max);
        const bool centre = random_.range(0, 1) < 0.45f;  // mostly look ahead
        target_x_ = centre ? 0.f : random_.range(-1.f, 1.f);
        target_y_ = centre ? 0.f : random_.range(-0.7f, 0.7f);
    }
    gaze_x_.update(target_x_, dt);
    gaze_y_.update(target_y_, dt);
}

void Animator::render(Image& canvas) {
    if (canvas.width != assets_.width || canvas.height != assets_.height)
        canvas = Image(assets_.width, assets_.height);
    std::fill(canvas.pixels.begin(), canvas.pixels.end(), Rgba{0, 0, 0, 1});

    const Behaviour& mood = behaviour();
    const float breath = idle_ ? settings_.breath * std::sin(breath_phase_ * kTau) : 0.f;
    const float settled = smoothstep(progress_);

    std::vector<Drawn> states;
    float left = 1e9f, top = 1e9f, right = 1e9f, bottom = 1e9f;  // free space around the face
    for (const Part& p : parts_) {
        states.push_back(transition_state(p));
        const Drawn& d = states.back();
        if (d.from_weight + d.to_weight <= 0.f) continue;
        left = std::min(left, d.box.cx - d.box.w / 2);
        top = std::min(top, d.box.cy - d.box.h / 2);
        right = std::min(right, assets_.width - d.box.cx - d.box.w / 2);
        bottom = std::min(bottom, assets_.height - d.box.cy - d.box.h / 2);
    }
    auto bounded = [](float v, float back, float forward) {
        return std::clamp(v, -std::max(back, 0.f), std::max(forward, 0.f));
    };
    const float look_x = bounded(gaze_x_.value * settings_.gaze_x * mood.gaze, left, right);
    const float look_y = bounded(gaze_y_.value * settings_.gaze_y * mood.gaze, top, bottom);

    for (size_t i = 0; i < parts_.size(); ++i) {
        const Part& part = parts_[i];
        const Drawn& d = states[i];
        Box box = d.box;
        float follow = settings_.mouth_follow;
        if (is_eye(part.id)) {
            follow = 1.f;
            if (idle_ && mood.pulse > 0.f) {
                const float s = 1.f + mood.pulse * settled * std::sin(time_ * kTau / 1.1f);
                box.w *= s;
                box.h *= s;
            }
            if (mood.blink == "both" || mood.blink == part.id || blink_.active()) {
                const bool selected = mood.blink == "both" || mood.blink == part.id;
                const float shut = selected ? blink_.closure() : 0.f;
                box.h *= 1.f - 0.92f * shut;
                box.w *= 1.f + 0.04f * shut;
            }
        } else if (is_effect(part.id)) {
            const auto it = settings_.effects.find(part.id);
            const EffectMotion m = it == settings_.effects.end() ? EffectMotion{} : it->second;
            follow = m.follow;
            if (idle_) {
                const float wave = std::sin((time_ / m.period + m.phase) * kTau) * settled;
                box.cx += m.dx * wave;
                box.cy += m.dy * wave;
                box.w *= 1.f + m.pulse * wave;
                box.h *= 1.f + m.pulse * wave;
            }
        }
        box.cx += look_x * follow;
        box.cy += look_y * follow + bounded(breath, top - std::max(-look_y, 0.f), bottom - std::max(look_y, 0.f));
        draw(scratch_, part, d, box);
        composite_and_clear(canvas, scratch_);
    }
}

}  // namespace eman::face
