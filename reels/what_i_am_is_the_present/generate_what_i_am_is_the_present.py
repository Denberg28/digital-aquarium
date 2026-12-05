#!/usr/bin/env python3
"""
Generate Pixel Bone — 5-Episode Nocturnal Anthology: "What I Am Is the Present"
Output: reels/what_i_am_is_the_present/What I Am Is the Present - Episode 01.mp4 .. Episode 05.mp4
Format: 1080x1920 (9:16), 30 FPS, H.264 (yuv420p) + 44.1 kHz stereo AAC

Creative Direction:
  - Inspired by:
    "I have found this to be true. I had made many mistakes in the past.
     I can hate myself for that reason. I discovered forgiveness and it freed me.
     I discovered forever wisdom and truth. I keep going until I leave this earth.
     And after this earth, I'll be in forever. What I am is the present."
  - Visual Art: Pure #000000 OLED Pixel Bone flowing calligraphic line art matching v0.1.0-rc.6
    (true 3/4 side-profile Dark Souls knight Marrow, proportional silhouette, broad-winged
    nocturnal owl, coiled-guard pierced sword, layered S-curved bonfire ribbons, and 5 distinct
    flowing line-art night worlds).
  - Audio (Zero Pop Music — Pure Living Night Soundscape):
    Warm crackling bonfire, distant echoing forest wolf howls, hollow woodland owl cooing,
    night wind through pines, subtle crickets, firewood toss burst, and mirror-lake shimmer.
"""

import concurrent.futures
import math
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

SERIES_DIR = Path(__file__).resolve().parent
REELS_ROOT = SERIES_DIR.parent
for p in (REELS_ROOT,):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import generate_reels as base
import generate_reels_vol2 as vol2

W, H, FPS, SR = base.W, base.H, base.FPS, base.SR
UNIT_SCALE = W / 320.0  # 3.375 px per world unit (320 x 568.89 world)
WORLD_W = 320.0
WORLD_H = H / UNIT_SCALE

OUT_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else SERIES_DIR
OUT_DIR.mkdir(parents=True, exist_ok=True)
PREVIEW_DIR = OUT_DIR / "previews"
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

# Exact "Finding You" / Pixel Pond clean modern typography
F_EP_BADGE = base.load_font(base.SANS_BOLD, 25)
F_HOOK = base.load_font(base.SANS_BOLD, 50)
F_SUB = base.load_font(base.SANS_REG, 34)
F_CTA = base.load_font(base.SANS_BOLD, 34)

EPISODE_TITLES = {
    1: "The Weight Behind Me",
    2: "The Fire of Forgiveness",
    3: "Forever Wisdom",
    4: "Until I Leave This Earth",
    5: "What I Am Is the Present",
}

EPISODE_THEMES = {
    1: {
        "name": "Ruined Watchtower",
        "sky_top": (12, 16, 26),
        "moon": (214, 224, 240),
        "tree_near": (26, 34, 46),
        "tree_far": (16, 22, 32),
        "tree_hi": (88, 108, 134),
        "ground_fill": (8, 11, 16),
        "ground_edge": (64, 82, 104),
        "grass": (68, 92, 98),
        "fire_outer": (228, 96, 36),
        "fire_inner": (255, 178, 76),
        "fire_core": (255, 242, 206),
        "firefly_a": (255, 214, 120),
        "firefly_b": (172, 212, 248),
        "scarf": (164, 62, 52),
        "scarf_hi": (230, 128, 86),
        "armor_edge": (188, 204, 220),
        "armor_trim": (214, 174, 106),
        "eye_glow": (255, 176, 86),
        "heart_glow": (255, 126, 62),
        "pill_edge": (152, 176, 204),
    },
    2: {
        "name": "Birch Lantern Grove",
        "sky_top": (10, 18, 28),
        "moon": (236, 232, 214),
        "tree_near": (32, 46, 56),
        "tree_far": (20, 30, 38),
        "tree_hi": (142, 176, 192),
        "ground_fill": (8, 13, 16),
        "ground_edge": (84, 122, 126),
        "grass": (86, 142, 118),
        "fire_outer": (244, 108, 38),
        "fire_inner": (255, 194, 84),
        "fire_core": (255, 248, 218),
        "firefly_a": (255, 224, 126),
        "firefly_b": (176, 238, 218),
        "scarf": (182, 74, 48),
        "scarf_hi": (248, 164, 92),
        "armor_edge": (206, 218, 230),
        "armor_trim": (236, 192, 112),
        "eye_glow": (255, 196, 98),
        "heart_glow": (255, 154, 72),
        "pill_edge": (214, 176, 116),
    },
    3: {
        "name": "Whispering Shrine Woods",
        "sky_top": (14, 16, 30),
        "moon": (244, 232, 204),
        "tree_near": (30, 32, 48),
        "tree_far": (18, 22, 34),
        "tree_hi": (126, 146, 178),
        "ground_fill": (9, 12, 18),
        "ground_edge": (92, 108, 132),
        "grass": (98, 132, 114),
        "fire_outer": (240, 104, 42),
        "fire_inner": (255, 196, 96),
        "fire_core": (255, 248, 222),
        "firefly_a": (255, 226, 136),
        "firefly_b": (196, 224, 255),
        "scarf": (152, 70, 68),
        "scarf_hi": (236, 172, 104),
        "armor_edge": (212, 224, 238),
        "armor_trim": (238, 198, 122),
        "eye_glow": (255, 206, 112),
        "heart_glow": (255, 162, 84),
        "pill_edge": (198, 174, 136),
    },
    4: {
        "name": "Starlit Ridge Overlook",
        "sky_top": (10, 18, 36),
        "moon": (232, 242, 255),
        "tree_near": (24, 38, 56),
        "tree_far": (15, 24, 38),
        "tree_hi": (118, 158, 204),
        "ground_fill": (7, 12, 20),
        "ground_edge": (82, 122, 162),
        "grass": (84, 138, 148),
        "fire_outer": (236, 112, 46),
        "fire_inner": (255, 202, 106),
        "fire_core": (255, 250, 228),
        "firefly_a": (255, 230, 148),
        "firefly_b": (176, 226, 255),
        "scarf": (74, 118, 168),
        "scarf_hi": (172, 218, 252),
        "armor_edge": (218, 232, 246),
        "armor_trim": (238, 206, 136),
        "eye_glow": (255, 214, 126),
        "heart_glow": (255, 176, 98),
        "pill_edge": (156, 198, 236),
    },
    5: {
        "name": "Misty Mirror Lake",
        "sky_top": (12, 22, 36),
        "moon": (252, 242, 214),
        "tree_near": (26, 40, 52),
        "tree_far": (16, 26, 36),
        "tree_hi": (136, 176, 198),
        "ground_fill": (7, 12, 17),
        "ground_edge": (98, 142, 158),
        "grass": (96, 156, 138),
        "fire_outer": (246, 118, 46),
        "fire_inner": (255, 208, 108),
        "fire_core": (255, 252, 234),
        "firefly_a": (255, 232, 146),
        "firefly_b": (196, 236, 255),
        "scarf": (186, 104, 58),
        "scarf_hi": (252, 208, 128),
        "armor_edge": (228, 238, 248),
        "armor_trim": (248, 214, 136),
        "eye_glow": (255, 222, 132),
        "heart_glow": (255, 188, 104),
        "pill_edge": (236, 206, 144),
    },
}


# ---------------------------------------------------------------------------
# Coordinate & Vector Bezier Helpers (zero clutter, crisp calligraphic curves)
# ---------------------------------------------------------------------------
def px(u: float) -> float:
    return u * UNIT_SCALE


def lerp(a: float, b: float, u: float) -> float:
    return a + (b - a) * u


def smoothstep(u: float) -> float:
    c = max(0.0, min(1.0, u))
    return c * c * (3.0 - 2.0 * c)


def dim_rgb(rgb, f: float):
    return (
        max(0, min(255, int(rgb[0] * f))),
        max(0, min(255, int(rgb[1] * f))),
        max(0, min(255, int(rgb[2] * f))),
    )


def rgba(rgb, a: int):
    return (rgb[0], rgb[1], rgb[2], max(0, min(255, int(a))))


def quad_pts(p0, p1, p2, steps=16):
    pts = []
    for i in range(steps + 1):
        u = i / steps
        om = 1.0 - u
        x = om * om * p0[0] + 2.0 * om * u * p1[0] + u * u * p2[0]
        y = om * om * p0[1] + 2.0 * om * u * p1[1] + u * u * p2[1]
        pts.append((px(x), px(y)))
    return pts


def cubic_pts(p0, p1, p2, p3, steps=20):
    pts = []
    for i in range(steps + 1):
        u = i / steps
        om = 1.0 - u
        x = (om ** 3) * p0[0] + 3 * (om ** 2) * u * p1[0] + 3 * om * (u ** 2) * p2[0] + (u ** 3) * p3[0]
        y = (om ** 3) * p0[1] + 3 * (om ** 2) * u * p1[1] + 3 * om * (u ** 2) * p2[1] + (u ** 3) * p3[1]
        pts.append((px(x), px(y)))
    return pts


def draw_curve(d, pts, color, width_u=1.4):
    w = max(1, int(round(px(width_u))))
    if len(pts) >= 2:
        d.line(pts, fill=color, width=w, joint="curve")
        r = w * 0.45
        for p in (pts[0], pts[-1]):
            d.ellipse((p[0] - r, p[1] - r, p[0] + r, p[1] + r), fill=color)


def draw_seg(d, x0, y0, x1, y1, color, width_u=1.4):
    w = max(1, int(round(px(width_u))))
    p0 = (px(x0), px(y0))
    p1 = (px(x1), px(y1))
    d.line([p0, p1], fill=color, width=w)
    r = w * 0.45
    d.ellipse((p0[0] - r, p0[1] - r, p0[0] + r, p0[1] + r), fill=color)
    d.ellipse((p1[0] - r, p1[1] - r, p1[0] + r, p1[1] + r), fill=color)


def rot_pt(x, y, cx, cy, deg):
    rad = math.radians(deg)
    ca, sa = math.cos(rad), math.sin(rad)
    dx, dy = x - cx, y - cy
    return (cx + dx * ca - dy * sa, cy + dx * sa + dy * ca)


def ground_surface_y(x_u: float, base_y: float, ep: int) -> float:
    nx = x_u / WORLD_W
    if ep == 4:
        return base_y - math.sin(nx * math.pi) * 14.0 + math.sin(nx * 2.2 * math.pi) * 2.5
    if ep == 5:
        return base_y - math.sin(nx * math.pi) * 7.5
    return base_y - math.sin(nx * math.pi) * 9.5 + math.cos(nx * 2.0 * math.pi) * 2.0


