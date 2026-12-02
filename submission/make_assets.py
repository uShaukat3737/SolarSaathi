"""Generates the solar artwork used by build_deck.js into submission/assets/.

Run: python make_assets.py   (needs Pillow, already a project dependency)
"""
import math
import os

from PIL import Image, ImageDraw, ImageFilter

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
os.makedirs(OUT, exist_ok=True)
W, H = 1920, 1080  # 16:9, matches LAYOUT_WIDE (13.33 x 7.5 in)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def sky(stops):
    """Vertical gradient image from [(t, rgb), ...]."""
    img = Image.new("RGB", (W, H))
    px = img.load()
    for y in range(H):
        t = y / (H - 1)
        for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
            if t0 <= t <= t1:
                c = lerp(c0, c1, (t - t0) / (t1 - t0))
                break
        for x in range(W):
            px[x, y] = c
    return img


def glow(img, cx, cy, radius, color, strength):
    """Additive radial glow."""
    layer = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(layer)
    steps = 60
    for i in range(steps, 0, -1):
        r = radius * i / steps
        k = (1 - i / steps) ** 2 * strength
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=tuple(int(c * k) for c in color))
    layer = layer.filter(ImageFilter.GaussianBlur(18))
    return Image.fromarray_add(img, layer) if hasattr(Image, "fromarray_add") else add(img, layer)


def add(a, b):
    from PIL import ImageChops
    return ImageChops.add(a, b)


def sun(img, cx, cy, r, rays=True):
    d = ImageDraw.Draw(img, "RGBA")
    if rays:
        n = 28
        for i in range(n):
            ang = 2 * math.pi * i / n
            r0, r1 = r * 1.28, r * (1.62 if i % 2 == 0 else 1.45)
            w = 0.05
            pts = [
                (cx + r0 * math.cos(ang - w), cy + r0 * math.sin(ang - w)),
                (cx + r1 * math.cos(ang), cy + r1 * math.sin(ang)),
                (cx + r0 * math.cos(ang + w), cy + r0 * math.sin(ang + w)),
            ]
            d.polygon(pts, fill=(255, 196, 70, 150))
    for scale, alpha in ((1.18, 60), (1.08, 90)):
        d.ellipse([cx - r * scale, cy - r * scale, cx + r * scale, cy + r * scale], fill=(255, 190, 60, alpha))
    # disc with vertical gradient
    disc = Image.new("RGBA", (int(2 * r), int(2 * r)), (0, 0, 0, 0))
    dd = ImageDraw.Draw(disc)
    for y in range(int(2 * r)):
        c = lerp((255, 226, 120), (255, 140, 30), y / (2 * r))
        dd.line([(0, y), (2 * r, y)], fill=c + (255,))
    mask = Image.new("L", disc.size, 0)
    ImageDraw.Draw(mask).ellipse([0, 0, 2 * r - 1, 2 * r - 1], fill=255)
    img.paste(disc, (int(cx - r), int(cy - r)), mask)


def panel(img, x, y, w, h, cols, rows, skew, alpha=255):
    """Photovoltaic panel: blue cells, silver busbars, sheen; skewed for perspective."""
    pw, ph = 1200, int(1200 * h / w)
    p = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    d = ImageDraw.Draw(p)
    d.rectangle([0, 0, pw, ph], fill=(205, 214, 226, 255))  # aluminium frame
    gap, fr = 7, 22
    cw = (pw - 2 * fr - gap * (cols - 1)) / cols
    ch = (ph - 2 * fr - gap * (rows - 1)) / rows
    for r in range(rows):
        for c in range(cols):
            x0, y0 = fr + c * (cw + gap), fr + r * (ch + gap)
            for k in range(int(ch)):
                col = lerp((22, 58, 120), (9, 28, 70), k / ch)
                d.line([(x0, y0 + k), (x0 + cw, y0 + k)], fill=col + (255,))
            for b in (1 / 3, 2 / 3):  # busbars
                d.line([(x0 + cw * b, y0), (x0 + cw * b, y0 + ch)], fill=(150, 175, 215, 255), width=2)
            for f in range(1, 9):  # fingers
                yy = y0 + ch * f / 9
                d.line([(x0, yy), (x0 + cw, yy)], fill=(40, 80, 150, 255), width=1)
    sheen = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sheen)
    sd.polygon([(pw * 0.15, 0), (pw * 0.45, 0), (pw * 0.2, ph), (-pw * 0.1, ph)], fill=(255, 200, 110, 38))
    p = Image.alpha_composite(p, sheen)
    # perspective skew (shear in x, scale y)
    p = p.resize((int(w), int(w * p.height / p.width)), Image.LANCZOS)
    if alpha < 255:
        a = p.getchannel("A").point(lambda v: v * alpha // 255)
        p.putalpha(a)
    img.paste(p, (int(x), int(y)), p)


def dark_bg():
    img = sky([(0, (6, 18, 40)), (0.55, (14, 44, 92)), (0.82, (120, 62, 40)), (1.0, (232, 120, 30))])
    img = add(img, glow_layer(1480, 1020, 760, (255, 150, 40), 0.9))
    return img


def glow_layer(cx, cy, radius, color, strength):
    layer = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(layer)
    steps = 70
    for i in range(steps, 0, -1):
        r = radius * i / steps
        k = (1 - i / steps) ** 2 * strength
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=tuple(int(c * k) for c in color))
    return layer.filter(ImageFilter.GaussianBlur(20))


# --- title: sunrise over a panel field -----------------------------------------
img = dark_bg().convert("RGBA")
sun(img, 1480, 760, 150)
horizon = Image.new("RGBA", (W, H), (0, 0, 0, 0))
hd = ImageDraw.Draw(horizon)
hd.rectangle([0, 905, W, H], fill=(7, 16, 34, 255))
img = Image.alpha_composite(img, horizon)
for i, x in enumerate(range(-40, W, 400)):
    panel(img, x, 925, 370, 150, 6, 3, 0, 240)
img.convert("RGB").save(os.path.join(OUT, "title_bg.png"))

# --- closing: night-to-dusk, panel array, smaller sun --------------------------
img = dark_bg().convert("RGBA")
sun(img, 1500, 800, 110)
horizon = Image.new("RGBA", (W, H), (0, 0, 0, 0))
ImageDraw.Draw(horizon).rectangle([0, 930, W, H], fill=(7, 16, 34, 255))
img = Image.alpha_composite(img, horizon)
for x in range(-40, W, 400):
    panel(img, x, 945, 370, 140, 6, 3, 0, 240)
img.convert("RGB").save(os.path.join(OUT, "closing_bg.png"))

# --- content slides: white with a soft sun corner glow top right ----------------
img = Image.new("RGB", (W, H), (255, 255, 255))
from PIL import ImageChops
corner = glow_layer(W - 40, 20, 560, (10, 70, 200), 0.55)
img = ImageChops.subtract(img, corner)
img.save(os.path.join(OUT, "content_bg.png"))

# --- small sun badge (rays + disc) for slide titles and stat cards ---------------
badge = Image.new("RGBA", (400, 400), (0, 0, 0, 0))
sun(badge, 200, 200, 78)
badge.save(os.path.join(OUT, "sun_badge.png"))

# --- panel strip used as a footer motif on content slides --------------------------
strip = Image.new("RGBA", (1920, 150), (0, 0, 0, 0))
panel(strip, 0, 20, 1920, 130, 24, 2, 0.0, 255)
strip = strip.resize((1920, 60), Image.LANCZOS)
strip.save(os.path.join(OUT, "panel_strip.png"))

print("assets written to", OUT)
