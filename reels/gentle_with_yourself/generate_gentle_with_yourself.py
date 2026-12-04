#!/usr/bin/env python3
"""
Generate Pixel Pond — 5-Episode Sequential Micro-Adventure: "Be Gentle With Yourself"
Output: reels/gentle_with_yourself/Gentle With Yourself - Episode 01.mp4 .. Episode 05.mp4
Format: 1080x1920 (9:16), 30 FPS, H.264 (yuv420p) + 44.1 kHz stereo AAC

Creative Direction:
  - Core Theme: "I think the secret is to be gentle with yourself."
  - Visual Adventure: Moves seamlessly from a hectic, noisy neon-glare urban surface
    (Ep 01) -> leaving the hurry in midnight rain (Ep 02) -> sunken quiet ruins (Ep 03)
    -> moonlit open cliffs & drifting lantern (Ep 04) -> mirror-still sanctuary &
    finding yourself under starlight and fireflies (Ep 05).
  - Typography: Exact "Finding You" clean Sans-Bold / Sans-Reg font system & matte pill,
    strictly SHORT micro-lines (2-7 words per card, zero long walls of text).
  - Audio (STRICTLY ZERO BACKGROUND MUSIC): Pure evolving stereo sensory sound design
    (hectic rush -> sudden underwater exhale -> midnight rain -> deep quiet bubbles
    -> coastal breeze -> pure calm shore wash). Designed to trigger a physical exhale
    and go viral organically without pop music or chaotic editing.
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
MELANCHOLY_DIR = REELS_ROOT / "melancholy_tide"
for p in (REELS_ROOT, MELANCHOLY_DIR):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import generate_reels as base
import generate_reels_vol2 as vol2
import generate_reels_vol3_heroism as vol3
import generate_melancholy_tide as mt

W, H, FPS, SR = base.W, base.H, base.FPS, base.SR
UNIT_SCALE, WORLD_W, WORLD_H, WATER_Y = base.UNIT_SCALE, base.WORLD_W, base.WORLD_H, base.WATER_Y
px = base.px
hex_rgb = base.hex_rgb
blend = base.blend
surface_wave_y = base.surface_wave_y
draw_round_line = base.draw_round_line

OUT_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else SERIES_DIR
OUT_DIR.mkdir(parents=True, exist_ok=True)
PREVIEW_DIR = OUT_DIR / "previews"
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

# Exact "Finding You" typography system (clean, modern, zero long texts)
F_EP_BADGE = base.load_font(base.SANS_BOLD, 26)
F_HOOK = base.F_HOOK      # SANS_BOLD 50
F_SUB = base.F_SUB        # SANS_REG 34
F_CTA = base.F_CTA        # SANS_BOLD 36

# Consistent Protagonist Cast (transforms subtly as it finds calm)
HERO_TENSE = ("betta", hex_rgb(0x74E4FF), hex_rgb(0xB8F4FF), hex_rgb(0xFFFFFF), 52.0, 20.0, 3)
HERO_CALM = ("betta", hex_rgb(0x8CC8FF), hex_rgb(0xE8F6FF), hex_rgb(0xFFF3D4), 56.0, 21.5, 3)
HERO_RADIANT = ("betta", hex_rgb(0xC2E4FF), hex_rgb(0xFFE09E), hex_rgb(0xFFFFFF), 60.0, 22.5, 3)
CROWD_SHADOW_A = ("sleek", hex_rgb(0x526478), hex_rgb(0x364454), hex_rgb(0x889EB4), 30.0, 11.0, 2)
CROWD_SHADOW_B = ("sleek", hex_rgb(0x705868), hex_rgb(0x4A3A48), hex_rgb(0xB490A4), 27.0, 10.5, 2)

EPISODE_TITLES = {
    1: "Too Much Noise",
    2: "Leave the Hurry",
    3: "Into the Quiet",
    4: "Unclench",
    5: "The Secret",
}

EPISODE_THEMES = {
    1: {
        "sky": (22, 18, 34),
        "arch": (26, 30, 44),
        "hi": (92, 118, 152),
        "bed": (9, 13, 20),
        "edge": (44, 72, 98),
        "surf": (118, 198, 232),
        "flora": (48, 92, 108),
        "pill_edge": (132, 196, 234),
    },
    2: {
        "sky": (11, 20, 32),
        "arch": (30, 44, 58),
        "hi": (106, 156, 188),
        "bed": (8, 15, 22),
        "edge": (56, 102, 134),
        "surf": (114, 188, 222),
        "flora": (56, 128, 128),
        "pill_edge": (122, 194, 224),
    },
    3: {
        "sky": (8, 22, 28),
        "arch": (26, 52, 58),
        "hi": (94, 174, 178),
        "bed": (7, 16, 19),
        "edge": (54, 122, 128),
        "surf": (108, 204, 206),
        "flora": (66, 166, 148),
        "pill_edge": (118, 212, 202),
    },
    4: {
        "sky": (12, 18, 32),
        "arch": (34, 44, 62),
        "hi": (146, 164, 196),
        "bed": (9, 13, 20),
        "edge": (82, 108, 144),
        "surf": (162, 194, 228),
        "flora": (84, 142, 166),
        "pill_edge": (196, 206, 232),
    },
    5: {
        "sky": (9, 15, 26),
        "arch": (38, 28, 34),
        "hi": (198, 166, 132),
        "bed": (7, 11, 16),
        "edge": (108, 126, 144),
        "surf": (212, 226, 240),
        "flora": (102, 158, 164),
        "pill_edge": (236, 212, 166),
    },
}


# ---------------------------------------------------------------------------
# Pure Non-Musical Sensory Sound Design (ZERO BACKGROUND MUSIC!)
# ---------------------------------------------------------------------------
def synthesize_adventure_foley(wav_path: Path, dur_sec: float, mode: str, seed: int = 5001):
    """Pure natural / environmental stereo audio (zero music, zero instruments)."""
    rng = np.random.default_rng(seed)
    n = int(dur_sec * SR)
    t = np.arange(n, dtype=np.float64) / SR
    freqs = np.fft.rfftfreq(n, 1.0 / SR)

    wn_l = rng.standard_normal(n)
    wn_r = rng.standard_normal(n)
    fl = np.fft.rfft(wn_l)
    fr = np.fft.rfft(wn_r)

    def band(f_lo, f_hi):
        filt = (1.0 / (1.0 + (freqs / f_hi) ** 2)) * (freqs / (freqs + f_lo))
        l = np.fft.irfft(fl * filt, n=n)
        r = np.fft.irfft(fr * filt, n=n)
        l /= max(np.std(l), 1e-6)
        r /= max(np.std(r), 1e-6)
        return l, r

    deep_l, deep_r = band(22.0, 125.0)
    wash_l, wash_r = band(95.0, 520.0)
    air_l, air_r = band(480.0, 2100.0)

    def add_droplet(out_l, out_r, dt_s, f_min=580.0, f_max=1150.0, amp=0.022):
        s0 = int(dt_s * SR)
        dlen = min(int(0.08 * SR), n - s0)
        if s0 < 0 or dlen <= 16:
            return
        tt = np.arange(dlen, dtype=np.float64) / SR
        f0 = rng.uniform(f_min, f_max)
        chirp = f0 * (1.0 + 0.52 * (tt / 0.08))
        sig = np.sin(2.0 * math.pi * chirp * tt) * np.exp(-42.0 * tt) * amp
        pan = rng.uniform(-0.55, 0.55)
        out_l[s0 : s0 + dlen] += sig * (0.5 - 0.36 * pan)
        out_r[s0 : s0 + dlen] += sig * (0.5 + 0.36 * pan)

    def add_bubble(out_l, out_r, dt_s, amp=0.024):
        s0 = int(dt_s * SR)
        dlen = min(int(0.065 * SR), n - s0)
        if s0 < 0 or dlen <= 16:
            return
        tt = np.arange(dlen, dtype=np.float64) / SR
        f0 = rng.uniform(320.0, 540.0)
        chirp = f0 * np.exp(4.8 * tt)
        sig = np.sin(2.0 * math.pi * chirp * tt) * np.exp(-52.0 * tt) * amp
        pan = rng.uniform(-0.5, 0.5)
        out_l[s0 : s0 + dlen] += sig * (0.5 - 0.35 * pan)
        out_r[s0 : s0 + dlen] += sig * (0.5 + 0.35 * pan)

    if mode == "hectic_to_quiet":
        # Viral sensory contrast: 0..4.2s muffled hectic city-rain/rush + muted hurried tick pulse,
        # then at 4.2s an audible underwater dive-drop into deep quiet stillness!
        hectic_env = np.clip((4.7 - t) / 1.15, 0.0, 1.0) ** 1.35
        calm_env = np.clip((t - 3.9) / 1.4, 0.0, 1.0) ** 1.25

        # Subtle restless rush (busy air + fast choppy surface ripple)
        chop = 0.72 + 0.28 * np.sin(2.0 * math.pi * 2.4 * t)
        busy_l = (wash_l * 0.24 * chop + air_l * 0.145) * hectic_env
        busy_r = (wash_r * 0.24 * chop + air_r * 0.145) * hectic_env

        # Soft muted non-musical hurried pulse (like distant traffic/clock hurry) fading out by 4.3s
        pulse_l = np.zeros(n, dtype=np.float64)
        pulse_r = np.zeros(n, dtype=np.float64)
        p_t = 0.25
        while p_t < 4.1:
            s0 = int(p_t * SR)
            plen = min(int(0.045 * SR), n - s0)
            if plen > 16:
                tt = np.arange(plen, dtype=np.float64) / SR
                fade = max(0.0, (4.2 - p_t) / 4.2)
                # Filtered thud transient (pure percussive noise, zero musical pitch)
                thud = np.sin(2.0 * math.pi * (88.0 - 25.0 * tt / 0.045) * tt) * np.exp(-75.0 * tt) * 0.095 * fade
                pulse_l[s0 : s0 + plen] += thud
                pulse_r[s0 : s0 + plen] += thud
            p_t += 0.42

        # Dive transition breath/whoosh centered at t = 4.25s (the physical exhale!)
        dive_env = np.exp(-0.5 * ((t - 4.25) / 0.42) ** 2)
        dive_l = deep_l * 0.24 * dive_env + wash_l * 0.10 * dive_env
        dive_r = deep_r * 0.24 * dive_env + wash_r * 0.10 * dive_env

        # Deep quiet underwater serenity after the dive
        swell = 0.55 + 0.45 * (0.5 - 0.5 * np.cos(2.0 * math.pi * (t - 4.0) / 8.8))
        quiet_l = (deep_l * 0.21 * swell + wash_l * 0.042) * calm_env
        quiet_r = (deep_r * 0.21 * swell + wash_r * 0.042) * calm_env

        out_l = busy_l + pulse_l + dive_l + quiet_l
        out_r = busy_r + pulse_r + dive_r + quiet_r

        # Gentle underwater bubbles during dive & 3 calm droplets in the quiet second half
        for bt in (4.15, 4.48, 4.92, 6.4, 9.8, 12.1):
            add_bubble(out_l, out_r, bt, amp=0.025)
        for dt_s in (6.8, 10.6, 13.0):
            add_droplet(out_l, out_r, dt_s, amp=0.020)

    elif mode == "night_rain":
        # Ep 02: Soft steady midnight rain on dark water + slow receding harbor swell
        rn_l = rng.standard_normal(n)
        rn_r = rng.standard_normal(n)
        rain_f = (1.0 / (1.0 + (freqs / 2600.0) ** 2)) * (freqs / (freqs + 440.0))
        r_l = np.fft.irfft(np.fft.rfft(rn_l) * rain_f, n=n)
        r_r = np.fft.irfft(np.fft.rfft(rn_r) * rain_f, n=n)
        r_l /= max(np.std(r_l), 1e-6)
        r_r /= max(np.std(r_r), 1e-6)

        swell_l = 0.45 + 0.55 * (0.5 - 0.5 * np.cos(2.0 * math.pi * t / 10.2))
        swell_r = 0.45 + 0.55 * (0.5 - 0.5 * np.cos(2.0 * math.pi * (t / 10.2 + 0.14)))
        out_l = deep_l * 0.22 * swell_l + wash_l * 0.11 * swell_l + r_l * 0.115
        out_r = deep_r * 0.22 * swell_r + wash_r * 0.11 * swell_r + r_r * 0.115

        # Crisp scattered rain-ring drops
        for dt_s in np.linspace(1.1, dur_sec - 1.3, 13):
            add_droplet(out_l, out_r, dt_s + rng.uniform(-0.25, 0.25), 620.0, 1280.0, amp=rng.uniform(0.015, 0.026))

    elif mode == "deep_quiet":
        # Ep 03: Spacious underwater sanctuary current + gentle rising bubbles
        sw_l = 0.48 + 0.52 * (0.5 - 0.5 * np.cos(2.0 * math.pi * t / 11.4))
        sw_r = 0.48 + 0.52 * (0.5 - 0.5 * np.cos(2.0 * math.pi * (t / 11.4 + 0.16)))
        out_l = deep_l * 0.26 * sw_l + wash_l * 0.085 * (sw_l ** 1.4) + air_l * 0.022
        out_r = deep_r * 0.26 * sw_r + wash_r * 0.085 * (sw_r ** 1.4) + air_r * 0.022
        for bt in (1.9, 3.8, 6.2, 8.7, 11.4, 13.8):
            add_bubble(out_l, out_r, bt, amp=0.024)
        for dt_s in (4.9, 9.6, 13.1):
            add_droplet(out_l, out_r, dt_s, 520.0, 960.0, amp=0.019)

    elif mode == "coastal_breeze":
        # Ep 04: Open night breeze across coastal cliffs + slow shore wave swell
        sw_l = 0.40 + 0.60 * (0.5 - 0.5 * np.cos(2.0 * math.pi * (t / 10.6 + 0.10)))
        sw_r = 0.40 + 0.60 * (0.5 - 0.5 * np.cos(2.0 * math.pi * (t / 10.6 + 0.24)))
        breeze = 0.55 + 0.45 * np.sin(2.0 * math.pi * t / 7.8)
        out_l = deep_l * 0.25 * sw_l + wash_l * 0.145 * (sw_l ** 1.65) + air_l * 0.045 * breeze
        out_r = deep_r * 0.25 * sw_r + wash_r * 0.145 * (sw_r ** 1.65) + air_r * 0.045 * breeze
        for dt_s in (2.6, 6.9, 10.8, 13.9):
            add_droplet(out_l, out_r, dt_s, 560.0, 1040.0, amp=0.020)

    else:
        # Ep 05 ("still_shore"): Ultra-pure calm ocean shore breath + gentle mirror water droplets
        sw_l = 0.38 + 0.62 * (0.5 - 0.5 * np.cos(2.0 * math.pi * (t / 12.2 + 0.12)))
        sw_r = 0.38 + 0.62 * (0.5 - 0.5 * np.cos(2.0 * math.pi * (t / 12.2 + 0.26)))
        out_l = deep_l * 0.27 * sw_l + wash_l * 0.155 * (sw_l ** 1.75) + air_l * 0.036 * (sw_l ** 2.0)
        out_r = deep_r * 0.27 * sw_r + wash_r * 0.155 * (sw_r ** 1.75) + air_r * 0.036 * (sw_r ** 2.0)
        for dt_s in (2.4, 5.8, 9.4, 12.6, 15.1):
            add_droplet(out_l, out_r, dt_s, 580.0, 1080.0, amp=0.021)

    fi = int((0.35 if mode == "hectic_to_quiet" else 1.0) * SR)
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
# 5 Bespoke Progression Backdrops (Hectic Urban Surface -> Still Sanctuary)
# ---------------------------------------------------------------------------
_BG_CACHE = {}


def get_adventure_backdrop(ep_num: int):
    if ep_num in _BG_CACHE:
        return _BG_CACHE[ep_num].copy()

    th = EPISODE_THEMES[ep_num]
    arr = np.zeros((H, W, 3), dtype=np.uint8)
    grad_h = int(H * 0.34)
    g = np.linspace(0.0, 1.0, grad_h)[:, None]
    top = np.array(th["sky"], dtype=np.float32)[None, :]
    arr[:grad_h, :, :] = (top * (1.0 - g) ** 1.25).astype(np.uint8)[:, None, :]

    img = Image.fromarray(arr, mode="RGB")
    d = ImageDraw.Draw(img)
    arch, hi, bed, edge = th["arch"], th["hi"], th["bed"], th["edge"]
    wl = px(WATER_Y)

    if ep_num == 1:
        # Crowded Urban Skyline silhouettes rising above the surface (hectic world above)
        towers = [
            (0, 36, 128), (32, 66, 168), (62, 102, 108), (96, 134, 186),
            (130, 168, 136), (164, 206, 174), (202, 238, 124), (234, 276, 162), (272, 320, 140),
        ]
        for x0, x1, h_px in towers:
            d.rectangle((px(x0), wl - h_px, px(x1), wl + 2), fill=arch, outline=blend(arch, hi, 0.35), width=2)
            # Tiny hectic city window grid dots
            for wy in range(int(wl - h_px + 14), int(wl - 14), 18):
                for wx in range(int(px(x0) + 10), int(px(x1) - 10), 18):
                    if ((wx * 7 + wy * 13) % 5) != 0:
                        wcol = (195, 160, 120) if ((wx + wy) % 3 == 0) else (120, 175, 210)
                        d.rectangle((wx, wy, wx + 6, wy + 8), fill=blend(arch, wcol, 0.55))

    elif ep_num == 2:
        # Midnight Timber Harbor Pier receding on left (leaving the rush behind)
        deck_y = px(WATER_Y - 12)
        d.rectangle((0, deck_y - 10, px(128), deck_y + 2), fill=arch, outline=hi, width=2)
        for px_u in (22, 64, 106):
            d.rectangle((px(px_u - 5), deck_y, px(px_u + 5), px(WORLD_H - 22)), fill=blend(bed, arch, 0.52), outline=arch, width=2)
            draw_round_line(d, px(px_u - 5), deck_y, px(px_u - 5), px(WORLD_H - 28), 3.0, hi)
        draw_round_line(d, px(22), px(WATER_Y + 34), px(64), px(WATER_Y + 84), 3.8, arch)
        draw_round_line(d, px(64), px(WATER_Y + 84), px(106), px(WATER_Y + 34), 3.8, arch)
        # Hanging lantern arm on pier edge
        draw_round_line(d, px(106), deck_y - 10, px(106), deck_y - 44, 4.5, hi)
        draw_round_line(d, px(106), deck_y - 44, px(128), deck_y - 44, 4.5, hi)

    elif ep_num == 3:
        # Sunken Quiet Ancient Stone Columns & Mossy Arch
        for cx, ch, broken in [(42, 180, False), (92, 134, True), (228, 146, True), (278, 188, False)]:
            y_bot = px(WORLD_H - 26)
            y_top = y_bot - px(ch)
            d.rectangle((px(cx - 10), y_top, px(cx + 10), y_bot), fill=blend(bed, arch, 0.42), outline=arch, width=2)
            draw_round_line(d, px(cx - 4), y_top + 12, px(cx - 4), y_bot - 12, 2.2, hi)
            draw_round_line(d, px(cx + 4), y_top + 12, px(cx + 4), y_bot - 12, 2.2, hi)
            if not broken:
                d.rectangle((px(cx - 15), y_top - 10, px(cx + 15), y_top + 4), fill=arch, outline=hi, width=2)
        draw_round_line(d, px(27), px(WORLD_H - 212), px(106), px(WORLD_H - 212), 4.8, hi)

    elif ep_num == 4:
        # Open Moonlit Coastal Stone Cliffs on left horizon -> vast breathing space
        slab = [
            (0, wl + 2), (0, wl - 165), (px(50), wl - 165),
            (px(58), wl - 104), (px(94), wl - 104),
            (px(104), wl - 44), (px(134), wl - 44), (px(142), wl + 2),
        ]
        d.polygon(slab, fill=arch, outline=hi)
        draw_round_line(d, 0, wl - 165, px(50), wl - 165, 3.8, hi)
        draw_round_line(d, px(58), wl - 104, px(94), wl - 104, 3.8, hi)
        draw_round_line(d, px(104), wl - 44, px(134), wl - 44, 3.8, hi)
        sub = [(0, wl + 4), (px(142), wl + 4), (px(86), px(295)), (px(38), px(420)), (0, px(445))]
        d.polygon(sub, fill=blend((0, 0, 0), arch, 0.34), outline=arch)

    elif ep_num == 5:
        # Pure Still Sanctuary: Serene distant Torii Gate cleanly beneath the moonlit sky
        for tx in (118, 202):
            d.rectangle((px(tx - 4.0), wl - 92, px(tx + 4.0), wl + 2), fill=arch, outline=hi, width=2)
            d.rectangle((px(tx - 3.2), wl + 4, px(tx + 3.2), wl + 64), fill=blend((0, 0, 0), arch, 0.30))
        d.polygon(
            [(px(90), wl - 96), (px(160), wl - 86), (px(230), wl - 96),
             (px(225), wl - 83), (px(160), wl - 76), (px(95), wl - 83)],
            fill=arch, outline=hi,
        )
        d.rectangle((px(102), wl - 66, px(218), wl - 58), fill=arch, outline=hi, width=2)
        d.rectangle((px(155), wl - 82, px(165), wl - 64), fill=hi)

    # Contoured seabed
    pts = [(0, H)]
    for i in range(41):
        xu = WORLD_W * (i / 40.0)
        yu = WORLD_H - 34.0 - 10.0 * math.sin((i / 40.0) * math.pi + ep_num * 0.65)
        pts.append((px(xu), px(yu)))
    pts.append((W, H))
    d.polygon(pts, fill=bed)
    d.line(pts[1:-1], fill=edge, width=4)

    _BG_CACHE[ep_num] = img
    return img.copy()


def draw_water_flora_and_motes(d, ep_num: int, t: float, choppiness: float = 1.0):
    th = EPISODE_THEMES[ep_num]
    surf, flora = th["surf"], th["flora"]
    pts = []
    for i in range(57):
        xu = WORLD_W * (i / 56.0)
        wy = surface_wave_y(xu, t)
        if choppiness > 1.01:
            wy += math.sin(xu * 0.14 + t * 5.8) * 2.2 * (choppiness - 1.0)
        pts.append((px(xu), px(wy)))
    d.line(pts, fill=surf, width=5)

    reeds = [22, 46, 272, 296] if ep_num != 3 else [132, 188]
    for idx, rx in enumerate(reeds):
        by = WORLD_H - 34.0 - 10.0 * math.sin((rx / WORLD_W) * math.pi + ep_num * 0.65)
        rh = 40.0 + (idx % 3) * 14.0
        sway = math.sin(t * (0.9 + 0.5 * (choppiness - 1.0)) + rx * 0.08) * (6.0 * choppiness)
        mid_x = rx + sway * 0.45
        tip_x = rx + sway
        draw_round_line(d, px(rx), px(by + 4), px(mid_x), px(by - rh * 0.5), 4.0, flora)
        draw_round_line(d, px(mid_x), px(by - rh * 0.5), px(tip_x), px(by - rh), 3.2, blend(flora, (255, 255, 255), 0.32))

    # Minimal floating water motes
    for i in range(7):
        bx = (30.0 + i * 45.0 + math.sin(t * 0.55 + i * 1.9) * 11.0) % WORLD_W
        by = WORLD_H - 42.0 - ((t * (13.0 + (i % 3) * 4.0) + i * 73.0) % (WORLD_H - WATER_Y - 48.0))
        r = 1.9 + (i % 2) * 1.3
        d.ellipse((px(bx - r), px(by - r), px(bx + r), px(by + r)), outline=surf, width=2)


# ---------------------------------------------------------------------------
# Exact "Finding You" Typography Overlay (Short, Crisp, Zero Clutter)
# ---------------------------------------------------------------------------
def draw_finding_you_overlay(
    img,
    ep_num,
    t,
    dur,
    hook_text=None,
    hook_alpha=0.0,
    sub_text=None,
    sub_alpha=0.0,
    cta_text=None,
    cta_alpha=0.0,
    magic_fn=None,
    fast_open=False,
):
    th = EPISODE_THEMES[ep_num]
    ep_title = EPISODE_TITLES[ep_num]
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)

    if magic_fn is not None:
        magic_fn(od)

    # Exact "Finding You" matte episode pill (fades in smoothly during opening 5.0s)
    badge_a = base.smooth_window(t, 0.35 if fast_open else 0.45, 1.05, 4.3, 5.2)
    if badge_a > 0.02:
        label = f"GENTLE WITH YOURSELF  •  EP {ep_num:02d} / 05  •  {ep_title.upper()}"
        bbox = od.textbbox((0, 0), label, font=F_EP_BADGE)
        tw, th_px = bbox[2] - bbox[0], bbox[3] - bbox[1]
        pw, ph = tw + 56, th_px + 24
        x0 = (W - pw) * 0.5
        y0 = 250
        pr, pg, pb = th["pill_edge"]
        od.rounded_rectangle(
            (x0, y0, x0 + pw, y0 + ph),
            radius=ph * 0.5,
            fill=(15, 18, 24, int(212 * badge_a)),
            outline=(pr, pg, pb, int(135 * badge_a)),
            width=2,
        )
        od.text((x0 + 28, y0 + (ph - th_px) * 0.5 - 3), label, font=F_EP_BADGE, fill=(228, 238, 248, int(238 * badge_a)))

    # Ultra-short punchy story text in exact "Finding You" F_HOOK / F_SUB / F_CTA
    y_after_hook = 400
    if hook_text and hook_alpha > 0.02:
        a = int(246 * hook_alpha)
        lines = base.wrap_lines(od, hook_text, F_HOOK, W - 160)
        y = 358
        for ln in lines:
            base.draw_centered_text(od, y + 3, ln, F_HOOK, (0, 0, 0, int(160 * hook_alpha)))
            base.draw_centered_text(od, y, ln, F_HOOK, (244, 247, 252, a))
            y += 64
        y_after_hook = y
    if sub_text and sub_alpha > 0.02:
        sub_y = max(448, y_after_hook + 22)
        base.draw_centered_text(od, sub_y + 2, sub_text, F_SUB, (0, 0, 0, int(140 * sub_alpha)))
        base.draw_centered_text(od, sub_y, sub_text, F_SUB, (218, 230, 242, int(242 * sub_alpha)))
    if cta_text and cta_alpha > 0.02:
        a = int(240 * cta_alpha)
        base.draw_centered_text(od, 1495 + 2, cta_text, F_CTA, (0, 0, 0, int(150 * cta_alpha)))
        base.draw_centered_text(od, 1495, cta_text, F_CTA, (238, 220, 182, a))

    # Crisp smooth fade-in & fade-out to pure #000000 OLED black
    fade_in_dur = 0.40 if fast_open else 0.80
    fade = 1.0
    if t < fade_in_dur:
        fade = t / fade_in_dur
    elif t > dur - 1.05:
        fade = max(0.0, (dur - t) / 1.05)
    if fade < 0.995:
        od.rectangle((0, 0, W, H), fill=(0, 0, 0, int(255 * (1.0 - fade))))

    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")


# ---------------------------------------------------------------------------
# Beat Timing Helper (clean 3-beat short-text cadence per episode)
# ---------------------------------------------------------------------------
def pick_beat(t, beats):
    """beats: list of (t_in, t_full, t_out_start, t_out, hook, sub_delay, sub)"""
    for t0, t1, t2, t3, hook, s_delay, sub in beats:
        if t0 <= t <= t3:
            ha = base.smooth_window(t, t0, t1, t2, t3)
            sa = base.smooth_window(t, t0 + s_delay, t1 + s_delay, t2, t3) if sub else 0.0
            return hook, ha, sub, sa
    return None, 0.0, None, 0.0


# ---------------------------------------------------------------------------
# 5-Episode Sequential Adventure Definitions
# ---------------------------------------------------------------------------
def build_episode(ep_num: int):
    # =========================================================================
    # EPISODE 01 — Too Much Noise (Hectic Neon-Glare City -> Slip Beneath)
    # =========================================================================
    if ep_num == 1:
        beats = [
            (0.35, 0.95, 3.85, 4.45, "Everything is so loud today.", 0.65, "Stop rushing for 10 seconds."),
            (4.70, 5.45, 9.00, 9.75, "Slip beneath the noise.", 0.0, None),
            (10.0, 10.8, 13.7, 14.5, "Breathe.", 0.60, "You made it out."),
        ]

        def fn(t, dur):
            # Hectic intensity drops cleanly from 1.0 (0..3.9s) to 0.0 (by 6.0s)
            hectic = max(0.0, min(1.0, (5.6 - t) / 1.9))
            calm = 1.0 - hectic
            img = get_adventure_backdrop(1)
            d = ImageDraw.Draw(img)
            draw_water_flora_and_motes(d, 1, t, choppiness=1.0 + 1.35 * hectic)

            # Crowded darting shadow-fish near the upper water during the hectic opening (clearing out!)
            if hectic > 0.03:
                for i in range(7):
                    spd = 66.0 + (i % 3) * 26.0
                    direction = 1 if (i % 2 == 0) else -1
                    fx = ((i * 58.0 + direction * t * spd) % (WORLD_W + 70.0)) - 35.0
                    # Drift upward & off-screen as calm arrives
                    fy = 132.0 + (i % 4) * 34.0 - (1.0 - hectic) * 65.0
                    spec = CROWD_SHADOW_A if (i % 2 == 0) else CROWD_SHADOW_B
                    if fy > WATER_Y + 6.0:
                        base.draw_bone_fish(d, fx, fy, float(direction), 0.0, t * 11.0 + i, 0.0, spec)

            # Protagonist: starts jittery near crowded surface, then dives calmly into open deep water
            if t < 4.2:
                hx = 152.0 + math.sin(t * 2.8) * 36.0
                hy = 204.0 + math.sin(t * 4.4) * 14.0
                hdir = math.tanh(math.cos(t * 2.8) * 1.8)
                hpitch = math.cos(t * 4.4) * 0.14
                base.draw_bone_fish(d, hx, hy, hdir, hpitch, t * 9.5, hdir * 0.25, HERO_TENSE)
            else:
                # Smooth serene dive & slow figure-8 exhale in deep quiet water
                dt_c = t - 4.2
                dive_u = min(1.0, dt_c / 2.6)
                ease = dive_u * dive_u * (3.0 - 2.0 * dive_u)
                h = base.smooth_fish_state(t, 160.0, 68.0, 355.0, 26.0, 0.24, 0.4)
                hx = 152.0 * (1.0 - ease) + h[0] * ease
                hy = 204.0 * (1.0 - ease) + h[1] * ease
                hdir = h[2]
                hpitch = 0.34 * (1.0 - ease) + h[3] * ease
                base.draw_bone_fish(d, hx, hy, hdir, hpitch, t * 4.2, h[5], HERO_CALM)

            h_txt, h_a, s_txt, s_a = pick_beat(t, beats)
            cta_a = base.smooth_window(t, 12.1, 12.9, 14.2, 14.8)

            def magic(od):
                # Flickering urban neon-glare streaks on upper water during hectic phase
                if hectic > 0.02:
                    vol3.draw_rushing_current(od, t * 1.45, hectic * 0.82, rgb=(175, 198, 255), vertical=False)
                    glare_cols = [(255, 92, 142), (255, 190, 88), (82, 224, 255)]
                    for gi in range(9):
                        gx = 24.0 + gi * 34.0 + math.sin(t * 6.5 + gi * 1.7) * 8.0
                        gy = WATER_Y + 10.0 + (gi % 3) * 16.0
                        gw = 14.0 + (gi % 2) * 10.0
                        flk = 0.55 + 0.45 * math.sin(t * 14.0 + gi * 2.3)
                        gr, gg, gb = glare_cols[gi % 3]
                        ga = int(118 * hectic * flk)
                        if ga > 4:
                            od.rounded_rectangle(
                                (px(gx - gw * 0.5), px(gy - 2.0), px(gx + gw * 0.5), px(gy + 2.0)),
                                radius=4,
                                fill=(gr, gg, gb, ga),
                            )
                # First quiet underwater moonbeam & tiny calm sparks after diving below noise
                if calm > 0.05:
                    vol2.draw_moonlight_rays(od, t, ray_rgb=(128, 212, 245), strength=calm * 0.62)
                    vol2.draw_magic_fireflies(od, t, rgb=(176, 236, 255), count=6, allow_sky=False, seed=101)

            return draw_finding_you_overlay(
                img, 1, t, dur, h_txt, h_a, s_txt, s_a,
                "Part 2 — Leave the Hurry  →", cta_a,
                magic_fn=magic, fast_open=True,
            )

        return (15.0, "hectic_to_quiet", 6.8, fn)

    # =========================================================================
    # EPISODE 02 — Leave the Hurry (Midnight Pier in Soft Rain)
    # =========================================================================
    if ep_num == 2:
        beats = [
            (0.65, 1.40, 4.70, 5.40, "Not everything needs fixing tonight.", 0.0, None),
            (5.65, 6.45, 9.80, 10.55, "Put the rush down.", 0.60, "Let the rain hold it."),
            (10.80, 11.60, 13.85, 14.60, "Just keep drifting.", 0.0, None),
        ]

        def fn(t, dur):
            img = get_adventure_backdrop(2)
            d = ImageDraw.Draw(img)
            draw_water_flora_and_motes(d, 2, t, choppiness=1.08)

            # Hero swims unhurriedly from the glowing pier on left toward open dark water on right
            u = t / dur
            hx = 68.0 + u * 188.0
            hy = 328.0 + math.sin(t * 0.72) * 24.0
            hpitch = math.cos(t * 0.72) * 0.14
            base.draw_bone_fish(d, hx, hy, 0.94, hpitch, t * 4.1, math.sin(t * 0.72) * 0.15, HERO_CALM)

            h_txt, h_a, s_txt, s_a = pick_beat(t, beats)
            cta_a = base.smooth_window(t, 12.1, 12.9, 14.2, 14.8)

            def magic(od):
                # Warm amber dock lantern hanging from the pier edge (left behind)
                lx = px(128)
                ly = px(WATER_Y - 12) - 34
                vol2.draw_glow_orb(od, lx, ly, 126.0, (255, 204, 122), alpha=0.58)
                od.rounded_rectangle((lx - 8, ly - 11, lx + 8, ly + 11), radius=4, fill=(255, 232, 178, 240))
                # Soft rain + concentric surface rings
                vol2.draw_midnight_rain(od, t, rain_rgb=(188, 214, 236), ripple_rgb=(210, 228, 244))
                # First faint drifting golden fireflies near the open water
                vol2.draw_magic_fireflies(od, t, rgb=(255, 218, 134), count=7, allow_sky=True, seed=202)

            return draw_finding_you_overlay(
                img, 2, t, dur, h_txt, h_a, s_txt, s_a,
                "Part 3 — Into the Quiet  →", cta_a,
                magic_fn=magic,
            )

        return (15.0, "night_rain", 7.8, fn)

    # =========================================================================
    # EPISODE 03 — Into the Quiet (Sunken Mossy Ruins + First Fireflies)
    # =========================================================================
    if ep_num == 3:
        beats = [
            (0.70, 1.50, 5.00, 5.75, "Out here, nobody is timing you.", 0.0, None),
            (6.00, 6.80, 10.35, 11.10, "No race. No noise.", 0.60, "Just room to breathe."),
            (11.35, 12.15, 14.85, 15.60, "Slow feels strange at first.", 0.0, None),
        ]

        def fn(t, dur):
            img = get_adventure_backdrop(3)
            d = ImageDraw.Draw(img)
            draw_water_flora_and_motes(d, 3, t, choppiness=1.0)

            # Calm Royal Ember Angelfish passing gracefully in the quiet ruins background
            ang = base.smooth_fish_state(t, 162.0, 88.0, 248.0, 22.0, 0.19, 2.2)
            mt.draw_royal_angelfish(
                d, ang[0], ang[1], ang[2], ang[3], t * 3.6,
                hex_rgb(0xFF9C6E), hex_rgb(0xFFD086), hex_rgb(0xFFF6E8),
            )

            # Hero glides weightlessly in a slow figure-8 arc between the stone columns
            h = base.smooth_fish_state(t, 158.0, 74.0, 368.0, 28.0, 0.22, 0.6)
            base.draw_bone_fish(d, *h, HERO_CALM)

            h_txt, h_a, s_txt, s_a = pick_beat(t, beats)
            cta_a = base.smooth_window(t, 13.0, 13.8, 15.2, 15.8)

            def magic(od):
                vol2.draw_moonlight_rays(od, t, ray_rgb=(124, 228, 214), strength=0.78)
                vol2.draw_magic_fireflies(od, t, rgb=(255, 224, 138), count=11, allow_sky=True, seed=303)
                vol2.draw_magic_fireflies(od, t, rgb=(168, 246, 232), count=6, allow_sky=False, seed=313)

            return draw_finding_you_overlay(
                img, 3, t, dur, h_txt, h_a, s_txt, s_a,
                "Part 4 — Unclench  →", cta_a,
                magic_fn=magic,
            )

        return (16.0, "deep_quiet", 8.2, fn)

    # =========================================================================
    # EPISODE 04 — Unclench (Moonlit Coastal Cliffs & Drifting Lantern)
    # =========================================================================
    if ep_num == 4:
        beats = [
            (0.70, 1.50, 5.00, 5.75, "Unclench your jaw.", 0.60, "Drop your shoulders."),
            (6.00, 6.80, 10.35, 11.10, "You survived a heavy week.", 0.0, None),
            (11.35, 12.15, 14.85, 15.60, "You are still here.", 0.60, "That is enough."),
        ]

        def fn(t, dur):
            th = EPISODE_THEMES[4]
            img = get_adventure_backdrop(4)
            d = ImageDraw.Draw(img)
            draw_water_flora_and_motes(d, 4, t, choppiness=1.0)

            # Calm Sapphire Swordtail gliding silently across lower open water
            sw = base.smooth_fish_state(t, 174.0, 82.0, 424.0, 18.0, 0.21, 3.1)
            mt.draw_swordtail_fish(
                d, sw[0], sw[1], sw[2], sw[3], t * 3.8,
                hex_rgb(0x64B8FF), hex_rgb(0x96EEFF), hex_rgb(0xF0FAFF),
            )

            # Hero rises unhurriedly toward the warm lantern light & exhales gentle bubbles
            h = base.smooth_fish_state(t, 166.0, 72.0, 310.0, 26.0, 0.21, 1.1)
            base.draw_bone_fish(d, *h, HERO_CALM)

            h_txt, h_a, s_txt, s_a = pick_beat(t, beats)
            cta_a = base.smooth_window(t, 13.0, 13.8, 15.2, 15.8)

            def magic(od):
                vol2.draw_sky_moon_and_stars(od, 248.0, 32.0, 12.5, t, moon_rgb=(245, 236, 212), sky_bg=th["sky"])
                vol2.draw_moonlight_rays(od, t, ray_rgb=(176, 208, 245), strength=0.68)
                lx = 132.0 + t * 6.2
                vol2.draw_floating_paper_lantern(od, lx, surface_wave_y(lx, t) + 1.0, t, 0.4, 1.02)
                vol2.draw_magic_fireflies(od, t, rgb=(255, 224, 138), count=14, allow_sky=True, seed=404)
                vol2.draw_magic_fireflies(od, t, rgb=(210, 234, 255), count=7, allow_sky=True, seed=414)

            return draw_finding_you_overlay(
                img, 4, t, dur, h_txt, h_a, s_txt, s_a,
                "Part 5 — The Secret  →", cta_a,
                magic_fn=magic,
            )

        return (16.0, "coastal_breeze", 8.0, fn)

    # =========================================================================
    # EPISODE 05 — The Secret (Mirror Pond — Finding Yourself)
    # =========================================================================
    beats = [
        (0.70, 1.50, 5.10, 5.85, "You kept looking for peace out there.", 0.0, None),
        (6.10, 6.95, 10.75, 11.55, "I think the secret is", 0.65, "to be gentle with yourself."),
        (11.80, 12.65, 15.80, 16.60, "Welcome back to yourself.", 0.65, "Save this for a loud day."),
    ]

    def fn(t, dur):
        th = EPISODE_THEMES[5]
        img = get_adventure_backdrop(5)
        d = ImageDraw.Draw(img)
        draw_water_flora_and_motes(d, 5, t, choppiness=1.0)

        # Hero transformed into radiant Celestial Betta gliding serenely through the center
        h = base.smooth_fish_state(t, 160.0, 74.0, 342.0, 24.0, 0.19, 1.35)
        base.draw_bone_fish(d, *h, HERO_RADIANT)

        h_txt, h_a, s_txt, s_a = pick_beat(t, beats)
        cta_a = base.smooth_window(t, 13.6, 14.5, 16.2, 16.8)

        def magic(od):
            vol2.draw_sky_moon_and_stars(od, 160.0, 22.0, 11.5, t, moon_rgb=(252, 238, 202), sky_bg=th["sky"])
            # Soft warm moonlit glow around the hero fish (inner calm found!)
            vol2.draw_glow_orb(od, px(h[0]), px(h[1]), 118.0, (255, 224, 154), alpha=0.28)
            vol3.draw_dawn_beams(od, t, 0.52, rgb=(255, 226, 162))
            vol2.draw_magic_fireflies(od, t, rgb=(255, 224, 138), count=18, allow_sky=True, seed=505)
            vol2.draw_magic_fireflies(od, t, rgb=(214, 240, 255), count=10, allow_sky=True, seed=515)

        return draw_finding_you_overlay(
            img, 5, t, dur, h_txt, h_a, s_txt, s_a,
            "Pixel Pond  •  Watch from Part 1 ↺", cta_a,
            magic_fn=magic,
        )

    return (17.0, "still_shore", 8.5, fn)


def render_episode(ep_num: int):
    dur, audio_mode, preview_t, frame_fn = build_episode(ep_num)
    filename = f"Gentle With Yourself - Episode {ep_num:02d}.mp4"
    mp4_path = OUT_DIR / filename
    wav_path = OUT_DIR / f".tmp_gentle_{ep_num:02d}.wav"

    synthesize_adventure_foley(wav_path, dur, audio_mode, seed=5000 + ep_num * 37)

    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{W}x{H}", "-pix_fmt", "rgb24", "-r", str(FPS), "-i", "-",
        "-i", str(wav_path),
        "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", str(SR),
        "-movflags", "+faststart", "-shortest",
        str(mp4_path),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    total_frames = int(round(dur * FPS))
    preview_idx = int(round(preview_t * FPS))
    extra_hectic_idx = int(round(2.1 * FPS)) if ep_num == 1 else -1

    for fi in range(total_frames):
        t = fi / FPS
        frame = frame_fn(t, dur)
        if fi == preview_idx:
            frame.save(PREVIEW_DIR / f"episode_{ep_num:02d}.jpg", quality=92)
        if fi == extra_hectic_idx:
            frame.save(PREVIEW_DIR / "episode_01_hectic.jpg", quality=92)
        proc.stdin.write(frame.tobytes())

    proc.stdin.close()
    rc = proc.wait()
    if wav_path.exists():
        wav_path.unlink()
    if rc != 0:
        raise RuntimeError(f"ffmpeg failed on Episode {ep_num:02d} (exit {rc})")
    return ep_num, mp4_path.name, mp4_path.stat().st_size


def main():
    print("Rendering 5-episode micro-adventure: 'Be Gentle With Yourself' (Zero Music, Finding You Font)...")
    with concurrent.futures.ProcessPoolExecutor(max_workers=5) as ex:
        futs = [ex.submit(render_episode, ep) for ep in range(1, 6)]
        for fut in concurrent.futures.as_completed(futs):
            ep_num, name, size = fut.result()
            print(f"  [OK] Ep {ep_num:02d} ({EPISODE_TITLES[ep_num]}): {name} ({size / 1024:.0f} KB)")
    print("All 5 episodes rendered cleanly.")


if __name__ == "__main__":
    main()
