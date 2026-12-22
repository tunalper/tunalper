"""Builds the animated banner of the profile page and points README.md at it.

    python3 scripts/build.py <folder with captured frames>

The frames are screenshots of the opening of https://tunalper.github.io at a
960x480 viewport (?capture mode), 15 a second. They go back to world pixels,
the end dissolves into the start so the loop has no seam, and the result is a
lossless WebP. The file name carries a content hash, so caches never show an
old one.
"""

import glob
import hashlib
import io
import os
import sys

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://tunalper.github.io/"
W, H, UP, FPS, DISSOLVE = 480, 240, 3, 15, 14


def bayer(n=8):
    m = [[0]]
    while len(m) < n:
        m = [[4 * v for v in r] + [4 * v + 2 for v in r] for r in m] + [[4 * v + 3 for v in r] + [4 * v + 1 for v in r] for r in m]
    tile = Image.new("L", (n, n))
    tile.putdata([v for r in m for v in r])
    out = Image.new("L", (W, H))
    for y in range(0, H, n):
        for x in range(0, W, n):
            out.paste(tile, (x, y))
    return out


def main(folder):
    frames = [Image.open(f).convert("RGB").resize((W, H), Image.NEAREST) for f in sorted(glob.glob(os.path.join(folder, "*.png")))]
    # open water moves on twos, everything alive on ones
    sea = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(sea)
    d.rectangle([0, 150, 99, H], fill=255)
    d.rectangle([276, 150, W, H], fill=255)
    for i in range(1, len(frames), 2):
        frames[i] = Image.composite(frames[i - 1], frames[i], sea)
    # the last frames dissolve into the first ones
    dots, n, loop = bayer(), len(frames) - DISSOLVE, []
    for i in range(n):
        f = frames[i]
        if i < DISSOLVE:
            t = (i + 1) / (DISSOLVE + 1) * 64
            f = Image.composite(f, frames[n + i], dots.point(lambda b: 255 if b < t else 0))
        loop.append(f)
    # corners cut in pixel steps: it sits on a light or a dark page
    mask = Image.new("L", (W, H), 255)
    d = ImageDraw.Draw(mask)
    for r, c in enumerate([4, 2, 1, 1]):
        for y in (r, H - 1 - r):
            d.line([(0, y), (c - 1, y)], fill=0)
            d.line([(W - c, y), (W - 1, y)], fill=0)
    big = []
    for f in loop:
        f = f.convert("RGBA")
        f.putalpha(mask)
        big.append(f.resize((W * UP, H * UP), Image.NEAREST))
    buf = io.BytesIO()
    big[0].save(buf, "WEBP", save_all=True, append_images=big[1:], duration=round(1000 / FPS), loop=0, lossless=True, quality=60, method=4)
    data = buf.getvalue()
    name = f"scylla-charybdis-{hashlib.sha256(data).hexdigest()[:8]}.webp"
    os.makedirs(os.path.join(ROOT, "assets"), exist_ok=True)
    for old in glob.glob(os.path.join(ROOT, "assets", "scylla-charybdis-*.webp")):
        os.remove(old)
    with open(os.path.join(ROOT, "assets", name), "wb") as f:
        f.write(data)
    with open(os.path.join(ROOT, "README.md"), "w") as f:
        f.write(f'<p align="center"><a href="{SITE}"><img src="assets/{name}" width="100%" alt="SCYLLA CHARYBDIS: a galley with the Bitcoin mark on its sail passes between a six-headed sea monster and a whirlpool at sunset. Opens tunalper.github.io"></a></p>\n')
    print(name, len(data), n, "frames")


if __name__ == "__main__":
    main(sys.argv[1])
