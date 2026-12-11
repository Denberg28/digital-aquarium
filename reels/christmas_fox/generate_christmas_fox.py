#!/usr/bin/env python3
"""
Pixel Bone — Christmas Special:
"The Snow Fox and the Knight"

Generates a heartwarming HD vertical 9:16 (1080x1920, 30 fps, 26s) Christmas episode
with stereo 48 kHz synthesized Christmas celesta/music-box, warm acoustic harp,
gentle sleigh bells, crackling hearth fire, fox chirp, gift sparkle chimes, and
winter snowfall ambience, plus preview JPG frames for visual QA.
"""

from __future__ import annotations

import math
import subprocess
import wave
from pathlib import Path
from typing import List, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# ---------------------------------------------------------------------------
# Output & Video Configuration
# ---------------------------------------------------------------------------
OUT_DIR = Path(__file__).resolve().parent
PREVIEW_DIR = OUT_DIR / "previews"
W, H = 1080, 1920
FPS = 30
SR = 48000
DURATION = 26.0

SCALE = W / 320.0  # 3.375 px per world unit
WORLD_W = 320.0
WORLD_H = H / SCALE  # 568.8889

FONT_SERIF_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
FONT_SANS_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

# Palette — Cozy Midnight Winter OLED with Warm Hearth Gold, Fox Amber & Christmas Ruby
SKY_TOP = (12, 24, 56)
MOON_COL = (240, 246, 255)
STAR_GOLD = (255, 232, 152)
FIRE_OUTER = (244, 118, 46)
FIRE_INNER = (255, 226, 138)
SNOW_COL = (212, 228, 246)
PINE_COL = (54, 98, 86)
RUBY_COL = (232, 74, 78)
EMERALD_COL = (84, 218, 148)
FOX_FUR = (242, 132, 62)
FOX_HI = (255, 196, 128)
FOX_DARK = (146, 68, 36)
FOX_WHITE = (252, 246, 236)


def px(x: float) -> float:
    return x * SCALE


def py(y: float) -> float:
    return y * SCALE


def ps(s: float) -> float:
    return s * SCALE


def lerp(a: float, b: float, u: float) -> float:
    return a + (b - a) * u


def clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


