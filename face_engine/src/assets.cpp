#include "eman/face/assets.hpp"

#include <algorithm>
#include <stdexcept>

#include "eman/face/json.hpp"

namespace eman::face {

Settings load_settings(const std::string& path) {
    const Json root = Json::load(path);
    Settings s;
    auto read = [](const Json& from, const char* key, float& value) { value = float(from.num(key, value)); };
    s.transition = std::max(0.01f, float(root.num("transition_ms", 320) / 1000));
    s.default_expression = root.str("default_expression", s.default_expression);
    const Json& blink = root["blink"];
    read(blink, "min_interval_s", s.blink.min_interval);
    read(blink, "max_interval_s", s.blink.max_interval);
    read(blink, "double_chance", s.blink.double_chance);
    s.blink.duration = std::max(0.05f, float(blink.num("duration_ms", 180) / 1000));
    const Json& gaze = root["gaze"];
    read(gaze, "max_x", s.gaze_x);
    read(gaze, "max_y", s.gaze_y);
    read(gaze, "min_interval_s", s.gaze_min);
    read(gaze, "max_interval_s", s.gaze_max);
    read(gaze, "mouth_follow", s.mouth_follow);
    read(root, "breath_px", s.breath);
    for (const auto& [name, j] : root["behaviours"].object) {
        Behaviour b;
        b.blink = j.str("blink", b.blink);
        read(j, "gaze", b.gaze);
        read(j, "pulse", b.pulse);
        b.breath_period = std::max(0.5f, float(j.num("breath_period_s", b.breath_period)));
        s.behaviours[name] = b;
    }
    for (const auto& [id, j] : root["effects"].object) {
        EffectMotion m;
        read(j, "dx", m.dx);
        read(j, "dy", m.dy);
        read(j, "pulse", m.pulse);
        read(j, "phase", m.phase);
        read(j, "follow", m.follow);
        m.period = std::max(0.1f, float(j.num("period_s", m.period)));
        s.effects[id] = m;
    }
    return s;
}

Assets load_assets(const std::string& manifest_path) {
    const Json root = Json::load(manifest_path);
    const size_t slash = manifest_path.find_last_of('/');
    const std::string folder = slash == std::string::npos ? "" : manifest_path.substr(0, slash + 1);
    const Json& canvas = root["canvas"];
    if (canvas.array.size() != 2) throw std::runtime_error("manifest: canvas must be [width, height]");
    Assets a;
    a.width = int(canvas.array[0].number);
    a.height = int(canvas.array[1].number);
    for (const auto& [name, expression] : root["expressions"].object) {
        std::vector<Layer> layers;
        for (const Json& entry : expression["layers"].array) {
            const std::string file = folder + entry.str("file", "");
            const Image image = load_png(file);
            if (image.width != a.width || image.height != a.height)
                throw std::runtime_error(file + ": size differs from the canvas");
            Layer layer{entry.str("id", ""), make_sprite(image)};
            if (layer.id.empty() || layer.sprite.empty()) throw std::runtime_error(file + ": unnamed or blank layer");
            layers.push_back(std::move(layer));
        }
        if (layers.empty()) throw std::runtime_error("manifest: expression without layers: " + name);
        a.names.push_back(name);
        a.expressions[name] = std::move(layers);
    }
    if (a.names.empty()) throw std::runtime_error("manifest: no expressions");
    return a;
}

}  // namespace eman::face
