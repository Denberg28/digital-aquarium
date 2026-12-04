#!/usr/bin/env python3
"""
Pixel Pond — Silent Physical Comedy Engine ("Tank Mates" Reusable Template)

Inspired by Mr. Bean, Charlie Chaplin, The Three Stooges, and Pixar's Luxo Jr.:
  - ZERO text narration (globally watchable in every language)
  - ZERO background music (100% pure cartoon physical foley + comedic silence)
  - Full squash-and-stretch, anticipation wind-ups, mobile pupil eye-acting
    (including 4th-wall deadpan camera stares & blinks), dizzy spirals, and
    non-verbal visual beat icons (!, ?, anger, sparkle, sweat, orbiting stars).
"""

import math
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

TM_DIR = Path(__file__).resolve().parent
REELS_ROOT = TM_DIR.parent
if str(REELS_ROOT) not in sys.path:
    sys.path.insert(0, str(REELS_ROOT))

import generate_reels as base

W, H, FPS, SR = base.W, base.H, base.FPS, base.SR
WORLD_W, WORLD_H, WATER_Y = base.WORLD_W, base.WORLD_H, base.WATER_Y
px = base.px
hex_rgb = base.hex_rgb
blend = base.blend
surface_wave_y = base.surface_wave_y
draw_round_line = base.draw_round_line

F_STAMP = base.load_font(base.SANS_BOLD, 24)
F_BUBBLE = base.load_font(base.SANS_BOLD, 34)


# ---------------------------------------------------------------------------
# Easing & Cartoon Timing Curves
# ---------------------------------------------------------------------------
def clamp01(v: float) -> float:
    return max(0.0, min(1.0, v))


def ease_in_out(u: float) -> float:
    u = clamp01(u)
    return u * u * (3.0 - 2.0 * u)


def ease_out_back(u: float, overshoot: float = 1.70158) -> float:
    u = clamp01(u) - 1.0
    return 1.0 + (overshoot + 1.0) * (u ** 3) + overshoot * (u ** 2)


def pop_scale(t: float, t0: float, t1: float) -> float:
    """Elastic cartoon pop-in / quick shrink-out for beat symbols (!, ?, sparkle)."""
    if t < t0 or t > t1:
        return 0.0
    dur = max(0.05, t1 - t0)
    u = (t - t0) / dur
    if u < 0.22:
        return ease_out_back(u / 0.22, 2.2)
    if u > 0.82:
        return max(0.0, (1.0 - u) / 0.18)
    return 1.0


# ---------------------------------------------------------------------------
# Reusable Minimalist OLED Stage Backdrop (Clean Stage = Maximum Comic Clarity!)
# ---------------------------------------------------------------------------
_STAGE_CACHE = {}


def get_comic_stage(stage_id: str = "classic_pond"):
    if stage_id in _STAGE_CACHE:
        return _STAGE_CACHE[stage_id].copy()

    is_night = stage_id in ("neighborhood_night",)
    arr = np.zeros((H, W, 3), dtype=np.uint8)
    grad_h = int(H * 0.26)
    g = np.linspace(0.0, 1.0, grad_h)[:, None]
    top_rgb = (7, 14, 28) if is_night else (10, 22, 34)
    top = np.array(top_rgb, dtype=np.float32)[None, :]
    arr[:grad_h, :, :] = (top * (1.0 - g) ** 1.25).astype(np.uint8)[:, None, :]

    img = Image.fromarray(arr, mode="RGB")
    d = ImageDraw.Draw(img)

    # Subtle glass tank edge lines so glass-wall BONKs feel tactile and physical!
    edge_col = (24, 48, 72) if is_night else (30, 62, 84)
    d.line([(px(5), px(WATER_Y)), (px(5), px(WORLD_H - 34))], fill=edge_col, width=3)
    d.line([(px(WORLD_W - 5), px(WATER_Y)), (px(WORLD_W - 5), px(WORLD_H - 34))], fill=edge_col, width=3)

    if stage_id == "classic_pond":
        # Original Episode 01 stage
        rock = [
            (px(210), px(WORLD_H - 24)),
            (px(222), px(WORLD_H - 68)),
            (px(262), px(WORLD_H - 76)),
            (px(292), px(WORLD_H - 58)),
            (px(302), px(WORLD_H - 24)),
        ]
        d.polygon(rock, fill=(18, 28, 38), outline=(66, 108, 134))
        draw_round_line(d, px(222), px(WORLD_H - 68), px(262), px(WORLD_H - 76), 3.5, (104, 158, 188))
        rock_l = [
            (px(22), px(WORLD_H - 22)),
            (px(36), px(WORLD_H - 52)),
            (px(74), px(WORLD_H - 48)),
            (px(86), px(WORLD_H - 22)),
        ]
        d.polygon(rock_l, fill=(14, 24, 34), outline=(52, 92, 114))

    # Contoured seabed (clean foundation for anchor houses!)
    pts = [(0, H)]
    for i in range(41):
        xu = WORLD_W * (i / 40.0)
        yu = WORLD_H - 32.0 - 7.0 * math.sin((i / 40.0) * math.pi)
        pts.append((px(xu), px(yu)))
    pts.append((W, H))
    d.polygon(pts, fill=(6, 12, 18) if is_night else (8, 16, 22))
    d.line(pts[1:-1], fill=(48, 96, 126) if is_night else (56, 116, 144), width=4)

    _STAGE_CACHE[stage_id] = img
    return img.copy()


# ---------------------------------------------------------------------------
# Iconic Anchor Locations (SpongeBob Conch Street / Krusty Krab / Mr. Bean Flat)
# ---------------------------------------------------------------------------
def draw_teacup_house(d, od, cx_u: float = 62.0, base_y_u: float = WORLD_H - 34.0, scale: float = 1.0, light_on: bool = True, shake_x: float = 0.0, t: float = 0.0):
    """PIP'S TEACUP HOUSE — cozy sunken porcelain mug home with curved handle, chimney & glowing porthole."""
    cx = px(cx_u + shake_x)
    by = px(base_y_u)
    w = px(44.0 * scale)
    h = px(48.0 * scale)

    # Curved porcelain mug handle on left side
    hx0, hy0 = cx - w - px(18 * scale), by - h + px(8 * scale)
    hx1, hy1 = cx - w + px(8 * scale), by - px(10 * scale)
    d.arc((hx0, hy0, hx1, hy1), 90, 270, fill=(116, 224, 246), width=max(4, int(7 * scale)))

    # Chimney pipe on roof
    ch_x = cx + w * 0.42
    d.rectangle((ch_x - px(5 * scale), by - h - px(16 * scale), ch_x + px(5 * scale), by - h + px(2 * scale)), fill=(16, 30, 42), outline=(92, 194, 222), width=3)

    # Main mug body (slightly tapered cozy cup silhouette)
    cup = [
        (cx - w, by - h),
        (cx + w, by - h),
        (cx + w * 0.88, by),
        (cx - w * 0.88, by),
    ]
    d.polygon(cup, fill=(14, 28, 40), outline=(104, 218, 242))
    draw_round_line(d, cx - w - px(3 * scale), by - h, cx + w + px(3 * scale), by - h, 5.5 * scale, (168, 244, 255))

    # Cute arched front door
    dw, dh = px(11 * scale), px(20 * scale)
    d.rounded_rectangle((cx - w * 0.46 - dw * 0.5, by - dh, cx - w * 0.46 + dw * 0.5, by + 2), radius=px(6 * scale), fill=(10, 18, 28), outline=(92, 198, 228), width=3)
    d.ellipse((cx - w * 0.46 + dw * 0.14, by - dh * 0.52, cx - w * 0.46 + dw * 0.34, by - dh * 0.36), fill=(255, 224, 134))

    # Cozy round porthole window (toggles warm glow ON/OFF!)
    wx, wy = cx + w * 0.30, by - h * 0.54
    wr = px(10.5 * scale)
    if light_on:
        od.ellipse((wx - wr * 2.2, wy - wr * 2.2, wx + wr * 2.2, wy + wr * 2.2), fill=(255, 214, 118, 42))
        d.ellipse((wx - wr, wy - wr, wx + wr, wy + wr), fill=(255, 226, 138), outline=(168, 244, 255), width=3)
    else:
        d.ellipse((wx - wr, wy - wr, wx + wr, wy + wr), fill=(10, 18, 28), outline=(72, 132, 158), width=3)
    # Cross window mullions
    d.line([(wx - wr, wy), (wx + wr, wy)], fill=(24, 42, 56), width=2)
    d.line([(wx, wy - wr), (wx, wy + wr)], fill=(24, 42, 56), width=2)


