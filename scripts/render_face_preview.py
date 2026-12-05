"""Render a preview video of the face animation (development tool).

Needs a built eman_face_preview, ffmpeg and Pillow:
    cmake -S face_engine -B build/face && cmake --build build/face
    python3 scripts/render_face_preview.py build/face/eman_face_preview preview.mp4
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
FPS, WIDTH, HEIGHT, SCALE, BAR = 30, 266, 223, 3, 51
TOUR = ("happy", "wink", "surprised", "blank", "sad", "crying", "angry", "love", "shy", "cool",
        "sleeping", "confused", "alert", "nervous", "mischievous", "upset", "idle_white",
        "starstruck", "dizzy", "smirk", "neutral")


def timeline() -> tuple[list[str], list[tuple[float, str]], float]:
    lines = ["2.0 blink", "3.5 look -1 0", "4.5 look 1 0", "5.5 look 0 -1", "6.3 look 0 1",
             "7.0 look 0 0", "7.8 release"]
    captions = [(0.0, "neutral: idle, blink"), (3.5, "neutral: looking around"), (7.8, "neutral: idle")]
    t = 12.0
    for name in TOUR:
        lines.append(f"{t} expression {name}")
        captions.append((t, name))
        t += 2.8
    lines.append(f"{t} expression angry")
    captions.append((t, "interrupted changes"))
    for name in ("love", "sad", "happy", "neutral"):
        t += 0.17 if name != "neutral" else 1.5
        lines.append(f"{t:.2f} expression {name}")
    t += 3.0
    lines.append(f"{t:.2f} end")
    return lines, captions, t


def main(binary: str, output: str) -> None:
    lines, captions, _ = timeline()
    engine = subprocess.Popen([binary, str(ROOT), str(FPS)], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    engine.stdin.write(("\n".join(lines) + "\n").encode())
    engine.stdin.close()
    size = (WIDTH * SCALE, HEIGHT * SCALE + BAR)
    video = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{size[0]}x{size[1]}", "-r", str(FPS), "-i", "-", "-c:v", "libx264",
         "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", output],
        stdin=subprocess.PIPE)
    font = ImageFont.load_default(size=24)
    frame = 0
    while len(data := engine.stdout.read(WIDTH * HEIGHT * 3)) == WIDTH * HEIGHT * 3:
        face = Image.frombytes("RGB", (WIDTH, HEIGHT), data)
        page = Image.new("RGB", size, (28, 28, 28))
        page.paste(face.resize((size[0], HEIGHT * SCALE), Image.BICUBIC), (0, 0))
        caption = [text for start, text in captions if start <= frame / FPS][-1]
        ImageDraw.Draw(page).text((16, HEIGHT * SCALE + 12), caption, fill=(210, 210, 210), font=font)
        video.stdin.write(page.tobytes())
        frame += 1
    video.stdin.close()
    if engine.wait() or video.wait():
        raise SystemExit("preview rendering failed")
    print(f"{output}: {frame} frames, {frame / FPS:.1f} s")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(sys.argv[1], sys.argv[2])
