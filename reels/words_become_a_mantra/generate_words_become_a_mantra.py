#!/usr/bin/env python3
"""
Pixel Bone, 60 fps Cinema Episode:
"Words Become a Mantra"

Inspired by:
  "Words gain power once spoken, just as a sage's words become a true mantra."

Features:
  - True 60 fps (1,560 frames @ 1080x1920, H.264 + 48 kHz stereo AAC)
  - Unhelmeted Marrow (bare calligraphic skeleton skull gazing peacefully up at the stars,
    with his Dark Souls fluted helmet resting quietly beside him on the mossy ridge)
  - Active golden harp playing with articulated strumming hand, vibrating harp strings,
    rising golden sound-wave ripples, and sparkling musical notes igniting constellations
  - Real 10-node Verlet cloth physics for Marrow's 3-strand scarlet scarf/cape
  - Curled Silver Woodland Wolf listening by the bonfire + gliding Great Horned Owl
  - Strictly comma-only captions (zero em-dashes anywhere in the video)
  - 48 kHz stereo acoustic harp, celesta, singing-bowl harmonic drone & warm hearth audio
"""

from __future__ import annotations

import math
import subprocess
import wave
from dataclasses import dataclass
from multiprocessing import Pool
from pathlib import Path
from typing import List, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# ---------------------------------------------------------------------------
# Output & Video Configuration (True 60 fps Vertical HD Cinema!)
# ---------------------------------------------------------------------------
OUT_DIR = Path(__file__).resolve().parent
PREVIEW_DIR = OUT_DIR / "previews"
W, H = 1080, 1920
FPS = 60
SR = 48000
DURATION = 26.0
TOTAL_FRAMES = int(round(DURATION * FPS))

SCALE = W / 320.0  # 3.375 px per logical unit
WORLD_W = 320.0
WORLD_H = H / SCALE  # 568.8889

FONT_SERIF_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
FONT_SANS_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

# Palette — Starlight Ridge OLED, Warm Hearth Gold, Ivory Bone & Mantra Cyan
SKY_TOP = (10, 20, 52)
MOON_COL = (240, 246, 255)
GOLD_BRIGHT = (255, 232, 146)
EMBER_OUTER = (244, 122, 48)
SCARF_RED = (212, 74, 68)
SCARF_HI = (254, 160, 126)
BONE_IVORY = (242, 236, 224)
BONE_SHADE = (164, 174, 192)
MANTRA_CYAN = (156, 236, 248)
AURORA_TEAL = (76, 214, 188)
AURORA_GOLD = (232, 196, 118)
PINE_COL = (52, 86, 94)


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
# Pre-Simulated 60 fps Physics & Musical Timeline (1,560 frames)
# ---------------------------------------------------------------------------
@dataclass
class FrameSim:
    fi: int
    t: float
    cam_x: float
    cam_y: float
    cam_zoom: float
    cape_strands: List[List[Tuple[float, float]]]
    strum_phase: float     # smooth continuous harp strumming hand cycle
    strum_energy: float    # 0.35 soft intro -> 1.0 radiant mantra bloom
    constellation_u: float # 0..1 golden constellation resonance awakening with song
    aurora_u: float        # 0..1 sky aurora resonance
    gaze_pitch: float      # negative degrees = bare skull gazing gently up at the stars!
    happy_u: float         # 0..1 peaceful crescent smile eyes


# Harp pluck timestamps (synchronized between visuals, sound-waves & stereo audio!)
HARP_NOTES: List[Tuple[float, float, float]] = [
    # Act 1: Soft solitary opening notes in D-major pentatonic
    (1.0, 293.66, 2.2), (2.1, 369.99, 2.0), (3.2, 440.00, 2.4), (4.5, 587.33, 2.6),
    (5.8, 440.00, 2.2),
    # Act 2: "Words gain power once spoken," — fuller flowing arpeggios
    (7.3, 293.66, 1.8), (7.9, 369.99, 1.8), (8.5, 440.00, 2.0), (9.2, 587.33, 2.2),
    (10.0, 659.25, 2.0), (10.7, 739.99, 2.2), (11.5, 587.33, 2.0), (12.3, 440.00, 2.2),
    (13.1, 587.33, 2.0),
    # Act 3: "just as a sage's words become a true mantra." — radiant soaring harp resonance!
    (14.3, 293.66, 2.2), (14.8, 440.00, 2.0), (15.3, 587.33, 2.2), (15.8, 739.99, 2.4),
    (16.4, 880.00, 2.8), (17.1, 1174.66, 3.0), (17.9, 880.00, 2.4), (18.6, 739.99, 2.4),
    (19.4, 659.25, 2.6), (20.1, 587.33, 2.6),
    # Act 4: "Speak gently, let the stars carry your song." — serene shimmering resolve
    (21.2, 440.00, 2.8), (21.9, 587.33, 3.0), (22.6, 739.99, 3.2), (23.3, 880.00, 3.4),
    (24.1, 1174.66, 3.0),
]


def simulate_timeline() -> List[FrameSim]:
    gy = 434.0
    knight_x = 114.0
    dt = 1.0 / FPS

    # 3-strand 10-node Verlet cloth scarf/cape
    n_nodes = 10
    seg_len = 3.5
    strands_curr = [[(knight_x - 3.0 - i * seg_len, gy - 30.0 + i * 2.0) for i in range(n_nodes)] for _ in range(3)]
    strands_prev = [list(s) for s in strands_curr]

    cam_x, cam_y, cam_zoom = 0.0, 0.0, 1.0
    frames: List[FrameSim] = []

    for fi in range(TOTAL_FRAMES):
        t = fi * dt
        strum_energy = 0.45 + 0.55 * smootherstep(clamp((t - 7.0) / 8.5, 0.0, 1.0))
        const_u = 0.14 + 0.86 * smootherstep(clamp((t - 7.5) / 10.5, 0.0, 1.0))
        aurora_u = 0.28 + 0.72 * smootherstep(clamp((t - 13.8) / 4.5, 0.0, 1.0))

        # Bare skull tilts gently upward gazing at the stars & constellations!
        gaze_pitch = lerp(-12.0, -22.0, smootherstep(clamp((t - 6.0) / 10.0, 0.0, 1.0))) + math.sin(t * 0.75) * 2.5
        happy_u = smootherstep(clamp((t - 14.0) / 1.8, 0.0, 1.0))

        # Living cinema camera: gentle slow push-in toward Marrow's unhelmeted face & harp -> wide starry sky pull-back!
        if t < 13.5:
            u = smootherstep(t / 13.5)
            tx, ty, tz = lerp(-4.0, -10.0, u), lerp(4.0, -4.0, u), lerp(1.00, 1.13, u)
        else:
            u = smootherstep(clamp((t - 13.5) / 7.5, 0.0, 1.0))
            tx, ty, tz = lerp(-10.0, 2.0, u), lerp(-4.0, -14.0, u), lerp(1.13, 0.94, u)

        cam_x += (tx - cam_x) * (1.0 - math.exp(-dt * 2.6))
        cam_y += (ty - cam_y) * (1.0 - math.exp(-dt * 2.6))
        cam_zoom += (tz - cam_zoom) * (1.0 - math.exp(-dt * 2.2))
        bx = math.sin(t * 0.58) * 1.0
        by = math.cos(t * 0.46) * 1.1

        # Verlet cloth scarf/cape gently floating on night ridge breeze
        breath = math.sin(t * 1.9) * 0.8
        hip_y = gy - 9.5
        sh_x_a = knight_x - 2.0
        sh_y_a = hip_y - 21.0 - breath
        wind_x = -20.0 - math.sin(t * 1.1) * 9.0 - aurora_u * 8.0

        for si in range(3):
            curr, prev = strands_curr[si], strands_prev[si]
            anchor = (sh_x_a - si * 0.7, sh_y_a + 1.6 + si * 1.5)
            curr[0] = anchor
            prev[0] = anchor
            grav = 72.0 + si * 9.0
            for i in range(1, n_nodes):
                cx, cy = curr[i]
                px0, py0 = prev[i]
                vx, vy = (cx - px0) * 0.945, (cy - py0) * 0.945
                flut = math.sin(t * (4.6 + si * 0.9) - i * 0.7) * 10.5
                nx = cx + vx + (wind_x - si * 4.0) * dt * dt * 7.5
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

        frames.append(FrameSim(
            fi=fi, t=t,
            cam_x=cam_x + bx, cam_y=cam_y + by, cam_zoom=cam_zoom,
            cape_strands=[list(s) for s in strands_curr],
            strum_phase=t * 3.6, strum_energy=strum_energy,
            constellation_u=const_u, aurora_u=aurora_u,
            gaze_pitch=gaze_pitch, happy_u=happy_u,
        ))
    return frames