def draw_bubba_rock(d, cx_u: float = 156.0, base_y_u: float = WORLD_H - 36.0, scale: float = 1.0, shake_x: float = 0.0, plug_pebble: bool = False):
    """BUBBA'S COZY DOME ROCK — Patrick-style smooth boulder home with tiny top vent & arched door."""
    cx = px(cx_u + shake_x)
    by = px(base_y_u)
    rx = px(40.0 * scale)
    ry = px(36.0 * scale)

    # Smooth rounded dome boulder
    pts = [
        (cx - rx, by),
        (cx - rx * 0.88, by - ry * 0.65),
        (cx - rx * 0.44, by - ry),
        (cx + rx * 0.44, by - ry),
        (cx + rx * 0.88, by - ry * 0.65),
        (cx + rx, by),
    ]
    d.polygon(pts, fill=(26, 22, 18), outline=(176, 138, 86))
    draw_round_line(d, cx - rx * 0.44, by - ry, cx + rx * 0.44, by - ry, 4.5 * scale, (238, 194, 124))

    # Tiny cozy arched door
    dw, dh = px(13 * scale), px(18 * scale)
    d.rounded_rectangle((cx - dw * 0.5, by - dh, cx + dw * 0.5, by + 2), radius=px(7 * scale), fill=(12, 10, 8), outline=(212, 166, 98), width=3)

    # Top snore vent / optional cork pebble
    if plug_pebble:
        pr = px(8.5 * scale)
        d.ellipse((cx - pr, by - ry - pr * 1.1, cx + pr, by - ry + pr * 0.5), fill=(72, 92, 108), outline=(168, 206, 228), width=3)


def draw_shell_cafe(d, od, cx_u: float = 256.0, base_y_u: float = WORLD_H - 34.0, scale: float = 1.0, sign_lit: bool = True, t: float = 0.0):
    """CLACK'S SHELL CAFE ('THE CRUSTY SHELL') — Krusty-Krab-style sunken diner with neon Shell Sign!"""
    cx = px(cx_u)
    by = px(base_y_u)
    w = px(48.0 * scale)
    h = px(52.0 * scale)

    # Wooden sunken-chest diner frame (arched barrel roof)
    d.rounded_rectangle((cx - w, by - h, cx + w, by + 2), radius=px(18 * scale), fill=(26, 16, 16), outline=(224, 104, 88), width=4)
    # Horizontal timber plank slats
    for frac in (0.34, 0.66):
        py = by - h * frac
        d.line([(cx - w + 4, py), (cx + w - 4, py)], fill=(96, 46, 42), width=2)

    # Serving counter window (wide & warm!)
    cw, ch = px(32 * scale), px(20 * scale)
    wy0 = by - h * 0.62
    if sign_lit:
        od.rectangle((cx - cw, wy0 - 6, cx + cw, wy0 + ch + 6), fill=(255, 196, 106, 26))
    d.rounded_rectangle((cx - cw, wy0, cx + cw, wy0 + ch), radius=px(6 * scale), fill=(44, 28, 18) if sign_lit else (14, 10, 12), outline=(255, 178, 108), width=3)
    # Counter sill ledge
    draw_round_line(d, cx - cw - px(6 * scale), wy0 + ch, cx + cw + px(6 * scale), wy0 + ch, 5.0 * scale, (255, 148, 118))

    # Iconic glowing Scallop Shell Sign perched on the Café roof!
    sx, sy = cx, by - h - px(16 * scale)
    sr = px(15 * scale)
    if sign_lit:
        pulse = 0.85 + 0.15 * math.sin(t * 3.5)
        od.ellipse((sx - sr * 2.1, sy - sr * 1.9, sx + sr * 2.1, sy + sr * 1.7), fill=(255, 186, 98, int(46 * pulse)))
    shell_col = (255, 214, 124) if sign_lit else (106, 78, 62)
    d.pieslice((sx - sr, sy - sr, sx + sr, sy + sr), 190, 350, fill=(38, 22, 16), outline=shell_col, width=4)
    for ang_deg in (225, 270, 315):
        ang = math.radians(ang_deg)
        d.line([(sx, sy + sr * 0.05), (sx + math.cos(ang) * sr * 0.9, sy + math.sin(ang) * sr * 0.9)], fill=shell_col, width=2)


def draw_neighborhood(d, od, t: float, tea_light: bool = True, cafe_lit: bool = True, tea_shake: float = 0.0, rock_shake: float = 0.0, plug_pebble: bool = False):
    """Draw the full recurring 3-landmark neighborhood street (Teacup House + Bubba's Rock + Shell Café)."""
    draw_teacup_house(d, od, cx_u=58.0, base_y_u=WORLD_H - 34.0, scale=0.92, light_on=tea_light, shake_x=tea_shake, t=t)
    draw_bubba_rock(d, cx_u=156.0, base_y_u=WORLD_H - 37.0, scale=0.92, shake_x=rock_shake, plug_pebble=plug_pebble)
    draw_shell_cafe(d, od, cx_u=258.0, base_y_u=WORLD_H - 34.0, scale=0.92, sign_lit=cafe_lit, t=t)


def draw_stage_water(d, t: float, splash_x: float = -1.0, splash_age: float = 99.0):
    pts = []
    for i in range(57):
        xu = WORLD_W * (i / 56.0)
        wy = surface_wave_y(xu, t)
        if splash_x >= 0 and 0.0 <= splash_age < 1.8:
            dist = abs(xu - splash_x)
            wy += math.sin(dist * 0.28 - splash_age * 14.0) * math.exp(-dist * 0.035) * math.exp(-splash_age * 2.2) * 6.5
        pts.append((px(xu), px(wy)))
    d.line(pts, fill=(96, 206, 238), width=5)

    # Gentle swaying corner kelp (keeps center stage 100% open for physical comedy!)
    for rx, rh in [(18.0, 62.0), (34.0, 44.0), (298.0, 56.0)]:
        by = WORLD_H - 32.0 - 8.0 * math.sin((rx / WORLD_W) * math.pi)
        sw = math.sin(t * 1.1 + rx * 0.1) * 6.0
        draw_round_line(d, px(rx), px(by + 4), px(rx + sw * 0.45), px(by - rh * 0.5), 4.0, (54, 152, 138))
        draw_round_line(d, px(rx + sw * 0.45), px(by - rh * 0.5), px(rx + sw), px(by - rh), 3.2, (116, 218, 198))


