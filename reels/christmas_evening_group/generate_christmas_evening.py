#!/usr/bin/env python3
"""
Pixel Bone, 60 fps Silent Cinema Episode:
"Christmas Evening Together"

A heartwarming 26-second 60 fps vertical HD (1080x1920, silent / no audio track)
Christmas Eve special bringing the entire Pixel Bone group together around the
snowy hearth:
  - Marrow in his tilted crimson Santa hat with real 10-node Verlet silk scarf
  - Silver Woodland Wolf trotting in, doing a happy play-bow, and curling by the fire
  - Crimson-Amber Snow Fox hopping by the twinkling Christmas tree, opening a sparkling
    wrapped gift, and curling snugly by Marrow's boots
  - Great Horned Owl gliding past the Bethlehem Star to perch on Marrow's lantern staff
  - Celestial Moon-Stag shimmering softly in the background pines as a quiet blessing
  - Strictly comma-only captions (zero em-dashes) and NO audio stream (-an)
"""

from __future__ import annotations

import math
import subprocess
from dataclasses import dataclass
from multiprocessing import Pool
from pathlib import Path
from typing import List, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# ---------------------------------------------------------------------------
# Output & Video Configuration (True 60 fps Vertical HD, Silent / No Audio!)
# ---------------------------------------------------------------------------
OUT_DIR = Path(__file__).resolve().parent
PREVIEW_DIR = OUT_DIR / "previews"
W, H = 1080, 1920
FPS = 60
DURATION = 26.0
TOTAL_FRAMES = int(round(DURATION * FPS))

SCALE = W / 320.0  # 3.375 px per logical unit
WORLD_W = 320.0
WORLD_H = H / SCALE  # 568.8889

FONT_SERIF_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
FONT_SANS_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

# Cozy Midnight Christmas OLED Palette
SKY_TOP = (10, 22, 54)
MOON_COL = (240, 248, 255)
STAR_GOLD = (255, 232, 148)
FIRE_OUTER = (244, 118, 46)
FIRE_INNER = (255, 226, 138)
SNOW_COL = (214, 230, 248)
PINE_COL = (52, 98, 86)
RUBY_COL = (232, 72, 76)
EMERALD_COL = (84, 218, 148)
AURORA_TEAL = (72, 214, 184)
AURORA_GOLD = (234, 194, 116)
FOX_FUR = (242, 132, 62)
FOX_HI = (255, 198, 130)
FOX_DARK = (146, 68, 36)
FOX_WHITE = (252, 246, 236)
WOLF_FUR = (204, 224, 244)
WOLF_FAR = (116, 140, 168)
STAG_CYAN = (144, 234, 255)


def ps(s: float) -> float:
    return s * SCALE


def lerp(a: float, b: float, u: float) -> float:
    return a + (b - a) * u


def clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


