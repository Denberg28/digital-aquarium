#!/usr/bin/env python3
"""
Pixel Bone — 60 fps Cinema Episode:
"Where Your Fear Is"

Inspired by Carl Jung:
  "Where your fear is, there your task is."

A smooth-flowing 60 fps vertical HD (1080x1920, 26s) animated short on deep OLED:
  - Act I: Marrow stands near a small safe campfire facing a towering obsidian Shadow Archway
    guarded by a looming violet Shadow Specter ("Where your fear is," with sage-mint highlight).
  - Act II: Marrow lifts his golden trail lantern and walks steadily straight toward the fear;
    with every brave step, the monstrous shadow shrinks and softens ("there your task is. — Carl Jung").
  - Act III: At the threshold, after a breathless 0.40s audio hush, Marrow ignites the dormant
    Stone Beacon inside the arch — transforming the shadow into a golden starlit doorway!
  - Act IV: Radiant emerald-gold aurora blooms overhead as Marrow stands in the illuminated gate
    with crescent smile eyes and his silver wolf trots joyfully up to his side.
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
FONT_SERIF_ITALIC = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
FONT_SANS_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

# Palette — Shadow Indigo-Violet -> Radiant Beacon Gold & Jungian Sage-Mint
SKY_DARK = (14, 12, 34)
SKY_WARM = (12, 34, 44)
MOON_COL = (238, 244, 255)
GOLD_BRIGHT = (255, 232, 144)
EMBER_OUTER = (246, 124, 46)
SCARF_RED = (214, 74, 68)
SCARF_HI = (254, 162, 128)
SHADOW_VIOLET = (154, 92, 236)
SHADOW_EYE = (214, 152, 255)
SAGE_MINT = (138, 224, 164)
STONE_COL = (118, 126, 154)
RUNE_GOLD = (255, 218, 124)


def ps(s: float) -> float:
    return s * SCALE


def lerp(a: float, b: float, u: float) -> float:
    return a + (b - a) * u


def lerp_rgb(a: Tuple[int, int, int], b: Tuple[int, int, int], u: float) -> Tuple[int, int, int]:
    u = clamp(u, 0.0, 1.0)
    return (int(lerp(a[0], b[0], u)), int(lerp(a[1], b[1], u)), int(lerp(a[2], b[2], u)))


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
# Pre-Simulated 60 fps Physics & Choreography Timeline (1,560 frames)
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
    l_arm: float    # holds warm golden lantern!
    l_fore: float
    r_arm: float    # steady resolve / ignites beacon
    r_fore: float
    head_pitch: float
    happy_u: float
    resolve_u: float
    heart_pulse: float


@dataclass
class FrameSim:
    fi: int
    t: float
    sim_t: float
    cam_x: float
    cam_y: float
    cam_zoom: float
    marrow: MarrowPose
    cape_strands: List[List[Tuple[float, float]]]
    fear_scale: float     # 1.0 towering looming shadow -> shrinks smoothly as Marrow approaches -> 0 on beacon ignition!
    beacon_lit: float     # 0..1 golden light transformation blooming from t=16.05!
    wolf_pos: Tuple[float, float, float, float, float]  # (wx, wy, wa, wp, sit_u)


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
        happy_u=lerp(a.happy_u, b.happy_u, u), resolve_u=lerp(a.resolve_u, b.resolve_u, u),
        heart_pulse=lerp(a.heart_pulse, b.heart_pulse, u),
    )


def sample_marrow_pose(t: float, sim_t: float, gy: float) -> MarrowPose:
    # Heartbeat faster in Act 1 fear -> steadies & blazes warm in Act 2-3!
    if t < 7.0:
        hp = 0.85 + 0.52 * (max(0.0, math.sin(t * math.pi * 2.0 * 1.45)) ** 4)
    elif t < 16.0:
        hp = 1.05 + 0.28 * math.sin(t * 5.2)
    else:
        hp = 1.15 + 0.16 * math.sin(t * 2.4)

    def pose_stand(wx: float, lantern_hi: float = 0.0, happy: float = 0.0, resolve: float = 0.0, pitch: float = -6.0) -> MarrowPose:
        br = math.sin(sim_t * 2.2) * 0.65
        return MarrowPose(
            wx, gy, 0.8 + br * 0.25, lerp(1.0, 3.8, lantern_hi),
            -12.0, -6.0, 14.0, 5.0,
            lerp(24.0, 108.0, lantern_hi), lerp(44.0, 124.0, lantern_hi),
            lerp(-6.0, 22.0, resolve), lerp(14.0, 42.0, resolve),
            pitch, happy, resolve, hp,
        )

    def pose_brave_walk(wx: float, ph: float, lantern_hi: float = 0.65) -> MarrowPose:
        sw = math.sin(ph)
        l_th = sw * 26.0
        r_th = -sw * 26.0
        l_sh = l_th - max(0.0, -math.cos(ph)) * 26.0 - 6.0
        r_sh = r_th - max(0.0, math.cos(ph)) * 26.0 - 6.0
        return MarrowPose(
            wx, gy - abs(math.cos(ph)) * 1.5, 1.5, 4.5,
            l_th, l_sh, r_th, r_sh,
            lerp(36.0, 96.0, lantern_hi), lerp(68.0, 118.0, lantern_hi),
            -sw * 20.0, -sw * 20.0 + 18.0,
            -4.0, 0.0, 1.0, hp,
        )

    # Act 1 (0..6.8): Hesitant stance near safe campfire facing towering Shadow Arch
    if t < 6.8:
        u_hi = smoothstep(clamp((t - 5.4) / 1.4, 0.0, 1.0))
        return pose_stand(78.0, lantern_hi=u_hi * 0.45, happy=0.0, resolve=u_hi, pitch=lerp(-14.0, -6.0, u_hi))
    # Act 2 (6.8..13.6): Walks bravely straight toward the Shadow Archway (x=78 -> 196)!
    if t < 13.6:
        u = (t - 6.8) / 6.8
        wx = lerp(78.0, 196.0, smootherstep(u))
        wp = pose_brave_walk(wx, sim_t * 4.8, lantern_hi=lerp(0.45, 0.85, u))
        if u < 0.14:
            return _blend_marrow(pose_stand(wx, 0.45, 0.0, 1.0, -6.0), wp, u / 0.14)
        if u > 0.84:
            return _blend_marrow(wp, pose_stand(wx, 0.92, 0.0, 1.0, -8.0), (u - 0.84) / 0.16)
        return wp
    # Act 3 (13.6..19.2): Reaches Beacon Bowl -> raises lantern high to IGNITE at t=16.05!
    if t < 19.2:
        lift = smootherstep(clamp((t - 14.0) / 1.7, 0.0, 1.0)) * (1.0 - 0.45 * smootherstep(clamp((t - 17.5) / 1.5, 0.0, 1.0)))
        happy = smootherstep(clamp((t - 16.4) / 1.0, 0.0, 1.0))
        return pose_stand(196.0, lantern_hi=lerp(0.85, 1.12, lift), happy=happy, resolve=1.0 - happy * 0.6, pitch=lerp(-8.0, -12.0, lift))
    # Act 4 (19.2..26.0): Steps gently into the illuminated golden doorway beside the Beacon & smiles peacefully!
    u = smootherstep(clamp((t - 19.2) / 2.6, 0.0, 1.0))
    wx = lerp(196.0, 206.0, u)
    if t < 21.8:
        wp = pose_brave_walk(wx, sim_t * 4.2, lantern_hi=0.55)
        if u < 0.25:
            return _blend_marrow(pose_stand(wx, 0.65, 1.0, 0.3, -6.0), wp, u / 0.25)
        if u > 0.72:
            return _blend_marrow(wp, pose_stand(wx, 0.45, 1.0, 0.0, -4.0), (u - 0.72) / 0.28)
        return wp
    return pose_stand(206.0, lantern_hi=0.40, happy=1.0, resolve=0.0, pitch=-4.0)


def simulate_timeline() -> List[FrameSim]:
    gy = 434.0
    dt_real = 1.0 / FPS

    # 3-strand 10-node Verlet cloth cape
    n_nodes = 10
    seg_len = 3.6
    strands_curr = [[(76.0 - i * seg_len, gy - 41.0 + i * 2.4) for i in range(n_nodes)] for _ in range(3)]
    strands_prev = [list(s) for s in strands_curr]

    cam_x, cam_y, cam_zoom = 0.0, 0.0, 1.0
    sim_t = 0.0
    frames: List[FrameSim] = []

    for fi in range(TOTAL_FRAMES):
        t = fi * dt_real
        # Gentle poetic 0.50x slow-motion right on the Beacon Ignition moment (t=15.9..17.3)!
        if 15.85 <= t <= 17.35:
            su = (t - 15.85) / 1.50
            time_scale = 1.0 - 0.50 * math.sin(su * math.pi)
        else:
            time_scale = 1.0
        sim_t += dt_real * time_scale

        m = sample_marrow_pose(t, sim_t, gy)

        # Fear shrinks proportionally as Marrow steps closer, and dissolves completely on ignition!
        dist_shrink = lerp(1.0, 0.38, smootherstep(clamp((m.wx - 78.0) / 118.0, 0.0, 1.0)))
        ignite_dissolve = 1.0 - smootherstep(clamp((t - 16.0) / 1.1, 0.0, 1.0))
        fear_scale = dist_shrink * ignite_dissolve

        beacon_lit = smootherstep(clamp((t - 16.02) / 1.35, 0.0, 1.0))

        # Living cinema camera: tense push-in -> track brave walk -> tight beacon ignition -> grand radiant pull-back!
        if t < 6.8:
            u = smootherstep(t / 6.8)
            tx, ty, tz = lerp(-4.0, 4.0, u), -4.0, lerp(0.98, 1.08, u)
        elif t < 15.8:
            u = smootherstep((t - 6.8) / 9.0)
            tx, ty, tz = lerp(4.0, 26.0, u), lerp(-4.0, -8.0, u), lerp(1.08, 1.15, u)
        else:
            u = smootherstep(clamp((t - 15.8) / 4.2, 0.0, 1.0))
            tx, ty, tz = lerp(26.0, 12.0, u), lerp(-8.0, -6.0, u), lerp(1.15, 0.94, u)

        cam_x += (tx - cam_x) * (1.0 - math.exp(-dt_real * 3.8))
        cam_y += (ty - cam_y) * (1.0 - math.exp(-dt_real * 3.8))
        cam_zoom += (tz - cam_zoom) * (1.0 - math.exp(-dt_real * 3.0))
        bx = math.sin(t * 0.68) * 1.0
        by = math.cos(t * 0.55) * 1.1

        # Subtle camera pulse on beacon ignition (t=16.05)
        if 16.02 <= t <= 16.45:
            dt_i = t - 16.02
            amp = 3.2 * math.exp(-dt_i * 9.0)
            bx += math.sin(t * 95.0) * amp
            by += math.cos(t * 115.0) * amp * 0.7

        # Verlet cloth cape simulation (cold shadow wind pushing Marrow back in Act 1-2 -> warm updraft on ignition!)
        hip_y = m.wy - 23.0 + m.crouch
        sh_x_a = m.wx + 2.0 + m.lean - 4.0
        sh_y_a = hip_y - 20.0 + m.crouch * 0.25
        wind_x = -26.0 * (0.45 + 0.75 * fear_scale) - (32.0 if 16.0 <= t <= 17.6 else 0.0)
        wind_y = -28.0 if 16.0 <= t <= 17.6 else -4.0
        dt_c = dt_real * time_scale

        for si in range(3):
            curr, prev = strands_curr[si], strands_prev[si]
            anchor = (sh_x_a - si * 0.7, sh_y_a + 1.5 + si * 1.5)
            curr[0] = anchor
            prev[0] = anchor
            grav = 76.0 + si * 9.0
            for i in range(1, n_nodes):
                cx, cy = curr[i]
                px0, py0 = prev[i]
                vx, vy = (cx - px0) * 0.94, (cy - py0) * 0.94
                flut = math.sin(sim_t * (6.2 + si) - i * 0.7) * (15.0 if fear_scale > 0.3 else 10.0)
                nx = cx + vx + (wind_x - si * 4.5) * dt_c * dt_c * 8.0
                ny = cy + vy + (grav + wind_y + flut) * dt_c * dt_c * 5.0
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

        # Silver Wolf trots happily up the newly illuminated path in Act 4 (t=18.2..26.0)!
        if t < 18.2:
            wolf_pos = (-40.0, gy + 2.0, 0.0, 0.0, 0.0)
        elif t < 21.8:
            u = smootherstep((t - 18.2) / 3.6)
            wx_w = lerp(32.0, 174.0, u)
            wolf_pos = (wx_w, gy + 2.0, max(0.0, math.sin(u * math.pi)) ** 0.45, sim_t * 7.8, 0.0)
        else:
            sit_u = smootherstep(clamp((t - 21.8) / 1.1, 0.0, 1.0))
            wolf_pos = (174.0, gy + 2.0, 0.0, 0.0, sit_u)

        frames.append(FrameSim(
            fi=fi, t=t, sim_t=sim_t,
            cam_x=cam_x + bx, cam_y=cam_y + by, cam_zoom=cam_zoom,
            marrow=m, cape_strands=[list(s) for s in strands_curr],
            fear_scale=fear_scale, beacon_lit=beacon_lit, wolf_pos=wolf_pos,
        ))
    return frames


# ---------------------------------------------------------------------------
# 48 kHz Stereo Cinema Audio (Shadow Tension -> Silence Hush -> Golden Beacon!)
# ---------------------------------------------------------------------------
def synthesize_audio(wav_path: Path) -> None:
    rng = np.random.default_rng(20261217)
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

    # 0.40s silence hush right before beacon ignition (t=15.62..16.02)
    hush = 1.0 - 0.86 * np.exp(-((t - 15.82) ** 2) / 0.028)

    # 1. Brooding shadow wind & low cello tension drone (fades into radiant warmth at t=16.05!)
    noise = rng.standard_normal(n)
    wind = np.convolve(noise, np.ones(56) / 56.0, mode="same")
    shadow_env = np.clip(1.0 - (t - 15.5) / 1.2, 0.0, 1.0) * hush
    shadow_drone = (0.052 * np.sin(2 * np.pi * 65.41 * t) + 0.028 * np.sin(2 * np.pi * 98.00 * t)) * shadow_env
    left += wind * 0.052 * hush + shadow_drone
    right += np.roll(wind, 940) * 0.052 * hush + shadow_drone

    # 2. Nervous heartbeat in Act 1 -> steady courageous heartbeat -> final hush heartbeat before ignition!
    for ht0, g0 in [(1.1, 0.18), (2.05, 0.19), (2.95, 0.20), (3.80, 0.21), (4.65, 0.21), (5.50, 0.20), (15.72, 0.26)]:
        for sub_o, f0, sg in [(0.0, 68.0, g0), (0.19, 54.0, g0 * 0.65)]:
            hlen = int(0.18 * SR)
            ht = np.arange(hlen) / SR
            hf = f0 * np.exp(-ht * 10.0) + 27.0
            hph = 2 * np.pi * np.cumsum(hf) / SR
            add_seg(ht0 + sub_o, np.sin(hph) * np.exp(-ht * 15.0), pan=0.0, gain=sg)

    # 3. Steady Courageous Footsteps + Low Frame Drum as Marrow walks straight toward the Shadow (t=7.0..13.4)
    for idx, ft in enumerate([7.2, 8.0, 8.8, 9.6, 10.4, 11.2, 12.0, 12.8]):
        dlen = int(0.32 * SR)
        ddt = np.arange(dlen) / SR
        fenv = 96.0 * np.exp(-ddt * 11.0) + 42.0
        ph = 2 * np.pi * np.cumsum(fenv) / SR
        drum = np.sin(ph) * np.exp(-ddt * 8.5) + rng.standard_normal(dlen) * np.exp(-ddt * 50.0) * 0.16
        add_seg(ft, drum, pan=(-0.18 if idx % 2 == 0 else 0.18), gain=0.18)

    # 4. GREAT BEACON IGNITION WHOOSH + WARM SUB-BOOM + GOLDEN CHIME CASCADE (t=16.05!)
    wlen = int(1.1 * SR)
    wdt = np.arange(wlen) / SR
    fire_whoosh = np.convolve(rng.standard_normal(wlen), np.ones(16) / 16.0, mode="same") * (np.sin(np.pi * wdt / 1.1) ** 1.1)
    add_seg(16.02, fire_whoosh, pan=0.08, gain=0.34)

    blen = int(1.4 * SR)
    bdt = np.arange(blen) / SR
    bf = 126.0 * np.exp(-bdt * 7.5) + 36.0
    add_seg(16.05, np.sin(2 * np.pi * np.cumsum(bf) / SR) * np.exp(-bdt * 2.8), pan=0.0, gain=0.40)

    for ci, cf in enumerate([523.25, 659.25, 783.99, 1046.50, 1318.51, 1567.98, 2093.00]):
        clen = int(2.4 * SR)
        cdt = np.arange(clen) / SR
        ch = (0.72 * np.sin(2 * np.pi * cf * cdt) + 0.24 * np.sin(2 * np.pi * cf * 2.0 * cdt) * np.exp(-cdt * 4.5)) * np.minimum(cdt / 0.025, 1.0) * np.exp(-cdt * 1.8)
        add_seg(16.08 + ci * 0.09, ch, pan=lerp(-0.42, 0.42, ci / 6.0), gain=0.105)

    # 5. Musical Journey: Solemn C-minor -> Rising Courage -> Radiant C-Major Dawn Anthem!
    notes = [
        # Act 1: Facing fear
        (0.8, 261.63, 2.2, 0.13), (2.0, 311.13, 2.0, 0.13), (3.2, 392.00, 2.4, 0.14),
        (4.6, 349.23, 2.2, 0.13), (5.8, 311.13, 2.0, 0.12),
        # Act 2: Walking toward the task
        (7.2, 261.63, 1.6, 0.14), (8.0, 329.63, 1.6, 0.15), (8.8, 392.00, 1.8, 0.16),
        (9.8, 440.00, 1.7, 0.16), (10.7, 493.88, 1.7, 0.17), (11.6, 523.25, 1.9, 0.18),
        (12.7, 587.33, 1.8, 0.18), (13.8, 659.25, 1.7, 0.18),
        # Act 3-4: Beacon lit! Radiant C-major soaring triumph!
        (16.05, 523.25, 3.6, 0.22), (16.05, 261.63, 4.2, 0.18), (16.6, 659.25, 3.2, 0.19),
        (17.2, 783.99, 3.4, 0.20), (18.0, 1046.50, 3.8, 0.21),
        (19.6, 880.00, 2.8, 0.17), (20.6, 783.99, 3.0, 0.18), (21.6, 659.25, 3.0, 0.17),
        (22.6, 783.99, 3.2, 0.18), (23.4, 1046.50, 3.2, 0.16),
    ]
    for nt, freq, dur, gn in notes:
        mlen = int(dur * SR)
        mt = np.arange(mlen) / SR
        env = np.minimum(mt / 0.014, 1.0) * np.exp(-mt * (1.6 if nt >= 16.0 else 2.0))
        sig = (
            0.58 * np.sin(2 * np.pi * freq * mt)
            + 0.26 * np.sin(2 * np.pi * freq * 2.0 * mt) * np.exp(-mt * 3.5)
            + 0.12 * np.sin(2 * np.pi * freq * 3.0 * mt) * np.exp(-mt * 7.0)
        ) * env
        add_seg(nt, sig, pan=0.25 * math.sin(nt * 1.0), gain=gn)

    # Radiant warm major string pad blooming right on Beacon ignition (t=16.05..25.5)!
    pad_env = np.clip((t - 16.02) / 0.75, 0.0, 1.0) * np.clip((DURATION - t) / 1.8, 0.0, 1.0)
    pad = (
        0.050 * np.sin(2 * np.pi * 130.81 * t)   # C3
        + 0.038 * np.sin(2 * np.pi * 196.00 * t) # G3
        + 0.030 * np.sin(2 * np.pi * 261.63 * t) # C4
        + 0.022 * np.sin(2 * np.pi * 329.63 * t) # E4
    ) * pad_env
    left += pad
    right += pad

    fade = np.clip(t / 0.70, 0.0, 1.0) * np.clip((DURATION - t) / 1.25, 0.0, 1.0)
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
# 60 fps Cinema Renderer — Where Your Fear Is
# ---------------------------------------------------------------------------
class WhereYourFearIsRenderer:
    def __init__(self):
        self.gy = 434.0
        self.arch_x = 242.0
        self.rng = np.random.default_rng(202612172)

        self.font_pill = ImageFont.truetype(FONT_SANS_BOLD, 30)
        self.font_title = ImageFont.truetype(FONT_SERIF_BOLD, 44)
        self.font_quote = ImageFont.truetype(FONT_SERIF_BOLD, 54)
        self.font_author = ImageFont.truetype(FONT_SERIF_ITALIC, 40)
        self.font_caption = ImageFont.truetype(FONT_SERIF_BOLD, 48)

        # Precompute dark & warm OLED sky gradients for silky lighting shift!
        y_arr = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
        self.sky_w = np.clip(1.0 - y_arr / 0.68, 0.0, 1.0) ** 1.5
        self.sky_dark_img = self._make_sky(SKY_DARK)
        self.sky_warm_img = self._make_sky(SKY_WARM)

        self.stars = [
            (
                float(self.rng.uniform(-30, 380)),
                float(self.rng.uniform(16, 278)),
                float(self.rng.uniform(0.65, 1.75)),
                float(self.rng.uniform(0, 6.28)),
                float(self.rng.uniform(1.0, 2.7)),
            )
            for _ in range(82)
        ]

        # Golden fireflies / spirit moths released when Shadow dissolves into light!
        self.moths = [
            (
                float(self.rng.uniform(-1.0, 1.0)),
                float(self.rng.uniform(-1.35, 0.25)),
                float(self.rng.uniform(26.0, 118.0)),
                float(self.rng.uniform(1.0, 2.5)),
                float(self.rng.uniform(0, 6.28)),
            )
            for _ in range(40)
        ]

        self._gd = None
        self._cam_x = 0.0
        self._cam_y = 0.0
        self._zoom = 1.0

    def _make_sky(self, top_rgb: Tuple[int, int, int]) -> Image.Image:
        rgb = np.zeros((H, W, 3), dtype=np.uint8)
        for c in range(3):
            rgb[:, :, c] = np.clip(top_rgb[c] * self.sky_w, 0, 255).astype(np.uint8)
        return Image.fromarray(rgb, mode="RGB").convert("RGBA")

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
        t, sim_t = st.t, st.sim_t

        base = Image.blend(self.sky_dark_img, self.sky_warm_img, st.beacon_lit)
        glow = Image.new("RGBA", (W // 4, H // 4), (0, 0, 0, 0))
        self._gd = ImageDraw.Draw(glow, "RGBA")
        overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay, "RGBA")

        # 1. Sky, Emerging Sage-Gold Aurora & Crescent Moon
        self._draw_sky(d, t, sim_t, st.beacon_lit)

        # 2. Ancient Forest Silhouettes, Ground & Small Safe Campfire on Left
        self._draw_forest_ground_and_campfire(d, t, sim_t, st.beacon_lit)

        # 3. Ancient Obsidian Shadow Archway & Great Stone Beacon Bowl!
        self._draw_archway_and_beacon(d, t, sim_t, st.fear_scale, st.beacon_lit)

        # 4. Looming Jungian Shadow Specter (shrinks as Marrow approaches -> dissolves into golden moths!)
        self._draw_shadow_specter_and_transformation(d, t, sim_t, st.fear_scale, st.beacon_lit)

        # 5. Silver Woodland Wolf arriving in Act 4 down the newly illuminated road!
        if st.wolf_pos[0] > -30.0:
            self._draw_wolf(d, sim_t, st.wolf_pos)

        # 6. MARROW — Brave Lantern-Bearing Knight + Real 10-Node Verlet Silk Cape!
        self._draw_marrow(d, st)

        # 7. Carl Jung Sage-Mint Highlighted Quote & Editorial Captions
        self._draw_typography(d, t)

        glow_soft = glow.filter(ImageFilter.GaussianBlur(radius=9.5)).resize((W, H), Image.Resampling.BILINEAR)
        out = Image.alpha_composite(Image.alpha_composite(base, glow_soft), overlay).convert("RGB")

        fade = clamp(min(t / 0.65, (DURATION - t) / 1.2), 0.0, 1.0)
        if fade < 0.995:
            out = Image.eval(out, lambda v: int(v * fade))
        return out

    # -----------------------------------------------------------------------
    # Sky, Emerging Sage-Gold Aurora & Crescent Moon
    # -----------------------------------------------------------------------
    def _draw_sky(self, d: ImageDraw.ImageDraw, t: float, sim_t: float, lit: float):
        g = 0.25
        # Cold violet sky mist shifts into radiant sage-mint & gold Aurora curtains when Beacon ignites!
        for ci in range(11):
            ax = 30.0 + ci * 28.0 + math.sin(sim_t * 0.44 + ci * 0.62) * 14.0
            ay = 146.0 + math.cos(sim_t * 0.36 + ci * 0.5) * 16.0
            col = lerp_rgb(SHADOW_VIOLET, SAGE_MINT if ci % 2 == 0 else GOLD_BRIGHT, lit)
            a = lerp(22.0, 44.0, lit) + 14.0 * math.sin(sim_t * 0.7 + ci * 0.9)
            self._gd.ellipse(((ax - 24) * SCALE * g, (ay - 52) * SCALE * g, (ax + 24) * SCALE * g, (ay + 52) * SCALE * g), fill=rgba(col, a))

        for sx, sy, sz, ph, sp in self.stars:
            vx = sx - self._cam_x * 0.18
            if -8 <= vx <= WORLD_W + 8:
                tw = 0.45 + 0.55 * math.sin(t * sp + ph)
                r = ps(sz * 0.6)
                d.ellipse((vx * SCALE - r, (sy - self._cam_y * 0.12) * SCALE - r, vx * SCALE + r, (sy - self._cam_y * 0.12) * SCALE + r), fill=rgba(MOON_COL, 55 + 188 * tw))

        mx_u, my_u = 258.0, 96.0
        self._gd.ellipse(((mx_u - 42) * SCALE * g, (my_u - 42) * SCALE * g, (mx_u + 42) * SCALE * g, (my_u + 42) * SCALE * g), fill=rgba(MOON_COL, 70))
        self._gd.ellipse(((mx_u - 20) * SCALE * g, (my_u - 20) * SCALE * g, (mx_u + 20) * SCALE * g, (my_u + 20) * SCALE * g), fill=rgba(MOON_COL, 108))
        mx, my, mr = mx_u * SCALE, my_u * SCALE, ps(15.0)
        pts = [(mx + math.cos(math.radians(52.0 + 256.0 * i / 24.0)) * mr, my + math.sin(math.radians(52.0 + 256.0 * i / 24.0)) * mr) for i in range(25)]
        pts.extend(quad_pts(pts[-1], (mx - mr * 0.42, my), pts[0], 16)[1:-1])
        d.polygon(pts, fill=rgba(MOON_COL, 248))

    # -----------------------------------------------------------------------
    # Forest Backdrop, Ground & Small Safe Comfort Campfire on Left
    # -----------------------------------------------------------------------
    def _draw_forest_ground_and_campfire(self, d: ImageDraw.ImageDraw, t: float, sim_t: float, lit: float):
        gy = self.gy
        sway = math.sin(sim_t * 0.9) * 2.0
        tree_col = lerp_rgb((52, 58, 86), (62, 118, 104), lit)
        for bx, bh in [(8, 148), (42, 118), (304, 134), (334, 152)]:
            tx, ty = bx + sway * 0.6, gy - bh
            d.line([(self._px(bx), self._py(gy + 4)), (self._px(tx), self._py(ty))], fill=rgba(tree_col, 175), width=max(1, int(self._ps(1.5))))
            for b in range(5):
                fr = 0.24 + b * 0.16
                rx, ry = lerp(bx, tx, fr), lerp(gy, ty, fr)
                sp = (1.0 - fr * 0.72) * 22.0
                d.line([(self._px(rx - sp), self._py(ry + 11)), (self._px(rx), self._py(ry)), (self._px(rx + sp), self._py(ry + 11))], fill=rgba(tree_col, 165), width=max(1, int(self._ps(1.1))))

        # Ground glow shifts from cold shadow indigo -> warm golden-sage illuminated trail!
        g_col = lerp_rgb((54, 52, 86), (86, 132, 112), lit)
        self._glow_oval(160.0, gy + 10.0, 170.0, 32.0, g_col, 72)
        d.line(quad_pts((self._px(-40), self._py(gy + 3)), (self._px(160), self._py(gy - 4)), (self._px(380), self._py(gy + 3)), 24), fill=rgba(lerp_rgb(STONE_COL, GOLD_BRIGHT, lit * 0.75), 215), width=max(1, int(self._ps(1.6))))

        # Small safe comfort campfire on far left (x=36) — representing the familiar zone Marrow leaves behind!
        fx, fy = 36.0, gy + 2.0
        fl = 0.88 + 0.12 * math.sin(sim_t * 6.5)
        self._glow_oval(fx, fy - 7.0, 22.0 * fl, 18.0 * fl, EMBER_OUTER, 88 * fl)
        d.line([(self._px(fx - 9), self._py(fy + 2)), (self._px(fx + 9), self._py(fy - 2))], fill=(120, 86, 64, 235), width=max(1, int(self._ps(2.4))))
        d.line([(self._px(fx - 8), self._py(fy - 2)), (self._px(fx + 9), self._py(fy + 2))], fill=(102, 72, 52, 235), width=max(1, int(self._ps(2.4))))
        for wu, hu, col in [(7.0, 16.0, EMBER_OUTER), (4.5, 11.5, GOLD_BRIGHT), (2.2, 7.0, (255, 252, 234))]:
            fh = hu * fl
            pl = quad_pts((self._px(fx - wu), self._py(fy)), (self._px(fx - wu * 0.5), self._py(fy - fh * 0.5)), (self._px(fx), self._py(fy - fh)), 8)
            pr = quad_pts((self._px(fx), self._py(fy - fh)), (self._px(fx + wu * 0.5), self._py(fy - fh * 0.5)), (self._px(fx + wu), self._py(fy)), 8)
            d.polygon(pl + pr, fill=rgba(col, 225))

    # -----------------------------------------------------------------------
    # Ancient Obsidian Archway & Dormant -> Radiant Great Stone Beacon!
    # -----------------------------------------------------------------------
    def _draw_archway_and_beacon(self, d: ImageDraw.ImageDraw, t: float, sim_t: float, fear_s: float, lit: float):
        gy = self.gy
        ax = self.arch_x
        arch_w = 34.0
        arch_h = 128.0

        # Interior portal glow: dark cold violet abyss -> radiant golden-emerald starlit doorway!
        if fear_s > 0.05:
            self._glow_oval(ax, gy - 62.0, 48.0 * (0.6 + 0.4 * fear_s), 68.0 * (0.6 + 0.4 * fear_s), SHADOW_VIOLET, 95 * fear_s)
        if lit > 0.02:
            self._glow_oval(ax, gy - 62.0, 86.0 * lit, 88.0 * lit, GOLD_BRIGHT, 145 * lit)
            self._glow_oval(ax, gy - 64.0, 52.0 * lit, 66.0 * lit, SAGE_MINT, 110 * lit)

        # Gothic Stone Archway silhouette + glowing runes that ignite gold!
        rim_col = lerp_rgb(STONE_COL, RUNE_GOLD, lit)
        outer_l = quad_pts((self._px(ax - arch_w - 9), self._py(gy + 4)), (self._px(ax - arch_w - 8), self._py(gy - arch_h * 0.75)), (self._px(ax), self._py(gy - arch_h - 10)), 14)
        outer_r = quad_pts((self._px(ax), self._py(gy - arch_h - 10)), (self._px(ax + arch_w + 8), self._py(gy - arch_h * 0.75)), (self._px(ax + arch_w + 9), self._py(gy + 4)), 14)
        inner_l = quad_pts((self._px(ax - arch_w + 2), self._py(gy + 4)), (self._px(ax - arch_w + 2), self._py(gy - arch_h * 0.68)), (self._px(ax), self._py(gy - arch_h + 6)), 14)
        inner_r = quad_pts((self._px(ax), self._py(gy - arch_h + 6)), (self._px(ax + arch_w - 2), self._py(gy - arch_h * 0.68)), (self._px(ax + arch_w - 2), self._py(gy + 4)), 14)

        # Dark portal interior or luminous warm dawn doorway!
        portal_fill = (8, 6, 18, 220) if lit < 0.1 else (int(lerp(8, 36, lit)), int(lerp(6, 48, lit)), int(lerp(18, 42, lit)), int(lerp(220, 140, lit)))
        d.polygon(inner_l + inner_r, fill=portal_fill)

        # Stone pillar arches
        d.polygon(outer_l + list(reversed(inner_l)), fill=(10, 10, 16, 248))
        d.polygon(outer_r + list(reversed(inner_r)), fill=(10, 10, 16, 248))
        d.line(outer_l + outer_r, fill=rgba(rim_col, 232), width=max(1, int(self._ps(1.8))))
        d.line(inner_l + inner_r, fill=rgba(rim_col, 245), width=max(1, int(self._ps(1.65))))

        # Carved vertical rune accents lighting up golden along the arch pillars!
        if lit > 0.08:
            for side in (-1, 1):
                for ri in range(4):
                    rx = ax + side * (arch_w + 3.5)
                    ry = gy - 20.0 - ri * 20.0
                    self._glow_oval(rx, ry, 5.5, 5.5, RUNE_GOLD, 120 * lit)
                    d.line([(self._px(rx), self._py(ry - 3.5)), (self._px(rx), self._py(ry + 3.5))], fill=rgba(GOLD_BRIGHT, 240 * lit), width=max(1, int(self._ps(1.3))))

        # Great Stone Beacon Bowl standing right at the archway threshold (x=236)!
        bx, by = ax - 6.0, gy
        ped = [(self._px(bx - 8), self._py(by + 2)), (self._px(bx - 5), self._py(by - 26)), (self._px(bx + 5), self._py(by - 26)), (self._px(bx + 8), self._py(by + 2))]
        d.polygon(ped, fill=(10, 10, 16, 248))
        d.line(ped + [ped[0]], fill=rgba(rim_col, 235), width=max(1, int(self._ps(1.5))))
        bowl = [(self._px(bx - 12), self._py(by - 32)), (self._px(bx + 12), self._py(by - 32)), (self._px(bx + 7), self._py(by - 25)), (self._px(bx - 7), self._py(by - 25))]
        d.polygon(bowl, fill=(12, 11, 16, 248))
        d.line(bowl + [bowl[0]], fill=rgba(rim_col, 245), width=max(1, int(self._ps(1.55))))

        # Great Golden Beacon Flame roaring smoothly to life when Marrow ignites it at t=16.05!
        if lit > 0.02:
            fl = 0.88 + 0.12 * math.sin(sim_t * 6.8)
            self._glow_oval(bx, by - 46.0, 38.0 * lit * fl, 36.0 * lit * fl, EMBER_OUTER, 125 * lit)
            self._glow_oval(bx, by - 44.0, 22.0 * lit * fl, 24.0 * lit * fl, GOLD_BRIGHT, 165 * lit)
            for idx, (wu, hu, col, ph) in enumerate([(11.5, 34.0, EMBER_OUTER, 0.0), (7.8, 26.0, GOLD_BRIGHT, 1.5), (4.2, 16.5, (255, 254, 236), 3.0)]):
                sw = math.sin(sim_t * (4.4 + idx) + ph) * 2.5
                fh = hu * lit * fl
                pl = quad_pts((self._px(bx - wu * lit), self._py(by - 32)), (self._px(bx - wu * 0.6 * lit), self._py(by - 32 - fh * 0.55)), (self._px(bx + sw), self._py(by - 32 - fh)), 10)
                pr = quad_pts((self._px(bx + sw), self._py(by - 32 - fh)), (self._px(bx + wu * 0.6 * lit), self._py(by - 32 - fh * 0.55)), (self._px(bx + wu * lit), self._py(by - 32)), 10)
                d.polygon(pl + pr, fill=rgba(col, 215 if idx == 0 else (238 if idx == 1 else 255)))

    # -----------------------------------------------------------------------
    # Looming Jungian Shadow Specter -> Shrinks -> Dissolves into Golden Moths!
    # -----------------------------------------------------------------------
    def _draw_shadow_specter_and_transformation(self, d: ImageDraw.ImageDraw, t: float, sim_t: float, fear_s: float, lit: float):
        gy = self.gy
        sx = self.arch_x + 2.0

        # Active Looming Shadow Specter (towering horned shadow cloak at fear_s=1.0 -> shrinks & calms as Marrow walks closer!)
        if fear_s > 0.03:
            h_sh = 108.0 * fear_s
            w_sh = 30.0 * (0.45 + 0.55 * fear_s)
            base_y = gy - 28.0
            hy = base_y - h_sh * 0.72 + math.sin(sim_t * 2.2) * 3.0 * fear_s
            hr = 11.5 * (0.5 + 0.5 * fear_s)
            # 5 billowing dark calligraphic shadow-cloak ribbons cascading down from its shoulders!
            for si in range(5):
                f = (si - 2.0) / 2.0
                sw = math.sin(sim_t * 3.2 + si * 0.9) * 8.0 * fear_s
                r_pts = quad_pts(
                    (self._px(sx + f * w_sh * 0.35), self._py(hy + hr * 0.8)),
                    (self._px(sx + f * w_sh * 0.65 + sw * 0.5 - 6.0 * fear_s), self._py(lerp(hy + hr, base_y, 0.55))),
                    (self._px(sx + f * w_sh * 0.8 + sw - 12.0 * fear_s), self._py(base_y - abs(f) * 8.0 * fear_s)),
                    10,
                )
                draw_brush_ribbon(d, r_pts, [self._ps(lerp(6.5 * fear_s, 0.6, i / 10.0)) for i in range(11)], (14, 8, 28, int(218 * fear_s)), rgba(SHADOW_VIOLET, 195 * fear_s))
            # Sweeping menacing reaching tendrils extending slightly out from archway
            for ti in range(3):
                tw = math.sin(sim_t * (2.6 + ti * 0.5) + ti) * 8.0 * fear_s
                reach = (24.0 + ti * 11.0) * fear_s
                t_pts = quad_pts((self._px(sx - 6.0 * fear_s), self._py(hy + (6.0 + ti * 10.0) * fear_s)), (self._px(sx - reach * 0.55), self._py(hy + (2.0 + ti * 8.0) * fear_s + tw)), (self._px(sx - reach), self._py(hy - (6.0 - ti * 6.0) * fear_s + tw * 1.3)), 10)
                draw_brush_ribbon(d, t_pts, [self._ps(lerp(4.0 * fear_s, 0.3, i / 10.0)) for i in range(11)], (16, 9, 30, int(205 * fear_s)), rgba(SHADOW_VIOLET, 210 * fear_s))
            # Looming hooded Shadow Head + Twin Sweeping Shadow Horns + Piercing Violet Eyes!
            d.ellipse((self._px(sx - hr), self._py(hy - hr * 1.05), self._px(sx + hr), self._py(hy + hr)), fill=(8, 5, 18, int(242 * fear_s)), outline=rgba(SHADOW_VIOLET, 232 * fear_s), width=max(1, int(self._ps(1.6))))
            for side in (-1.0, 1.0):
                h_pts = quad_pts((self._px(sx + side * hr * 0.65), self._py(hy - hr * 0.6)), (self._px(sx + side * hr * 1.8), self._py(hy - hr * 1.45)), (self._px(sx + side * hr * 1.1), self._py(hy - hr * 2.35)), 8)
                draw_brush_ribbon(d, h_pts, [self._ps(lerp(3.2 * fear_s, 0.4, i / 8.0)) for i in range(9)], rgba(SHADOW_VIOLET, 235 * fear_s))
            for ex in (-hr * 0.42, hr * 0.08):
                self._glow_oval(sx + ex, hy, 6.5 * fear_s, 4.5 * fear_s, SHADOW_EYE, 180 * fear_s)
                d.ellipse((self._px(sx + ex - 2.3 * fear_s), self._py(hy - 1.5 * fear_s), self._px(sx + ex + 2.3 * fear_s), self._py(hy + 1.5 * fear_s)), fill=rgba(SHADOW_EYE, 252 * fear_s))

        # Expanding Golden Transformation Ring + Soaring Golden Fireflies/Moths after Beacon Ignition (t >= 16.02)!
        if t >= 16.02:
            dt = t - 16.02
            bx, by = self.arch_x - 6.0, gy - 40.0
            if dt < 1.35:
                ru = dt / 1.35
                rr = 10.0 + ru * 145.0
                self._glow_oval(bx, by, rr * 0.55, rr * 0.55, GOLD_BRIGHT, 145 * (1.0 - ru))
                d.ellipse((self._px(bx - rr), self._py(by - rr), self._px(bx + rr), self._py(by + rr)), outline=rgba(GOLD_BRIGHT, 220 * (1.0 - ru)), width=max(1, int(self._ps(2.2 * (1.0 - ru) + 0.8))))
            u = clamp(dt / 8.5, 0.0, 1.0)
            for dx, dy, spd, sz, ph in self.moths:
                mx = bx + dx * spd * (u ** 0.72) + math.sin(t * 2.4 + ph) * 14.0 * u
                my = by + dy * spd * (u ** 0.72) - u * 92.0
                fa = clamp(1.0 - max(0.0, (dt - 6.5) / 3.5), 0.0, 1.0) * (0.55 + 0.45 * math.sin(t * 3.5 + ph))
                col = GOLD_BRIGHT if int(ph * 10) % 3 != 0 else SAGE_MINT
                self._glow_oval(mx, my, 7.2 * fa, 7.2 * fa, col, 130 * fa)
                r = self._ps(sz * 0.85 * fa)
                d.ellipse((self._px(mx) - r, self._py(my) - r, self._px(mx) + r, self._py(my) + r), fill=rgba((255, 255, 255), 245 * fa))

    # -----------------------------------------------------------------------
    # Silver Woodland Wolf Arriving Down the Illuminated Path in Act 4!
    # -----------------------------------------------------------------------
    def _draw_wolf(self, d: ImageDraw.ImageDraw, sim_t: float, wp_t):
        wx, wy, wa, wp, sit = wp_t
        fur = (206, 226, 246, 245)
        far = (118, 142, 170, 218)
        sh_x, sh_y = wx + 7.0, wy - 13.5 - sit * 2.5
        hp_x, hp_y = wx - 8.5, wy - 12.0 + sit * 7.0
        for ax, ay, ph_o, is_f, is_near in [
            (hp_x - 1.0, hp_y + 2.0, math.pi, False, False),
            (sh_x - 1.0, sh_y + 2.2, 0.0, True, False),
            (hp_x + 1.0, hp_y + 2.0, 0.0, False, True),
            (sh_x + 1.0, sh_y + 2.2, math.pi, True, True),
        ]:
            sw = math.sin(wp + ph_o) * wa
            lift = max(0.0, -math.cos(wp + ph_o)) * wa * 4.5
            px_ft = ax + sw * 7.2 + (3.0 if (sit > 0.3 and not is_f) else 0.0)
            py_ft = wy - lift
            kx = (ax + px_ft) * 0.5 + (2.0 if not is_f else -1.4)
            ky = (ay + py_ft) * 0.5
            d.line([(self._px(ax), self._py(ay)), (self._px(kx), self._py(ky)), (self._px(px_ft), self._py(py_ft))], fill=fur if is_near else far, width=max(1, int(self._ps(1.45))))
        wag = math.sin(sim_t * 7.2) * 4.2
        t_pts = quad_pts((self._px(hp_x - 3.0), self._py(hp_y)), (self._px(hp_x - 12.0), self._py(hp_y - 3.5 + wag * 0.5)), (self._px(hp_x - 18.0), self._py(hp_y - 9.0 + wag)), 8)
        draw_brush_ribbon(d, t_pts, [self._ps(lerp(3.2, 0.8, i / 8.0)) for i in range(9)], fur)
        bt = quad_pts((self._px(sh_x + 4.5), self._py(sh_y - 3.2)), (self._px(wx), self._py(lerp(sh_y, hp_y, 0.5) - 5.0)), (self._px(hp_x - 3.8), self._py(hp_y - 2.0)), 10)
        bb = quad_pts((self._px(hp_x - 3.0), self._py(hp_y + 4.0)), (self._px(wx + 1.5), self._py(lerp(sh_y, hp_y, 0.5) + 4.4)), (self._px(sh_x + 3.8), self._py(sh_y + 5.0)), 10)
        d.polygon(bt + bb, fill=(6, 9, 14, 246))
        d.line(bt + bb + [bt[0]], fill=fur, width=max(1, int(self._ps(1.45))))
        hx, hy = sh_x + 7.5, sh_y - 6.2
        hd = [(self._px(hx - 4.0), self._py(hy + 3.8)), (self._px(hx - 4.4), self._py(hy - 3.8)), (self._px(hx + 2.0), self._py(hy - 4.2)), (self._px(hx + 8.5), self._py(hy - 0.4)), (self._px(hx + 4.8), self._py(hy + 3.4))]
        d.polygon(hd, fill=(6, 9, 14, 248))
        d.line(hd + [hd[0]], fill=fur, width=max(1, int(self._ps(1.4))))
        d.polygon([(self._px(hx - 2.4), self._py(hy - 3.8)), (self._px(hx - 4.0), self._py(hy - 9.4)), (self._px(hx + 0.6), self._py(hy - 4.2))], fill=(6, 9, 14, 245), outline=fur)
        d.line(quad_pts((self._px(hx + 0.8), self._py(hy - 0.8)), (self._px(hx + 2.4), self._py(hy - 2.3)), (self._px(hx + 4.0), self._py(hy - 0.8)), 8), fill=rgba(GOLD_BRIGHT, 255), width=max(1, int(self._ps(1.4))))

    # -----------------------------------------------------------------------
    # MARROW — Brave Lantern-Bearing Knight + Real 10-Node Verlet Silk Cape!
    # -----------------------------------------------------------------------
    def _draw_marrow(self, d: ImageDraw.ImageDraw, st: FrameSim):
        m = st.marrow
        edge_col = (206, 224, 244, 248)
        dim_edge = (118, 140, 166, 222)
        trim_col = (238, 202, 140, 244)
        eye_col = (255, 228, 136, 255)

        hip_x, hip_y = m.wx, m.wy - 23.0 + m.crouch
        sh_x, sh_y = hip_x + 2.0 + m.lean, hip_y - 20.0 + m.crouch * 0.25

        # 1. Real 10-Node Verlet Silk Cape (3 tapered brush ribbons)
        for strand, fill_c, w_max in zip(st.cape_strands, [rgba(SCARF_HI, 238), rgba(SCARF_RED, 230), rgba(GOLD_BRIGHT, 210)], [4.1, 3.5, 2.7]):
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

        # 3. Far Arm raising Warm Golden Trail Lantern (shines brightly into the shadow!)
        l_el = fk((sh_x + 2.0, sh_y + 2.0), m.l_arm, 9.8)
        l_hn = fk(l_el, m.l_fore, 9.6)
        self._draw_limb(d, (sh_x + 2.0, sh_y + 2.0), l_el, 2.0, 1.7, dim_edge, dim_edge)
        self._draw_limb(d, l_el, l_hn, 1.7, 2.0, edge_col, dim_edge)

        lan_sw = math.sin(st.sim_t * 3.5) * 1.4
        lx, ly = l_hn[0] + 1.5 + lan_sw, l_hn[1] + 6.5
        d.line([(self._px(l_hn[0]), self._py(l_hn[1])), (self._px(lx), self._py(ly - 4.0))], fill=trim_col, width=max(1, int(self._ps(1.0))))
        boost = 1.0 + 0.55 * m.resolve_u
        self._glow_oval(lx, ly, 32.0 * boost, 32.0 * boost, EMBER_OUTER, 92 * boost)
        self._glow_oval(lx, ly, 16.0 * boost, 16.0 * boost, GOLD_BRIGHT, 160)
        d.rounded_rectangle((self._px(lx - 3.5), self._py(ly - 4.4), self._px(lx + 3.5), self._py(ly + 4.4)), radius=max(1, int(self._ps(1.4))), fill=(12, 10, 10, 244), outline=rgba(GOLD_BRIGHT, 248), width=max(1, int(self._ps(1.35))))
        d.ellipse((self._px(lx - 1.6), self._py(ly - 1.6), self._px(lx + 1.6), self._py(ly + 1.6)), fill=(255, 254, 236, 255))

        # 4. Cuirass Torso + Pulsing Heartbeat Core
        torso = [(self._px(sh_x - 5.5), self._py(sh_y + 1.0)), (self._px(sh_x + 6.5), self._py(sh_y + 1.5)), (self._px(hip_x + 5.0), self._py(hip_y)), (self._px(hip_x - 4.8), self._py(hip_y))]
        d.polygon(torso, fill=(6, 8, 12, 246))
        d.line(torso + [torso[0]], fill=edge_col, width=max(1, int(self._ps(1.55))))
        hx_c, hy_c = lerp(hip_x, sh_x, 0.58) + 2.0, lerp(hip_y, sh_y, 0.58)
        self._glow_oval(hx_c, hy_c, 10.0 * m.heart_pulse, 10.0 * m.heart_pulse, GOLD_BRIGHT, 132 * min(1.3, m.heart_pulse))
        for ri in range(3):
            ry = sh_y + 5.0 + ri * 3.6
            rx = lerp(sh_x, hip_x, 0.25 + ri * 0.22) + 1.8
            d.line([(self._px(rx - 3.6), self._py(ry)), (self._px(rx + 3.6), self._py(ry))], fill=(240, 232, 216, 230), width=max(1, int(self._ps(1.25))))
        d.ellipse((self._px(hx_c - 1.9), self._py(hy_c - 1.9), self._px(hx_c + 1.9), self._py(hy_c + 1.9)), fill=rgba(GOLD_BRIGHT, 252))

        # 5. Near Arm & Fluted Pauldron
        r_el = fk((sh_x - 3.0, sh_y + 2.0), m.r_arm, 10.0)
        r_hn = fk(r_el, m.r_fore, 9.6)
        self._draw_limb(d, (sh_x - 3.0, sh_y + 2.0), r_el, 2.2, 1.85, edge_col, dim_edge)
        self._draw_limb(d, r_el, r_hn, 1.85, 2.1, edge_col, dim_edge)
        d.rounded_rectangle((self._px(sh_x - 7.5), self._py(sh_y - 2.0), self._px(sh_x + 2.5), self._py(sh_y + 5.8)), radius=max(1, int(self._ps(3.6))), fill=(6, 8, 12, 248), outline=edge_col, width=max(1, int(self._ps(1.5))))

        # 6. 3/4 Dark Souls Fluted Helmet + Expressive Soul-Ember Eyes
        hx, hy = sh_x + 1.8, sh_y - 10.2
        rad = math.radians(m.head_pitch)
        cs, sn = math.cos(rad), math.sin(rad)

        def rt(lx0, ly0):
            dx, dy = lx0, ly0 - 8.0
            return (self._px(hx + dx * cs - dy * sn), self._py(hy + 8.0 + dx * sn + dy * cs))

        helm = [rt(-5.4, 7.4), rt(-8.2, 1.0), rt(-7.0, -5.5), rt(-1.0, -9.8), rt(6.4, -5.8), rt(9.8, -0.8), rt(6.4, 6.2), rt(-0.2, 8.6)]
        d.polygon(helm, fill=(6, 8, 12, 250))
        d.line(helm + [helm[0]], fill=edge_col, width=max(1, int(self._ps(1.55))))
        visor_rim = lerp_rgb(SHADOW_EYE, GOLD_BRIGHT, 1.0 - st.fear_scale * 0.65)
        d.line([helm[4], helm[5], helm[6]], fill=rgba(visor_rim, 235), width=max(1, int(self._ps(1.7))))
        d.line([rt(-0.8, -0.9), rt(8.6, -0.9)], fill=trim_col, width=max(1, int(self._ps(1.1))))
        for ex, erx in [(2.2, 1.85), (6.0, 1.25)]:
            self._glow_oval(hx + ex, hy - 0.8, 4.5, 4.5, GOLD_BRIGHT, 150)
            if m.happy_u > 0.5:
                d.line(quad_pts(rt(ex - erx, -0.3), rt(ex, -2.3), rt(ex + erx, -0.3), 8), fill=eye_col, width=max(1, int(self._ps(1.65))))
            elif m.resolve_u > 0.45:
                d.polygon([rt(ex - erx, -1.7), rt(ex + erx, -0.9), rt(ex + erx * 0.4, 0.7), rt(ex - erx * 0.8, 0.3)], fill=eye_col)
            else:
                d.polygon([rt(ex - erx, -1.4), rt(ex, -2.1), rt(ex + erx, -1.2), rt(ex, 0.6)], fill=eye_col)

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
    # Carl Jung Quote Typography (Direct Homage to Sage-Mint Highlight!)
    # -----------------------------------------------------------------------
    def _draw_typography(self, d: ImageDraw.ImageDraw, t: float):
        badge = "PIXEL BONE  ·  60 FPS CINEMA"
        tb = d.textbbox((0, 0), badge, font=self.font_pill)
        d.text(((W - (tb[2] - tb[0])) / 2, 102), badge, font=self.font_pill, fill=(218, 232, 246, 185))

        title = "Where Your Fear Is"
        tt = d.textbbox((0, 0), title, font=self.font_title)
        d.text(((W - (tt[2] - tt[0])) / 2, 148), title, font=self.font_title, fill=rgba(GOLD_BRIGHT, 240))

        # Act 1-2 (0.9..12.2): Carl Jung's full quote with animated sage-mint highlight on "Where your fear is,"!
        if 0.9 <= t <= 12.2:
            a_all = smoothstep(min(clamp((t - 0.9) / 0.6, 0.0, 1.0), clamp((12.2 - t) / 0.65, 0.0, 1.0)))
            a_l2 = smoothstep(clamp((t - 5.2) / 0.75, 0.0, 1.0)) * a_all
            a_au = smoothstep(clamp((t - 6.6) / 0.75, 0.0, 1.0)) * a_all

            l1 = "Where your fear is,"
            l2 = "there your task is."
            au = "— Carl Jung"
            b1 = d.textbbox((0, 0), l1, font=self.font_quote)
            w1 = b1[2] - b1[0]
            x1, y1 = (W - w1) / 2, 560.0 + (1.0 - a_all) * 14.0

            # Animated sage-mint watercolor highlight bar sweeping behind "Where your fear is," (homage to screenshot!)
            hl_u = smootherstep(clamp((t - 1.5) / 1.25, 0.0, 1.0))
            if hl_u > 0.02:
                d.rounded_rectangle((x1 - 24, y1 + 8, x1 - 24 + (w1 + 48) * hl_u, y1 + 66), radius=14, fill=rgba(SAGE_MINT, 88 * a_all))
                d.line([(x1 - 14, y1 + 64), (x1 - 14 + (w1 + 28) * hl_u, y1 + 64)], fill=rgba(SAGE_MINT, 195 * a_all), width=3)

            d.text((x1 + 2, y1 + 3), l1, font=self.font_quote, fill=(0, 0, 0, int(215 * a_all)))
            d.text((x1, y1), l1, font=self.font_quote, fill=(252, 250, 242, int(252 * a_all)))

            if a_l2 > 0.02:
                b2 = d.textbbox((0, 0), l2, font=self.font_quote)
                x2, y2 = (W - (b2[2] - b2[0])) / 2, y1 + 84.0 + (1.0 - a_l2) * 10.0
                d.text((x2 + 2, y2 + 3), l2, font=self.font_quote, fill=(0, 0, 0, int(215 * a_l2)))
                d.text((x2, y2), l2, font=self.font_quote, fill=rgba(GOLD_BRIGHT, 250 * a_l2))

            if a_au > 0.02:
                ba = d.textbbox((0, 0), au, font=self.font_author)
                xa, ya = (W - (ba[2] - ba[0])) / 2, y1 + 166.0
                d.text((xa + 2, ya + 2), au, font=self.font_author, fill=(0, 0, 0, int(190 * a_au)))
                d.text((xa, ya), au, font=self.font_author, fill=(208, 224, 236, int(218 * a_au)))

        # Act 3 (13.0..19.2): Stepping into the shadow -> doorway!
        if 13.0 <= t <= 19.2:
            a = smoothstep(min(clamp((t - 13.0) / 0.55, 0.0, 1.0), clamp((19.2 - t) / 0.65, 0.0, 1.0)))
            l1, l2 = "Step into the shadow —", "and it becomes the doorway."
            y1 = 602.0 + (1.0 - a) * 14.0
            y2 = y1 + 70.0
            x1 = (W - d.textbbox((0, 0), l1, font=self.font_caption)[2]) / 2
            x2 = (W - d.textbbox((0, 0), l2, font=self.font_caption)[2]) / 2

            ul_u = smootherstep(clamp((t - 16.05) / 0.85, 0.0, 1.0))
            if ul_u > 0.02:
                pre = d.textbbox((0, 0), "and it becomes the ", font=self.font_caption)[2]
                w_d = d.textbbox((0, 0), "doorway", font=self.font_caption)[2]
                ux0, ux1, uy = x2 + pre - 4, x2 + pre + w_d * ul_u + 4, y2 + 56.0
                d.line(quad_pts((ux0, uy), ((ux0 + ux1) * 0.5, uy + 5.0), (ux1, uy - 2.0), 12), fill=rgba(GOLD_BRIGHT, 240 * a), width=5)

            for lx, ly, line in [(x1, y1, l1), (x2, y2, l2)]:
                d.text((lx + 2, ly + 3), line, font=self.font_caption, fill=(0, 0, 0, int(205 * a)))
                d.text((lx, ly), line, font=self.font_caption, fill=(252, 248, 240, int(250 * a)))

        # Act 4 (20.0..25.4): Radiant resolution
        if 20.0 <= t <= 25.4:
            a = smoothstep(min(clamp((t - 20.0) / 0.65, 0.0, 1.0), clamp((25.4 - t) / 0.8, 0.0, 1.0)))
            y0 = 604.0 + (1.0 - a) * 14.0
            for li, line in enumerate(["What scared you most", "was waiting for your light."]):
                b = d.textbbox((0, 0), line, font=self.font_caption)
                lx, ly = (W - (b[2] - b[0])) / 2, y0 + li * 68.0
                d.text((lx + 2, ly + 3), line, font=self.font_caption, fill=(0, 0, 0, int(205 * a)))
                d.text((lx, ly), line, font=self.font_caption, fill=rgba(GOLD_BRIGHT if li == 1 else (252, 248, 240), 250 * a))


# ---------------------------------------------------------------------------
# Parallel 2-Core 60 fps Encoder + Seamless Concat & Audio Mux
# ---------------------------------------------------------------------------
def _encode_chunk(args: Tuple[int, List[FrameSim], str]) -> str:
    chunk_id, chunk_frames, seg_path = args
    renderer = WhereYourFearIsRenderer()
    preview_map = {
        int(round(4.00 * FPS)): PREVIEW_DIR / "beat_01_shadow_gate.jpg",
        int(round(10.20 * FPS)): PREVIEW_DIR / "beat_02_walking_toward_fear.jpg",
        int(round(16.55 * FPS)): PREVIEW_DIR / "beat_03_beacon_ignited.jpg",
        int(round(22.80 * FPS)): PREVIEW_DIR / "beat_04_radiant_doorway.jpg",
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

    mp4_path = OUT_DIR / "Pixel Bone - Where Your Fear Is.mp4"
    wav_path = OUT_DIR / ".tmp_where_your_fear_is.wav"
    concat_txt = OUT_DIR / ".tmp_concat.txt"

    print(f"Pre-simulating {TOTAL_FRAMES} frames @ {FPS} fps (Verlet cape + Shadow Gate)...", flush=True)
    all_frames = simulate_timeline()

    print(f"Synthesizing stereo cinema audio -> {wav_path}", flush=True)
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