# ---------------------------------------------------------------------------
# Expressive Cartoon Characters (Squash/Stretch + Eye-Acting + Mime)
# ---------------------------------------------------------------------------
def draw_comic_fish(
    d,
    x_u: float,
    y_u: float,
    facing: float = 1.0,
    pitch: float = 0.0,
    swim_phase: float = 0.0,
    scale_x: float = 1.0,
    scale_y: float = 1.0,
    style: str = "pip",  # "pip" (agile sleek schemer) or "bubba" (big round gentle giant)
    look_x: float = 0.35,  # -1..+1 pupil offset in eye (-1 back, +1 forward, 0 deadpan camera!)
    look_y: float = 0.0,   # -1..+1 pupil vertical offset
    eye_scale: float = 1.0,
    blink: float = 0.0,    # 0 = open, 1 = fully closed
    brow: str = "none",    # "none", "squint", "angry", "worried", "smug", "dizzy"
    mouth: str = "neutral",  # "neutral", "grin", "open", "o_shock", "flat", "chew"
    dizzy_t: float = 0.0,
    bent_fin: bool = False,
):
    """Draw a wildly expressive minimalist neon-bone cartoon fish."""
    eff_d = facing if abs(facing) >= 0.16 else (0.16 if facing >= 0 else -0.16)
    cp, sp = math.cos(pitch), math.sin(pitch)
    w1 = math.sin(swim_phase) * 3.0
    w2 = math.sin(swim_phase - 1.2) * 5.2

    def xf(lx, ly):
        sx = lx * scale_x * eff_d
        sy = ly * scale_y
        return px(x_u + sx * cp - sy * sp), px(y_u + sx * sp + sy * cp)

    if style == "pip":
        primary = hex_rgb(0x3CF5FF)
        accent = hex_rgb(0x1FA0E8)
        hi = hex_rgb(0xE8FFFF)
        # Sleek cheeky cartoon silhouette with expressive squash/stretch
        draw_round_line(d, *xf(22, 0), *xf(7, -11), 7.2, primary)
        draw_round_line(d, *xf(22, 0), *xf(7, 11), 7.2, primary)
        # Expressive rib arches
        for rx, rh, col in [(2, 11.5, primary), (-5, 10.5, accent), (-12, 8.5, primary)]:
            wy = math.sin(swim_phase + rx * 0.12) * 1.6
            draw_round_line(d, *xf(rx - 3.5, wy - rh), *xf(rx + 1.5, wy), 6.2, col)
            draw_round_line(d, *xf(rx + 1.5, wy), *xf(rx - 3.5, wy + rh), 6.2, col)
        # Top cheeky crest fin (can droop when defeated!)
        if bent_fin:
            draw_round_line(d, *xf(3, -11), *xf(-2, -16), 4.8, accent)
            draw_round_line(d, *xf(-2, -16), *xf(6, -15), 4.2, hi)
        else:
            draw_round_line(d, *xf(5, -11), *xf(-7, -19 + w1 * 0.35), 5.0, accent)
            draw_round_line(d, *xf(-7, -19 + w1 * 0.35), *xf(-13, -10), 4.2, hi)
        # Energetic forked tail
        draw_round_line(d, *xf(-17, w1 * 0.4), *xf(-31, -12 + w2), 6.4, primary)
        draw_round_line(d, *xf(-17, w1 * 0.4), *xf(-31, 12 + w2), 6.4, primary)
        draw_round_line(d, *xf(-17, w1 * 0.4), *xf(-26, w2 * 0.6), 4.2, hi)

        eye_pos = (11.5, -2.5)
        eye_r_u = 5.4 * eye_scale
        mouth_pos = (19.5, 4.5)

    else:
        # BUBBA: Big, round, lovable golden-orange discus giant
        primary = hex_rgb(0xFFB347)
        accent = hex_rgb(0xFF6F3C)
        hi = hex_rgb(0xFFF6D6)
        pts = [
            xf(28, 0), xf(18, -19), xf(0, -25), xf(-18, -17),
            xf(-25, 0), xf(-18, 17), xf(0, 25), xf(18, 19), xf(28, 0),
        ]
        for i in range(len(pts) - 1):
            draw_round_line(d, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], 8.0, primary)
        # Gentle vertical belly stripes
        draw_round_line(d, *xf(8, -19), *xf(8, 19), 5.8, accent)
        draw_round_line(d, *xf(-3, -22), *xf(-3, 22), 5.8, hi)
        draw_round_line(d, *xf(-13, -16), *xf(-13, 16), 5.2, accent)
        # Tiny adorable tail
        draw_round_line(d, *xf(-25, w1 * 0.3), *xf(-38, -11 + w2 * 0.7), 6.5, accent)
        draw_round_line(d, *xf(-25, w1 * 0.3), *xf(-38, 11 + w2 * 0.7), 6.5, accent)

        eye_pos = (15.5, -4.5)
        eye_r_u = 6.2 * eye_scale
        mouth_pos = (24.5, 5.5)

    # --- EXPRESSIVE CARTOON MOUTH ---
    mx, my = xf(*mouth_pos)
    if mouth == "open":
        r = px(4.6 * scale_y)
        d.ellipse((mx - r, my - r, mx + r, my + r), fill=(6, 10, 16), outline=hi, width=3)
    elif mouth == "o_shock":
        r = px(3.6)
        d.ellipse((mx - r, my - r * 1.2, mx + r, my + r * 1.2), fill=(6, 10, 16), outline=hi, width=3)
    elif mouth == "grin":
        d.arc((mx - px(5.5), my - px(3.5), mx + px(5.5), my + px(4.5)), 10, 170, fill=hi, width=4)
    elif mouth == "flat":
        d.line([(mx - px(4.5), my), (mx + px(4.5), my)], fill=hi, width=4)
    elif mouth == "chew":
        ch = 0.5 + 0.5 * math.sin(swim_phase * 2.4)
        ry = px(1.5 + ch * 2.8)
        d.ellipse((mx - px(3.5), my - ry, mx + px(3.5), my + ry), fill=(6, 10, 16), outline=hi, width=3)

    # --- EXPRESSIVE CARTOON EYE (The soul of Mr. Bean / Chaplin!) ---
    ex, ey = xf(*eye_pos)
    er = px(eye_r_u * min(scale_x, scale_y * 1.1))
    if blink >= 0.78:
        # Clean deadpan closed-eye blink line
        d.line([(ex - er, ey), (ex + er, ey)], fill=hi, width=5)
    elif brow == "dizzy":
        # Classic spinning cartoon spiral eye!
        d.ellipse((ex - er, ey - er, ex + er, ey + er), fill=(246, 252, 255), outline=(14, 24, 34), width=3)
        s_pts = []
        for si in range(26):
            ang = dizzy_t * 10.0 + si * 0.45
            sr = (si / 25.0) * (er * 0.82)
            s_pts.append((ex + math.cos(ang) * sr, ey + math.sin(ang) * sr))
        d.line(s_pts, fill=(10, 14, 20), width=3)
    else:
        # Big crisp cartoon sclera
        open_h = max(3.0, er * (1.0 - blink * 0.88))
        d.ellipse((ex - er, ey - open_h, ex + er, ey + open_h), fill=(248, 252, 255), outline=(10, 16, 22), width=3)
        # Mobile pupil (can glance sideways, up, down, or dead-center 4th-wall!)
        pr = er * 0.48
        px_off = look_x * (er * 0.42) * (1.0 if eff_d >= 0 else -1.0)
        py_off = look_y * (open_h * 0.40)
        d.ellipse((ex + px_off - pr, ey + py_off - pr, ex + px_off + pr, ey + py_off + pr), fill=(6, 10, 16))
        # Tiny specular twinkle inside eye for Pixar/anime life!
        d.ellipse((ex + px_off - pr * 0.55, ey + py_off - pr * 0.60, ex + px_off - pr * 0.1, ey + py_off - pr * 0.15), fill=(255, 255, 255))

        # Expressive Mr. Bean eyelids & eyebrows!
        if brow == "squint":
            # Suspicious Mr. Bean half-lid + flat sly brow
            d.rectangle((ex - er - 2, ey - er - 2, ex + er + 2, ey - open_h * 0.18), fill=(0, 0, 0))
            d.line([(ex - er * 1.15, ey - open_h * 0.20), (ex + er * 1.15, ey - open_h * 0.20)], fill=hi, width=4)
        elif brow == "angry":
            s_dir = 1.0 if eff_d >= 0 else -1.0
            d.line([(ex - s_dir * er * 1.15, ey - er * 1.25), (ex + s_dir * er * 1.15, ey - er * 0.45)], fill=hi, width=5)
        elif brow == "worried":
            s_dir = 1.0 if eff_d >= 0 else -1.0
            d.line([(ex - s_dir * er * 1.15, ey - er * 0.55), (ex + s_dir * er * 1.15, ey - er * 1.25)], fill=hi, width=4)
        elif brow == "smug":
            d.rectangle((ex - er - 2, ey - er - 2, ex + er + 2, ey - open_h * 0.26), fill=(0, 0, 0))
            d.arc((ex - er * 1.1, ey - er * 1.5, ex + er * 1.1, ey - er * 0.2), 200, 340, fill=hi, width=4)


def draw_comic_crab(
    d,
    x_u: float,
    y_u: float,
    t: float,
    awake: bool = False,
    angry: bool = False,
    claw_open: float = 0.25,
    scuttle_phase: float = 0.0,
):
    """CLACK — the grumpy bottom-rock landlord crab (Moe energy)."""
    shell = hex_rgb(0xFF5D52)
    hi = hex_rgb(0xFFD0C4)
    cx, cy = px(x_u), px(y_u)

    # Scuttling legs
    for side in (-1, 1):
        for li in range(3):
            wiggle = math.sin(scuttle_phase + li * 1.4 + side) * (5.5 if awake else 0.0)
            lx0 = cx + side * px(9 + li * 3.5)
            ly0 = cy + px(2 + li * 1.5)
            lx1 = cx + side * px(17 + li * 4.5)
            ly1 = cy + px(11 + li * 1.5) + wiggle
            draw_round_line(d, lx0, ly0, lx1, ly1, 4.2, shell)

    # Rounded shell body
    d.ellipse((cx - px(14), cy - px(9), cx + px(14), cy + px(8)), fill=(28, 14, 16), outline=shell, width=6)
    d.arc((cx - px(10), cy - px(6), cx + px(10), cy + px(4)), 200, 340, fill=hi, width=3)

    # Expressive snapping pincers
    for side in (-1, 1):
        ax = cx + side * px(13)
        ay = cy - px(4)
        lift = -px(11) if angry else -px(5)
        px_c = cx + side * px(20)
        py_c = cy + lift
        draw_round_line(d, ax, ay, px_c, py_c, 5.2, shell)
        spread = 0.25 + claw_open * 0.65
        for jaw in (-1, 1):
            ang = (-math.pi * 0.5) + side * 0.35 + jaw * spread
            jx = px_c + math.cos(ang) * px(9.5)
            jy = py_c + math.sin(ang) * px(9.5)
            draw_round_line(d, px_c, py_c, jx, jy, 4.8, hi if jaw == -1 else shell)

    # Eyestalks (closed Zzz vs wide angry V-brows!)
    for side in (-1, 1):
        ex = cx + side * px(6.2)
        ey = cy - px(14.5 if awake else 11.5)
        draw_round_line(d, cx + side * px(5), cy - px(8), ex, ey, 3.6, shell)
        er = px(4.2)
        if not awake:
            d.ellipse((ex - er, ey - er, ex + er, ey + er), fill=(42, 22, 24), outline=hi, width=2)
            d.line([(ex - er * 0.7, ey), (ex + er * 0.7, ey)], fill=hi, width=3)
        else:
            d.ellipse((ex - er, ey - er, ex + er, ey + er), fill=(250, 252, 255), outline=(12, 16, 22), width=2)
            d.ellipse((ex - er * 0.42, ey - er * 0.42, ex + er * 0.42, ey + er * 0.42), fill=(8, 10, 14))
            if angry:
                d.line([(ex - side * er * 1.2, ey - er * 0.55), (ex + side * er * 1.2, ey - er * 1.45)], fill=hi, width=4)


