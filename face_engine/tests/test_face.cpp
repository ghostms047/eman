#include <cmath>
#include <cstdio>
#include <string>

#include "eman/face/animator.hpp"
#include "eman/face/json.hpp"

using namespace eman::face;

static int failures = 0;
#define CHECK(condition)                                                  \
    do {                                                                  \
        if (!(condition)) {                                               \
            std::printf("FAIL line %d: %s\n", __LINE__, #condition);      \
            ++failures;                                                   \
        }                                                                 \
    } while (0)

static float worst(const Image& a, const Image& b) {
    float w = 0;
    for (size_t i = 0; i < a.pixels.size(); ++i)
        for (int c = 0; c < 3; ++c) w = std::fmax(w, std::fabs(a.pixels[i][c] - b.pixels[i][c]));
    return w * 255;
}

// The artwork as supplied: layers stacked on black, no engine transforms.
static Image reference(const std::string& root, const Assets& assets, const std::string& name) {
    const Json manifest = Json::load(root + "/assets/faces/expressions.json");
    Image out(assets.width, assets.height);
    for (auto& p : out.pixels) p = {0, 0, 0, 1};
    for (const Json& layer : manifest["expressions"][name]["layers"].array) {
        Image image = load_png(root + "/assets/faces/" + layer.str("file", ""));
        composite_and_clear(out, image);
    }
    return out;
}

static void run(Animator& face, float seconds) {
    for (float t = 0; t < seconds - 1e-4f; t += 1.f / 60) face.update(1.f / 60);
}

int main(int argc, char** argv) {
    const std::string root = argc > 1 ? argv[1] : ".";
    const Assets assets = load_assets(root + "/assets/faces/expressions.json");
    const Settings settings = load_settings(root + "/config/face.json");
    CHECK(assets.names.size() == 21);

    Image canvas(assets.width, assets.height);
    {  // At rest every expression shows the supplied pixels unchanged.
        Animator face(assets, settings);
        face.set_idle(false);
        for (const auto& name : assets.names) {
            face.set_expression(name);
            run(face, 1.f);
            face.render(canvas);
            CHECK(!face.transitioning());
            CHECK(worst(canvas, reference(root, assets, name)) < 0.6f);
        }
    }
    {  // Blink closes gradually and reopens.
        Animator face(assets, settings);
        face.set_idle(false);
        face.blink();
        float previous = 0, peak = 0, largest_step = 0;
        for (int i = 0; i < 60; ++i) {
            face.update(1.f / 120);
            largest_step = std::fmax(largest_step, std::fabs(face.blink_closure() - previous));
            previous = face.blink_closure();
            peak = std::fmax(peak, previous);
        }
        CHECK(peak > 0.99f);
        CHECK(previous == 0.f);
        CHECK(largest_step < 0.35f);
    }
    {  // Expressions configured without blinking ignore it.
        Animator face(assets, settings);
        face.set_idle(false);
        face.set_expression("sleeping");
        run(face, 1.f);
        face.blink();
        face.update(0.05f);
        CHECK(face.blink_closure() == 0.f);
    }
    {  // Gaze moves smoothly towards a target.
        Animator face(assets, settings);
        face.look_at(1, 0);
        face.update(1.f / 60);
        CHECK(face.gaze_x() > 0.f && face.gaze_x() < 0.5f);
        run(face, 1.f);
        CHECK(std::fabs(face.gaze_x() - 1.f) < 0.02f);
    }
    {  // A transition starts where it was, passes through an in-between, and ends exactly.
        Animator face(assets, settings);
        face.set_idle(false);
        Image start(assets.width, assets.height), middle = start;
        face.render(start);
        face.set_expression("angry", 0.4f);
        face.render(canvas);
        CHECK(worst(canvas, start) < 1.f);
        run(face, 0.2f);
        face.render(middle);
        CHECK(worst(middle, start) > 40.f);
        CHECK(worst(middle, reference(root, assets, "angry")) > 40.f);
        // Interrupting continues from the frame on screen.
        face.set_expression("sad", 0.4f);
        face.render(canvas);
        double total = 0;
        for (size_t i = 0; i < canvas.pixels.size(); ++i)
            for (int c = 0; c < 3; ++c) total += std::fabs(canvas.pixels[i][c] - middle.pixels[i][c]);
        CHECK(total / (canvas.pixels.size() * 3) * 255 < 1.5);
        run(face, 1.f);
        face.render(canvas);
        CHECK(worst(canvas, reference(root, assets, "sad")) < 0.6f);
    }
    {  // Colour travels between expressions.
        const Colour green{0, 1, 0.57f}, red{1, 0, 0};
        const Colour half = mix_oklab(green, red, 0.5f);
        CHECK(half[0] > 0.2f && half[0] < 1.f && half[1] > 0.2f && half[1] < 1.f);
    }
    {  // Unknown names are rejected.
        Animator face(assets, settings);
        bool threw = false;
        try { face.set_expression("nope"); } catch (const std::exception&) { threw = true; }
        CHECK(threw);
    }
    {  // Same seed, same animation.
        Animator a(assets, settings, 3), b(assets, settings, 3);
        run(a, 12.f);
        run(b, 12.f);
        Image other(assets.width, assets.height);
        a.render(canvas);
        b.render(other);
        CHECK(worst(canvas, other) == 0.f);
    }
    std::printf(failures ? "%d check(s) failed\n" : "all face checks passed\n", failures);
    return failures ? 1 : 0;
}