# ---------------------------------------------------------------------------
# 48 kHz Stereo Acoustic Harp, Celesta & Sacred Singing-Bowl Mantra Score
# ---------------------------------------------------------------------------
def synthesize_audio(wav_path: Path) -> None:
    rng = np.random.default_rng(20261222)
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

    # 1. Soft ridge wind & gentle warm campfire crackles
    noise = rng.standard_normal(n)
    wind = np.convolve(noise, np.ones(74) / 74.0, mode="same")
    left += wind * 0.042
    right += np.roll(wind, 1050) * 0.042

    for _ in range(85):
        ct = float(rng.uniform(0.2, DURATION - 0.3))
        clen = int(rng.uniform(0.010, 0.028) * SR)
        cdt = np.arange(clen) / SR
        add_seg(ct, rng.standard_normal(clen) * np.exp(-cdt * 195.0), pan=float(rng.uniform(-0.2, 0.3)), gain=float(rng.uniform(0.035, 0.095)))

    # 2. Sacred Tibetan Singing-Bowl & Warm Harmonic Pad (awakens gently with the mantra!)
    bowl_env = np.clip((t - 6.5) / 3.0, 0.0, 1.0) * (0.55 + 0.55 * np.clip((t - 14.0) / 2.0, 0.0, 1.0)) * np.clip((DURATION - t) / 2.0, 0.0, 1.0)
    shimmer = 1.0 + 0.08 * np.sin(2 * np.pi * 1.8 * t)
    bowl = (
        0.048 * np.sin(2 * np.pi * 146.83 * t)          # D3 fundamental
        + 0.034 * np.sin(2 * np.pi * 220.00 * t)        # A3 fifth
        + 0.024 * np.sin(2 * np.pi * 293.66 * t)        # D4 octave
        + 0.014 * np.sin(2 * np.pi * 406.00 * t) * shimmer  # authentic singing-bowl overtone
    ) * bowl_env
    left += bowl
    right += bowl

    # 3. Expressive Acoustic Golden Harp Plucks + Shimmering Starlight Celesta Echoes!
    for idx, (nt, freq, dur) in enumerate(HARP_NOTES):
        mlen = int(dur * SR)
        mt = np.arange(mlen) / SR
        env = np.minimum(mt / 0.010, 1.0) * np.exp(-mt * 1.45)
        harp = (
            0.60 * np.sin(2 * np.pi * freq * mt)
            + 0.25 * np.sin(2 * np.pi * freq * 2.0 * mt) * np.exp(-mt * 3.0)
            + 0.10 * np.sin(2 * np.pi * freq * 3.0 * mt) * np.exp(-mt * 6.0)
            + 0.05 * np.sin(2 * np.pi * freq * 4.0 * mt) * np.exp(-mt * 9.5)
        ) * env
        pan = -0.15 + 0.30 * math.sin(idx * 0.7)
        add_seg(nt, harp, pan=pan, gain=0.175 if nt >= 14.0 else 0.145)

        # Delicate octave-up celesta star-sparkle echo starting in Act 2-4!
        if nt >= 7.2:
            clen = int(1.6 * SR)
            cdt = np.arange(clen) / SR
            cenv = np.minimum(cdt / 0.012, 1.0) * np.exp(-cdt * 2.4)
            cel = (0.72 * np.sin(2 * np.pi * freq * 2.0 * cdt) + 0.22 * np.sin(2 * np.pi * freq * 4.0 * cdt) * np.exp(-cdt * 6.0)) * cenv
            add_seg(nt + 0.16, cel, pan=0.35 * math.cos(idx * 0.9), gain=0.065)

    # 4. Soft distant owl double-hoot in serene finale (t=22.4s)
    for oi, ot in enumerate([22.4, 22.95]):
        olen = int(0.42 * SR)
        odt = np.arange(olen) / SR
        of = 485.0 - 45.0 * odt if oi == 0 else 440.0 - 52.0 * odt
        oph = 2 * np.pi * np.cumsum(of) / SR
        add_seg(ot, np.sin(oph) * (np.sin(np.pi * odt / 0.42) ** 1.4), pan=0.36, gain=0.10)

    fade = np.clip(t / 0.75, 0.0, 1.0) * np.clip((DURATION - t) / 1.3, 0.0, 1.0)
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
# 60 fps Cinema Renderer — Bare-Skull Marrow Playing Harp Under the Stars!
# ---------------------------------------------------------------------------
class WordsBecomeMantraRenderer:
    def __init__(self):
        self.gy = 434.0
        self.knight_x = 114.0
        self.fire_x = 186.0
        self.fire_y = self.gy + 2.0
        self.rng = np.random.default_rng(202612222)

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
                float(self.rng.uniform(-30, 360)),
                float(self.rng.uniform(16, 285)),
                float(self.rng.uniform(0.65, 1.80)),
                float(self.rng.uniform(0, 6.28)),
                float(self.rng.uniform(1.0, 2.8)),
            )
            for _ in range(92)
        ]

        self.fireflies = [
            (
                float(self.rng.uniform(14, WORLD_W - 14)),
                float(self.rng.uniform(230, self.gy - 10)),
                float(self.rng.uniform(6.0, 18.0)),
                float(self.rng.uniform(5.0, 15.0)),
                float(self.rng.uniform(0.45, 1.15)),
                float(self.rng.uniform(0, 6.28)),
                bool(i % 2 == 0),
            )
            for i in range(22)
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

    def _glow_line(self, p0, p1, rgb: Tuple[int, int, int], alpha: float, width: float):
        if self._gd is None or alpha <= 1.0:
            return
        g = 0.25
        self._gd.line(
            [(self._px(p0[0]) * g, self._py(p0[1]) * g), (self._px(p1[0]) * g, self._py(p1[1]) * g)],
            fill=rgba(rgb, alpha),
            width=max(1, int(round(self._ps(width) * g))),
        )

    def render_frame(self, st: FrameSim) -> Image.Image:
        self._cam_x, self._cam_y, self._zoom = st.cam_x, st.cam_y, st.cam_zoom
        t = st.t

        base = self.sky_base.copy()
        glow = Image.new("RGBA", (W // 4, H // 4), (0, 0, 0, 0))
        self._gd = ImageDraw.Draw(glow, "RGBA")
        overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay, "RGBA")

        flicker = 0.88 + 0.10 * math.sin(t * 5.2) + 0.05 * math.sin(t * 11.4)
        wind = 0.25 + 0.18 * math.sin(t * 0.65)

        # 1. Sky, Awakening Golden Constellations, Aurora Curtains & Crescent Moon
        self._draw_sky_and_constellations(d, t, st.constellation_u, st.aurora_u)

        # 2. Starlight Ridge Backdrop & Mossy Ground
        self._draw_ridge_and_ground(d, t, flicker, wind)

        # 3. Resting Knight Helmet (NO HELMET ON MARROW!), Trail Lantern & Timber Log
        self._draw_camp_and_resting_helmet(d, t, flicker)

        # 4. UNHELMETED MARROW (Bare Calligraphic Skull Looking at Stars + Playing Golden Harp!)
        harp_pos = self._draw_unhelmeted_marrow_and_harp(d, st, flicker)

        # 5. Rising Golden Sound-Wave Ripples & Musical Notes Flowing Into the Stars!
        self._draw_rising_mantra_music(d, t, harp_pos, st.strum_energy)

        # 6. Cozy Bonfire + Rising Embers
        self._draw_bonfire(d, t, flicker, wind)

        # 7. Curled Silver Woodland Wolf Listening Peacefully & Gliding Owl
        self._draw_curled_wolf_and_owl(d, t, flicker)

        # 8. Dancing Forest Fireflies
        self._draw_fireflies(d, t)

        # 9. Comma-Only Editorial Typography (ZERO em-dashes!)
        self._draw_typography(d, t)

        glow_soft = glow.filter(ImageFilter.GaussianBlur(radius=9.5)).resize((W, H), Image.Resampling.BILINEAR)
        out = Image.alpha_composite(Image.alpha_composite(base, glow_soft), overlay).convert("RGB")

        fade = clamp(min(t / 0.70, (DURATION - t) / 1.25), 0.0, 1.0)
        if fade < 0.995:
            out = Image.eval(out, lambda v: int(v * fade))
        return out

    # -----------------------------------------------------------------------
    # Sky, Awakening Musical Constellations, Aurora & Crescent Moon
    # -----------------------------------------------------------------------
    def _draw_sky_and_constellations(self, d: ImageDraw.ImageDraw, t: float, const_u: float, aurora_u: float):
        g = 0.25
        for ci in range(11):
            ax = 32.0 + ci * 28.0 + math.sin(t * 0.42 + ci * 0.65) * 14.0
            ay = 148.0 + math.cos(t * 0.35 + ci * 0.5) * 16.0
            col = AURORA_TEAL if ci % 2 == 0 else AURORA_GOLD
            a = (20.0 + 18.0 * math.sin(t * 0.68 + ci * 0.9)) * aurora_u
            self._gd.ellipse(((ax - 24) * SCALE * g, (ay - 52) * SCALE * g, (ax + 24) * SCALE * g, (ay + 52) * SCALE * g), fill=rgba(col, a))

        for sx, sy, sz, ph, sp in self.stars:
            vx = sx - self._cam_x * 0.16
            if -8 <= vx <= WORLD_W + 8:
                tw = 0.45 + 0.55 * math.sin(t * sp + ph)
                r = ps(sz * 0.60)
                d.ellipse((vx * SCALE - r, (sy - self._cam_y * 0.12) * SCALE - r, vx * SCALE + r, (sy - self._cam_y * 0.12) * SCALE + r), fill=rgba(MOON_COL, 55 + 190 * tw))

        # Twin Golden Resonance Constellations (Lyre-like curves blooming brighter as Marrow plays!)
        c_a = [(0.13, 0.20), (0.24, 0.16), (0.37, 0.19), (0.48, 0.15), (0.59, 0.19)]
        c_b = [(0.18, 0.29), (0.31, 0.26), (0.44, 0.30), (0.56, 0.27)]
        ca = const_u * (0.78 + 0.22 * math.sin(t * 1.1))
        for grp in (c_a, c_b):
            for i in range(len(grp) - 1):
                x0, y0 = grp[i][0] * WORLD_W, grp[i][1] * WORLD_H
                x1, y1 = grp[i + 1][0] * WORLD_W, grp[i + 1][1] * WORLD_H
                self._gd.line([(x0 * SCALE * g, y0 * SCALE * g), (x1 * SCALE * g, y1 * SCALE * g)], fill=rgba(GOLD_BRIGHT, 75 * ca), width=2)
                d.line([(x0 * SCALE, y0 * SCALE), (x1 * SCALE, y1 * SCALE)], fill=rgba(GOLD_BRIGHT, 118 * ca), width=max(1, int(ps(0.95))))
            for gx, gy0 in grp:
                ux, uy = gx * WORLD_W, gy0 * WORLD_H
                self._gd.ellipse(((ux - 6.5) * SCALE * g, (uy - 6.5) * SCALE * g, (ux + 6.5) * SCALE * g, (uy + 6.5) * SCALE * g), fill=rgba(GOLD_BRIGHT, 130 * ca))
                r = ps(1.65)
                d.ellipse((ux * SCALE - r, uy * SCALE - r, ux * SCALE + r, uy * SCALE + r), fill=rgba((255, 255, 255), 245 * ca))

        # Crescent Moon in upper right
        mx_u, my_u = 258.0, 96.0
        self._gd.ellipse(((mx_u - 42) * SCALE * g, (my_u - 42) * SCALE * g, (mx_u + 42) * SCALE * g, (my_u + 42) * SCALE * g), fill=rgba(MOON_COL, 70))
        self._gd.ellipse(((mx_u - 20) * SCALE * g, (my_u - 20) * SCALE * g, (mx_u + 20) * SCALE * g, (my_u + 20) * SCALE * g), fill=rgba(MOON_COL, 108))
        mx, my, mr = mx_u * SCALE, my_u * SCALE, ps(15.0)
        pts = [(mx + math.cos(math.radians(52.0 + 256.0 * i / 24.0)) * mr, my + math.sin(math.radians(52.0 + 256.0 * i / 24.0)) * mr) for i in range(25)]
        pts.extend(quad_pts(pts[-1], (mx - mr * 0.42, my), pts[0], 16)[1:-1])
        d.polygon(pts, fill=rgba(MOON_COL, 248))

    # -----------------------------------------------------------------------
    # Starlight Ridge Backdrop & Warm Mossy Ground
    # -----------------------------------------------------------------------
    def _draw_ridge_and_ground(self, d: ImageDraw.ImageDraw, t: float, flicker: float, wind: float):
        gy = self.gy
        sway = math.sin(t * 0.85) * 2.0 + wind * 2.4

        # Distant valley ridge arc
        d.line(quad_pts((self._px(-40), self._py(gy - 16)), (self._px(160), self._py(gy - 58)), (self._px(360), self._py(gy - 14)), 24), fill=(76, 94, 126, 150), width=max(1, int(self._ps(1.35))))
        for bx, bh in [(16, 132), (46, 108), (274, 114), (304, 138)]:
            tx, ty = bx + sway * 0.6, gy - bh
            d.line([(self._px(bx), self._py(gy + 4)), (self._px(tx), self._py(ty))], fill=rgba(PINE_COL, 170), width=max(1, int(self._ps(1.45))))
            for b in range(5):
                fr = 0.24 + b * 0.16
                rx, ry = lerp(bx, tx, fr), lerp(gy, ty, fr)
                sp = (1.0 - fr * 0.72) * 21.0
                d.line([(self._px(rx - sp), self._py(ry + 11)), (self._px(rx), self._py(ry)), (self._px(rx + sp), self._py(ry + 11))], fill=rgba(PINE_COL, 162), width=max(1, int(self._ps(1.1))))

        # Breathing warm firelight pool on mossy ridge
        self._glow_oval(self.fire_x, gy + 6.0, 106.0 * flicker, 28.0 * flicker, EMBER_OUTER, 92 * flicker)
        self._glow_oval(self.fire_x, gy + 4.0, 56.0 * flicker, 16.0 * flicker, GOLD_BRIGHT, 86 * flicker)
        d.line(quad_pts((self._px(-40), self._py(gy + 3)), (self._px(160), self._py(gy - 4)), (self._px(360), self._py(gy + 3)), 24), fill=(88, 118, 124, 195), width=max(1, int(self._ps(1.5))))

    # -----------------------------------------------------------------------
    # Camp Props + Marrow's Resting Fluted Knight Helmet on the Moss!
    # -----------------------------------------------------------------------
    def _draw_camp_and_resting_helmet(self, d: ImageDraw.ImageDraw, t: float, flicker: float):
        gy = self.gy
        kx = self.knight_x

        # Trail lantern staff behind Marrow
        d.line([(self._px(kx - 16), self._py(gy + 4)), (self._px(kx - 22), self._py(gy - 44))], fill=(148, 130, 112, 225), width=max(1, int(self._ps(1.55))))
        d.line(quad_pts((self._px(kx - 22), self._py(gy - 44)), (self._px(kx - 16), self._py(gy - 50)), (self._px(kx - 12), self._py(gy - 41)), 8), fill=(168, 148, 126, 225), width=max(1, int(self._ps(1.35))))
        lx, ly = kx - 12.0, gy - 36.0
        self._glow_oval(lx, ly, 18.0, 18.0, GOLD_BRIGHT, 115 * flicker)
        d.rounded_rectangle((self._px(lx - 3.6), self._py(ly - 4.4), self._px(lx + 3.6), self._py(ly + 4.4)), radius=max(1, int(self._ps(1.4))), fill=(10, 9, 10, 240), outline=rgba(GOLD_BRIGHT, 238), width=max(1, int(self._ps(1.3))))
        d.ellipse((self._px(lx - 1.5), self._py(ly - 1.5), self._px(lx + 1.5), self._py(ly + 1.5)), fill=(255, 250, 224, 248))

        # Timber sitting log
        d.rounded_rectangle((self._px(kx - 22), self._py(gy - 6.5), self._px(kx + 18), self._py(gy + 5.5)), radius=max(1, int(self._ps(3.8))), fill=(8, 8, 10, 246), outline=(176, 134, 96, 238), width=max(1, int(self._ps(1.45))))
        d.ellipse((self._px(kx + 12), self._py(gy - 6.0), self._px(kx + 20), self._py(gy + 5.0)), fill=(10, 9, 10, 246), outline=(218, 178, 126, 235), width=max(1, int(self._ps(1.3))))

        # Marrow's EMPTY Dark Souls Fluted Knight Helmet resting peacefully on the mossy grass to his left (x=76)!
        # (Visually tells the story that he took his helmet off to sing & gaze openly at the stars!)
        hx, hy = kx - 36.0, gy - 3.5
        helm_rest = [
            (self._px(hx - 6.2), self._py(hy + 5.2)), (self._px(hx - 7.8), self._py(hy - 0.8)),
            (self._px(hx - 5.2), self._py(hy - 6.8)), (self._px(hx + 1.2), self._py(hy - 8.2)),
            (self._px(hx + 7.4), self._py(hy - 4.2)), (self._px(hx + 8.6), self._py(hy + 1.6)),
            (self._px(hx + 4.8), self._py(hy + 5.6)),
        ]
        d.polygon(helm_rest, fill=(7, 9, 13, 248))
        d.line(helm_rest + [helm_rest[0]], fill=(172, 190, 212, 232), width=max(1, int(self._ps(1.4))))
        d.line([helm_rest[4], helm_rest[5], helm_rest[6]], fill=rgba(GOLD_BRIGHT, 195 * flicker), width=max(1, int(self._ps(1.5))))
        # Dark empty visor slit (no eyes inside because Marrow is NOT wearing it!)
        d.line([(self._px(hx - 0.4), self._py(hy - 0.8)), (self._px(hx + 7.2), self._py(hy - 0.2))], fill=(214, 180, 124, 185), width=max(1, int(self._ps(1.0))))

        # Pierced Dark Souls sword resting peacefully on far right (x=242)
        sx, sy = 242.0, gy + 2.0
        d.line([(self._px(sx), self._py(sy)), (self._px(sx + 6), self._py(sy - 36))], fill=(184, 200, 218, 222), width=max(1, int(self._ps(1.7))))
        d.line([(self._px(sx - 2), self._py(sy - 27)), (self._px(sx + 13), self._py(sy - 29))], fill=(224, 188, 132, 232), width=max(1, int(self._ps(1.6))))

    # -----------------------------------------------------------------------
    # UNHELMETED MARROW — Bare Calligraphic Skull Looking Up + Playing Golden Harp!
    # -----------------------------------------------------------------------
    def _draw_unhelmeted_marrow_and_harp(self, d: ImageDraw.ImageDraw, st: FrameSim, flicker: float) -> Tuple[float, float]:
        gy = self.gy
        kx = self.knight_x
        t = st.t

        edge_col = (196, 216, 236, 246)
        dim_edge = (116, 136, 160, 218)
        fire_rim = rgba(GOLD_BRIGHT, 218 * flicker)
        eye_col = (255, 228, 134, 255)

        breath = math.sin(t * 1.9) * 0.85
        hip_x, hip_y = kx, gy - 9.5
        sh_x, sh_y = hip_x + 1.5, hip_y - 21.0 - breath

        # 1. Real 10-Node Verlet Silk Scarf/Cape behind Marrow
        for strand, fill_c, w_max in zip(st.cape_strands, [rgba(SCARF_HI, 238), rgba(SCARF_RED, 230), rgba(GOLD_BRIGHT, 208)], [4.0, 3.4, 2.6]):
            pts_px = [(self._px(x), self._py(y)) for x, y in strand]
            n = len(pts_px)
            ws = [self._ps(w_max * (0.45 + 0.55 * math.sin((i / (n - 1)) * math.pi * 0.85)) * (1.0 - 0.55 * (i / (n - 1)))) for i in range(n)]
            draw_brush_ribbon(d, pts_px, ws, fill_c)

        # 2. Seated Armored Legs & Greaves
        for side, ox, col in [(-1, 6.0, dim_edge), (1, 10.2, edge_col)]:
            kn = (hip_x + ox, hip_y + 2.0)
            ft = (hip_x + ox + 1.5, gy + 3.5)
            self._draw_limb(d, (hip_x + side * 1.5, hip_y), kn, 2.3, 1.9, col, dim_edge)
            self._draw_limb(d, kn, ft, 1.9, 2.1, col, dim_edge)
            d.rounded_rectangle((self._px(ft[0] - 2.8), self._py(ft[1] - 3.6), self._px(ft[0] + 5.0), self._py(ft[1] + 0.8)), radius=max(1, int(self._ps(1.4))), fill=(6, 8, 12, 248), outline=col, width=max(1, int(self._ps(1.3))))

        # 3. Far Arm cradling the Glowing Golden Harp!
        l_el = (sh_x + 7.5, sh_y + 8.5)
        l_hn = (sh_x + 16.5, sh_y + 7.0)
        self._draw_limb(d, (sh_x + 2.5, sh_y + 2.5), l_el, 2.0, 1.7, dim_edge, dim_edge)
        self._draw_limb(d, l_el, l_hn, 1.7, 2.0, edge_col, dim_edge)

        # 4. Cuirass Torso + Glowing Ribs & Warm Resonating Heart
        torso = [(self._px(sh_x - 5.2), self._py(sh_y + 1.2)), (self._px(sh_x + 6.0), self._py(sh_y + 1.6)), (self._px(hip_x + 4.8), self._py(hip_y)), (self._px(hip_x - 4.6), self._py(hip_y))]
        d.polygon(torso, fill=(6, 8, 12, 246))
        d.line(torso + [torso[0]], fill=edge_col, width=max(1, int(self._ps(1.5))))
        hx_c, hy_c = lerp(hip_x, sh_x, 0.56) + 2.0, lerp(hip_y, sh_y, 0.56)
        hp = 0.90 + 0.16 * math.sin(t * 2.5)
        self._glow_oval(hx_c, hy_c, 9.5 * hp, 9.5 * hp, GOLD_BRIGHT, 126 * hp)
        for ri in range(3):
            ry = sh_y + 5.0 + ri * 3.6
            d.line([(self._px(hx_c - 3.6), self._py(ry)), (self._px(hx_c + 3.6), self._py(ry))], fill=(240, 232, 216, 230), width=max(1, int(self._ps(1.25))))
        d.ellipse((self._px(hx_c - 1.8), self._py(hy_c - 1.8), self._px(hx_c + 1.8), self._py(hy_c + 1.8)), fill=rgba(GOLD_BRIGHT, 250))

        # 5. GLOWING GOLDEN HARP (held warmly in Marrow's hands with vibrating strings!)
        harp_x, harp_y = l_hn[0] + 4.0, l_hn[1] - 4.5
        self._glow_oval(harp_x + 2.0, harp_y - 2.0, 18.0, 20.0, GOLD_BRIGHT, 88 * st.strum_energy)
        arch = quad_pts((self._px(harp_x - 6.0), self._py(harp_y - 14.5)), (self._px(harp_x + 4.5), self._py(harp_y - 18.5)), (self._px(harp_x + 12.0), self._py(harp_y - 6.0)), 12)
        h_frame = [(self._px(harp_x - 3.8), self._py(harp_y + 11.0)), (self._px(harp_x - 6.0), self._py(harp_y - 14.5))] + arch + [(self._px(harp_x - 3.8), self._py(harp_y + 11.0))]
        d.line(h_frame, fill=rgba(GOLD_BRIGHT, 250), width=max(1, int(self._ps(2.2))))
        # 5 shimmering vibrating harp strings!
        for si in range(5):
            sx = harp_x - 3.2 + si * 2.8
            vib = math.sin(t * 32.0 + si * 1.4) * (0.65 + 0.65 * st.strum_energy)
            y_top = harp_y - 12.8 + si * 1.4
            y_bot = harp_y + 8.5 - si * 2.5
            pts_s = quad_pts((self._px(sx), self._py(y_top)), (self._px(sx + vib), self._py((y_top + y_bot) * 0.5)), (self._px(sx), self._py(y_bot)), 6)
            d.line(pts_s, fill=(255, 250, 224, 232), width=max(1, int(self._ps(1.0))))

        # 6. Near Arm gliding gracefully across the Harp Strings!
        strum_x = math.sin(st.strum_phase) * 3.8
        strum_y = math.cos(st.strum_phase * 0.85) * 3.6
        r_el = (sh_x + 5.0 + strum_x * 0.3, sh_y + 9.5 + strum_y * 0.2)
        r_hn = (harp_x + 1.5 + strum_x, harp_y - 1.5 + strum_y)
        self._draw_limb(d, (sh_x - 2.5, sh_y + 2.2), r_el, 2.2, 1.85, edge_col, dim_edge)
        self._draw_limb(d, r_el, r_hn, 1.85, 2.0, edge_col, dim_edge)
        d.rounded_rectangle((self._px(sh_x - 6.8), self._py(sh_y - 1.5), self._px(sh_x + 2.6), self._py(sh_y + 5.6)), radius=max(1, int(self._ps(3.5))), fill=(6, 8, 12, 248), outline=edge_col, width=max(1, int(self._ps(1.45))))

        # 7. BARE CALLIGRAPHIC SKELETON SKULL (NO HELMET!) GAZING UP AT THE STARS!
        hx, hy = sh_x + 1.2, sh_y - 10.4
        rad = math.radians(st.gaze_pitch)  # negative angle tilts skull gracefully skyward!
        cs, sn = math.cos(rad), math.sin(rad)

        def rt(lx0: float, ly0: float) -> Tuple[float, float]:
            dx, dy = lx0, ly0 - 7.5
            return (self._px(hx + dx * cs - dy * sn), self._py(hy + 7.5 + dx * sn + dy * cs))

        # Sculpted noble ivory cranium + cheekbone + gentle jaw silhouette (3/4 profile facing right & gazing up!)
        cranium = [
            rt(-4.5, 6.2),   # back neck base
            rt(-7.8, 1.5),   # occiput back of skull
            rt(-7.6, -4.5),  # upper back cranium
            rt(-2.5, -9.2),  # crown top
            rt(4.6, -8.4),   # forehead brow
            rt(7.8, -3.5),   # brow ridge
            rt(7.0, 0.2),    # nasal bridge
            rt(8.6, 2.2),    # upper cheekbone / maxilla
            rt(7.2, 5.2),    # upper jaw teeth edge
            rt(5.2, 7.6),    # gentle chin
            rt(0.8, 7.4),    # jawline
        ]
        # Subtle warm ivory glow around bare skull
        self._glow_oval(hx + 1.0, hy - 1.5, 13.0, 12.0, BONE_IVORY, 48)
        d.polygon(cranium, fill=(14, 15, 20, 250))
        d.line(cranium + [cranium[0]], fill=rgba(BONE_IVORY, 248), width=max(1, int(self._ps(1.6))))
        # Warm firelight highlight along forehead & cheekbone facing the fire & stars!
        d.line([cranium[4], cranium[5], cranium[6], cranium[7]], fill=fire_rim, width=max(1, int(self._ps(1.65))))
        # Subtle cheekbone contour & calm delicate smile teeth line
        d.line([rt(1.8, 4.4), rt(6.8, 4.2)], fill=rgba(BONE_SHADE, 185), width=max(1, int(self._ps(0.95))))
        for tx in (3.0, 4.6, 6.0):
            d.line([rt(tx, 4.2), rt(tx, 5.6)], fill=rgba(BONE_SHADE, 165), width=max(1, int(self._ps(0.8))))

        # Dark hollow eye sockets with expressive glowing soul-ember eyes looking gently up at the stars!
        bc = t % 4.4
        blink = math.sin(((bc - 4.15) / 0.25) * math.pi) if bc > 4.15 else 0.0
        open_y = clamp(1.0 - blink, 0.1, 1.0)
        for ex, erx in [(1.6, 2.0), (5.8, 1.35)]:
            # Soft dark orbital socket outline
            sock = [rt(ex - erx * 1.15, -1.6), rt(ex, -3.2), rt(ex + erx * 1.15, -1.6), rt(ex, 0.5)]
            d.polygon(sock, fill=(4, 5, 9, 255), outline=rgba(BONE_SHADE, 155))
            self._glow_oval(hx + ex, hy - 2.0, 4.2, 4.2, GOLD_BRIGHT, 145 * open_y)
            if open_y <= 0.25:
                d.line(quad_pts(rt(ex - erx * 0.85, -1.4), rt(ex, -0.8), rt(ex + erx * 0.85, -1.4), 8), fill=eye_col, width=max(1, int(self._ps(1.35))))
            elif st.happy_u > 0.45:
                # Peaceful joyful upturned crescent smile eyes!
                d.line(quad_pts(rt(ex - erx * 0.9, -0.8), rt(ex, -2.9 * open_y), rt(ex + erx * 0.9, -0.8), 8), fill=eye_col, width=max(1, int(self._ps(1.6))))
            else:
                # Warm gentle wonder-filled soul-ember eyes gazing skyward!
                d.polygon([rt(ex - erx * 0.8, -1.6), rt(ex, -2.7 * open_y), rt(ex + erx * 0.8, -1.6), rt(ex, -0.4 * open_y)], fill=eye_col)
                sr = self._ps(0.55)
                sx_e, sy_e = rt(ex + 0.2, -2.0)
                d.ellipse((sx_e - sr, sy_e - sr, sx_e + sr, sy_e + sr), fill=(255, 255, 255, 245))

        return (harp_x + 2.0, harp_y - 4.0)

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
        d.line([poly[0], poly[1]], fill=c_hi, width=max(1, int(self._ps(1.3))))
        d.line([poly[3], poly[2]], fill=c_lo, width=max(1, int(self._ps(1.1))))

    # -----------------------------------------------------------------------
    # Rising Golden Sound-Wave Ripples & Musical Notes Flowing Into the Stars!
    # -----------------------------------------------------------------------
    def _draw_rising_mantra_music(self, d: ImageDraw.ImageDraw, t: float, harp_pos: Tuple[float, float], energy: float):
        hx, hy = harp_pos
        for idx, (nt, freq, dur) in enumerate(HARP_NOTES):
            dt = t - nt
            if 0.0 <= dt <= 3.6:
                u = dt / 3.6
                # Subtle expanding golden mantra sound-ripple right at the harp!
                if dt < 1.1:
                    ru = dt / 1.1
                    rr = 5.0 + ru * (28.0 + 14.0 * energy)
                    d.ellipse((self._px(hx - rr), self._py(hy - rr), self._px(hx + rr), self._py(hy + rr)), outline=rgba(GOLD_BRIGHT if idx % 2 == 0 else MANTRA_CYAN, 115 * (1.0 - ru) * energy), width=max(1, int(self._ps(1.25))))
                # Floating glowing musical note / starlight mote rising gently up toward the constellations!
                nx = hx + 4.0 + math.sin(dt * 2.2 + idx * 1.3) * 16.0 + u * (14.0 if idx % 2 == 0 else -10.0)
                ny = hy - 8.0 - u * 168.0
                fa = math.sin(u * math.pi) ** 0.75
                col = GOLD_BRIGHT if idx % 3 != 0 else MANTRA_CYAN
                self._glow_oval(nx, ny, 7.5 * fa, 7.5 * fa, col, 130 * fa)
                # Cute tiny calligraphic musical eighth-note glyph on every other note!
                if idx % 2 == 0:
                    r = self._ps(1.8 * fa + 0.5)
                    d.ellipse((self._px(nx) - r, self._py(ny) - r * 0.75, self._px(nx) + r, self._py(ny) + r * 0.75), fill=rgba(col, 245 * fa))
                    d.line([(self._px(nx) + r * 0.8, self._py(ny)), (self._px(nx) + r * 0.8, self._py(ny - 6.5))], fill=rgba((255, 252, 234), 240 * fa), width=max(1, int(self._ps(1.0))))
                    d.line([(self._px(nx) + r * 0.8, self._py(ny - 6.5)), (self._px(nx + 3.4), self._py(ny - 4.5))], fill=rgba(col, 235 * fa), width=max(1, int(self._ps(1.1))))
                else:
                    r = self._ps(1.5 * fa + 0.4)
                    d.ellipse((self._px(nx) - r, self._py(ny) - r, self._px(nx) + r, self._py(ny) + r), fill=rgba((255, 255, 255), 245 * fa))

    # -----------------------------------------------------------------------
    # Cozy Crackling Bonfire + Rising Embers
    # -----------------------------------------------------------------------
    def _draw_bonfire(self, d: ImageDraw.ImageDraw, t: float, flicker: float, wind: float):
        fx, fy = self.fire_x, self.fire_y
        self._glow_oval(fx, fy - 11.0, 26.0 * flicker, 24.0 * flicker, EMBER_OUTER, 98 * flicker)
        self._glow_oval(fx, fy - 9.0, 14.0 * flicker, 15.0 * flicker, GOLD_BRIGHT, 118 * flicker)
        d.line([(self._px(fx - 15), self._py(fy + 2.5)), (self._px(fx + 14), self._py(fy - 2.5))], fill=(124, 88, 64, 240), width=max(1, int(self._ps(3.2))))
        d.line([(self._px(fx - 14), self._py(fy - 2.5)), (self._px(fx + 15), self._py(fy + 2.5))], fill=(104, 72, 52, 240), width=max(1, int(self._ps(3.2))))
        for idx, (wu, hu, col, ph) in enumerate([(12.0, 27.0, EMBER_OUTER, 0.0), (8.0, 20.5, GOLD_BRIGHT, 1.4), (4.2, 13.0, (255, 250, 228), 2.8)]):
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
            d.ellipse((self._px(ex) - r, self._py(ey) - r, self._px(ex) + r, self._py(ey) + r), fill=rgba(GOLD_BRIGHT, 230 * fa))

    # -----------------------------------------------------------------------
    # Curled Silver Woodland Wolf Listening Peacefully & Gliding Owl
    # -----------------------------------------------------------------------
    def _draw_curled_wolf_and_owl(self, d: ImageDraw.ImageDraw, t: float, flicker: float):
        gy = self.gy
        # Cozy curled wolf sleeping happily across the bonfire (x=232)
        cx, cy = 228.0, gy + 5.0
        br = math.sin(t * 1.6) * 0.65
        fur = (202, 222, 242, 244)
        d.ellipse((self._px(cx - 14.5), self._py(cy - 7.5 - br), self._px(cx + 13.5), self._py(cy + 6.5)), fill=(8, 11, 16, 248), outline=fur, width=max(1, int(self._ps(1.5))))
        d.line(quad_pts((self._px(cx + 12.0), self._py(cy + 1.5)), (self._px(cx + 4.0), self._py(cy + 10.5)), (self._px(cx - 10.5), self._py(cy + 4.5)), 12), fill=fur, width=max(1, int(self._ps(3.4))))
        d.polygon([(self._px(cx - 10.0), self._py(cy - 6.0)), (self._px(cx - 12.0), self._py(cy - 12.2)), (self._px(cx - 6.0), self._py(cy - 7.2))], fill=(8, 11, 16, 248), outline=fur)
        d.line(quad_pts((self._px(cx - 10.4), self._py(cy - 1.4)), (self._px(cx - 8.4), self._py(cy - 3.2)), (self._px(cx - 6.4), self._py(cy - 1.4)), 8), fill=rgba(GOLD_BRIGHT, 250), width=max(1, int(self._ps(1.35))))

        # Silent Owl gliding gracefully across the upper sky in Act 3-4 (t=18.5..25.4)
        if 18.5 <= t <= 25.4:
            u = (t - 18.5) / 6.9
            ox = lerp(WORLD_W + 24.0, -24.0, u)
            oy = 152.0 + math.sin(u * math.pi * 2.0) * 14.0
            flap = math.sin(t * 5.8) * 0.65
            wc = (206, 224, 242, 240)
            for side in (-1.0, 1.0):
                wx, wy = side * 12.0, -4.0 + flap * 9.0
                tx, ty = side * 23.0, -9.5 + flap * 16.0
                p1 = quad_pts((ox * SCALE, oy * SCALE), ((ox + wx * 0.5) * SCALE, (oy + wy - 2.0) * SCALE), ((ox + wx) * SCALE, (oy + wy) * SCALE), 8)
                p2 = quad_pts(((ox + wx) * SCALE, (oy + wy) * SCALE), ((ox + (wx + tx) * 0.5) * SCALE, (oy + (wy + ty) * 0.5 - 1.5) * SCALE), ((ox + tx) * SCALE, (oy + ty) * SCALE), 8)
                d.line(p1 + p2, fill=wc, width=max(1, int(ps(1.5))))
            d.ellipse(((ox - 6.0) * SCALE, (oy - 3.4) * SCALE, (ox + 6.0) * SCALE, (oy + 3.4) * SCALE), fill=(6, 8, 14, 242), outline=wc, width=max(1, int(ps(1.3))))
            d.ellipse(((ox - 9.0) * SCALE, (oy - 4.0) * SCALE, (ox - 3.0) * SCALE, (oy + 2.0) * SCALE), fill=(6, 8, 14, 245), outline=wc, width=max(1, int(ps(1.25))))
            d.ellipse(((ox - 7.6) * SCALE, (oy - 2.0) * SCALE, (ox - 5.6) * SCALE, oy * SCALE), outline=rgba(GOLD_BRIGHT, 250), width=max(1, int(ps(1.1))))

    # -----------------------------------------------------------------------
    # Dancing Nocturnal Fireflies
    # -----------------------------------------------------------------------
    def _draw_fireflies(self, d: ImageDraw.ImageDraw, t: float):
        for bx, by, rx, ry, sp, ph, warm in self.fireflies:
            fx = bx + math.sin(t * sp + ph) * rx
            fy = by + math.cos(t * sp * 1.2 + ph) * ry
            pulse = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(t * 2.5 + ph * 2.0))
            col = GOLD_BRIGHT if warm else MANTRA_CYAN
            self._glow_oval(fx, fy, 8.0, 8.0, col, 128 * pulse)
            r = self._ps(1.45)
            d.ellipse((self._px(fx) - r, self._py(fy) - r, self._px(fx) + r, self._py(fy) + r), fill=rgba(col, 215 * pulse))
            r2 = self._ps(0.6)
            d.ellipse((self._px(fx) - r2, self._py(fy) - r2, self._px(fx) + r2, self._py(fy) + r2), fill=(255, 255, 255, int(245 * pulse)))

    # -----------------------------------------------------------------------
    # Strictly Comma-Only Story Typography (ZERO em-dashes or en-dashes!)
    # -----------------------------------------------------------------------
    def _draw_typography(self, d: ImageDraw.ImageDraw, t: float):
        badge = "PIXEL BONE  ·  60 FPS CINEMA"
        tb = d.textbbox((0, 0), badge, font=self.font_pill)
        d.text(((W - (tb[2] - tb[0])) / 2, 102), badge, font=self.font_pill, fill=(218, 232, 248, 185))

        title = "Words Become a Mantra"
        tt = d.textbbox((0, 0), title, font=self.font_title)
        d.text(((W - (tt[2] - tt[0])) / 2, 148), title, font=self.font_title, fill=rgba(GOLD_BRIGHT, 240))

        # Act 1 (1.0..6.8): Comma-only gentle opening
        if 1.0 <= t <= 6.8:
            a = smoothstep(min(clamp((t - 1.0) / 0.6, 0.0, 1.0), clamp((6.8 - t) / 0.6, 0.0, 1.0)))
            y0 = 608.0 + (1.0 - a) * 14.0
            for li, line in enumerate(["Before they are spoken,", "words rest quietly in the dark."]):
                b = d.textbbox((0, 0), line, font=self.font_caption)
                lx, ly = (W - (b[2] - b[0])) / 2, y0 + li * 68.0
                d.text((lx + 2, ly + 3), line, font=self.font_caption, fill=(0, 0, 0, int(205 * a)))
                d.text((lx, ly), line, font=self.font_caption, fill=(252, 248, 240, int(248 * a)))

        # Act 2 (7.4..13.8): "Words gain power once spoken," + animated golden underline under "power"!
        if 7.4 <= t <= 13.8:
            a = smoothstep(min(clamp((t - 7.4) / 0.6, 0.0, 1.0), clamp((13.8 - t) / 0.6, 0.0, 1.0)))
            line = "Words gain power once spoken,"
            b = d.textbbox((0, 0), line, font=self.font_caption)
            lx, ly = (W - (b[2] - b[0])) / 2, 622.0 + (1.0 - a) * 14.0

            ul_u = smootherstep(clamp((t - 8.4) / 0.9, 0.0, 1.0))
            if ul_u > 0.02:
                pre = d.textbbox((0, 0), "Words gain ", font=self.font_caption)[2]
                w_p = d.textbbox((0, 0), "power", font=self.font_caption)[2]
                ux0, ux1, uy = lx + pre - 4, lx + pre + w_p * ul_u + 4, ly + 56.0
                d.line(quad_pts((ux0, uy), ((ux0 + ux1) * 0.5, uy + 5.0), (ux1, uy - 2.0), 12), fill=rgba(GOLD_BRIGHT, 238 * a), width=5)

            d.text((lx + 2, ly + 3), line, font=self.font_caption, fill=(0, 0, 0, int(205 * a)))
            d.text((lx, ly), line, font=self.font_caption, fill=(252, 248, 240, int(250 * a)))

        # Act 3 (14.4..20.6): "just as a sage's words / become a true mantra." + animated hand-drawn circle on "true mantra"!
        if 14.4 <= t <= 20.6:
            a = smoothstep(min(clamp((t - 14.4) / 0.6, 0.0, 1.0), clamp((20.6 - t) / 0.65, 0.0, 1.0)))
            l1, l2 = "just as a sage's words", "become a true mantra."
            y1 = 602.0 + (1.0 - a) * 14.0
            y2 = y1 + 72.0
            x1 = (W - d.textbbox((0, 0), l1, font=self.font_caption)[2]) / 2
            x2 = (W - d.textbbox((0, 0), l2, font=self.font_caption)[2]) / 2

            ci_u = smootherstep(clamp((t - 15.8) / 1.0, 0.0, 1.0))
            if ci_u > 0.02:
                pre = d.textbbox((0, 0), "become a ", font=self.font_caption)[2]
                w_tm = d.textbbox((0, 0), "true mantra", font=self.font_caption)[2]
                cx, cy = x2 + pre + w_tm * 0.5, y2 + 28.0
                rx, ry = w_tm * 0.58, 38.0
                steps = max(2, int(round(32 * ci_u)))
                c_pts = [(cx + math.cos(-math.pi * 0.65 + (k / 32.0) * math.pi * 2.15) * rx, cy + math.sin(-math.pi * 0.65 + (k / 32.0) * math.pi * 2.15) * ry) for k in range(steps + 1)]
                d.line(c_pts, fill=rgba(MANTRA_CYAN, 232 * a), width=4, joint="curve")

            for lx, ly, line in [(x1, y1, l1), (x2, y2, l2)]:
                d.text((lx + 2, ly + 3), line, font=self.font_caption, fill=(0, 0, 0, int(205 * a)))
                d.text((lx, ly), line, font=self.font_caption, fill=rgba(GOLD_BRIGHT if ly == y2 else (252, 248, 240), 250 * a))

        # Act 4 (21.2..25.5): Serene comma-only closing
        if 21.2 <= t <= 25.5:
            a = smoothstep(min(clamp((t - 21.2) / 0.65, 0.0, 1.0), clamp((25.5 - t) / 0.8, 0.0, 1.0)))
            y0 = 608.0 + (1.0 - a) * 14.0
            for li, line in enumerate(["Speak gently,", "let the stars carry your song."]):
                b = d.textbbox((0, 0), line, font=self.font_caption)
                lx, ly = (W - (b[2] - b[0])) / 2, y0 + li * 68.0
                d.text((lx + 2, ly + 3), line, font=self.font_caption, fill=(0, 0, 0, int(205 * a)))
                d.text((lx, ly), line, font=self.font_caption, fill=rgba(GOLD_BRIGHT if li == 1 else (252, 248, 240), 250 * a))


# ---------------------------------------------------------------------------
# Parallel 2-Core 60 fps Encoder + Seamless Concat & Audio Mux
# ---------------------------------------------------------------------------
def _encode_chunk(args: Tuple[int, List[FrameSim], str]) -> str:
    chunk_id, chunk_frames, seg_path = args
    renderer = WordsBecomeMantraRenderer()
    preview_map = {
        int(round(4.60 * FPS)): PREVIEW_DIR / "beat_01_bare_skull_stars.jpg",
        int(round(10.50 * FPS)): PREVIEW_DIR / "beat_02_words_gain_power.jpg",
        int(round(17.40 * FPS)): PREVIEW_DIR / "beat_03_true_mantra.jpg",
        int(round(23.00 * FPS)): PREVIEW_DIR / "beat_04_stars_carry_song.jpg",
    }
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{W}x{H}", "-pix_fmt", "rgb24", "-r", str(FPS),
        "-i", "-",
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

    mp4_path = OUT_DIR / "Pixel Bone, Words Become a Mantra.mp4"
    wav_path = OUT_DIR / ".tmp_words_become_a_mantra.wav"
    concat_txt = OUT_DIR / ".tmp_concat.txt"

    print(f"Pre-simulating {TOTAL_FRAMES} frames @ {FPS} fps (Unhelmeted Marrow + Harp + Verlet cape)...", flush=True)
    all_frames = simulate_timeline()

    print(f"Synthesizing harp, celesta & singing-bowl stereo audio -> {wav_path}", flush=True)
    synthesize_audio(wav_path)

    mid = TOTAL_FRAMES // 2
    seg0 = str(OUT_DIR / ".tmp_seg0.mp4")
    seg1 = str(OUT_DIR / ".tmp_seg1.mp4")
    print(f"Rendering {TOTAL_FRAMES} frames in parallel across 2 cores...", flush=True)
    with Pool(processes=2) as pool:
        pool.map(_encode_chunk, [(0, all_frames[:mid], seg0), (1, all_frames[mid:], seg1)])

    concat_txt.write_text(f"file '{seg0}'\nfile '{seg1}'\n")
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "concat", "-safe", "0", "-i", str(concat_txt),
        "-i", str(wav_path),
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k", "-ar", str(SR),
        "-movflags", "+faststart", "-shortest",
        str(mp4_path),
    ], check=True)

    for p in (wav_path, concat_txt, Path(seg0), Path(seg1)):
        if p.exists():
            p.unlink()

    size_mb = mp4_path.stat().st_size / (1024 * 1024)
    print(f"[OK] {mp4_path.name} ({size_mb:.2f} MB) @ {FPS} fps!", flush=True)


if __name__ == "__main__":
    main()