# ---------------------------------------------------------------------------
# Procedural Stereo Night Soundscape Synthesizer (Zero Music — Pure Living Night!)
# Bonfire crackle + echoing forest Wolf Howl + woodland Owl Cooing + wind + crickets
# ---------------------------------------------------------------------------
def synthesize_night_soundscape(wav_path: Path, dur_sec: float, ep: int, seed: int):
    rng = np.random.default_rng(seed)
    n = int(round(dur_sec * SR))
    t = np.arange(n, dtype=np.float64) / SR
    freqs = np.fft.rfftfreq(n, d=1.0 / SR)

    def shape_noise(f_lo: float, f_hi: float):
        wl = rng.standard_normal(n)
        wr = rng.standard_normal(n)
        hp = freqs / (freqs + max(f_lo, 1.0))
        lp = 1.0 / (1.0 + (freqs / max(f_hi, 10.0)) ** 2)
        flt = hp * lp
        sl = np.fft.irfft(np.fft.rfft(wl) * flt, n=n)
        sr = np.fft.irfft(np.fft.rfft(wr) * flt, n=n)
        sl /= max(np.std(sl), 1e-6)
        sr /= max(np.std(sr), 1e-6)
        return sl, sr

    # 1. Warm Bonfire Bed (low hearth warmth + mid flame flutter + organic wood pops & crackles!)
    fire_low_l, fire_low_r = shape_noise(42.0, 175.0)
    fire_mid_l, fire_mid_r = shape_noise(210.0, 920.0)
    wind_l, wind_r = shape_noise(150.0, 620.0)

    flame_mod = (
        0.78
        + 0.14 * np.sin(2.0 * math.pi * 0.42 * t + 0.5)
        + 0.08 * np.sin(2.0 * math.pi * 1.15 * t + 1.8)
    )
    wind_swell_l = 0.48 + 0.52 * (0.5 - 0.5 * np.cos(2.0 * math.pi * t / 9.2))
    wind_swell_r = 0.48 + 0.52 * (0.5 - 0.5 * np.cos(2.0 * math.pi * (t / 9.2 + 0.16)))

    fire_gain = 0.85 if ep == 1 else (1.08 if ep == 2 else 0.96)
    wind_gain = 0.085 if ep in (1, 4) else 0.055

    out_l = (
        fire_low_l * 0.19 * flame_mod * fire_gain
        + fire_mid_l * 0.068 * flame_mod * fire_gain
        + wind_l * wind_gain * wind_swell_l
    )
    out_r = (
        fire_low_r * 0.19 * flame_mod * fire_gain
        + fire_mid_r * 0.068 * flame_mod * fire_gain
        + wind_r * wind_gain * wind_swell_r
    )

    # Organic campfire crackles & resin pops
    def add_crackle(t_start: float, amp: float = 0.12, pan: float = 0.10):
        s0 = int(t_start * SR)
        clen = min(int(rng.uniform(0.008, 0.026) * SR), n - s0)
        if clen < 24 or s0 < 0:
            return
        tt = np.arange(clen, dtype=np.float64) / SR
        fc = rng.uniform(1550.0, 4400.0)
        decay = rng.uniform(120.0, 320.0)
        sig = (
            (np.sin(2.0 * math.pi * fc * tt) * 0.55 + rng.standard_normal(clen) * 0.45)
            * np.exp(-decay * tt)
            * amp
        )
        out_l[s0 : s0 + clen] += sig * (0.5 - 0.35 * pan)
        out_r[s0 : s0 + clen] += sig * (0.5 + 0.35 * pan)

    pop_t = 0.18
    while pop_t < dur_sec - 0.35:
        is_big = rng.random() < 0.24
        add_crackle(
            pop_t,
            amp=rng.uniform(0.11, 0.22) if is_big else rng.uniform(0.035, 0.085),
            pan=rng.uniform(-0.18, 0.38),
        )
        pop_t += rng.uniform(0.07, 0.28) if ep != 1 else rng.uniform(0.11, 0.34)

    # 2. Haunting Distant Forest Wolf Howl (organic pitch contour + throat air + valley stereo echoes!)
    def add_wolf_howl(t_start: float, dur_h: float = 3.2, base_hz: float = 340.0, peak_hz: float = 495.0,
                      amp: float = 0.135, pan: float = -0.58):
        s0 = int(t_start * SR)
        hlen = int(dur_h * SR)
        if s0 >= n or hlen < 100:
            return
        tt = np.arange(hlen, dtype=np.float64) / SR
        u = tt / dur_h

        # Natural wolf vocal pitch curve: scoop up -> mournful quivering plateau -> long aching fall
        fall_u = np.maximum(0.0, (u - 0.64) / 0.36)
        pitch = np.where(
            u < 0.20,
            base_hz + (peak_hz - base_hz) * np.sin((u / 0.20) * math.pi * 0.5),
            np.where(
                u < 0.64,
                peak_hz
                + np.sin(2.0 * math.pi * 4.8 * tt) * 5.5
                - (u - 0.20) * 32.0,
                (peak_hz - 14.0) * (1.0 - (fall_u ** 1.35) * 0.42),
            ),
        )
        phase = 2.0 * math.pi * np.cumsum(pitch) / SR

        # Smooth organic breath envelope
        env = np.sin(np.clip(u / 0.18, 0.0, 1.0) * math.pi * 0.5) * np.sin(
            np.clip((1.0 - u) / 0.28, 0.0, 1.0) * math.pi * 0.5
        )
        env = np.clip(env, 0.0, 1.0) ** 1.15

        # Warm distant vocal harmonics (darkened for valley distance!) + subtle breathy air
        raw_air = rng.standard_normal(hlen)
        af = np.fft.rfftfreq(hlen, d=1.0 / SR)
        air_flt = (af / (af + 420.0)) * (1.0 / (1.0 + (af / 1350.0) ** 2))
        breath = np.fft.irfft(np.fft.rfft(raw_air) * air_flt, n=hlen)
        breath /= max(np.std(breath), 1e-6)

        voice = (
            1.00 * np.sin(phase)
            + 0.32 * np.sin(2.0 * phase + 0.3)
            + 0.11 * np.sin(3.0 * phase + 0.8)
            + 0.08 * breath
        ) * env

        # Distance air absorption low-pass filter
        vf = np.fft.rfftfreq(hlen, d=1.0 / SR)
        dist_lp = 1.0 / (1.0 + (vf / 980.0) ** 2)
        voice = np.fft.irfft(np.fft.rfft(voice) * dist_lp, n=hlen)
        voice /= max(np.max(np.abs(voice)), 1e-6)
        voice *= amp

        # Direct howl + 3 atmospheric valley echoes (progressively wider & darker!)
        echoes = [
            (0.0, 1.0, pan),
            (0.42, 0.34, -pan * 0.55),
            (0.88, 0.16, pan * 0.72),
            (1.38, 0.07, -pan * 0.85),
        ]
        for delay_s, egain, epan in echoes:
            ds = s0 + int(delay_s * SR)
            end_s = min(n, ds + hlen)
            if ds >= n or end_s <= ds:
                continue
            seg = voice[: end_s - ds] * egain
            out_l[ds:end_s] += seg * (0.5 - 0.42 * epan)
            out_r[ds:end_s] += seg * (0.5 + 0.42 * epan)

    # 3. Woodland Owl Cooing / Hooting ("hoo ... hoo-hoo ... hooo" hollow wooden tone!)
    def add_owl_coo(t_start: float, base_hz: float = 345.0, amp: float = 0.125, pan: float = 0.46):
        # Classic serene owl call cadence: (offset_s, dur_s, freq_mul, gain_mul)
        notes = [
            (0.00, 0.36, 1.00, 0.92),
            (0.68, 0.17, 1.03, 0.78),
            (0.92, 0.17, 1.00, 0.84),
            (1.22, 0.64, 0.95, 1.00),
        ]
        for off_s, d_note, f_mul, g_mul in notes:
            s0 = int((t_start + off_s) * SR)
            nlen = int(d_note * SR)
            if s0 >= n or nlen < 40:
                continue
            tt = np.arange(nlen, dtype=np.float64) / SR
            u = tt / d_note
            # Soft downward hollow owl inflection
            f_inst = base_hz * f_mul * (1.0 + 0.025 * np.sin(u * math.pi) - 0.055 * (u ** 1.6))
            ph = 2.0 * math.pi * np.cumsum(f_inst) / SR
            env = np.sin(np.clip(u / 0.18, 0.0, 1.0) * math.pi * 0.5) * np.sin(
                np.clip((1.0 - u) / 0.32, 0.0, 1.0) * math.pi * 0.5
            )
            puff = rng.standard_normal(nlen) * np.exp(-26.0 * tt) * 0.07
            sig = (np.sin(ph) + 0.075 * np.sin(2.0 * ph) + puff) * env * amp * g_mul

            for delay_s, egain, epan in ((0.0, 1.0, pan), (0.34, 0.24, -pan * 0.6)):
                ds = s0 + int(delay_s * SR)
                end_s = min(n, ds + nlen)
                if ds >= n or end_s <= ds:
                    continue
                seg = sig[: end_s - ds] * egain
                out_l[ds:end_s] += seg * (0.5 - 0.40 * epan)
                out_r[ds:end_s] += seg * (0.5 + 0.40 * epan)

    # 4. Delicate Distant Night Crickets (very gentle natural midnight texture!)
    def add_crickets(density_gain: float = 0.014):
        c_l = np.zeros(n, dtype=np.float64)
        c_r = np.zeros(n, dtype=np.float64)
        for ch_freq, rate, phase_off, pan in (
            (4220.0, 2.35, 0.1, -0.68),
            (4480.0, 2.15, 1.4, 0.72),
        ):
            # 3 tiny pulse chirps per cycle
            cyc = (t * rate + phase_off) % 1.0
            gate = (
                np.exp(-0.5 * ((cyc - 0.12) / 0.018) ** 2)
                + np.exp(-0.5 * ((cyc - 0.20) / 0.018) ** 2)
                + np.exp(-0.5 * ((cyc - 0.28) / 0.018) ** 2)
            )
            slow_mod = 0.45 + 0.55 * np.sin(2.0 * math.pi * 0.11 * t + phase_off)
            sig = np.sin(2.0 * math.pi * ch_freq * t) * gate * slow_mod * density_gain
            c_l += sig * (0.5 - 0.42 * pan)
            c_r += sig * (0.5 + 0.42 * pan)
        return c_l, c_r

    cr_l, cr_r = add_crickets(0.011 if ep == 1 else 0.015)
    out_l += cr_l
    out_r += cr_r

    # 5. Episode-Specific Living Night Sound Events!
    if ep == 1:
        # Distant mournful wolf howl across the watchtower valley + soft answering owl
        add_wolf_howl(3.8, dur_h=3.4, base_hz=325.0, peak_hz=475.0, amp=0.145, pan=-0.62)
        add_owl_coo(10.6, base_hz=330.0, amp=0.105, pan=0.52)
    elif ep == 2:
        # Owl cooing in birch grove + firewood toss thud & bright ember flare at t=6.45s!
        add_owl_coo(2.4, base_hz=355.0, amp=0.12, pan=-0.48)
        add_owl_coo(11.8, base_hz=342.0, amp=0.11, pan=0.50)
        # Wood toss landing thump + bright spark cascade at t = 6.45s
        s0 = int(6.45 * SR)
        tlen = min(int(0.18 * SR), n - s0)
        if tlen > 40:
            tt = np.arange(tlen, dtype=np.float64) / SR
            thump = np.sin(2.0 * math.pi * (115.0 - 45.0 * tt / 0.18) * tt) * np.exp(-24.0 * tt) * 0.24
            out_l[s0 : s0 + tlen] += thump * 0.52
            out_r[s0 : s0 + tlen] += thump * 0.48
        for k in range(14):
            add_crackle(6.50 + k * 0.08 + rng.uniform(0.0, 0.05), amp=rng.uniform(0.12, 0.24), pan=rng.uniform(-0.1, 0.3))
    elif ep == 3:
        # Whispering Shrine Woods: two serene owl coos + gentle book page-turn rustle at t=7.8s
        add_owl_coo(3.2, base_hz=348.0, amp=0.125, pan=0.48)
        add_owl_coo(11.4, base_hz=336.0, amp=0.115, pan=-0.42)
        # Soft parchment page-turn flutter
        ps0 = int(7.6 * SR)
        plen = min(int(0.42 * SR), n - ps0)
        if plen > 40:
            pt = np.arange(plen, dtype=np.float64) / SR
            penv = np.sin((pt / 0.42) * math.pi) ** 1.4
            pf = np.fft.rfftfreq(plen, d=1.0 / SR)
            pflt = (pf / (pf + 900.0)) * (1.0 / (1.0 + (pf / 3200.0) ** 2))
            rustle = np.fft.irfft(np.fft.rfft(rng.standard_normal(plen)) * pflt, n=plen)
            rustle /= max(np.std(rustle), 1e-6)
            rustle *= penv * 0.055
            out_l[ps0 : ps0 + plen] += rustle * 0.62
            out_r[ps0 : ps0 + plen] += rustle * 0.38
    elif ep == 4:
        # Starlit Ridge Overlook: majestic echoing wolf howl + distant owl answer
        add_wolf_howl(4.4, dur_h=3.6, base_hz=348.0, peak_hz=510.0, amp=0.145, pan=0.58)
        add_owl_coo(11.2, base_hz=352.0, amp=0.115, pan=-0.52)
    else:
        # Ep 05 ("What I Am Is the Present"): Full peaceful night symphony by the mirror lake!
        # Soft calm lake shore wash + owl coo + gentle distant wolf howl + 4 delicate wooden harp-string plucks
        lake_l, lake_r = shape_noise(90.0, 480.0)
        lsw = 0.42 + 0.58 * (0.5 - 0.5 * np.cos(2.0 * math.pi * t / 11.0))
        out_l += lake_l * 0.055 * lsw
        out_r += lake_r * 0.055 * lsw
        add_owl_coo(2.6, base_hz=346.0, amp=0.12, pan=-0.46)
        add_wolf_howl(8.4, dur_h=3.5, base_hz=335.0, peak_hz=486.0, amp=0.125, pan=0.60)
        # 5 soft, sparse natural harp plucks matching Marrow's gentle harp strumming (D-minor / F-major pentatonic)
        for pt_s, hz in ((1.8, 293.66), (4.6, 349.23), (7.2, 440.00), (12.8, 523.25), (15.0, 440.00)):
            hs0 = int(pt_s * SR)
            hlen = min(int(2.4 * SR), n - hs0)
            if hlen > 100:
                ht = np.arange(hlen, dtype=np.float64) / SR
                henv = np.minimum(ht / 0.015, 1.0) * np.exp(-1.75 * ht)
                pluck = (np.sin(2.0 * math.pi * hz * ht) + 0.22 * np.sin(4.0 * math.pi * hz * ht)) * henv * 0.052
                out_l[hs0 : hs0 + hlen] += pluck * 0.58
                out_r[hs0 : hs0 + hlen] += pluck * 0.42

    # Smooth fade-in & fade-out
    fi = int(0.85 * SR)
    fo = int(1.35 * SR)
    out_l[:fi] *= np.linspace(0.0, 1.0, fi)
    out_r[:fi] *= np.linspace(0.0, 1.0, fi)
    out_l[-fo:] *= np.linspace(1.0, 0.0, fo)
    out_r[-fo:] *= np.linspace(1.0, 0.0, fo)

    out_l = np.tanh(out_l * 1.15) * 0.88
    out_r = np.tanh(out_r * 1.15) * 0.88
    interleaved = np.empty(n * 2, dtype=np.int16)
    interleaved[0::2] = np.clip(out_l * 32767.0, -32767, 32767).astype(np.int16)
    interleaved[1::2] = np.clip(out_r * 32767.0, -32767, 32767).astype(np.int16)

    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(interleaved.tobytes())


# ---------------------------------------------------------------------------
# Pure #000000 OLED Sky Backdrop Cache + Flowing Line-Art World Renderers
# ---------------------------------------------------------------------------
_SKY_CACHE = {}