def smoothstep(u: float) -> float:
    u = clamp(u, 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def quad_pts(p0, p1, p2, steps: int = 16) -> List[Tuple[float, float]]:
    pts = []
    for i in range(steps + 1):
        t = i / steps
        mt = 1.0 - t
        x = mt * mt * p0[0] + 2.0 * mt * t * p1[0] + t * t * p2[0]
        y = mt * mt * p0[1] + 2.0 * mt * t * p1[1] + t * t * p2[1]
        pts.append((x, y))
    return pts


def draw_quad(draw: ImageDraw.ImageDraw, p0, p1, p2, color, width: float, steps: int = 16):
    pts = quad_pts(p0, p1, p2, steps)
    draw.line(pts, fill=color, width=max(1, int(round(width))), joint="curve")


def rgba(rgb: Tuple[int, int, int], a: float) -> Tuple[int, int, int, int]:
    return (rgb[0], rgb[1], rgb[2], int(clamp(a, 0.0, 255.0)))


CAPTIONS: List[Tuple[float, float, str]] = [
    (1.2, 6.0, "Snow fell quietly over\nthe winter woods."),
    (7.0, 12.8, "Then a little fox stepped\nout of the pines."),
    (13.8, 19.4, "The warmest gifts are the ones\nwe share by the fire."),
    (20.2, 25.3, "Merry Christmas —\nwherever the road finds you."),
]


# ---------------------------------------------------------------------------
# Procedural Stereo 48 kHz Christmas Celesta, Harp, Sleigh Bells & Hearth Audio
# ---------------------------------------------------------------------------
def synthesize_christmas_audio(wav_path: Path) -> None:
    rng = np.random.default_rng(1225)
    n = int(round(DURATION * SR))
    t = np.arange(n, dtype=np.float64) / SR
    left = np.zeros(n, dtype=np.float64)
    right = np.zeros(n, dtype=np.float64)

    def add_seg(t0: float, sig: np.ndarray, pan: float = 0.0, gain: float = 1.0):
        idx = int(round(t0 * SR))
        if idx >= n or idx + len(sig) <= 0:
            return
        s0 = max(0, -idx)
        d0 = max(0, idx)
        length = min(len(sig) - s0, n - d0)
        if length <= 0:
            return
        gl = gain * (max(0.0, 0.5 * (1.0 - pan)) ** 0.5) * 1.414
        gr = gain * (max(0.0, 0.5 * (1.0 + pan)) ** 0.5) * 1.414
        chunk = sig[s0 : s0 + length]
        left[d0 : d0 + length] += chunk * gl
        right[d0 : d0 + length] += chunk * gr

    # 1. Soft hushed snowfall wind + warm crackling campfire
    noise = rng.standard_normal(n)
    wind = np.convolve(noise, np.ones(80) / 80.0, mode="same")
    warm_pad = (
        0.032 * np.sin(2 * np.pi * 174.61 * t)   # F3
        + 0.022 * np.sin(2 * np.pi * 261.63 * t) # C4
        + 0.015 * np.sin(2 * np.pi * 349.23 * t) # F4
    ) * (0.65 + 0.35 * np.sin(2 * np.pi * 0.09 * t))
    left += wind * 0.045 + warm_pad
    right += np.roll(wind, 1100) * 0.045 + warm_pad

    # Cozy fire crackles
    for _ in range(95):
        ct = float(rng.uniform(0.2, DURATION - 0.3))
        clen = int(rng.uniform(0.012, 0.032) * SR)
        cdt = np.arange(clen) / SR
        pop = rng.standard_normal(clen) * np.exp(-cdt * 190.0)
        add_seg(ct, pop, pan=float(rng.uniform(-0.25, 0.25)), gain=float(rng.uniform(0.04, 0.11)))

    # 2. Gentle Christmas Music-Box Celesta & Warm Harp Melody (F Major winter lullaby)
    # (time_s, freq_hz, dur_s, voice: "celesta" | "harp")
    notes = [
        # Act 1: Quiet Snowfall
        (0.7, 523.25, 1.8, "celesta"), (1.4, 659.25, 1.6, "celesta"), (2.1, 698.46, 2.0, "celesta"),
        (2.9, 880.00, 1.8, "celesta"), (3.7, 783.99, 1.7, "celesta"), (4.5, 698.46, 2.0, "celesta"),
        (5.4, 659.25, 2.2, "celesta"),
        (0.7, 174.61, 2.6, "harp"), (2.1, 261.63, 2.4, "harp"), (3.7, 233.08, 2.4, "harp"), (5.4, 261.63, 2.6, "harp"),
        # Act 2: Curious Fox steps out
        (6.8, 587.33, 1.4, "celesta"), (7.4, 698.46, 1.4, "celesta"), (8.0, 880.00, 1.6, "celesta"),
        (8.8, 1046.50, 1.8, "celesta"), (9.6, 932.33, 1.4, "celesta"), (10.2, 880.00, 1.5, "celesta"),
        (11.0, 783.99, 1.8, "celesta"), (11.9, 698.46, 2.0, "celesta"),
        (6.8, 233.08, 2.4, "harp"), (8.8, 261.63, 2.4, "harp"), (11.0, 196.00, 2.4, "harp"),
        # Act 3: Sharing the Christmas Gift
        (13.6, 698.46, 1.5, "celesta"), (14.3, 880.00, 1.5, "celesta"), (15.0, 1046.50, 1.8, "celesta"),
        (15.9, 1174.66, 1.8, "celesta"), (16.7, 1046.50, 1.6, "celesta"), (17.5, 880.00, 1.8, "celesta"),
        (18.4, 783.99, 2.0, "celesta"),
        (13.6, 174.61, 2.6, "harp"), (15.0, 261.63, 2.6, "harp"), (16.7, 233.08, 2.6, "harp"), (18.4, 261.63, 2.6, "harp"),
        # Act 4: Merry Christmas Finale Chord Bloom
        (20.1, 698.46, 2.2, "celesta"), (20.8, 880.00, 2.2, "celesta"), (21.5, 1046.50, 2.6, "celesta"),
        (22.4, 1396.91, 3.2, "celesta"), (23.2, 1046.50, 2.8, "celesta"), (24.0, 1396.91, 2.4, "celesta"),
        (20.1, 174.61, 3.6, "harp"), (21.5, 261.63, 3.4, "harp"), (22.4, 349.23, 3.6, "harp"),
    ]
    for nt, freq, dur, voice in notes:
        mlen = int(dur * SR)
        mt = np.arange(mlen) / SR
        if voice == "celesta":
            env = np.minimum(mt / 0.008, 1.0) * np.exp(-mt * 2.2)
            sig = (
                0.62 * np.sin(2 * np.pi * freq * mt)
                + 0.24 * np.sin(2 * np.pi * freq * 2.0 * mt) * np.exp(-mt * 4.5)
                + 0.14 * np.sin(2 * np.pi * freq * 4.0 * mt) * np.exp(-mt * 9.0)
            ) * env
            add_seg(nt, sig, pan=0.28 * math.sin(nt * 0.9), gain=0.14)
        else:
            env = np.minimum(mt / 0.018, 1.0) * np.exp(-mt * 1.45)
            sig = (
                0.70 * np.sin(2 * np.pi * freq * mt)
                + 0.22 * np.sin(2 * np.pi * freq * 2.0 * mt) * np.exp(-mt * 3.0)
            ) * env
            add_seg(nt, sig, pan=-0.18, gain=0.13)

    # 3. Delicate Distant Sleigh Bells (soft shimmering jingles every ~2.6s)
    for st in [1.8, 4.4, 7.2, 10.0, 13.8, 16.8, 20.4, 23.0]:
        slen = int(0.45 * SR)
        sdt = np.arange(slen) / SR
        s_env = np.minimum(sdt / 0.025, 1.0) * np.exp(-sdt * 8.5)
        jingle = np.zeros(slen)
        for bf in [3120.0, 3890.0, 4670.0, 5420.0, 6210.0]:
            jingle += np.sin(2 * np.pi * bf * sdt + rng.uniform(0, 6.28)) * 0.2
        jingle = (jingle + rng.standard_normal(slen) * 0.08) * s_env
        add_seg(st, jingle, pan=0.32 * math.sin(st), gain=0.055)

    # 4. Cute Playful Fox Yip / Chirp when the fox hops excitedly in the snow (t=10.3s)!
    for fi, ft in enumerate([10.25, 10.52]):
        flen = int(0.18 * SR)
        fdt = np.arange(flen) / SR
        ff = (720.0 + 480.0 * np.sin(np.pi * fdt / 0.18)) if fi == 0 else (820.0 + 540.0 * np.sin(np.pi * fdt / 0.18))
        fph = 2 * np.pi * np.cumsum(ff) / SR
        fenv = np.sin(np.pi * fdt / 0.18) ** 1.3
        yip = (0.7 * np.sin(fph) + 0.25 * np.sin(2 * fph)) * fenv
        add_seg(ft, yip, pan=0.25, gain=0.11)

    # 5. Magical Golden Sparkle Chimes when the Christmas gift opens (t=16.6s)!
    for ci, cf in enumerate([1046.50, 1318.51, 1567.98, 2093.00, 2637.02]):
        clen = int(0.95 * SR)
        cdt = np.arange(clen) / SR
        ch = np.sin(2 * np.pi * cf * cdt) * np.exp(-cdt * 4.2)
        add_seg(16.55 + ci * 0.08, ch, pan=lerp(-0.2, 0.35, ci / 4.0), gain=0.085)

    # 6. Soft Winter Owl Double-Hoot under the Christmas Star (t=22.0s)
    for oi, ot in enumerate([22.0, 22.55]):
        olen = int(0.42 * SR)
        odt = np.arange(olen) / SR
        of = 490.0 - 45.0 * odt if oi == 0 else 445.0 - 55.0 * odt
        oph = 2 * np.pi * np.cumsum(of) / SR
        oenv = np.sin(np.pi * odt / 0.42) ** 1.4
        add_seg(ot, np.sin(oph) * oenv, pan=0.35, gain=0.12)

    # Smooth fade-in / fade-out + warm limiter
    fade = np.clip(t / 0.7, 0.0, 1.0) * np.clip((DURATION - t) / 1.1, 0.0, 1.0)
    left = np.tanh(left * fade * 1.12) * 0.88
    right = np.tanh(right * fade * 1.12) * 0.88

    stereo = np.stack([left, right], axis=1)
    pcm = np.clip(stereo * 32767.0, -32767, 32767).astype(np.int16)
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


# ---------------------------------------------------------------------------
# Christmas Snow Fox & Knight Renderer
# ---------------------------------------------------------------------------
class ChristmasFoxRenderer:
    def __init__(self):
        self.ground_y = 434.0
        self.knight_x = 112.0
        self.fire_x = 182.0
        self.fire_y = self.ground_y + 2.0
        self.rng = np.random.default_rng(20261225)

        self.font_pill = ImageFont.truetype(FONT_SANS_BOLD, 30)
        self.font_title = ImageFont.truetype(FONT_SERIF_BOLD, 42)
        self.font_caption = ImageFont.truetype(FONT_SERIF_BOLD, 50)

        # Deep winter-indigo to pure OLED #000000 sky
        y_arr = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
        sky_w = np.clip(1.0 - y_arr / 0.66, 0.0, 1.0) ** 1.5
        sky_rgb = np.zeros((H, W, 3), dtype=np.uint8)
        for c in range(3):
            sky_rgb[:, :, c] = np.clip(SKY_TOP[c] * sky_w, 0, 255).astype(np.uint8)
        self.sky_base = Image.fromarray(sky_rgb, mode="RGB").convert("RGBA")

        # Background stars
        self.stars = [
            (
                float(self.rng.uniform(8, WORLD_W - 8)),
                float(self.rng.uniform(16, 255)),
                float(self.rng.uniform(0.65, 1.7)),
                float(self.rng.uniform(0, 6.28)),
                float(self.rng.uniform(1.0, 2.6)),
            )
            for _ in range(58)
        ]

        # Gentle drifting parallax snowflakes!
        self.snowflakes = [
            (
                float(self.rng.uniform(0, WORLD_W)),
                float(self.rng.uniform(0, WORLD_H)),
                float(self.rng.uniform(12.0, 32.0)),  # fall speed (units/sec)
                float(self.rng.uniform(0.85, 2.4)),   # radius
                float(self.rng.uniform(0, 6.28)),     # sway phase
                float(self.rng.uniform(4.0, 14.0)),   # sway amp
            )
            for _ in range(68)
        ]

        # Gift sparkle burst directions
        self.gift_sparks = [
            (
                float(self.rng.uniform(-1.0, 1.0)),
                float(self.rng.uniform(-1.4, -0.2)),
                float(self.rng.uniform(18.0, 48.0)),
                float(self.rng.uniform(0.0, 6.28)),
            )
            for _ in range(20)
        ]

        self._gd = None

    def _glow_oval(self, cx: float, cy: float, rx: float, ry: float, rgb: Tuple[int, int, int], alpha: float):
        if self._gd is None or alpha <= 1.0 or rx <= 0.1 or ry <= 0.1:
            return
        g = 0.25
        self._gd.ellipse(
            (px(cx - rx) * g, py(cy - ry) * g, px(cx + rx) * g, py(cy + ry) * g),
            fill=rgba(rgb, alpha),
        )

    def render_frame(self, t: float) -> Image.Image:
        base = self.sky_base.copy()
        glow = Image.new("RGBA", (W // 4, H // 4), (0, 0, 0, 0))
        self._gd = ImageDraw.Draw(glow, "RGBA")
        overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay, "RGBA")

        flicker = 0.88 + 0.10 * math.sin(t * 5.2) + 0.05 * math.sin(t * 11.4)
        wind = 0.28 + 0.18 * math.sin(t * 0.6)

        # 1. Winter Sky, Radiant Christmas Star & Crescent Moon
        self._draw_sky(d, t)

        # 2. Snow-Dusted Pine Forest + Twinkling Woodland Christmas Tree!
        self._draw_winter_forest_and_tree(d, t, wind)

        # 3. Snowy Clearing & Warm Hearth Reflection
        self._draw_snowy_ground(d, t, flicker)

        # 4. Camp Log, Trail Lantern & Santa-Hatted Marrow!
        self._draw_camp_and_marrow(d, t, flicker, wind)

        # 5. Wrapped Christmas Gift Box & Sparkle Reveal!
        self._draw_christmas_gift(d, t)

        # 6. Cozy Crackling Bonfire + Rising Embers
        self._draw_bonfire(d, t, flicker, wind)

        # 7. THE SNOW FOX (curious approach, snow hop, gift sniff, snug curled nap!)
        self._draw_snow_fox(d, t, flicker)

        # 8. Great Horned Owl gliding silently past the Christmas Star
        self._draw_owl(d, t)

        # 9. Gentle Falling Snowflakes (foreground & mid-air)
        self._draw_snowfall(d, t)

        # 10. Cozy Holiday Badge, Title & Story Captions
        self._draw_typography(d, t)

        glow_soft = glow.filter(ImageFilter.GaussianBlur(radius=9.5)).resize((W, H), Image.Resampling.BILINEAR)
        out = Image.alpha_composite(Image.alpha_composite(base, glow_soft), overlay).convert("RGB")

        fade = clamp(min(t / 0.75, (DURATION - t) / 1.05), 0.0, 1.0)
        if fade < 0.995:
            out = Image.eval(out, lambda v: int(v * fade))
        return out

    # -----------------------------------------------------------------------
    # Winter Sky, Radiant Christmas Star & Crescent Moon
    # -----------------------------------------------------------------------
    def _draw_sky(self, d: ImageDraw.ImageDraw, t: float):
        for sx, sy, sz, ph, sp in self.stars:
            tw = 0.45 + 0.55 * math.sin(t * sp + ph)
            r = ps(sz * 0.6)
            d.ellipse((px(sx) - r, py(sy) - r, px(sx) + r, py(sy) + r), fill=rgba(MOON_COL, 55 + 185 * tw))

        # Radiant 4-Point Bethlehem Christmas Star in upper-left sky!
        cx, cy = WORLD_W * 0.26, WORLD_H * 0.175
        pulse = 0.84 + 0.16 * math.sin(t * 2.2)
        self._glow_oval(cx, cy, 34.0 * pulse, 34.0 * pulse, STAR_GOLD, 95 * pulse)
        self._glow_oval(cx, cy, 14.0 * pulse, 14.0 * pulse, (255, 252, 232), 165 * pulse)
        # Elongated calligraphic star rays
        ray_h = 15.0 * pulse
        ray_v = 22.0 * pulse
        d.line([(px(cx - ray_h), py(cy)), (px(cx + ray_h), py(cy))], fill=rgba((255, 248, 220), 235), width=max(1, int(ps(1.6))))
        d.line([(px(cx), py(cy - ray_v * 0.85)), (px(cx), py(cy + ray_v * 1.15))], fill=rgba((255, 248, 220), 235), width=max(1, int(ps(1.6))))
        d.line([(px(cx - 7.0 * pulse), py(cy - 7.0 * pulse)), (px(cx + 7.0 * pulse), py(cy + 7.0 * pulse))], fill=rgba(STAR_GOLD, 180), width=max(1, int(ps(1.0))))
        d.line([(px(cx - 7.0 * pulse), py(cy + 7.0 * pulse)), (px(cx + 7.0 * pulse), py(cy - 7.0 * pulse))], fill=rgba(STAR_GOLD, 180), width=max(1, int(ps(1.0))))
        r0 = ps(2.5 * pulse)
        d.ellipse((px(cx) - r0, py(cy) - r0, px(cx) + r0, py(cy) + r0), fill=(255, 255, 255, 255))

        # Crescent Moon on upper-right
        mux, muy = WORLD_W * 0.79, WORLD_H * 0.17
        mx, my, mr = px(mux), py(muy), ps(13.5)
        self._glow_oval(mux, muy, 34.0, 34.0, MOON_COL, 68)
        self._glow_oval(mux, muy, 18.0, 18.0, MOON_COL, 102)
        pts = []
        for i in range(25):
            ang = math.radians(52.0 + 256.0 * (i / 24.0))
            pts.append((mx + math.cos(ang) * mr, my + math.sin(ang) * mr))
        inner = quad_pts(pts[-1], (mx - mr * 0.42, my), pts[0], 16)
        pts.extend(inner[1:-1])
        d.polygon(pts, fill=rgba(MOON_COL, 248))

    # -----------------------------------------------------------------------
    # Snow-Dusted Pines + Twinkling Woodland Christmas Tree!
    # -----------------------------------------------------------------------
    def _draw_winter_forest_and_tree(self, d: ImageDraw.ImageDraw, t: float, wind: float):
        gy = self.ground_y
        sway = math.sin(t * 0.9) * 1.8 + wind * 2.4

        # Left snow-dusted pine silhouettes
        for bx, bh in [(18.0, 146.0), (50.0, 118.0), (298.0, 132.0)]:
            tx, ty = bx + sway * 0.6, gy - bh
            d.line([(px(bx), py(gy + 4)), (px(tx), py(ty))], fill=(64, 102, 98, 175), width=max(1, int(ps(1.6))))
            for b in range(5):
                frac = 0.22 + b * 0.16
                rx, ry = lerp(bx, tx, frac), lerp(gy, ty, frac)
                sp = (1.0 - frac * 0.72) * 23.0
                d.line([(px(rx - sp), py(ry + 11)), (px(rx), py(ry)), (px(rx + sp), py(ry + 11))], fill=rgba(PINE_COL, 185), width=max(1, int(ps(1.2))))
                # Soft snow frosting resting on pine bough tips!
                d.line([(px(rx - sp * 0.65), py(ry + 7.2)), (px(rx), py(ry - 0.6)), (px(rx + sp * 0.65), py(ry + 7.2))], fill=rgba(SNOW_COL, 125), width=max(1, int(ps(0.95))))

        # Centerpiece Woodland Christmas Pine on right clearing (x=264)!
        cx, th = 264.0, 134.0
        top_x, top_y = cx + sway * 0.4, gy - th
        d.line([(px(cx), py(gy + 4)), (px(top_x), py(top_y + 10))], fill=(116, 86, 66, 220), width=max(1, int(ps(2.6))))
        # 5 lush layered boughs with snowy rim
        for b in range(5):
            frac = 0.18 + b * 0.17
            rx, ry = lerp(cx, top_x, frac), lerp(gy, top_y, frac)
            sp = (1.0 - frac * 0.76) * 32.0
            pts = [(px(rx - sp), py(ry + 14)), (px(rx), py(ry - 2)), (px(rx + sp), py(ry + 14))]
            d.polygon(pts, fill=(8, 18, 16, 232))
            d.line(pts, fill=(84, 152, 124, 225), width=max(1, int(ps(1.5))))
            d.line([(px(rx - sp * 0.7), py(ry + 9)), (px(rx), py(ry - 2.5)), (px(rx + sp * 0.7), py(ry + 9))], fill=rgba(SNOW_COL, 165), width=max(1, int(ps(1.0))))

        # Twinkling Garland Fairy Lights & Christmas Ornaments!
        finale_boost = 0.75 + 0.35 * smoothstep((t - 18.5) / 2.5)
        ornaments = [
            (0.24, -14.0, RUBY_COL), (0.26, 12.0, STAR_GOLD), (0.30, 0.0, EMERALD_COL),
            (0.42, -11.0, STAR_GOLD), (0.45, 9.0, RUBY_COL),
            (0.58, -7.0, EMERALD_COL), (0.61, 7.0, STAR_GOLD),
            (0.76, -3.5, RUBY_COL), (0.78, 4.0, STAR_GOLD),
        ]
        for idx, (fr, xoff, col) in enumerate(ornaments):
            ox = lerp(cx, top_x, fr) + xoff
            oy = lerp(gy, top_y, fr) + 8.0
            tw = (0.55 + 0.45 * math.sin(t * 3.1 + idx * 1.4)) * finale_boost
            self._glow_oval(ox, oy, 8.5, 8.5, col, 130 * tw)
            r = ps(1.85)
            d.ellipse((px(ox) - r, py(oy) - r, px(ox) + r, py(oy) + r), fill=rgba(col, 245))
            r2 = ps(0.75)
            d.ellipse((px(ox) - r2, py(oy) - r2, px(ox) + r2, py(oy) + r2), fill=(255, 255, 255, int(235 * tw)))

        # Glowing Golden Star Topper on Christmas Tree!
        st_p = (0.85 + 0.15 * math.sin(t * 2.8)) * finale_boost
        self._glow_oval(top_x, top_y - 3.0, 14.0 * st_p, 14.0 * st_p, STAR_GOLD, 165)
        d.line([(px(top_x - 6), py(top_y - 3)), (px(top_x + 6), py(top_y - 3))], fill=(255, 250, 224, 250), width=max(1, int(ps(1.6))))
        d.line([(px(top_x), py(top_y - 9.5)), (px(top_x), py(top_y + 3.5))], fill=(255, 250, 224, 250), width=max(1, int(ps(1.6))))

    def _draw_snowy_ground(self, d: ImageDraw.ImageDraw, t: float, flicker: float):
        gy = self.ground_y
        # Cool moonlit snow bank + warm golden firelight pool melting the snow glow!
        self._glow_oval(160.0, gy + 12.0, 160.0, 34.0, (96, 138, 186), 62)
        self._glow_oval(self.fire_x, gy + 4.0, 108.0 * flicker, 28.0 * flicker, FIRE_OUTER, 92 * flicker)
        self._glow_oval(self.fire_x, gy + 3.0, 56.0 * flicker, 16.0 * flicker, FIRE_INNER, 85 * flicker)
        draw_quad(d, (px(0), py(gy + 3)), (px(160), py(gy - 5)), (px(WORLD_W), py(gy + 3)), rgba(SNOW_COL, 215), ps(1.65), 24)
        # Soft snow-drift contour accents
        draw_quad(d, (px(20), py(gy + 16)), (px(82), py(gy + 11)), (px(145), py(gy + 18)), rgba(SNOW_COL, 75), ps(1.0), 12)
        draw_quad(d, (px(195), py(gy + 18)), (px(252), py(gy + 12)), (px(304), py(gy + 17)), rgba(SNOW_COL, 75), ps(1.0), 12)

    # -----------------------------------------------------------------------
    # Cozy Camp Log, Trail Lantern & Santa-Hatted Marrow!
    # -----------------------------------------------------------------------
    def _draw_camp_and_marrow(self, d: ImageDraw.ImageDraw, t: float, flicker: float, wind: float):
        gy = self.ground_y
        kx = self.knight_x

        # Trail lantern staff beside Marrow
        lx, ly = kx - 22.0, gy - 38.0
        d.line([(px(kx - 16), py(gy + 4)), (px(kx - 22), py(gy - 44))], fill=(148, 128, 108, 225), width=max(1, int(ps(1.6))))
        draw_quad(d, (px(kx - 22), py(gy - 44)), (px(kx - 16), py(gy - 50)), (px(kx - 12), py(gy - 41)), (168, 146, 124, 225), ps(1.4), 8)
        lan_x, lan_y = kx - 12.0, gy - 36.0
        self._glow_oval(lan_x, lan_y, 17.0, 17.0, FIRE_INNER, 115 * flicker)
        d.rounded_rectangle((px(lan_x - 3.6), py(lan_y - 4.4), px(lan_x + 3.6), py(lan_y + 4.4)), radius=int(ps(1.4)), fill=(10, 9, 10, 240), outline=rgba(FIRE_INNER, 235), width=max(1, int(ps(1.3))))
        d.ellipse((px(lan_x - 1.5), py(lan_y - 1.5), px(lan_x + 1.5), py(lan_y + 1.5)), fill=(255, 250, 224, 245))

        # Sitting log with thin dusting of snow on back edge
        d.rounded_rectangle((px(kx - 20), py(gy - 6.5), px(kx + 18), py(gy + 5.5)), radius=int(ps(3.8)), fill=(8, 8, 10, 246), outline=(176, 134, 96, 238), width=max(1, int(ps(1.45))))
        d.ellipse((px(kx + 12), py(gy - 6.0), px(kx + 20), py(gy + 5.0)), fill=(10, 9, 10, 246), outline=(218, 178, 126, 235), width=max(1, int(ps(1.3))))

        # Marrow's choreography:
        # 0..8.5: warming hands by fire
        # 8.5..13.5: notices fox -> perks up gently with curious warm eyes
        # 13.5..16.2: leans forward offering the wrapped Christmas gift across snow!
        # 16.2..26.0: chuckles with crescent smile eyes & lifts steaming hot cocoa mug in Christmas toast!
        offer_u = smoothstep((t - 13.4) / 1.1) * (1.0 - smoothstep((t - 16.0) / 1.1))
        toast_u = smoothstep((t - 19.6) / 1.2)
        happy = (t >= 10.6)

        edge_col = (196, 214, 234, 245)
        dim_edge = (116, 134, 158, 218)
        trim_col = (232, 196, 134, 240)
        scarf_col = (214, 72, 68, 244)
        scarf_hi = (252, 148, 124, 248)
        fire_rim = rgba(FIRE_INNER, 215 * flicker)
        eye_col = (255, 222, 130, 255)

        breath = math.sin(t * 2.1) * 0.9
        hip_x, hip_y = kx + offer_u * 4.5, gy - 9.5
        sh_x, sh_y = hip_x + 2.0 + offer_u * 5.0, hip_y - 21.5 - breath + offer_u * 2.5

        # Flowing 4-strand red Christmas scarf/cape behind Marrow
        for ci in range(4):
            f = ci / 3.0
            cw = math.sin(t * 2.2 - ci * 0.8) * 2.4 + wind * 3.5
            draw_quad(
                d,
                (px(sh_x - 4.0), py(sh_y + 2.0 + f * 2.0)),
                (px(hip_x - 14.0 - cw * 0.4), py(hip_y + 2.0)),
                (px(hip_x - 23.0 - f * 3.0 - cw), py(gy + 4.0)),
                scarf_hi if ci == 0 else (fire_rim if ci == 3 else scarf_col),
                ps(1.6 if ci in (0, 3) else 1.2),
                10,
            )

        # Seated legs & armored greaves
        for side, ox, col in [(-1, 6.0, dim_edge), (1, 10.0, edge_col)]:
            kn = (hip_x + ox, hip_y + 2.0)
            ft = (hip_x + ox + 1.5, gy + 3.5)
            self._draw_limb(d, (hip_x + side * 1.5, hip_y), kn, 2.3, 1.9, col, dim_edge)
            self._draw_limb(d, kn, ft, 1.9, 2.1, col, dim_edge)
            d.rounded_rectangle((px(ft[0] - 2.8), py(ft[1] - 3.6), px(ft[0] + 5.0), py(ft[1] + 0.8)), radius=int(ps(1.4)), fill=(6, 8, 12, 248), outline=col, width=max(1, int(ps(1.3))))

        # Far arm
        l_el = (sh_x + 7.5 + offer_u * 6.0, sh_y + 9.0 + offer_u * 3.0)
        l_hn = (sh_x + 15.5 + offer_u * 10.0, sh_y + 9.5 + offer_u * 5.0)
        self._draw_limb(d, (sh_x + 2.5, sh_y + 2.5), l_el, 2.0, 1.7, dim_edge, dim_edge)
        self._draw_limb(d, l_el, l_hn, 1.7, 2.0, edge_col, dim_edge)

        # Torso cuirass + glowing ribs & warm heart
        torso = [(px(sh_x - 5.2), py(sh_y + 1.2)), (px(sh_x + 6.0), py(sh_y + 1.6)), (px(hip_x + 4.8), py(hip_y)), (px(hip_x - 4.6), py(hip_y))]
        d.polygon(torso, fill=(6, 8, 12, 246))
        d.line(torso + [torso[0]], fill=edge_col, width=max(1, int(ps(1.5))))
        hx_c, hy_c = lerp(hip_x, sh_x, 0.56) + 2.0, lerp(hip_y, sh_y, 0.56)
        self._glow_oval(hx_c, hy_c, 8.5, 8.5, FIRE_INNER, 118)
        for ri in range(3):
            ry = sh_y + 5.0 + ri * 3.6
            d.line([(px(hx_c - 3.6), py(ry)), (px(hx_c + 3.6), py(ry))], fill=(238, 230, 214, 228), width=max(1, int(ps(1.25))))
        d.ellipse((px(hx_c - 1.8), py(hy_c - 1.8), px(hx_c + 1.8), py(hy_c + 1.8)), fill=rgba(FIRE_INNER, 245))

        # Near arm (warms by fire -> offers gift -> lifts steaming Christmas cocoa mug!)
        if toast_u > 0.05:
            r_el = (sh_x + 5.5, lerp(sh_y + 9.5, sh_y + 5.5, toast_u))
            r_hn = (sh_x + 14.5 + toast_u * 3.0, lerp(sh_y + 9.5, sh_y - 3.5, toast_u))
        else:
            r_el = (sh_x + 4.5 + offer_u * 6.0, sh_y + 9.5 + offer_u * 3.0)
            r_hn = (sh_x + 13.5 + offer_u * 10.0, sh_y + 10.5 + offer_u * 4.5 + math.sin(t * 2.6) * 0.8)
        self._draw_limb(d, (sh_x - 2.5, sh_y + 2.2), r_el, 2.2, 1.85, edge_col, dim_edge)
        self._draw_limb(d, r_el, r_hn, 1.85, 2.1, edge_col, dim_edge)
        d.rounded_rectangle((px(sh_x - 6.8), py(sh_y - 1.5), px(sh_x + 2.6), py(sh_y + 5.6)), radius=int(ps(3.5)), fill=(6, 8, 12, 248), outline=edge_col, width=max(1, int(ps(1.45))))

        # Steaming Christmas Hot Cocoa Mug when toasting in Act 4!
        if toast_u > 0.15:
            mx_m, my_m = r_hn[0] + 3.0, r_hn[1] - 1.5
            d.rounded_rectangle((px(mx_m - 3.8), py(my_m - 4.6), px(mx_m + 3.8), py(my_m + 4.6)), radius=int(ps(1.4)), fill=(16, 10, 10, int(245 * toast_u)), outline=rgba(RUBY_COL, 245 * toast_u), width=max(1, int(ps(1.4))))
            draw_quad(d, (px(mx_m - 3.4), py(my_m - 4.4)), (px(mx_m), py(my_m - 7.4)), (px(mx_m + 3.4), py(my_m - 4.4)), rgba(FOX_WHITE, 245 * toast_u), ps(1.5), 8)
            # Rising warm cocoa steam curl
            sw = math.sin(t * 3.5) * 1.8
            draw_quad(d, (px(mx_m), py(my_m - 7.5)), (px(mx_m + sw), py(my_m - 12.5)), (px(mx_m - sw * 0.6), py(my_m - 17.5)), rgba(SNOW_COL, 145 * toast_u), ps(1.0), 8)

        # 3/4 Dark Souls Fluted Helmet + Expressive Glowing Eyes
        hx, hy = sh_x + 1.4, sh_y - 10.4
        helm = [
            (px(hx - 5.4), py(hy + 7.4)), (px(hx - 8.2), py(hy + 1.0)),
            (px(hx - 7.0), py(hy - 5.5)), (px(hx - 1.0), py(hy - 9.8)),
            (px(hx + 6.4), py(hy - 5.8)), (px(hx + 9.8), py(hy - 0.8)),
            (px(hx + 6.4), py(hy + 6.2)), (px(hx - 0.2), py(hy + 8.6)),
        ]
        d.polygon(helm, fill=(6, 8, 12, 250))
        d.line(helm + [helm[0]], fill=edge_col, width=max(1, int(ps(1.5))))
        d.line([helm[4], helm[5], helm[6]], fill=fire_rim, width=max(1, int(ps(1.65))))
        d.line([(px(hx - 0.8), py(hy - 0.9)), (px(hx + 8.6), py(hy - 0.9))], fill=trim_col, width=max(1, int(ps(1.1))))

        # Expressive soul-ember eyes (blink + joyful upturned crescents!)
        bc = t % 4.2
        blink = math.sin(((bc - 3.95) / 0.25) * math.pi) if bc > 3.95 else 0.0
        open_y = clamp(1.0 - blink, 0.1, 1.0)
        for ex, erx in [(2.2, 1.85), (6.0, 1.22)]:
            self._glow_oval(hx + ex, hy - 0.8, 4.0, 4.0, FIRE_INNER, 130 * open_y)
            if open_y <= 0.25:
                draw_quad(d, (px(hx + ex - erx), py(hy - 0.8)), (px(hx + ex), py(hy - 0.2)), (px(hx + ex + erx), py(hy - 0.8)), eye_col, ps(1.4), 8)
            elif happy:
                draw_quad(d, (px(hx + ex - erx), py(hy - 0.3)), (px(hx + ex), py(hy - 2.3 * open_y)), (px(hx + ex + erx), py(hy - 0.3)), eye_col, ps(1.65), 8)
            else:
                d.ellipse((px(hx + ex - erx), py(hy - 2.2 * open_y), px(hx + ex + erx), py(hy + 0.6 * open_y)), fill=eye_col)

        # Cute Cozy Santa Hat tilted playfully on Marrow's Knight Helmet!
        wob = math.sin(t * 2.2) * 1.4 + wind * 2.0
        hat_top = (hx - 5.5 - wob * 0.4, hy - 19.5)
        hat_tip = (hx - 15.5 - wob, hy - 11.0 + math.sin(t * 2.2) * 1.2)
        hat_l = quad_pts((px(hx - 7.5), py(hy - 6.0)), (px(hx - 10.5), py(hy - 17.5)), (px(hat_top[0]), py(hat_top[1])), 10)
        hat_r = quad_pts((px(hat_top[0]), py(hat_top[1])), (px(hx + 3.0), py(hy - 16.0)), (px(hx + 6.8), py(hy - 5.5)), 10)
        d.polygon(hat_l + hat_r, fill=(148, 28, 36, 245))
        d.line(hat_l + hat_r, fill=rgba(RUBY_COL, 250), width=max(1, int(ps(1.5))))
        # Drooping Santa tail & fluffy white pom-pom
        draw_quad(d, (px(hat_top[0]), py(hat_top[1])), (px(hx - 13.0 - wob * 0.6), py(hy - 17.5)), (px(hat_tip[0]), py(hat_tip[1])), rgba(RUBY_COL, 250), ps(3.6), 10)
        self._glow_oval(hat_tip[0], hat_tip[1], 5.0, 5.0, FOX_WHITE, 85)
        d.ellipse((px(hat_tip[0] - 2.8), py(hat_tip[1] - 2.8), px(hat_tip[0] + 2.8), py(hat_tip[1] + 2.8)), fill=rgba(FOX_WHITE, 250))
        # Fluffy white fur trim cuff along helmet brow
        draw_quad(d, (px(hx - 8.2), py(hy - 5.6)), (px(hx - 0.5), py(hy - 8.6)), (px(hx + 7.4), py(hy - 5.2)), rgba(FOX_WHITE, 250), ps(3.4), 10)

    def _draw_limb(self, d: ImageDraw.ImageDraw, p0, p1, w0, w1, c_hi, c_lo):
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dy)
        if L < 0.4:
            return
        nx, ny = -dy / L, dx / L
        poly = [(px(p0[0] + nx * w0), py(p0[1] + ny * w0)), (px(p1[0] + nx * w1), py(p1[1] + ny * w1)), (px(p1[0] - nx * w1), py(p1[1] - ny * w1)), (px(p0[0] - nx * w0), py(p0[1] - ny * w0))]
        d.polygon(poly, fill=(6, 8, 12, 244))
        d.line([poly[0], poly[1]], fill=c_hi, width=max(1, int(ps(1.3))))
        d.line([poly[3], poly[2]], fill=c_lo, width=max(1, int(ps(1.1))))

    # -----------------------------------------------------------------------
    # Wrapped Christmas Gift Box & Sparkle Reveal (t=13.5..26.0)
    # -----------------------------------------------------------------------
    def _draw_christmas_gift(self, d: ImageDraw.ImageDraw, t: float):
        gy = self.ground_y
        # Gift sits on log beside Marrow until t=14.0 -> slides warmly across snow toward Fox (t=14.0..15.6) -> opens in golden sparkles at t=16.5!
        if t < 14.0:
            gx, gy_b = self.knight_x + 15.0, gy - 10.5
        elif t < 15.6:
            u = smoothstep((t - 14.0) / 1.6)
            gx = lerp(self.knight_x + 15.0, 208.0, u)
            gy_b = lerp(gy - 10.5, gy + 1.5, u) - math.sin(u * math.pi) * 6.0
        else:
            gx, gy_b = 208.0, gy + 1.5

        opened = smoothstep((t - 16.4) / 0.55)
        self._glow_oval(gx, gy_b - 3.5, 13.0 + opened * 9.0, 12.0 + opened * 9.0, STAR_GOLD, 95 + opened * 65)

        # Gift box body (ruby & gold calligraphic ribbon!)
        d.rounded_rectangle((px(gx - 5.5), py(gy_b - 7.5), px(gx + 5.5), py(gy_b + 1.5)), radius=int(ps(1.2)), fill=(36, 10, 14, 246), outline=rgba(RUBY_COL, 248), width=max(1, int(ps(1.4))))
        d.line([(px(gx), py(gy_b - 7.5)), (px(gx), py(gy_b + 1.5))], fill=rgba(STAR_GOLD, 245), width=max(1, int(ps(1.5))))
        d.line([(px(gx - 5.5), py(gy_b - 3.0)), (px(gx + 5.5), py(gy_b - 3.0))], fill=rgba(STAR_GOLD, 245), width=max(1, int(ps(1.4))))

        # Lid tilts open happily at t=16.4!
        lid_lift = opened * 4.5
        lid_x = gx - opened * 5.0
        d.rounded_rectangle((px(lid_x - 6.0), py(gy_b - 10.2 - lid_lift), px(lid_x + 6.0), py(gy_b - 7.2 - lid_lift)), radius=int(ps(1.0)), fill=(48, 14, 18, 246), outline=rgba(STAR_GOLD, 245), width=max(1, int(ps(1.25))))
        # Little bow loops on top of lid
        draw_quad(d, (px(lid_x), py(gy_b - 10.2 - lid_lift)), (px(lid_x - 5.0), py(gy_b - 14.0 - lid_lift)), (px(lid_x - 1.0), py(gy_b - 10.2 - lid_lift)), rgba(STAR_GOLD, 248), ps(1.25), 8)
        draw_quad(d, (px(lid_x), py(gy_b - 10.2 - lid_lift)), (px(lid_x + 5.0), py(gy_b - 14.0 - lid_lift)), (px(lid_x + 1.0), py(gy_b - 10.2 - lid_lift)), rgba(STAR_GOLD, 248), ps(1.25), 8)

        # Warm glowing golden biscuit / starlight treasure peeking out + sparkle burst!
        if opened > 0.1:
            d.ellipse((px(gx - 2.6), py(gy_b - 9.5), px(gx + 2.6), py(gy_b - 4.5)), fill=rgba((255, 248, 208), 245 * opened))
        if 16.45 <= t <= 19.2:
            su = (t - 16.45) / 2.75
            for dx, dy, spd, ph in self.gift_sparks:
                sx = gx + dx * spd * su + math.sin(t * 4.0 + ph) * 3.0
                sy = gy_b - 6.0 + dy * spd * su - su * su * 14.0
                fa = max(0.0, 1.0 - su) ** 0.75
                self._glow_oval(sx, sy, 5.0 * fa, 5.0 * fa, STAR_GOLD, 130 * fa)
                r = ps(1.25 * fa)
                d.ellipse((px(sx) - r, py(sy) - r, px(sx) + r, py(sy) + r), fill=rgba((255, 255, 255), 245 * fa))

    # -----------------------------------------------------------------------
    # Cozy Bonfire + Rising Embers
    # -----------------------------------------------------------------------
    def _draw_bonfire(self, d: ImageDraw.ImageDraw, t: float, flicker: float, wind: float):
        fx, fy = self.fire_x, self.fire_y
        self._glow_oval(fx, fy - 11.0, 26.0 * flicker, 24.0 * flicker, FIRE_OUTER, 98 * flicker)
        self._glow_oval(fx, fy - 9.0, 14.0 * flicker, 15.0 * flicker, FIRE_INNER, 118 * flicker)
        d.line([(px(fx - 15), py(fy + 2.5)), (px(fx + 14), py(fy - 2.5))], fill=(124, 88, 64, 240), width=max(1, int(ps(3.2))))
        d.line([(px(fx - 14), py(fy - 2.5)), (px(fx + 15), py(fy + 2.5))], fill=(104, 72, 52, 240), width=max(1, int(ps(3.2))))
        for idx, (wu, hu, col, ph) in enumerate([(12.0, 27.0, FIRE_OUTER, 0.0), (8.0, 20.5, FIRE_INNER, 1.4), (4.2, 13.0, (255, 250, 228), 2.8)]):
            sw = math.sin(t * (3.6 + idx * 0.9) + ph) * (2.2 - idx * 0.4) + wind * 3.8
            fh = hu * flicker
            pl = quad_pts((px(fx - wu), py(fy)), (px(fx - wu * 0.6), py(fy - fh * 0.5)), (px(fx + sw), py(fy - fh)), 10)
            pr = quad_pts((px(fx + sw), py(fy - fh)), (px(fx + wu * 0.6), py(fy - fh * 0.5)), (px(fx + wu), py(fy)), 10)
            d.polygon(pl + pr, fill=rgba(col, 205 if idx == 0 else (228 if idx == 1 else 248)))
        for i in range(14):
            u = (t * 0.32 + i / 14.0) % 1.0
            ex = fx + math.sin(u * 6.0 + i * 1.9) * 10.0 + wind * u * 16.0
            ey = fy - 12.0 - u * 78.0
            fa = math.sin(u * math.pi)
            r = ps(1.05 + (i % 3) * 0.35)
            d.ellipse((px(ex) - r, py(ey) - r, px(ex) + r, py(ey) + r), fill=rgba(FIRE_INNER, 230 * fa))

    # -----------------------------------------------------------------------
    # THE SNOW FOX — Graceful Crimson-Amber & Snowy-Tipped Calligraphic Fox!
    # -----------------------------------------------------------------------
    def _draw_snow_fox(self, d: ImageDraw.ImageDraw, t: float, flicker: float):
        gy = self.ground_y
        if t < 6.4:
            return

        # Choreography:
        # 6.4..9.4: trots curiously out of right pine forest to x=242
        # 9.4..11.2: pauses curiously, tilts head, does a joyful little snow hop (t=10.0..10.9)!
        # 11.2..16.2: trots closer to sniff the gift (x=228) & waits eagerly
        # 16.2..19.2: nudges gift open, happy tail-wag celebration!
        # 19.2..21.2: trots gently around hearth to cozy spot (x=148, right between Marrow & fire!) and curls snugly up!
        wx = 242.0
        wy = gy + 9.0
        facing = -1.0
        walk_amt = 0.0
        walk_ph = 0.0
        hop = 0.0
        head_tilt = 0.0
        curl = 0.0
        happy = False

        if t < 9.4:
            u = smoothstep((t - 6.4) / 3.0)
            wx = lerp(WORLD_W + 26.0, 242.0, u)
            walk_amt = max(0.0, math.sin(u * math.pi)) ** 0.45
            walk_ph = (t - 6.4) * 6.4
        elif t < 11.4:
            wx = 242.0
            head_tilt = math.sin((t - 9.4) * 2.2) * 3.0
            if 10.0 <= t <= 10.85:
                hu = (t - 10.0) / 0.85
                hop = math.sin(hu * math.pi) * 14.0
                happy = True
        elif t < 15.8:
            u = smoothstep((t - 14.8) / 1.0) if t >= 14.8 else 0.0
            wx = lerp(244.0, 235.0, u)
            walk_amt = math.sin(u * math.pi)
            walk_ph = (t - 14.8) * 7.0
            happy = (t >= 14.8)
        elif t < 19.2:
            wx = 235.0
            happy = True
            if 16.2 <= t <= 17.0:
                hop = math.sin(((t - 16.2) / 0.8) * math.pi) * 8.0
        elif t < 21.0:
            u = smoothstep((t - 19.2) / 1.8)
            wx = lerp(235.0, 148.0, u)
            walk_amt = math.sin(u * math.pi)
            walk_ph = (t - 19.2) * 6.8
            happy = True
        else:
            wx = 148.0
            curl = smoothstep((t - 21.0) / 1.2)
            happy = True

        # Curled Cozy Fox Ball by the Hearth (Act 4!)
        if curl > 0.65:
            a = clamp((curl - 0.65) / 0.35, 0.0, 1.0)
            cx, cy = wx, wy - 4.5
            br = math.sin(t * 1.8) * 0.6
            self._glow_oval(cx, cy, 18.0, 13.0, FOX_FUR, 75 * a)
            # Snug sleeping fox body
            d.ellipse((px(cx - 13.5), py(cy - 7.0 - br), px(cx + 12.5), py(cy + 6.5)), fill=(16, 8, 6, int(246 * a)), outline=rgba(FOX_FUR, 245 * a), width=max(1, int(ps(1.6))))
            # Huge plush curved white-tipped fox tail wrapped warmly around nose!
            draw_quad(d, (px(cx + 11.0), py(cy + 1.5)), (px(cx + 4.0), py(cy + 10.0)), (px(cx - 8.5), py(cy + 4.5)), rgba(FOX_FUR, 248 * a), ps(4.2), 12)
            draw_quad(d, (px(cx - 4.0), py(cy + 6.5)), (px(cx - 9.5), py(cy + 5.5)), (px(cx - 12.5), py(cy + 2.0)), rgba(FOX_WHITE, 250 * a), ps(4.0), 10)
            # Fox ears & cozy sleeping crescent smile eye
            d.polygon([(px(cx - 9.5), py(cy - 5.5)), (px(cx - 11.5), py(cy - 12.0)), (px(cx - 5.5), py(cy - 7.0))], fill=(16, 8, 6, int(248 * a)), outline=rgba(FOX_HI, 248 * a))
            d.polygon([(px(cx - 4.5), py(cy - 6.8)), (px(cx - 4.0), py(cy - 12.5)), (px(cx - 0.5), py(cy - 6.8))], fill=(16, 8, 6, int(248 * a)), outline=rgba(FOX_FUR, 242 * a))
            draw_quad(d, (px(cx - 10.0), py(cy - 1.5)), (px(cx - 8.2), py(cy - 3.2)), (px(cx - 6.4), py(cy - 1.5)), rgba(FIRE_INNER, 250 * a), ps(1.4), 8)
            return

        # Standing / Trotting / Hopping Calligraphic Fox!
        f = facing
        by = wy - hop
        sh_x, sh_y = wx + f * 6.0, by - 13.0
        hp_x, hp_y = wx - f * 7.5, by - 12.0

        self._glow_oval(wx, by - 12.0, 22.0, 16.0, FOX_FUR, 65)

        # 1. Huge Sweeping Plush Fox Tail with Glowing Snowy-White Tip!
        wag = math.sin(t * (8.0 if happy else 3.2)) * (5.2 if happy else 2.2)
        t_mid = (hp_x - f * 12.0, hp_y - 4.5 + wag * 0.5)
        t_tip = (hp_x - f * 22.0, hp_y - 10.5 + wag)
        draw_quad(d, (px(hp_x - f * 2.5), py(hp_y)), (px(t_mid[0]), py(t_mid[1])), (px(t_tip[0]), py(t_tip[1])), rgba(FOX_FUR, 248), ps(5.4), 12)
        # Snowy-white plush brush tip on outer third of tail
        t_w0 = (lerp(t_mid[0], t_tip[0], 0.35), lerp(t_mid[1], t_tip[1], 0.35))
        draw_quad(d, (px(t_w0[0]), py(t_w0[1])), (px(lerp(t_w0[0], t_tip[0], 0.55)), py(lerp(t_w0[1], t_tip[1], 0.55) - 1.0)), (px(t_tip[0]), py(t_tip[1])), rgba(FOX_WHITE, 252), ps(4.8), 10)

        # 2. Slender Fox Legs with Dark Charcoal Fox-Boots (2-segment forward gait!)
        for idx, (ax, ay, ph_o, is_f, is_near) in enumerate([
            (hp_x - f * 1.0, hp_y + 2.0, math.pi, False, False),
            (sh_x - f * 1.0, sh_y + 2.2, 0.0, True, False),
            (hp_x + f * 1.0, hp_y + 2.0, 0.0, False, True),
            (sh_x + f * 1.0, sh_y + 2.2, math.pi, True, True),
        ]):
            sw = math.sin(walk_ph + ph_o) * walk_amt
            lift = max(0.0, -math.cos(walk_ph + ph_o)) * walk_amt * 4.2
            # Curious lifted front paw during pause (t=9.4..10.0)
            if 9.4 <= t < 10.0 and is_f and is_near:
                lift = 4.2
            px_ft = ax + f * sw * 6.2
            py_ft = by - lift
            kx = (ax + px_ft) * 0.5 + (f * 1.8 if not is_f else -f * 1.2)
            ky = (ay + py_ft) * 0.5
            d.line([(px(ax), py(ay)), (px(kx), py(ky))], fill=rgba(FOX_FUR if is_near else FOX_DARK, 240), width=max(1, int(ps(1.6))))
            d.line([(px(kx), py(ky)), (px(px_ft), py(py_ft))], fill=(96, 102, 118, 245) if is_near else (66, 70, 84, 215), width=max(1, int(ps(1.45))))

        # 3. Graceful Curved Fox Torso & White Fluffy Chest Ruff!
        b_top = quad_pts((px(sh_x + f * 4.0), py(sh_y - 3.2)), (px(wx), py(lerp(sh_y, hp_y, 0.5) - 4.8)), (px(hp_x - f * 3.5), py(hp_y - 1.8)), 10)
        b_bot = quad_pts((px(hp_x - f * 2.8), py(hp_y + 3.8)), (px(wx + f * 1.2), py(lerp(sh_y, hp_y, 0.5) + 4.0)), (px(sh_x + f * 3.5), py(sh_y + 4.8)), 10)
        d.polygon(b_top + b_bot, fill=(20, 10, 8, 246))
        d.line(b_top + b_bot + [b_top[0]], fill=rgba(FOX_FUR, 248), width=max(1, int(ps(1.55))))
        # Fluffy ivory chest bib!
        draw_quad(d, (px(sh_x + f * 4.2), py(sh_y - 1.0)), (px(sh_x + f * 6.2), py(sh_y + 2.2)), (px(sh_x + f * 2.5), py(sh_y + 4.8)), rgba(FOX_WHITE, 235), ps(2.0), 8)

        # 4. Expressive Pointed Fox Head, Large Alert Ears & Glowing Warm Eyes!
        hx, hy = sh_x + f * 6.8, sh_y - 6.2 + head_tilt * 0.25
        hd = [
            (px(hx - f * 3.5), py(hy + 3.6)), (px(hx - f * 4.2), py(hy - 3.6)),
            (px(hx + f * 1.8), py(hy - 4.0)), (px(hx + f * 8.6), py(hy + 0.2)),
            (px(hx + f * 4.6), py(hy + 3.4)),
        ]
        d.polygon(hd, fill=(22, 10, 8, 248))
        d.line(hd + [hd[0]], fill=rgba(FOX_HI, 250), width=max(1, int(ps(1.5))))
        # White fox cheek fluff & tiny dark button nose
        draw_quad(d, (px(hx + f * 1.0), py(hy + 2.8)), (px(hx + f * 4.8), py(hy + 2.6)), (px(hx + f * 7.2), py(hy + 0.8)), rgba(FOX_WHITE, 230), ps(1.4), 8)
        d.ellipse((px(hx + f * 8.6 - 1.0), py(hy - 0.8), px(hx + f * 8.6 + 1.0), py(hy + 1.2)), fill=(255, 244, 232, 240))
        # Large pointed fox ears (signature silhouette!)
        d.polygon([(px(hx - f * 3.0), py(hy - 3.4)), (px(hx - f * 5.2), py(hy - 11.2)), (px(hx + f * 0.5), py(hy - 4.2))], fill=(22, 10, 8, 248), outline=rgba(FOX_HI, 250))
        d.polygon([(px(hx - f * 0.5), py(hy - 3.8)), (px(hx - f * 0.8), py(hy - 10.6)), (px(hx + f * 2.6), py(hy - 3.8))], fill=(22, 10, 8, 245), outline=rgba(FOX_FUR, 242))
        # Bright glowing amber fox eye (curves into happy crescent smile!)
        if happy:
            draw_quad(d, (px(hx + f * 0.6), py(hy - 0.6)), (px(hx + f * 2.2), py(hy - 2.4)), (px(hx + f * 3.8), py(hy - 0.6)), rgba(STAR_GOLD, 255), ps(1.45), 8)
        else:
            self._glow_oval(hx + f * 2.2, hy - 1.2, 3.8, 3.8, STAR_GOLD, 130)
            d.ellipse((px(hx + f * 2.2 - 1.45), py(hy - 2.6), px(hx + f * 2.2 + 1.45), py(hy + 0.2)), fill=rgba(STAR_GOLD, 255))
            d.ellipse((px(hx + f * 2.2 - 0.5), py(hy - 2.0), px(hx + f * 2.2 + 0.4), py(hy - 1.1)), fill=(255, 255, 255, 245))

        # Cute curious golden sparkle above fox's ear when first noticing Marrow!
        if 9.3 <= t <= 10.3:
            sa = math.sin(((t - 9.3) / 1.0) * math.pi)
            sx, sy = hx - f * 2.0, hy - 16.0
            self._glow_oval(sx, sy, 6.0, 6.0, STAR_GOLD, 140 * sa)
            d.line([(px(sx - 3.5), py(sy)), (px(sx + 3.5), py(sy))], fill=rgba((255, 250, 224), 245 * sa), width=max(1, int(ps(1.3))))
            d.line([(px(sx), py(sy - 4.0)), (px(sx), py(sy + 4.0))], fill=rgba((255, 250, 224), 245 * sa), width=max(1, int(ps(1.3))))

    # -----------------------------------------------------------------------
    # Silent Great Horned Owl gliding past the Christmas Star
    # -----------------------------------------------------------------------
    def _draw_owl(self, d: ImageDraw.ImageDraw, t: float):
        if not (19.5 <= t <= 25.6):
            return
        u = (t - 19.5) / 6.1
        ox = lerp(WORLD_W + 24.0, -24.0, u)
        oy = 148.0 + math.sin(u * math.pi * 2.0) * 14.0
        flap = math.sin(t * 6.0) * 0.65
        wing_col = (206, 224, 242, 240)
        for side in (-1.0, 1.0):
            wx, wy = side * 12.0, -4.0 + flap * 9.0
            tx, ty = side * 23.0, -9.5 + flap * 16.0
            p1 = quad_pts((px(ox), py(oy)), (px(ox + wx * 0.5), py(oy + wy - 2.0)), (px(ox + wx), py(oy + wy)), 8)
            p2 = quad_pts((px(ox + wx), py(oy + wy)), (px(ox + (wx + tx) * 0.5), py(oy + (wy + ty) * 0.5 - 1.5)), (px(ox + tx), py(oy + ty)), 8)
            d.line(p1 + p2, fill=wing_col, width=max(1, int(ps(1.55))))
        d.ellipse((px(ox - 6.0), py(oy - 3.4), px(ox + 6.0), py(oy + 3.4)), fill=(6, 8, 14, 242), outline=wing_col, width=max(1, int(ps(1.35))))
        d.ellipse((px(ox - 9.0), py(oy - 4.0), px(ox - 3.0), py(oy + 2.0)), fill=(6, 8, 14, 245), outline=wing_col, width=max(1, int(ps(1.3))))
        d.ellipse((px(ox - 7.6), py(oy - 2.0), px(ox - 5.6), py(oy)), outline=rgba(STAR_GOLD, 250), width=max(1, int(ps(1.1))))

    # -----------------------------------------------------------------------
    # Gentle Drifting Parallax Snowflakes
    # -----------------------------------------------------------------------
    def _draw_snowfall(self, d: ImageDraw.ImageDraw, t: float):
        for sx0, sy0, spd, rad, ph, amp in self.snowflakes:
            sy = (sy0 + t * spd) % (WORLD_H + 16.0) - 8.0
            sx = (sx0 + math.sin(t * 0.85 + ph) * amp + t * 5.0) % WORLD_W
            a = 135 + 100 * (rad / 2.4)
            if rad > 1.85:
                self._glow_oval(sx, sy, rad * 2.2, rad * 2.2, SNOW_COL, 62)
            r = ps(rad * 0.55)
            d.ellipse((px(sx) - r, py(sy) - r, px(sx) + r, py(sy) + r), fill=rgba((245, 250, 255), a))

    # -----------------------------------------------------------------------
    # Holiday Series Badge, Title & Airy Story Captions
    # -----------------------------------------------------------------------
    def _draw_typography(self, d: ImageDraw.ImageDraw, t: float):
        badge = "PIXEL BONE  ·  CHRISTMAS SPECIAL"
        tb = d.textbbox((0, 0), badge, font=self.font_pill)
        d.text(((W - (tb[2] - tb[0])) / 2, 106), badge, font=self.font_pill, fill=(220, 232, 246, 185))

        title = "The Snow Fox and the Knight"
        tt = d.textbbox((0, 0), title, font=self.font_title)
        d.text(((W - (tt[2] - tt[0])) / 2, 152), title, font=self.font_title, fill=rgba(STAR_GOLD, 238))

        for t0, t1, text in CAPTIONS:
            if t0 <= t <= t1:
                a = smoothstep(min(clamp((t - t0) / 0.65, 0.0, 1.0), clamp((t1 - t) / 0.65, 0.0, 1.0)))
                lines = text.split("\n")
                base_y = 650.0 + (1.0 - a) * 14.0
                for li, line in enumerate(lines):
                    lb = d.textbbox((0, 0), line, font=self.font_caption)
                    lx = (W - (lb[2] - lb[0])) / 2
                    ly = base_y + li * 68.0
                    d.text((lx + 2, ly + 3), line, font=self.font_caption, fill=(0, 0, 0, int(195 * a)))
                    d.text((lx, ly), line, font=self.font_caption, fill=(252, 248, 238, int(248 * a)))


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

    mp4_path = OUT_DIR / "Pixel Bone - Christmas Special - The Snow Fox and the Knight.mp4"
    wav_path = OUT_DIR / ".tmp_christmas_fox.wav"

    print(f"Synthesizing Christmas stereo audio -> {wav_path}", flush=True)
    synthesize_christmas_audio(wav_path)

    renderer = ChristmasFoxRenderer()
    total_frames = int(round(DURATION * FPS))
    preview_marks = {
        int(round(10.35 * FPS)): PREVIEW_DIR / "beat_01_fox_meets_knight.jpg",
        int(round(16.95 * FPS)): PREVIEW_DIR / "beat_02_christmas_gift.jpg",
        int(round(22.60 * FPS)): PREVIEW_DIR / "beat_03_merry_christmas.jpg",
    }

    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{W}x{H}", "-pix_fmt", "rgb24", "-r", str(FPS),
        "-i", "-",
        "-i", str(wav_path),
        "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", str(SR),
        "-movflags", "+faststart", "-shortest",
        str(mp4_path),
    ]
    print(f"Rendering {total_frames} frames -> {mp4_path}", flush=True)
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None
    try:
        for fi in range(total_frames):
            frame = renderer.render_frame(fi / FPS)
            if fi in preview_marks:
                frame.save(preview_marks[fi], quality=92)
            proc.stdin.write(frame.tobytes())
    finally:
        proc.stdin.close()
    rc = proc.wait()
    if wav_path.exists():
        wav_path.unlink()
    if rc != 0:
        raise RuntimeError(f"FFmpeg failed with code {rc}")
    size_mb = mp4_path.stat().st_size / (1024 * 1024)
    print(f"[OK] {mp4_path.name} ({size_mb:.2f} MB)", flush=True)


if __name__ == "__main__":
    main()
