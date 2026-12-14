#!/usr/bin/env python3
"""
Pixel Bone — 60 fps Cinema Episode:
"The Unexpected Encounter"

A smooth-flowing 60 fps vertical HD (1080x1920, 26s) animated short where Marrow,
walking alone along a misty moonlit forest trail with his lantern, encounters a
towering Celestial Moon-Stag with a glowing starlight antler crown.

Built on the Director's Cut v2 60 fps engine:
  - True 60 fps (1,560 frames) with parallel 2-core H.264 + 48 kHz stereo AAC encoding
  - Real 10-node Verlet cloth physics for Marrow's 3-strand scarlet silk cape
  - Articulated 4-leg Celestial Moon-Stag with smooth graceful stride, bowing neck,
    branching golden starlight antler crown, orbiting fireflies, and hoofstep flower blooms
  - Variable-width tapered sumi-e calligraphic brush strokes (draw_brush_ribbon)
  - 5-layer OLED nocturnal forest with aurora curtains, mirror pond reflections,
    drifting mist, glowing wildflowers, and foreground bokeh fireflies
  - Living cinema camera (intimate walk -> wide grand Stag reveal -> tender touch push-in)
  - Animated editorial brush annotations & Ghibli-inspired celesta/harp/strings stereo score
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

# Palette — Enchanted Midnight Forest OLED, Moon-Stag Cyan-Silver & Starlight Gold
SKY_TOP = (8, 22, 48)
MOON_COL = (238, 248, 255)
GOLD_BRIGHT = (255, 232, 148)
EMBER_WARM = (246, 134, 58)
SCARF_RED = (212, 74, 68)
SCARF_HI = (252, 160, 126)
STAG_CYAN = (144, 234, 255)
STAG_SILVER = (224, 248, 255)
AURORA_TEAL = (72, 218, 186)
AURORA_INDIGO = (118, 104, 226)
PINE_COL = (44, 86, 84)
GROUND_COL = (48, 84, 82)
MIST_COL = (92, 166, 206)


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
    """Organic variable-width tapered sumi-e brush ribbon polygon."""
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
# Pre-Simulated 60 fps Timeline (Verlet Cape + Stag Stride + Cinema Camera)
# ---------------------------------------------------------------------------
@dataclass
class MarrowPose:
    wx: float
    wy: float
    crouch: float
    lean: float
    l_thigh: float
    l_shin: float
    r_thigh: float
    r_shin: float
    l_arm: float    # holds warm lantern!
    l_fore: float
    r_arm: float    # gently reaches out to touch the Moon-Stag!
    r_fore: float
    head_pitch: float
    awe_u: float
    happy_u: float
    lantern_boost: float


@dataclass
class StagPose:
    wx: float
    wy: float
    alpha: float
    walk_amt: float
    walk_ph: float
    bow_u: float     # 0 = noble tall stance, 1 = gentle bowed head meeting Marrow's hand!
    turn_away: float # 0 = facing left (-1), 1 = turning gracefully back into mist


@dataclass
class FrameSim:
    fi: int
    t: float
    sim_t: float
    cam_x: float
    cam_y: float
    cam_zoom: float
    marrow: MarrowPose
    stag: StagPose
    cape_strands: List[List[Tuple[float, float]]]
    touch_bloom: float  # 0..1 golden-cyan wonder ripple when hand meets Stag (t=15.7..19.2)
    aurora_boost: float


def _blend_marrow(a: MarrowPose, b: MarrowPose, u: float) -> MarrowPose:
    u = smootherstep(u)
    return MarrowPose(
        wx=lerp(a.wx, b.wx, u), wy=lerp(a.wy, b.wy, u),
        crouch=lerp(a.crouch, b.crouch, u), lean=lerp(a.lean, b.lean, u),
        l_thigh=lerp(a.l_thigh, b.l_thigh, u), l_shin=lerp(a.l_shin, b.l_shin, u),
        r_thigh=lerp(a.r_thigh, b.r_thigh, u), r_shin=lerp(a.r_shin, b.r_shin, u),
        l_arm=lerp(a.l_arm, b.l_arm, u), l_fore=lerp(a.l_fore, b.l_fore, u),
        r_arm=lerp(a.r_arm, b.r_arm, u), r_fore=lerp(a.r_fore, b.r_fore, u),
        head_pitch=lerp(a.head_pitch, b.head_pitch, u),
        awe_u=lerp(a.awe_u, b.awe_u, u), happy_u=lerp(a.happy_u, b.happy_u, u),
        lantern_boost=lerp(a.lantern_boost, b.lantern_boost, u),
    )


def sample_marrow_pose(t: float, sim_t: float, gy: float) -> MarrowPose:
    l_boost = smootherstep(clamp((t - 15.6) / 1.4, 0.0, 1.0))

    def pose_walk(wx: float, ph: float, happy: float = 0.0) -> MarrowPose:
        sw = math.sin(ph)
        l_th = sw * 24.0
        r_th = -sw * 24.0
        l_sh = l_th - max(0.0, -math.cos(ph)) * 24.0 - 6.0
        r_sh = r_th - max(0.0, math.cos(ph)) * 24.0 - 6.0
        return MarrowPose(
            wx, gy - abs(math.cos(ph)) * 1.4, 1.2, 3.0,
            l_th, l_sh, r_th, r_sh,
            42.0 + math.sin(ph) * 4.0, 74.0,   # left hand carries glowing trail lantern forward
            -sw * 20.0, -sw * 20.0 + 18.0,
            -2.0, 0.0, happy, l_boost,
        )

    def pose_awe(wx: float, reach_u: float = 0.0, happy: float = 0.0) -> MarrowPose:
        br = math.sin(sim_t * 2.1) * 0.65
        return MarrowPose(
            wx, gy, 0.6 + br * 0.2, lerp(1.5, 4.8, reach_u),
            -11.0, -6.0, 14.0, 5.0,
            lerp(30.0, 16.0, reach_u), lerp(52.0, 28.0, reach_u),  # lantern lowers gently in awe
            lerp(-4.0, 76.0, reach_u), lerp(14.0, 96.0, reach_u),  # right hand reaches tenderly to Stag!
            lerp(-14.0, -8.0, reach_u), 1.0 - happy * 0.6, happy, l_boost,
        )

    # Act 1 (0..6.4): Peaceful stroll from left trail (x=34 -> 108)
    if t < 6.4:
        u = t / 6.4
        wx = lerp(34.0, 108.0, smootherstep(u))
        wp = pose_walk(wx, sim_t * 4.6)
        if u > 0.78:
            return _blend_marrow(wp, pose_awe(wx, 0.0, 0.0), (u - 0.78) / 0.22)
        return wp
    # Act 2 (6.4..13.4): Halts in quiet awe as the Celestial Moon-Stag steps out of the mist
    if t < 13.4:
        return pose_awe(108.0, 0.0, 0.0)
    # Act 3 (13.4..19.2): Slowly reaches hand forward -> touches Stag's glowing nose -> warm smile!
    if t < 19.2:
        reach = smootherstep(clamp((t - 13.5) / 1.9, 0.0, 1.0)) * (1.0 - smootherstep(clamp((t - 17.8) / 1.3, 0.0, 1.0)))
        happy = smootherstep(clamp((t - 15.8) / 1.0, 0.0, 1.0))
        return pose_awe(108.0, reach, happy)
    # Act 4 (19.2..26.0): Watches Stag depart -> lifts glowing lantern & walks onward lighter!
    if t < 22.0:
        return pose_awe(108.0, 0.0, 1.0)
    u = (t - 22.0) / 4.0
    wx = lerp(108.0, 162.0, smootherstep(u))
    wp = pose_walk(wx, sim_t * 4.4, happy=1.0)
    if u < 0.25:
        return _blend_marrow(pose_awe(wx, 0.0, 1.0), wp, u / 0.25)
    return wp


def sample_stag_pose(t: float, sim_t: float, gy: float) -> StagPose:
    # Hidden in mist until t=6.4 -> steps gracefully out to x=212 (t=6.4..11.4)
    if t < 6.4:
        return StagPose(340.0, gy, 0.0, 0.0, 0.0, 0.0, 0.0)
    if t < 11.4:
        u = smootherstep((t - 6.4) / 5.0)
        wx = lerp(322.0, 212.0, u)
        wa = max(0.0, math.sin(u * math.pi)) ** 0.5
        return StagPose(wx, gy, smoothstep((t - 6.4) / 1.6), wa, sim_t * 3.8, 0.0, 0.0)
    # Gentle approach step to x=196 & slow noble bow down to Marrow's outstretched hand!
    if t < 18.8:
        u_step = smootherstep(clamp((t - 11.4) / 2.2, 0.0, 1.0))
        wx = lerp(212.0, 194.0, u_step)
        wa = max(0.0, math.sin(u_step * math.pi)) * 0.85 if t < 13.6 else 0.0
        bow = smootherstep(clamp((t - 13.2) / 2.1, 0.0, 1.0)) * (1.0 - smootherstep(clamp((t - 17.5) / 1.3, 0.0, 1.0)))
        return StagPose(wx, gy, 1.0, wa, sim_t * 3.6, bow, 0.0)
    # Graceful farewell stride back into the glowing mist (t=18.8..24.2)
    u = smootherstep(clamp((t - 18.8) / 5.0, 0.0, 1.0))
    wx = lerp(194.0, 316.0, u)
    alpha = 1.0 - smootherstep(clamp((t - 20.6) / 3.2, 0.0, 1.0))
    return StagPose(wx, gy, alpha, max(0.0, math.sin(u * math.pi)) ** 0.45, sim_t * 3.8, 0.0, 1.0)


def simulate_timeline() -> List[FrameSim]:
    gy = 434.0
    dt_real = 1.0 / FPS

    # 3-strand 10-node Verlet cloth cape
    n_nodes = 10
    seg_len = 3.5
    strands_curr = [[(32.0 - i * seg_len, gy - 41.0 + i * 2.4) for i in range(n_nodes)] for _ in range(3)]
    strands_prev = [list(s) for s in strands_curr]

    cam_x, cam_y, cam_zoom = -18.0, 0.0, 1.05
    sim_t = 0.0
    frames: List[FrameSim] = []

    for fi in range(TOTAL_FRAMES):
        t = fi * dt_real
        # Poetic gentle 0.55x slow-motion right when Marrow's hand meets the Moon-Stag (t=15.5..17.4)!
        if 15.4 <= t <= 17.5:
            su = (t - 15.4) / 2.1
            time_scale = 1.0 - 0.45 * math.sin(su * math.pi)
        else:
            time_scale = 1.0
        sim_t += dt_real * time_scale

        m = sample_marrow_pose(t, sim_t, gy)
        s = sample_stag_pose(t, sim_t, gy)

        # Living Cinema Camera choreography
        if t < 6.4:
            tx, ty, tz = lerp(-24.0, -4.0, smootherstep(t / 6.4)), 2.0, 1.06
        elif t < 13.0:
            u = smootherstep((t - 6.4) / 5.0)
            tx, ty, tz = lerp(-4.0, 4.0, u), lerp(2.0, -6.0, u), lerp(1.06, 0.92, u)
        elif t < 18.6:
            u = smootherstep(clamp((t - 13.0) / 2.6, 0.0, 1.0))
            tx, ty, tz = lerp(4.0, -2.0, u), lerp(-6.0, -2.0, u), lerp(0.92, 1.12, u)
        else:
            u = smootherstep(clamp((t - 18.6) / 3.6, 0.0, 1.0))
            tx, ty, tz = lerp(-2.0, 6.0, u), lerp(-2.0, -8.0, u), lerp(1.12, 0.98, u)

        cam_x += (tx - cam_x) * (1.0 - math.exp(-dt_real * 3.6))
        cam_y += (ty - cam_y) * (1.0 - math.exp(-dt_real * 3.6))
        cam_zoom += (tz - cam_zoom) * (1.0 - math.exp(-dt_real * 2.8))
        bx = math.sin(t * 0.65) * 1.0
        by = math.cos(t * 0.52) * 1.2

        # Verlet cloth cape update
        hip_y = m.wy - 23.0 + m.crouch
        sh_x_a = m.wx + 2.0 + m.lean - 4.0
        sh_y_a = hip_y - 20.0 + m.crouch * 0.25
        wind_x = -16.0 - math.sin(sim_t * 1.4) * 10.0 - (14.0 if 15.6 <= t <= 18.5 else 0.0)
        dt_c = dt_real * time_scale

        for si in range(3):
            curr, prev = strands_curr[si], strands_prev[si]
            anchor = (sh_x_a - si * 0.7, sh_y_a + 1.5 + si * 1.5)
            curr[0] = anchor
            prev[0] = anchor
            grav = 78.0 + si * 9.0
            for i in range(1, n_nodes):
                cx, cy = curr[i]
                px0, py0 = prev[i]
                vx, vy = (cx - px0) * 0.94, (cy - py0) * 0.94
                flut = math.sin(sim_t * (5.5 + si) - i * 0.7) * 12.0
                nx = cx + vx + (wind_x - si * 4.5) * dt_c * dt_c * 7.5
                ny = cy + vy + (grav + flut) * dt_c * dt_c * 5.0
                if ny > gy - 1.5:
                    ny = gy - 1.5
                prev[i] = (cx, cy)
                curr[i] = (nx, ny)
            s_len = seg_len * (1.0 + si * 0.07)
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

        touch_bloom = 0.0
        if 15.6 <= t <= 19.6:
            touch_bloom = math.sin(((t - 15.6) / 4.0) * math.pi)
        aurora_boost = 0.30 + 0.70 * smootherstep(clamp((t - 15.5) / 2.2, 0.0, 1.0))

        frames.append(FrameSim(
            fi=fi, t=t, sim_t=sim_t,
            cam_x=cam_x + bx, cam_y=cam_y + by, cam_zoom=cam_zoom,
            marrow=m, stag=s,
            cape_strands=[list(st) for st in strands_curr],
            touch_bloom=touch_bloom, aurora_boost=aurora_boost,
        ))
    return frames


# ---------------------------------------------------------------------------
# 48 kHz Stereo Ghibli-Inspired Celestial Score (Hush -> Shimmer -> Wonder!)
# ---------------------------------------------------------------------------
def synthesize_audio(wav_path: Path) -> None:
    rng = np.random.default_rng(20261214)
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

    # 0.45s breathy forest hush right before Stag appears (t=6.2..6.7)
    hush = 1.0 - 0.82 * np.exp(-((t - 6.45) ** 2) / 0.04)

    # 1. Midnight pine breeze + gentle distant crickets in Act 1
    noise = rng.standard_normal(n)
    wind = np.convolve(noise, np.ones(68) / 68.0, mode="same")
    left += wind * 0.045 * hush
    right += np.roll(wind, 980) * 0.045 * hush

    # Soft footsteps during Marrow's walk (Act 1 & Act 4)
    for ft in [0.9, 1.65, 2.4, 3.15, 3.9, 4.65, 5.4, 22.4, 23.2, 24.0]:
        flen = int(0.07 * SR)
        fdt = np.arange(flen) / SR
        step = np.convolve(rng.standard_normal(flen), np.ones(18) / 18.0, mode="same") * np.exp(-fdt * 52.0)
        add_seg(ft, step, pan=-0.22, gain=0.09)

    # 2. Ethereal Celestial Stag Reveal Shimmer (t=6.8..9.5) + Magical Touch Bloom (t=15.65!)
    for base_t, freqs, g0 in [
        (6.85, [587.33, 880.00, 1174.66, 1318.51, 1760.00], 0.085),
        (15.65, [523.25, 659.25, 783.99, 1046.50, 1318.51, 1567.98, 2093.00], 0.115),
    ]:
        for idx, cf in enumerate(freqs):
            clen = int(2.2 * SR)
            cdt = np.arange(clen) / SR
            env = np.minimum(cdt / 0.03, 1.0) * np.exp(-cdt * 1.9)
            chime = (0.72 * np.sin(2 * np.pi * cf * cdt) + 0.25 * np.sin(2 * np.pi * cf * 2.0 * cdt) * np.exp(-cdt * 4.5)) * env
            add_seg(base_t + idx * 0.11, chime, pan=lerp(-0.45, 0.45, idx / max(1, len(freqs) - 1)), gain=g0)

    # 3. Emotional Harp & Celesta Score (Quiet D-minor -> Radiant F-Lydian Wonder!)
    notes = [
        # Act 1: Solitary evening walk
        (0.7, 293.66, 2.2, 0.13), (1.7, 349.23, 2.0, 0.13), (2.7, 440.00, 2.4, 0.14),
        (4.0, 392.00, 2.1, 0.13), (5.0, 349.23, 2.0, 0.12),
        # Act 2: Moon-Stag steps out (wondrous Lydian brightness)
        (7.2, 349.23, 2.2, 0.14), (8.1, 440.00, 2.0, 0.15), (9.0, 523.25, 2.2, 0.16),
        (10.0, 659.25, 2.4, 0.17), (11.1, 587.33, 2.2, 0.16), (12.1, 523.25, 2.2, 0.15),
        # Act 3: Gentle bow & fingertip bloom!
        (13.4, 440.00, 2.0, 0.16), (14.3, 523.25, 2.0, 0.17), (15.1, 659.25, 2.2, 0.18),
        (15.7, 783.99, 3.2, 0.21), (15.7, 392.00, 3.6, 0.17), (16.5, 880.00, 2.6, 0.19),
        (17.4, 1046.50, 3.0, 0.20), (18.4, 880.00, 2.6, 0.17),
        # Act 4: Quiet blessing & onward walk
        (19.8, 698.46, 3.0, 0.18), (19.8, 349.23, 3.6, 0.16), (20.9, 659.25, 2.8, 0.16),
        (21.9, 523.25, 3.0, 0.16), (23.0, 698.46, 3.2, 0.15),
    ]
    for nt, freq, dur, gn in notes:
        mlen = int(dur * SR)
        mt = np.arange(mlen) / SR
        env = np.minimum(mt / 0.015, 1.0) * np.exp(-mt * 1.65)
        sig = (
            0.60 * np.sin(2 * np.pi * freq * mt)
            + 0.25 * np.sin(2 * np.pi * freq * 2.0 * mt) * np.exp(-mt * 3.5)
            + 0.11 * np.sin(2 * np.pi * freq * 3.0 * mt) * np.exp(-mt * 7.0)
        ) * env
        add_seg(nt, sig, pan=0.28 * math.sin(nt * 0.9), gain=gn)

    # Lush ethereal string-pad blooming from Stag reveal through touch & epilogue!
    pad_env = np.clip((t - 7.0) / 2.2, 0.0, 1.0) * (0.55 + 0.55 * np.clip((t - 15.5) / 1.0, 0.0, 1.0)) * np.clip((DURATION - t) / 1.8, 0.0, 1.0)
    pad = (
        0.046 * np.sin(2 * np.pi * 174.61 * t)   # F3
        + 0.034 * np.sin(2 * np.pi * 261.63 * t) # C4
        + 0.026 * np.sin(2 * np.pi * 329.63 * t) # E4
        + 0.020 * np.sin(2 * np.pi * 392.00 * t) # G4
    ) * pad_env
    left += pad
    right += pad

    fade = np.clip(t / 0.75, 0.0, 1.0) * np.clip((DURATION - t) / 1.25, 0.0, 1.0)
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
# 60 fps Cinema Renderer — The Unexpected Encounter
# ---------------------------------------------------------------------------
class UnexpectedEncounterRenderer:
    def __init__(self):
        self.gy = 434.0
        self.rng = np.random.default_rng(202612142)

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
                float(self.rng.uniform(-40, 380)),
                float(self.rng.uniform(16, 275)),
                float(self.rng.uniform(0.65, 1.75)),
                float(self.rng.uniform(0, 6.28)),
                float(self.rng.uniform(1.0, 2.7)),
            )
            for _ in range(78)
        ]

        self.fireflies = [
            (
                float(self.rng.uniform(12, WORLD_W - 12)),
                float(self.rng.uniform(225, self.gy - 8)),
                float(self.rng.uniform(6.0, 20.0)),
                float(self.rng.uniform(5.0, 16.0)),
                float(self.rng.uniform(0.45, 1.15)),
                float(self.rng.uniform(0, 6.28)),
                bool(i % 2 == 0),
            )
            for i in range(26)
        ]

        # Wonder burst sparks when Marrow touches the Moon-Stag (t=15.65)
        self.wonder_sparks = [
            (
                float(self.rng.uniform(-1.0, 1.0)),
                float(self.rng.uniform(-1.25, 0.45)),
                float(self.rng.uniform(22.0, 96.0)),
                float(self.rng.uniform(0.9, 2.2)),
                float(self.rng.uniform(0, 6.28)),
            )
            for _ in range(36)
        ]

        self._gd = None
        self._cam_x = 0.0
        self._cam_y = 0.0
        self._zoom = 1.0

    def _px(self, wx: float) -> float:
        sx = (wx - self._cam_x - WORLD_W * 0.5) * self._zoom + WORLD_W * 0.5
        return sx * SCALE

    def _py(self, wy: float) -> float:
        pivot_y = self.gy - 48.0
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
        t, sim_t = st.t, st.sim_t

        base = self.sky_base.copy()
        glow = Image.new("RGBA", (W // 4, H // 4), (0, 0, 0, 0))
        self._gd = ImageDraw.Draw(glow, "RGBA")
        overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay, "RGBA")

        # 1. Sky, Aurora Curtains (bloom brighter on touch!) & Crescent Moon
        self._draw_sky_and_aurora(d, t, sim_t, st.aurora_boost)

        # 2. Enchanted Moonlit Pine Forest, Reflective Pond & Parting Mist
        self._draw_forest_and_pond(d, t, sim_t, st)

        # 3. Hoofstep Starlight Flower Blooms left behind by the Moon-Stag!
        self._draw_starlight_flowers(d, t)

        # 4. THE CELESTIAL MOON-STAG (Articulated 4-Leg Stride, Starlight Antlers & Gentle Bow!)
        if st.stag.alpha > 0.01:
            self._draw_celestial_stag(d, t, sim_t, st.stag)

        # 5. MARROW — Walking Knight with Glowing Hand-Lantern & Real Verlet Silk Cape!
        self._draw_marrow(d, st)

        # 6. Wonder Ripple & Floating Stardust Burst when Fingertips Meet the Stag!
        if st.touch_bloom > 0.01:
            self._draw_touch_wonder(d, t, st.touch_bloom)

        # 7. Dancing Forest Fireflies (rise gently during wonder bloom)
        self._draw_fireflies(d, t, st.touch_bloom)

        # 8. Editorial Animated Typography
        self._draw_typography(d, t)

        glow_soft = glow.filter(ImageFilter.GaussianBlur(radius=9.5)).resize((W, H), Image.Resampling.BILINEAR)
        out = Image.alpha_composite(Image.alpha_composite(base, glow_soft), overlay).convert("RGB")

        fade = clamp(min(t / 0.70, (DURATION - t) / 1.20), 0.0, 1.0)
        if fade < 0.995:
            out = Image.eval(out, lambda v: int(v * fade))
        return out

    # -----------------------------------------------------------------------
    # Sky, Undulating Aurora & Crescent Moon
    # -----------------------------------------------------------------------
    def _draw_sky_and_aurora(self, d: ImageDraw.ImageDraw, t: float, sim_t: float, a_boost: float):
        g = 0.25
        for ci in range(11):
            ax = 32.0 + ci * 28.0 + math.sin(sim_t * 0.42 + ci * 0.65) * 14.0
            ay = 148.0 + math.cos(sim_t * 0.36 + ci * 0.5) * 16.0
            col = AURORA_TEAL if ci % 2 == 0 else AURORA_INDIGO
            a = (22.0 + 18.0 * math.sin(sim_t * 0.65 + ci * 0.9)) * a_boost
            self._gd.ellipse(((ax - 24) * SCALE * g, (ay - 52) * SCALE * g, (ax + 24) * SCALE * g, (ay + 52) * SCALE * g), fill=rgba(col, a))

        for sx, sy, sz, ph, sp in self.stars:
            vx = sx - self._cam_x * 0.18
            if -8 <= vx <= WORLD_W + 8:
                tw = 0.45 + 0.55 * math.sin(t * sp + ph)
                r = ps(sz * 0.58)
                d.ellipse((vx * SCALE - r, (sy - self._cam_y * 0.12) * SCALE - r, vx * SCALE + r, (sy - self._cam_y * 0.12) * SCALE + r), fill=rgba(MOON_COL, 52 + 188 * tw))

        # Crescent Moon in upper right
        mx_u, my_u = 258.0, 96.0
        self._gd.ellipse(((mx_u - 42) * SCALE * g, (my_u - 42) * SCALE * g, (mx_u + 42) * SCALE * g, (my_u + 42) * SCALE * g), fill=rgba(MOON_COL, 70))
        self._gd.ellipse(((mx_u - 20) * SCALE * g, (my_u - 20) * SCALE * g, (mx_u + 20) * SCALE * g, (my_u + 20) * SCALE * g), fill=rgba(MOON_COL, 108))
        mx, my, mr = mx_u * SCALE, my_u * SCALE, ps(15.0)
        pts = [(mx + math.cos(math.radians(52.0 + 256.0 * i / 24.0)) * mr, my + math.sin(math.radians(52.0 + 256.0 * i / 24.0)) * mr) for i in range(25)]
        pts.extend(quad_pts(pts[-1], (mx - mr * 0.42, my), pts[0], 16)[1:-1])
        d.polygon(pts, fill=rgba(MOON_COL, 248))

    # -----------------------------------------------------------------------
    # Midnight Pine Glade, Shimmering Pond & Parting Forest Mist
    # -----------------------------------------------------------------------
    def _draw_forest_and_pond(self, d: ImageDraw.ImageDraw, t: float, sim_t: float, st: FrameSim):
        gy = self.gy
        sway = math.sin(sim_t * 0.85) * 2.2

        # Reflective forest pond band behind clearing
        pond_top = gy - 44.0
        self._glow_oval(160.0, gy - 22.0, 155.0, 20.0, MIST_COL, 48 + 30 * st.stag.alpha)
        d.line([(self._px(-30), self._py(pond_top)), (self._px(360), self._py(pond_top))], fill=rgba(MOON_COL, 64), width=max(1, int(self._ps(0.95))))
        for ri in range(6):
            ry = pond_top + 6.0 + ri * 5.8
            sh = math.sin(sim_t * 1.2 + ri * 0.9) * 4.5
            d.line([(self._px(10 + sh), self._py(ry)), (self._px(320 + sh), self._py(ry))], fill=rgba(STAG_CYAN if st.stag.alpha > 0.3 else MOON_COL, 38 + (ri % 3) * 14), width=max(1, int(self._ps(0.95))))

        # Tall framing moonlit pines (parallax 0.82x depth)
        for bx, bh in [(12, 162), (46, 132), (82, 110), (262, 126), (294, 154), (324, 138)]:
            tip_x, tip_y = bx + sway * 0.65, gy - bh
            d.line([(self._px(bx), self._py(gy + 4)), (self._px(tip_x), self._py(tip_y))], fill=rgba(PINE_COL, 175), width=max(1, int(self._ps(1.5))))
            for b in range(5):
                fr = 0.22 + b * 0.16
                rx, ry = lerp(bx, tip_x, fr), lerp(gy, tip_y, fr)
                sp = (1.0 - fr * 0.72) * 24.0
                d.line([(self._px(rx - sp), self._py(ry + 12)), (self._px(rx), self._py(ry)), (self._px(rx + sp), self._py(ry + 12))], fill=rgba(PINE_COL, 168), width=max(1, int(self._ps(1.15))))

        # Ethereal parting mist drifting around the Moon-Stag's entrance on the right!
        mist_a = 42.0 + 36.0 * smoothstep(clamp((t - 5.8) / 2.2, 0.0, 1.0)) * (1.0 - 0.45 * smoothstep(clamp((t - 21.0) / 3.5, 0.0, 1.0)))
        for mi in range(5):
            mx = 195.0 + mi * 34.0 + math.sin(sim_t * 0.7 + mi * 1.3) * 14.0
            my = gy - 12.0 - (mi % 2) * 16.0
            self._glow_oval(mx, my, 46.0, 16.0, STAG_CYAN, mist_a)

        # Mossy moonlit ground path
        self._glow_oval(160.0, gy + 12.0, 165.0, 30.0, GROUND_COL, 68)
        g_pts = quad_pts((self._px(-40), self._py(gy + 3)), (self._px(160), self._py(gy - 4)), (self._px(360), self._py(gy + 3)), 24)
        d.line(g_pts, fill=rgba((118, 174, 176), 205), width=max(1, int(self._ps(1.55))))

    # -----------------------------------------------------------------------
    # Hoofstep Starlight Flower Blooms (Lingering Miracle Left Behind!)
    # -----------------------------------------------------------------------
    def _draw_starlight_flowers(self, d: ImageDraw.ImageDraw, t: float):
        gy = self.gy
        # Flowers bloom softly where the Moon-Stag stepped — and one golden flower blooms right at Marrow's boots during the touch!
        blooms = [
            (276.0, 7.8, STAG_CYAN, 11.0),
            (242.0, 9.2, STAG_CYAN, 12.5),
            (214.0, 10.6, GOLD_BRIGHT, 13.0),
            (142.0, 15.8, GOLD_BRIGHT, 15.5),  # The lingering blessing flower right beside Marrow!
        ]
        for fx, t0, col, max_h in blooms:
            if t < t0:
                continue
            u = smootherstep(clamp((t - t0) / 1.1, 0.0, 1.0))
            sw = math.sin(t * 1.9 + fx * 0.1) * 1.8
            tip = (fx + sw, gy - max_h * u)
            pts = quad_pts((self._px(fx), self._py(gy + 1)), (self._px(fx + sw * 0.4), self._py(gy - max_h * 0.5 * u)), (self._px(tip[0]), self._py(tip[1])), 8)
            d.line(pts, fill=rgba((126, 212, 184), 210 * u), width=max(1, int(self._ps(1.15))))
            self._glow_oval(tip[0], tip[1], 8.5 * u, 8.5 * u, col, 135 * u)
            # Delicate 4-petal glowing blossom
            for ang in (0, 60, 120, 180, 240, 300):
                ar = math.radians(ang + t * 14.0)
                px_p = tip[0] + math.cos(ar) * 2.8 * u
                py_p = tip[1] + math.sin(ar) * 2.8 * u
                r = self._ps(0.95 * u)
                d.ellipse((self._px(px_p) - r, self._py(py_p) - r, self._px(px_p) + r, self._py(py_p) + r), fill=rgba(col, 235 * u))
            r0 = self._ps(1.3 * u)
            d.ellipse((self._px(tip[0]) - r0, self._py(tip[1]) - r0, self._px(tip[0]) + r0, self._py(tip[1]) + r0), fill=(255, 255, 255, int(248 * u)))

    # -----------------------------------------------------------------------
    # THE CELESTIAL MOON-STAG — Sumi-e Silver-Cyan Spirit & Starlight Antlers!
    # -----------------------------------------------------------------------
    def _draw_celestial_stag(self, d: ImageDraw.ImageDraw, t: float, sim_t: float, s: StagPose):
        a = s.alpha
        f = 1.0 if s.turn_away > 0.5 else -1.0  # -1 facing left toward Marrow, +1 striding back into pines
        wx, wy = s.wx, s.wy

        # Luminous ethereal aura enveloping the Stag
        self._glow_oval(wx, wy - 56.0, 56.0, 58.0, STAG_CYAN, 78 * a)
        self._glow_oval(wx + f * 18.0, wy - 86.0 + s.bow_u * 26.0, 42.0, 34.0, GOLD_BRIGHT, 88 * a)

        # Body anchor points (graceful tall deer proportions!)
        sh_x, sh_y = wx + f * 16.0, wy - 44.0 + s.bow_u * 3.0
        hp_x, hp_y = wx - f * 17.0, wy - 41.0
        c_near = rgba(STAG_SILVER, 246 * a)
        c_far = rgba(STAG_CYAN, 175 * a)

        # 1. Slender Articulated 4-Leg Deer Stride (2-segment high-stepping grace!)
        for ax, ay, ph_o, is_f, is_near in [
            (hp_x - f * 2.5, hp_y + 4.0, math.pi, False, False),
            (sh_x - f * 2.5, sh_y + 4.5, 0.0, True, False),
            (hp_x + f * 2.0, hp_y + 4.0, 0.0, False, True),
            (sh_x + f * 2.0, sh_y + 4.5, math.pi, True, True),
        ]:
            sw = math.sin(s.walk_ph + ph_o) * s.walk_amt
            lift = max(0.0, -math.cos(s.walk_ph + ph_o)) * s.walk_amt * 7.5
            fx = ax + f * sw * 13.0 + (f * 3.0 * s.bow_u if is_f else 0.0)
            fy = wy - lift
            kx = (ax + fx) * 0.5 + f * (3.5 if not is_f else -2.2)
            ky = (ay + fy) * 0.5 - 2.0
            col = c_near if is_near else c_far
            draw_brush_ribbon(d, [(self._px(ax), self._py(ay)), (self._px(kx), self._py(ky)), (self._px(fx), self._py(fy))], [self._ps(3.4), self._ps(2.2), self._ps(1.2)], col)

        # 2. Flowing Ethereal Spirit Tail Ribbon
        tw = math.sin(sim_t * 3.0) * 3.5
        t_pts = quad_pts((self._px(hp_x - f * 5.0), self._py(hp_y - 2.0)), (self._px(hp_x - f * 15.0), self._py(hp_y + 4.0 + tw)), (self._px(hp_x - f * 22.0), self._py(hp_y + 14.0 + tw * 1.4)), 8)
        draw_brush_ribbon(d, t_pts, [self._ps(lerp(3.2, 0.4, i / 8.0)) for i in range(9)], rgba(STAG_CYAN, 215 * a))

        # 3. Sculpted Organic Calligraphic Deer Torso (graceful arched back, rounded rump, tapered waist & deep chest!)
        p_sh_t = (self._px(sh_x + f * 5.0), self._py(sh_y - 7.5))
        p_hp_t = (self._px(hp_x - f * 4.5), self._py(hp_y - 6.2))
        p_hp_b = (self._px(hp_x - f * 4.0), self._py(hp_y + 6.5))
        p_sh_b = (self._px(sh_x + f * 5.5), self._py(sh_y + 9.2))
        b_top = quad_pts(p_sh_t, (self._px(wx - f * 2.0), self._py(wy - 45.5)), p_hp_t, 12)
        b_rump = quad_pts(p_hp_t, (self._px(hp_x - f * 12.5), self._py(hp_y - 0.5)), p_hp_b, 8)[1:]
        b_bot = quad_pts(p_hp_b, (self._px(wx - f * 2.0), self._py(wy - 35.5)), p_sh_b, 12)[1:]
        b_chest = quad_pts(p_sh_b, (self._px(sh_x + f * 13.5), self._py(sh_y + 2.0)), p_sh_t, 8)[1:]
        torso_pts = b_top + b_rump + b_bot + b_chest
        d.polygon(torso_pts, fill=(8, 18, 28, int(222 * a)))
        d.line(torso_pts, fill=c_near, width=max(1, int(self._ps(1.85))))
        # Inner flowing cyan-gold spirit calligraphy along flank
        d.line(quad_pts((self._px(sh_x + f * 4.0), self._py(sh_y + 1.0)), (self._px(wx), self._py(wy - 40.5)), (self._px(hp_x - f * 4.0), self._py(hp_y)), 12), fill=rgba(STAG_CYAN, 175 * a), width=max(1, int(self._ps(1.25))))

        # 4. Arched Noble Neck (gracefully bows down to meet Marrow's outstretched hand!)
        neck_top_x = sh_x + f * lerp(14.0, 34.0, s.bow_u)
        neck_top_y = sh_y - lerp(34.0, 4.0, s.bow_u)
        neck_mid_x = sh_x + f * lerp(11.0, 22.0, s.bow_u)
        neck_mid_y = sh_y - lerp(18.0, 14.0, s.bow_u)
        n_pts = quad_pts((self._px(sh_x + f * 3.0), self._py(sh_y - 2.0)), (self._px(neck_mid_x), self._py(neck_mid_y)), (self._px(neck_top_x), self._py(neck_top_y)), 12)
        draw_brush_ribbon(d, n_pts, [self._ps(lerp(10.5, 5.2, i / 12.0)) for i in range(13)], (9, 20, 32, int(235 * a)), c_near)
        # Flowing luminous chest mane wisps
        for mi in range(3):
            mw = math.sin(sim_t * 2.8 + mi * 1.1) * 2.5
            m_pts = quad_pts((self._px(sh_x + f * (6.0 + mi * 2.0)), self._py(sh_y - 6.0 + mi * 4.5)), (self._px(sh_x + f * (12.0 + mi * 2.0) + mw), self._py(sh_y + 4.0 + mi * 4.5)), (self._px(sh_x + f * (8.0 + mi * 1.5) + mw * 1.4), self._py(sh_y + 14.0 + mi * 3.5)), 8)
            draw_brush_ribbon(d, m_pts, [self._ps(lerp(2.2, 0.4, i / 8.0)) for i in range(9)], rgba(STAG_CYAN, 195 * a))

        # 5. Noble Sculpted Stag Head, Gentle Glowing Eyes & Delicate Ears
        hx, hy = neck_top_x, neck_top_y
        snout_x = hx + f * lerp(16.0, 15.0, s.bow_u)
        snout_y = hy + lerp(4.5, 9.5, s.bow_u)
        hd = [
            (self._px(hx - f * 5.0), self._py(hy + 4.5)), (self._px(hx - f * 5.5), self._py(hy - 5.5)),
            (self._px(hx + f * 4.5), self._py(hy - 6.0)), (self._px(snout_x), self._py(snout_y - 1.5)),
            (self._px(snout_x - f * 2.5), self._py(snout_y + 3.0)), (self._px(hx + f * 1.5), self._py(hy + 5.5)),
        ]
        d.polygon(hd, fill=(8, 18, 28, int(244 * a)))
        d.line(hd + [hd[0]], fill=c_near, width=max(1, int(self._ps(1.65))))
        # Alert graceful deer ear
        d.polygon([(self._px(hx - f * 3.5), self._py(hy - 4.5)), (self._px(hx - f * 10.5), self._py(hy - 12.5)), (self._px(hx - f * 0.5), self._py(hy - 6.0))], fill=(8, 18, 28, int(240 * a)), outline=c_near)
        # Warm luminous golden eye
        ex, ey = hx + f * 3.5, hy - 1.2 + s.bow_u * 2.0
        self._glow_oval(ex, ey, 5.5, 4.5, GOLD_BRIGHT, 165 * a)
        d.ellipse((self._px(ex - 1.8), self._py(ey - 1.5), self._px(ex + 1.8), self._py(ey + 1.5)), fill=rgba(GOLD_BRIGHT, 255 * a))
        d.ellipse((self._px(ex - 0.6), self._py(ey - 0.6), self._px(ex + 0.6), self._py(ey + 0.6)), fill=(255, 255, 255, int(255 * a)))

        # 6. MAGNIFICENT BRANCHING GOLDEN STARLIGHT ANTLER CROWN!
        ant_tilt = s.bow_u * 0.55 * f
        ca, sa_t = math.cos(ant_tilt), math.sin(ant_tilt)

        def ant_pt(lx: float, ly: float) -> Tuple[float, float]:
            rx = lx * f * ca - ly * sa_t
            ry = lx * f * sa_t + ly * ca
            return (hx + rx, hy - 5.0 + ry)

        # Twin main sweeping antler beams + 4 graceful constellation tines each!
        for beam_scale, b_col, b_w in [(1.0, GOLD_BRIGHT, 2.8), (0.82, STAG_SILVER, 2.0)]:
            off_x = 0.0 if beam_scale > 0.9 else -4.0
            p0 = ant_pt(off_x, 0.0)
            p1 = ant_pt(off_x - 8.0 * beam_scale, -18.0 * beam_scale)
            p2 = ant_pt(off_x + 4.0 * beam_scale, -38.0 * beam_scale)
            p3 = ant_pt(off_x - 6.0 * beam_scale, -52.0 * beam_scale)
            main_pts = quad_pts((self._px(p0[0]), self._py(p0[1])), (self._px(p1[0]), self._py(p1[1])), (self._px(p2[0]), self._py(p2[1])), 10) + quad_pts((self._px(p2[0]), self._py(p2[1])), (self._px(lerp(p2[0], p3[0], 0.5)), self._py(lerp(p2[1], p3[1], 0.5) - 4.0)), (self._px(p3[0]), self._py(p3[1])), 8)[1:]
            self._glow_line(p0, p2, b_col, 130 * a, 6.5)
            self._glow_line(p2, p3, b_col, 135 * a, 5.0)
            draw_brush_ribbon(d, main_pts, [self._ps(lerp(b_w, 0.5, i / (len(main_pts) - 1))) for i in range(len(main_pts))], rgba(b_col, 248 * a))

            # Branching tines + tiny starlight nodes hovering at antler tips!
            tines = [
                (p1, ant_pt(off_x + 12.0 * beam_scale, -24.0 * beam_scale)),
                (p1, ant_pt(off_x - 20.0 * beam_scale, -28.0 * beam_scale)),
                (p2, ant_pt(off_x + 18.0 * beam_scale, -44.0 * beam_scale)),
                (p2, ant_pt(off_x - 16.0 * beam_scale, -46.0 * beam_scale)),
            ]
            for tb, tt in tines:
                self._glow_line(tb, tt, b_col, 115 * a, 4.2)
                d.line([(self._px(tb[0]), self._py(tb[1])), (self._px(tt[0]), self._py(tt[1]))], fill=rgba(b_col, 238 * a), width=max(1, int(self._ps(1.45))))
                tw = 0.65 + 0.35 * math.sin(t * 3.8 + tt[0])
                self._glow_oval(tt[0], tt[1], 5.5, 5.5, GOLD_BRIGHT, 145 * tw * a)
                r = self._ps(1.25 * tw)
                d.ellipse((self._px(tt[0]) - r, self._py(tt[1]) - r, self._px(tt[0]) + r, self._py(tt[1]) + r), fill=(255, 255, 255, int(245 * a)))

    # -----------------------------------------------------------------------
    # MARROW — Walking Knight with Warm Trail Lantern & Real Verlet Silk Cape!
    # -----------------------------------------------------------------------
    def _draw_marrow(self, d: ImageDraw.ImageDraw, st: FrameSim):
        m = st.marrow
        edge_col = (204, 222, 242, 248)
        dim_edge = (118, 140, 166, 222)
        trim_col = (236, 200, 138, 244)
        eye_col = (255, 228, 136, 255)

        hip_x, hip_y = m.wx, m.wy - 23.0 + m.crouch
        sh_x, sh_y = hip_x + 2.0 + m.lean, hip_y - 20.0 + m.crouch * 0.25

        # 1. 10-Node Verlet Cloth Silk Cape (3 tapered ribbons!)
        for si, (strand, fill_c, w_max) in enumerate(zip(st.cape_strands, [rgba(SCARF_HI, 238), rgba(SCARF_RED, 230), rgba(GOLD_BRIGHT, 208)], [4.0, 3.4, 2.6])):
            pts_px = [(self._px(x), self._py(y)) for x, y in strand]
            n = len(pts_px)
            ws = [self._ps(w_max * (0.45 + 0.55 * math.sin((i / (n - 1)) * math.pi * 0.85)) * (1.0 - 0.55 * (i / (n - 1)))) for i in range(n)]
            draw_brush_ribbon(d, pts_px, ws, fill_c)

        def fk(p0, deg, length):
            r = math.radians(deg)
            return (p0[0] + math.sin(r) * length, p0[1] + math.cos(r) * length)

        # 2. Articulated Legs
        for side, th, sh, col in [(-1, m.l_thigh, m.l_shin, dim_edge), (1, m.r_thigh, m.r_shin, edge_col)]:
            h0 = (hip_x + side * 1.5, hip_y)
            kn = fk(h0, th, 11.8)
            ft = fk(kn, sh, 11.6)
            self._draw_limb(d, h0, kn, 2.5, 2.0, col, dim_edge)
            self._draw_limb(d, kn, ft, 2.0, 2.2, col, dim_edge)
            d.rounded_rectangle((self._px(ft[0] - 3.2), self._py(ft[1] - 2.6), self._px(ft[0] + 5.2), self._py(ft[1] + 2.0)), radius=max(1, int(self._ps(1.5))), fill=(6, 8, 12, 248), outline=col, width=max(1, int(self._ps(1.35))))

        # 3. Far Arm carrying Warm Glowing Trail Lantern!
        l_el = fk((sh_x + 2.0, sh_y + 2.0), m.l_arm, 9.8)
        l_hn = fk(l_el, m.l_fore, 9.4)
        self._draw_limb(d, (sh_x + 2.0, sh_y + 2.0), l_el, 2.0, 1.7, dim_edge, dim_edge)
        self._draw_limb(d, l_el, l_hn, 1.7, 2.0, edge_col, dim_edge)
        # Hanging hand lantern swaying gently!
        lan_sw = math.sin(st.sim_t * 3.4) * 1.6
        lx, ly = l_hn[0] + 1.5 + lan_sw, l_hn[1] + 6.5
        d.line([(self._px(l_hn[0]), self._py(l_hn[1])), (self._px(lx), self._py(ly - 4.0))], fill=trim_col, width=max(1, int(self._ps(1.0))))
        self._glow_oval(lx, ly, 24.0 + m.lantern_boost * 10.0, 24.0 + m.lantern_boost * 10.0, EMBER_WARM, 95 + m.lantern_boost * 35)
        self._glow_oval(lx, ly, 12.0 + m.lantern_boost * 5.0, 12.0 + m.lantern_boost * 5.0, GOLD_BRIGHT, 145)
        d.rounded_rectangle((self._px(lx - 3.4), py_l0 := self._py(ly - 4.2), self._px(lx + 3.4), self._py(ly + 4.2)), radius=max(1, int(self._ps(1.4))), fill=(12, 10, 10, 242), outline=rgba(GOLD_BRIGHT, 245), width=max(1, int(self._ps(1.3))))
        d.ellipse((self._px(lx - 1.5), self._py(ly - 1.5), self._px(lx + 1.5), self._py(ly + 1.5)), fill=(255, 252, 232, 255))

        # 4. Cuirass Torso + Glowing Ribs & Ember Heart
        torso = [(self._px(sh_x - 5.5), self._py(sh_y + 1.0)), (self._px(sh_x + 6.5), self._py(sh_y + 1.5)), (self._px(hip_x + 5.0), self._py(hip_y)), (self._px(hip_x - 4.8), self._py(hip_y))]
        d.polygon(torso, fill=(6, 8, 12, 246))
        d.line(torso + [torso[0]], fill=edge_col, width=max(1, int(self._ps(1.55))))
        hx_c, hy_c = lerp(hip_x, sh_x, 0.58) + 2.0, lerp(hip_y, sh_y, 0.58)
        self._glow_oval(hx_c, hy_c, 9.5, 9.5, GOLD_BRIGHT, 128)
        for ri in range(3):
            ry = sh_y + 5.0 + ri * 3.6
            rx = lerp(sh_x, hip_x, 0.25 + ri * 0.22) + 1.8
            d.line([(self._px(rx - 3.6), self._py(ry)), (self._px(rx + 3.6), self._py(ry))], fill=(240, 232, 216, 230), width=max(1, int(self._ps(1.25))))
        d.ellipse((self._px(hx_c - 1.8), self._py(hy_c - 1.8), self._px(hx_c + 1.8), self._py(hy_c + 1.8)), fill=rgba(GOLD_BRIGHT, 252))

        # 5. Near Arm (reaches gently forward to meet the Moon-Stag!)
        r_el = fk((sh_x - 3.0, sh_y + 2.0), m.r_arm, 10.0)
        r_hn = fk(r_el, m.r_fore, 9.8)
        self._draw_limb(d, (sh_x - 3.0, sh_y + 2.0), r_el, 2.2, 1.85, edge_col, dim_edge)
        self._draw_limb(d, r_el, r_hn, 1.85, 2.1, edge_col, dim_edge)
        d.rounded_rectangle((self._px(sh_x - 7.5), self._py(sh_y - 2.0), self._px(sh_x + 2.5), self._py(sh_y + 5.8)), radius=max(1, int(self._ps(3.6))), fill=(6, 8, 12, 248), outline=edge_col, width=max(1, int(self._ps(1.5))))

        # 6. 3/4 Dark Souls Fluted Helmet with Gentle Awe / Joyful Crescent Eyes
        hx, hy = sh_x + 1.8, sh_y - 10.2
        rad = math.radians(m.head_pitch)
        cs, sn = math.cos(rad), math.sin(rad)

        def rt(lx0, ly0):
            dx, dy = lx0, ly0 - 8.0
            return (self._px(hx + dx * cs - dy * sn), self._py(hy + 8.0 + dx * sn + dy * cs))

        helm = [rt(-5.4, 7.4), rt(-8.2, 1.0), rt(-7.0, -5.5), rt(-1.0, -9.8), rt(6.4, -5.8), rt(9.8, -0.8), rt(6.4, 6.2), rt(-0.2, 8.6)]
        d.polygon(helm, fill=(6, 8, 12, 250))
        d.line(helm + [helm[0]], fill=edge_col, width=max(1, int(self._ps(1.55))))
        d.line([helm[4], helm[5], helm[6]], fill=rgba(STAG_CYAN if st.stag.alpha > 0.35 else GOLD_BRIGHT, 232), width=max(1, int(self._ps(1.7))))
        d.line([rt(-0.8, -0.9), rt(8.6, -0.9)], fill=trim_col, width=max(1, int(self._ps(1.1))))
        for ex, erx in [(2.2, 1.85), (6.0, 1.25)]:
            self._glow_oval(hx + ex, hy - 0.8, 4.5, 4.5, GOLD_BRIGHT, 148)
            if m.happy_u > 0.5:
                d.line(quad_pts(rt(ex - erx, -0.3), rt(ex, -2.3), rt(ex + erx, -0.3), 8), fill=eye_col, width=max(1, int(self._ps(1.65))))
            else:
                ey_s = 1.0 + 0.28 * m.awe_u
                d.polygon([rt(ex - erx, -1.3 * ey_s), rt(ex, -2.2 * ey_s), rt(ex + erx, -1.2 * ey_s), rt(ex, 0.7 * ey_s)], fill=eye_col)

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
        d.line([poly[0], poly[1]], fill=c_hi, width=max(1, int(self._ps(1.35))))
        d.line([poly[3], poly[2]], fill=c_lo, width=max(1, int(self._ps(1.15))))

    # -----------------------------------------------------------------------
    # Magical Golden-Cyan Wonder Ripple when Fingertips Meet the Moon-Stag!
    # -----------------------------------------------------------------------
    def _draw_touch_wonder(self, d: ImageDraw.ImageDraw, t: float, bloom: float):
        cx, cy = 136.0, self.gy - 38.0
        u = clamp((t - 15.6) / 3.8, 0.0, 1.0)
        # Expanding velvety golden-cyan aura & delicate light ring
        self._glow_oval(cx, cy, 24.0 + u * 54.0, 24.0 + u * 54.0, GOLD_BRIGHT, 145 * bloom)
        self._glow_oval(cx, cy, 14.0 + u * 24.0, 14.0 + u * 24.0, STAG_CYAN, 165 * bloom)
        if u < 0.65:
            ru = u / 0.65
            rr = 6.0 + ru * 76.0
            d.ellipse((self._px(cx - rr), self._py(cy - rr), self._px(cx + rr), self._py(cy + rr)), outline=rgba(GOLD_BRIGHT, 185 * (1.0 - ru)), width=max(1, int(self._ps(1.8 * (1.0 - ru) + 0.6))))
        # Swirling golden & cyan stardust drifting gently upward!
        for dx, dy, spd, sz, ph in self.wonder_sparks:
            sx = cx + dx * spd * u + math.sin(t * 2.8 + ph) * 8.0 * u
            sy = cy + dy * spd * u - u * u * 44.0
            fa = max(0.0, 1.0 - u) ** 0.7
            col = GOLD_BRIGHT if int(ph * 10) % 2 == 0 else STAG_CYAN
            self._glow_oval(sx, sy, 6.0 * fa, 6.0 * fa, col, 130 * fa)
            r = self._ps(sz * fa)
            d.ellipse((self._px(sx) - r, self._py(sy) - r, self._px(sx) + r, self._py(sy) + r), fill=rgba((255, 255, 255), 245 * fa))

    # -----------------------------------------------------------------------
    # Dancing Nocturnal Forest Fireflies
    # -----------------------------------------------------------------------
    def _draw_fireflies(self, d: ImageDraw.ImageDraw, t: float, bloom: float):
        for bx, by, rx, ry, sp, ph, warm in self.fireflies:
            fx = bx + math.sin(t * sp + ph) * rx
            fy = by + math.cos(t * sp * 1.2 + ph) * ry - bloom * 18.0
            pulse = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(t * 2.5 + ph * 2.0))
            col = GOLD_BRIGHT if warm else STAG_CYAN
            self._glow_oval(fx, fy, 8.2, 8.2, col, 130 * pulse)
            r = self._ps(1.45)
            d.ellipse((self._px(fx) - r, self._py(fy) - r, self._px(fx) + r, self._py(fy) + r), fill=rgba(col, 215 * pulse))
            r2 = self._ps(0.6)
            d.ellipse((self._px(fx) - r2, self._py(fy) - r2, self._px(fx) + r2, self._py(fy) + r2), fill=(255, 255, 255, int(245 * pulse)))

    # -----------------------------------------------------------------------
    # Editorial Hand-Annotated Story Typography
    # -----------------------------------------------------------------------
    def _draw_typography(self, d: ImageDraw.ImageDraw, t: float):
        badge = "PIXEL BONE  ·  60 FPS CINEMA"
        tb = d.textbbox((0, 0), badge, font=self.font_pill)
        d.text(((W - (tb[2] - tb[0])) / 2, 102), badge, font=self.font_pill, fill=(218, 234, 248, 185))

        title = "The Unexpected Encounter"
        tt = d.textbbox((0, 0), title, font=self.font_title)
        d.text(((W - (tt[2] - tt[0])) / 2, 148), title, font=self.font_title, fill=rgba(GOLD_BRIGHT, 240))

        # Act 1 (1.0..5.8): Ordinary evening
        if 1.0 <= t <= 5.8:
            a = smoothstep(min(clamp((t - 1.0) / 0.6, 0.0, 1.0), clamp((5.8 - t) / 0.6, 0.0, 1.0)))
            y0 = 608.0 + (1.0 - a) * 14.0
            for li, line in enumerate(["You think you know", "how tonight will go."]):
                b = d.textbbox((0, 0), line, font=self.font_caption)
                lx, ly = (W - (b[2] - b[0])) / 2, y0 + li * 68.0
                d.text((lx + 2, ly + 3), line, font=self.font_caption, fill=(0, 0, 0, int(200 * a)))
                d.text((lx, ly), line, font=self.font_caption, fill=(252, 248, 240, int(248 * a)))

        # Act 2 (6.6..12.2): The Moon-Stag reveals itself + animated brush underline beneath "rare"!
        if 6.6 <= t <= 12.2:
            a = smoothstep(min(clamp((t - 6.6) / 0.6, 0.0, 1.0), clamp((12.2 - t) / 0.6, 0.0, 1.0)))
            l1, l2 = "Then the quiet parts —", "and something rare steps out."
            y1 = 602.0 + (1.0 - a) * 14.0
            y2 = y1 + 70.0
            x1 = (W - d.textbbox((0, 0), l1, font=self.font_caption)[2]) / 2
            x2 = (W - d.textbbox((0, 0), l2, font=self.font_caption)[2]) / 2

            ul_u = smootherstep(clamp((t - 7.8) / 0.9, 0.0, 1.0))
            if ul_u > 0.02:
                pre = d.textbbox((0, 0), "and something ", font=self.font_caption)[2]
                w_r = d.textbbox((0, 0), "rare", font=self.font_caption)[2]
                ux0, ux1, uy = x2 + pre - 4, x2 + pre + w_r * ul_u + 4, y2 + 56.0
                d.line(quad_pts((ux0, uy), ((ux0 + ux1) * 0.5, uy + 5.0), (ux1, uy - 2.0), 12), fill=rgba(STAG_CYAN, 238 * a), width=5)

            for lx, ly, line in [(x1, y1, l1), (x2, y2, l2)]:
                d.text((lx + 2, ly + 3), line, font=self.font_caption, fill=(0, 0, 0, int(205 * a)))
                d.text((lx, ly), line, font=self.font_caption, fill=(252, 248, 240, int(250 * a)))

        # Act 3 (13.0..19.2): Tender fingertip touch + hand-drawn golden circle around "stay."!
        if 13.0 <= t <= 19.2:
            a = smoothstep(min(clamp((t - 13.0) / 0.6, 0.0, 1.0), clamp((19.2 - t) / 0.65, 0.0, 1.0)))
            l1, l2 = "The moments we never planned", "are often the ones that stay."
            y1 = 602.0 + (1.0 - a) * 14.0
            y2 = y1 + 70.0
            x1 = (W - d.textbbox((0, 0), l1, font=self.font_caption)[2]) / 2
            x2 = (W - d.textbbox((0, 0), l2, font=self.font_caption)[2]) / 2

            ci_u = smootherstep(clamp((t - 15.2) / 1.0, 0.0, 1.0))
            if ci_u > 0.02:
                pre = d.textbbox((0, 0), "are often the ones that ", font=self.font_caption)[2]
                w_st = d.textbbox((0, 0), "stay", font=self.font_caption)[2]
                cx, cy = x2 + pre + w_st * 0.5, y2 + 28.0
                rx, ry = w_st * 0.68, 38.0
                steps = max(2, int(round(32 * ci_u)))
                c_pts = [(cx + math.cos(-math.pi * 0.65 + (k / 32.0) * math.pi * 2.15) * rx, cy + math.sin(-math.pi * 0.65 + (k / 32.0) * math.pi * 2.15) * ry) for k in range(steps + 1)]
                d.line(c_pts, fill=rgba(GOLD_BRIGHT, 232 * a), width=4, joint="curve")

            for lx, ly, line in [(x1, y1, l1), (x2, y2, l2)]:
                d.text((lx + 2, ly + 3), line, font=self.font_caption, fill=(0, 0, 0, int(205 * a)))
                d.text((lx, ly), line, font=self.font_caption, fill=(252, 248, 240, int(250 * a)))

        # Act 4 (20.0..25.4): Quiet blessing
        if 20.0 <= t <= 25.4:
            a = smoothstep(min(clamp((t - 20.0) / 0.65, 0.0, 1.0), clamp((25.4 - t) / 0.8, 0.0, 1.0)))
            y0 = 608.0 + (1.0 - a) * 14.0
            for li, line in enumerate(["Keep walking —", "wonder still knows where to find you."]):
                b = d.textbbox((0, 0), line, font=self.font_caption)
                lx, ly = (W - (b[2] - b[0])) / 2, y0 + li * 68.0
                d.text((lx + 2, ly + 3), line, font=self.font_caption, fill=(0, 0, 0, int(205 * a)))
                d.text((lx, ly), line, font=self.font_caption, fill=rgba(GOLD_BRIGHT if li == 1 else (252, 248, 240), 250 * a))


# ---------------------------------------------------------------------------
# Parallel 2-Core 60 fps Encoder + Seamless Concat & Audio Mux
# ---------------------------------------------------------------------------
def _encode_chunk(args: Tuple[int, List[FrameSim], str]) -> str:
    chunk_id, chunk_frames, seg_path = args
    renderer = UnexpectedEncounterRenderer()
    preview_map = {
        int(round(3.60 * FPS)): PREVIEW_DIR / "beat_01_quiet_road.jpg",
        int(round(10.60 * FPS)): PREVIEW_DIR / "beat_02_moon_stag_arrives.jpg",
        int(round(16.30 * FPS)): PREVIEW_DIR / "beat_03_shared_spark.jpg",
        int(round(22.40 * FPS)): PREVIEW_DIR / "beat_04_blessing_left_behind.jpg",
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

    mp4_path = OUT_DIR / "Pixel Bone - The Unexpected Encounter.mp4"
    wav_path = OUT_DIR / ".tmp_unexpected_encounter.wav"
    concat_txt = OUT_DIR / ".tmp_concat.txt"

    print(f"Pre-simulating {TOTAL_FRAMES} frames @ {FPS} fps (Verlet cape + Celestial Moon-Stag)...", flush=True)
    all_frames = simulate_timeline()

    print(f"Synthesizing Ghibli-inspired stereo audio -> {wav_path}", flush=True)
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