def get_sky_base(ep: int) -> Image.Image:
    if ep in _SKY_CACHE:
        return _SKY_CACHE[ep].copy()
    th = EPISODE_THEMES[ep]
    arr = np.zeros((H, W, 3), dtype=np.uint8)
    top_h = int(H * 0.44)
    y = np.linspace(0.0, 1.0, top_h, dtype=np.float32)[:, None]
    grad = np.clip(1.0 - y, 0.0, 1.0) ** 1.35
    top_col = np.array(th["sky_top"], dtype=np.float32)
    arr[:top_h, :, :] = np.clip(grad[:, :, None] * top_col[None, None, :], 0, 255).astype(np.uint8)
    img = Image.fromarray(arr, mode="RGB")
    _SKY_CACHE[ep] = img
    return img.copy()


def draw_stars_and_crescent_moon(d, od, ep: int, t: float, th):
    rng = np.random.default_rng(700 + ep * 19)
    for _ in range(44):
        sx = rng.uniform(0.03, 0.97) * WORLD_W
        sy = rng.uniform(0.04, 0.48) * WORLD_H
        sr = rng.uniform(0.85, 2.0)
        ph = rng.uniform(0.0, 6.28)
        sp = rng.uniform(0.9, 2.3)
        tw = 0.40 + 0.60 * math.sin(t * sp + ph)
        a = int(55 + 185 * tw)
        r = px(sr * 0.56)
        cx, cy = px(sx), px(sy)
        od.ellipse((cx - r, cy - r, cx + r, cy + r), fill=rgba(th["moon"], a))

    # Seamless geometric vector crescent moon (high right sky!)
    mx_u = WORLD_W * 0.77
    my_u = WORLD_H * 0.145
    mr_u = 14.5 if ep in (4, 5) else 13.0
    mx, my, mr = px(mx_u), px(my_u), px(mr_u)

    vol2.draw_glow_orb(od, mx, my, mr * 3.1, th["moon"], alpha=0.14)
    vol2.draw_glow_orb(od, mx, my, mr * 1.75, th["moon"], alpha=0.22)

    # Pure vector crescent polygon (outer arc + inner curved bite — zero dark-circle artifact!)
    pts = []
    for i in range(28):
        ang = math.radians(50.0 + (260.0 * i / 27.0))
        pts.append((mx + math.cos(ang) * mr, my + math.sin(ang) * mr))
    # Inner bite curve back from 310 deg to 50 deg
    p_top = pts[-1]
    p_bot = pts[0]
    p_ctrl = (mx - mr * 0.44, my)
    for i in range(1, 18):
        u = i / 18.0
        om = 1.0 - u
        bx = om * om * p_top[0] + 2 * om * u * p_ctrl[0] + u * u * p_bot[0]
        by = om * om * p_top[1] + 2 * om * u * p_ctrl[1] + u * u * p_bot[1]
        pts.append((bx, by))
    od.polygon(pts, fill=rgba(th["moon"], 250))


def draw_pine_tree(d, x_u, base_y, height_u, half_w, sway_u, fill_col, hi_col=None):
    edge_col = hi_col if hi_col is not None else dim_rgb(fill_col, 1.65)
    draw_seg(d, x_u, base_y, x_u + sway_u * 0.2, base_y - height_u * 0.24, dim_rgb(edge_col, 0.55), 1.8)
    for tier in range(3):
        tf = tier / 3.0
        y_bot = base_y - height_u * (0.14 + tf * 0.26)
        y_top = y_bot - height_u * (0.42 - tf * 0.04)
        tw = half_w * (1.0 - tf * 0.24)
        sw = sway_u * (0.35 + tf * 0.35)
        left_c = quad_pts((x_u + sw, y_top), (x_u - tw * 0.42, lerp(y_top, y_bot, 0.58)), (x_u - tw, y_bot), 10)
        bot_c = quad_pts((x_u - tw, y_bot), (x_u, y_bot - 3.5), (x_u + tw, y_bot), 8)
        right_c = quad_pts((x_u + tw, y_bot), (x_u + tw * 0.42, lerp(y_top, y_bot, 0.58)), (x_u + sw, y_top), 10)
        poly = left_c + bot_c[1:] + right_c[1:]
        d.polygon(poly, fill=dim_rgb(fill_col, 0.48))
        draw_curve(d, left_c, dim_rgb(edge_col, 0.72 if hi_col else 0.45), 1.3 if hi_col else 1.0)
        draw_curve(d, right_c, dim_rgb(edge_col, 0.72 if hi_col else 0.45), 1.3 if hi_col else 1.0)
        draw_curve(d, bot_c, dim_rgb(edge_col, 0.62 if hi_col else 0.38), 1.1 if hi_col else 0.9)


def draw_forest_and_landmark(d, ep: int, t: float, ground_base_y: float, th):
    w = WORLD_W
    gy = ground_base_y
    sway = math.sin(t * 0.85) * 2.2 + 0.9

    if ep == 1:
        # RUINED WATCHTOWER CLEARING (weathered stone tower on right + dark sentinel pines on left!)
        draw_pine_tree(d, w * 0.05, gy + 6, 146, 34, sway * 0.75, th["tree_far"], None)
        draw_pine_tree(d, w * 0.14, gy + 6, 118, 29, sway, th["tree_near"], th["tree_hi"])
        draw_pine_tree(d, w * 0.22, gy + 6, 86, 22, sway * 0.85, th["tree_far"], None)
        rx = w * 0.85
        # Open-void crumbling watchtower in flowing line art
        tower_poly = [
            (px(rx - 20), px(gy + 6)),
            (px(rx - 19), px(gy - 118)),
            (px(rx - 4), px(gy - 118)),
            (px(rx + 6), px(gy - 104)),
            (px(rx + 18), px(gy - 88)),
            (px(rx + 20), px(gy + 6)),
        ]
        d.polygon(tower_poly, fill=(9, 13, 19))
        draw_curve(d, tower_poly, th["tree_hi"], 1.55)
        # Arched Gothic window slit
        d.rounded_rectangle((px(rx - 6), px(gy - 82), px(rx + 5), px(gy - 54)), radius=px(5), fill=(2, 3, 5), outline=dim_rgb(th["tree_hi"], 0.72), width=max(1, int(px(1.1))))
        # Subtle cracked masonry dashes
        for my, mx0, mx1 in ((gy - 34, rx - 15, rx - 5), (gy - 46, rx + 4, rx + 14), (gy - 98, rx - 14, rx - 3)):
            draw_seg(d, mx0, my, mx1, my, dim_rgb(th["tree_hi"], 0.55), 0.95)

    elif ep == 2:
        # BIRCH LANTERN GROVE (our upgraded rc.6 curved open-void birch trunks + bark dashes + twigs!)
        trunks = (0.055, 0.135, 0.215, 0.80, 0.885, 0.955)
        for i, frac in enumerate(trunks):
            bx = w * frac
            h_u = 142.0 + (i % 3) * 32.0
            top_y = gy - h_u
            lean = (1.0 if i < 3 else -1.0) * (3.5 + (i % 2) * 3.0) + sway * 0.65
            hb = 3.1 - (i % 3) * 0.45
            ht = hb * 0.48
            mid_y = gy - h_u * 0.52
            mid_x = bx + lean * 0.42
            top_x = bx + lean

            lc = quad_pts((bx - hb, gy + 8), (mid_x - hb * 0.78, mid_y), (top_x - ht, top_y), 12)
            rc = quad_pts((top_x + ht, top_y), (mid_x + hb * 0.78, mid_y), (bx + hb, gy + 8), 12)
            d.polygon(lc + rc, fill=dim_rgb(th["tree_near"] if i % 2 == 0 else th["tree_far"], 0.50))
            col = dim_rgb(th["tree_hi"], 0.72 if i % 2 == 0 else 0.45)
            draw_curve(d, lc, col, 1.3 if i % 2 == 0 else 1.0)
            draw_curve(d, rc, col, 1.3 if i % 2 == 0 else 1.0)
            for dd in range(1, 5):
                df = dd * 0.18
                dy = gy - h_u * df
                dx = bx + lean * df
                dw = hb * (1.0 - df * 0.45) * 0.65
                draw_seg(d, dx - dw, dy, dx + dw * 0.6, dy - 0.6, dim_rgb(th["tree_hi"], 0.48), 0.95)
            side = 1.0 if i < 3 else -1.0
            br_y = top_y + h_u * 0.24
            br_x = bx + lean * 0.76
            bpts = quad_pts((br_x, br_y), (br_x + side * 12, br_y - 12), (br_x + side * 23 + sway * 0.7, br_y - 19), 10)
            draw_curve(d, bpts, dim_rgb(th["tree_hi"], 0.58 if i % 2 == 0 else 0.38), 1.05)

    elif ep == 3:
        # WHISPERING SHRINE WOODS (open-void Torii gate framed cleanly in left woodland clearing + conifers!)
        draw_pine_tree(d, w * 0.05, gy + 6, 140, 34, sway * 0.75, th["tree_far"], None)
        draw_pine_tree(d, w * 0.84, gy + 6, 122, 31, sway, th["tree_near"], th["tree_hi"])
        draw_pine_tree(d, w * 0.94, gy + 6, 148, 36, sway * 0.8, th["tree_far"], None)
        tx = w * 0.19
        ty = ground_surface_y(tx, gy, ep) + 2.0
        # Open-void Torii gate pillars & graceful curved kasagi lintel
        for px_off in (-19.0, 19.0):
            draw_seg(d, tx + px_off, ty, tx + px_off, ty - 64.0, th["tree_hi"], 3.2)
        top_arc = quad_pts((tx - 33.0, ty - 67.0), (tx, ty - 62.5), (tx + 33.0, ty - 67.0), 14)
        draw_curve(d, top_arc, (216, 152, 128), 3.2)
        draw_seg(d, tx - 24.0, ty - 51.0, tx + 24.0, ty - 51.0, dim_rgb(th["tree_hi"], 0.85), 2.1)
        draw_seg(d, tx, ty - 63.0, tx, ty - 51.0, (216, 152, 128), 2.0)

    elif ep == 4:
        # STARLIT RIDGE OVERLOOK (layered glowing mountain ridge contours + sentinel mountain pines!)
        r_far = quad_pts((0, gy - 44), (w * 0.34, gy - 118), (w * 0.68, gy - 58), 16) + quad_pts((w * 0.68, gy - 58), (w * 0.86, gy - 98), (w, gy - 46), 10)[1:]
        d.polygon([(0, px(gy + 10))] + r_far + [(px(w), px(gy + 10))], fill=(9, 14, 24))
        draw_curve(d, r_far, dim_rgb(th["tree_hi"], 0.52), 1.3)
        draw_pine_tree(d, w * 0.06, gy + 6, 142, 34, sway * 0.7, th["tree_far"], None)
        draw_pine_tree(d, w * 0.15, gy + 6, 108, 28, sway, th["tree_near"], th["tree_hi"])
        draw_pine_tree(d, w * 0.86, gy + 6, 118, 30, sway * 0.9, th["tree_near"], th["tree_hi"])
        draw_pine_tree(d, w * 0.95, gy + 6, 146, 35, sway * 0.7, th["tree_far"], None)

    else:
        # MISTY MIRROR LAKE SANCTUARY (balanced twin sentinel pines framing open sky & mirror lake!)
        draw_pine_tree(d, w * 0.04, gy + 6, 148, 36, sway * 0.7, th["tree_far"], None)
        draw_pine_tree(d, w * 0.13, gy + 6, 116, 30, sway, th["tree_near"], th["tree_hi"])
        draw_pine_tree(d, w * 0.21, gy + 6, 82, 22, sway * 0.85, th["tree_far"], None)
        draw_pine_tree(d, w * 0.80, gy + 6, 86, 23, sway * 0.85, th["tree_far"], None)
        draw_pine_tree(d, w * 0.88, gy + 6, 122, 32, sway * 0.9, th["tree_near"], th["tree_hi"])
        draw_pine_tree(d, w * 0.96, gy + 6, 150, 37, sway * 0.7, th["tree_far"], None)


def draw_ground_and_grass(d, ep: int, t: float, ground_base_y: float, fire_x: float, th):
    steps = 32
    surf = []
    for i in range(steps + 1):
        xu = WORLD_W * (i / steps)
        yu = ground_surface_y(xu, ground_base_y, ep)
        surf.append((px(xu), px(yu)))
    d.polygon([(0, H)] + surf + [(W, H)], fill=th["ground_fill"])
    draw_curve(d, surf, th["ground_edge"], 1.55)

    # Mirror lake shimmer in Episode 05!
    if ep == 5:
        lake_y = ground_base_y + 24.0
        # Moon reflection shimmer on right (aligned directly under crescent moon)
        mx_u = WORLD_W * 0.77
        for ri in range(5):
            ry = lake_y + ri * 7.5
            rw = (15.0 - ri * 2.1) * (0.88 + 0.12 * math.sin(t * 2.2 + ri * 1.1))
            draw_seg(d, mx_u - rw, ry, mx_u + rw, ry, dim_rgb(th["moon"], 0.42 - ri * 0.06), 1.15)
        # Warm bonfire reflection shimmer below flames
        for ri in range(6):
            ry = lake_y + ri * 7.2
            rw = (24.0 - ri * 3.0) * (0.90 + 0.10 * math.sin(t * 3.0 + ri * 0.9))
            draw_seg(d, fire_x - rw, ry, fire_x + rw, ry, dim_rgb(th["fire_inner"], 0.56 - ri * 0.08), 1.35)

    # Swaying curved calligraphic grass blades
    for i, frac in enumerate((0.05, 0.11, 0.22, 0.30, 0.74, 0.83, 0.92)):
        gx = WORLD_W * frac
        gy = ground_surface_y(gx, ground_base_y, ep) + 2.0
        gh = 10.0 + (i % 3) * 4.0
        sw = math.sin(t * 1.3 + i * 1.3) * 2.2 + 1.1
        draw_curve(d, quad_pts((gx, gy), (gx + sw * 0.3, gy - gh * 0.55), (gx + sw, gy - gh), 8), th["grass"], 1.25)
        draw_curve(d, quad_pts((gx + 3.2, gy), (gx + 4.2 + sw * 0.3, gy - gh * 0.40), (gx + 4.8 + sw * 0.8, gy - gh * 0.70), 8), th["grass"], 1.15)


