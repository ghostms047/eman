// Pixel containers and the only two drawing operations the face needs.
#pragma once
#include <array>
#include <string>
#include <vector>

namespace eman::face {

using Rgba = std::array<float, 4>;  // premultiplied, 0..1
using Colour = std::array<float, 3>;

struct Image {
    int width = 0, height = 0;
    std::vector<Rgba> pixels;
    Image() = default;
    Image(int w, int h) : width(w), height(h), pixels(static_cast<size_t>(w) * h, Rgba{0, 0, 0, 0}) {}
    Rgba& at(int x, int y) { return pixels[static_cast<size_t>(y) * width + x]; }
    const Rgba& at(int x, int y) const { return pixels[static_cast<size_t>(y) * width + x]; }
};

struct Box {
    float cx = 0, cy = 0, w = 0, h = 0;  // canvas coordinates
};

// A layer cropped to its visible pixels. The artwork itself is never modified.
struct Sprite {
    Image image;             // includes a 1 px transparent border
    int x = 0, y = 0;        // canvas position of image(0, 0)
    Box box;                 // tight bounds of visible pixels
    Colour mean{0, 0, 0};    // alpha-weighted mean colour
    bool empty() const { return box.w <= 0; }
};

Image load_png(const std::string& path);  // throws std::runtime_error
Sprite make_sprite(const Image& full_canvas);

// Adds weight * sprite, warped into `target`, onto `layer`. `tint` shifts the colour.
void accumulate(Image& layer, const Sprite& sprite, const Box& target, float weight, const Colour& tint);
// Standard "source over destination", then clears the source.
void composite_and_clear(Image& canvas, Image& layer);

}  // namespace eman::face
