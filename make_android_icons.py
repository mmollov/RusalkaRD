"""Regenerates assets/android from the shapes in assets/icon.svg. Usage: make_android_icons.py"""
import math
from pathlib import Path
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent / "assets" / "android"
BIG = 1024  # drawn large, then scaled down


def mark(units):
    """The white R and wave, transparent around; `units` of the 64-unit icon fill the canvas."""
    k, off = BIG / units, (units - 64) / 2
    at = lambda x, y: ((x + off) * k, (y + off) * k)
    arc = lambda cx, cy, r, a, b: [
        at(cx + r * math.cos(math.radians(a + (b - a) * i / 60)), cy + r * math.sin(math.radians(a + (b - a) * i / 60)))
        for i in range(61)
    ]
    alpha = Image.new("L", (BIG, BIG), 0)
    d = ImageDraw.Draw(alpha)

    def curve(p0, p1, p2, p3):
        for i in range(401):
            t = i / 400
            x, y = (
                (1 - t) ** 3 * p0[n] + 3 * (1 - t) ** 2 * t * p1[n] + 3 * (1 - t) * t * t * p2[n] + t ** 3 * p3[n]
                for n in (0, 1)
            )
            x, y = at(x, y)
            r = 1.25 * k
            d.ellipse((x - r, y - r, x + r, y + r), fill=191)

    curve((8, 50), (18, 44), (30, 44), (40, 48))
    curve((40, 48), (50, 52), (56, 50), (58, 47))
    d.polygon(
        [at(20, 46), at(20, 18)] + arc(33, 26.5, 8.5, -90, 80)
        + [at(44, 46), at(36.5, 46), at(27.9, 35.4), at(26.5, 35.4), at(26.5, 46)],
        fill=255,
    )
    d.polygon([at(26.5, 30)] + arc(32.8, 27, 3, 90, -90) + [at(26.5, 24)], fill=0)
    image = Image.new("RGBA", (BIG, BIG), (255, 255, 255, 0))
    image.putalpha(alpha)
    return image


def gradient():
    small = Image.new("RGBA", (256, 256))
    a, b = (0x15, 0x59, 0xD6), (0x35, 0xC4, 0xFF)
    small.putdata([
        tuple(round(a[n] + (b[n] - a[n]) * (x + y) / 510) for n in range(3)) + (255,)
        for y in range(256) for x in range(256)
    ])
    return small.resize((BIG, BIG), Image.BICUBIC)


def launcher(radius):
    mask = Image.new("L", (BIG, BIG), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, BIG - 1, BIG - 1), radius, fill=255)
    out = Image.new("RGBA", (BIG, BIG), (0, 0, 0, 0))
    out.paste(gradient(), (0, 0), mask)
    out.alpha_composite(mark(64 if radius < BIG // 2 else 72))
    return out


images = {
    "ic_launcher": (launcher(BIG // 4), 48),
    "ic_launcher_round": (launcher(BIG // 2), 48),
    "ic_launcher_foreground": (mark(64 * 108 / 60), 108),
    "ic_stat_logo": (mark(56), 24),
}
for density, scale in [("mdpi", 1), ("hdpi", 1.5), ("xhdpi", 2), ("xxhdpi", 3), ("xxxhdpi", 4)]:
    folder = OUT / f"mipmap-{density}"
    folder.mkdir(parents=True, exist_ok=True)
    for name, (image, dp) in images.items():
        size = round(dp * scale)
        image.resize((size, size), Image.LANCZOS).save(folder / f"{name}.png")

(OUT / "values").mkdir(exist_ok=True)
(OUT / "values" / "ic_launcher_background.xml").write_text(
    '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n'
    '    <color name="ic_launcher_background">#2487E8</color>\n</resources>\n', encoding="utf-8", newline="\n")