# ---------------------------------------------------------------------------
# Camp Props: Trail Lantern, Log, Firewood Stack & Dark Souls Pierced Sword
# ---------------------------------------------------------------------------
def draw_sitting_log_and_gear(d, od, hero_x: float, hero_y: float, t: float, th, flicker: float):
    lx = hero_x
    ly = hero_y + 2.0

    # 1. Curved trail lantern staff framed cleanly above Marrow (rc.6 height ly - 64)
    sx0, sy0 = lx - 28.0, ly + 11.0
    sx1, sy1 = lx - 38.0, ly - 64.0
    draw_curve(d, quad_pts((sx0, sy0), (lx - 34.0, ly - 27.0), (sx1, sy1), 12), (156, 114, 80), 1.95)
    lan_swing = math.sin(t * 1.4) * 2.0 + 0.8
    lx_hook = sx1 + 10.5
    draw_curve(d, quad_pts((sx1, sy1 + 2.0), (sx1 + 5.5, sy1 - 1.5), (lx_hook, sy1 + 2.5), 8), (156, 114, 80), 1.4)
    lan_x = lx_hook + lan_swing
    lan_y = sy1 + 14.5
    draw_seg(d, lx_hook, sy1 + 2.5, lan_x, lan_y - 5.0, (156, 114, 80), 1.3)

    lan_pulse = 0.88 + 0.12 * math.sin(t * 3.6)
    vol2.draw_glow_orb(od, px(lan_x), px(lan_y), px(18.0), (255, 202, 104), alpha=0.22 * lan_pulse)
    d.rounded_rectangle((px(lan_x - 3.6), px(lan_y - 5.0), px(lan_x + 3.6), px(lan_y + 5.0)),
                        radius=px(2.2), fill=(6, 8, 12), outline=(212, 164, 106), width=max(1, int(px(1.3))))
    lr = px(1.9 * lan_pulse)
    d.ellipse((px(lan_x) - lr, px(lan_y + 0.5) - lr, px(lan_x) + lr, px(lan_y + 0.5) + lr), fill=(255, 234, 173))

    # 2. Backpack & rolled bedroll behind log
    d.rounded_rectangle((px(lx - 37), px(ly - 2), px(lx - 22), px(ly + 12)),
                        radius=px(4), fill=(5, 7, 11), outline=(156, 116, 84), width=max(1, int(px(1.4))))
    d.rounded_rectangle((px(lx - 36), px(ly - 7), px(lx - 23), px(ly - 1)),
                        radius=px(3), fill=(5, 7, 11), outline=th["scarf_hi"], width=max(1, int(px(1.3))))

    # 3. Fallen sitting log in open-void flowing line art + firelit rim
    d.rounded_rectangle((px(lx - 24), px(ly - 5), px(lx + 24), px(ly + 12)),
                        radius=px(7.5), fill=(6, 8, 11), outline=(154, 108, 74), width=max(1, int(px(1.7))))
    draw_curve(d, quad_pts((lx - 9, ly + 1.5), (lx + 2, ly - 0.5), (lx + 14, ly + 2.0), 10), (102, 70, 48), 1.05)
    draw_curve(d, quad_pts((lx - 4, ly + 7.2), (lx + 7, ly + 5.6), (lx + 17, ly + 7.5), 10), (102, 70, 48), 1.05)
    # Warm firelit rim on right end of log
    d.arc((px(lx - 24), px(ly - 5), px(lx + 24), px(ly + 12)), start=-65, end=50,
          fill=dim_rgb(th["fire_inner"], 0.85 * flicker), width=max(1, int(px(1.5))))
    # Cut-wood rings on left end
    d.ellipse((px(lx - 26.8), px(ly - 3.3), px(lx - 13.2), px(ly + 10.3)),
              fill=(6, 8, 11), outline=(184, 132, 92), width=max(1, int(px(1.3))))
    d.ellipse((px(lx - 23.2), px(ly + 0.3), px(lx - 16.8), px(ly + 6.7)),
              outline=(184, 132, 92), width=max(1, int(px(1.0))))

    # 4. Stacked firewood logs beside pack
    for wx_o, wy_o in ((-5.5, 0.0), (0.0, 0.0), (5.5, 0.0), (-2.8, -4.4), (2.8, -4.4)):
        wx, wy = lx - 28.0 + wx_o, ly + 12.0 + wy_o
        r = px(2.7)
        d.ellipse((px(wx) - r, px(wy) - r, px(wx) + r, px(wy) + r),
                  fill=(7, 9, 13), outline=(189, 138, 94), width=max(1, int(px(1.1))))


def draw_pierced_sword(d, sx: float, sy: float, t: float, th, flicker: float):
    glint = 0.55 + 0.45 * math.sin(t * 2.8)
    deg = 12.0

    def rp(x, y):
        return rot_pt(sx + x, sy + y, sx, sy, deg)

    # Ground mound
    d.ellipse((px(sx - 8.5), px(sy - 3.0), px(sx + 8.5), px(sy + 4.0)), fill=th["ground_fill"])
    d.arc((px(sx - 8.5), px(sy - 3.0), px(sx + 8.5), px(sy + 4.0)), start=180, end=360,
          fill=th["ground_edge"], width=max(1, int(px(1.35))))

    # Tapered blade
    blade = [rp(-1.8, 0), rp(-3.3, -35), rp(3.3, -35), rp(1.8, 0)]
    d.polygon([(px(x), px(y)) for x, y in blade], fill=(5, 8, 13))
    draw_curve(d, [(px(x), px(y)) for x, y in blade + [blade[0]]], (212, 228, 242), 1.5)
    # Firelit left bevel
    b0, b1 = rp(-3.1, -34), rp(-1.8, -2)
    draw_seg(d, b0[0], b0[1], b1[0], b1[1], dim_rgb(th["fire_inner"], 0.9 * glint * flicker), 1.6)
    f0, f1 = rp(0, -33), rp(0, -6)
    draw_seg(d, f0[0], f0[1], f1[0], f1[1], (126, 162, 192), 1.0)

    # Coiled Dark Souls S-curved crossguard
    g1 = quad_pts(rp(-12.5, -32.5), rp(0, -37.5), rp(12.5, -32.5), 14)
    draw_curve(d, g1, (226, 184, 114), 1.95)
    g2 = quad_pts(rp(-9.5, -35.5), rp(0, -39.2), rp(9.5, -35.5), 12)
    draw_curve(d, g2, dim_rgb(th["fire_inner"], 0.78 * glint), 1.1)

    # Grip + glowing hollow pommel ring
    h0, h1 = rp(0, -37), rp(0, -48.5)
    draw_seg(d, h0[0], h0[1], h1[0], h1[1], (184, 136, 92), 2.0)
    pm = rp(0, -51.2)
    pr = px(3.1)
    d.ellipse((px(pm[0]) - pr, px(pm[1]) - pr, px(pm[0]) + pr, px(pm[1]) + pr),
              fill=(6, 8, 12), outline=(240, 203, 132), width=max(1, int(px(1.5))))
    pr2 = px(1.1)
    d.ellipse((px(pm[0]) - pr2, px(pm[1]) - pr2, px(pm[0]) + pr2, px(pm[1]) + pr2),
              fill=dim_rgb(th["fire_core"], glint))


# ---------------------------------------------------------------------------
# True 3/4 Side-Profile Proportional Dark Souls Knight (Marrow — exact rc.6!)
# ---------------------------------------------------------------------------
def draw_flowing_limb(d, x0, y0, x1, y1, hw0, hw1, col_hi, col_lo, stroke_u=1.35):
    dx, dy = x1 - x0, y1 - y0
    ln = math.hypot(dx, dy)
    if ln < 0.5:
        return
    nx, ny = -dy / ln, dx / ln
    mx, my = (x0 + x1) * 0.5, (y0 + y1) * 0.5
    mw = (hw0 + hw1) * 0.54
    c_top = quad_pts((x0 - nx * hw0, y0 - ny * hw0), (mx - nx * mw, my - ny * mw), (x1 - nx * hw1, y1 - ny * hw1), 10)
    c_bot = quad_pts((x1 + nx * hw1, y1 + ny * hw1), (mx + nx * mw, my + ny * mw), (x0 + nx * hw0, y0 + ny * hw0), 10)
    d.polygon(c_top + c_bot, fill=(4, 6, 10))
    draw_curve(d, c_top, col_hi, stroke_u)
    draw_curve(d, c_bot, col_lo, stroke_u * 0.88)


def draw_flowing_arm(d, sx, sy, ex, ey, hx, hy, th, flicker, is_front=True, open_fingers=False):
    df = 1.0 if is_front else 0.70
    edge = dim_rgb(th["armor_edge"], df)
    dim_e = dim_rgb(th["armor_edge"], df * 0.60)
    trim = dim_rgb(th["armor_trim"], df)
    fire_rim = dim_rgb(th["fire_inner"], 0.88 * flicker) if is_front else edge

    draw_flowing_limb(d, sx, sy, ex, ey, 2.2, 1.8, fire_rim, dim_e, 1.3)
    wx, wy = lerp(ex, hx, 0.82), lerp(ey, hy, 0.82)
    draw_flowing_limb(d, ex, ey, wx, wy, 1.9, 2.6, fire_rim, dim_e, 1.35)

    # Elbow couter ring
    er = px(2.25 if is_front else 1.95)
    d.ellipse((px(ex) - er, px(ey) - er, px(ex) + er, px(ey) + er),
              fill=(4, 6, 10), outline=fire_rim, width=max(1, int(px(1.25))))

    # Gauntlet hand (cuff + thumb + 2 expressive fingers!)
    ang = math.degrees(math.atan2(hy - ey, hx - ex))

    def gp(lx, ly):
        return rot_pt(hx + lx, hy + ly, hx, hy, ang)

    draw_curve(d, quad_pts(gp(-2.6, -3.0), gp(-1.4, 0.0), gp(-2.6, 3.0), 8), trim, 1.25)
    draw_curve(d, quad_pts(gp(-1.9, -2.2), gp(0.6, -2.6), gp(2.4, -1.7), 8), fire_rim, 1.25)
    draw_curve(d, quad_pts(gp(-1.9, 2.2), gp(0.6, 2.5), gp(2.2, 1.7), 8), dim_e, 1.15)
    draw_curve(d, quad_pts(gp(-0.1, -2.0), gp(1.3, -4.2), gp(3.0, -3.3), 8), fire_rim, 1.15)
    fr = 5.0 if open_fingers else 3.7
    fs = 1.25 if open_fingers else 0.55
    draw_curve(d, quad_pts(gp(1.9, -1.1), gp(3.5, -1.1 - fs * 0.5), gp(fr, -0.6 - fs * 0.35), 8), edge, 1.1)
    draw_curve(d, quad_pts(gp(1.8, 1.1), gp(3.3, 1.3 + fs * 0.4), gp(fr - 0.5, 1.1 + fs * 0.3), 8), edge, 1.1)


def draw_flowing_leg(d, hip_x, hip_y, kx, ky, fx, fy, th, flicker, is_front=True, toe_up=False):
    df = 1.0 if is_front else 0.70
    edge = dim_rgb(th["armor_edge"], df)
    dim_e = dim_rgb(th["armor_edge"], df * 0.60)
    trim = dim_rgb(th["armor_trim"], df)
    fire_rim = dim_rgb(th["fire_inner"], 0.88 * flicker) if is_front else edge

    draw_flowing_limb(d, hip_x, hip_y, kx, ky, 2.8, 2.2, fire_rim, dim_e, 1.35)
    draw_flowing_limb(d, kx, ky, fx, fy, 2.35, 2.1, fire_rim, dim_e, 1.35)

    # Boot cuff
    cx, cy = lerp(kx, fx, 0.25), lerp(ky, fy, 0.25)
    draw_curve(d, quad_pts((cx - 3.0, cy - 0.3), (cx + 0.1, cy + 1.6), (cx + 3.1, cy - 0.3), 8), trim, 1.2)

    # Hollow diamond poleyn
    dia = [(px(kx), px(ky - 3.1)), (px(kx + 3.3), px(ky)), (px(kx), px(ky + 3.1)), (px(kx - 2.7), px(ky))]
    d.polygon(dia, fill=(4, 6, 10))
    draw_curve(d, dia + [dia[0]], fire_rim, 1.25)

    # Sculpted sabaton boot
    ang = -32.0 if toe_up else 0.0

    def bp(lx, ly):
        return rot_pt(fx + lx, fy + ly, fx, fy, ang)

    instep = quad_pts(bp(2.2, -1.9), bp(7.2, -1.1), bp(8.5, 1.2), 10)
    boot_poly = [(px(bp(-2.8, -2.2)[0]), px(bp(-2.8, -2.2)[1]))] + instep + [
        (px(bp(8.2, 3.2)[0]), px(bp(8.2, 3.2)[1])),
        (px(bp(-3.0, 3.2)[0]), px(bp(-3.0, 3.2)[1])),
    ]
    d.polygon(boot_poly, fill=(4, 6, 10))
    draw_curve(d, instep + [(px(bp(8.2, 3.2)[0]), px(bp(8.2, 3.2)[1]))], fire_rim, 1.4)
    sole = [bp(-2.8, -2.0), bp(-3.0, 3.7), bp(0.3, 3.7), bp(1.1, 3.2), bp(8.2, 3.2)]
    draw_curve(d, [(px(x), px(y)) for x, y in sole], edge, 1.25)
    draw_curve(d, quad_pts(bp(3.8, -1.4), bp(5.0, 0.8), bp(4.1, 2.9), 8), trim, 0.95)