def smoothstep(u: float) -> float:
    u = clamp(u, 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def smootherstep(u: float) -> float:
    u = clamp(u, 0.0, 1.0)
    return u * u * u * (u * (u * 6.0 - 15.0) + 10.0)


def rgba(rgb: Tuple[int, int, int], a: float) -> Tuple[int, int, int, int]:
    return (rgb[0], rgb[1], rgb[2], int(clamp(a, 0.0, 255.0)))


def quad_pts(p0, p1, p2, steps: int = 14) -> List[Tuple[float, float]]:
    pts = []
    for i in range(steps + 1):
        t = i / steps
        mt = 1.0 - t
        pts.append((
            mt * mt * p0[0] + 2.0 * mt * t * p1[0] + t * t * p2[0],
            mt * mt * p0[1] + 2.0 * mt * t * p1[1] + t * t * p2[1],
        ))
    return pts


def draw_brush_ribbon(
    d: ImageDraw.ImageDraw,
    pts_px: List[Tuple[float, float]],
    widths_px: List[float],
    fill_rgba: Tuple[int, int, int, int],
    edge_rgba: Tuple[int, int, int, int] | None = None,
) -> None:
    n = len(pts_px)
    if n < 2:
        return
    left_side: List[Tuple[float, float]] = []
    right_side: List[Tuple[float, float]] = []
    for i in range(n):
        p_prev = pts_px[max(0, i - 1)]
        p_next = pts_px[min(n - 1, i + 1)]
        dx = p_next[0] - p_prev[0]
        dy = p_next[1] - p_prev[1]
        L = math.hypot(dx, dy)
        if L < 1e-4:
            nx, ny = 0.0, -1.0
        else:
            nx, ny = -dy / L, dx / L
        hw = max(0.35, widths_px[i] * 0.5)
        left_side.append((pts_px[i][0] + nx * hw, pts_px[i][1] + ny * hw))
        right_side.append((pts_px[i][0] - nx * hw, pts_px[i][1] - ny * hw))
    d.polygon(left_side + list(reversed(right_side)), fill=fill_rgba)
    if edge_rgba is not None:
        d.line(left_side, fill=edge_rgba, width=1)


# ---------------------------------------------------------------------------
# Pre-Simulated 60 fps Physics & Group Choreography (1,560 frames)
# ---------------------------------------------------------------------------
@dataclass
class FrameSim:
    fi: int
    t: float
    cam_x: float
    cam_y: float
    cam_zoom: float
    cape_strands: List[List[Tuple[float, float]]]
    # Wolf: (wx, wy, facing, wa, wp, bow, curl)
    wolf: Tuple[float, float, float, float, float, float, float]
    # Fox: (wx, wy, facing, wa, wp, hop, curl)
    fox: Tuple[float, float, float, float, float, float, float]
    # Owl: (ox, oy, perched_u, flap)
    owl: Tuple[float, float, float, float]
    gift_open_u: float
    toast_u: float
    stag_alpha: float
    aurora_u: float


def simulate_timeline() -> List[FrameSim]:
    gy = 434.0
    knight_x = 108.0
    dt = 1.0 / FPS

    n_nodes = 10
    seg_len = 3.4
    strands_curr = [[(knight_x - 3.0 - i * seg_len, gy - 30.0 + i * 2.0) for i in range(n_nodes)] for _ in range(3)]
    strands_prev = [list(s) for s in strands_curr]

    cam_x, cam_y, cam_zoom = 0.0, 0.0, 1.0
    frames: List[FrameSim] = []

    perch_x, perch_y = knight_x - 22.0, gy - 47.0

    for fi in range(TOTAL_FRAMES):
        t = fi * dt

        # Living cinema camera: cozy warm opening -> gentle push-in on group gift & toast -> wide snowy family portrait!
        if t < 13.0:
            u = smootherstep(t / 13.0)
            tx, ty, tz = lerp(-2.0, 4.0, u), lerp(2.0, -2.0, u), lerp(1.02, 1.08, u)
        elif t < 19.5:
            u = smootherstep((t - 13.0) / 6.5)
            tx, ty, tz = lerp(4.0, 2.0, u), lerp(-2.0, -4.0, u), lerp(1.08, 1.05, u)
        else:
            u = smootherstep(clamp((t - 19.5) / 5.0, 0.0, 1.0))
            tx, ty, tz = lerp(2.0, 0.0, u), lerp(-4.0, -8.0, u), lerp(1.05, 0.94, u)

        cam_x += (tx - cam_x) * (1.0 - math.exp(-dt * 2.8))
        cam_y += (ty - cam_y) * (1.0 - math.exp(-dt * 2.8))
        cam_zoom += (tz - cam_zoom) * (1.0 - math.exp(-dt * 2.4))
        bx = math.sin(t * 0.62) * 0.9
        by = math.cos(t * 0.48) * 1.0

        # Verlet scarlet scarf/cape
        breath = math.sin(t * 2.0) * 0.8
        hip_y = gy - 9.5
        sh_x_a = knight_x - 2.0
        sh_y_a = hip_y - 21.0 - breath
        wind_x = -18.0 - math.sin(t * 1.2) * 8.0

        for si in range(3):
            curr, prev = strands_curr[si], strands_prev[si]
            anchor = (sh_x_a - si * 0.7, sh_y_a + 1.6 + si * 1.5)
            curr[0] = anchor
            prev[0] = anchor
            grav = 74.0 + si * 9.0
            for i in range(1, n_nodes):
                cx, cy = curr[i]
                px0, py0 = prev[i]
                vx, vy = (cx - px0) * 0.945, (cy - py0) * 0.945
                flut = math.sin(t * (4.8 + si * 0.9) - i * 0.7) * 9.5
                nx = cx + vx + (wind_x - si * 4.0) * dt * dt * 7.2
                ny = cy + vy + (grav + flut) * dt * dt * 4.8
                if ny > gy + 2.0:
                    ny = gy + 2.0
                prev[i] = (cx, cy)
                curr[i] = (nx, ny)
            s_len = seg_len * (1.0 + si * 0.08)
            for _ in range(4):
                curr[0] = anchor
                for i in range(1, n_nodes):
                    x0, y0 = curr[i - 1]
                    x1, y1 = curr[i]
                    dx, dy = x1 - x0, y1 - y0
                    dist = max(1e-4, math.hypot(dx, dy))
                    diff = (dist - s_len) / dist
                    if i == 1:
                        curr[i] = (x1 - dx * diff, y1 - dy * diff)
                    else:
                        curr[i - 1] = (x0 + dx * diff * 0.35, y0 + dy * diff * 0.35)
                        curr[i] = (x1 - dx * diff * 0.65, y1 - dy * diff * 0.65)

        # 1. Silver Woodland Wolf: trots in from left pines (6.2..9.2) -> playful cat-stretch bow (9.2..12.2)
        #    -> trots cheerfully across to cozy right side of fire (12.2..15.0) -> watches toast & curls peacefully (19.6..26.0)!
        if t < 6.2:
            wolf = (-40.0, gy + 9.0, 1.0, 0.0, 0.0, 0.0, 0.0)
        elif t < 9.2:
            u = smootherstep((t - 6.2) / 3.0)
            wolf = (lerp(-28.0, 56.0, u), gy + 9.0, 1.0, max(0.0, math.sin(u * math.pi)) ** 0.45, t * 7.2, 0.0, 0.0)
        elif t < 12.2:
            u = (t - 9.2) / 3.0
            bow = smoothstep(min(u / 0.28, (1.0 - u) / 0.28))
            wolf = (56.0, gy + 9.0, 1.0, 0.0, 0.0, bow, 0.0)
        elif t < 15.0:
            u = smootherstep((t - 12.2) / 2.8)
            wolf = (lerp(56.0, 208.0, u), gy + 9.0, 1.0, max(0.0, math.sin(u * math.pi)) ** 0.45, t * 7.6, 0.0, 0.0)
        elif t < 19.6:
            # Turns toward fire & Marrow's hot cocoa toast with clean spacing from the gift!
            wolf = (208.0, gy + 9.0, -1.0, 0.0, 0.0, 0.0, 0.0)
        else:
            curl = smootherstep(clamp((t - 19.6) / 1.4, 0.0, 1.0))
            wolf = (208.0, gy + 9.0, -1.0, 0.0, 0.0, 0.0, curl)

        # 2. Crimson-Amber Snow Fox: trots out of right pines near Christmas tree (7.6..10.8) -> joyful snow hop (11.2..12.1)
        #    -> nudges centerpiece gift open (15.0..15.8) -> trots warmly beside Marrow's boots & curls up (18.2..26.0)!
        if t < 7.6:
            fox = (360.0, gy + 9.0, -1.0, 0.0, 0.0, 0.0, 0.0)
        elif t < 10.8:
            u = smootherstep((t - 7.6) / 3.2)
            fox = (lerp(348.0, 260.0, u), gy + 9.0, -1.0, max(0.0, math.sin(u * math.pi)) ** 0.45, t * 7.4, 0.0, 0.0)
        elif t < 13.8:
            hop = math.sin(clamp((t - 11.2) / 0.85, 0.0, 1.0) * math.pi) * 14.0 if 11.2 <= t <= 12.05 else 0.0
            fox = (260.0, gy + 9.0, -1.0, 0.0, 0.0, hop, 0.0)
        elif t < 18.2:
            hop = math.sin(clamp((t - 15.0) / 0.8, 0.0, 1.0) * math.pi) * 10.0 if 15.0 <= t <= 15.8 else 0.0
            fox = (260.0, gy + 9.0, -1.0, 0.0, 0.0, hop, 0.0)
        elif t < 20.6:
            u = smootherstep((t - 18.2) / 2.4)
            fox = (lerp(260.0, 146.0, u), gy + 9.0, -1.0, max(0.0, math.sin(u * math.pi)) ** 0.45, t * 7.2, 0.0, 0.0)
        else:
            curl = smootherstep(clamp((t - 20.6) / 1.3, 0.0, 1.0))
            fox = (146.0, gy + 9.0, -1.0, 0.0, 0.0, 0.0, curl)

        # 3. Great Horned Owl: swoops gracefully below the caption band (9.5..13.3) -> perches calmly on Marrow's lantern hook!
        if t < 9.5:
            owl = (360.0, 256.0, 0.0, 0.0)
        elif t < 13.3:
            u = smootherstep((t - 9.5) / 3.8)
            ox = lerp(342.0, perch_x, u)
            oy = lerp(262.0, perch_y, u) - math.sin(u * math.pi) * 24.0
            owl = (ox, oy, 0.0, math.sin(t * 7.2) * (1.0 - u * 0.5))
        else:
            pu = smootherstep(clamp((t - 13.3) / 0.6, 0.0, 1.0))
            owl = (perch_x, perch_y, pu, 0.0)

        gift_open_u = smootherstep(clamp((t - 15.1) / 0.65, 0.0, 1.0))
        toast_u = smootherstep(clamp((t - 14.2) / 1.2, 0.0, 1.0))
        stag_alpha = smootherstep(clamp((t - 19.8) / 2.4, 0.0, 1.0)) * 0.58
        aurora_u = 0.35 + 0.65 * smootherstep(clamp((t - 14.5) / 4.5, 0.0, 1.0))

        frames.append(FrameSim(
            fi=fi, t=t,
            cam_x=cam_x + bx, cam_y=cam_y + by, cam_zoom=cam_zoom,
            cape_strands=[list(s) for s in strands_curr],
            wolf=wolf, fox=fox, owl=owl,
            gift_open_u=gift_open_u, toast_u=toast_u,
            stag_alpha=stag_alpha, aurora_u=aurora_u,
        ))
    return frames


# ---------------------------------------------------------------------------
# 60 fps Silent Cinema Renderer, The Whole Group on Christmas Evening!
# ---------------------------------------------------------------------------
class ChristmasGroupRenderer:
    def __init__(self):
        self.gy = 434.0
        self.knight_x = 108.0
        self.fire_x = 174.0
        self.fire_y = self.gy + 2.0
        self.rng = np.random.default_rng(20261224)

        self.font_pill = ImageFont.truetype(FONT_SANS_BOLD, 30)
        self.font_title = ImageFont.truetype(FONT_SERIF_BOLD, 42)
        self.font_caption = ImageFont.truetype(FONT_SERIF_BOLD, 48)

        y_arr = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
        sky_w = np.clip(1.0 - y_arr / 0.68, 0.0, 1.0) ** 1.5
        sky_rgb = np.zeros((H, W, 3), dtype=np.uint8)
        for c in range(3):
            sky_rgb[:, :, c] = np.clip(SKY_TOP[c] * sky_w, 0, 255).astype(np.uint8)
        self.sky_base = Image.fromarray(sky_rgb, mode="RGB").convert("RGBA")

        self.stars = [
            (
                float(self.rng.uniform(-20, 350)),
                float(self.rng.uniform(16, 275)),
                float(self.rng.uniform(0.65, 1.75)),
                float(self.rng.uniform(0, 6.28)),
                float(self.rng.uniform(1.0, 2.7)),
            )
            for _ in range(74)
        ]

        self.snowflakes = [
            (
                float(self.rng.uniform(0, WORLD_W)),
                float(self.rng.uniform(0, WORLD_H)),
                float(self.rng.uniform(11.0, 29.0)),
                float(self.rng.uniform(0.85, 2.35)),
                float(self.rng.uniform(0, 6.28)),
                float(self.rng.uniform(4.0, 13.0)),
            )
            for _ in range(72)
        ]

        self.gift_sparks = [
            (
                float(self.rng.uniform(-1.0, 1.0)),
                float(self.rng.uniform(-1.45, -0.15)),
                float(self.rng.uniform(18.0, 56.0)),
                float(self.rng.uniform(0, 6.28)),
            )
            for _ in range(26)
        ]

        self._gd = None
        self._cam_x = 0.0
        self._cam_y = 0.0
        self._zoom = 1.0

    def _px(self, wx: float) -> float:
        sx = (wx - self._cam_x - WORLD_W * 0.5) * self._zoom + WORLD_W * 0.5
        return sx * SCALE

    def _py(self, wy: float) -> float:
        pivot_y = self.gy - 52.0
        sy = (wy - self._cam_y - pivot_y) * self._zoom + pivot_y
        return sy * SCALE

    def _ps(self, s: float) -> float:
        return s * SCALE * self._zoom

    def _glow_oval(self, wx: float, wy: float, rx: float, ry: float, rgb: Tuple[int, int, int], alpha: float):
        if self._gd is None or alpha <= 1.0 or rx <= 0.1 or ry <= 0.1:
            return
        g = 0.25
        cx, cy = self._px(wx) * g, self._py(wy) * g
        rrx, rry = self._ps(rx) * g, self._ps(ry) * g
        self._gd.ellipse((cx - rrx, cy - rry, cx + rrx, cy + rry), fill=rgba(rgb, alpha))

    def render_frame(self, st: FrameSim) -> Image.Image:
        self._cam_x, self._cam_y, self._zoom = st.cam_x, st.cam_y, st.cam_zoom
        t = st.t

        base = self.sky_base.copy()
        glow = Image.new("RGBA", (W // 4, H // 4), (0, 0, 0, 0))
        self._gd = ImageDraw.Draw(glow, "RGBA")
        overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay, "RGBA")

        flicker = 0.88 + 0.10 * math.sin(t * 5.2) + 0.05 * math.sin(t * 11.4)
        wind = 0.24 + 0.16 * math.sin(t * 0.6)

        # 1. Midnight Sky, Winter Aurora, Radiant Bethlehem Star & Crescent Moon
        self._draw_sky(d, t, st.aurora_u)

        # 2. Frosted Pines, Distant Blessing Moon-Stag & Twinkling Woodland Christmas Tree!
        self._draw_forest_stag_and_christmas_tree(d, t, wind, st.stag_alpha)

        # 3. Snowy Clearing & Warm Golden Firelight Pool
        self._draw_snowy_ground(d, t, flicker)

        # 4. Trail Lantern Staff, Log & Santa-Hatted Marrow (with Verlet Scarf & Hot Cocoa!)
        self._draw_camp_and_marrow(d, st, flicker, wind)

        # 5. Stacked Christmas Presents & Golden Sparkle Reveal under Tree!
        self._draw_presents(d, t, st.gift_open_u)

        # 6. Crackling Christmas Bonfire + Rising Embers
        self._draw_bonfire(d, t, flicker, wind)

        # 7. GROUP COMPANIONS: Silver Woodland Wolf, Crimson Snow Fox & Great Horned Owl!
        self._draw_wolf(d, t, st.wolf)
        self._draw_fox(d, t, st.fox)
        self._draw_owl(d, t, st.owl)

        # 8. Gentle Falling Parallax Snowflakes
        self._draw_snowfall(d, t)

        # 9. Comma-Only Holiday Captions (zero em-dashes!)
        self._draw_typography(d, t)

        glow_soft = glow.filter(ImageFilter.GaussianBlur(radius=9.5)).resize((W, H), Image.Resampling.BILINEAR)
        out = Image.alpha_composite(Image.alpha_composite(base, glow_soft), overlay).convert("RGB")

        fade = clamp(min(t / 0.70, (DURATION - t) / 1.20), 0.0, 1.0)
        if fade < 0.995:
            out = Image.eval(out, lambda v: int(v * fade))
        return out

    # -----------------------------------------------------------------------
    # Winter Sky, Aurora Curtains, Bethlehem Star & Crescent Moon
    # -----------------------------------------------------------------------
    def _draw_sky(self, d: ImageDraw.ImageDraw, t: float, aurora_u: float):
        g = 0.25
        for ci in range(11):
            ax = 30.0 + ci * 28.0 + math.sin(t * 0.42 + ci * 0.65) * 14.0
            ay = 148.0 + math.cos(t * 0.35 + ci * 0.5) * 16.0
            col = AURORA_TEAL if ci % 2 == 0 else AURORA_GOLD
            a = (18.0 + 16.0 * math.sin(t * 0.68 + ci * 0.9)) * aurora_u
            self._gd.ellipse(((ax - 24) * SCALE * g, (ay - 52) * SCALE * g, (ax + 24) * SCALE * g, (ay + 52) * SCALE * g), fill=rgba(col, a))

        for sx, sy, sz, ph, sp in self.stars:
            vx = sx - self._cam_x * 0.14
            if -8 <= vx <= WORLD_W + 8:
                tw = 0.45 + 0.55 * math.sin(t * sp + ph)
                r = ps(sz * 0.58)
                d.ellipse((vx * SCALE - r, sy * SCALE - r, vx * SCALE + r, sy * SCALE + r), fill=rgba(MOON_COL, 55 + 185 * tw))

        # Radiant 4-Point Bethlehem Christmas Star (upper-left sky)
        cx, cy = WORLD_W * 0.24, WORLD_H * 0.175
        pulse = 0.85 + 0.15 * math.sin(t * 2.2)
        self._gd.ellipse(((cx - 34 * pulse) * SCALE * g, (cy - 34 * pulse) * SCALE * g, (cx + 34 * pulse) * SCALE * g, (cy + 34 * pulse) * SCALE * g), fill=rgba(STAR_GOLD, 95 * pulse))
        self._gd.ellipse(((cx - 14 * pulse) * SCALE * g, (cy - 14 * pulse) * SCALE * g, (cx + 14 * pulse) * SCALE * g, (cy + 14 * pulse) * SCALE * g), fill=rgba((255, 252, 232), 165 * pulse))
        rh, rv = 15.0 * pulse, 22.0 * pulse
        d.line([((cx - rh) * SCALE, cy * SCALE), ((cx + rh) * SCALE, cy * SCALE)], fill=rgba((255, 248, 220), 238), width=max(1, int(ps(1.6))))
        d.line([(cx * SCALE, (cy - rv * 0.85) * SCALE), (cx * SCALE, (cy + rv * 1.15) * SCALE)], fill=rgba((255, 248, 220), 238), width=max(1, int(ps(1.6))))
        d.line([((cx - 7 * pulse) * SCALE, (cy - 7 * pulse) * SCALE), ((cx + 7 * pulse) * SCALE, (cy + 7 * pulse) * SCALE)], fill=rgba(STAR_GOLD, 185), width=max(1, int(ps(1.0))))
        d.line([((cx - 7 * pulse) * SCALE, (cy + 7 * pulse) * SCALE), ((cx + 7 * pulse) * SCALE, (cy - 7 * pulse) * SCALE)], fill=rgba(STAR_GOLD, 185), width=max(1, int(ps(1.0))))
        r0 = ps(2.5 * pulse)
        d.ellipse((cx * SCALE - r0, cy * SCALE - r0, cx * SCALE + r0, cy * SCALE + r0), fill=(255, 255, 255, 255))

        # Crescent Moon (upper-right sky)
        mx_u, my_u = WORLD_W * 0.80, WORLD_H * 0.172
        self._gd.ellipse(((mx_u - 38) * SCALE * g, (my_u - 38) * SCALE * g, (mx_u + 38) * SCALE * g, (my_u + 38) * SCALE * g), fill=rgba(MOON_COL, 68))
        self._gd.ellipse(((mx_u - 19) * SCALE * g, (my_u - 19) * SCALE * g, (mx_u + 19) * SCALE * g, (my_u + 19) * SCALE * g), fill=rgba(MOON_COL, 106))
        mx, my, mr = mx_u * SCALE, my_u * SCALE, ps(14.0)
        pts = [(mx + math.cos(math.radians(52.0 + 256.0 * i / 24.0)) * mr, my + math.sin(math.radians(52.0 + 256.0 * i / 24.0)) * mr) for i in range(25)]
        pts.extend(quad_pts(pts[-1], (mx - mr * 0.42, my), pts[0], 16)[1:-1])
        d.polygon(pts, fill=rgba(MOON_COL, 248))

    # -----------------------------------------------------------------------
    # Frosted Pines, Distant Blessing Moon-Stag & Woodland Christmas Tree
    # -----------------------------------------------------------------------
    def _draw_forest_stag_and_christmas_tree(self, d: ImageDraw.ImageDraw, t: float, wind: float, stag_a: float):
        gy = self.gy
        sway = math.sin(t * 0.9) * 1.8 + wind * 2.2

        # Background snowy pine treeline
        for bx, bh in [(14, 148), (44, 120), (304, 134)]:
            tx, ty = bx + sway * 0.6, gy - bh
            d.line([(self._px(bx), self._py(gy + 4)), (self._px(tx), self._py(ty))], fill=(64, 102, 98, 175), width=max(1, int(self._ps(1.5))))
            for b in range(5):
                fr = 0.22 + b * 0.16
                rx, ry = lerp(bx, tx, fr), lerp(gy, ty, fr)
                sp = (1.0 - fr * 0.72) * 23.0
                d.line([(self._px(rx - sp), self._py(ry + 11)), (self._px(rx), self._py(ry)), (self._px(rx + sp), self._py(ry + 11))], fill=rgba(PINE_COL, 185), width=max(1, int(self._ps(1.15))))
                d.line([(self._px(rx - sp * 0.65), self._py(ry + 7.2)), (self._px(rx), self._py(ry - 0.6)), (self._px(rx + sp * 0.65), self._py(ry + 7.2))], fill=rgba(SNOW_COL, 125), width=max(1, int(self._ps(0.95))))

        # Subtle Shimmering Celestial Moon-Stag blessing the gathering from behind the misty pines in Act 4!
        if stag_a > 0.02:
            sx, sy = 48.0, gy - 8.0
            self._glow_oval(sx, sy - 42.0, 26.0, 30.0, STAG_CYAN, 58 * stag_a)
            self._glow_oval(sx + 6.0, sy - 64.0, 20.0, 18.0, STAR_GOLD, 65 * stag_a)
            # Ethereal distant deer silhouette & glowing antler crown
            d.line([(self._px(sx - 10), self._py(sy)), (self._px(sx - 10), self._py(sy - 26)), (self._px(sx + 10), self._py(sy - 28)), (self._px(sx + 10), self._py(sy))], fill=rgba(STAG_CYAN, 145 * stag_a), width=max(1, int(self._ps(1.4))))
            d.line([(self._px(sx + 8), self._py(sy - 28)), (self._px(sx + 14), self._py(sy - 48)), (self._px(sx + 21), self._py(sy - 45))], fill=rgba(STAG_CYAN, 175 * stag_a), width=max(1, int(self._ps(2.2))))
            for dx0, dy0, dx1, dy1 in [(12, -50, 4, -68), (12, -50, 18, -70), (8, -59, 0, -64), (15, -60, 23, -64)]:
                d.line([(self._px(sx + dx0), self._py(sy + dy0)), (self._px(sx + dx1), self._py(sy + dy1))], fill=rgba(STAR_GOLD, 210 * stag_a), width=max(1, int(self._ps(1.2))))

        # Centerpiece Woodland Christmas Pine (x=276)!
        cx, th = 276.0, 138.0
        top_x, top_y = cx + sway * 0.4, gy - th
        d.line([(self._px(cx), self._py(gy + 4)), (self._px(top_x), self._py(top_y + 10))], fill=(116, 86, 66, 225), width=max(1, int(self._ps(2.6))))
        for b in range(5):
            fr = 0.18 + b * 0.17
            rx, ry = lerp(cx, top_x, fr), lerp(gy, top_y, fr)
            sp = (1.0 - fr * 0.76) * 34.0
            pts = [(self._px(rx - sp), self._py(ry + 14)), (self._px(rx), self._py(ry - 2)), (self._px(rx + sp), self._py(ry + 14))]
            d.polygon(pts, fill=(8, 18, 16, 235))
            d.line(pts, fill=(84, 154, 126, 228), width=max(1, int(self._ps(1.5))))
            d.line([(self._px(rx - sp * 0.7), self._py(ry + 9)), (self._px(rx), self._py(ry - 2.5)), (self._px(rx + sp * 0.7), self._py(ry + 9))], fill=rgba(SNOW_COL, 168), width=max(1, int(self._ps(1.0))))

        # Twinkling Garland Ornaments + Glowing Star Topper!
        boost = 0.8 + 0.3 * smoothstep((t - 15.0) / 3.0)
        for idx, (fr, xoff, col) in enumerate([
            (0.24, -15.0, RUBY_COL), (0.26, 13.0, STAR_GOLD), (0.30, 0.0, EMERALD_COL),
            (0.42, -11.0, STAR_GOLD), (0.45, 9.5, RUBY_COL),
            (0.58, -7.5, EMERALD_COL), (0.61, 7.5, STAR_GOLD),
            (0.76, -3.5, RUBY_COL), (0.78, 4.0, STAR_GOLD),
        ]):
            ox = lerp(cx, top_x, fr) + xoff
            oy = lerp(gy, top_y, fr) + 8.0
            tw = (0.55 + 0.45 * math.sin(t * 3.1 + idx * 1.4)) * boost
            self._glow_oval(ox, oy, 8.8, 8.8, col, 135 * tw)
            r = self._ps(1.85)
            d.ellipse((self._px(ox) - r, self._py(oy) - r, self._px(ox) + r, self._py(oy) + r), fill=rgba(col, 245))
            r2 = self._ps(0.75)
            d.ellipse((self._px(ox) - r2, self._py(oy) - r2, self._px(ox) + r2, self._py(oy) + r2), fill=(255, 255, 255, int(238 * tw)))

        st_p = (0.85 + 0.15 * math.sin(t * 2.8)) * boost
        self._glow_oval(top_x, top_y - 3.0, 15.0 * st_p, 15.0 * st_p, STAR_GOLD, 175)
        d.line([(self._px(top_x - 6), self._py(top_y - 3)), (self._px(top_x + 6), self._py(top_y - 3))], fill=(255, 250, 224, 252), width=max(1, int(self._ps(1.6))))
        d.line([(self._px(top_x), self._py(top_y - 9.5)), (self._px(top_x), self._py(top_y + 3.5))], fill=(255, 250, 224, 252), width=max(1, int(self._ps(1.6))))

    def _draw_snowy_ground(self, d: ImageDraw.ImageDraw, t: float, flicker: float):
        gy = self.gy
        self._glow_oval(160.0, gy + 12.0, 165.0, 34.0, (96, 138, 186), 62)
        self._glow_oval(self.fire_x, gy + 4.0, 112.0 * flicker, 28.0 * flicker, FIRE_OUTER, 94 * flicker)
        self._glow_oval(self.fire_x, gy + 3.0, 58.0 * flicker, 16.0 * flicker, FIRE_INNER, 88 * flicker)
        d.line(quad_pts((self._px(-30), self._py(gy + 3)), (self._px(160), self._py(gy - 5)), (self._px(360), self._py(gy + 3)), 24), fill=rgba(SNOW_COL, 218), width=max(1, int(self._ps(1.65))))

    # -----------------------------------------------------------------------
    # Camp Props & Santa-Hatted Marrow with Verlet Scarf & Hot Cocoa!
    # -----------------------------------------------------------------------
    def _draw_camp_and_marrow(self, d: ImageDraw.ImageDraw, st: FrameSim, flicker: float, wind: float):
        gy = self.gy
        kx = self.knight_x
        t = st.t

        # Trail lantern staff (Owl perches cleanly right on top hook at (kx-22, gy-47)!)
        d.line([(self._px(kx - 16), self._py(gy + 4)), (self._px(kx - 22), self._py(gy - 44))], fill=(148, 128, 108, 225), width=max(1, int(self._ps(1.6))))
        d.line(quad_pts((self._px(kx - 22), self._py(gy - 44)), (self._px(kx - 16), self._py(gy - 50)), (self._px(kx - 12), self._py(gy - 41)), 8), fill=(168, 146, 124, 225), width=max(1, int(self._ps(1.4))))
        lan_x, lan_y = kx - 12.0, gy - 36.0
        self._glow_oval(lan_x, lan_y, 17.0, 17.0, FIRE_INNER, 115 * flicker)
        d.rounded_rectangle((self._px(lan_x - 3.6), self._py(lan_y - 4.4), self._px(lan_x + 3.6), self._py(lan_y + 4.4)), radius=max(1, int(self._ps(1.4))), fill=(10, 9, 10, 240), outline=rgba(FIRE_INNER, 238), width=max(1, int(self._ps(1.3))))
        d.ellipse((self._px(lan_x - 1.5), self._py(lan_y - 1.5), self._px(lan_x + 1.5), self._py(lan_y + 1.5)), fill=(255, 250, 224, 248))

        # Sitting log
        d.rounded_rectangle((self._px(kx - 20), self._py(gy - 6.5), self._px(kx + 18), self._py(gy + 5.5)), radius=max(1, int(self._ps(3.8))), fill=(8, 8, 10, 246), outline=(176, 134, 96, 238), width=max(1, int(self._ps(1.45))))
        d.ellipse((self._px(kx + 12), self._py(gy - 6.0), self._px(kx + 20), self._py(gy + 5.0)), fill=(10, 9, 10, 246), outline=(218, 178, 126, 235), width=max(1, int(self._ps(1.3))))

        edge_col = (196, 214, 234, 246)
        dim_edge = (116, 134, 158, 218)
        trim_col = (232, 196, 134, 240)
        fire_rim = rgba(FIRE_INNER, 218 * flicker)
        eye_col = (255, 224, 132, 255)
        happy = (t >= 10.2)

        breath = math.sin(t * 2.0) * 0.85
        hip_x, hip_y = kx, gy - 9.5
        sh_x, sh_y = hip_x + 2.0, hip_y - 21.0 - breath

        # 10-Node Verlet Scarlet Scarf/Cape!
        for strand, fill_c, w_max in zip(st.cape_strands, [rgba((252, 150, 126), 238), rgba(RUBY_COL, 230), rgba(STAR_GOLD, 208)], [4.0, 3.4, 2.6]):
            pts_px = [(self._px(x), self._py(y)) for x, y in strand]
            n = len(pts_px)
            ws = [self._ps(w_max * (0.45 + 0.55 * math.sin((i / (n - 1)) * math.pi * 0.85)) * (1.0 - 0.55 * (i / (n - 1)))) for i in range(n)]
            draw_brush_ribbon(d, pts_px, ws, fill_c)

        # Seated legs
        for side, ox, col in [(-1, 6.0, dim_edge), (1, 10.0, edge_col)]:
            kn = (hip_x + ox, hip_y + 2.0)
            ft = (hip_x + ox + 1.5, gy + 3.5)
            self._draw_limb(d, (hip_x + side * 1.5, hip_y), kn, 2.3, 1.9, col, dim_edge)
            self._draw_limb(d, kn, ft, 1.9, 2.1, col, dim_edge)
            d.rounded_rectangle((self._px(ft[0] - 2.8), self._py(ft[1] - 3.6), self._px(ft[0] + 5.0), self._py(ft[1] + 0.8)), radius=max(1, int(self._ps(1.4))), fill=(6, 8, 12, 248), outline=col, width=max(1, int(self._ps(1.3))))

        # Far arm
        l_el, l_hn = (sh_x + 7.5, sh_y + 9.0), (sh_x + 15.5, sh_y + 9.5)
        self._draw_limb(d, (sh_x + 2.5, sh_y + 2.5), l_el, 2.0, 1.7, dim_edge, dim_edge)
        self._draw_limb(d, l_el, l_hn, 1.7, 2.0, edge_col, dim_edge)

        # Torso + glowing ribs & warm heart
        torso = [(self._px(sh_x - 5.2), self._py(sh_y + 1.2)), (self._px(sh_x + 6.0), self._py(sh_y + 1.6)), (self._px(hip_x + 4.8), self._py(hip_y)), (self._px(hip_x - 4.6), self._py(hip_y))]
        d.polygon(torso, fill=(6, 8, 12, 246))
        d.line(torso + [torso[0]], fill=edge_col, width=max(1, int(self._ps(1.5))))
        hx_c, hy_c = lerp(hip_x, sh_x, 0.56) + 2.0, lerp(hip_y, sh_y, 0.56)
        self._glow_oval(hx_c, hy_c, 9.0, 9.0, FIRE_INNER, 122)
        for ri in range(3):
            ry = sh_y + 5.0 + ri * 3.6
            d.line([(self._px(hx_c - 3.6), self._py(ry)), (self._px(hx_c + 3.6), self._py(ry))], fill=(238, 230, 214, 228), width=max(1, int(self._ps(1.25))))
        d.ellipse((self._px(hx_c - 1.8), self._py(hy_c - 1.8), self._px(hx_c + 1.8), self._py(hy_c + 1.8)), fill=rgba(FIRE_INNER, 248))

        # Near arm lifting steaming ruby hot cocoa mug!
        tu = st.toast_u
        r_el = (sh_x + 5.2, lerp(sh_y + 9.5, sh_y + 5.0, tu))
        r_hn = (sh_x + 14.2 + tu * 3.0, lerp(sh_y + 9.5, sh_y - 3.5, tu))
        self._draw_limb(d, (sh_x - 2.5, sh_y + 2.2), r_el, 2.2, 1.85, edge_col, dim_edge)
        self._draw_limb(d, r_el, r_hn, 1.85, 2.1, edge_col, dim_edge)
        d.rounded_rectangle((self._px(sh_x - 6.8), self._py(sh_y - 1.5), self._px(sh_x + 2.6), self._py(sh_y + 5.6)), radius=max(1, int(self._ps(3.5))), fill=(6, 8, 12, 248), outline=edge_col, width=max(1, int(self._ps(1.45))))

        if tu > 0.15:
            mx_m, my_m = r_hn[0] + 3.0, r_hn[1] - 1.5
            d.rounded_rectangle((self._px(mx_m - 3.8), self._py(my_m - 4.6), self._px(mx_m + 3.8), self._py(my_m + 4.6)), radius=max(1, int(self._ps(1.4))), fill=(18, 10, 10, int(245 * tu)), outline=rgba(RUBY_COL, 245 * tu), width=max(1, int(self._ps(1.4))))
            d.line(quad_pts((self._px(mx_m - 3.4), self._py(my_m - 4.4)), (self._px(mx_m), self._py(my_m - 7.4)), (self._px(mx_m + 3.4), self._py(my_m - 4.4)), 8), fill=rgba(FOX_WHITE, 248 * tu), width=max(1, int(self._ps(1.5))))
            sw = math.sin(t * 3.5) * 1.8
            d.line(quad_pts((self._px(mx_m), self._py(my_m - 7.5)), (self._px(mx_m + sw), self._py(my_m - 12.5)), (self._px(mx_m - sw * 0.6), self._py(my_m - 17.5)), 8), fill=rgba(SNOW_COL, 148 * tu), width=max(1, int(self._ps(1.0))))

        # 3/4 Knight Helmet + Expressive Crescent Eyes + Festive Santa Hat!
        hx, hy = sh_x + 1.4, sh_y - 10.4
        helm = [(self._px(hx - 5.4), self._py(hy + 7.4)), (self._px(hx - 8.2), self._py(hy + 1.0)), (self._px(hx - 7.0), self._py(hy - 5.5)), (self._px(hx - 1.0), self._py(hy - 9.8)), (self._px(hx + 6.4), self._py(hy - 5.8)), (self._px(hx + 9.8), self._py(hy - 0.8)), (self._px(hx + 6.4), self._py(hy + 6.2)), (self._px(hx - 0.2), self._py(hy + 8.6))]
        d.polygon(helm, fill=(6, 8, 12, 250))
        d.line(helm + [helm[0]], fill=edge_col, width=max(1, int(self._ps(1.5))))
        d.line([helm[4], helm[5], helm[6]], fill=fire_rim, width=max(1, int(self._ps(1.65))))
        d.line([(self._px(hx - 0.8), self._py(hy - 0.9)), (self._px(hx + 8.6), self._py(hy - 0.9))], fill=trim_col, width=max(1, int(self._ps(1.1))))

        bc = t % 4.2
        blink = math.sin(((bc - 3.95) / 0.25) * math.pi) if bc > 3.95 else 0.0
        open_y = clamp(1.0 - blink, 0.1, 1.0)
        for ex, erx in [(2.2, 1.85), (6.0, 1.22)]:
            self._glow_oval(hx + ex, hy - 0.8, 4.0, 4.0, FIRE_INNER, 130 * open_y)
            if open_y <= 0.25:
                d.line(quad_pts((self._px(hx + ex - erx), self._py(hy - 0.8)), (self._px(hx + ex), self._py(hy - 0.2)), (self._px(hx + ex + erx), self._py(hy - 0.8)), 8), fill=eye_col, width=max(1, int(self._ps(1.4))))
            elif happy:
                d.line(quad_pts((self._px(hx + ex - erx), self._py(hy - 0.3)), (self._px(hx + ex), self._py(hy - 2.3 * open_y)), (self._px(hx + ex + erx), self._py(hy - 0.3)), 8), fill=eye_col, width=max(1, int(self._ps(1.65))))
            else:
                d.ellipse((self._px(hx + ex - erx), self._py(hy - 2.2 * open_y), self._px(hx + ex + erx), self._py(hy + 0.6 * open_y)), fill=eye_col)

        # Festive Tilted Santa Hat with Fluffy White Pom-Pom!
        wob = math.sin(t * 2.2) * 1.4 + wind * 2.0
        hat_top = (hx - 5.5 - wob * 0.4, hy - 19.5)
        hat_tip = (hx - 15.5 - wob, hy - 11.0 + math.sin(t * 2.2) * 1.2)
        hl = quad_pts((self._px(hx - 7.5), self._py(hy - 6.0)), (self._px(hx - 10.5), self._py(hy - 17.5)), (self._px(hat_top[0]), self._py(hat_top[1])), 10)
        hr = quad_pts((self._px(hat_top[0]), self._py(hat_top[1])), (self._px(hx + 3.0), self._py(hy - 16.0)), (self._px(hx + 6.8), self._py(hy - 5.5)), 10)
        d.polygon(hl + hr, fill=(148, 28, 36, 245))
        d.line(hl + hr, fill=rgba(RUBY_COL, 250), width=max(1, int(self._ps(1.5))))
        d.line(quad_pts((self._px(hat_top[0]), self._py(hat_top[1])), (self._px(hx - 13.0 - wob * 0.6), self._py(hy - 17.5)), (self._px(hat_tip[0]), self._py(hat_tip[1])), 10), fill=rgba(RUBY_COL, 250), width=max(1, int(self._ps(3.6))))
        self._glow_oval(hat_tip[0], hat_tip[1], 5.0, 5.0, FOX_WHITE, 85)
        d.ellipse((self._px(hat_tip[0] - 2.8), self._py(hat_tip[1] - 2.8), self._px(hat_tip[0] + 2.8), self._py(hat_tip[1] + 2.8)), fill=rgba(FOX_WHITE, 250))
        d.line(quad_pts((self._px(hx - 8.2), self._py(hy - 5.6)), (self._px(hx - 0.5), self._py(hy - 8.6)), (self._px(hx + 7.4), self._py(hy - 5.2)), 10), fill=rgba(FOX_WHITE, 250), width=max(1, int(self._ps(3.4))))

    def _draw_limb(self, d: ImageDraw.ImageDraw, p0, p1, w0, w1, c_hi, c_lo):
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dy)
        if L < 0.4:
            return
        nx, ny = -dy / L, dx / L
        poly = [(self._px(p0[0] + nx * w0), self._py(p0[1] + ny * w0)), (self._px(p1[0] + nx * w1), self._py(p1[1] + ny * w1)), (self._px(p1[0] - nx * w1), self._py(p1[1] - ny * w1)), (self._px(p0[0] - nx * w0), self._py(p0[1] - ny * w0))]
        d.polygon(poly, fill=(6, 8, 12, 244))
        d.line([poly[0], poly[1]], fill=c_hi, width=max(1, int(self._ps(1.3))))
        d.line([poly[3], poly[2]], fill=c_lo, width=max(1, int(self._ps(1.1))))

    # -----------------------------------------------------------------------
    # Wrapped Christmas Gifts & Golden Starlight Sparkle Reveal!
    # -----------------------------------------------------------------------
    def _draw_presents(self, d: ImageDraw.ImageDraw, t: float, opened: float):
        gy = self.gy
        # Two small side presents tucked under the Christmas Tree (x=280, x=291)
        for gx, gw, gh, c_box, c_rib in [(280.0, 4.5, 6.5, EMERALD_COL, STAR_GOLD), (291.0, 4.0, 5.5, RUBY_COL, FOX_WHITE)]:
            d.rounded_rectangle((self._px(gx - gw), self._py(gy - gh + 1.5), self._px(gx + gw), self._py(gy + 1.5)), radius=max(1, int(self._ps(1.0))), fill=(14, 18, 18, 245), outline=rgba(c_box, 235), width=max(1, int(self._ps(1.2))))
            d.line([(self._px(gx), self._py(gy - gh + 1.5)), (self._px(gx), self._py(gy + 1.5))], fill=rgba(c_rib, 235), width=max(1, int(self._ps(1.2))))

        # Centerpiece Ruby-and-Gold Christmas Gift (x=244) opened by the Snow Fox at t=15.1!
        gx, gy_b = 244.0, gy + 1.5
        self._glow_oval(gx, gy_b - 4.0, 12.0 + opened * 12.0, 12.0 + opened * 12.0, STAR_GOLD, 90 + opened * 85)
        d.rounded_rectangle((self._px(gx - 5.5), self._py(gy_b - 7.5), self._px(gx + 5.5), self._py(gy_b + 1.5)), radius=max(1, int(self._ps(1.2))), fill=(36, 10, 14, 246), outline=rgba(RUBY_COL, 248), width=max(1, int(self._ps(1.4))))
        d.line([(self._px(gx), self._py(gy_b - 7.5)), (self._px(gx), self._py(gy_b + 1.5))], fill=rgba(STAR_GOLD, 245), width=max(1, int(self._ps(1.5))))
        d.line([(self._px(gx - 5.5), self._py(gy_b - 3.0)), (self._px(gx + 5.5), self._py(gy_b - 3.0))], fill=rgba(STAR_GOLD, 245), width=max(1, int(self._ps(1.4))))

        # Pop lid gently upward in an arc, then settle it cleanly on the snow beside the gift!
        lid_arc = math.sin(opened * math.pi) * 6.0
        lid_x = gx + opened * 12.5
        lid_bottom = lerp(gy_b - 7.2, gy_b + 1.4, opened) - lid_arc
        d.rounded_rectangle((self._px(lid_x - 6.0), self._py(lid_bottom - 3.0), self._px(lid_x + 6.0), self._py(lid_bottom)), radius=max(1, int(self._ps(1.0))), fill=(48, 14, 18, 246), outline=rgba(STAR_GOLD, 245), width=max(1, int(self._ps(1.25))))
        if opened > 0.1:
            d.ellipse((self._px(gx - 2.6), self._py(gy_b - 9.5), self._px(gx + 2.6), self._py(gy_b - 4.5)), fill=rgba((255, 250, 214), 245 * opened))
        if 15.1 <= t <= 18.4:
            su = (t - 15.1) / 3.3
            for dx, dy, spd, ph in self.gift_sparks:
                sx = gx + dx * spd * su + math.sin(t * 4.0 + ph) * 3.5
                sy = gy_b - 6.0 + dy * spd * su - su * su * 16.0
                fa = max(0.0, 1.0 - su) ** 0.72
                self._glow_oval(sx, sy, 5.5 * fa, 5.5 * fa, STAR_GOLD, 135 * fa)
                r = self._ps(1.3 * fa)
                d.ellipse((self._px(sx) - r, self._py(sy) - r, self._px(sx) + r, self._py(sy) + r), fill=rgba((255, 255, 255), 245 * fa))

    # -----------------------------------------------------------------------
    # Cozy Bonfire + Rising Embers
    # -----------------------------------------------------------------------
    def _draw_bonfire(self, d: ImageDraw.ImageDraw, t: float, flicker: float, wind: float):
        fx, fy = self.fire_x, self.fire_y
        self._glow_oval(fx, fy - 11.0, 26.0 * flicker, 24.0 * flicker, FIRE_OUTER, 98 * flicker)
        self._glow_oval(fx, fy - 9.0, 14.0 * flicker, 15.0 * flicker, FIRE_INNER, 118 * flicker)
        d.line([(self._px(fx - 15), self._py(fy + 2.5)), (self._px(fx + 14), self._py(fy - 2.5))], fill=(124, 88, 64, 240), width=max(1, int(self._ps(3.2))))
        d.line([(self._px(fx - 14), self._py(fy - 2.5)), (self._px(fx + 15), self._py(fy + 2.5))], fill=(104, 72, 52, 240), width=max(1, int(self._ps(3.2))))
        for idx, (wu, hu, col, ph) in enumerate([(12.0, 27.0, FIRE_OUTER, 0.0), (8.0, 20.5, FIRE_INNER, 1.4), (4.2, 13.0, (255, 250, 228), 2.8)]):
            sw = math.sin(t * (3.6 + idx * 0.9) + ph) * (2.2 - idx * 0.4) + wind * 3.5
            fh = hu * flicker
            pl = quad_pts((self._px(fx - wu), self._py(fy)), (self._px(fx - wu * 0.6), self._py(fy - fh * 0.5)), (self._px(fx + sw), self._py(fy - fh)), 10)
            pr = quad_pts((self._px(fx + sw), self._py(fy - fh)), (self._px(fx + wu * 0.6), self._py(fy - fh * 0.5)), (self._px(fx + wu), self._py(fy)), 10)
            d.polygon(pl + pr, fill=rgba(col, 205 if idx == 0 else (228 if idx == 1 else 248)))
        for i in range(14):
            u = (t * 0.30 + i / 14.0) % 1.0
            ex = fx + math.sin(u * 6.0 + i * 1.9) * 10.0 + wind * u * 16.0
            ey = fy - 12.0 - u * 78.0
            fa = math.sin(u * math.pi)
            r = self._ps(1.05 + (i % 3) * 0.35)
            d.ellipse((self._px(ex) - r, self._py(ey) - r, self._px(ex) + r, self._py(ey) + r), fill=rgba(FIRE_INNER, 230 * fa))

    # -----------------------------------------------------------------------
    # Group Companion 1: Silver Woodland Wolf
    # -----------------------------------------------------------------------
    def _draw_wolf(self, d: ImageDraw.ImageDraw, t: float, w_t):
        wx, wy, f, wa, wp, bow, curl = w_t
        if wx < -30.0:
            return
        fur = rgba(WOLF_FUR, 246)
        far = rgba(WOLF_FAR, 218)

        if curl > 0.65:
            a = clamp((curl - 0.65) / 0.35, 0.0, 1.0)
            cx, cy = wx, wy - 4.5
            br = math.sin(t * 1.6) * 0.6
            d.ellipse((self._px(cx - 14.5), self._py(cy - 7.5 - br), self._px(cx + 13.5), self._py(cy + 6.5)), fill=(8, 11, 16, int(248 * a)), outline=rgba(WOLF_FUR, 246 * a), width=max(1, int(self._ps(1.5))))
            d.line(quad_pts((self._px(cx + 12.0), self._py(cy + 1.5)), (self._px(cx + 4.0), self._py(cy + 10.5)), (self._px(cx - 10.5), self._py(cy + 4.5)), 12), fill=rgba(WOLF_FUR, 246 * a), width=max(1, int(self._ps(3.4))))
            d.polygon([(self._px(cx - 10.0), self._py(cy - 6.0)), (self._px(cx - 12.0), self._py(cy - 12.2)), (self._px(cx - 6.0), self._py(cy - 7.2))], fill=(8, 11, 16, int(248 * a)), outline=rgba(WOLF_FUR, 246 * a))
            d.line(quad_pts((self._px(cx - 10.4), self._py(cy - 1.4)), (self._px(cx - 8.4), self._py(cy - 3.2)), (self._px(cx - 6.4), self._py(cy - 1.4)), 8), fill=rgba(STAR_GOLD, 250 * a), width=max(1, int(self._ps(1.35))))
            return

        sh_x, sh_y = wx + f * 7.0, wy - 13.5 + bow * 5.0
        hp_x, hp_y = wx - f * 8.5, wy - 12.0 - bow * 2.0
        for ax, ay, ph_o, is_f, is_near in [
            (hp_x - f * 1.0, hp_y + 2.0, math.pi, False, False),
            (sh_x - f * 1.0, sh_y + 2.2, 0.0, True, False),
            (hp_x + f * 1.0, hp_y + 2.0, 0.0, False, True),
            (sh_x + f * 1.0, sh_y + 2.2, math.pi, True, True),
        ]:
            sw = math.sin(wp + ph_o) * wa
            lift = max(0.0, -math.cos(wp + ph_o)) * wa * 4.5
            px_ft = ax + f * (sw * 7.2 + (6.0 * bow if is_f else 0.0))
            py_ft = wy - lift
            kx = (ax + px_ft) * 0.5 + f * (2.0 if not is_f else -1.4)
            ky = (ay + py_ft) * 0.5
            d.line([(self._px(ax), self._py(ay)), (self._px(kx), self._py(ky)), (self._px(px_ft), self._py(py_ft))], fill=fur if is_near else far, width=max(1, int(self._ps(1.45))))
        wag = math.sin(t * 7.2) * 4.2
        t_pts = quad_pts((self._px(hp_x - f * 3.0), self._py(hp_y)), (self._px(hp_x - f * 12.0), self._py(hp_y - 3.5 + wag * 0.5)), (self._px(hp_x - f * 18.0), self._py(hp_y - 9.0 + wag)), 8)
        draw_brush_ribbon(d, t_pts, [self._ps(lerp(3.2, 0.8, i / 8.0)) for i in range(9)], fur)
        bt = quad_pts((self._px(sh_x + f * 4.5), self._py(sh_y - 3.2)), (self._px(wx), self._py(lerp(sh_y, hp_y, 0.5) - 5.0)), (self._px(hp_x - f * 3.8), self._py(hp_y - 2.0)), 10)
        bb = quad_pts((self._px(hp_x - f * 3.0), self._py(hp_y + 4.0)), (self._px(wx + f * 1.5), self._py(lerp(sh_y, hp_y, 0.5) + 4.4)), (self._px(sh_x + f * 3.8), self._py(sh_y + 5.0)), 10)
        d.polygon(bt + bb, fill=(6, 9, 14, 246))
        d.line(bt + bb + [bt[0]], fill=fur, width=max(1, int(self._ps(1.45))))
        hx, hy = sh_x + f * 7.5, sh_y - 6.2
        hd = [(self._px(hx - f * 4.0), self._py(hy + 3.8)), (self._px(hx - f * 4.4), self._py(hy - 3.8)), (self._px(hx + f * 2.0), self._py(hy - 4.2)), (self._px(hx + f * 8.5), self._py(hy - 0.4)), (self._px(hx + f * 4.8), self._py(hy + 3.4))]
        d.polygon(hd, fill=(6, 9, 14, 248))
        d.line(hd + [hd[0]], fill=fur, width=max(1, int(self._ps(1.4))))
        d.polygon([(self._px(hx - f * 2.4), self._py(hy - 3.8)), (self._px(hx - f * 4.0), self._py(hy - 9.4)), (self._px(hx + f * 0.6), self._py(hy - 4.2))], fill=(6, 9, 14, 245), outline=fur)
        d.line(quad_pts((self._px(hx + f * 0.8), self._py(hy - 0.8)), (self._px(hx + f * 2.4), self._py(hy - 2.3)), (self._px(hx + f * 4.0), self._py(hy - 0.8)), 8), fill=rgba(STAR_GOLD, 255), width=max(1, int(self._ps(1.4))))

    # -----------------------------------------------------------------------
    # Group Companion 2: Crimson-Amber Snow Fox
    # -----------------------------------------------------------------------
    def _draw_fox(self, d: ImageDraw.ImageDraw, t: float, f_t):
        wx, wy, f, wa, wp, hop, curl = f_t
        if wx > 350.0:
            return
        if curl > 0.65:
            a = clamp((curl - 0.65) / 0.35, 0.0, 1.0)
            cx, cy = wx, wy - 4.5
            br = math.sin(t * 1.8) * 0.6
            self._glow_oval(cx, cy, 18.0, 13.0, FOX_FUR, 75 * a)
            d.ellipse((self._px(cx - 13.5), self._py(cy - 7.0 - br), self._px(cx + 12.5), self._py(cy + 6.5)), fill=(16, 8, 6, int(246 * a)), outline=rgba(FOX_FUR, 245 * a), width=max(1, int(self._ps(1.6))))
            d.line(quad_pts((self._px(cx + 11.0), self._py(cy + 1.5)), (self._px(cx + 4.0), self._py(cy + 10.0)), (self._px(cx - 8.5), self._py(cy + 4.5)), 12), fill=rgba(FOX_FUR, 248 * a), width=max(1, int(self._ps(4.2))))
            d.line(quad_pts((self._px(cx - 4.0), self._py(cy + 6.5)), (self._px(cx - 9.5), self._py(cy + 5.5)), (self._px(cx - 12.5), self._py(cy + 2.0)), 10), fill=rgba(FOX_WHITE, 250 * a), width=max(1, int(self._ps(4.0))))
            d.polygon([(self._px(cx - 9.5), self._py(cy - 5.5)), (self._px(cx - 11.5), self._py(cy - 12.0)), (self._px(cx - 5.5), self._py(cy - 7.0))], fill=(16, 8, 6, int(248 * a)), outline=rgba(FOX_HI, 248 * a))
            d.line(quad_pts((self._px(cx - 10.0), self._py(cy - 1.5)), (self._px(cx - 8.2), self._py(cy - 3.2)), (self._px(cx - 6.4), self._py(cy - 1.5)), 8), fill=rgba(FIRE_INNER, 250 * a), width=max(1, int(self._ps(1.4))))
            return

        by = wy - hop
        sh_x, sh_y = wx + f * 6.0, by - 13.0
        hp_x, hp_y = wx - f * 7.5, by - 12.0
        self._glow_oval(wx, by - 12.0, 20.0, 15.0, FOX_FUR, 62)
        wag = math.sin(t * 7.8) * 4.8
        t_mid = (hp_x - f * 12.0, hp_y - 4.5 + wag * 0.5)
        t_tip = (hp_x - f * 22.0, hp_y - 10.5 + wag)
        d.line(quad_pts((self._px(hp_x - f * 2.5), self._py(hp_y)), (self._px(t_mid[0]), self._py(t_mid[1])), (self._px(t_tip[0]), self._py(t_tip[1])), 12), fill=rgba(FOX_FUR, 248), width=max(1, int(self._ps(5.2))))
        t_w0 = (lerp(t_mid[0], t_tip[0], 0.35), lerp(t_mid[1], t_tip[1], 0.35))
        d.line(quad_pts((self._px(t_w0[0]), self._py(t_w0[1])), (self._px(lerp(t_w0[0], t_tip[0], 0.55)), self._py(lerp(t_w0[1], t_tip[1], 0.55) - 1.0)), (self._px(t_tip[0]), self._py(t_tip[1])), 10), fill=rgba(FOX_WHITE, 252), width=max(1, int(self._ps(4.6))))
        for ax, ay, ph_o, is_f, is_near in [
            (hp_x - f * 1.0, hp_y + 2.0, math.pi, False, False),
            (sh_x - f * 1.0, sh_y + 2.2, 0.0, True, False),
            (hp_x + f * 1.0, hp_y + 2.0, 0.0, False, True),
            (sh_x + f * 1.0, sh_y + 2.2, math.pi, True, True),
        ]:
            sw = math.sin(wp + ph_o) * wa
            lift = max(0.0, -math.cos(wp + ph_o)) * wa * 4.2
            px_ft = ax + f * sw * 6.2
            py_ft = by - lift
            kx, ky = (ax + px_ft) * 0.5 + f * (1.8 if not is_f else -1.2), (ay + py_ft) * 0.5
            d.line([(self._px(ax), self._py(ay)), (self._px(kx), self._py(ky))], fill=rgba(FOX_FUR if is_near else FOX_DARK, 240), width=max(1, int(self._ps(1.6))))
            d.line([(self._px(kx), self._py(ky)), (self._px(px_ft), self._py(py_ft))], fill=(96, 102, 118, 245) if is_near else (66, 70, 84, 215), width=max(1, int(self._ps(1.45))))
        bt = quad_pts((self._px(sh_x + f * 4.0), self._py(sh_y - 3.2)), (self._px(wx), self._py(lerp(sh_y, hp_y, 0.5) - 4.8)), (self._px(hp_x - f * 3.5), self._py(hp_y - 1.8)), 10)
        bb = quad_pts((self._px(hp_x - f * 2.8), self._py(hp_y + 3.8)), (self._px(wx + f * 1.2), self._py(lerp(sh_y, hp_y, 0.5) + 4.0)), (self._px(sh_x + f * 3.5), self._py(sh_y + 4.8)), 10)
        d.polygon(bt + bb, fill=(20, 10, 8, 246))
        d.line(bt + bb + [bt[0]], fill=rgba(FOX_FUR, 248), width=max(1, int(self._ps(1.55))))
        hx, hy = sh_x + f * 6.8, sh_y - 6.2
        hd = [(self._px(hx - f * 3.5), self._py(hy + 3.6)), (self._px(hx - f * 4.2), self._py(hy - 3.6)), (self._px(hx + f * 1.8), self._py(hy - 4.0)), (self._px(hx + f * 8.6), self._py(hy + 0.2)), (self._px(hx + f * 4.6), self._py(hy + 3.4))]
        d.polygon(hd, fill=(22, 10, 8, 248))
        d.line(hd + [hd[0]], fill=rgba(FOX_HI, 250), width=max(1, int(self._ps(1.5))))
        d.polygon([(self._px(hx - f * 3.0), self._py(hy - 3.4)), (self._px(hx - f * 5.2), self._py(hy - 11.2)), (self._px(hx + f * 0.5), self._py(hy - 4.2))], fill=(22, 10, 8, 248), outline=rgba(FOX_HI, 250))
        d.line(quad_pts((self._px(hx + f * 0.6), self._py(hy - 0.6)), (self._px(hx + f * 2.2), self._py(hy - 2.4)), (self._px(hx + f * 3.8), self._py(hy - 0.6)), 8), fill=rgba(STAR_GOLD, 255), width=max(1, int(self._ps(1.45))))

    # -----------------------------------------------------------------------
    # Group Companion 3: Great Horned Owl (Glides in & Perches on Lantern Hook!)
    # -----------------------------------------------------------------------
    def _draw_owl(self, d: ImageDraw.ImageDraw, t: float, o_t):
        ox, oy, perched_u, flap = o_t
        if ox > 350.0:
            return
        wc = (206, 226, 244, 245)
        if perched_u > 0.45:
            # Cozy perched owl resting right atop Marrow's trail lantern staff!
            d.ellipse((self._px(ox - 4.8), self._py(oy - 10.5), self._px(ox + 4.8), self._py(oy + 1.5)), fill=(8, 11, 16, 248), outline=wc, width=max(1, int(self._ps(1.4))))
            d.ellipse((self._px(ox - 4.2), self._py(oy - 15.5), self._px(ox + 4.2), self._py(oy - 7.5)), fill=(8, 11, 16, 250), outline=wc, width=max(1, int(self._ps(1.35))))
            # Cute horned ear tufts + blinking twin golden eyes!
            d.line([(self._px(ox - 3.5), self._py(oy - 14.2)), (self._px(ox - 5.2), self._py(oy - 17.6))], fill=wc, width=max(1, int(self._ps(1.2))))
            d.line([(self._px(ox + 3.5), self._py(oy - 14.2)), (self._px(ox + 5.2), self._py(oy - 17.6))], fill=wc, width=max(1, int(self._ps(1.2))))
            for ex in (-1.6, 1.6):
                d.ellipse((self._px(ox + ex - 1.1), self._py(oy - 12.6), self._px(ox + ex + 1.1), self._py(oy - 10.4)), outline=rgba(STAR_GOLD, 252), width=max(1, int(self._ps(1.1))))
            return
        # Swooping flight toward perch
        for side in (-1.0, 1.0):
            wx, wy = side * 12.0, -4.0 + flap * 9.0
            tx, ty = side * 23.0, -9.5 + flap * 16.0
            p1 = quad_pts((self._px(ox), self._py(oy)), (self._px(ox + wx * 0.5), self._py(oy + wy - 2.0)), (self._px(ox + wx), self._py(oy + wy)), 8)
            p2 = quad_pts((self._px(ox + wx), self._py(oy + wy)), (self._px(ox + (wx + tx) * 0.5), self._py(oy + (wy + ty) * 0.5 - 1.5)), (self._px(ox + tx), self._py(oy + ty)), 8)
            d.line(p1 + p2, fill=wc, width=max(1, int(self._ps(1.5))))
        d.ellipse((self._px(ox - 6.0), self._py(oy - 3.4), self._px(ox + 6.0), self._py(oy + 3.4)), fill=(6, 8, 14, 242), outline=wc, width=max(1, int(self._ps(1.3))))
        d.ellipse((self._px(ox - 9.0), self._py(oy - 4.0), self._px(ox - 3.0), self._py(oy + 2.0)), fill=(6, 8, 14, 245), outline=wc, width=max(1, int(self._ps(1.25))))
        d.ellipse((self._px(ox - 7.6), self._py(oy - 2.0), self._px(ox - 5.6), self._py(oy)), outline=rgba(STAR_GOLD, 250), width=max(1, int(self._ps(1.1))))

    # -----------------------------------------------------------------------
    # Gentle Falling Parallax Snowflakes
    # -----------------------------------------------------------------------
    def _draw_snowfall(self, d: ImageDraw.ImageDraw, t: float):
        for sx0, sy0, spd, rad, ph, amp in self.snowflakes:
            sy = (sy0 + t * spd) % (WORLD_H + 16.0) - 8.0
            sx = (sx0 + math.sin(t * 0.85 + ph) * amp + t * 4.5) % WORLD_W
            a = 135 + 100 * (rad / 2.35)
            if rad > 1.8:
                g = 0.25
                self._gd.ellipse(((sx - rad * 2.0) * SCALE * g, (sy - rad * 2.0) * SCALE * g, (sx + rad * 2.0) * SCALE * g, (sy + rad * 2.0) * SCALE * g), fill=rgba(SNOW_COL, 60))
            r = ps(rad * 0.55)
            d.ellipse((sx * SCALE - r, sy * SCALE - r, sx * SCALE + r, sy * SCALE + r), fill=rgba((245, 250, 255), a))

    # -----------------------------------------------------------------------
    # Strictly Comma-Only Holiday Captions (Zero em-dashes!)
    # -----------------------------------------------------------------------
    def _draw_typography(self, d: ImageDraw.ImageDraw, t: float):
        badge = "PIXEL BONE  ·  CHRISTMAS EVE"
        tb = d.textbbox((0, 0), badge, font=self.font_pill)
        d.text(((W - (tb[2] - tb[0])) / 2, 102), badge, font=self.font_pill, fill=(220, 234, 248, 185))

        title = "Christmas Evening Together"
        tt = d.textbbox((0, 0), title, font=self.font_title)
        d.text(((W - (tt[2] - tt[0])) / 2, 148), title, font=self.font_title, fill=rgba(STAR_GOLD, 240))

        beats = [
            (1.0, 6.2, ["Snow settles softly,", "on a quiet Christmas evening."], False),
            (6.8, 13.0, ["One by one,", "the whole family gathers close."], False),
            (13.8, 19.6, ["No grand feast needed,", "just a warm fire and good company."], False),
            (20.2, 25.4, ["Merry Christmas Eve,", "from our little camp to yours."], True),
        ]
        for t0, t1, lines, is_finale in beats:
            if t0 <= t <= t1:
                a = smoothstep(min(clamp((t - t0) / 0.6, 0.0, 1.0), clamp((t1 - t) / 0.65, 0.0, 1.0)))
                y0 = 608.0 + (1.0 - a) * 14.0
                for li, line in enumerate(lines):
                    b = d.textbbox((0, 0), line, font=self.font_caption)
                    lw = b[2] - b[0]
                    lx, ly = (W - lw) / 2, y0 + li * 68.0
                    if is_finale and li == 0:
                        ul_u = smootherstep(clamp((t - 20.8) / 1.0, 0.0, 1.0))
                        if ul_u > 0.02:
                            ux0, ux1, uy = lx - 4, lx + lw * ul_u + 4, ly + 56.0
                            d.line(quad_pts((ux0, uy), ((ux0 + ux1) * 0.5, uy + 5.0), (ux1, uy - 2.0), 12), fill=rgba(STAR_GOLD, 238 * a), width=5)
                    d.text((lx + 2, ly + 3), line, font=self.font_caption, fill=(0, 0, 0, int(205 * a)))
                    d.text((lx, ly), line, font=self.font_caption, fill=rgba(STAR_GOLD if (is_finale and li == 0) else (252, 248, 240), 250 * a))


# ---------------------------------------------------------------------------
# Parallel 2-Core 60 fps Silent Video Encoder (-an, ZERO Audio Track!)
# ---------------------------------------------------------------------------
def _encode_chunk(args: Tuple[int, List[FrameSim], str]) -> str:
    chunk_id, chunk_frames, seg_path = args
    renderer = ChristmasGroupRenderer()
    preview_map = {
        int(round(4.00 * FPS)): PREVIEW_DIR / "beat_01_snowy_camp.jpg",
        int(round(11.40 * FPS)): PREVIEW_DIR / "beat_02_group_arrives.jpg",
        int(round(15.75 * FPS)): PREVIEW_DIR / "beat_03_gift_and_toast.jpg",
        int(round(23.00 * FPS)): PREVIEW_DIR / "beat_04_merry_christmas_eve.jpg",
    }
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{W}x{H}", "-pix_fmt", "rgb24", "-r", str(FPS),
        "-i", "-",
        "-an",
        "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
        seg_path,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None
    try:
        for st in chunk_frames:
            frame = renderer.render_frame(st)
            if st.fi in preview_map:
                frame.save(preview_map[st.fi], quality=92)
            proc.stdin.write(frame.tobytes())
    finally:
        proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"FFmpeg chunk {chunk_id} failed with code {rc}")
    return seg_path


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

    mp4_path = OUT_DIR / "Pixel Bone, Christmas Evening Together.mp4"
    concat_txt = OUT_DIR / ".tmp_concat.txt"

    print(f"Pre-simulating {TOTAL_FRAMES} silent frames @ {FPS} fps (Whole Pixel Bone Group)...", flush=True)
    all_frames = simulate_timeline()

    mid = TOTAL_FRAMES // 2
    seg0 = str(OUT_DIR / ".tmp_seg0.mp4")
    seg1 = str(OUT_DIR / ".tmp_seg1.mp4")
    print(f"Rendering {TOTAL_FRAMES} silent frames in parallel across 2 cores...", flush=True)
    with Pool(processes=2) as pool:
        pool.map(_encode_chunk, [(0, all_frames[:mid], seg0), (1, all_frames[mid:], seg1)])

    concat_txt.write_text(f"file '{seg0}'\nfile '{seg1}'\n")
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "concat", "-safe", "0", "-i", str(concat_txt),
        "-an",
        "-c:v", "copy",
        "-movflags", "+faststart",
        str(mp4_path),
    ], check=True)

    for p in (concat_txt, Path(seg0), Path(seg1)):
        if p.exists():
            p.unlink()

    size_mb = mp4_path.stat().st_size / (1024 * 1024)
    print(f"[OK] {mp4_path.name} ({size_mb:.2f} MB) @ {FPS} fps (SILENT / no audio stream)!", flush=True)


if __name__ == "__main__":
    main()