# ---------------------------------------------------------------------------
# Zero-Word Visual Beat Cues (Comic Symbols, Speed Lines, Glass Bonk Shock)
# ---------------------------------------------------------------------------
def draw_comic_jelly(d, od, x_u: float, y_u: float, t: float, squash: float = 1.0, zap_glow: bool = False):
    """ZAP — bouncy neon-pink Moon Jellyfish friend (SpongeBob Jellyfish Fields energy!)."""
    cx, cy = px(x_u), px(y_u)
    rx = px(22.0 / max(0.65, squash))
    ry = px(16.0 * squash)
    col = (255, 134, 224) if not zap_glow else (255, 244, 152)
    hi = (255, 224, 248)

    # Soft bioluminescent aura
    od.ellipse((cx - rx * 1.9, cy - ry * 1.9, cx + rx * 1.9, cy + ry * 1.7), fill=(*col, 48 if not zap_glow else 95))

    # Trailing wiggly ribbons
    for ti, off in enumerate([-0.55, -0.18, 0.18, 0.55]):
        pts = []
        for s in range(7):
            u = s / 6.0
            tx = cx + rx * off + math.sin(t * 5.2 + ti * 1.3 + u * 3.8) * px(5.0 * u)
            ty = cy + ry * 0.35 + u * px(28.0)
            pts.append((tx, ty))
        d.line(pts, fill=col if ti % 2 == 0 else hi, width=4)

    # Bouncy dome bell
    d.pieslice((cx - rx, cy - ry, cx + rx, cy + ry), 180, 360, fill=(42, 16, 44), outline=col, width=5)
    d.line([(cx - rx, cy), (cx + rx, cy)], fill=col, width=4)

    # Cute big joyful eyes on the dome!
    for side in (-1, 1):
        ex = cx + side * rx * 0.34
        ey = cy - ry * 0.34
        er = px(3.8)
        d.ellipse((ex - er, ey - er, ex + er, ey + er), fill=(250, 252, 255))
        d.ellipse((ex - er * 0.45, ey - er * 0.45, ex + er * 0.45, ey + er * 0.45), fill=(8, 10, 14))


def draw_comic_janitor(d, x_u: float, y_u: float, angle_deg: float = -90.0, phase: float = 0.0, stare_viewer: bool = False):
    """SWIPE — deadpan Squidward-energy wall-cleaning Janitor Fish with flat unimpressed eye."""
    cx, cy = px(x_u), px(y_u)
    ang = math.radians(angle_deg)
    ca, sa = math.cos(ang), math.sin(ang)
    col = hex_rgb(0x74E0C4)
    hi = hex_rgb(0xD8FFF4)
    wag = math.sin(phase) * 3.5

    def xf(lx, ly):
        return cx + px(lx * ca - ly * sa), cy + px(lx * sa + ly * ca)

    # Streamlined suction-cup body & wagging squeegee tail
    draw_round_line(d, *xf(18, 0), *xf(-14, 0), 9.0, col)
    draw_round_line(d, *xf(18, -6), *xf(18, 6), 5.5, hi)  # Squeegee suction nose!
    draw_round_line(d, *xf(-14, 0), *xf(-28, -8 + wag), 5.5, col)
    draw_round_line(d, *xf(-14, 0), *xf(-28, 8 + wag), 5.5, col)
    for rx in (6, -2, -9):
        draw_round_line(d, *xf(rx, -6), *xf(rx, 6), 4.0, hi)

    # Deadpan half-lidded Squidward eye
    ex, ey = xf(9, -3.5)
    er = px(4.6)
    d.ellipse((ex - er, ey - er, ex + er, ey + er), fill=(246, 252, 255), outline=(10, 16, 20), width=2)
    px_o = 0.0 if stare_viewer else er * 0.28
    d.ellipse((ex + px_o - er * 0.4, ey - er * 0.4, ex + px_o + er * 0.4, ey + er * 0.4), fill=(6, 10, 14))
    # Heavy flat unimpressed half-eyelid!
    d.rectangle((ex - er - 1, ey - er - 1, ex + er + 1, ey - er * 0.12), fill=(0, 0, 0))
    d.line([(ex - er * 1.15, ey - er * 0.12), (ex + er * 1.15, ey - er * 0.12)], fill=hi, width=3)


def draw_comic_turtle(d, x_u: float, y_u: float, facing: float = 1.0, phase: float = 0.0):
    """SHELLY — calm giant Sea Turtle acting as the neighborhood underwater city bus!"""
    cx, cy = px(x_u), px(y_u)
    f = 1.0 if facing >= 0 else -1.0
    col = hex_rgb(0x64E6A2)
    accent = hex_rgb(0x36A888)
    hi = hex_rgb(0xD8FFE8)

    # Smooth gliding flippers
    fl = math.sin(phase) * 9.0
    draw_round_line(d, cx + f * px(12), cy + px(8), cx + f * px(26), cy + px(18 + fl), 7.0, accent)
    draw_round_line(d, cx - f * px(20), cy + px(8), cx - f * px(32), cy + px(15 - fl * 0.6), 5.8, accent)

    # Large dome bus shell (plenty of cozy roof space for Bubba & Pip!)
    d.pieslice((cx - px(38), cy - px(24), cx + px(38), cy + px(22)), 180, 360, fill=(14, 34, 28), outline=col, width=6)
    d.line([(cx - px(38), cy + px(1)), (cx + px(38), cy + px(1))], fill=hi, width=4)
    # Minimalist hexagonal shell ribs
    for sx in (-16, 0, 16):
        draw_round_line(d, cx + px(sx), cy - px(20), cx + px(sx * 1.25), cy - px(2), 3.2, accent)
    # Little tail
    draw_round_line(d, cx - f * px(37), cy - px(1), cx - f * px(47), cy + px(3), 4.5, col)

    # Wise calm head & warm smiling eye
    hx, hy = cx + f * px(46), cy - px(4)
    d.ellipse((hx - px(11), hy - px(9), hx + px(11), hy + px(9)), fill=(16, 36, 30), outline=col, width=5)
    ex, ey = hx + f * px(3), hy - px(2)
    er = px(3.8)
    d.ellipse((ex - er, ey - er, ex + er, ey + er), fill=(248, 255, 250))
    d.ellipse((ex + f * er * 0.25 - er * 0.45, ey - er * 0.45, ex + f * er * 0.25 + er * 0.45, ey + er * 0.45), fill=(8, 12, 10))


def draw_chef_hat(d, x_u: float, y_u: float, facing: float = 1.0, scale: float = 1.0):
    """Tiny SpongeBob-inspired white minimalist fry-cook toque perched on Pip's head."""
    cx, cy = px(x_u + facing * 3.0), px(y_u - 18.0 * scale)
    r = px(7.5 * scale)
    d.rectangle((cx - r * 1.1, cy - r * 0.2, cx + r * 1.1, cy + r * 0.75), fill=(246, 250, 255), outline=(140, 210, 232), width=2)
    for dx, dy, rr in [(-0.7, -0.55, 0.72), (0.0, -0.82, 0.82), (0.7, -0.55, 0.72)]:
        d.ellipse((cx + r * dx - r * rr, cy + r * dy - r * rr, cx + r * dx + r * rr, cy + r * dy + r * rr), fill=(246, 250, 255))


def draw_kelp_patty(od, x_u: float, y_u: float, angle: float = 0.0):
    """Glowing golden Shell-Café burger patty prop."""
    cx, cy = px(x_u), px(y_u)
    od.ellipse((cx - 32, cy - 22, cx + 32, cy + 22), fill=(255, 206, 98, 52))
    od.rounded_rectangle((cx - 20, cy - 11, cx + 20, cy + 11), radius=10, fill=(244, 178, 72, 255), outline=(255, 240, 192, 255), width=3)
    od.line([(cx - 17, cy), (cx + 17, cy)], fill=(86, 218, 148, 255), width=5)


