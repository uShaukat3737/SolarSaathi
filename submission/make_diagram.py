"""Draws the architecture flow diagram embedded in the Word document.

Run: python make_diagram.py  -> assets/architecture_flow.png  (needs Pillow; Calibri from Windows)
"""
import os

from PIL import Image, ImageDraw, ImageFont

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
os.makedirs(OUT, exist_ok=True)
FONTS = "C:/Windows/Fonts/"
W, H = 2400, 1000
NAVY, AMBER, SUN, INK, MUTED = (11, 31, 58), (245, 165, 36), (214, 106, 10), (31, 41, 55), (91, 102, 118)
SKY, GUARD, EDGE = (232, 241, 251), (255, 241, 214), (157, 183, 216)

S = 2  # supersample for smooth edges
img = Image.new("RGB", (W * S, H * S), "white")
d = ImageDraw.Draw(img)


def font(name, size):
    return ImageFont.truetype(FONTS + name, size * S)


F_HEAD, F_T, F_SUB, F_LABEL = font("calibrib.ttf", 34), font("calibrib.ttf", 31), font("calibri.ttf", 26), font("calibrib.ttf", 24)


def wrap(text, f, width):
    lines, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if d.textlength(trial, font=f) <= width * S:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    return lines + [cur]


def rrect(x, y, w, h, fill, outline, width=3, r=18):
    d.rounded_rectangle([x * S, y * S, (x + w) * S, (y + h) * S], radius=r * S, fill=fill, outline=outline, width=width * S)


def box(x, y, w, h, title, sub, kind="plain"):
    fill, edge, tc, sc = {"plain": ("white", EDGE, NAVY, INK), "guard": (GUARD, AMBER, NAVY, INK), "key": (NAVY, NAVY, AMBER, "white")}[kind]
    rrect(x, y, w, h, fill, edge)
    blocks = [(l, F_T, tc) for l in wrap(title, F_T, w - 30)] + [(l, F_SUB, sc) for l in wrap(sub, F_SUB, w - 30)]
    lh = lambda f: f.size / S * 1.2
    total = sum(lh(f) for _, f, _ in blocks)
    cy = y + (h - total) / 2
    for line, f, c in blocks:
        d.text(((x + w / 2) * S, cy * S), line, font=f, fill=c, anchor="ma")
        cy += lh(f)


def arrow(x1, y1, x2, y2):
    d.line([x1 * S, y1 * S, x2 * S, y2 * S], fill=NAVY, width=5 * S)
    if x1 != x2:  # horizontal, pointing right
        d.polygon([(x2 * S, y2 * S), ((x2 - 22) * S, (y2 - 13) * S), ((x2 - 22) * S, (y2 + 13) * S)], fill=NAVY)
    else:  # vertical, pointing down
        d.polygon([(x2 * S, y2 * S), ((x2 - 13) * S, (y2 - 22) * S), ((x2 + 13) * S, (y2 - 22) * S)], fill=NAVY)


BW, PITCH, X0 = 330, 395, 40
X = lambda c: X0 + c * PITCH

for c, label in enumerate(["1  Input", "2  Gate", "3  Analyse", "4  Case facts", "5  Write", "6  Check and deliver"]):
    d.text(((X(c) + BW / 2) * S, 12 * S), label, font=F_HEAD, fill=SUN, anchor="ma")

lane_w = 2 * PITCH + BW + 40
for label, y in (("PHOTO TRACK", 85), ("OUTPUT TRACK", 385)):
    rrect(X0 - 20, y, lane_w, 270, SKY, SKY, r=22)
    d.text(((X0 + 5) * S, (y + 14) * S), label, font=F_LABEL, fill=MUTED)

PY, OY, BH = 160, 460, 170
box(X(0), PY, BW, BH, "Phone photo", "one close-up panel")
box(X(1), PY, BW, BH, "Photo gates", "size, blur, noise, panel check", "guard")
box(X(2), PY, BW, BH, "Classifier + YOLO", "label, boxes, Grad-CAM, VLM check")
box(X(0), OY, BW, BH, "Inverter CSV", "+ NASA POWER weather")
box(X(1), OY, BW, BH, "CSV parser", "clear errors, size cap", "guard")
box(X(2), OY, BW, BH, "Output gap + PKR loss", "NOCT model, rules, tariff")
box(X(3), 200, BW, 440, "Case facts", "photo label, output pattern, PKR loss, urgency. Every figure is computed by code.", "key")
box(X(4), 200, BW, 170, "Vector RAG", "5 cited passages")
box(X(4), 460, BW, 170, "Hosted LLM", "narrative only")
box(X(5), 460, BW, 170, "Validator", "numbers, IDs, urgency, safety", "guard")
box(X(5), 720, BW, 150, "Report + PDF", "English / Urdu, or local fallback")

g = 8
for c in (0, 1):
    arrow(X(c) + BW + g, PY + BH / 2, X(c + 1) - g, PY + BH / 2)
    arrow(X(c) + BW + g, OY + BH / 2, X(c + 1) - g, OY + BH / 2)
arrow(X(2) + BW + g, PY + BH / 2, X(3) - g, PY + BH / 2)
arrow(X(2) + BW + g, OY + BH / 2, X(3) - g, OY + BH / 2)
arrow(X(3) + BW + g, 285, X(4) - g, 285)
arrow(X(3) + BW + g, 545, X(4) - g, 545)
arrow(X(4) + BW / 2, 370 + g, X(4) + BW / 2, 460 - g)
arrow(X(4) + BW + g, 545, X(5) - g, 545)
arrow(X(5) + BW / 2, 630 + g, X(5) + BW / 2, 720 - g)

# Legend
rrect(X0, 740, 46, 46, GUARD, AMBER, width=3, r=8)
d.text(((X0 + 64) * S, 763 * S), "Guardrail: rejects or abstains", font=F_SUB, fill=INK, anchor="lm")
rrect(X0 + 620, 740, 46, 46, NAVY, NAVY, r=8)
d.text(((X0 + 684) * S, 763 * S), "Single source of every number", font=F_SUB, fill=INK, anchor="lm")

# Fallback note
rrect(X0 - 20, 915, W - 2 * X0 + 40, 70, GUARD, AMBER, width=3, r=20)
note = "The photo and output tracks run independently. If the validator rejects the LLM text, or no API key is set, a deterministic local report with the same figures is shown."
for i, line in enumerate(wrap(note, F_SUB, W - 2 * X0 - 40)):
    d.text(((X0 + 10) * S, (933 + i * 36) * S), line, font=F_SUB, fill=NAVY)

img = img.resize((W, H), Image.LANCZOS)
img.save(os.path.join(OUT, "architecture_flow.png"))
print("wrote", os.path.join(OUT, "architecture_flow.png"))
