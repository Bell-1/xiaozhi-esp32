#!/usr/bin/env python3
"""Generate colourful cartoon emotion GIFs for the 240x240 XiaoZhi display.

Each GIF is a full-screen scene: a soft dark gradient with a cute round
character. Expressions start and end on a neutral face (cross-faded), so
switching between emotions is seamless.

Usage:
    pip install pillow
    python scripts/emoji/generate_cartoon_emojis.py            # all
    python scripts/emoji/generate_cartoon_emojis.py happy sad  # subset
    python scripts/emoji/generate_cartoon_emojis.py --preview  # contact sheet
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

from PIL import Image, ImageDraw

SIZE = 240
SS = 2                      # supersampling factor
CANVAS = SIZE * SS
FRAME_MS = 80
FRAMES = 24

ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = ROOT / "main" / "emoji" / "cartoon"

# ---------------------------------------------------------------- palette
BG_TOP = (22, 26, 38)
BG_BOT = (34, 41, 60)
BODY = (255, 205, 110)
BODY_HI = (255, 238, 190)
BODY_EDGE = (219, 156, 60)
CHEEK = (255, 120, 140)
EYE_WHITE = (255, 255, 255)
EYE_DARK = (38, 42, 58)
MOUTH = (112, 58, 44)
TONGUE = (255, 128, 150)
ACCENT = (120, 220, 255)
TEAR = (120, 200, 255)
HEART = (255, 90, 120)
GOLD = (255, 215, 90)
SHADOW = (15, 18, 28)

LEFT_EYE = (94.0, 130.0)
RIGHT_EYE = (146.0, 130.0)
EYE_RX = 17.0
EYE_RY = 21.0
MOUTH_POS = (120.0, 168.0)


# ---------------------------------------------------------------- helpers
def s(v: float) -> int:
    return int(round(v * SS))


def clamp01(v: float) -> float:
    return max(0.0, min(1.0, v))


def smooth(v: float) -> float:
    v = clamp01(v)
    return v * v * (3.0 - 2.0 * v)


def blend(a, b, t: float):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def envelope(t: float) -> float:
    """0 at the loop ends, 1 while the expression is held."""
    if t < 0.08 or t > 0.94:
        return 0.0
    if t < 0.22:
        return smooth((t - 0.08) / 0.14)
    if t < 0.78:
        return 1.0
    return smooth((0.94 - t) / 0.16)


def blink(t: float) -> float:
    """One quick blink per loop for open-eye expressions."""
    if 0.46 <= t <= 0.54:
        u = (t - 0.46) / 0.08
        return 0.08 + 0.92 * abs(2.0 * u - 1.0)
    return 1.0


def heart(d: ImageDraw.ImageDraw, cx: float, cy: float, size: float, color) -> None:
    r = size * 0.5
    d.ellipse([s(cx - r), s(cy - r), s(cx), s(cy)], fill=color)
    d.ellipse([s(cx), s(cy - r), s(cx + r), s(cy)], fill=color)
    d.polygon(
        [(s(cx - r), s(cy - r * 0.15)), (s(cx + r), s(cy - r * 0.15)), (s(cx), s(cy + r * 1.15))],
        fill=color,
    )


def star(d: ImageDraw.ImageDraw, cx: float, cy: float, size: float, color) -> None:
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        rad = size if i % 2 == 0 else size * 0.42
        pts.append((s(cx + math.cos(ang) * rad), s(cy + math.sin(ang) * rad)))
    d.polygon(pts, fill=color)


def sparkle(d: ImageDraw.ImageDraw, cx: float, cy: float, size: float, color) -> None:
    w = size * 0.32
    d.polygon(
        [
            (s(cx), s(cy - size)),
            (s(cx + w), s(cy - w)),
            (s(cx + size), s(cy)),
            (s(cx + w), s(cy + w)),
            (s(cx), s(cy + size)),
            (s(cx - w), s(cy + w)),
            (s(cx - size), s(cy)),
            (s(cx - w), s(cy - w)),
        ],
        fill=color,
    )


def teardrop(d: ImageDraw.ImageDraw, cx: float, cy: float, size: float, color) -> None:
    d.ellipse([s(cx - size), s(cy - size * 0.7), s(cx + size), s(cy + size)], fill=color)
    d.polygon(
        [(s(cx - size * 0.55), s(cy)), (s(cx + size * 0.55), s(cy)), (s(cx), s(cy - size * 1.9))],
        fill=color,
    )


def zletter(d: ImageDraw.ImageDraw, x: float, y: float, size: float, color) -> None:
    w = size
    lw = max(2, s(4))
    d.line([(s(x), s(y)), (s(x + w), s(y))], fill=color, width=lw)
    d.line([(s(x + w), s(y)), (s(x), s(y + w))], fill=color, width=lw)
    d.line([(s(x), s(y + w)), (s(x + w), s(y + w))], fill=color, width=lw)


# ---------------------------------------------------------------- background
def make_bg(t: float) -> Image.Image:
    img = Image.new("RGB", (CANVAS, CANVAS))
    d = ImageDraw.Draw(img)
    for y in range(CANVAS):
        f = y / (CANVAS - 1)
        d.line([(0, y), (CANVAS, y)], fill=blend(BG_TOP, BG_BOT, f))

    stars = [
        (32, 46, 2.2, 0.0),
        (198, 38, 1.8, 0.4),
        (58, 198, 1.6, 0.7),
        (188, 168, 2.4, 0.2),
        (22, 122, 1.4, 0.9),
        (220, 112, 1.6, 0.5),
        (120, 20, 1.4, 0.3),
        (84, 28, 1.1, 0.8),
        (158, 210, 1.3, 0.6),
    ]
    for x, y, r, phase in stars:
        tw = 0.6 + 0.4 * abs(math.sin(2 * math.pi * (t + phase)))
        rr = r * tw
        col = blend(BG_BOT, (120, 140, 180), 0.55 * tw)
        d.ellipse([s(x - rr), s(y - rr), s(x + rr), s(y + rr)], fill=col)
    return img


# ---------------------------------------------------------------- eyes
def eye_open(d, cx, cy, rx, ry, openness=1.0, look=(0.0, 0.0), pupil_scale=0.55):
    ry2 = ry * openness
    if ry2 < 3.0:
        d.line([(s(cx - rx), s(cy)), (s(cx + rx), s(cy))], fill=EYE_DARK, width=s(5))
        return
    d.ellipse([s(cx - rx), s(cy - ry2), s(cx + rx), s(cy + ry2)], fill=EYE_WHITE)
    pr = rx * pupil_scale
    px, py = cx + look[0], cy + look[1]
    d.ellipse([s(px - pr), s(py - pr), s(px + pr), s(py + pr)], fill=EYE_DARK)
    hr = pr * 0.45
    hx, hy = px - pr * 0.35, py - pr * 0.35
    d.ellipse([s(hx - hr), s(hy - hr), s(hx + hr), s(hy + hr)], fill=(255, 255, 255))


def eye_arc(d, cx, cy, rx, ry, up=True):
    start, end = (200, 340) if up else (20, 160)
    d.arc([s(cx - rx), s(cy - ry), s(cx + rx), s(cy + ry)], start, end,
          fill=EYE_DARK, width=s(6))


def eye_half(d, cx, cy, rx, ry):
    d.chord([s(cx - rx), s(cy - ry), s(cx + rx), s(cy + ry)], 0, 180, fill=EYE_WHITE)
    d.line([(s(cx - rx), s(cy)), (s(cx + rx), s(cy))], fill=EYE_DARK, width=s(5))
    pr = rx * 0.42
    py = cy + ry * 0.38
    d.ellipse([s(cx - pr), s(py - pr), s(cx + pr), s(py + pr)], fill=EYE_DARK)


def eye_lidded(d, cx, cy, rx, ry, sad=False):
    """Open eye with an angled lid, used for angry/sad brows."""
    eye_open(d, cx, cy, rx, ry)
    inner = 1.0 if cx > 120 else -1.0
    slope = 0.85 * (1 if sad else -1)
    if sad:
        y_outer = cy - ry * 0.15
        y_inner = cy - ry - 2
    else:
        y_outer = cy - ry - 2
        y_inner = cy - ry * 0.15
    x_outer = cx - inner * (rx + 2)
    x_inner = cx + inner * (rx + 2)
    d.polygon(
        [
            (s(x_outer), s(cy - ry - 4)),
            (s(x_inner), s(cy - ry - 4)),
            (s(x_inner), s(y_inner)),
            (s(x_outer), s(y_outer)),
        ],
        fill=BODY,
    )


def eye_spiral(d, cx, cy, rx, ry):
    for i, r in enumerate((0.95, 0.62, 0.32)):
        d.arc([s(cx - rx * r), s(cy - ry * r), s(cx + rx * r), s(cy + ry * r)],
              20 + i * 40, 300 + i * 40, fill=EYE_DARK, width=s(4))


def draw_eyes(d, style: str, open_amt: float):
    left_open = open_amt
    right_open = open_amt
    lx, ly = LEFT_EYE
    rx_, ry_ = RIGHT_EYE
    if style == "open":
        eye_open(d, lx, ly, EYE_RX, EYE_RY, left_open)
        eye_open(d, rx_, ry_, EYE_RX, EYE_RY, right_open)
    elif style == "happy":
        eye_arc(d, lx, ly, EYE_RX, EYE_RY, up=True)
        eye_arc(d, rx_, ry_, EYE_RX, EYE_RY, up=True)
    elif style == "closed":
        eye_arc(d, lx, ly, EYE_RX, EYE_RY, up=False)
        eye_arc(d, rx_, ry_, EYE_RX, EYE_RY, up=False)
    elif style == "half":
        eye_half(d, lx, ly, EYE_RX, EYE_RY)
        eye_half(d, rx_, ry_, EYE_RX, EYE_RY)
    elif style == "angry":
        eye_lidded(d, lx, ly, EYE_RX, EYE_RY, sad=False)
        eye_lidded(d, rx_, ry_, EYE_RX, EYE_RY, sad=False)
    elif style == "sad":
        eye_lidded(d, lx, ly, EYE_RX, EYE_RY, sad=True)
        eye_lidded(d, rx_, ry_, EYE_RX, EYE_RY, sad=True)
    elif style == "wide":
        eye_open(d, lx, ly, EYE_RX * 1.1, EYE_RY * 1.1, left_open, pupil_scale=0.45)
        eye_open(d, rx_, ry_, EYE_RX * 1.1, EYE_RY * 1.1, right_open, pupil_scale=0.45)
    elif style == "look_up":
        eye_open(d, lx, ly, EYE_RX, EYE_RY, left_open, look=(4, -7), pupil_scale=0.5)
        eye_open(d, rx_, ry_, EYE_RX, EYE_RY, right_open, look=(4, -7), pupil_scale=0.5)
    elif style == "wink":
        eye_open(d, lx, ly, EYE_RX, EYE_RY, left_open)
        eye_arc(d, rx_, ry_, EYE_RX, EYE_RY, up=True)
    elif style == "heart":
        heart(d, lx, ly, EYE_RX * 1.25, HEART)
        heart(d, rx_, ry_, EYE_RX * 1.25, HEART)
    elif style == "spiral":
        eye_spiral(d, lx, ly, EYE_RX, EYE_RY)
        eye_spiral(d, rx_, ry_, EYE_RX, EYE_RY)
    else:
        eye_open(d, lx, ly, EYE_RX, EYE_RY, left_open)
        eye_open(d, rx_, ry_, EYE_RX, EYE_RY, right_open)


# ---------------------------------------------------------------- mouth
def draw_mouth(d, style: str, scale: float = 1.0):
    cx, cy = MOUTH_POS
    w = 17.0 * scale
    h = 10.0 * scale
    lw = max(3, s(5))
    if style == "smile":
        d.arc([s(cx - w), s(cy - h), s(cx + w), s(cy + h)], 20, 160, fill=MOUTH, width=lw)
    elif style == "small":
        d.arc([s(cx - w * 0.6), s(cy - h * 0.6), s(cx + w * 0.6), s(cy + h * 0.6)],
              20, 160, fill=MOUTH, width=lw)
    elif style == "open_smile":
        d.pieslice([s(cx - w), s(cy - h), s(cx + w), s(cy + h * 1.6)], 0, 180, fill=MOUTH)
        d.ellipse([s(cx - w * 0.45), s(cy + h * 0.55), s(cx + w * 0.45), s(cy + h * 1.25)],
                  fill=TONGUE)
    elif style == "cry":
        d.pieslice([s(cx - w), s(cy - h * 1.2), s(cx + w), s(cy + h)], 180, 360, fill=MOUTH)
    elif style == "frown":
        d.arc([s(cx - w), s(cy - h), s(cx + w), s(cy + h)], 200, 340, fill=MOUTH, width=lw)
    elif style == "o":
        d.ellipse([s(cx - w * 0.5), s(cy - h * 0.8), s(cx + w * 0.5), s(cy + h * 0.9)],
                  fill=MOUTH)
    elif style == "grin":
        d.rounded_rectangle([s(cx - w), s(cy - h * 0.7), s(cx + w), s(cy + h * 0.9)],
                            radius=s(4), fill=MOUTH)
        d.rectangle([s(cx - w * 0.75), s(cy - h * 0.7), s(cx + w * 0.75), s(cy - h * 0.7 + 5)],
                    fill=(255, 255, 255))
    elif style == "tongue":
        d.pieslice([s(cx - w), s(cy - h), s(cx + w), s(cy + h * 1.6)], 0, 180, fill=MOUTH)
        d.ellipse([s(cx - w * 0.5), s(cy + h * 0.8), s(cx + w * 0.5), s(cy + h * 1.7)],
                  fill=TONGUE)
    elif style == "wavy":
        pts = []
        for i in range(9):
            x = cx - w + i * (2 * w / 8)
            y = cy + math.sin(i / 8 * math.pi * 2) * h * 0.45
            pts.append((s(x), s(y)))
        d.line(pts, fill=MOUTH, width=lw, joint="curve")
    elif style == "kiss":
        d.arc([s(cx - w * 0.7), s(cy - h * 0.5), s(cx), s(cy + h * 0.5)], 200, 340,
              fill=MOUTH, width=lw)
        d.arc([s(cx), s(cy - h * 0.5), s(cx + w * 0.7), s(cy + h * 0.5)], 200, 340,
              fill=MOUTH, width=lw)
    elif style == "smirk":
        d.line([(s(cx - w), s(cy)), (s(cx + w * 0.2), s(cy + h * 0.35)), (s(cx + w), s(cy - h * 0.2))],
               fill=MOUTH, width=lw, joint="curve")
    elif style == "flat":
        d.line([(s(cx - w * 0.7), s(cy)), (s(cx + w * 0.7), s(cy))], fill=MOUTH, width=lw)


# ---------------------------------------------------------------- character
EXPRESSIONS = {
    "neutral": dict(eyes="open", mouth="smile", blush=0.5, bob=3.0),
    "happy": dict(eyes="happy", mouth="open_smile", blush=0.9, bob=5.0, sparkle=True),
    "laughing": dict(eyes="happy", mouth="open_smile", blush=1.0, bob=7.0,
                     mouth_scale=1.2, laugh=True),
    "funny": dict(eyes="wink", mouth="tongue", blush=0.8, bob=5.0),
    "sad": dict(eyes="sad", mouth="frown", blush=0.25, bob=2.0, tears=True),
    "angry": dict(eyes="angry", mouth="frown", blush=0.6, bob=3.0, steam=True),
    "crying": dict(eyes="closed", mouth="cry", blush=0.3, bob=2.0, tears=True,
                   tears_big=True),
    "loving": dict(eyes="heart", mouth="smile", blush=0.9, bob=4.0, hearts=True),
    "embarrassed": dict(eyes="closed", mouth="small", blush=1.0, bob=2.0, sweat=True),
    "surprised": dict(eyes="wide", mouth="o", blush=0.4, bob=4.0),
    "shocked": dict(eyes="wide", mouth="o", blush=0.3, bob=3.0, shake=True, big_o=True),
    "thinking": dict(eyes="look_up", mouth="flat", blush=0.4, bob=3.0, question=True),
    "winking": dict(eyes="wink", mouth="grin", blush=0.7, bob=4.0, sparkle=True),
    "cool": dict(eyes="half", mouth="smirk", blush=0.4, bob=3.0, sunglasses=True),
    "relaxed": dict(eyes="closed", mouth="smile", blush=0.5, bob=2.0),
    "delicious": dict(eyes="happy", mouth="tongue", blush=0.8, bob=4.0, sparkle=True),
    "kissy": dict(eyes="closed", mouth="kiss", blush=0.9, bob=3.0, hearts_small=True),
    "confident": dict(eyes="half", mouth="smirk", blush=0.5, bob=3.0, sparkle=True),
    "sleepy": dict(eyes="closed", mouth="small", blush=0.4, bob=2.0, zzz=True),
    "silly": dict(eyes="wink", mouth="tongue", blush=0.9, bob=6.0),
    "confused": dict(eyes="spiral", mouth="wavy", blush=0.4, bob=2.0, question=True),
}


def make_char(spec: dict, t: float, intensity: float = 1.0) -> Image.Image:
    img = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    bob = math.sin(2 * math.pi * t) * spec.get("bob", 3.0)
    dx = 0.0
    if spec.get("shake"):
        dx = math.sin(2 * math.pi * 8 * t) * 3.0 * intensity

    def P(x, y):
        return (s(x + dx), s(y + bob))

    def B(x0, y0, x1, y1):
        return [s(x0 + dx), s(y0 + bob), s(x1 + dx), s(y1 + bob)]

    # antenna (behind the body)
    d.line([P(120, 64), P(120, 44)], fill=BODY_EDGE, width=s(5))
    d.ellipse(B(112, 30, 128, 46), fill=ACCENT)
    d.ellipse(B(116, 34, 122, 40), fill=(235, 255, 255))

    # arms and feet (behind the body)
    d.ellipse(B(40, 146, 62, 178), fill=BODY_EDGE)
    d.ellipse(B(178, 146, 200, 178), fill=BODY_EDGE)
    d.ellipse(B(86, 204, 112, 222), fill=BODY_EDGE)
    d.ellipse(B(128, 204, 154, 222), fill=BODY_EDGE)

    # body
    d.ellipse(B(50, 58, 190, 216), fill=BODY_EDGE)
    d.ellipse(B(54, 62, 186, 212), fill=BODY)
    d.ellipse(B(74, 76, 112, 106), fill=BODY_HI)

    # cheeks
    cheek_amt = spec.get("blush", 0.5)
    cr = 10.0 + 5.0 * cheek_amt
    cheek_col = blend(BODY, CHEEK, 0.35 + 0.45 * cheek_amt)
    d.ellipse(B(70 - cr, 158 - cr * 0.75, 70 + cr, 158 + cr * 0.75), fill=cheek_col)
    d.ellipse(B(170 - cr, 158 - cr * 0.75, 170 + cr, 158 + cr * 0.75), fill=cheek_col)

    if spec.get("sunglasses"):
        d.rounded_rectangle(B(66, 112, 174, 150), radius=s(14), fill=EYE_DARK)
        d.line([P(118, 130), P(122, 130)], fill=BODY_EDGE, width=s(6))
        d.rectangle(B(74, 118, 100, 124), fill=(90, 110, 150))
        d.rectangle(B(140, 118, 166, 124), fill=(90, 110, 150))
    else:
        open_amt = blink(t) if spec.get("eyes") in ("open", "wide", "look_up", "wink") else 1.0
        draw_eyes(d, spec.get("eyes", "open"), open_amt)

    draw_mouth(d, spec.get("mouth", "smile"), spec.get("mouth_scale", 1.0))

    # -------------------------------------------------- extras
    if spec.get("tears"):
        big = spec.get("tears_big", False)
        for i, cx in enumerate((88, 152)):
            phase = (t * 1.6 + i * 0.5) % 1.0
            y = 152 + phase * 52
            teardrop(d, cx, y, 5.5 if big else 4.0, TEAR)

    if spec.get("hearts"):
        for i in range(3):
            phase = (t + i / 3.0) % 1.0
            x = 42 + i * 72
            y = 66 - phase * 46
            heart(d, x, y, 15 - 5 * phase, HEART)

    if spec.get("hearts_small"):
        for i in range(2):
            phase = (t + i * 0.5) % 1.0
            x = 50 if i == 0 else 192
            y = 70 - phase * 40
            heart(d, x, y, 10 - 3 * phase, HEART)

    if spec.get("sparkle"):
        for i, (x, y, ph) in enumerate(((44, 70, 0.0), (196, 86, 0.35), (58, 190, 0.7))):
            tw = 0.55 + 0.45 * abs(math.sin(2 * math.pi * (t + ph)))
            sparkle(d, x, y, 12 * tw, GOLD)

    if spec.get("zzz"):
        for i in range(3):
            phase = (t * 1.1 + i / 3.0) % 1.0
            size = 16 - 6 * phase
            zletter(d, 174 + i * 9, 78 - phase * 34, size,
                    blend(BG_BOT, (210, 225, 255), 0.85))

    if spec.get("sweat"):
        teardrop(d, 180, 96, 7.0, TEAR)

    if spec.get("steam"):
        for i, (x, ph) in enumerate(((58, 0.0), (182, 0.5))):
            phase = (t + ph) % 1.0
            y = 70 - phase * 18
            col = blend(BODY, (255, 120, 90), 0.7)
            d.arc([s(x - 10), s(y - 12), s(x + 10), s(y + 12)], 250, 360, fill=col, width=s(4))
            d.arc([s(x - 4), s(y - 8), s(x + 12), s(y + 12)], 180, 300, fill=col, width=s(4))

    if spec.get("laugh"):
        for i, x in enumerate((48, 192)):
            phase = (t * 2 + i * 0.5) % 1.0
            y = 60 - phase * 14
            col = blend(BG_BOT, (255, 220, 140), 0.8)
            d.arc([s(x - 8), s(y - 8), s(x), s(y)], 120, 300, fill=col, width=s(4))
            d.arc([s(x + 2), s(y - 8), s(x + 10), s(y)], 240, 420, fill=col, width=s(4))

    if spec.get("question"):
        x, y = 184, 74
        col = blend(BG_BOT, (255, 225, 150), 0.9)
        d.arc([s(x - 9), s(y - 10), s(x + 9), s(y + 8)], 150, 340, fill=col, width=s(4))
        d.line([(s(x + 6), s(y - 1)), (s(x), s(y + 8))], fill=col, width=s(4))
        d.ellipse([s(x - 2), s(y + 12), s(x + 2), s(y + 16)], fill=col)

    if spec.get("big_o"):
        cx, cy = MOUTH_POS
        d.ellipse([s(cx - 12), s(cy - 16), s(cx + 12), s(cy + 16)], fill=MOUTH)

    return img


# ---------------------------------------------------------------- assembly
def render_frame(key: str, t: float) -> Image.Image:
    spec = EXPRESSIONS[key]
    bg = make_bg(t)
    neutral = make_char(EXPRESSIONS["neutral"], t, 1.0)
    if key == "neutral":
        char = neutral
    else:
        expr = make_char(spec, t, 1.0)
        char = Image.blend(neutral, expr, envelope(t))
    frame = bg.copy()
    frame.paste(char, (0, 0), char)
    return frame.resize((SIZE, SIZE), Image.LANCZOS)


def save_gif(key: str, out_path: Path) -> int:
    frames_rgb = [render_frame(key, i / FRAMES) for i in range(FRAMES)]
    base = frames_rgb[0].quantize(colors=64, method=Image.Quantize.MEDIANCUT)
    frames = [f.quantize(palette=base, dither=Image.Dither.NONE) for f in frames_rgb]
    frames[0].save(
        out_path,
        save_all=True,
        append_images=frames[1:],
        duration=FRAME_MS,
        loop=0,
        optimize=True,
        disposal=1,
    )
    return out_path.stat().st_size


def build_preview(keys, out_path: Path) -> None:
    cols = 6
    cell = SIZE
    rows = (len(keys) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cell, rows * cell), (10, 12, 18))
    for i, key in enumerate(keys):
        # hold phase where the expression is fully visible
        img = render_frame(key, 0.45)
        sheet.paste(img, ((i % cols) * cell, (i // cols) * cell))
    sheet.save(out_path)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("names", nargs="*", help="subset of expression names")
    parser.add_argument("--preview", action="store_true", help="write a contact sheet")
    args = parser.parse_args()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    keys = args.names or list(EXPRESSIONS.keys())
    unknown = [k for k in keys if k not in EXPRESSIONS]
    if unknown:
        raise SystemExit(f"Unknown expressions: {', '.join(unknown)}")

    total = 0
    for key in keys:
        path = OUTPUT_DIR / f"{key}.gif"
        size = save_gif(key, path)
        total += size
        print(f"{key:12s} {size / 1024:7.1f} KiB")
    print(f"total      {total / 1024:7.1f} KiB  -> {OUTPUT_DIR}")

    if args.preview:
        prev = Path("/tmp/cartoon_emoji_preview.png")
        build_preview(keys, prev)
        print(f"preview -> {prev}")


if __name__ == "__main__":
    main()