def draw_shiny_coin(od, x_u: float, y_u: float, spin: float = 0.0):
    """Gleaming gold coin prop for Clack's greed chase!"""
    cx, cy = px(x_u), px(y_u)
    rx = max(4.0, abs(math.cos(spin)) * 18.0)
    ry = 18.0
    od.ellipse((cx - 34, cy - 34, cx + 34, cy + 34), fill=(255, 224, 96, 56))
    od.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=(255, 214, 72, 255), outline=(255, 250, 214, 255), width=3)


def draw_crooked_kelp(d, x_u: float, base_y_u: float, bend_u: float, height_u: float = 56.0, squashed: float = 0.0):
    """Hero prop for Ep 02: one infuriatingly springy kelp blade outside Pip's Teacup House!"""
    h = height_u * (1.0 - squashed * 0.78)
    bx, by = px(x_u), px(base_y_u)
    mx, my = px(x_u + bend_u * 0.45), px(base_y_u - h * 0.5)
    tx, ty = px(x_u + bend_u), px(base_y_u - h)
    draw_round_line(d, bx, by, mx, my, 6.2, (62, 218, 152))
    draw_round_line(d, mx, my, tx, ty, 5.2, (164, 255, 208))
    # Cute tiny leaf tip
    d.ellipse((tx - 9, ty - 9, tx + 9, ty + 9), fill=(164, 255, 208))


def draw_giant_bubble(od, x_u: float, y_u: float, r_u: float, wobble: float = 0.0, square: bool = False):
    cx, cy = px(x_u), px(y_u)
    rx = px(r_u * (1.0 + math.sin(wobble) * 0.06))
    ry = px(r_u * (1.0 - math.sin(wobble) * 0.06))
    if square:
        od.rounded_rectangle((cx - rx, cy - ry, cx + rx, cy + ry), radius=10, fill=(140, 232, 255, 36), outline=(186, 246, 255, 235), width=4)
    else:
        od.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=(140, 232, 255, 34), outline=(188, 246, 255, 238), width=4)
        od.arc((cx - rx * 0.72, cy - ry * 0.72, cx + rx * 0.72, cy + ry * 0.72), 205, 255, fill=(255, 255, 255, 235), width=4)


def draw_fairy_lights(od, pts_u, lit: float = 1.0, flicker_t: float = 0.0):
    """Festive neighborhood string-lights draping between Teacup House, Bubba's Rock & Shell Café!"""
    colors = [(255, 224, 118), (118, 242, 255), (255, 146, 178), (146, 255, 194)]
    for seg in range(len(pts_u) - 1):
        x0, y0 = pts_u[seg]
        x1, y1 = pts_u[seg + 1]
        wire = []
        for s in range(13):
            u = s / 12.0
            wx = x0 * (1.0 - u) + x1 * u
            wy = y0 * (1.0 - u) + y1 * u + math.sin(u * math.pi) * 18.0
            wire.append((px(wx), px(wy)))
        od.line(wire, fill=(104, 148, 172, 190), width=3)
        for bi in (2, 4, 6, 8, 10):
            bx, by = wire[bi]
            cr, cg, cb = colors[(seg * 5 + bi) % len(colors)]
            flk = 0.85 + 0.15 * math.sin(flicker_t * 5.0 + bi + seg * 2.0)
            a = clamp01(lit * flk)
            if a > 0.04:
                od.ellipse((bx - 24, by - 24, bx + 24, by + 24), fill=(cr, cg, cb, int(68 * a)))
                od.ellipse((bx - 8, by - 8, bx + 8, by + 8), fill=(cr, cg, cb, int(250 * a)))
            else:
                od.ellipse((bx - 6, by - 6, bx + 6, by + 6), fill=(48, 62, 74, 210))


def draw_emote(od, x_u: float, y_u: float, kind: str, scale: float, t: float = 0.0):
    """Draw pure non-verbal comic beat symbols (!, ?, sparkle, anger, zzz, stars)."""
    if scale <= 0.02:
        return
    cx, cy = px(x_u), px(y_u)
    a = int(250 * clamp01(scale))
    s = scale

    if kind == "!":
        # Bold yellow-gold shock exclamation
        col = (255, 224, 96, a)
        w = max(4, int(10 * s))
        od.line([(cx, cy - 34 * s), (cx, cy + 4 * s)], fill=col, width=w)
        r = 6.5 * s
        od.ellipse((cx - r, cy + 16 * s - r, cx + r, cy + 16 * s + r), fill=col)

    elif kind == "?":
        # Crisp bright ice-cyan question hook
        col = (132, 236, 255, a)
        w = max(4, int(8 * s))
        od.arc((cx - 17 * s, cy - 34 * s, cx + 17 * s, cy - 2 * s), 195, 50, fill=col, width=w)
        od.line([(cx + 3 * s, cy - 4 * s), (cx, cy + 8 * s)], fill=col, width=w)
        r = 5.5 * s
        od.ellipse((cx - r, cy + 20 * s - r, cx + r, cy + 20 * s + r), fill=col)

    elif kind == "spark":
        # Lightbulb / smug "aha!" 4-point star burst
        col = (255, 236, 134, a)
        r_out = 26 * s
        r_in = 7 * s
        pts = []
        for i in range(8):
            ang = i * math.pi * 0.25 + t * 1.5
            rr = r_out if (i % 2 == 0) else r_in
            pts.append((cx + math.cos(ang) * rr, cy + math.sin(ang) * rr))
        od.polygon(pts, fill=col)

    elif kind == "anger":
        # Classic comic cross-vein pop (💢) — zero words!
        col = (255, 98, 92, a)
        w = max(3, int(6 * s))
        for dx, dy in [(-1, -1), (1, -1), (-1, 1), (1, 1)]:
            bx, by = cx + dx * 6 * s, cy + dy * 6 * s
            od.line([(bx, by), (bx + dx * 13 * s, by)], fill=col, width=w)
            od.line([(bx, by), (bx, by + dy * 13 * s)], fill=col, width=w)

    elif kind == "stars_orbit":
        # Classic Three Stooges / Tom & Jerry orbiting dizzy stars above head!
        for si in range(3):
            ang = t * 6.4 + si * (2.0 * math.pi / 3.0)
            sx = cx + math.cos(ang) * 44 * s
            sy = cy + math.sin(ang) * 14 * s
            col = (255, 232, 118, a) if si % 2 == 0 else (235, 248, 255, a)
            rr_o = 11 * s
            rr_i = 4.5 * s
            pts = []
            for k in range(8):
                ka = k * math.pi * 0.25 + t * 4.0
                rr = rr_o if k % 2 == 0 else rr_i
                pts.append((sx + math.cos(ka) * rr, sy + math.sin(ka) * rr))
            od.polygon(pts, fill=col)

    elif kind == "zzz":
        # Gentle floating sleep z-bubbles above napping crab
        for zi in range(2):
            phase = (t * 0.55 + zi * 0.5) % 1.0
            zx = cx + phase * 22.0 + math.sin(phase * 6.0) * 6.0
            zy = cy - phase * 48.0
            za = int(190 * math.sin(phase * math.pi) * clamp01(scale))
            if za > 6:
                zs = (8.0 + phase * 6.0)
                od.line([(zx - zs, zy - zs), (zx + zs, zy - zs), (zx - zs, zy + zs), (zx + zs, zy + zs)], fill=(184, 214, 236, za), width=3)


def draw_golden_pellet(od, x_u: float, y_u: float, r_u: float = 7.5, glow_pulse: float = 1.0):
    cx, cy = px(x_u), px(y_u)
    r = px(r_u)
    # Warm inviting golden beacon halo
    for mult, alpha in [(3.8, 34), (2.4, 72), (1.55, 130)]:
        hr = r * mult * glow_pulse
        od.ellipse((cx - hr, cy - hr, cx + hr, cy + hr), fill=(255, 206, 86, alpha))
    od.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(255, 216, 102, 255), outline=(255, 248, 214, 255), width=3)
    od.ellipse((cx - r * 0.45, cy - r * 0.48, cx - r * 0.05, cy - r * 0.08), fill=(255, 255, 255, 240))


