#!/usr/bin/env python3
"""
Generates the app icons (PWA + Android) from code, so they can be regenerated
and are not binary blobs of unknown origin.

Design: deep green field, a gold eight-pointed star (rub' al-hizb motif) with a
small crescent at its centre, and a thin gold inner border.
"""
import math
import os
import sys

from PIL import Image, ImageDraw

OUT = sys.argv[1] if len(sys.argv) > 1 else "src/SadaqahJariyah/wwwroot"
GREEN_TOP = (18, 63, 48)
GREEN_BOTTOM = (9, 40, 30)
GOLD = (198, 163, 106)
GOLD_SOFT = (232, 217, 190)


def star(cx, cy, r, points=8, inner=0.46, rotate=0.0):
    pts = []
    for i in range(points * 2):
        ang = rotate + i * math.pi / points
        rad = r if i % 2 == 0 else r * inner
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    return pts


def make(size, pad_ratio=0.0, transparent_bg=False):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # background
    if not transparent_bg:
        for y in range(size):
            t = y / max(1, size - 1)
            col = tuple(int(GREEN_TOP[i] + (GREEN_BOTTOM[i] - GREEN_TOP[i]) * t) for i in range(3))
            d.line([(0, y), (size, y)], fill=col + (255,))

    inset = size * pad_ratio
    box = [inset, inset, size - inset, size - inset]
    cx = cy = size / 2

    # inner border
    bw = max(2, int(size * 0.012))
    d.rounded_rectangle(box, radius=size * 0.18, outline=GOLD + (150,), width=bw)

    # eight-pointed star: two squares, one rotated 45 degrees
    r = (size - 2 * inset) * 0.34
    d.polygon(star(cx, cy, r, rotate=math.pi / 8), fill=GOLD + (255,))
    d.polygon(star(cx, cy, r * 0.66, rotate=0.0), fill=GREEN_TOP + (255,))

    # crescent at the centre: a soft disc with a green disc punched out of it
    cr = r * 0.40
    d.ellipse([cx - cr, cy - cr, cx + cr, cy + cr], fill=GOLD_SOFT + (255,))
    off = cr * 0.46
    d.ellipse([cx - cr + off, cy - cr - off * 0.12, cx + cr + off, cy + cr - off * 0.12],
              fill=GREEN_TOP + (255,))
    return img


def main():
    os.makedirs(OUT, exist_ok=True)
    targets = {
        "icon-192.png": (192, 0.0),
        "icon-512.png": (512, 0.0),
        "icon-maskable-512.png": (512, 0.10),   # keeps art inside the mask safe zone
        "apple-touch-icon.png": (180, 0.0),
        "favicon.png": (64, 0.0),
    }
    for name, (size, pad) in targets.items():
        img = make(size, pad)
        img.save(os.path.join(OUT, name))
        print("wrote", name, size)

    # Android launcher icons
    res = os.path.join(os.path.dirname(OUT), "..", "android", "app", "src", "main", "res")
    dens = {"mipmap-mdpi": 48, "mipmap-hdpi": 72, "mipmap-xhdpi": 96,
            "mipmap-xxhdpi": 144, "mipmap-xxxhdpi": 192}
    if os.path.isdir(os.path.dirname(os.path.abspath(res))):
        for folder, size in dens.items():
            d = os.path.join(res, folder)
            os.makedirs(d, exist_ok=True)
            make(size).save(os.path.join(d, "ic_launcher.png"))
            print("wrote android", folder, size)


if __name__ == "__main__":
    main()