def draw_marrow_hero(d, od, ep: int, hero_x: float, hero_y: float, t: float, th, flicker: float,
                     pose: str, seat_blend: float, head_tilt: float, look_x: float, look_y: float,
                     prop_blend: float = 1.0, page_prog: float = 0.0, harp_phase: float = 0.0,
                     wood_wind: float = 0.0, holding_wood: bool = False):
    sb = seat_blend
    breath = math.sin(t * 1.55) * 0.75
    hip_x = hero_x + 1.5 + sb * 12.0
    hip_y = hero_y - 4.5 + sb * 12.5

    lean_map = {
        "HEAVY_GAZE": 4.2,
        "WARM_HANDS": 4.4,
        "ADD_WOOD": 6.4 if holding_wood else 3.8,
        "READ_BOOK": 3.0,
        "GAZE_MOON": -2.8,
        "PLAY_HARP": 1.2,
        "PEACE_STILL": 0.8,
    }
    torso_lean = -sb * 4.0 + lean_map.get(pose, 1.0)
    sh_x = hip_x + torso_lean
    sh_y = hip_y - 22.0 + breath

    knee_front_x = hip_x + 6.0 + sb * 5.2
    knee_front_y = hip_y + 4.4 - sb * 11.8

    # True 3/4 side-profile arm targets (l = far fire-side arm, r = near viewer-side arm)
    l_ex, l_ey = sh_x + 6.5, sh_y + 10.5
    l_hx, l_hy = knee_front_x + 3.5, knee_front_y + 0.5
    r_ex, r_ey = sh_x - 3.6, sh_y + 10.5
    r_hx, r_hy = knee_front_x - 1.0, knee_front_y - 0.5

    if pose == "HEAVY_GAZE":
        # Elbows resting gently toward knees, weary posture
        l_ex, l_ey = sh_x + 8.5, sh_y + 10.8
        l_hx, l_hy = knee_front_x + 5.5, knee_front_y + 1.2
        r_ex, r_ey = sh_x + 3.8, sh_y + 11.4
        r_hx, r_hy = knee_front_x + 2.5, knee_front_y + 0.8
    elif pose == "WARM_HANDS":
        rub = math.sin(t * 4.4) * 1.3
        l_ex, l_ey = sh_x + 10.8, sh_y + 9.2
        l_hx, l_hy = sh_x + 21.5, sh_y + 6.2 - rub
        r_ex, r_ey = sh_x + 7.2, sh_y + 10.4
        r_hx, r_hy = sh_x + 19.2, sh_y + 7.4 + rub
    elif pose == "ADD_WOOD":
        if holding_wood:
            l_ex, l_ey = sh_x + 8.5 + wood_wind * 5.2, sh_y + 10.0 - wood_wind * 4.0
            l_hx, l_hy = sh_x + 16.5 + wood_wind * 8.2, sh_y + 9.2 - wood_wind * 5.8
            r_ex, r_ey = sh_x + 5.8 + wood_wind * 6.0, sh_y + 10.2 - wood_wind * 4.2
            r_hx, r_hy = sh_x + 14.5 + wood_wind * 9.0, sh_y + 9.6 - wood_wind * 6.0
        else:
            rub = math.sin(t * 4.2) * 1.1
            l_ex, l_ey = sh_x + 10.5, sh_y + 9.4
            l_hx, l_hy = sh_x + 21.0, sh_y + 6.4 - rub
            r_ex, r_ey = sh_x + 7.4, sh_y + 10.0
            r_hx, r_hy = sh_x + 19.2, sh_y + 7.2 + rub
    elif pose == "READ_BOOK":
        bx, by = sh_x + 15.2, sh_y + 10.2
        l_ex, l_ey = sh_x + 9.2, sh_y + 10.8
        l_hx, l_hy = bx + 3.2, by + 1.8
        r_ex, r_ey = sh_x + 4.8, sh_y + 11.4
        r_hx, r_hy = bx - 3.6, by + 2.0
    elif pose == "GAZE_MOON":
        # Holding glowing amber tankard calmly while gazing up at crescent moon!
        l_ex, l_ey = sh_x + 6.0, sh_y + 10.8
        l_hx, l_hy = knee_front_x + 3.0, knee_front_y + 0.5
        r_ex, r_ey = sh_x + 5.2, sh_y + 9.5
        r_hx, r_hy = sh_x + 13.6, sh_y + 4.2
    elif pose == "PLAY_HARP":
        hx, hy = sh_x + 14.5, sh_y + 6.0
        pluck = math.sin(harp_phase) * 4.2
        l_ex, l_ey = sh_x + 8.5, sh_y + 10.0
        l_hx, l_hy = hx + 3.2, hy + 4.2
        r_ex, r_ey = sh_x + 5.2, sh_y + 10.2
        r_hx, r_hy = hx - 0.8, hy + pluck

    # 1. Multi-strand flowing Dark Souls cape behind back
    scarf_ph = t * 2.6
    w1 = math.sin(scarf_ph * 0.78) * 2.2 + 2.2
    w2 = math.sin(scarf_ph * 0.78 - 1.35) * 3.4 + 3.2
    for st in range(3):
        s_off = st * 2.6
        p0 = (sh_x - 5.2 + st * 1.2, sh_y + 2.0 + st * 1.0)
        p1 = (hip_x - 13.0 + s_off * 0.55 - w1 * (0.88 - st * 0.14), hip_y - 5.5 + st * 1.8)
        p2 = (hip_x - 19.5 + s_off * 1.35 - w2 * (1.0 - st * 0.16), hip_y + 9.2 - sb * 3.6 - st * 1.2)
        cc = th["scarf_hi"] if st == 0 else (th["scarf"] if st == 1 else dim_rgb(th["scarf"], 0.72))
        draw_curve(d, quad_pts(p0, p1, p2, 12), cc, 1.5 - st * 0.22)

    # 2. Far/Back Arm (left arm emerging cleanly from fire-facing far shoulder behind chest!)
    draw_flowing_arm(d, sh_x + 4.0, sh_y + 2.0, l_ex, l_ey, l_hx, l_hy, th, flicker,
                     is_front=False, open_fingers=(pose == "WARM_HANDS"))

    # 3. Proportional Armored Legs & Sabaton Boots
    swing_amt = max(0.0, 1.0 - sb)
    sw_a = math.sin(t * 1.5) * 2.0 * swing_amt
    sw_b = math.sin(t * 1.5 + 2.1) * 2.0 * swing_amt
    kb_x, kb_y = lerp(hip_x + 8.8, hip_x + 14.8, sb), lerp(hip_y + 3.8, hip_y + 1.8, sb)
    fb_x, fb_y = lerp(kb_x + 1.6 + sw_b, hip_x + 27.5, sb), lerp(kb_y + 12.2, hip_y + 4.4, sb)
    draw_flowing_leg(d, hip_x + 2.2, hip_y + 0.6, kb_x, kb_y, fb_x, fb_y, th, flicker,
                     is_front=False, toe_up=(sb > 0.55))

    ka_x, ka_y = lerp(hip_x + 6.0, hip_x + 11.2, sb), lerp(hip_y + 4.4, hip_y - 7.4, sb)
    fa_x, fa_y = lerp(ka_x + 1.0 + sw_a, hip_x + 18.5, sb), lerp(ka_y + 12.2, hip_y + 4.2, sb)
    draw_flowing_leg(d, hip_x - 1.2, hip_y + 0.6, ka_x, ka_y, fa_x, fa_y, th, flicker,
                     is_front=True, toe_up=False)

    # 4. True 3/4 Side-Profile Cuirass + Subtle Far Pauldron Peek + Glowing Ribs & Ember-Heart!
    mid_x, mid_y = lerp(sh_x, hip_x, 0.50), lerp(sh_y, hip_y, 0.50)
    fire_rim = dim_rgb(th["fire_inner"], 0.92 * flicker)
    # Far pauldron peek
    d.rounded_rectangle((px(sh_x + 2.6), px(sh_y - 1.2), px(sh_x + 8.6), px(sh_y + 4.8)),
                        radius=px(2.8), fill=(4, 6, 10))
    d.arc((px(sh_x + 2.6), px(sh_y - 1.2), px(sh_x + 8.6), px(sh_y + 4.8)),
          start=-70, end=85, fill=dim_rgb(th["armor_edge"], 0.8), width=max(1, int(px(1.25))))
    # Tabard lines
    draw_curve(d, quad_pts((hip_x - 4.4, hip_y - 0.4), (hip_x - 5.8, hip_y + 4.0), (hip_x - 5.0, hip_y + 8.4), 8), th["scarf"], 1.2)
    draw_curve(d, quad_pts((hip_x + 4.8, hip_y - 0.4), (hip_x + 6.4, hip_y + 3.8), (hip_x + 6.0, hip_y + 8.0), 8), th["scarf_hi"], 1.2)
    # 3/4 Cuirass open-void polygon
    top_c = quad_pts((sh_x - 5.6, sh_y + 1.4), (sh_x + 0.6, sh_y - 1.2), (sh_x + 6.4, sh_y + 1.8), 10)
    fr_c = quad_pts((sh_x + 6.4, sh_y + 1.8), (mid_x + 7.8, mid_y - 1.2), (hip_x + 5.4, hip_y - 3.0), 10)
    bk_c = quad_pts((hip_x - 4.8, hip_y - 3.0), (mid_x - 6.2, mid_y + 0.5), (sh_x - 5.6, sh_y + 1.4), 10)
    d.polygon(top_c + fr_c[1:] + bk_c, fill=(4, 6, 10))
    draw_curve(d, bk_c, th["armor_edge"], 1.4)
    draw_curve(d, fr_c, fire_rim, 1.55)
    draw_curve(d, quad_pts((sh_x - 4.5, sh_y + 1.8), (sh_x + 1.2, sh_y + 4.8), (sh_x + 6.0, sh_y + 2.0), 10), th["armor_edge"], 1.2)

    # Flowing bone ribs + pulsing soul-ember heart
    hp = 0.80 + 0.20 * math.sin(t * 2.4)
    heart_x, heart_y = lerp(hip_x, sh_x, 0.56) + 2.2, lerp(hip_y, sh_y, 0.56)
    vol2.draw_glow_orb(od, px(heart_x), px(heart_y), px(9.5), th["heart_glow"], alpha=0.28 * hp)
    for ri in range(3):
        rf = 0.24 + ri * 0.21
        rx, ry = lerp(sh_x, hip_x, rf) + 1.8, sh_y + 5.2 + ri * 3.8
        rw = 4.5 - ri * 0.5
        draw_curve(d, quad_pts((rx - rw, ry - 0.8), (rx + 0.8, ry + 1.9), (rx + rw, ry - 0.6), 8), (236, 234, 224), 1.25)
    hr = px(2.0 * hp)
    d.ellipse((px(heart_x) - hr, px(heart_y) - hr, px(heart_x) + hr, px(heart_y) + hr), fill=th["heart_glow"])
    hr2 = px(0.8 * hp)
    d.ellipse((px(heart_x) - hr2, px(heart_y) - hr2, px(heart_x) + hr2, px(heart_y) + hr2), fill=(255, 255, 255))

    # Bandolier + waist belt + hollow brass buckle + hip tassets
    draw_seg(d, sh_x - 3.6, sh_y + 2.8, hip_x + 4.8, hip_y - 3.6, dim_rgb(th["armor_trim"], 0.78), 1.1)
    draw_seg(d, hip_x - 5.4, hip_y - 3.4, hip_x + 5.8, hip_y - 3.4, th["armor_edge"], 1.15)
    draw_seg(d, hip_x - 5.2, hip_y - 0.6, hip_x + 5.6, hip_y - 0.6, th["armor_edge"], 1.15)
    d.rounded_rectangle((px(hip_x + 1.2), px(hip_y - 4.0), px(hip_x + 4.6), px(hip_y - 0.1)),
                        radius=px(1.0), fill=(4, 6, 10), outline=th["armor_trim"], width=max(1, int(px(1.2))))

    # 5. Dual-strand flowing knight scarf
    sb_x, sb_y = sh_x + 0.2, sh_y + 0.4
    sm_x, sm_y = sb_x - 12.0 - 1.8, sb_y + 4.0 + math.sin(scarf_ph) * 2.0
    st_x, st_y = sm_x - 12.5 - 2.4, sm_y + 2.6 + math.sin(scarf_ph - 1.35) * 3.0
    draw_curve(d, quad_pts((sb_x - 5.2, sb_y - 0.2), (sb_x + 0.8, sb_y + 2.2), (sb_x + 5.8, sb_y + 0.4), 10), th["scarf"], 1.9)
    draw_curve(d, quad_pts((sb_x - 4.2, sb_y + 0.6), (sm_x, sm_y), (st_x, st_y), 12), th["scarf_hi"], 1.5)
    draw_curve(d, quad_pts((sb_x - 3.0, sb_y + 2.2), (sm_x + 1.6, sm_y + 2.4), (st_x + 3.5, st_y + 3.0), 12), th["scarf"], 1.15)

    # 6. Activity Props (Open Luminous Book, Golden Harp, Tankard, or Split Firewood)
    if prop_blend > 0.05:
        if pose == "READ_BOOK":
            bx, by = (l_hx + r_hx) * 0.5 + 0.6, (l_hy + r_hy) * 0.5 - 2.0
            vol2.draw_glow_orb(od, px(bx), px(by - 2.0), px(16.0), (255, 222, 150), alpha=0.22 * prop_blend)
            draw_curve(d, quad_pts((bx - 8.8, by - 1.6), (bx - 4.2, by + 1.5), (bx, by + 2.8), 8), (196, 130, 88), 1.8)
            draw_curve(d, quad_pts((bx, by + 2.8), (bx + 4.4, by + 1.4), (bx + 9.2, by - 2.1), 8), (196, 130, 88), 1.8)
            draw_curve(d, quad_pts((bx - 7.8, by - 3.2), (bx - 3.8, by - 0.3), (bx, by + 1.5), 8), (255, 242, 216), 1.45)
            draw_curve(d, quad_pts((bx, by + 1.5), (bx + 4.0, by - 0.6), (bx + 8.2, by - 3.7), 8), (255, 242, 216), 1.45)
            if 0.02 < page_prog < 0.98:
                ang = math.pi * page_prog
                ptx = bx + math.cos(ang) * 7.8
                pty = by - 1.8 - math.sin(ang) * 7.2
                draw_curve(d, quad_pts((bx, by + 1.5), ((bx + ptx) * 0.5, pty - 2.0), (ptx, pty), 8), (255, 248, 232), 1.4)
        elif pose == "PLAY_HARP":
            hx, hy = l_hx - 3.2, l_hy - 4.2
            h_arc = quad_pts((hx - 4.8, hy - 10.4), (hx + 2.8, hy - 13.4), (hx + 8.8, hy - 4.8), 10)
            frame = [(px(hx - 2.9), px(hy + 8.8)), (px(hx - 4.8), px(hy - 10.4))] + h_arc[1:] + [(px(hx - 2.9), px(hy + 8.8))]
            draw_curve(d, frame, (240, 196, 110), 1.8)
            for si in range(4):
                sx = hx - 2.2 + si * 2.4
                ty_s, by_s = hy - 9.0 + si * 1.4, hy + 6.2 - si * 2.2
                vib = math.sin(t * 26.0 + si * 1.5) * 0.55
                draw_seg(d, sx, ty_s, sx + vib, by_s, (255, 245, 212), 0.95)
        elif pose == "GAZE_MOON":
            # Calm glowing amber tankard resting in near hand
            mx, my = r_hx + 2.0, r_hy - 1.2
            d.rounded_rectangle((px(mx - 3.8), px(my - 4.8), px(mx + 3.8), px(my + 4.8)),
                                radius=px(1.5), fill=(6, 8, 11), outline=(255, 228, 174), width=max(1, int(px(1.3))))
            d.rounded_rectangle((px(mx - 3.0), px(my - 1.6), px(mx + 3.0), px(my + 4.1)),
                                radius=px(1.0), fill=(116, 72, 22))
            draw_curve(d, quad_pts((mx - 3.6, my - 4.6), (mx, my - 7.4), (mx + 3.6, my - 4.6), 8), (255, 250, 240), 1.4)
        elif pose == "ADD_WOOD" and holding_wood:
            wx, wy = (l_hx + r_hx) * 0.5, (l_hy + r_hy) * 0.5
            d.rounded_rectangle((px(wx - 7.0), px(wy - 2.3), px(wx + 7.0), px(wy + 2.3)),
                                radius=px(2.0), fill=(6, 8, 11), outline=(189, 138, 94), width=max(1, int(px(1.3))))

    # 7. Near/Front Arm (Right arm emerging from viewer-side shoulder!) + ONE sculpted fluted near-pauldron!
    draw_flowing_arm(d, sh_x - 1.8, sh_y + 2.6, r_ex, r_ey, r_hx, r_hy, th, flicker,
                     is_front=True, open_fingers=(pose in ("WARM_HANDS", "ADD_WOOD") and not holding_wood))
    # Near Pauldron capping near shoulder joint cleanly
    px_c, py_c = sh_x - 1.8, sh_y + 2.0
    d.rounded_rectangle((px(px_c - 4.8), px(py_c - 3.4), px(px_c + 4.8), px(py_c + 4.2)),
                        radius=px(3.8), fill=(4, 6, 10))
    d.arc((px(px_c - 4.8), px(py_c - 3.4), px(px_c + 4.8), px(py_c + 4.2)),
          start=155, end=330, fill=th["armor_edge"], width=max(1, int(px(1.45))))
    d.arc((px(px_c - 4.8), px(py_c - 3.4), px(px_c + 4.8), px(py_c + 4.2)),
          start=-35, end=40, fill=fire_rim, width=max(1, int(px(1.4))))
    draw_curve(d, quad_pts((px_c - 4.4, py_c + 2.2), (px_c, py_c + 4.8), (px_c + 4.4, py_c + 2.0), 8), th["armor_trim"], 1.15)
    draw_curve(d, quad_pts((px_c - 3.6, py_c - 0.4), (px_c, py_c + 1.8), (px_c + 3.6, py_c - 0.6), 8), dim_rgb(th["armor_edge"], 0.82), 1.0)

    # 8. TRUE 3/4 SIDE-PROFILE DARK SOULS ARMET / CLOSE-HELM FACING RIGHT (+X)!
    hx, hy = sh_x + 1.2, sh_y - 10.8
    piv_x, piv_y = hx - 0.8, hy + 9.0

    def hp_pt(dx, dy):
        return rot_pt(hx + dx, hy + dy, piv_x, piv_y, head_tilt)

    # Flowing 3-strand knight plume streaming back-left on Episodes 2, 4, 5 (subtle noble crest!)
    for si in range(3):
        pw1 = math.sin(t * 2.6 - si * 0.7) * 1.7 + 1.6
        pw2 = math.sin(t * 2.6 - 1.4 - si * 0.7) * 2.8 + 2.4
        pl_pts = quad_pts(
            hp_pt(-1.8 + si * 0.9, -9.2 + si * 0.6),
            hp_pt(-10.5 - pw1, -14.2 + si * 1.8),
            hp_pt(-17.5 - pw2 + si * 1.5, -4.0 + si * 2.4),
            12,
        )
        draw_curve(d, pl_pts, th["scarf_hi"] if si == 0 else th["scarf"], 1.4 - si * 0.22)

    # Helmet outer silhouette: rounded nape left -> arched crown -> pointed visor prow right -> sloped bevor chin!
    c_nape = quad_pts(hp_pt(-4.8, 8.4), hp_pt(-8.0, 2.2), hp_pt(-6.8, -5.2), 10)
    c_crown = quad_pts(hp_pt(-6.8, -5.2), hp_pt(-4.6, -9.6), hp_pt(0.6, -9.4), 10)
    c_brow = quad_pts(hp_pt(0.6, -9.4), hp_pt(6.2, -8.8), hp_pt(7.4, -4.2), 10)
    p_prow = hp_pt(9.6, -0.2)
    p_chin = hp_pt(6.8, 6.4)
    p_throat = hp_pt(1.8, 9.0)
    helm_poly = c_nape + c_crown[1:] + c_brow[1:] + [
        (px(p_prow[0]), px(p_prow[1])),
        (px(p_chin[0]), px(p_chin[1])),
        (px(p_throat[0]), px(p_throat[1])),
    ]
    d.polygon(helm_poly, fill=(4, 6, 10))
    draw_curve(d, helm_poly + [helm_poly[0]], th["armor_edge"], 1.48)

    # Fluted crown crest ridge
    draw_curve(d, quad_pts(hp_pt(-4.4, -8.8), hp_pt(1.4, -10.6), hp_pt(6.8, -5.4), 10), (238, 236, 226), 1.2)
    # Warm dynamic firelight rim along forward visor prow & bevor!
    rim_pts = [hp_pt(6.2, -6.6), hp_pt(7.4, -4.2), p_prow, p_chin]
    draw_curve(d, [(px(x), px(y)) for x, y in rim_pts], fire_rim, 1.6)
    # Asymmetric 3/4 visor brow, bevor rim, cheek-hinge & breather slits
    draw_curve(d, quad_pts(hp_pt(-2.6, -3.4), hp_pt(3.4, -3.8), hp_pt(8.6, -1.6), 10), th["armor_trim"], 1.28)
    v0, v1 = hp_pt(-2.4, 2.4), hp_pt(8.6, 1.8)
    draw_seg(d, v0[0], v0[1], v1[0], v1[1], dim_rgb(th["armor_edge"], 0.82), 1.12)
    draw_curve(d, quad_pts(hp_pt(-2.6, -3.4), hp_pt(-3.4, 1.5), hp_pt(-1.8, 7.8), 8), dim_rgb(th["armor_edge"], 0.80), 1.1)
    for by_s, bx1 in ((4.4, 4.4), (6.3, 3.8)):
        s0, s1 = hp_pt(1.4, by_s), hp_pt(bx1, by_s - 0.2)
        draw_seg(d, s0[0], s0[1], s1[0], s1[1], dim_rgb(th["armor_trim"], 0.75), 0.92)

    # Signature Pixel Pond Glowing Hollow-Ring Eyes in True 3/4 Perspective!
    eye_near = hp_pt(1.9 + look_x * 0.95, -0.7 + look_y * 0.65)
    eye_far = hp_pt(6.1 + look_x * 0.65, -0.7 + look_y * 0.65)
    blink = (t % 4.6) > 4.44
    if blink:
        for ept, hw in ((eye_near, 1.5), (eye_far, 1.0)):
            draw_seg(d, ept[0] - hw, ept[1], ept[0] + hw, ept[1], th["eye_glow"], 1.35)
    else:
        vol2.draw_glow_orb(od, px(eye_near[0]), px(eye_near[1]), px(4.6), th["eye_glow"], alpha=0.28)
        vol2.draw_glow_orb(od, px(eye_far[0]), px(eye_far[1]), px(3.8), th["eye_glow"], alpha=0.22)
        er = px(1.52)
        d.ellipse((px(eye_near[0]) - er, px(eye_near[1]) - er, px(eye_near[0]) + er, px(eye_near[1]) + er),
                  outline=th["eye_glow"], width=max(1, int(px(1.28))))
        d.ellipse((px(eye_far[0]) - er * 0.68, px(eye_far[1]) - er, px(eye_far[0]) + er * 0.68, px(eye_far[1]) + er),
                  outline=th["eye_glow"], width=max(1, int(px(1.25))))
        sr = px(0.50)
        d.ellipse((px(eye_near[0] - 0.4) - sr, px(eye_near[1] - 0.4) - sr, px(eye_near[0] - 0.4) + sr, px(eye_near[1] - 0.4) + sr), fill=(255, 255, 255))

    return (r_hx, r_hy)