def draw_bonk_shockwave(od, x_u: float, y_u: float, age: float):
    if age < 0.0 or age > 0.75:
        return
    u = age / 0.75
    cx, cy = px(x_u), px(y_u)
    a = int(240 * (1.0 - u))
    for ri, delay in [(0, 0.0), (1, 0.12)]:
        uu = clamp01((u - delay) / (1.0 - delay))
        if uu <= 0.0:
            continue
        r = px(10.0 + uu * 48.0)
        od.ellipse((cx - r * 0.55, cy - r, cx + r * 0.55, cy + r), outline=(255, 232, 132, int(a * (1.0 - uu * 0.5))), width=5)
    # Comic impact starburst rays
    if u < 0.35:
        ra = int(255 * (1.0 - u / 0.35))
        for k in range(7):
            ang = math.pi * 0.65 + (k / 6.0) * math.pi * 0.70
            r0 = px(8.0 + u * 20.0)
            r1 = px(26.0 + u * 44.0)
            od.line(
                [(cx + math.cos(ang) * r0, cy + math.sin(ang) * r0),
                 (cx + math.cos(ang) * r1, cy + math.sin(ang) * r1)],
                fill=(255, 240, 175, ra),
                width=5,
            )


def draw_speed_lines(od, x_u: float, y_u: float, facing: float, alpha: float):
    if alpha <= 0.02:
        return
    a = int(215 * clamp01(alpha))
    for li, (dy, length) in enumerate([(-16.0, 44.0), (-5.0, 62.0), (6.0, 56.0), (16.0, 38.0)]):
        x0 = px(x_u - facing * (22.0 + li * 4.0))
        x1 = px(x_u - facing * (22.0 + li * 4.0 + length))
        yy = px(y_u + dy)
        od.line([(x0, yy), (x1, yy)], fill=(185, 246, 255, a), width=4)


def draw_speech_bubble(
    od,
    anchor_x_u: float,
    anchor_y_u: float,
    text: str,
    scale: float,
    speaker: str = "pip",   # "pip" (cyan), "bubba" (warm gold), "clack" (coral red)
    thought: bool = False,
    offset_x_u: float = 0.0,
    offset_y_u: float = -44.0,
):
    """Crisp minimalist OLED comic-strip speech (or thought) bubble with elastic pop."""
    if scale <= 0.03 or not text:
        return
    a = int(248 * clamp01(scale))
    s = clamp01(scale) if scale < 1.0 else (1.0 + (scale - 1.0) * 0.45)

    palettes = {
        "pip": ((14, 24, 34), (96, 232, 255), (242, 250, 255)),
        "bubba": ((28, 22, 14), (255, 202, 102), (255, 248, 232)),
        "clack": ((32, 16, 18), (255, 118, 108), (255, 238, 234)),
    }
    bg_rgb, edge_rgb, tx_rgb = palettes.get(speaker, palettes["pip"])

    lines = base.wrap_lines(od, text, F_BUBBLE, 540)
    line_widths = []
    line_heights = []
    for ln in lines:
        bb = od.textbbox((0, 0), ln, font=F_BUBBLE)
        line_widths.append(bb[2] - bb[0])
        line_heights.append(bb[3] - bb[1])

    pad_x, pad_y = 32.0, 22.0
    line_gap = 12.0
    box_w = (max(line_widths) + pad_x * 2.0) * s
    box_h = (sum(line_heights) + line_gap * max(0, len(lines) - 1) + pad_y * 2.0) * s

    ax = px(anchor_x_u)
    ay = px(anchor_y_u)
    cx = ax + px(offset_x_u)
    cy = ay + px(offset_y_u) - box_h * 0.5

    # Keep bubble cleanly inside frame margins!
    margin = 44.0
    cx = max(margin + box_w * 0.5, min(W - margin - box_w * 0.5, cx))
    cy = max(px(WATER_Y + 12.0) + box_h * 0.5, min(H - 180.0 - box_h * 0.5, cy))

    x0, y0 = cx - box_w * 0.5, cy - box_h * 0.5
    x1, y1 = cx + box_w * 0.5, cy + box_h * 0.5

    bg_col = (*bg_rgb, int(236 * clamp01(scale)))
    edge_col = (*edge_rgb, a)
    tx_col = (*tx_rgb, a)

    # Tail pointing neatly from bubble bottom toward speaker!
    tx_base = max(x0 + 34.0, min(x1 - 34.0, ax))
    tip_x = max(x0 - 28.0, min(x1 + 28.0, ax))
    tip_y = min(ay - px(12.0), y1 + 36.0 * s)

    if thought:
        # Soft trailing thought dots
        for frac, rr in [(0.35, 9.5 * s), (0.72, 6.0 * s)]:
            dx = tx_base * (1.0 - frac) + tip_x * frac
            dy = (y1 + 6.0) * (1.0 - frac) + tip_y * frac
            od.ellipse((dx - rr, dy - rr, dx + rr, dy + rr), fill=bg_col, outline=edge_col, width=3)
    else:
        tail_pts = [(tx_base - 15.0 * s, y1 - 3.0), (tx_base + 15.0 * s, y1 - 3.0), (tip_x, max(y1 + 14.0, tip_y))]
        od.polygon(tail_pts, fill=bg_col, outline=edge_col)

    # Main crisp rounded comic speech capsule
    rad = min(30.0 * s, box_h * 0.45)
    od.rounded_rectangle((x0, y0, x1, y1), radius=rad, fill=bg_col, outline=edge_col, width=4)
    if not thought:
        # Seamless clean join masking top seam of triangle inside bubble
        od.line([(tx_base - 12.0 * s, y1 - 1.0), (tx_base + 12.0 * s, y1 - 1.0)], fill=bg_col, width=6)

    # Crisp centered comic dialogue text (only draw once bubble opened past 0.55 scale)
    if scale > 0.52:
        t_alpha = int(252 * clamp01((scale - 0.52) / 0.35))
        total_th = sum(line_heights) + line_gap * max(0, len(lines) - 1)
        ty = cy - total_th * 0.5 - 3.0
        for ln, lw, lh in zip(lines, line_widths, line_heights):
            od.text((cx - lw * 0.5, ty), ln, font=F_BUBBLE, fill=(*tx_rgb, t_alpha))
            ty += lh + line_gap


