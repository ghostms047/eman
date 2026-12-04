// Turns an expression request plus elapsed time into pixels. UI-toolkit independent.
#pragma once
#include <map>
#include <string>
#include <vector>

#include "eman/face/assets.hpp"

namespace eman::face {

class Animator {
public:
    // `assets` must outlive the animator. Throws if the default expression is unknown.
    Animator(const Assets& assets, Settings settings, unsigned seed = 1);

    void set_expression(const std::string& name, float seconds = -1.f);  // throws on unknown name
    void look_at(float x, float y);  // -1..1, for example towards a detected person
    void release_gaze();             // return to idle looking around
    void blink();
    void set_idle(bool enabled);     // automatic blink, gaze, breathing and effect motion
    void update(float dt);           // seconds
    void render(Image& canvas);      // canvas is cleared to opaque black

    const std::string& expression() const { return current_; }
    bool transitioning() const { return progress_ < 1.f; }
    float blink_closure() const { return blink_.closure(); }
    float gaze_x() const { return gaze_x_.value; }
    float gaze_y() const { return gaze_y_.value; }

private:
    struct Part {  // one layer id during a transition
        std::string id;
        const Sprite* from = nullptr;
        const Sprite* to = nullptr;
        float difference = 0.f;  // shape difference 0..1
    };
    struct Drawn {  // transition result before idle motion
        Box box;
        float from_weight = 0, to_weight = 0;
        Colour from_tint{0, 0, 0}, to_tint{0, 0, 0};
    };

    Drawn transition_state(const Part& part) const;
    void draw(Image& layer, const Part& part, const Drawn& d, const Box& box) const;
    const Behaviour& behaviour() const;

    const Assets& assets_;
    Settings settings_;
    Random random_;
    Blink blink_;
    Spring gaze_x_, gaze_y_;
    float target_x_ = 0, target_y_ = 0, gaze_wait_ = 1.5f;
    bool tracking_ = false, idle_ = true;
    float time_ = 0, breath_phase_ = 0, progress_ = 1.f, duration_ = 0.32f;
    std::string current_;
    std::vector<Part> parts_;
    std::map<std::string, Sprite> frozen_;  // snapshot used when a transition is interrupted
    Image scratch_;
};

}  // namespace eman::face
