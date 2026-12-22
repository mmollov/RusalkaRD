"""Regenerates assets/ from the brand icon and logo. Usage: make_icons.py <icon-512.png> <logo.png>"""
import sys
from PIL import Image

icon = Image.open(sys.argv[1]).convert("RGBA")
logo = Image.open(sys.argv[2]).convert("RGBA")
sizes = [16, 20, 24, 32, 40, 48, 64, 128, 256]
imgs = [icon.resize((s, s), Image.LANCZOS) for s in sizes]
imgs[-1].save("assets/icon.ico", sizes=[(s, s) for s in sizes], append_images=imgs[:-1])
imgs[-1].save("assets/icon.png")
logo.save("assets/logo_light.png")

# On a dark theme the navy lettering would vanish, so it becomes white.
dark = logo.copy()
px = dark.load()
for y in range(dark.height):
    for x in range(dark.width):
        r, g, b, a = px[x, y]
        if a and r < 70 and g < 60 and b < 175:
            px[x, y] = (255, 255, 255, a)
dark.save("assets/logo_dark.png")
print(logo.size, logo.getpixel((0, 0)))
