#!/usr/bin/env python3
"""Generate NOMI-style in-car assistant emotion GIFs for the 240x240 screen.

Minimal look inspired by the reference sheet: a black screen with two white
capsule eyes, plus small coloured props (rain, battery, route, hearts, ...)
for specific states.

All standard XiaoZhi emotion names are covered, plus automotive ones:
navigating, charging, arrived, low_battery, warning, cancel, listening,
speaking, wake.

Usage:
    pip install pillow
    python scripts/emoji/generate_car_assistant_emojis.py
    python scripts/emoji/generate_car_assistant_emojis.py happy sleepy
    python scripts/emoji/generate_car_assistant_emojis.py --preview
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

from PIL import Image, ImageDraw

from generate_cartoon_emojis import (
    CANVAS,
    FRAME_MS,
    FRAMES,
    SIZE,
    SS,
    blend,
    heart,
    s,
    smooth,
    sparkle,
    teardrop,
    zletter,
)

# Smoother, higher-frame-rate animations than the cartoon set.
FRAMES = 48
FRAME_MS = 33

ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = ROOT / "main" / "emoji" / "car"

# ---------------------------------------------------------------- palette
BLACK = (0, 0, 0)
WHITE = (242, 244, 247)
DIM = (108, 112, 120)
BLUE = (76, 201, 240)
GREEN = (74, 222, 128)
YELLOW = (247, 209, 84)
RED = (255, 90, 95)
PINK = (255, 143, 177)
ORANGE = (255, 169, 77)

LEFT = (86.0, 110.0)
RIGHT = (154.0, 110.0)
EYE_W = 50.0
EYE_H = 62.0
SIDE_W = 40.0
SIDE_H = 52.0
MOUTH = (120.0, 168.0)


# ---------------------------------------------------------------- helpers
def capsule(d, cx, cy, w, h, color=WHITE):
    h = max(h, w * 0.25)
    d.rounded_rectangle(
        [s(cx - w / 2), s(cy - h / 2), s(cx + w / 2), s(cy + h / 2)],
        radius=s(min(w, h) / 2), fill=color,
    )


def arc_round(d, cx, cy, rx, ry, start, end, width, color=WHITE):
    d.arc([s(cx - rx), s(cy - ry), s(cx + rx), s(cy + ry)], start, end,
          fill=color, width=s(width))
    for ang in (start, end):
        a = math.radians(ang)
        x, y = cx + math.cos(a) * rx, cy + math.sin(a) * ry
        r = width / 2
        d.ellipse([s(x - r), s(y - r), s(x + r), s(y + r)], fill=color)


def round_line(d, p0, p1, width, color=WHITE):
    d.line([(s(p0[0]), s(p0[1])), (s(p1[0]), s(p1[1]))], fill=color, width=s(width))
    for x, y in (p0, p1):
        r = width / 2
        d.ellipse([s(x - r), s(y - r), s(x + r), s(y + r)], fill=color)


def base_bg(bg=BLACK):
    img = Image.new("RGB", (CANVAS, CANVAS), bg)
    return img


def blink(t: float) -> float:
    """One blink per loop with a small anticipation widen before it closes."""
    start, dur = 0.44, 0.14
    if start - 0.05 <= t < start:
        u = (t - (start - 0.05)) / 0.05
        return 1.0 + 0.07 * math.sin(math.pi * u)
    if start <= t <= start + dur:
        u = (t - start) / dur
        if u < 0.45:
            return 1.0 - 0.94 * smooth(u / 0.45)
        if u < 0.62:
            return 0.06
        return 0.06 + 0.94 * smooth((u - 0.62) / 0.38)
    return 1.0


def face_motion(spec: dict, t: float):
    """Secondary motion: bounce, squash/stretch, sway, tremble, breathing."""
    dx = dy = 0.0
    sy = 1.0

    bounce = spec.get("bounce", 0.0)
    if bounce:
        b = abs(math.sin(2 * math.pi * t))
        dy -= bounce * b
        # Stretch while airborne, squash on the contact frame.
        sy = 1.0 + 0.07 * b - 0.03 * (1.0 - b)

    tremble = spec.get("tremble", 0.0)
    if tremble:
        dx += tremble * math.sin(2 * math.pi * 13 * t)

    sway = spec.get("sway", 0.0)
    if sway:
        dx += sway * math.sin(2 * math.pi * t)

    breathe = spec.get("breathe", 0.0)
    if breathe:
        sy *= 1.0 + breathe * math.sin(2 * math.pi * t)

    gaze_x = spec.get("gaze_x", 0.0)
    if gaze_x:
        dx += gaze_x * math.sin(2 * math.pi * t + 0.7)

    gaze_y = spec.get("gaze_y", 0.0)
    if gaze_y:
        dy += gaze_y * math.sin(4 * math.pi * t)

    return dx, dy, sy


def add_bloom(img: Image.Image, strength: float, color=(190, 210, 255)) -> Image.Image:
    return img



# ---------------------------------------------------------------- eyes
def eye_open(d, cx, cy, w=EYE_W, h=EYE_H, open_amt=1.0):
    h2 = h * open_amt
    if h2 < 14:
        capsule(d, cx, cy, w, 12, WHITE)
    else:
        capsule(d, cx, cy, w, h2, WHITE)


def eye_happy(d, cx, cy, rx=EYE_W * 0.48, ry=15.0):
    # Filled semicircle: a clean, cute "smiling" eye.
    d.pieslice([s(cx - rx), s(cy - ry), s(cx + rx), s(cy + ry)], 180, 360, fill=WHITE)


def eye_slanted(d, cx, cy, bg, sad=False, w=EYE_W, h=EYE_H):
    capsule(d, cx, cy, w, h, WHITE)
    x0, x1 = cx - w / 2 - 2, cx + w / 2 + 2
    top = cy - h / 2 - 4
    inner = 1.0 if cx > 120 else -1.0
    if sad:
        y_outer, y_inner = cy - 6, cy - h * 0.36
    else:
        y_outer, y_inner = cy - h * 0.36, cy - 6
    d.polygon(
        [(s(x0), s(top)), (s(x1), s(top)),
         (s(cx + inner * (w / 2 + 2)), s(y_inner)),
         (s(cx - inner * (w / 2 + 2)), s(y_outer))],
        fill=bg,
    )


def eye_half(d, cx, cy, w=EYE_W, h=EYE_H):
    capsule(d, cx, cy + h * 0.22, w, h * 0.56, WHITE)


def eye_x(d, cx, cy, color=RED, size=16):
    round_line(d, (cx - size, cy - size), (cx + size, cy + size), 10, color)
    round_line(d, (cx + size, cy - size), (cx - size, cy + size), 10, color)


def eye_spiral(d, cx, cy, color=WHITE):
    for i, r in enumerate((0.95, 0.6, 0.3)):
        d.arc([s(cx - EYE_W / 2 * r), s(cy - EYE_H / 2 * r),
               s(cx + EYE_W / 2 * r), s(cy + EYE_H / 2 * r)],
              25 + i * 45, 300 + i * 45, fill=color, width=s(4))


def draw_eyes(d, style, open_amt, bg):
    lx, ly = LEFT
    rx_, ry_ = RIGHT
    if style == "open":
        eye_open(d, lx, ly, open_amt=open_amt)
        eye_open(d, rx_, ry_, open_amt=open_amt)
    elif style == "closed":
        capsule(d, lx, ly, EYE_W, 12, WHITE)
        capsule(d, rx_, ry_, EYE_W, 12, WHITE)
    elif style == "happy":
        eye_happy(d, lx, ly)
        eye_happy(d, rx_, ry_)
    elif style == "half":
        eye_half(d, lx, ly)
        eye_half(d, rx_, ry_)
    elif style == "sad":
        eye_slanted(d, lx, ly, bg, sad=True)
        eye_slanted(d, rx_, ry_, bg, sad=True)
    elif style == "angry":
        eye_slanted(d, lx, ly, bg, sad=False)
        eye_slanted(d, rx_, ry_, bg, sad=False)
    elif style == "wide":
        eye_open(d, lx, ly, EYE_W * 1.1, EYE_H * 1.12, open_amt)
        eye_open(d, rx_, ry_, EYE_W * 1.1, EYE_H * 1.12, open_amt)
    elif style == "look_right":
        eye_open(d, lx + 9, ly - 2, SIDE_W, SIDE_H, open_amt)
        eye_open(d, rx_ + 9, ry_ - 2, SIDE_W, SIDE_H, open_amt)
    elif style == "look_up":
        eye_open(d, lx + 3, ly - 8, SIDE_W, SIDE_H, open_amt)
        eye_open(d, rx_ + 3, ry_ - 8, SIDE_W, SIDE_H, open_amt)
    elif style == "wink":
        eye_open(d, lx, ly, open_amt=open_amt)
        capsule(d, rx_, ry_, EYE_W, 12, WHITE)
    elif style == "heart":
        heart(d, lx, ly, EYE_W * 1.15, PINK)
        heart(d, rx_, ry_, EYE_W * 1.15, PINK)
    elif style == "spiral":
        eye_spiral(d, lx, ly)
        eye_spiral(d, rx_, ry_)
    elif style == "x":
        eye_x(d, lx, ly)
        eye_x(d, rx_, ry_)
    else:
        eye_open(d, lx, ly, open_amt=open_amt)
        eye_open(d, rx_, ry_, open_amt=open_amt)


# ---------------------------------------------------------------- mouth
def draw_mouth(d, style, color=WHITE):
    cx, cy = MOUTH
    if style == "none":
        return
    if style == "smile":
        arc_round(d, cx, cy, 18, 10, 20, 160, 6, color)
    elif style == "small":
        arc_round(d, cx, cy, 11, 7, 20, 160, 6, color)
    elif style == "open":
        d.ellipse([s(cx - 14), s(cy - 11), s(cx + 14), s(cy + 17)], fill=color)
        d.ellipse([s(cx - 10), s(cy - 7), s(cx + 10), s(cy + 13)], fill=BLACK)
    elif style == "tongue":
        d.ellipse([s(cx - 13), s(cy - 10), s(cx + 13), s(cy + 12)], fill=color)
        d.ellipse([s(cx - 10), s(cy - 7), s(cx + 10), s(cy + 9)], fill=BLACK)
        d.rounded_rectangle([s(cx - 7), s(cy + 4), s(cx + 7), s(cy + 18)],
                            radius=s(7), fill=PINK)
    elif style == "o":
        d.ellipse([s(cx - 9), s(cy - 9), s(cx + 9), s(cy + 13)], fill=color)
        d.ellipse([s(cx - 6), s(cy - 6), s(cx + 6), s(cy + 10)], fill=BLACK)
    elif style == "frown":
        arc_round(d, cx, cy + 6, 16, 10, 200, 340, 8, color)
    elif style == "smirk":
        round_line(d, (cx - 16, cy), (cx + 4, cy + 6), 7, color)
        round_line(d, (cx + 4, cy + 6), (cx + 16, cy - 4), 7, color)
    elif style == "line":
        capsule(d, cx, cy, 26, 10, color)


# ---------------------------------------------------------------- props
def prop_rain(d, t):
    for i in range(4):
        x = 40 + i * 12
        y = 40 + ((t * 60 + i * 14) % 44)
        round_line(d, (x, y), (x - 5, y + 14), 5, BLUE)


def prop_breath(d, t):
    for i in range(3):
        phase = (t + i / 3.0) % 1.0
        r = 6 + phase * 8
        x = 178 + phase * 12
        y = 128 + i * 10
        d.ellipse([s(x - r), s(y - r), s(x + r), s(y + r)],
                  outline=blend(BLACK, WHITE, 0.85), width=s(3))


def prop_leaf(d, t):
    cx, cy = 188, 54
    d.ellipse([s(cx - 12), s(cy - 7), s(cx + 12), s(cy + 7)], fill=YELLOW)
    round_line(d, (cx + 2, cy), (cx + 10, cy - 10), 2, BLACK)
    # falling leaves
    for i in range(2):
        phase = (t + i * 0.5) % 1.0
        y = 80 + phase * 40
        x = 168 + i * 18
        d.ellipse([s(x - 3), s(y - 3), s(x + 3), s(y + 3)], fill=YELLOW)


def prop_navigation(d):
    pts = [(150, 200), (164, 184), (180, 190), (196, 168)]
    for i in range(len(pts) - 1):
        round_line(d, pts[i], pts[i + 1], 6, GREEN)
    px, py = 202, 156
    d.ellipse([s(px - 7), s(py - 7), s(px + 7), s(py + 7)], fill=GREEN)
    d.polygon([(s(px - 7), s(py)), (s(px + 7), s(py)), (s(px), s(py + 13))], fill=GREEN)


def prop_battery(d, level, color):
    x0, y0, x1, y1 = 150, 186, 198, 208
    d.rounded_rectangle([s(x0), s(y0), s(x1), s(y1)], radius=s(4),
                        outline=color, width=s(4))
    d.rectangle([s(x1 + 3), s(y0 + 7), s(x1 + 7), s(y1 - 7)], fill=color)
    inner = (x1 - x0 - 10) * max(0.06, min(1.0, level))
    d.rounded_rectangle([s(x0 + 5), s(y0 + 5), s(x0 + 5 + inner), s(y1 - 5)],
                        radius=s(2), fill=color)


def prop_bolt(d, t):
    cx, cy = 174, 197
    pts = [(s(cx + 3), s(cy - 12)), (s(cx - 6), s(cy + 2)), (s(cx + 1), s(cy + 2)),
           (s(cx - 3), s(cy + 12)), (s(cx + 7), s(cy - 3)), (s(cx), s(cy - 3))]
    d.polygon(pts, fill=BLACK)


def prop_check(d, color=WHITE):
    round_line(d, (162, 194), (178, 210), 9, color)
    round_line(d, (178, 210), (204, 174), 9, color)


def prop_warning(d, t):
    cx, cy = 190, 62
    pulse = 0.65 + 0.35 * abs(math.sin(2 * math.pi * t))
    pts = [(s(cx), s(cy - 20)), (s(cx - 22), s(cy + 15)), (s(cx + 22), s(cy + 15))]
    d.polygon(pts, fill=blend(BLACK, YELLOW, pulse))
    d.line([(s(cx), s(cy - 7)), (s(cx), s(cy + 4))], fill=BLACK, width=s(4))
    d.ellipse([s(cx - 2), s(cy + 8), s(cx + 2), s(cy + 12)], fill=BLACK)


def prop_waves(d, t):
    phase = 0.5 + 0.5 * math.sin(2 * math.pi * t * 2)
    for side in (-1, 1):
        cx = 120 + side * 112
        for i in range(3):
            r = 8 + i * 9 + phase * 4
            box = [s(cx - r), s(112 - r), s(cx + r), s(112 + r)]
            start, end = (120, 240) if side > 0 else (-60, 60)
            d.arc(box, start, end, fill=blend(BLACK, BLUE, 0.35 + 0.2 * (2 - i)),
                  width=s(2))


def prop_equalizer(d, t):
    for i in range(5):
        h = 8 + 20 * abs(math.sin(2 * math.pi * (t * 3 + i * 0.18)))
        x = 100 + i * 10
        capsule(d, x, MOUTH[1] - 4, 6, h, WHITE)


def prop_ripple(d, t):
    for i in range(2):
        phase = (t + i * 0.5) % 1.0
        rx = EYE_W + 14 + phase * 24
        ry = EYE_H + 10 + phase * 24
        d.arc([s(120 - rx), s(112 - ry), s(120 + rx), s(112 + ry)], 0, 360,
              fill=blend(BLACK, WHITE, 0.45 * (1 - phase)), width=s(2))


def prop_hearts(d, t):
    for i in range(3):
        phase = (t + i / 3.0) % 1.0
        x = 40 + i * 80
        y = 46 - phase * 26
        heart(d, x, y, 13 - 4 * phase, PINK)


def prop_dots(d, t):
    for i in range(3):
        phase = (t * 1.4 + i / 3.0) % 1.0
        x = 172 + i * 11
        y = 62 - phase * 10
        d.ellipse([s(x - 3), s(y - 3), s(x + 3), s(y + 3)],
                  fill=blend(BLACK, WHITE, 0.85))


def prop_tears(d, t, big=False):
    for i, x in enumerate((80, 160)):
        phase = (t * 1.6 + i * 0.5) % 1.0
        teardrop(d, x, 142 + phase * 46, 5.0 if big else 3.6, BLUE)


def prop_sweat(d):
    teardrop(d, 184, 66, 7.0, BLUE)


def prop_blush(d, t):
    pulse = 0.6 + 0.4 * abs(math.sin(2 * math.pi * t))
    for x in (60, 180):
        d.ellipse([s(x - 11), s(138 - 7), s(x + 11), s(138 + 7)],
                  fill=blend(BLACK, PINK, pulse))


def prop_anger(d, t):
    pulse = 0.6 + 0.4 * abs(math.sin(2 * math.pi * t * 2))
    col = blend(BLACK, RED, pulse)
    for i in range(3):
        x = 182 + i * 6
        round_line(d, (x, 46), (x - 6, 58), 4, col)
        round_line(d, (x, 58), (x + 6, 70), 4, col)


def prop_sparkle(d, t):
    for x, y, ph, col in ((44, 58, 0.0, YELLOW), (196, 92, 0.4, WHITE),
                          (54, 158, 0.7, BLUE)):
        tw = 0.5 + 0.5 * abs(math.sin(2 * math.pi * (t + ph)))
        sparkle(d, x, y, 8 * tw, col)


# ---------------------------------------------------------------- expressions
EXPRESSIONS = {
    "neutral": dict(eyes="open", mouth="none", breathe=0.012, gaze_x=3.0, gaze_y=1.5,
                    tilt=0.8),
    "happy": dict(eyes="happy", mouth="smile", sparkle=True, bounce=8.0),
    "laughing": dict(eyes="happy", mouth="open", bounce=11.0),
    "funny": dict(eyes="wink", mouth="tongue", bounce=4.0),
    "sad": dict(eyes="half", mouth="frown", tears=True, sway=2.0, breathe=0.010, tilt=1.0),
    "angry": dict(eyes="angry", mouth="frown", anger=True, tremble=2.0, bounce=2.0),
    "crying": dict(eyes="closed", mouth="frown", tears=True, big_tears=True,
                   tremble=1.6, sway=1.5),
    "loving": dict(eyes="heart", mouth="smile", hearts=True, bounce=3.0, breathe=0.010),
    "embarrassed": dict(eyes="happy", mouth="small", blush=True, sway=1.5),
    "surprised": dict(eyes="wide", mouth="o", bounce=7.0),
    "shocked": dict(eyes="wide", mouth="o", big_mouth=True, tremble=3.0, bounce=4.0),
    "thinking": dict(eyes="look_up", mouth="none", dots=True,
                     sway=2.5, gaze_x=3.0, gaze_y=2.0, tilt=1.6),
    "winking": dict(eyes="wink", mouth="smile", sparkle=True, bounce=3.0),
    "cool": dict(eyes="half", mouth="smirk", sway=1.2, tilt=1.0),
    "relaxed": dict(eyes="closed", mouth="smile", breathe=0.020),
    "delicious": dict(eyes="happy", mouth="tongue", sparkle=True, bounce=5.0),
    "kissy": dict(eyes="happy", mouth="small", hearts=True, bounce=2.5),
    "confident": dict(eyes="half", mouth="smirk", sparkle=True, sway=1.0),
    "sleepy": dict(eyes="closed", mouth="none", zzz=True, breathe=0.025, gaze_y=1.0),
    "silly": dict(eyes="wink", mouth="tongue", bounce=5.0),
    "confused": dict(eyes="spiral", mouth="frown", dots=True, sway=2.0, tilt=1.5),
    # --- automotive ---
    "navigating": dict(eyes="look_right", mouth="none", route=True,
                       sway=1.2, gaze_x=2.0, tilt=0.9),
    "charging": dict(eyes="half", mouth="none", battery=True, breathe=0.020),
    "arrived": dict(eyes="happy", mouth="smile", check=True, bounce=6.0),
    "low_battery": dict(eyes="half", mouth="frown", low_battery=True,
                        breathe=0.012, sway=1.0),
    "warning": dict(eyes="wide", mouth="o", warning=True, tremble=1.8),
    "cancel": dict(eyes="x", mouth="none"),
    "listening": dict(eyes="open", mouth="none", waves=True, breathe=0.020,
                      tilt=0.7),
    "speaking": dict(eyes="open", mouth="none", equalizer=True, bounce=2.0,
                     tilt=0.6),
    "wake": dict(eyes="wide", mouth="smile", ripple=True, bounce=8.0),
}


def make_frame(spec: dict, t: float) -> Image.Image:
    bg = spec.get("bg", BLACK)
    img = base_bg(bg)

    # Face (eyes + mouth) is drawn on its own layer so the whole face can
    # bounce, tilt and squash/stretch as one unit.
    face = Image.new("RGB", (CANVAS, CANVAS), bg)
    fd = ImageDraw.Draw(face)
    draw_eyes(fd, spec.get("eyes", "open"), blink(t), bg)
    draw_mouth(fd, spec.get("mouth", "none"))

    dx, dy, sy = face_motion(spec, t)
    if spec.get("shake"):
        dx += 3.0 * math.sin(2 * math.pi * 8 * t)
    if dx != 0.0 or dy != 0.0 or sy != 1.0:
        px, py = s(120.0), s(110.0)
        tx, ty = s(dx), s(dy)
        coeffs = (
            1.0,
            0.0,
            px - (px + tx),
            0.0,
            1.0 / sy,
            py - (py + ty) / sy,
        )
        face = face.transform(face.size, Image.Transform.AFFINE, coeffs,
                              resample=Image.Resampling.BILINEAR, fillcolor=bg)

    tilt = spec.get("tilt", 0.0)
    if tilt:
        angle = tilt * math.sin(2 * math.pi * t)
        face = face.rotate(angle, resample=Image.Resampling.BILINEAR,
                           center=(s(120.0), s(110.0)), fillcolor=bg)

    img.paste(face, (0, 0))
    d = ImageDraw.Draw(img)

    if spec.get("tears"):
        prop_tears(d, t, spec.get("big_tears", False))
    if spec.get("hearts"):
        prop_hearts(d, t)
    if spec.get("blush"):
        prop_blush(d, t)
    if spec.get("anger"):
        prop_anger(d, t)
    if spec.get("sparkle"):
        prop_sparkle(d, t)
    if spec.get("dots"):
        prop_dots(d, t)
    if spec.get("zzz"):
        for i in range(3):
            phase = (t * 1.1 + i / 3.0) % 1.0
            zletter(d, 168 + i * 8, 54 - phase * 26, 14 - 5 * phase,
                    blend(BLACK, WHITE, 0.85))
    if spec.get("route"):
        prop_navigation(d)
    if spec.get("battery"):
        prop_battery(d, 0.75, GREEN)
        prop_bolt(d, t)
    if spec.get("low_battery"):
        prop_battery(d, 0.12, RED)
    if spec.get("check"):
        prop_check(d, WHITE)
    if spec.get("warning"):
        prop_warning(d, t)
    if spec.get("waves"):
        prop_waves(d, t)
    if spec.get("equalizer"):
        prop_equalizer(d, t)
    if spec.get("ripple"):
        prop_ripple(d, t)
    if spec.get("big_mouth"):
        cx, cy = MOUTH
        d.ellipse([s(cx - 15), s(cy - 14), s(cx + 15), s(cy + 18)], fill=WHITE)
        d.ellipse([s(cx - 11), s(cy - 10), s(cx + 11), s(cy + 15)], fill=BLACK)

    return img.resize((SIZE, SIZE), Image.LANCZOS)


def render_frame(key: str, t: float) -> Image.Image:
    # No per-loop cross-fade: blending with the neutral frame every cycle made
    # the eyes ghost. Emotion changes are hard cuts between GIFs instead.
    return make_frame(EXPRESSIONS[key], t)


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
        optimize=False,
        disposal=2,
    )
    return out_path.stat().st_size


def build_preview(keys, out_path: Path) -> None:
    cols = 6
    cell = SIZE
    rows = (len(keys) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cell, rows * cell), (18, 18, 20))
    for i, key in enumerate(keys):
        img = render_frame(key, 0.25)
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
        prev = Path("/tmp/nomi_emoji_preview.png")
        build_preview(keys, prev)
        print(f"preview -> {prev}")


if __name__ == "__main__":
    main()
