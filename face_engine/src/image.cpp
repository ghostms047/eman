#include "eman/face/image.hpp"

#include <png.h>

#include <algorithm>
#include <cmath>
#include <cstring>
#include <stdexcept>

namespace eman::face {

Image load_png(const std::string& path) {
    png_image png;
    std::memset(&png, 0, sizeof png);
    png.version = PNG_IMAGE_VERSION;
    if (!png_image_begin_read_from_file(&png, path.c_str()))
        throw std::runtime_error(path + ": " + png.message);
    png.format = PNG_FORMAT_RGBA;
    std::vector<png_byte> bytes(PNG_IMAGE_SIZE(png));
    if (!png_image_finish_read(&png, nullptr, bytes.data(), 0, nullptr)) {
        const std::string why = png.message;
        png_image_free(&png);
        throw std::runtime_error(path + ": " + why);
    }
    Image out(static_cast<int>(png.width), static_cast<int>(png.height));
    for (size_t i = 0; i < out.pixels.size(); ++i) {
        const float a = bytes[i * 4 + 3] / 255.f;
        out.pixels[i] = {bytes[i * 4] / 255.f * a, bytes[i * 4 + 1] / 255.f * a, bytes[i * 4 + 2] / 255.f * a, a};
    }
    return out;
}

Sprite make_sprite(const Image& full) {
    int x0 = full.width, y0 = full.height, x1 = 0, y1 = 0;
    double sum[4] = {0, 0, 0, 0};
    for (int y = 0; y < full.height; ++y)
        for (int x = 0; x < full.width; ++x) {
            const Rgba& p = full.at(x, y);
            if (p[3] <= 0.f) continue;
            x0 = std::min(x0, x); y0 = std::min(y0, y);
            x1 = std::max(x1, x + 1); y1 = std::max(y1, y + 1);
            for (int c = 0; c < 4; ++c) sum[c] += p[c];
        }
    Sprite s;
    if (x1 <= x0) return s;
    s.x = x0 - 1;
    s.y = y0 - 1;
    s.image = Image(x1 - x0 + 2, y1 - y0 + 2);
    for (int y = y0; y < y1; ++y)
        for (int x = x0; x < x1; ++x) s.image.at(x - s.x, y - s.y) = full.at(x, y);
    s.box = {(x0 + x1) / 2.f, (y0 + y1) / 2.f, float(x1 - x0), float(y1 - y0)};
    for (int c = 0; c < 3; ++c) s.mean[c] = static_cast<float>(sum[c] / sum[3]);
    return s;
}

void accumulate(Image& layer, const Sprite& s, const Box& t, float weight, const Colour& tint) {
    if (s.empty() || weight <= 0.f || t.w < 0.01f || t.h < 0.01f) return;
    const float kx = s.box.w / t.w, ky = s.box.h / t.h;  // destination -> source
    const int x0 = std::max(0, int(std::floor(t.cx - t.w / 2 - 1.f / kx - 1)));
    const int x1 = std::min(layer.width, int(std::ceil(t.cx + t.w / 2 + 1.f / kx + 1)));
    const int y0 = std::max(0, int(std::floor(t.cy - t.h / 2 - 1.f / ky - 1)));
    const int y1 = std::min(layer.height, int(std::ceil(t.cy + t.h / 2 + 1.f / ky + 1)));
    for (int y = y0; y < y1; ++y) {
        const float v = s.box.cy + (y + 0.5f - t.cy) * ky - s.y - 0.5f;
        const int iv = int(std::floor(v));
        if (iv < 0 || iv + 1 >= s.image.height) continue;
        const float fv = v - iv;
        for (int x = x0; x < x1; ++x) {
            const float u = s.box.cx + (x + 0.5f - t.cx) * kx - s.x - 0.5f;
            const int iu = int(std::floor(u));
            if (iu < 0 || iu + 1 >= s.image.width) continue;
            const float fu = u - iu;
            Rgba p;
            for (int c = 0; c < 4; ++c)
                p[c] = (s.image.at(iu, iv)[c] * (1 - fu) + s.image.at(iu + 1, iv)[c] * fu) * (1 - fv) +
                       (s.image.at(iu, iv + 1)[c] * (1 - fu) + s.image.at(iu + 1, iv + 1)[c] * fu) * fv;
            if (p[3] <= 0.f) continue;
            Rgba& out = layer.at(x, y);
            for (int c = 0; c < 3; ++c) out[c] += weight * std::clamp(p[c] + tint[c] * p[3], 0.f, p[3]);
            out[3] += weight * p[3];
        }
    }
}

void composite_and_clear(Image& canvas, Image& layer) {
    for (size_t i = 0; i < canvas.pixels.size(); ++i) {
        Rgba& src = layer.pixels[i];
        if (src[3] <= 0.f) continue;
        const float keep = 1.f - std::min(src[3], 1.f);
        for (int c = 0; c < 4; ++c) canvas.pixels[i][c] = std::min(src[c], 1.f) + canvas.pixels[i][c] * keep;
        src = {0, 0, 0, 0};
    }
}

}  // namespace eman::face
