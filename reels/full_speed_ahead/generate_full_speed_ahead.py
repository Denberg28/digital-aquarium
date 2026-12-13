#!/usr/bin/env python3
"""
Pixel Bone — Single Inspirational Episode:
"Full Speed Ahead"

Inspired by:
  "Gentle reminder. If something excites you and scares you at the same time,
   go full speed ahead."

Generates a cinematic HD vertical 9:16 (1080x1920, 30 fps, 24s) episode on deep OLED
featuring Marrow at the edge of a starlit mountain chasm, a luminous calligraphic
ink-brush swallow, his silver woodland wolf, kinetic wind speed-lines, a soaring
full-speed leap across the abyss, and a triumphant summit landing — with 48 kHz
stereo heartbeat-to-anthem procedural audio.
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
DURATION = 24.0

SCALE = W / 320.0  # 3.375 px per logical unit
WORLD_W = 320.0
WORLD_H = H / SCALE  # 568.8889

FONT_SERIF_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
FONT_SANS_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

# Palette — Midnight Cobalt OLED, Electric Gold Ember, Crimson Scarf & Starlight Silver
SKY_TOP = (12, 24, 58)
MOON_COL = (238, 246, 255)
GOLD_BRIGHT = (255, 232, 146)
EMBER_OUTER = (246, 122, 48)
SCARF_RED = (218, 76, 68)
SCARF_HI = (255, 162, 128)
SWALLOW_CYAN = (176, 234, 255)
CLIFF_EDGE = (118, 142, 174)
MIST_BLUE = (72, 112, 166)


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


CAPTIONS: List[Tuple[float, float, str, bool]] = [
    (1.0, 5.4, "Gentle reminder.", False),
    (6.0, 11.1, "If something excites you\nand scares you at the same time...", False),
    (11.6, 17.8, "go full speed ahead.", True),
    (18.6, 23.4, "The leap is where\nyour story begins.", False),
]


# ---------------------------------------------------------------------------
# Procedural Stereo 48 kHz Audio — Heartbeat -> Swallow Swoop -> Heroic Leap!
# ---------------------------------------------------------------------------
def synthesize_audio(wav_path: Path) -> None:
    rng = np.random.default_rng(20261213)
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

    # 1. Mountain summit wind (swells dramatically during the full-speed leap t=12..18!)
    noise = rng.standard_normal(n)
    wind = np.convolve(noise, np.ones(48) / 48.0, mode="same")
    leap_wind = 1.0 + 2.4 * np.exp(-((t - 14.8) ** 2) / 6.5)
    left += wind * 0.055 * leap_wind
    right += np.roll(wind, 850) * 0.055 * leap_wind

    # 2. Nervous-yet-excited Heartbeat (lub-dub accelerating softly from t=1.2 to t=11.0!)
    hb_t = 1.2
    while hb_t < 11.2:
        prog = clamp((hb_t - 1.2) / 10.0, 0.0, 1.0)
        for sub_o, f0, g0 in [(0.0, 68.0, 0.20), (0.20, 56.0, 0.13)]:
            hlen = int(0.18 * SR)
            ht = np.arange(hlen) / SR
            hf = f0 * np.exp(-ht * 10.0) + 28.0
            hph = 2 * np.pi * np.cumsum(hf) / SR
            thump = np.sin(hph) * np.exp(-ht * 16.0)
            add_seg(hb_t + sub_o, thump, pan=0.0, gain=g0 * (0.75 + 0.45 * prog))
        hb_t += lerp(1.05, 0.52, prog)

    # 3. Swift Swallow Swoop Whoosh (t=8.6s) & Leap Launch Boom (t=13.2s) & Landing (t=18.2s)
    for wt, dur, pan0, g0 in [(8.5, 0.55, 0.15, 0.22), (13.1, 0.75, 0.0, 0.34)]:
        wlen = int(dur * SR)
        wdt = np.arange(wlen) / SR
        wenv = np.sin(np.pi * wdt / dur) ** 1.2
        wsig = np.convolve(rng.standard_normal(wlen), np.ones(14) / 14.0, mode="same") * wenv
        add_seg(wt, wsig, pan=pan0, gain=g0)

    # Launch impact boom (t=13.2) & heroic summit landing (t=18.2)
    for bt, g0 in [(13.2, 0.36), (18.2, 0.28)]:
        blen = int(0.85 * SR)
        bdt = np.arange(blen) / SR
        bf = 128.0 * np.exp(-bdt * 8.0) + 34.0
        bph = 2 * np.pi * np.cumsum(bf) / SR
        add_seg(bt, np.sin(bph) * np.exp(-bdt * 4.2), pan=0.0, gain=g0)

    # 4. Driving Uplifting Drums during Full-Speed Sprint & Leap (t=11.4 .. 18.2)
    dt_step = 0.34
    bt = 11.4
    bi = 0
    while bt <= 18.0:
        dlen = int(0.28 * SR)
        ddt = np.arange(dlen) / SR
        accent = (bi % 4 == 0)
        f0 = 104.0 if accent else 138.0
        fenv = f0 * np.exp(-ddt * 13.0) + (44.0 if accent else 62.0)
        ph = 2 * np.pi * np.cumsum(fenv) / SR
        drum = np.sin(ph) * np.exp(-ddt * (9.0 if accent else 15.0)) + rng.standard_normal(dlen) * np.exp(-ddt * 50.0) * 0.22
        add_seg(bt, drum, pan=(-0.2 if bi % 2 == 0 else 0.2), gain=(0.24 if accent else 0.12))
        bt += dt_step
        bi += 1

    # 5. Emotional Musical Arc: Pensive E-minor -> Soaring G-Major Heroic Anthem!
    notes = [
        # Act 1: Gentle reminder (pensive warm harp/piano)
        (0.8, 329.63, 2.2, 0.13), (1.8, 392.00, 2.0, 0.13), (2.8, 493.88, 2.4, 0.14),
        (4.1, 440.00, 2.2, 0.13), (5.2, 392.00, 2.0, 0.12),
        # Act 2: Excitement + fear building
        (6.2, 329.63, 1.5, 0.14), (7.0, 392.00, 1.5, 0.14), (7.8, 493.88, 1.6, 0.15),
        (8.6, 587.33, 1.8, 0.16), (9.4, 659.25, 1.6, 0.16), (10.2, 739.99, 1.6, 0.17),
        (10.9, 783.99, 1.8, 0.18),
        # Act 3: FULL SPEED AHEAD! Soaring bright G-major anthem + octave shimmer!
        (11.6, 392.00, 1.6, 0.17), (12.1, 493.88, 1.5, 0.17), (12.6, 587.33, 1.5, 0.18),
        (13.2, 783.99, 2.2, 0.21), (13.2, 392.00, 2.6, 0.16),
        (13.9, 880.00, 1.6, 0.19), (14.5, 987.77, 1.8, 0.20), (15.2, 1174.66, 2.2, 0.21),
        (15.2, 587.33, 2.4, 0.15), (16.1, 987.77, 1.7, 0.18), (16.8, 880.00, 1.7, 0.18),
        (17.5, 987.77, 1.8, 0.19),
        # Act 4: Triumphant summit resolve chord!
        (18.2, 783.99, 3.8, 0.20), (18.2, 392.00, 4.2, 0.18), (18.6, 987.77, 3.6, 0.17),
        (19.1, 1174.66, 3.8, 0.18), (20.2, 1567.98, 3.4, 0.14),
    ]
    for nt, freq, dur, gn in notes:
        mlen = int(dur * SR)
        mt = np.arange(mlen) / SR
        env = np.minimum(mt / 0.012, 1.0) * np.exp(-mt * (1.8 if nt >= 13.0 else 2.2))
        sig = (
            0.58 * np.sin(2 * np.pi * freq * mt)
            + 0.26 * np.sin(2 * np.pi * freq * 2.0 * mt) * np.exp(-mt * 3.5)
            + 0.12 * np.sin(2 * np.pi * freq * 3.0 * mt) * np.exp(-mt * 7.0)
        ) * env
        add_seg(nt, sig, pan=0.25 * math.sin(nt * 1.1), gain=gn)

    # Warm orchestral-like pad bloom during flight & landing (t=12.8..23.5)
    pad_env = np.clip((t - 12.6) / 1.0, 0.0, 1.0) * np.clip((DURATION - t) / 1.5, 0.0, 1.0)
    pad = (
        0.048 * np.sin(2 * np.pi * 196.00 * t)   # G3
        + 0.036 * np.sin(2 * np.pi * 293.66 * t) # D4
        + 0.028 * np.sin(2 * np.pi * 392.00 * t) # G4
        + 0.018 * np.sin(2 * np.pi * 493.88 * t) # B4
    ) * pad_env
    left += pad
    right += pad

    # Joyful distant wolf howl at triumphant summit (t=20.2s)
    hlen = int(1.5 * SR)
    hdt = np.arange(hlen) / SR
    hf = 350.0 + 185.0 * np.sin(np.pi * np.clip(hdt / 1.15, 0, 1)) - 55.0 * hdt
    hph = 2 * np.pi * np.cumsum(hf) / SR
    henv = np.minimum(hdt / 0.18, 1.0) * np.exp(-np.maximum(0.0, hdt - 0.55) * 2.6)
    add_seg(20.1, (np.sin(hph) * 0.65 + 0.22 * np.sin(2 * hph)) * henv, pan=-0.28, gain=0.13)

    fade = np.clip(t / 0.65, 0.0, 1.0) * np.clip((DURATION - t) / 1.1, 0.0, 1.0)
    left = np.tanh(left * fade * 1.14) * 0.88
    right = np.tanh(right * fade * 1.14) * 0.88

    stereo = np.stack([left, right], axis=1)
    pcm = np.clip(stereo * 32767.0, -32767, 32767).astype(np.int16)
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


# ---------------------------------------------------------------------------
# Cinematic World & Character Renderer — "Full Speed Ahead"
# ---------------------------------------------------------------------------
class FullSpeedAheadRenderer:
    def __init__(self):
        self.rng = np.random.default_rng(12132026)
        self.cliff_y = 428.0

        self.font_pill = ImageFont.truetype(FONT_SANS_BOLD, 30)
        self.font_title = ImageFont.truetype(FONT_SERIF_BOLD, 44)
        self.font_caption = ImageFont.truetype(FONT_SERIF_BOLD, 50)
        self.font_hero_cap = ImageFont.truetype(FONT_SERIF_BOLD, 56)

        # Deep midnight indigo to pure OLED #000000 sky
        y_arr = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
        sky_w = np.clip(1.0 - y_arr / 0.68, 0.0, 1.0) ** 1.5
        sky_rgb = np.zeros((H, W, 3), dtype=np.uint8)
        for c in range(3):
            sky_rgb[:, :, c] = np.clip(SKY_TOP[c] * sky_w, 0, 255).astype(np.uint8)
        self.sky_base = Image.fromarray(sky_rgb, mode="RGB").convert("RGBA")

        self.stars = [
            (
                float(self.rng.uniform(0, 760)),  # wide panoramic starfield for camera pan!
                float(self.rng.uniform(18, 295)),
                float(self.rng.uniform(0.7, 1.85)),
                float(self.rng.uniform(0, 6.28)),
                float(self.rng.uniform(1.0, 2.8)),
            )
            for _ in range(110)
        ]

        # Precomputed diagonal wind speed-lines (cleanly in the action arena below moon & caption!)
        self.speed_lines = [
            (
                float(self.rng.uniform(-40, WORLD_W + 40)),
                float(self.rng.uniform(252, WORLD_H - 45)),
                float(self.rng.uniform(42.0, 112.0)),
                float(self.rng.uniform(0.85, 1.9)),
                float(self.rng.uniform(0.0, 1.0)),
            )
            for _ in range(28)
        ]

        # Launch & landing spark particles
        self.sparks = [
            (
                float(self.rng.uniform(-1.2, 0.6)),
                float(self.rng.uniform(-1.3, 0.1)),
                float(self.rng.uniform(28.0, 84.0)),
                float(self.rng.uniform(0.8, 2.2)),
            )
            for _ in range(28)
        ]

        self._gd = None
        self._cam_x = 0.0
        self._cam_y = 0.0

    def _px(self, wx: float) -> float:
        return (wx - self._cam_x) * SCALE

    def _py(self, wy: float) -> float:
        return (wy - self._cam_y) * SCALE

    def _glow_oval(self, wx: float, wy: float, rx: float, ry: float, rgb: Tuple[int, int, int], alpha: float):
        if self._gd is None or alpha <= 1.0 or rx <= 0.1 or ry <= 0.1:
            return
        g = 0.25
        self._gd.ellipse(
            (self._px(wx - rx) * g, self._py(wy - ry) * g, self._px(wx + rx) * g, self._py(wy + ry) * g),
            fill=rgba(rgb, alpha),
        )

    def _glow_line(self, p0, p1, rgb: Tuple[int, int, int], alpha: float, width: float):
        if self._gd is None or alpha <= 1.0:
            return
        g = 0.25
        self._gd.line(
            [(self._px(p0[0]) * g, self._py(p0[1]) * g), (self._px(p1[0]) * g, self._py(p1[1]) * g)],
            fill=rgba(rgb, alpha),
            width=max(1, int(round(ps(width) * g))),
        )

    def _marrow_world_pos(self, t: float) -> Tuple[float, float, str, float]:
        """Returns (wx, wy_foot, mode, leap_u) in panoramic world coordinates (left cliff x<=175, chasm 175..455, far summit x>=455)."""
        cy = self.cliff_y
        if t < 6.0:
            return (118.0, cy, "edge_stand", 0.0)
        if t < 8.6:
            # Hesitant step closer to cliff rim
            u = smoothstep((t - 6.0) / 1.8)
            return (lerp(118.0, 146.0, u), cy, "edge_peer", 0.0)
        if t < 11.4:
            # Coiled sprinter crouch as swallow streaks past!
            u = smoothstep((t - 9.8) / 1.0)
            return (lerp(146.0, 134.0, u), cy, "crouch_ready", u)
        if t < 13.2:
            # FULL SPEED SPRINT to cliff edge!
            u = (t - 11.4) / 1.8
            wx = lerp(134.0, 174.0, u * u)
            return (wx, cy, "sprint", u)
        if t < 18.2:
            # SOARING HEROIC LEAP across the starlit chasm!
            u = (t - 13.2) / 5.0
            wx = lerp(174.0, 488.0, u)
            arc = math.sin(u * math.pi) * 116.0
            wy = lerp(cy, cy - 12.0, u) - arc
            return (wx, wy, "leap", u)
        # Heroic slide & triumphant stand on the far summit!
        u = smoothstep((t - 18.2) / 1.4)
        wx = lerp(488.0, 522.0, u)
        return (wx, cy - 12.0, "summit_victory", u)

    def render_frame(self, t: float) -> Image.Image:
        # Panoramic camera smoothly tracks Marrow across the chasm!
        mx, my, mode, mode_u = self._marrow_world_pos(t)
        target_cam_x = clamp(mx - 122.0, 0.0, 385.0)
        target_cam_y = clamp((my - self.cliff_y) * 0.35, -36.0, 0.0)

        # Subtle exhilarated camera tremble on launch & landing!
        shake_x, shake_y = 0.0, 0.0
        for st, pk in [(13.2, 4.2), (18.2, 3.6)]:
            dt = t - st
            if 0.0 <= dt <= 0.38:
                amp = pk * math.exp(-dt * 10.0)
                shake_x += math.sin(t * 95.0) * amp
                shake_y += math.cos(t * 115.0) * amp * 0.7

        self._cam_x = target_cam_x + shake_x
        self._cam_y = target_cam_y + shake_y

        base = self.sky_base.copy()
        glow = Image.new("RGBA", (W // 4, H // 4), (0, 0, 0, 0))
        self._gd = ImageDraw.Draw(glow, "RGBA")
        overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay, "RGBA")

        # 1. Panoramic Sky, Stars, Aurora Horizon & Giant Crescent Moon
        self._draw_sky_and_moon(d, t)

        # 2. Distant Mountain Silhouettes, Chasm Mist & Twin Cliffs
        self._draw_chasm_and_cliffs(d, t)

        # 3. Kinetic Diagonal Wind Speed-Lines (roar into life during sprint & leap!)
        speed_amt = 0.0
        if 11.4 <= t <= 18.5:
            speed_amt = smoothstep(min((t - 11.4) / 0.8, (18.5 - t) / 0.9))
        if speed_amt > 0.02:
            self._draw_kinetic_speed_lines(d, t, speed_amt)

        # 4. Luminous Calligraphic Ink-Brush Swallow (soaring ahead with starlight wake!)
        self._draw_luminous_swallow(d, t)

        # 5. Silver Woodland Wolf Companion (encourages at cliff, leaps alongside Marrow!)
        self._draw_wolf_companion(d, t)

        # 6. MARROW — Edge Heartbeat -> Coiled Launch -> Full-Speed Mid-Air Leap -> Summit Triumph!
        self._draw_marrow(d, t, mx, my, mode, mode_u, speed_amt)

        # 7. Launch & Landing Golden Ember Spark Bursts
        self._draw_action_sparks(d, t)

        # 8. Header Badge, Title & Inspirational Quote Typography
        self._draw_typography(d, t)

        glow_soft = glow.filter(ImageFilter.GaussianBlur(radius=9.5)).resize((W, H), Image.Resampling.BILINEAR)
        out = Image.alpha_composite(Image.alpha_composite(base, glow_soft), overlay).convert("RGB")

        fade = clamp(min(t / 0.65, (DURATION - t) / 1.0), 0.0, 1.0)
        if fade < 0.995:
            out = Image.eval(out, lambda v: int(v * fade))
        return out

    # -----------------------------------------------------------------------
    # Panoramic Starfield, Horizon Glow & Crescent Moon
    # -----------------------------------------------------------------------
    def _draw_sky_and_moon(self, d: ImageDraw.ImageDraw, t: float):
        # Parallax stars (0.28x camera speed for grand mountain scale)
        for sx, sy, sz, ph, sp in self.stars:
            vx = sx - self._cam_x * 0.28
            if -10 <= vx <= WORLD_W + 10:
                tw = 0.45 + 0.55 * math.sin(t * sp + ph)
                r = ps(sz * 0.62)
                d.ellipse((vx * SCALE - r, (sy - self._cam_y * 0.2) * SCALE - r, vx * SCALE + r, (sy - self._cam_y * 0.2) * SCALE + r), fill=rgba(MOON_COL, 55 + 190 * tw))

        # Subtle hopeful golden-teal horizon glow rising as Marrow crosses the chasm!
        dawn_u = smoothstep((t - 13.0) / 6.0)
        self._glow_oval(self._cam_x + 220.0, self.cliff_y + 20.0, 180.0, 75.0, MIST_BLUE, 55 + 25 * dawn_u)
        if dawn_u > 0.05:
            self._glow_oval(self._cam_x + 240.0, self.cliff_y - 30.0, 140.0, 62.0, GOLD_BRIGHT, 52 * dawn_u)

        # Giant Luminous Crescent Moon (0.14x parallax!)
        mux = 258.0 + self._cam_x * 0.86
        muy = 96.0 + self._cam_y * 0.85
        self._glow_oval(mux, muy, 44.0, 44.0, MOON_COL, 72)
        self._glow_oval(mux, muy, 22.0, 22.0, MOON_COL, 112)
        mx, my, mr = self._px(mux), self._py(muy), ps(16.0)
        pts = []
        for i in range(25):
            ang = math.radians(52.0 + 256.0 * (i / 24.0))
            pts.append((mx + math.cos(ang) * mr, my + math.sin(ang) * mr))
        inner = quad_pts(pts[-1], (mx - mr * 0.42, my), pts[0], 16)
        pts.extend(inner[1:-1])
        d.polygon(pts, fill=rgba(MOON_COL, 248))

    # -----------------------------------------------------------------------
    # Distant Peaks, Swirling Abyss Mist & Twin Cliffs
    # -----------------------------------------------------------------------
    def _draw_chasm_and_cliffs(self, d: ImageDraw.ImageDraw, t: float):
        cy = self.cliff_y

        # Distant jagged mountain range (0.45x parallax)
        p_off = self._cam_x * 0.55
        peaks = [(-40, cy + 12), (70, cy - 88), (180, cy - 28), (310, cy - 118), (430, cy - 46), (560, cy - 104), (690, cy - 20)]
        pk_px = [(self._px(x + p_off), self._py(y)) for x, y in peaks]
        d.line(pk_px, fill=(56, 76, 108, 125), width=max(1, int(ps(1.3))))

        # Swirling mist ribbon deep in the chasm (x = 175..455)
        for mi in range(4):
            mx = 240.0 + mi * 62.0 + math.sin(t * 0.8 + mi * 1.4) * 18.0
            my = cy + 68.0 + (mi % 2) * 22.0
            self._glow_oval(mx, my, 68.0, 18.0, MIST_BLUE, 55)

        # LEFT LAUNCH CLIFF (x = -40 .. 178)
        left_cliff = [
            (self._px(-40), self._py(WORLD_H + 40)),
            (self._px(-40), self._py(cy + 4)),
            (self._px(145), self._py(cy - 2)),
            (self._px(178), self._py(cy + 2)),
            (self._px(164), self._py(cy + 46)),
            (self._px(148), self._py(cy + 105)),
            (self._px(136), self._py(WORLD_H + 40)),
        ]
        d.polygon(left_cliff, fill=(6, 9, 14, 248))
        d.line(left_cliff[1:6], fill=rgba(CLIFF_EDGE, 225), width=max(1, int(ps(1.75))))
        # Swaying pine on far left of launch cliff
        sw = math.sin(t * 2.2) * 3.5
        d.line([(self._px(34), self._py(cy + 2)), (self._px(34 + sw), self._py(cy - 112))], fill=(62, 92, 102, 165), width=max(1, int(ps(1.5))))
        for b in range(4):
            fr = 0.28 + b * 0.17
            rx, ry = lerp(34, 34 + sw, fr), lerp(cy, cy - 112, fr)
            sp = (1.0 - fr * 0.7) * 20.0
            d.line([(self._px(rx - sp), self._py(ry + 10)), (self._px(rx), self._py(ry)), (self._px(rx + sp), self._py(ry + 10))], fill=(62, 98, 106, 160), width=max(1, int(ps(1.15))))

        # Falling tiny pebbles off cliff rim during Act 2 hesitation (t=7.2..9.4)!
        if 7.2 <= t <= 9.6:
            for pi in range(3):
                pt = t - (7.2 + pi * 0.42)
                if 0.0 <= pt <= 1.6:
                    px_p = 178.0 + pt * 14.0
                    py_p = cy + 4.0 + pt * pt * 62.0
                    fa = clamp(1.0 - pt / 1.6, 0.0, 1.0)
                    r = ps(1.3)
                    d.ellipse((self._px(px_p) - r, self._py(py_p) - r, self._px(px_p) + r, self._py(py_p) + r), fill=rgba(CLIFF_EDGE, 210 * fa))

        # FAR SUMMIT CLIFF (x = 456 .. 760, elevated heroically by 12u!)
        sy = cy - 12.0
        self._glow_oval(520.0, sy + 4.0, 88.0, 22.0, GOLD_BRIGHT, 52)
        right_cliff = [
            (self._px(492), self._py(WORLD_H + 40)),
            (self._px(472), self._py(sy + 86)),
            (self._px(456), self._py(sy + 4)),
            (self._px(495), self._py(sy - 2)),
            (self._px(760), self._py(sy + 14)),
            (self._px(760), self._py(WORLD_H + 40)),
        ]
        d.polygon(right_cliff, fill=(7, 10, 16, 248))
        d.line(right_cliff[1:5], fill=rgba(GOLD_BRIGHT, 210), width=max(1, int(ps(1.85))))

    # -----------------------------------------------------------------------
    # Kinetic Diagonal Ink-Style Speed Lines (Screenshot Homage!)
    # -----------------------------------------------------------------------
    def _draw_kinetic_speed_lines(self, d: ImageDraw.ImageDraw, t: float, amt: float):
        for x0, y0, ln, w_u, ph in self.speed_lines:
            # Streak swiftly right-to-left & slightly downward matching Marrow's upward-forward trajectory
            u = ((t * 3.4 + ph) % 1.0)
            sx = WORLD_W + 60.0 - u * (WORLD_W + 160.0)
            sy = y0 - (sx - x0) * 0.28
            ex = sx - ln * (0.7 + 0.5 * amt)
            ey = sy + ln * 0.28
            wx0, wy0 = self._cam_x + sx, self._cam_y + sy
            wx1, wy1 = self._cam_x + ex, self._cam_y + ey
            col = GOLD_BRIGHT if int(ph * 10) % 3 == 0 else SWALLOW_CYAN
            self._glow_line((wx0, wy0), (wx1, wy1), col, 95 * amt, w_u * 2.2)
            d.line([(self._px(wx0), self._py(wy0)), (self._px(wx1), self._py(wy1))], fill=rgba((255, 252, 244), 195 * amt), width=max(1, int(ps(w_u * amt))))

    # -----------------------------------------------------------------------
    # Luminous Calligraphic Ink-Brush Swallow (Direct Screenshot Homage!)
    # -----------------------------------------------------------------------
    def _draw_luminous_swallow(self, d: ImageDraw.ImageDraw, t: float):
        if t < 6.8:
            return
        # Swoops down past Marrow at t=8.5..11.2, then rockets effortlessly alongside him across the chasm, spiraling up beside the moon!
        if t < 11.4:
            u = (t - 6.8) / 4.6
            sx = lerp(self._cam_x - 30.0, 295.0, smoothstep(u))
            sy = lerp(195.0, 290.0, u) + math.sin(u * math.pi) * 95.0
        elif t < 18.6:
            u = (t - 11.4) / 7.2
            sx = lerp(210.0, 565.0, u)
            sy = lerp(310.0, 145.0, u) - math.sin(u * math.pi) * 18.0
        else:
            u = (t - 18.6) / 5.4
            sx = 565.0 + math.sin(u * math.pi * 1.4) * 44.0 - u * 55.0
            sy = lerp(145.0, 112.0, smoothstep(u))

        flap = math.sin(t * 10.5)
        self._glow_oval(sx, sy, 26.0, 20.0, SWALLOW_CYAN, 115)
        self._glow_oval(sx, sy, 12.0, 10.0, GOLD_BRIGHT, 125)

        # Flowing shimmering starlight wake ribbon behind swallow!
        w_pts = []
        for k in range(10):
            f = k / 9.0
            w_pts.append((sx - f * 48.0, sy + f * 14.0 + math.sin(t * 7.0 - f * 4.0) * 3.5))
        for k in range(len(w_pts) - 1):
            fa = (1.0 - k / 9.0) * 0.85
            self._glow_line(w_pts[k], w_pts[k + 1], SWALLOW_CYAN, 130 * fa, 3.2)
            d.line([(self._px(w_pts[k][0]), self._py(w_pts[k][1])), (self._px(w_pts[k + 1][0]), self._py(w_pts[k + 1][1]))], fill=rgba((245, 252, 255), 185 * fa), width=max(1, int(ps(1.3 * fa))))

        # Sleek swept-back ink-brush swallow silhouette (forked tail + sweeping crescent wings!)
        # Upper sweeping wing
        uw = quad_pts((self._px(sx + 2), self._py(sy - 2)), (self._px(sx - 10), self._py(sy - 20 + flap * 9)), (self._px(sx - 26), self._py(sy - 28 + flap * 16)), 10)
        uw_b = quad_pts((self._px(sx - 26), self._py(sy - 28 + flap * 16)), (self._px(sx - 12), self._py(sy - 8 + flap * 6)), (self._px(sx - 4), self._py(sy + 1)), 10)
        d.polygon(uw + uw_b, fill=(10, 18, 28, 240))
        d.line(uw + uw_b, fill=rgba((235, 250, 255), 250), width=max(1, int(ps(1.65))))

        # Lower sweeping wing
        lw = quad_pts((self._px(sx + 1), self._py(sy + 2)), (self._px(sx - 6), self._py(sy + 14 - flap * 7)), (self._px(sx - 19), self._py(sy + 21 - flap * 12)), 10)
        lw_b = quad_pts((self._px(sx - 19), self._py(sy + 21 - flap * 12)), (self._px(sx - 10), self._py(sy + 8 - flap * 4)), (self._px(sx - 6), self._py(sy + 1)), 10)
        d.polygon(lw + lw_b, fill=(10, 18, 28, 236))
        d.line(lw + lw_b, fill=rgba(SWALLOW_CYAN, 245), width=max(1, int(ps(1.5))))

        # Streamlined swallow body + signature forked tail!
        d.polygon([(self._px(sx + 12), self._py(sy - 2)), (self._px(sx + 2), self._py(sy - 5)), (self._px(sx - 12), self._py(sy + 2)), (self._px(sx + 2), self._py(sy + 4))], fill=(10, 18, 28, 248), outline=rgba((255, 252, 240), 250))
        draw_quad(d, (self._px(sx - 10), self._py(sy + 2)), (self._px(sx - 22), self._py(sy + 4)), (self._px(sx - 32), self._py(sy + 1)), rgba((238, 250, 255), 245), ps(1.5), 8)
        draw_quad(d, (self._px(sx - 10), self._py(sy + 3)), (self._px(sx - 20), self._py(sy + 9)), (self._px(sx - 28), self._py(sy + 11)), rgba(SWALLOW_CYAN, 235), ps(1.3), 8)

    # -----------------------------------------------------------------------
    # Silver Woodland Wolf Companion (Encourages & Leaps Alongside Marrow!)
    # -----------------------------------------------------------------------
    def _draw_wolf_companion(self, d: ImageDraw.ImageDraw, t: float):
        cy = self.cliff_y
        if t < 6.4:
            return
        if t < 9.2:
            u = smoothstep((t - 6.4) / 2.6)
            wx, wy = lerp(24.0, 96.0, u), cy + 2.0
            wa, wp, sit, happy = max(0.0, math.sin(u * math.pi)) ** 0.45, t * 7.5, 0.0, False
        elif t < 11.8:
            wx, wy = 96.0, cy + 2.0
            wa, wp, sit, happy = 0.0, 0.0, 0.0, False
        elif t < 13.6:
            u = (t - 11.8) / 1.8
            wx, wy = lerp(96.0, 168.0, u * u), cy + 2.0
            wa, wp, sit, happy = 1.0, t * 11.0, 0.0, False
        elif t < 18.6:
            u = (t - 13.6) / 5.0
            wx = lerp(168.0, 470.0, u)
            wy = lerp(cy + 2.0, cy - 10.0, u) - math.sin(u * math.pi) * 96.0
            wa, wp, sit, happy = 0.65, t * 5.0, 0.0, True
        else:
            u = smoothstep((t - 18.6) / 1.4)
            wx, wy = lerp(470.0, 488.0, u), cy - 10.0
            wa, wp = max(0.0, math.sin(u * math.pi)), t * 6.0
            sit = smoothstep((t - 20.0) / 1.0)
            happy = True

        fur = (204, 224, 244, 245)
        far = (116, 140, 168, 218)
        sh_x, sh_y = wx + 7.0, wy - 13.5 - sit * 2.5
        hp_x, hp_y = wx - 8.5, wy - 12.0 + sit * 7.0
        in_leap = (13.6 <= t < 18.6)
        for ax, ay, ph_o, is_f, is_near in [
            (hp_x - 1.0, hp_y + 2.0, math.pi, False, False),
            (sh_x - 1.0, sh_y + 2.2, 0.0, True, False),
            (hp_x + 1.0, hp_y + 2.0, 0.0, False, True),
            (sh_x + 1.0, sh_y + 2.2, math.pi, True, True),
        ]:
            if in_leap:
                px_ft = ax + (11.5 if is_f else -12.5) + (1.8 if is_near else -1.5)
                py_ft = ay + (4.5 if is_f else 6.5)
                kx = (ax + px_ft) * 0.5 + (1.5 if is_f else -1.5)
                ky = (ay + py_ft) * 0.5 + 1.5
            else:
                sw = math.sin(wp + ph_o) * wa
                lift = max(0.0, -math.cos(wp + ph_o)) * wa * 4.5
                px_ft = ax + sw * 7.5 + (3.0 if (sit > 0.3 and not is_f) else 0.0)
                py_ft = wy - lift
                kx = (ax + px_ft) * 0.5 + (2.0 if not is_f else -1.4)
                ky = (ay + py_ft) * 0.5
            d.line([(self._px(ax), self._py(ay)), (self._px(kx), self._py(ky)), (self._px(px_ft), self._py(py_ft))], fill=fur if is_near else far, width=max(1, int(ps(1.45))))
        wag = math.sin(t * (7.5 if happy else 3.2)) * 3.8
        draw_quad(d, (self._px(hp_x - 3.0), self._py(hp_y)), (self._px(hp_x - 12.0), self._py(hp_y - 3.0 + wag * 0.5)), (self._px(hp_x - 17.5), self._py(hp_y - 8.5 + wag)), fur, ps(2.0), 10)
        bt = quad_pts((self._px(sh_x + 4.5), self._py(sh_y - 3.2)), (self._px(wx), self._py(lerp(sh_y, hp_y, 0.5) - 5.0)), (self._px(hp_x - 3.8), self._py(hp_y - 2.0)), 10)
        bb = quad_pts((self._px(hp_x - 3.0), self._py(hp_y + 4.0)), (self._px(wx + 1.5), self._py(lerp(sh_y, hp_y, 0.5) + 4.4)), (self._px(sh_x + 3.8), self._py(sh_y + 5.0)), 10)
        d.polygon(bt + bb, fill=(6, 9, 14, 246))
        d.line(bt + bb + [bt[0]], fill=fur, width=max(1, int(ps(1.45))))
        hx, hy = sh_x + 7.5, sh_y - 6.2
        hd = [(self._px(hx - 4.0), self._py(hy + 3.8)), (self._px(hx - 4.4), self._py(hy - 3.8)), (self._px(hx + 2.0), self._py(hy - 4.2)), (self._px(hx + 8.5), self._py(hy - 0.4)), (self._px(hx + 4.8), self._py(hy + 3.4))]
        d.polygon(hd, fill=(6, 9, 14, 248))
        d.line(hd + [hd[0]], fill=fur, width=max(1, int(ps(1.4))))
        d.polygon([(self._px(hx - 2.4), self._py(hy - 3.8)), (self._px(hx - 4.0), self._py(hy - 9.4)), (self._px(hx + 0.6), self._py(hy - 4.2))], fill=(6, 9, 14, 245), outline=fur)
        if happy:
            draw_quad(d, (self._px(hx + 0.8), self._py(hy - 0.8)), (self._px(hx + 2.4), self._py(hy - 2.2)), (self._px(hx + 4.0), self._py(hy - 0.8)), rgba(GOLD_BRIGHT, 250), ps(1.35), 8)
        else:
            d.ellipse((self._px(hx + 2.2 - 1.3), self._py(hy - 2.3), self._px(hx + 2.2 + 1.3), self._py(hy)), fill=rgba(GOLD_BRIGHT, 250))

    # -----------------------------------------------------------------------
    # MARROW — Heartbeat at Edge -> Coiled Sprint -> Iconic Mid-Air Leap -> Summit!
    # -----------------------------------------------------------------------
    def _draw_marrow(self, d: ImageDraw.ImageDraw, t: float, mx: float, my: float, mode: str, u: float, speed_amt: float):
        edge_col = (204, 222, 242, 248)
        dim_edge = (120, 140, 166, 222)
        trim_col = (236, 200, 138, 244)
        eye_col = (255, 226, 132, 255)

        # Forward lean & crouch depending on action phase!
        lean = 0.0
        crouch = 0.0
        happy = (mode == "summit_victory" and u > 0.6)
        if mode == "edge_peer":
            lean = 4.5
        elif mode == "crouch_ready":
            lean = 10.0 * u
            crouch = 7.5 * u
        elif mode == "sprint":
            lean = 13.5
            crouch = 5.5
        elif mode == "leap":
            # Iconic dynamic forward mid-air runner pose echoing the user's screenshot!
            lean = 15.0
            crouch = 4.0

        breath = math.sin(t * 2.8) * 1.0
        hip_x, hip_y = mx, my - 23.0 + crouch - breath * 0.4
        sh_x, sh_y = hip_x + 2.5 + lean, hip_y - 20.5 + crouch * 0.3 - breath

        # Blazing golden afterimage ribbons during FULL SPEED sprint & leap!
        if mode in ("sprint", "leap"):
            for ai in range(1, 5):
                ax = mx - ai * 13.0
                ay = my - 26.0 + (ai * 3.5 if mode == "leap" else 0.0)
                self._glow_oval(ax, ay, 15.0, 20.0, GOLD_BRIGHT if ai <= 2 else EMBER_OUTER, 78 / ai)
                draw_quad(d, (self._px(ax - 12), self._py(ay - 8)), (self._px(ax), self._py(ay)), (self._px(ax + 12), self._py(ay + 8)), rgba(GOLD_BRIGHT, 115 / ai), ps(2.0), 8)

        # 1. Dynamic 5-strand flowing scarlet cape & scarf (whips dramatically backward at full speed!)
        cape_len = 24.0 + speed_amt * 38.0
        for ci in range(5):
            f = ci / 4.0
            cw = math.sin(t * (9.5 if speed_amt > 0.3 else 3.4) - ci * 0.8) * (5.2 if speed_amt > 0.3 else 3.0)
            col = SCARF_HI if ci == 0 else (rgba(GOLD_BRIGHT, 235) if ci == 4 else rgba(SCARF_RED, 240))
            draw_quad(
                d,
                (self._px(sh_x - 3.5), self._py(sh_y + 1.5 + f * 2.2)),
                (self._px(sh_x - cape_len * 0.55), self._py(sh_y + 8.0 + f * 5.0 + cw * 0.5)),
                (self._px(sh_x - cape_len - f * 8.0), self._py(sh_y + 16.0 + f * 9.0 + cw - speed_amt * 12.0)),
                col,
                ps(1.85 if ci in (0, 4) else 1.25),
                12,
            )

        # 2. Articulated armored legs (standing -> sprint cycle -> iconic high-knee mid-air leap!)
        if mode == "leap":
            # Front knee tucked high & forward, back leg trailing powerfully behind (just like the screenshot!)
            legs = [
                (-1, (hip_x - 16.0, hip_y + 11.0), (hip_x - 28.0, hip_y + 22.0), dim_edge),
                (1, (hip_x + 15.0, hip_y - 4.0), (hip_x + 9.0, hip_y + 14.0), edge_col),
            ]
        elif mode == "sprint":
            ph = t * 15.0
            legs = []
            for side, po, col in [(-1, 0.0, dim_edge), (1, math.pi, edge_col)]:
                sw = math.sin(ph + po)
                ft = (hip_x + sw * 15.0, my - max(0.0, -math.cos(ph + po)) * 8.0)
                kn = ((hip_x + ft[0]) * 0.5 + 5.5, (hip_y + ft[1]) * 0.5)
                legs.append((side, kn, ft, col))
        else:
            st = 8.5 if mode == "crouch_ready" else 7.0
            legs = [
                (-1, (hip_x - st * 0.5 + 3.0, (hip_y + my) * 0.5), (hip_x - st, my), dim_edge),
                (1, (hip_x + st * 0.6 + 4.0, (hip_y + my) * 0.5), (hip_x + st + 2.0, my), edge_col),
            ]
        for side, kn, ft, col in legs:
            self._draw_limb(d, (hip_x + side * 1.5, hip_y), kn, 2.5, 2.0, col, dim_edge)
            self._draw_limb(d, kn, (ft[0], ft[1] - 2.5), 2.0, 2.2, col, dim_edge)
            d.rounded_rectangle((self._px(ft[0] - 3.4), self._py(ft[1] - 4.2), self._px(ft[0] + 5.4), self._py(ft[1] + 0.6)), radius=int(ps(1.5)), fill=(6, 8, 12, 248), outline=col, width=max(1, int(ps(1.4))))

        # 3. Far arm (sweeps back dramatically in leap!)
        if mode == "leap":
            l_el, l_hn = (sh_x - 10.0, sh_y + 5.0), (sh_x - 22.0, sh_y + 2.0)
        elif mode == "sprint":
            asw = math.sin(t * 15.0) * 10.0
            l_el, l_hn = (sh_x + asw * 0.5, sh_y + 9.0), (sh_x + asw, sh_y + 12.0)
        else:
            l_el, l_hn = (sh_x + 5.5, sh_y + 9.5), (sh_x + 11.0, sh_y + 16.5)
        self._draw_limb(d, (sh_x + 2.0, sh_y + 2.0), l_el, 2.0, 1.7, dim_edge, dim_edge)
        self._draw_limb(d, l_el, l_hn, 1.7, 2.0, edge_col, dim_edge)

        # 4. Sculpted Cuirass Torso + Pulsing Heartbeat Ember Core!
        torso = [
            (self._px(sh_x - 5.5), self._py(sh_y + 1.0)),
            (self._px(sh_x + 6.5), self._py(sh_y + 1.5)),
            (self._px(hip_x + 5.0), self._py(hip_y)),
            (self._px(hip_x - 4.8), self._py(hip_y)),
        ]
        d.polygon(torso, fill=(6, 8, 12, 246))
        d.line(torso + [torso[0]], fill=edge_col, width=max(1, int(ps(1.55))))
        # Heart pulse flares vividly during Act 1-2 nervous heartbeat & blazes bright during leap!
        hp_rate = 6.5 if t < 11.4 else 11.0
        hp = 0.85 + 0.35 * (0.5 + 0.5 * math.sin(t * hp_rate)) + speed_amt * 0.45
        hx_c, hy_c = lerp(hip_x, sh_x, 0.58) + 2.0, lerp(hip_y, sh_y, 0.58)
        self._glow_oval(hx_c, hy_c, 9.5 * hp, 9.5 * hp, GOLD_BRIGHT, 130 * min(1.4, hp))
        for ri in range(3):
            ry = sh_y + 5.0 + ri * 3.6
            rx = lerp(sh_x, hip_x, 0.25 + ri * 0.22) + 1.8
            d.line([(self._px(rx - 3.6), self._py(ry)), (self._px(rx + 3.6), self._py(ry))], fill=(238, 230, 214, 228), width=max(1, int(ps(1.25))))
        d.ellipse((self._px(hx_c - 2.0), self._py(hy_c - 2.0), self._px(hx_c + 2.0), self._py(hy_c + 2.0)), fill=rgba(GOLD_BRIGHT, 250))

        # 5. Near arm (pumps forward / sweeps back dramatically in mid-air!)
        if mode == "leap":
            r_el, r_hn = (sh_x + 9.0, sh_y + 4.0), (sh_x + 20.0, sh_y - 3.0)
        elif mode == "sprint":
            asw = -math.sin(t * 15.0) * 11.0
            r_el, r_hn = (sh_x - 2.0 + asw * 0.5, sh_y + 9.0), (sh_x + asw, sh_y + 11.5)
        elif mode == "summit_victory" and u > 0.5:
            # Heroic fist / lantern-raise celebration!
            vu = smoothstep((u - 0.5) / 0.5)
            r_el, r_hn = (sh_x + 4.5, lerp(sh_y + 10.0, sh_y + 1.0, vu)), (sh_x + 11.5, lerp(sh_y + 16.5, sh_y - 11.0, vu))
        else:
            r_el, r_hn = (sh_x - 2.5, sh_y + 10.0), (sh_x + 3.5, sh_y + 17.0)
        self._draw_limb(d, (sh_x - 3.0, sh_y + 2.0), r_el, 2.2, 1.85, edge_col, dim_edge)
        self._draw_limb(d, r_el, r_hn, 1.85, 2.1, edge_col, dim_edge)
        d.rounded_rectangle((self._px(sh_x - 7.5), self._py(sh_y - 2.0), self._px(sh_x + 2.5), self._py(sh_y + 5.8)), radius=int(ps(3.6)), fill=(6, 8, 12, 248), outline=edge_col, width=max(1, int(ps(1.5))))

        # 6. 3/4 Dark Souls Fluted Helmet + Expressive Glowing Eyes
        hx, hy = sh_x + 1.8, sh_y - 10.2
        helm = [
            (self._px(hx - 5.4), self._py(hy + 7.4)), (self._px(hx - 8.2), self._py(hy + 1.0)),
            (self._px(hx - 7.0), self._py(hy - 5.5)), (self._px(hx - 1.0), self._py(hy - 9.8)),
            (self._px(hx + 6.4), self._py(hy - 5.8)), (self._px(hx + 9.8), self._py(hy - 0.8)),
            (self._px(hx + 6.4), self._py(hy + 6.2)), (self._px(hx - 0.2), self._py(hy + 8.6)),
        ]
        d.polygon(helm, fill=(6, 8, 12, 250))
        d.line(helm + [helm[0]], fill=edge_col, width=max(1, int(ps(1.55))))
        d.line([helm[4], helm[5], helm[6]], fill=rgba(GOLD_BRIGHT, 230), width=max(1, int(ps(1.7))))
        d.line([(self._px(hx - 0.8), self._py(hy - 0.9)), (self._px(hx + 8.6), self._py(hy - 0.9))], fill=trim_col, width=max(1, int(ps(1.1))))
        for ex, erx in [(2.2, 1.85), (6.0, 1.25)]:
            self._glow_oval(hx + ex, hy - 0.8, 4.5, 4.5, GOLD_BRIGHT, 150)
            if happy:
                draw_quad(d, (self._px(hx + ex - erx), self._py(hy - 0.3)), (self._px(hx + ex), self._py(hy - 2.3)), (self._px(hx + ex + erx), self._py(hy - 0.3)), eye_col, ps(1.65), 8)
            elif mode in ("crouch_ready", "sprint", "leap"):
                # Fierce exhilarated glowing eyes + wind-trail spark!
                d.polygon([(self._px(hx + ex - erx), self._py(hy - 1.8)), (self._px(hx + ex + erx), self._py(hy - 0.9)), (self._px(hx + ex + erx * 0.4), self._py(hy + 0.7)), (self._px(hx + ex - erx * 0.8), self._py(hy + 0.3))], fill=eye_col)
            else:
                d.ellipse((self._px(hx + ex - erx), self._py(hy - 2.2), self._px(hx + ex + erx), self._py(hy + 0.6)), fill=eye_col)

    def _draw_limb(self, d: ImageDraw.ImageDraw, p0, p1, w0, w1, c_hi, c_lo):
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dy)
        if L < 0.4:
            return
        nx, ny = -dy / L, dx / L
        poly = [
            (self._px(p0[0] + nx * w0), self._py(p0[1] + ny * w0)),
            (self._px(p1[0] + nx * w1), self._py(p1[1] + ny * w1)),
            (self._px(p1[0] - nx * w1), self._py(p1[1] - ny * w1)),
            (self._px(p0[0] - nx * w0), self._py(p0[1] - ny * w0)),
        ]
        d.polygon(poly, fill=(6, 8, 12, 244))
        d.line([poly[0], poly[1]], fill=c_hi, width=max(1, int(ps(1.35))))
        d.line([poly[3], poly[2]], fill=c_lo, width=max(1, int(ps(1.15))))

    # -----------------------------------------------------------------------
    # Golden Ember Spark Bursts on Launch (t=13.2) & Summit Landing (t=18.2)
    # -----------------------------------------------------------------------
    def _draw_action_sparks(self, d: ImageDraw.ImageDraw, t: float):
        for et, ex0, ey0 in [(13.2, 174.0, self.cliff_y), (18.2, 488.0, self.cliff_y - 12.0)]:
            dt = t - et
            if 0.0 <= dt <= 1.4:
                u = dt / 1.4
                self._glow_oval(ex0, ey0 - 6.0, 32.0 * (1.0 - u * 0.4), 22.0 * (1.0 - u * 0.4), GOLD_BRIGHT, 165 * (1.0 - u))
                for dx, dy, spd, sz in self.sparks:
                    sx = ex0 + dx * spd * u
                    sy = ey0 - 4.0 + dy * spd * u + u * u * 36.0
                    fa = max(0.0, 1.0 - u) ** 0.75
                    self._glow_oval(sx, sy, 5.5 * fa, 5.5 * fa, GOLD_BRIGHT, 125 * fa)
                    r = ps(sz * fa)
                    d.ellipse((self._px(sx) - r, self._py(sy) - r, self._px(sx) + r, self._py(sy) + r), fill=rgba((255, 255, 255), 245 * fa))

    # -----------------------------------------------------------------------
    # Typography — Series Header + Inspirational Quote Captions
    # -----------------------------------------------------------------------
    def _draw_typography(self, d: ImageDraw.ImageDraw, t: float):
        badge = "PIXEL BONE  ·  GENTLE REMINDER"
        tb = d.textbbox((0, 0), badge, font=self.font_pill)
        d.text(((W - (tb[2] - tb[0])) / 2, 106), badge, font=self.font_pill, fill=(218, 230, 246, 182))

        title = "Full Speed Ahead"
        tt = d.textbbox((0, 0), title, font=self.font_title)
        d.text(((W - (tt[2] - tt[0])) / 2, 152), title, font=self.font_title, fill=rgba(GOLD_BRIGHT, 238))

        for t0, t1, text, is_hero in CAPTIONS:
            if t0 <= t <= t1:
                a = smoothstep(min(clamp((t - t0) / 0.55, 0.0, 1.0), clamp((t1 - t) / 0.55, 0.0, 1.0)))
                font = self.font_hero_cap if is_hero else self.font_caption
                lines = text.split("\n")
                base_y = 638.0 + (1.0 - a) * 14.0
                for li, line in enumerate(lines):
                    lb = d.textbbox((0, 0), line, font=font)
                    lw = lb[2] - lb[0]
                    lx = (W - lw) / 2
                    ly = base_y + li * 68.0
                    if is_hero:
                        # Subtle glowing golden highlight stroke beneath "go full speed ahead."
                        d.rounded_rectangle((lx - 18, ly + 46, lx + lw + 18, ly + 62), radius=8, fill=rgba(EMBER_OUTER, 95 * a))
                    d.text((lx + 2, ly + 3), line, font=font, fill=(0, 0, 0, int(205 * a)))
                    d.text((lx, ly), line, font=font, fill=rgba(GOLD_BRIGHT if is_hero else (252, 248, 240), 250 * a))


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

    mp4_path = OUT_DIR / "Pixel Bone - Full Speed Ahead.mp4"
    wav_path = OUT_DIR / ".tmp_full_speed_ahead.wav"

    print(f"Synthesizing stereo audio -> {wav_path}", flush=True)
    synthesize_audio(wav_path)

    renderer = FullSpeedAheadRenderer()
    total_frames = int(round(DURATION * FPS))
    preview_marks = {
        int(round(8.80 * FPS)): PREVIEW_DIR / "beat_01_edge_and_swallow.jpg",
        int(round(15.20 * FPS)): PREVIEW_DIR / "beat_02_full_speed_leap.jpg",
        int(round(20.60 * FPS)): PREVIEW_DIR / "beat_03_summit_victory.jpg",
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
