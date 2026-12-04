// Expressions and tuning, loaded from data. No expression names are compiled in.
#pragma once
#include <map>
#include <string>
#include <vector>

#include "eman/face/image.hpp"
#include "eman/face/motion.hpp"

namespace eman::face {

struct Layer {
    std::string id;  // "eye_*" blink and gaze; "fx_*" are effects; others follow the mouth
    Sprite sprite;
};

struct Behaviour {
    std::string blink = "both";  // "both", "none", or one layer id
    float gaze = 1.f;            // 0 keeps the eyes still
    float pulse = 0.f;           // eye size oscillation, fraction
    float breath_period = 4.2f;  // seconds
};

struct EffectMotion {
    float dx = 0, dy = 0, pulse = 0, period = 2.f, phase = 0;
    float follow = 0;  // share of gaze movement
};

struct Settings {
    float transition = 0.32f;  // seconds
    BlinkSettings blink;
    float gaze_x = 7.f, gaze_y = 4.f, gaze_min = 1.4f, gaze_max = 4.0f, mouth_follow = 0.35f;
    float breath = 1.2f;       // pixels
    std::string default_expression = "neutral";
    std::map<std::string, Behaviour> behaviours;
    std::map<std::string, EffectMotion> effects;
};

struct Assets {
    int width = 0, height = 0;
    std::vector<std::string> names;  // sorted
    std::map<std::string, std::vector<Layer>> expressions;
};

Settings load_settings(const std::string& face_json);
Assets load_assets(const std::string& manifest_path);  // layer paths are relative to its folder

}  // namespace eman::face
