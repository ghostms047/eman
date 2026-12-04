// Writes raw RGB24 frames to stdout from a timeline on stdin.
// Timeline lines: "<seconds> expression <name>" | "<seconds> look <x> <y>" |
// "<seconds> release" | "<seconds> blink" | "<seconds> end"
#include <algorithm>
#include <cstdio>
#include <iostream>
#include <sstream>
#include <vector>

#include "eman/face/animator.hpp"

int main(int argc, char** argv) {
    if (argc != 3) {
        std::cerr << "usage: eman_face_preview <repo-root> <fps> < timeline\n";
        return 2;
    }
    try {
        using namespace eman::face;
        const std::string root = argv[1];
        const float fps = std::stof(argv[2]);
        const Assets assets = load_assets(root + "/assets/faces/expressions.json");
        Animator face(assets, load_settings(root + "/config/face.json"), 7);
        Image canvas(assets.width, assets.height);
        std::vector<unsigned char> bytes(canvas.pixels.size() * 3);
        long frame = 0;
        std::string line;
        while (std::getline(std::cin, line)) {
            std::istringstream in(line);
            double at = 0;
            std::string command;
            if (!(in >> at >> command)) continue;
            for (; frame < long(at * fps + 0.5); ++frame) {
                face.update(1.f / fps);
                face.render(canvas);
                for (size_t i = 0; i < canvas.pixels.size(); ++i)
                    for (int c = 0; c < 3; ++c)
                        bytes[i * 3 + c] = static_cast<unsigned char>(std::min(canvas.pixels[i][c], 1.f) * 255 + 0.5f);
                if (std::fwrite(bytes.data(), 1, bytes.size(), stdout) != bytes.size()) return 1;
            }
            if (command == "expression") {
                std::string name;
                in >> name;
                face.set_expression(name);
            } else if (command == "look") {
                float x = 0, y = 0;
                in >> x >> y;
                face.look_at(x, y);
            } else if (command == "release") {
                face.release_gaze();
            } else if (command == "blink") {
                face.blink();
            } else if (command == "end") {
                break;
            }
        }
    } catch (const std::exception& error) {
        std::cerr << error.what() << "\n";
        return 1;
    }
    return 0;
}