# ---------------------------------------------------------------------------
# Flowing Calligraphic Bonfire, Rising Embers, Curling Smoke & Harp Motes
# ---------------------------------------------------------------------------
def draw_flowing_bonfire(d, od, fx: float, fy: float, t: float, th, intensity: float, flicker: float):
    sc = intensity * flicker
    # Warm ground & hearth radial glow
    vol2.draw_glow_orb(od, px(fx), px(fy - 10.0), px(98.0 * sc), th["fire_outer"], alpha=0.22)
    vol2.draw_glow_orb(od, px(fx), px(fy - 10.0), px(52.0 * sc), th["fire_inner"], alpha=0.28)

    # Crossed open-line logs + ember cracks
    draw_seg(d, fx - 18, fy + 4.5, fx + 13, fy - 4.2, (123, 80, 54), 2.0)
    draw_seg(d, fx + 18, fy + 4.5, fx - 13, fy - 4.2, (123, 80, 54), 2.0)
    draw_seg(d, fx - 12, fy + 5.8, fx + 12, fy + 3.2, (156, 106, 72), 1.4)
    draw_seg(d, fx - 11, fy + 1.6, fx + 8, fy - 2.4, dim_rgb(th["fire_outer"], 0.85 * flicker), 1.3)
    draw_seg(d, fx + 10, fy + 1.8, fx - 7, fy - 2.0, dim_rgb(th["fire_outer"], 0.85 * flicker), 1.3)

    sw1 = math.sin(t * 3.1) * 3.8 + 1.4
    sw2 = math.cos(t * 4.4 + 0.8) * 2.8 + 0.9
    sw3 = math.sin(t * 5.2 + 2.1) * 2.4 + 0.8

    def draw_flame(cx, by, hw, hh, tip_sw, col, stroke_u, glow_a):
        mid_y = by - hh * 0.46
        tx, ty = cx + tip_sw, by - hh
        left_c = cubic_pts((cx, by + hw * 0.25), (cx - hw * 1.15, by), (cx - hw * 0.85 - tip_sw * 0.25, mid_y), (tx, ty), 14)
        right_c = cubic_pts((tx, ty), (cx + hw * 0.85 + tip_sw * 0.35, mid_y), (cx + hw * 1.15, by), (cx, by + hw * 0.25), 14)
        poly = left_c + right_c[1:]
        od.polygon(poly, fill=rgba(col, glow_a))
        draw_curve(od, poly, rgba(col, 240), stroke_u)

    draw_flame(fx, fy - 0.5, 13.8 * sc, 37.0 * sc, sw1, th["fire_outer"], 2.1, 48)
    draw_flame(fx - 7.0, fy + 0.5, 7.6 * sc, 23.0 * sc, sw2 - 2.4, th["fire_outer"], 1.7, 36)
    draw_flame(fx + 7.0, fy + 0.5, 7.2 * sc, 21.0 * sc, sw3 + 2.6, th["fire_outer"], 1.7, 36)
    draw_flame(fx, fy - 1.0, 8.8 * sc, 26.0 * sc, sw2 * 0.8, th["fire_inner"], 1.9, 64)
    draw_flame(fx, fy - 1.5, 4.4 * sc, 14.5 * sc, sw3 * 0.45, th["fire_core"], 1.6, 98)

    # Delicate rising ember curl above flame tip
    curl = quad_pts((fx + sw1 * 0.5, fy - 24 * sc), (fx + sw1 * 1.15 - 4.5, fy - 34 * sc), (fx + sw1 * 1.35 + 2.5, fy - 44 * sc), 10)
    draw_curve(od, curl, rgba(th["fire_inner"], int(165 * flicker)), 1.15)

    # Open-void hearth stones
    for ox, oy, rx, ry in ((-19, 6.2, 5.2, 3.3), (-10, 7.6, 5.8, 3.6), (0, 8.2, 6.2, 3.8), (10.5, 7.4, 5.4, 3.4), (19.5, 6.0, 4.8, 3.2)):
        box = (px(fx + ox - rx), px(fy + oy - ry), px(fx + ox + rx), px(fy + oy + ry))
        d.ellipse(box, fill=(5, 8, 13), outline=(86, 110, 128), width=max(1, int(px(1.25))))
        d.arc(box, start=210, end=330, fill=dim_rgb(th["fire_inner"], 0.72 * flicker), width=max(1, int(px(1.2))))

    # Rising curling smoke wisps + glowing embers
    for si in range(6):
        u = ((t * 0.24 + si * 0.17) % 1.0)
        sx = fx + math.sin(t * 1.2 + si * 2.1) * (5.0 + u * 8.0) + u * 11.0
        sy = fy - 24.0 - u * 96.0
        env = math.sin(u * math.pi)
        sr = px(5.5 + u * 8.5)
        od.ellipse((px(sx) - sr, px(sy) - sr, px(sx) + sr, px(sy) + sr), fill=rgba(th["moon"], int(20 * env)))

    for ei in range(18):
        u = ((t * (0.34 + (ei % 4) * 0.08) + ei * 0.29) % 1.0)
        ex = fx + math.sin(t * 2.4 + ei * 1.7) * (8.0 + u * 16.0) + (ei % 5 - 2) * 3.8 + u * 9.0
        ey = fy - 6.0 - u * (112.0 * intensity)
        a = int((1.0 - u) * 235)
        col = th["fire_inner"] if u < 0.45 else th["fire_outer"]
        er = px((1.3 + (ei % 3) * 0.45) * (1.0 - u * 0.38))
        od.ellipse((px(ex) - er * 2.1, px(ey) - er * 2.1, px(ex) + er * 2.1, px(ey) + er * 2.1), fill=rgba(col, a // 3))
        od.ellipse((px(ex) - er, px(ey) - er, px(ex) + er, px(ey) + er), fill=rgba(col, a))


# ---------------------------------------------------------------------------
# Majestic Broad-Winged Flowing Line-Art Nocturnal Owl (exact rc.6 wings!)
# ---------------------------------------------------------------------------
def draw_broad_winged_owl(d, od, ox: float, oy: float, dir_x: float, bank_deg: float,
                          wing_phase: float, glide_blend: float, th):
    moon_col = th["moon"]
    wing_col = (154, 192, 220)
    sec_col = (107, 146, 178)
    g = glide_blend
    s = math.sin(wing_phase)
    s_lag = math.sin(wing_phase - 0.55)
    shimmer = math.sin(wing_phase) * 1.4

    f_wx = lerp(-0.6 - s * 1.4, -1.0, g)
    f_wy = lerp(-5.2 - s * 7.8, -10.8 + shimmer * 0.5, g)
    f_tx = lerp(-9.5 - s_lag * 2.4, -10.8, g)
    f_ty = lerp(-7.2 - s_lag * 12.2, -16.8 + shimmer, g)

    n_wx = lerp(2.2 + s * 1.0, 2.6, g)
    n_wy = lerp(-0.8 - s * 9.8, 6.0 + shimmer * 0.5, g)
    n_tx = lerp(-6.8 - s_lag * 2.2, -7.8, g)
    n_ty = lerp(-0.5 - s_lag * 16.5, 13.2 + shimmer, g)

    def op(lx, ly):
        return rot_pt(ox + lx * dir_x, oy + ly, ox, oy, bank_deg)

    # 1. Far Broad Arched Owl Wing (behind body)
    f_l1 = quad_pts(op(1.0, -1.8), op(f_wx + 2.8, f_wy * 0.65), op(f_wx, f_wy), 8)
    f_l2 = quad_pts(op(f_wx, f_wy), op((f_wx + f_tx) * 0.5 + 1.6, (f_wy + f_ty) * 0.5 - 1.4), op(f_tx, f_ty), 8)
    f_tr = quad_pts(op(f_tx, f_ty), op(f_wx - 4.4, lerp(f_wy, -0.6, 0.52)), op(-4.6, -0.6), 10)
    d.polygon(f_l1 + f_l2[1:] + f_tr[1:], fill=(4, 6, 10))
    draw_curve(d, f_l1 + f_l2[1:], wing_col, 1.45)
    draw_curve(d, f_tr, sec_col, 1.1)
    for dy0, dx1, dy1 in ((0.4, -3.6, -1.4), (1.4, -3.2, 1.2), (2.4, -2.2, 3.4)):
        p0, p1 = op(f_tx + 1.0, f_ty + dy0), op(f_tx + dx1, f_ty + dy1)
        draw_seg(d, p0[0], p0[1], p1[0], p1[1], dim_rgb(wing_col, 0.85), 0.95)

    # 2. Fanned 3-Feather Tail
    for tx_e, ty_e in ((-14.0, -0.4), (-15.2, 1.8), (-13.4, 3.8)):
        p0, p1 = op(-6.2, 1.1), op(tx_e, ty_e)
        draw_seg(d, p0[0], p0[1], p1[0], p1[1], sec_col, 1.18)

    # 3. Sleek Open-Void Body, Rounded Head, Tiny Hooked Beak, Twin Ear Tufts & Hollow Golden Eye!
    b_pts = []
    for i in range(20):
        ang = 2.0 * math.pi * i / 20.0
        pt = op(math.cos(ang) * 6.8, math.sin(ang) * 3.4)
        b_pts.append((px(pt[0]), px(pt[1])))
    d.polygon(b_pts, fill=(4, 6, 10))
    draw_curve(d, b_pts + [b_pts[0]], wing_col, 1.45)

    hd = op(6.5, -1.0)
    hr = px(3.3)
    d.ellipse((px(hd[0]) - hr, px(hd[1]) - hr, px(hd[0]) + hr, px(hd[1]) + hr),
              fill=(4, 6, 10), outline=wing_col, width=max(1, int(px(1.45))))
    # Tiny hooked golden beak
    bk = [op(9.4, -0.5), op(11.3, 0.4), op(9.3, 1.0)]
    draw_curve(d, [(px(x), px(y)) for x, y in bk], (255, 202, 102), 1.2)
    # Twin curved ear tufts
    draw_curve(d, quad_pts(op(4.6, -3.6), op(3.4, -5.6), op(1.8, -6.8), 6), moon_col, 1.2)
    draw_curve(d, quad_pts(op(6.3, -3.8), op(5.4, -5.4), op(4.3, -6.4), 6), moon_col, 1.2)
    # Glowing golden hollow ring eye
    ey = op(7.4, -1.3)
    vol2.draw_glow_orb(od, px(ey[0]), px(ey[1]), px(4.2), (255, 202, 102), alpha=0.25)
    er = px(1.3)
    d.ellipse((px(ey[0]) - er, px(ey[1]) - er, px(ey[0]) + er, px(ey[1]) + er),
              outline=(255, 202, 102), width=max(1, int(px(1.25))))

    # 4. Near/Front Broad M-Arched Sweeping Owl Wing (moonlight leading edge + 3 slotted primaries!)
    n_l1 = quad_pts(op(2.4, -0.4), op(n_wx + 3.2, n_wy * 0.62), op(n_wx, n_wy), 8)
    n_l2 = quad_pts(op(n_wx, n_wy), op((n_wx + n_tx) * 0.5 + 2.0, (n_wy + n_ty) * 0.5), op(n_tx, n_ty), 8)
    n_tr = quad_pts(op(n_tx, n_ty), op(n_wx - 4.8, lerp(n_wy, 1.8, 0.50)), op(-3.6, 1.8), 10)
    d.polygon(n_l1 + n_l2[1:] + n_tr[1:], fill=(4, 6, 10))
    draw_curve(d, n_l1 + n_l2[1:], moon_col, 1.75)
    draw_curve(d, n_tr, wing_col, 1.25)
    # Covert inner camber stroke
    cov = quad_pts(op(0.6, 0.8), op(lerp(0.6, n_wx - 1.4, 0.55), lerp(0.8, n_wy, 0.55)),
                   op(lerp(n_wx, n_tx, 0.55) - 1.2, lerp(n_wy, n_ty, 0.55)), 8)
    draw_curve(d, cov, dim_rgb(sec_col, 0.82), 1.0)
    # 3 separated slotted owl primary feathers fanning off wingtip
    td = -1.0 if n_ty < 0.0 else 1.0
    for dy0, dx1, dy1 in ((0.0, -4.2, td * 1.4), (-td * 1.2, -3.6, -td * 0.8), (-td * 2.4, -2.6, -td * 3.0)):
        p0, p1 = op(n_tx + 1.0, n_ty + dy0), op(n_tx + dx1, n_ty + dy1)
        draw_seg(d, p0[0], p0[1], p1[0], p1[1], moon_col, 1.08)


# ---------------------------------------------------------------------------
# Clean Modern Typography Overlay ("Finding You" OLED Matte Pill + Short Lines)
# ---------------------------------------------------------------------------
def pick_beat(t: float, beats):
    for t0, t1, t2, t3, hook, s_delay, sub in beats:
        if t0 <= t <= t3:
            ha = base.smooth_window(t, t0, t1, t2, t3)
            sa = base.smooth_window(t, t0 + s_delay, t1 + s_delay, t2, t3) if sub else 0.0
            return hook, ha, sub, sa
    return None, 0.0, None, 0.0


def compose_overlay(img: Image.Image, ov: Image.Image, ep: int, t: float, dur: float,
                    hook_txt, hook_a, sub_txt, sub_a, cta_txt, cta_a):
    od = ImageDraw.Draw(ov, "RGBA")
    th = EPISODE_THEMES[ep]

    # Top sleek matte OLED Episode Pill (exact Finding You clean framing!)
    badge = f"PIXEL BONE  •  PART {ep} OF 5  •  {EPISODE_TITLES[ep].upper()}"
    bbox = od.textbbox((0, 0), badge, font=F_EP_BADGE)
    bw = bbox[2] - bbox[0]
    pw = bw + 60
    px0 = (W - pw) // 2
    py0 = 132
    od.rounded_rectangle((px0, py0, px0 + pw, py0 + 56), radius=28,
                         fill=(8, 10, 14, 186), outline=rgba(th["pill_edge"], 135), width=2)
    base.draw_centered_text(od, py0 + 13, badge, F_EP_BADGE, (236, 240, 246, 232))

    # Poetic center-upper text beats (cleanly framed in the serene midnight sky above camp!)
    hook_y = 435
    sub_y = 512
    if hook_txt and hook_a > 0.02:
        a = int(248 * hook_a)
        base.draw_centered_text(od, hook_y + 3, hook_txt, F_HOOK, (0, 0, 0, int(170 * hook_a)))
        base.draw_centered_text(od, hook_y, hook_txt, F_HOOK, (250, 248, 242, a))
    if sub_txt and sub_a > 0.02:
        a = int(238 * sub_a)
        base.draw_centered_text(od, sub_y + 2, sub_txt, F_SUB, (0, 0, 0, int(155 * sub_a)))
        base.draw_centered_text(od, sub_y, sub_txt, F_SUB, (226, 232, 242, a))

    # Subtle bottom-safe CTA above ground margin
    if cta_txt and cta_a > 0.02:
        a = int(238 * cta_a)
        base.draw_centered_text(od, 1665 + 2, cta_txt, F_CTA, (0, 0, 0, int(155 * cta_a)))
        base.draw_centered_text(od, 1665, cta_txt, F_CTA, rgba(th["fire_inner"], a))

    # Smooth pure-#000000 OLED fade-in & fade-out
    fade = 1.0
    if t < 0.85:
        fade = t / 0.85
    elif t > dur - 1.10:
        fade = max(0.0, (dur - t) / 1.10)
    if fade < 0.995:
        od.rectangle((0, 0, W, H), fill=(0, 0, 0, int(255 * (1.0 - fade))))

    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")


# ---------------------------------------------------------------------------
# 5-Episode Narrative & Scene Definitions
# ---------------------------------------------------------------------------
def build_episode(ep: int):
    ground_base_y = WORLD_H * 0.77
    hero_x = WORLD_W * 0.5 - 34.5
    fire_x = WORLD_W * 0.5 + 29.0
    sword_x = fire_x + 43.0
    hero_y = ground_surface_y(hero_x, ground_base_y, ep) - 9.0
    fire_y = ground_surface_y(fire_x, ground_base_y, ep) - 3.0
    sword_y = ground_surface_y(sword_x, ground_base_y, ep) + 2.0
    th = EPISODE_THEMES[ep]

    if ep == 1:
        dur = 17.0
        preview_t = 9.0
        beats = [
            (0.90, 1.75, 5.40, 6.20, "I have found this to be true.", 0.85, "I made many mistakes in the past."),
            (6.50, 7.35, 10.90, 11.70, "I could hate myself for that.", 0.0, None),
            (12.00, 12.85, 15.60, 16.40, "Heavy armor. Long road.", 0.65, "The night listens without judging."),
        ]
        cta = "Part 2 — The Fire of Forgiveness  →"
    elif ep == 2:
        dur = 17.0
        preview_t = 9.2
        beats = [
            (0.90, 1.75, 5.20, 6.00, "Carrying old ash keeps the night cold.", 0.0, None),
            (6.40, 7.25, 11.20, 12.00, "I discovered forgiveness.", 0.75, "And it freed me."),
            (12.25, 13.10, 15.60, 16.40, "Let the past burn into warmth.", 0.0, None),
        ]
        cta = "Part 3 — Forever Wisdom  →"
    elif ep == 3:
        dur = 17.0
        preview_t = 9.0
        beats = [
            (0.90, 1.75, 5.20, 6.00, "Beyond regret, the night goes quiet.", 0.0, None),
            (6.30, 7.15, 11.20, 12.00, "I discovered forever wisdom", 0.70, "and truth."),
            (12.25, 13.10, 15.60, 16.40, "Not one scar was wasted.", 0.0, None),
        ]
        cta = "Part 4 — Until I Leave This Earth  →"
    elif ep == 4:
        dur = 17.0
        preview_t = 8.8
        beats = [
            (0.90, 1.75, 5.40, 6.20, "I keep going.", 0.75, "Until I leave this earth."),
            (6.50, 7.35, 11.30, 12.10, "And after this earth,", 0.75, "I will be in forever."),
            (12.35, 13.20, 15.60, 16.40, "The stars were never far.", 0.0, None),
        ]
        cta = "Part 5 — What I Am Is the Present  →"
    else:
        dur = 19.0
        preview_t = 10.2
        beats = [
            (1.00, 1.85, 5.80, 6.65, "Not the mistakes behind me.", 0.85, "Not the road still ahead."),
            (7.00, 7.90, 12.40, 13.30, "What I am", 0.80, "is the present."),
            (13.65, 14.55, 17.55, 18.40, "Here by the fire.", 0.75, "Free. Awake. Whole."),
        ]
        cta = "Pixel Bone  •  Save for a quiet night ↺"

    def frame_fn(t: float):
        img = get_sky_base(ep)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        od = ImageDraw.Draw(ov, "RGBA")

        flicker = 0.92 + 0.045 * math.sin(t * 4.4) + 0.030 * math.sin(t * 7.8 + 1.1)
        draw_stars_and_crescent_moon(d, od, ep, t, th)

        # Shooting star streaking across deep OLED sky in Ep 04 & Ep 05!
        if ep in (4, 5):
            ss_t0 = 6.2 if ep == 4 else 11.4
            if ss_t0 <= t <= ss_t0 + 0.90:
                u = (t - ss_t0) / 0.90
                sx1 = lerp(WORLD_W * 0.20, WORLD_W * 0.72, u)
                sy1 = lerp(WORLD_H * 0.09, WORLD_H * 0.24, u)
                sx0, sy0 = sx1 - 32.0, sy1 - 10.0
                a = int(245 * math.sin(u * math.pi))
                draw_seg(od, sx0, sy0, sx1, sy1, (255, 246, 214, a), 1.7)
                r = px(2.0)
                od.ellipse((px(sx1) - r, px(sy1) - r, px(sx1) + r, px(sy1) + r), fill=(255, 255, 255, a))

        draw_forest_and_landmark(d, ep, t, ground_base_y, th)
        draw_ground_and_grass(d, ep, t, ground_base_y, fire_x, th)
        draw_sitting_log_and_gear(d, od, hero_x, hero_y, t, th, flicker)
        draw_pierced_sword(d, sword_x, sword_y, t, th, flicker)

        # Episode-specific fire intensity & Marrow living camp performance!
        fire_int = 1.0
        tossed_log_pos = None
        if ep == 1:
            # Low reflective embers -> Marrow starts bowed heavy, then slowly lifts visor toward distant wolf howl
            fire_int = 0.84
            lift = smoothstep((t - 4.0) / 3.2)
            head_tilt = lerp(16.0, -4.0, lift)
            draw_marrow_hero(d, od, ep, hero_x, hero_y, t, th, flicker,
                             pose="HEAVY_GAZE", seat_blend=0.0, head_tilt=head_tilt,
                             look_x=lerp(0.6, 0.35, lift), look_y=lerp(0.45, -0.15, lift))
        elif ep == 2:
            # Firewood toss at t=5.7..6.45s -> bonfire blooms warmly from 0.88 -> 1.38 -> settles at 1.15!
            if t < 5.75:
                fire_int = 0.88
                wind = smoothstep((t - 3.8) / 1.8)
                draw_marrow_hero(d, od, ep, hero_x, hero_y, t, th, flicker,
                                 pose="ADD_WOOD", seat_blend=0.0, head_tilt=8.0,
                                 look_x=0.72, look_y=0.20, wood_wind=wind, holding_wood=True)
            else:
                if t <= 6.48:
                    u = (t - 5.75) / 0.73
                    lx_t = lerp(hero_x + 24.0, fire_x, u)
                    ly_t = lerp(hero_y - 22.0, fire_y - 2.0, u) - math.sin(u * math.pi) * 24.0
                    tossed_log_pos = (lx_t, ly_t, u * 165.0)
                    fire_int = 0.90
                else:
                    surge = math.exp(-(t - 6.48) * 0.42)
                    fire_int = 1.08 + 0.36 * surge
                draw_marrow_hero(d, od, ep, hero_x, hero_y, t, th, flicker,
                                 pose="WARM_HANDS", seat_blend=0.0, head_tilt=3.0 + math.sin(t) * 2.0,
                                 look_x=0.65, look_y=0.16)
        elif ep == 3:
            # Lounging comfortably BELOW the log reading luminous book (smooth glowing page turn at t=7.5..8.5s!)
            fire_int = 1.02
            pg = (t - 7.5) / 1.0 if 7.5 <= t <= 8.5 else 0.0
            draw_marrow_hero(d, od, ep, hero_x, hero_y, t, th, flicker,
                             pose="READ_BOOK", seat_blend=1.0, head_tilt=12.0,
                             look_x=0.45 + math.sin(t * 1.4) * 0.18, look_y=0.42, page_prog=pg)
        elif ep == 4:
            # Seated on log holding glowing amber tankard, gazing serenely up at crescent moon & shooting star!
            fire_int = 1.04
            gaze_u = smoothstep((t - 1.2) / 2.2)
            draw_marrow_hero(d, od, ep, hero_x, hero_y, t, th, flicker,
                             pose="GAZE_MOON", seat_blend=0.0, head_tilt=lerp(2.0, -19.0, gaze_u),
                             look_x=0.58, look_y=lerp(0.05, -0.68, gaze_u))
        else:
            # Ep 05 ("What I Am Is the Present"): Gently strumming golden harp beside mirror-lake bonfire!
            fire_int = 1.12
            r_hand = draw_marrow_hero(d, od, ep, hero_x, hero_y, t, th, flicker,
                                      pose="PLAY_HARP", seat_blend=0.0,
                                      head_tilt=math.sin(t * 1.1) * 4.5 - 3.0,
                                      look_x=0.48, look_y=-0.08, harp_phase=t * 3.0)
            # Luminous floating golden harp motes drifting gently upward
            for mi in range(5):
                mu = ((t * 0.38 + mi * 0.21) % 1.0)
                mx_h = r_hand[0] + math.sin(t * 2.4 + mi * 1.8) * 6.0 + mu * 10.0
                my_h = r_hand[1] - 6.0 - mu * 38.0
                ma = int(math.sin(mu * math.pi) * 230)
                rr = px(2.3)
                od.ellipse((px(mx_h) - rr * 2.2, px(my_h) - rr * 2.2, px(mx_h) + rr * 2.2, px(my_h) + rr * 2.2),
                           fill=(255, 226, 146, ma // 3))
                draw_seg(od, mx_h - 2.2, my_h, mx_h + 2.2, my_h, (255, 244, 204, ma), 1.2)
                draw_seg(od, mx_h, my_h - 2.2, mx_h, my_h + 2.2, (255, 244, 204, ma), 1.2)

        # Draw spinning tossed log if airborne in Ep 02!
        if tossed_log_pos is not None:
            tx_l, ty_l, rot_l = tossed_log_pos
            p0 = rot_pt(tx_l - 7.5, ty_l, tx_l, ty_l, rot_l)
            p1 = rot_pt(tx_l + 7.5, ty_l, tx_l, ty_l, rot_l)
            draw_seg(d, p0[0], p0[1], p1[0], p1[1], (194, 142, 98), 4.8)
            draw_seg(d, p0[0], p0[1], p1[0], p1[1], th["fire_inner"], 1.5)

        draw_flowing_bonfire(d, od, fire_x, fire_y, t, th, fire_int, flicker)

        # Majestic Broad-Winged Nocturnal Owl cruising serenely across the moonlit sky (all episodes!)
        # Slow silent wingbeats alternating with long outstretched soaring glides + gentle lift bob!
        owl_u = (t + (ep * 1.4)) / (dur + 2.0)
        if ep % 2 == 1:
            ox = lerp(-26.0, WORLD_W + 30.0, owl_u)
            dir_x = 1.0
        else:
            ox = lerp(WORLD_W + 26.0, -30.0, owl_u)
            dir_x = -1.0
        glide_wave = 0.5 + 0.5 * math.sin(t * 0.72 + ep)
        g_blend = smoothstep((glide_wave - 0.35) / 0.30)
        w_phase = t * 4.5 + ep * 1.1
        wing_lift = (1.0 - g_blend) * (-math.cos(w_phase) * 2.6)
        oy = WORLD_H * (0.40 + 0.015 * (ep % 3)) + math.sin(t * 0.52 + ep) * 12.0 + wing_lift
        bank = math.cos(t * 0.52 + ep) * 7.5 * dir_x
        draw_broad_winged_owl(d, od, ox, oy, dir_x, bank, w_phase, g_blend, th)

        # Drifting autumn ember-leaves in Ep 03 (Whispering Shrine Woods)
        if ep == 3:
            for li in range(8):
                lu = ((t * 0.14 + li * 0.13) % 1.0)
                lx_f = (li * 43.0 + t * 14.0 + math.sin(t * 1.8 + li) * 12.0) % WORLD_W
                ly_f = lerp(WORLD_H * 0.12, ground_base_y, lu)
                lr = px(2.6)
                od.ellipse((px(lx_f) - lr, px(ly_f) - lr * 0.5, px(lx_f) + lr, px(ly_f) + lr * 0.5),
                           fill=(232, 146, 76, int(190 * math.sin(lu * math.pi))))

        # Nocturnal golden & silver-blue fireflies dancing organically across the clearing!
        ff_count = 11 if ep == 1 else (18 if ep == 5 else 14)
        vol2.draw_magic_fireflies(od, t, rgb=th["firefly_a"], count=ff_count, allow_sky=True, seed=900 + ep * 17)
        vol2.draw_magic_fireflies(od, t, rgb=th["firefly_b"], count=ff_count // 2, allow_sky=True, seed=950 + ep * 17)

        h_txt, h_a, s_txt, s_a = pick_beat(t, beats)
        cta_a = base.smooth_window(t, dur - 4.0, dur - 3.1, dur - 1.3, dur - 0.6)
        return compose_overlay(img, ov, ep, t, dur, h_txt, h_a, s_txt, s_a, cta, cta_a)

    return dur, preview_t, frame_fn


def render_episode(ep: int):
    dur, preview_t, frame_fn = build_episode(ep)
    filename = f"What I Am Is the Present - Episode {ep:02d}.mp4"
    mp4_path = OUT_DIR / filename
    wav_path = OUT_DIR / f".tmp_present_{ep:02d}.wav"

    synthesize_night_soundscape(wav_path, dur, ep, seed=8100 + ep * 43)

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
    total_frames = int(round(dur * FPS))
    preview_idx = int(round(preview_t * FPS))

    for fi in range(total_frames):
        t = fi / FPS
        frame = frame_fn(t)
        if fi == preview_idx:
            frame.save(PREVIEW_DIR / f"episode_{ep:02d}.jpg", quality=92)
        proc.stdin.write(frame.tobytes())

    proc.stdin.close()
    rc = proc.wait()
    if wav_path.exists():
        wav_path.unlink()
    if rc != 0:
        raise RuntimeError(f"ffmpeg failed on Episode {ep:02d} (exit {rc})")
    return ep, mp4_path.name, mp4_path.stat().st_size


def main():
    print("Rendering 5-episode Pixel Bone nocturnal anthology: 'What I Am Is the Present'...")
    with concurrent.futures.ProcessPoolExecutor(max_workers=5) as ex:
        futs = [ex.submit(render_episode, ep) for ep in range(1, 6)]
        for fut in concurrent.futures.as_completed(futs):
            ep, name, size = fut.result()
            print(f"  [OK] Ep {ep:02d} ({EPISODE_TITLES[ep]}): {name} ({size / 1024:.0f} KB)")
    print("All 5 Pixel Bone episodes rendered cleanly.")


if __name__ == "__main__":
    main()