# ---------------------------------------------------------------------------
# Pure Non-Musical Cartoon Physical Foley Synthesizer (Chaplin / Tom & Jerry!)
# ---------------------------------------------------------------------------
class FoleyTimeline:
    """Zero-music stereo cartoon sound effects sequencer (44.1 kHz)."""

    def __init__(self, dur_sec: float, seed: int = 7001):
        self.dur_sec = dur_sec
        self.n = int(dur_sec * SR)
        self.rng = np.random.default_rng(seed)
        self.out_l = np.zeros(self.n, dtype=np.float64)
        self.out_r = np.zeros(self.n, dtype=np.float64)
        self._add_quiet_tank_room_tone()

    def _add_quiet_tank_room_tone(self):
        # Ultra-gentle quiet water stillness bed so silence feels natural (ZERO music!)
        freqs = np.fft.rfftfreq(self.n, 1.0 / SR)
        filt = (1.0 / (1.0 + (freqs / 115.0) ** 2)) * (freqs / (freqs + 26.0))
        l = np.fft.irfft(np.fft.rfft(self.rng.standard_normal(self.n)) * filt, n=self.n)
        r = np.fft.irfft(np.fft.rfft(self.rng.standard_normal(self.n)) * filt, n=self.n)
        l /= max(np.std(l), 1e-6)
        r /= max(np.std(r), 1e-6)
        self.out_l += l * 0.024
        self.out_r += r * 0.024

    def _mix(self, t0: float, sig: np.ndarray, pan: float = 0.0):
        s0 = int(t0 * SR)
        if s0 >= self.n or s0 + len(sig) <= 0:
            return
        if s0 < 0:
            sig = sig[-s0:]
            s0 = 0
        length = min(len(sig), self.n - s0)
        if length <= 0:
            return
        ang = (max(-0.85, min(0.85, pan)) + 1.0) * (math.pi * 0.25)
        self.out_l[s0 : s0 + length] += sig[:length] * math.cos(ang)
        self.out_r[s0 : s0 + length] += sig[:length] * math.sin(ang)

    def plop(self, t0: float, pan: float = 0.0, amp: float = 0.36):
        """Juicy water splash-plop when pellet hits water."""
        tt = np.arange(int(0.18 * SR), dtype=np.float64) / SR
        freq = 240.0 * np.exp(5.8 * tt)
        bubble = np.sin(2.0 * math.pi * freq * tt) * np.exp(-26.0 * tt)
        splash = self.rng.standard_normal(len(tt)) * np.exp(-32.0 * tt) * 0.35
        self._mix(t0, (bubble * 0.85 + splash) * amp, pan)

    def water_whistle_drop(self, t0: float, dur: float = 0.85, f_start: float = 820.0, f_end: float = 340.0, pan: float = 0.0, amp: float = 0.14):
        """Subtle comical descending bubble-whistle as pellet drifts down."""
        tt = np.arange(int(dur * SR), dtype=np.float64) / SR
        u = tt / dur
        freq = f_start * ((f_end / f_start) ** (u ** 1.2))
        phase = 2.0 * math.pi * np.cumsum(freq) / SR
        env = np.sin(u * math.pi) ** 0.75
        self._mix(t0, np.sin(phase) * env * amp, pan)

    def pop_alert(self, t0: float, pitch: float = 640.0, pan: float = 0.0, amp: float = 0.30):
        """Crisp comic bubble-pop for ! or ? eye-pop."""
        tt = np.arange(int(0.085 * SR), dtype=np.float64) / SR
        freq = pitch * (1.0 + 0.85 * (tt / 0.085))
        phase = 2.0 * math.pi * np.cumsum(freq) / SR
        env = np.minimum(1.0, tt / 0.005) * np.exp(-48.0 * tt)
        self._mix(t0, np.sin(phase) * env * amp, pan)

    def speech_pop(self, t0: float, speaker: str = "pip", syllables: int = 2, pan: float = 0.0, amp: float = 0.24):
        """Adorable character-pitched comic speech-bubble mumble-pop (ZERO music, Animal-Crossing style)."""
        if speaker == "clack":
            for si in range(max(1, min(syllables, 2))):
                self.snap_clamp(t0 + si * 0.11, pan=pan, amp=amp * 1.15)
            return
        base_f = 640.0 if speaker == "pip" else 310.0
        for si in range(max(1, min(syllables, 3))):
            st = t0 + si * (0.095 if speaker == "pip" else 0.13)
            tt = np.arange(int(0.072 * SR), dtype=np.float64) / SR
            f0 = base_f * (1.0 + 0.14 * ((si % 2) * 2 - 1))
            freq = f0 * (1.0 + 0.42 * (tt / 0.072))
            phase = 2.0 * math.pi * np.cumsum(freq) / SR
            env = np.minimum(1.0, tt / 0.006) * np.exp(-44.0 * tt)
            self._mix(st, np.sin(phase) * env * amp, pan)

    def tiptoe(self, t0: float, pitch: float = 310.0, pan: float = -0.25, amp: float = 0.22):
        """Muted Mr. Bean stealth pluck/tap."""
        tt = np.arange(int(0.065 * SR), dtype=np.float64) / SR
        freq = pitch * (1.0 + 0.28 * (tt / 0.065))
        sig = np.sin(2.0 * math.pi * freq * tt) * np.exp(-58.0 * tt)
        self._mix(t0, sig * amp, pan)

    def puff(self, t0: float, pan: float = 0.1, amp: float = 0.28):
        """Soft comic puff of water/bubbles blowing pellet away."""
        n_s = int(0.28 * SR)
        tt = np.arange(n_s, dtype=np.float64) / SR
        wn = self.rng.standard_normal(n_s)
        freqs = np.fft.rfftfreq(n_s, 1.0 / SR)
        filt = (1.0 / (1.0 + (freqs / 950.0) ** 2)) * (freqs / (freqs + 180.0))
        whoosh = np.fft.irfft(np.fft.rfft(wn) * filt, n=n_s)
        whoosh /= max(np.std(whoosh), 1e-6)
        env = np.minimum(1.0, tt / 0.03) * np.exp(-10.5 * tt)
        self._mix(t0, whoosh * env * amp, pan)

    def snap_clamp(self, t0: float, pan: float = 0.0, amp: float = 0.30):
        """Dry comical mouth snap on empty water / crab pincer clack!"""
        tt = np.arange(int(0.055 * SR), dtype=np.float64) / SR
        click = (np.sin(2.0 * math.pi * 1240.0 * tt) * 0.6 + np.sin(2.0 * math.pi * 620.0 * tt) * 0.4) * np.exp(-95.0 * tt)
        noise = self.rng.standard_normal(len(tt)) * np.exp(-120.0 * tt) * 0.45
        self._mix(t0, (click + noise) * amp, pan)

    def sparkle_ting(self, t0: float, pan: float = 0.0, amp: float = 0.20):
        """Tiny bright glass 'aha!' ding (non-musical single bell ping)."""
        tt = np.arange(int(0.32 * SR), dtype=np.float64) / SR
        sig = (np.sin(2.0 * math.pi * 1760.0 * tt) + 0.35 * np.sin(2.0 * math.pi * 3520.0 * tt)) * np.exp(-14.0 * tt)
        self._mix(t0, sig * amp, pan)

    def rev_up(self, t0: float, dur: float = 1.05, pan: float = -0.35, amp: float = 0.24):
        """Cartoon feet-spinning / fin-whirring anticipation wind-up!"""
        n_s = int(dur * SR)
        tt = np.arange(n_s, dtype=np.float64) / SR
        u = tt / dur
        rate = 14.0 + 34.0 * (u ** 1.6)
        phase = 2.0 * math.pi * np.cumsum(rate) / SR
        pulse = np.maximum(0.0, np.sin(phase)) ** 3.0
        tone = np.sin(2.0 * math.pi * (180.0 + 320.0 * u) * tt)
        env = np.minimum(1.0, u * 4.0) * (0.45 + 0.55 * u)
        self._mix(t0, pulse * tone * env * amp, pan)

    def rocket_zoom(self, t0: float, dur: float = 0.62, amp: float = 0.34):
        """Fast left-to-right stereo cartoon ZZZOOOM whoosh!"""
        n_s = int(dur * SR)
        tt = np.arange(n_s, dtype=np.float64) / SR
        u = tt / dur
        wn = self.rng.standard_normal(n_s)
        freqs = np.fft.rfftfreq(n_s, 1.0 / SR)
        filt = (1.0 / (1.0 + (freqs / 1500.0) ** 2)) * (freqs / (freqs + 220.0))
        air = np.fft.irfft(np.fft.rfft(wn) * filt, n=n_s)
        air /= max(np.std(air), 1e-6)
        whist = np.sin(2.0 * math.pi * np.cumsum(260.0 + 980.0 * (u ** 1.4)) / SR) * 0.45
        env = np.sin(u * math.pi) ** 0.7
        sig = (air * 0.65 + whist) * env * amp
        # Stereo sweep from left (-0.75) to right (+0.75)
        s0 = int(t0 * SR)
        length = min(n_s, self.n - s0)
        if s0 >= 0 and length > 0:
            pan_arr = np.linspace(-0.75, 0.75, length)
            ang = (pan_arr + 1.0) * (math.pi * 0.25)
            self.out_l[s0 : s0 + length] += sig[:length] * np.cos(ang)
            self.out_r[s0 : s0 + length] += sig[:length] * np.sin(ang)

    def glass_bonk_boing(self, t0: float, pan: float = 0.65, amp: float = 0.52):
        """Classic Three Stooges / Tom & Jerry hollow glass DOINK-BONK + spring boing!"""
        tt = np.arange(int(0.75 * SR), dtype=np.float64) / SR
        # 1. Hollow coconut/glass impact thud
        bonk = (
            np.sin(2.0 * math.pi * (340.0 * np.exp(-9.0 * tt) + 125.0) * tt) * np.exp(-22.0 * tt) * 0.9
            + np.sin(2.0 * math.pi * 890.0 * tt) * np.exp(-38.0 * tt) * 0.45
            + self.rng.standard_normal(len(tt)) * np.exp(-110.0 * tt) * 0.35
        )
        # 2. Elastic wobble spring (boioioing!)
        boing_f = 155.0 + 85.0 * np.exp(-3.2 * tt) * np.sin(2.0 * math.pi * 11.5 * tt)
        boing_ph = 2.0 * math.pi * np.cumsum(boing_f) / SR
        boing = np.sin(boing_ph) * np.minimum(1.0, tt / 0.02) * np.exp(-4.2 * tt) * 0.42
        self._mix(t0, (bonk + boing) * amp, pan)

    def dizzy_twinkles(self, t0: float, dur: float = 1.9, pan: float = 0.55, amp: float = 0.13):
        """Gentle sparkling dizzy-star twinkles orbiting Pip's head."""
        cur = t0
        for idx in range(7):
            tt = np.arange(int(0.14 * SR), dtype=np.float64) / SR
            f = 1280.0 + (idx % 3) * 290.0
            sig = np.sin(2.0 * math.pi * f * tt) * np.exp(-28.0 * tt) * amp
            self._mix(cur, sig, pan + math.sin(idx * 1.4) * 0.18)
            cur += dur / 7.0

    def gulp(self, t0: float, pan: float = 0.0, amp: float = 0.40):
        """Satisfied cartoon GLOMP swallow!"""
        tt = np.arange(int(0.24 * SR), dtype=np.float64) / SR
        freq = 180.0 + 360.0 * np.sin(np.minimum(1.0, tt / 0.18) * math.pi)
        ph = 2.0 * math.pi * np.cumsum(freq) / SR
        env = np.minimum(1.0, tt / 0.015) * np.exp(-16.0 * tt)
        self._mix(t0, np.sin(ph) * env * amp, pan)

    def tiny_bubble(self, t0: float, pitch: float = 480.0, pan: float = 0.0, amp: float = 0.24):
        """Deadpan single defeated '...bloop.' bubble."""
        tt = np.arange(int(0.09 * SR), dtype=np.float64) / SR
        freq = pitch * np.exp(6.2 * tt)
        ph = 2.0 * math.pi * np.cumsum(freq) / SR
        env = np.minimum(1.0, tt / 0.005) * np.exp(-46.0 * tt)
        self._mix(t0, np.sin(ph) * env * amp, pan)

    def blink_tick(self, t0: float, pan: float = 0.0, amp: float = 0.12):
        """Subtle crisp cartoon eyelid blink-tick."""
        tt = np.arange(int(0.025 * SR), dtype=np.float64) / SR
        sig = np.sin(2.0 * math.pi * 920.0 * tt) * np.exp(-160.0 * tt) * amp
        self._mix(t0, sig, pan)

    def boing_spring(self, t0: float, base_f: float = 190.0, pan: float = 0.0, amp: float = 0.34):
        """Elastic cartoon spring BOING (kelp snap, trampoline bounce, belly bounce!)."""
        tt = np.arange(int(0.52 * SR), dtype=np.float64) / SR
        freq = base_f + 120.0 * np.exp(-3.6 * tt) * np.sin(2.0 * math.pi * 13.0 * tt)
        ph = 2.0 * math.pi * np.cumsum(freq) / SR
        sig = np.sin(ph) * np.minimum(1.0, tt / 0.01) * np.exp(-5.0 * tt)
        self._mix(t0, sig * amp, pan)

    def zap_buzz(self, t0: float, dur: float = 0.34, pan: float = 0.0, amp: float = 0.30):
        """Playful cartoon static electric BZZZT! (Zap the Jellyfish)."""
        tt = np.arange(int(dur * SR), dtype=np.float64) / SR
        saw = np.sign(np.sin(2.0 * math.pi * (145.0 + 45.0 * np.sin(2.0 * math.pi * 22.0 * tt)) * tt))
        crackle = self.rng.standard_normal(len(tt)) * 0.45
        env = np.minimum(1.0, tt / 0.015) * np.minimum(1.0, (dur - tt) / 0.04)
        self._mix(t0, (saw * 0.45 + crackle) * env * amp, pan)

    def snore_blub(self, t0: float, dur: float = 0.85, pan: float = 0.0, amp: float = 0.30):
        """Deep comical underwater bubble-snore rumble!"""
        tt = np.arange(int(dur * SR), dtype=np.float64) / SR
        u = tt / dur
        mod = 0.55 + 0.45 * np.sin(2.0 * math.pi * 16.0 * tt)
        freq = 92.0 + 38.0 * np.sin(u * math.pi)
        ph = 2.0 * math.pi * np.cumsum(freq) / SR
        env = np.sin(u * math.pi) ** 0.85
        self._mix(t0, np.sin(ph) * mod * env * amp, pan)

    def bell_ding(self, t0: float, pan: float = 0.4, amp: float = 0.28):
        """Bright Shell Café service-counter bell TING!"""
        tt = np.arange(int(0.55 * SR), dtype=np.float64) / SR
        sig = (np.sin(2.0 * math.pi * 2093.0 * tt) * 0.7 + np.sin(2.0 * math.pi * 4186.0 * tt) * 0.3) * np.exp(-7.5 * tt)
        self._mix(t0, sig * amp, pan)

    def coin_clink(self, t0: float, pan: float = 0.0, amp: float = 0.28):
        """Crisp shiny gold coin metallic clink-ring!"""
        tt = np.arange(int(0.26 * SR), dtype=np.float64) / SR
        sig = (np.sin(2.0 * math.pi * 2640.0 * tt) * 0.65 + np.sin(2.0 * math.pi * 3960.0 * tt) * 0.35) * np.exp(-19.0 * tt)
        self._mix(t0, sig * amp, pan)

    def squeak_wipe(self, t0: float, pan: float = 0.0, amp: float = 0.22):
        """Rubber squeegee window-wipe SQUEAK-SQUEAK!"""
        for si, f0 in enumerate([1120.0, 1420.0]):
            tt = np.arange(int(0.11 * SR), dtype=np.float64) / SR
            freq = f0 * (1.0 + 0.32 * np.sin(tt / 0.11 * math.pi))
            ph = 2.0 * math.pi * np.cumsum(freq) / SR
            env = np.sin(tt / 0.11 * math.pi)
            self._mix(t0 + si * 0.15, np.sin(ph) * env * amp, pan)

    def bubble_pop_big(self, t0: float, pan: float = 0.0, amp: float = 0.42):
        """Big satisfying cartoon POP! (giant bubble burst / champagne cork)."""
        tt = np.arange(int(0.11 * SR), dtype=np.float64) / SR
        freq = 160.0 * np.exp(12.0 * tt)
        ph = 2.0 * math.pi * np.cumsum(freq) / SR
        sig = (np.sin(ph) * np.exp(-38.0 * tt) + self.rng.standard_normal(len(tt)) * np.exp(-90.0 * tt) * 0.4)
        self._mix(t0, sig * amp, pan)

    def write_wav(self, wav_path: Path):
        fi, fo = int(0.25 * SR), int(0.65 * SR)
        self.out_l[:fi] *= np.linspace(0.0, 1.0, fi)
        self.out_r[:fi] *= np.linspace(0.0, 1.0, fi)
        self.out_l[-fo:] *= np.linspace(1.0, 0.0, fo)
        self.out_r[-fo:] *= np.linspace(1.0, 0.0, fo)

        l = np.tanh(self.out_l * 1.1) * 0.90
        r = np.tanh(self.out_r * 1.1) * 0.90
        interleaved = np.empty(self.n * 2, dtype=np.int16)
        interleaved[0::2] = np.clip(l * 32767.0, -32767, 32767).astype(np.int16)
        interleaved[1::2] = np.clip(r * 32767.0, -32767, 32767).astype(np.int16)
        with wave.open(str(wav_path), "wb") as wf:
            wf.setnchannels(2)
            wf.setsampwidth(2)
            wf.setframerate(SR)
            wf.writeframes(interleaved.tobytes())


