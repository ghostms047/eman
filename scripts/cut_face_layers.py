"""Cut TEMPORARY face layers out of the owner's reference images.

Existing pixels are separated, moved onto the 266x223 display canvas and, for
the sheet only, scaled slightly. Nothing is drawn or restyled. The owner's
final PNG layers replace this output.

Development tool only; needs numpy, scipy and Pillow:
    python3 scripts/cut_face_layers.py
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

FACES = Path(__file__).resolve().parents[1] / "assets" / "faces"
CANVAS = (266, 223)
EYE_ANCHOR = (134.25, 75.5)  # midpoint between the eyes on the native canvas
SHEET_SCALE = 105 / 108      # native eye width / sheet eye width
CELL_X = (0, 350, 640, 940, 1230, 1536)
CELL_Y = (0, 260, 490, 720, 1024)
ROW_EYE_Y = (120, 349, 585, 831)  # eye line of each sheet row

# (name, row, column, effect groups as boxes in sheet pixels)
SHEET = (
    ("neutral", 0, 0, {}), ("happy", 0, 1, {}), ("wink", 0, 2, {}),
    ("surprised", 0, 3, {}), ("blank", 0, 4, {}),
    ("sad", 1, 0, {}), ("crying", 1, 1, {}), ("love", 1, 3, {}),
    ("shy", 1, 4, {"blush_left": (1240, 380, 1310, 420), "blush_right": (1415, 380, 1480, 420)}),
    ("cool", 2, 0, {"glasses": (70, 598, 312, 646)}),
    ("sleeping", 2, 1, {"z_small": (555, 535, 590, 570), "z_large": (588, 512, 625, 556)}),
    ("confused", 2, 2, {"question": (865, 510, 915, 585)}),
    ("alert", 2, 3, {"exclaim_1": (1160, 500, 1192, 580), "exclaim_2": (1178, 510, 1216, 580)}),
    ("nervous", 2, 4, {"sweat": (1460, 520, 1496, 572)}),
    ("mischievous", 3, 0, {}), ("upset", 3, 1, {}), ("idle_white", 3, 2, {}),
    ("starstruck", 3, 3, {}), ("dizzy", 3, 4, {}),
)
# Native-resolution faces: (name, file). "angry" uses the owner's chosen gradient style.
NATIVE = (("smirk", "1000031902.jpg"), ("angry", "1000031907.jpg"))


def find_shapes(rgb: np.ndarray, threshold: int) -> list[tuple[np.ndarray, tuple]]:
    labels, _ = ndimage.label(rgb.max(2) > threshold, structure=np.ones((3, 3)))
    shapes = []
    for index, box in enumerate(ndimage.find_objects(labels), 1):
        mask = labels == index
        if mask.sum() > 25:
            shapes.append((mask, (box[1].start, box[0].start, box[1].stop, box[0].stop)))
    return shapes


def extract(rgb: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """RGBA layer: solid interior unchanged, soft edge converted to alpha."""
    grown = ndimage.binary_dilation(mask, iterations=1)
    core = ndimage.binary_erosion(mask, structure=np.ones((3, 3)))
    peak = rgb.max(2)
    out = np.zeros(rgb.shape[:2] + (4,))
    distance, (near_y, near_x) = ndimage.distance_transform_edt(~core, return_indices=True)
    brightest = ndimage.maximum_filter(np.where(grown, peak, 0), size=5)
    for y, x in zip(*np.nonzero(grown)):
        if core[y, x]:
            out[y, x] = (*rgb[y, x], 255)
            continue
        if core.any() and distance[y, x] <= 4:
            colour = rgb[near_y[y, x], near_x[y, x]]
        else:  # thin outline with no solid interior
            colour = rgb[y, x] * brightest[y, x] / max(peak[y, x], 1)
        alpha = min(peak[y, x] / max(colour.max(), 1), 1.0)
        out[y, x] = (*np.clip(colour, 0, 255), 255 * alpha)
    return out.round().astype(np.uint8)


def centre(box: tuple) -> tuple[float, float]:
    return (box[0] + box[2]) / 2, (box[1] + box[3]) / 2


def classify(shapes: list, effects: dict, origin: tuple) -> dict[str, np.ndarray]:
    groups: dict[str, np.ndarray] = {}
    rest = []
    for mask, box in shapes:
        cx, cy = centre(box)
        cx, cy = cx + origin[0], cy + origin[1]
        for name, (x0, y0, x1, y1) in effects.items():
            if x0 <= cx <= x1 and y0 <= cy <= y1:
                key = f"fx_{name}"
                groups[key] = groups.get(key, False) | mask
                break
        else:
            rest.append((mask, box))
    if len(rest) != 3:
        raise ValueError(f"expected two eyes and a mouth, found {len(rest)} shapes")
    mouth = max(rest, key=lambda s: centre(s[1])[1])
    left, right = sorted((s for s in rest if s is not mouth), key=lambda s: s[1][0])
    return {"eye_left": left[0], "eye_right": right[0], "mouth": mouth[0], **groups}


def bounds(mask: np.ndarray) -> tuple:
    ys, xs = np.nonzero(mask)
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1


def place(layer: np.ndarray, scale: float, offset: tuple) -> Image.Image:
    # Resample premultiplied so transparent pixels do not darken the edges.
    image = Image.fromarray(layer, "RGBA").convert("RGBa")
    transform = (1 / scale, 0, -offset[0] / scale, 0, 1 / scale, -offset[1] / scale)
    resample = Image.BICUBIC if scale != 1 else Image.NEAREST
    return image.transform(CANVAS, Image.AFFINE, transform, resample).convert("RGBA")


def save(name: str, source: str, rgb: np.ndarray, masks: dict, scale: float, offset: tuple) -> dict:
    folder = FACES / "temporary" / name
    folder.mkdir(parents=True, exist_ok=True)
    layers = []
    for key, mask in sorted(masks.items()):
        image = place(extract(rgb, mask), scale, offset)
        image.save(folder / f"{key}.png", optimize=True)
        box = image.getbbox()
        layers.append({"id": key, "file": f"temporary/{name}/{key}.png",
                       "centre": [(box[0] + box[2]) / 2, (box[1] + box[3]) / 2]})
    return {"source": source, "temporary": True, "layers": layers}


def main() -> None:
    expressions = {}
    sheet = Image.open(FACES / "reference" / "1000031909.png").convert("RGB")
    for name, row, column, effects in SHEET:
        origin = (CELL_X[column], CELL_Y[row])
        cell = sheet.crop((*origin, CELL_X[column + 1], CELL_Y[row + 1]))
        rgb = np.asarray(cell, dtype=float)
        masks = classify(find_shapes(rgb, 60), effects, origin)
        eye_x = sum(centre(bounds(masks[k]))[0] for k in ("eye_left", "eye_right")) / 2
        offset = [EYE_ANCHOR[0] - eye_x * SHEET_SCALE,
                  EYE_ANCHOR[1] - (ROW_EYE_Y[row] - origin[1]) * SHEET_SCALE]
        x0, y0, x1, y1 = bounds(np.logical_or.reduce(list(masks.values())))
        # Keep the whole face, effects included, at least 2 px inside the canvas.
        for axis, (low, high) in enumerate(((x0, x1), (y0, y1))):
            offset[axis] += max(0, 2 - (low * SHEET_SCALE + offset[axis]))
            offset[axis] -= max(0, high * SHEET_SCALE + offset[axis] - (CANVAS[axis] - 2))
        expressions[name] = save(name, "1000031909.png", rgb, masks, SHEET_SCALE, tuple(offset))
    for name, filename in NATIVE:
        rgb = np.asarray(Image.open(FACES / "reference" / filename).convert("RGB"), dtype=float)
        masks = classify(find_shapes(rgb, 20), {}, (0, 0))
        expressions[name] = save(name, filename, rgb, masks, 1, (0, 0))
    manifest = {"canvas": list(CANVAS), "background": "#000000", "expressions": expressions}
    (FACES / "expressions.json").write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