# ---------------------------------------------------------------------------
# Reusable Episode Encoder (Zero Narration, Clean Minimalist Stamp, Multi-Beat Previews)
# ---------------------------------------------------------------------------
def encode_comic_episode(
    out_dir: Path,
    filename: str,
    ep_code: str,
    dur_sec: float,
    frame_fn,
    foley: FoleyTimeline,
    preview_beats: dict,
):
    out_dir.mkdir(parents=True, exist_ok=True)
    preview_dir = out_dir / "previews"
    preview_dir.mkdir(parents=True, exist_ok=True)

    mp4_path = out_dir / filename
    wav_path = out_dir / f".tmp_{ep_code}.wav"
    foley.write_wav(wav_path)

    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{W}x{H}", "-pix_fmt", "rgb24", "-r", str(FPS), "-i", "-",
        "-i", str(wav_path),
        "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", str(SR),
        "-movflags", "+faststart", "-shortest",
        str(mp4_path),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    total_frames = int(round(dur_sec * FPS))
    beat_frames = {int(round(bt * FPS)): name for name, bt in preview_beats.items()}

    for fi in range(total_frames):
        t = fi / FPS
        img = frame_fn(t, dur_sec)

        # Tiny minimal series stamp ONLY in the closing 1.6s (zero story narration!)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        stamp_a = base.smooth_window(t, dur_sec - 2.2, dur_sec - 1.6, dur_sec - 0.55, dur_sec - 0.15)
        if stamp_a > 0.02:
            base.draw_centered_text(od, 1610, f"TANK MATES  •  {ep_code}", F_STAMP, (186, 212, 230, int(195 * stamp_a)))

        fade = 1.0
        if t < 0.35:
            fade = t / 0.35
        elif t > dur_sec - 0.65:
            fade = max(0.0, (dur_sec - t) / 0.65)
        if fade < 0.995:
            od.rectangle((0, 0, W, H), fill=(0, 0, 0, int(255 * (1.0 - fade))))

        final_frame = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")
        if fi in beat_frames:
            final_frame.save(preview_dir / f"{beat_frames[fi]}.jpg", quality=92)
        proc.stdin.write(final_frame.tobytes())

    proc.stdin.close()
    rc = proc.wait()
    if wav_path.exists():
        wav_path.unlink()
    if rc != 0:
        raise RuntimeError(f"ffmpeg failed on {filename} (exit {rc})")
    return mp4_path, mp4_path.stat().st_size
