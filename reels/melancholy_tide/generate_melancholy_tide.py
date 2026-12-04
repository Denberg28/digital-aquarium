#!/usr/bin/env python3
"""
Generate Pixel Pond — 10-Episode Sequential Nocturne Series: "The Melancholy Tide"
Output: reels/melancholy_tide/Melancholy Tide - Episode 01.mp4 .. Melancholy Tide - Episode 10.mp4
Format: 1080x1920 (9:16), 30 FPS, H.264 (yuv420p) + 44.1 kHz stereo AAC

Original Literary & Visual Direction (Distinct from "Finding You"):
  - 100% original contemplative midnight prose (inspired by classic themes of
    living attentively, wonder at existence, and creating in the face of time —
    zero verbatim quotes).
  - 10 bespoke novelty nocturnal backgrounds (Sunken Pier & Lantern, Basalt Sea Arch,
    Submerged Ruin Columns, Deep Kelp Cathedral, Floating Torii Gate, Stormy Lighthouse,
    Abyssal Canyon, Driftwood Cove, Terraced Coastal Stone Cliffs, Constellation Horizon).
  - 10 distinct featured aquatic species (Veiltail Betta, Midnight Discus, Golden
    Seahorse & Needle Minnows, Moon Jellyfish & Opal Clownfish, Calico Kohaku Koi,
    Royal Ember Angelfish, Deep-Sea Lantern Angler, Silver Moon Manta Ray,
    Sapphire Swordtail & Sea Turtle, Celestial Betta & Gold Koi Duo).
  - Audio (STRICTLY ZERO BACKGROUND MUSIC): Pure stereo 3-band organic ocean waves,
    soft water droplets, and gentle midnight rain in Episode 06.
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
if str(REELS_ROOT) not in sys.path:
    sys.path.insert(0, str(REELS_ROOT))

import generate_reels as base
import generate_reels_vol2 as vol2
import generate_reels_vol3_heroism as vol3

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

# Poetic nocturnal Serif typography
F_BADGE = base.load_font(base.SANS_BOLD, 24)
F_SPEC = base.load_font(base.SANS_REG, 22)
F_POEM = base.load_font(base.SERIF_REG, 47)
F_POEM_ITAL = base.load_font(base.SERIF_ITAL, 35)
F_CTA = base.load_font(base.SANS_BOLD, 31)

# ---------------------------------------------------------------------------
# Distinct Featured Species Palettes (No recycled cyan Kai clone!)
# ---------------------------------------------------------------------------
SP_VEIL_BETTA = ("betta", hex_rgb(0x8CA8FF), hex_rgb(0xE8F0FF), hex_rgb(0xFFF3D4), 56.0, 22.0, 3)
SP_MIDNIGHT_DISCUS = ("discus", hex_rgb(0x62D8E6), hex_rgb(0xE5C178), hex_rgb(0xF5FFFF), 54.0, 34.0, 4)
SP_OPAL_CLOWN = ("clown", hex_rgb(0xD8A8FF), hex_rgb(0xFFF4E4), hex_rgb(0xFFFFFF), 48.0, 21.0, 3)
SP_KOHAKU_KOI = ("koi", hex_rgb(0xFFF6EA), hex_rgb(0xE86242), hex_rgb(0xFFE4B8), 66.0, 22.0, 4)
SP_LANTERN_ANGLER = ("angler", hex_rgb(0x52F0D8), hex_rgb(0x8EA2FF), hex_rgb(0xFFF2C2), 60.0, 22.0, 3)
SP_CELESTIAL_BETTA = ("betta", hex_rgb(0xB8DCFF), hex_rgb(0xF6D292), hex_rgb(0xFFFFFF), 58.0, 22.0, 3)
SP_GOLD_KOI = ("koi", hex_rgb(0xFFCB78), hex_rgb(0xFFF4D8), hex_rgb(0xFFFFFF), 60.0, 21.0, 4)


# ---------------------------------------------------------------------------
# Pure Organic Ocean Waves + Calming Nocturnal Atmosphere (ZERO MUSIC!)
# ---------------------------------------------------------------------------
def synthesize_pure_ocean_waves(
    wav_path: Path,
    dur_sec: float,
    rain: bool = False,
    droplet_rate: float = 0.45,
    swell_period_a: float = 9.6,
    swell_period_b: float = 15.3,
    seed: int = 3001,
):
    rng = np.random.default_rng(seed)
    n_samples = int(dur_sec * SR)
    t_arr = np.arange(n_samples, dtype=np.float64) / SR
    freqs = np.fft.rfftfreq(n_samples, 1.0 / SR)

    wn_l = rng.standard_normal(n_samples)
    wn_r = rng.standard_normal(n_samples)
    fft_l = np.fft.rfft(wn_l)
    fft_r = np.fft.rfft(wn_r)

    # 3 organic coastal noise bands (abyssal swell, receding shoreline wash, coastal night mist)
    deep_filt = (1.0 / (1.0 + (freqs / 135.0) ** 2)) * (freqs / (freqs + 24.0))
    wash_filt = (1.0 / (1.0 + (freqs / 540.0) ** 2)) * (freqs / (freqs + 95.0))
    mist_filt = (1.0 / (1.0 + (freqs / 1850.0) ** 2)) * (freqs / (freqs + 480.0))

    deep_l = np.fft.irfft(fft_l * deep_filt, n=n_samples)
    deep_r = np.fft.irfft(fft_r * deep_filt, n=n_samples)
    wash_l = np.fft.irfft(fft_l * wash_filt, n=n_samples)
    wash_r = np.fft.irfft(fft_r * wash_filt, n=n_samples)
    mist_l = np.fft.irfft(fft_l * mist_filt, n=n_samples)
    mist_r = np.fft.irfft(fft_r * mist_filt, n=n_samples)

    for arr in (deep_l, deep_r, wash_l, wash_r, mist_l, mist_r):
        arr /= max(np.std(arr), 1e-6)

    ph_a_l = 2.0 * math.pi * (t_arr / swell_period_a + 0.12)
    ph_a_r = 2.0 * math.pi * (t_arr / swell_period_a + 0.27)
    ph_b = 2.0 * math.pi * (t_arr / swell_period_b + 0.45)

    swell_l = np.clip((0.5 - 0.5 * np.cos(ph_a_l)) * 0.68 + (0.5 - 0.5 * np.cos(ph_b)) * 0.32, 0.0, 1.0)
    swell_r = np.clip((0.5 - 0.5 * np.cos(ph_a_r)) * 0.68 + (0.5 - 0.5 * np.cos(ph_b)) * 0.32, 0.0, 1.0)

    env_deep_l = 0.42 + 0.58 * (swell_l ** 1.15)
    env_deep_r = 0.42 + 0.58 * (swell_r ** 1.15)
    env_wash_l = 0.14 + 0.86 * (swell_l ** 1.75)
    env_wash_r = 0.14 + 0.86 * (swell_r ** 1.75)
    env_mist_l = 0.10 + 0.90 * (swell_l ** 2.15)
    env_mist_r = 0.10 + 0.90 * (swell_r ** 2.15)

    out_l = deep_l * 0.28 * env_deep_l + wash_l * 0.165 * env_wash_l + mist_l * 0.042 * env_mist_l
    out_r = deep_r * 0.28 * env_deep_r + wash_r * 0.165 * env_wash_r + mist_r * 0.042 * env_mist_r

    n_drops = max(2, int(dur_sec * droplet_rate))
    for _ in range(n_drops):
        dt = rng.uniform(1.4, dur_sec - 1.8)
        s0 = int(dt * SR)
        dlen = min(int(0.075 * SR), n_samples - s0)
        if dlen > 16:
            tt = np.arange(dlen, dtype=np.float64) / SR
            f0 = rng.uniform(540.0, 1180.0)
            chirp = f0 * (1.0 + 0.48 * (tt / 0.075))
            drop = np.sin(2.0 * math.pi * chirp * tt) * np.exp(-44.0 * tt) * rng.uniform(0.014, 0.028)
            dp = rng.uniform(-0.65, 0.65)
            out_l[s0 : s0 + dlen] += drop * (0.5 - 0.38 * dp)
            out_r[s0 : s0 + dlen] += drop * (0.5 + 0.38 * dp)

    if rain:
        rn_l = rng.standard_normal(n_samples)
        rn_r = rng.standard_normal(n_samples)
        rain_filt = (1.0 / (1.0 + (freqs / 2400.0) ** 2)) * (freqs / (freqs + 420.0))
        r_l = np.fft.irfft(np.fft.rfft(rn_l) * rain_filt, n=n_samples)
        r_r = np.fft.irfft(np.fft.rfft(rn_r) * rain_filt, n=n_samples)
        r_l /= max(np.std(r_l), 1e-6)
        r_r /= max(np.std(r_r), 1e-6)
        out_l += r_l * 0.078
        out_r += r_r * 0.078

    fi, fo = int(1.1 * SR), int(1.6 * SR)
    out_l[:fi] *= np.linspace(0.0, 1.0, fi)
    out_r[:fi] *= np.linspace(0.0, 1.0, fi)
    out_l[-fo:] *= np.linspace(1.0, 0.0, fo)
    out_r[-fo:] *= np.linspace(1.0, 0.0, fo)

    out_l = np.tanh(out_l * 1.15) * 0.88
    out_r = np.tanh(out_r * 1.15) * 0.88
    interleaved = np.empty(n_samples * 2, dtype=np.int16)
    interleaved[0::2] = np.clip(out_l * 32767.0, -32767, 32767).astype(np.int16)
    interleaved[1::2] = np.clip(out_r * 32767.0, -32767, 32767).astype(np.int16)

    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(interleaved.tobytes())


# ---------------------------------------------------------------------------
# Brand-New Novel Fish Silhouettes Exclusive to "The Melancholy Tide"
# ---------------------------------------------------------------------------
def draw_royal_angelfish(draw, x_u, y_u, dir_sc, pitch, swim_phase, primary, accent, highlight):
    """Tall regal Angelfish with sweeping crescent dorsal & ventral streamers."""
    eff_d = dir_sc if abs(dir_sc) >= 0.16 else (0.16 if dir_sc >= 0 else -0.16)
    cp, sp = math.cos(pitch), math.sin(pitch)
    sway = math.sin(swim_phase) * 3.4
    sway2 = math.sin(swim_phase - 1.1) * 5.2

    def xf(lx, ly):
        lx *= eff_d
        return px(x_u + lx * cp - ly * sp), px(y_u + lx * sp + ly * cp)

    # Diamond regal body & internal vertical accent stripes
    pts = [xf(22, 0), xf(2, -17), xf(-14, -10), xf(-20, 0), xf(-14, 10), xf(2, 17), xf(22, 0)]
    for i in range(len(pts) - 1):
        draw_round_line(draw, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], 7.0, primary)

    # Vertical glowing stripes across the tall body
    draw_round_line(draw, *xf(6, -13), *xf(6, 13), 5.0, accent)
    draw_round_line(draw, *xf(-4, -14), *xf(-4, 14), 5.0, highlight)
    draw_round_line(draw, *xf(-12, -9), *xf(-12, 9), 4.5, accent)

    # Long sweeping crescent dorsal & ventral angel streamers
    draw_round_line(draw, *xf(2, -17), *xf(-16, -34 + sway * 0.5), 5.8, accent)
    draw_round_line(draw, *xf(-16, -34 + sway * 0.5), *xf(-30, -40 + sway2), 4.2, highlight)
    draw_round_line(draw, *xf(2, 17), *xf(-16, 34 - sway * 0.5), 5.8, accent)
    draw_round_line(draw, *xf(-16, 34 - sway * 0.5), *xf(-30, 40 - sway2), 4.2, highlight)

    # Delicate flowing veil tail
    draw_round_line(draw, *xf(-20, 0), *xf(-34, -10 + sway), 5.0, primary)
    draw_round_line(draw, *xf(-20, 0), *xf(-32, sway * 0.6), 3.8, highlight)
    draw_round_line(draw, *xf(-20, 0), *xf(-34, 10 + sway), 5.0, primary)

    # Eye
    ex, ey = xf(12, -3)
    draw.ellipse((ex - 7, ey - 7, ex + 7, ey + 7), fill=highlight)
    draw.ellipse((ex - 3.5, ey - 3.5, ex + 3.5, ey + 3.5), fill=(0, 0, 0))


def draw_swordtail_fish(draw, x_u, y_u, dir_sc, pitch, swim_phase, primary, accent, highlight):
    """Sleek Sapphire Swordtail with elongated glowing lower tail sword & crest fin."""
    eff_d = dir_sc if abs(dir_sc) >= 0.16 else (0.16 if dir_sc >= 0 else -0.16)
    cp, sp = math.cos(pitch), math.sin(pitch)
    w1 = math.sin(swim_phase) * 2.8
    w2 = math.sin(swim_phase - 1.3) * 5.6

    def xf(lx, ly):
        lx *= eff_d
        return px(x_u + lx * cp - ly * sp), px(y_u + lx * sp + ly * cp)

    # Streamlined kinetic nose + spine chevrons
    draw_round_line(draw, *xf(24, 0), *xf(9, -8), 6.8, primary)
    draw_round_line(draw, *xf(24, 0), *xf(9, 8), 6.8, primary)
    for rx, rh, col in [(3, 9.5, primary), (-5, 8.5, accent), (-13, 7.0, primary), (-20, 5.2, highlight)]:
        wy = math.sin(swim_phase + rx * 0.1) * 1.8
        draw_round_line(draw, *xf(rx - 4, wy - rh), *xf(rx + 1, wy), 5.8, col)
        draw_round_line(draw, *xf(rx + 1, wy), *xf(rx - 4, wy + rh), 5.8, col)

    # Sweeping dorsal banner fin
    draw_round_line(draw, *xf(5, -9), *xf(-8, -19 + w1 * 0.5), 4.6, accent)
    draw_round_line(draw, *xf(-8, -19 + w1 * 0.5), *xf(-17, -9), 4.0, highlight)

    # Upper fork + signature elongated glowing lower sword tail
    draw_round_line(draw, *xf(-23, w1 * 0.4), *xf(-35, -9 + w1), 5.5, primary)
    draw_round_line(draw, *xf(-23, w1 * 0.4), *xf(-36, 7 + w1), 5.8, accent)
    draw_round_line(draw, *xf(-36, 7 + w1), *xf(-54, 10 + w2), 4.8, highlight)

    ex, ey = xf(14, -1.5)
    draw.ellipse((ex - 6.5, ey - 6.5, ex + 6.5, ey + 6.5), fill=highlight)
    draw.ellipse((ex - 3.2, ey - 3.2, ex + 3.2, ey + 3.2), fill=(0, 0, 0))


def draw_needle_minnow(draw, x_u, y_u, facing, phase, col, hi):
    """Delicate translucent silver-emerald glass needlefish."""
    d = float(facing)
    sw = math.sin(phase) * 2.2
    draw_round_line(draw, px(x_u + d * 13), px(y_u), px(x_u - d * 10), px(y_u + sw * 0.4), 4.2, col)
    draw_round_line(draw, px(x_u + d * 4), px(y_u - 3.5), px(x_u - d * 3), px(y_u + 3.5), 3.4, hi)
    draw_round_line(draw, px(x_u - d * 10), px(y_u + sw * 0.4), px(x_u - d * 16), px(y_u - 4 + sw), 3.2, hi)
    draw_round_line(draw, px(x_u - d * 10), px(y_u + sw * 0.4), px(x_u - d * 16), px(y_u + 4 + sw), 3.2, hi)


# ---------------------------------------------------------------------------
# 10 Bespoke Novelty Nocturnal Backdrops (Distinct from Finding You's 6 Biomes!)
# ---------------------------------------------------------------------------
NOCTURNE_THEMES = {
    1:  {"sky": (8, 13, 28),  "surf": (132, 184, 232), "bed": (8, 12, 22),  "edge": (54, 78, 118), "arch": (38, 52, 78),  "hi": (122, 152, 198), "flora": (78, 148, 178)},
    2:  {"sky": (7, 17, 25),  "surf": (118, 212, 224), "bed": (7, 15, 22),  "edge": (46, 94, 112), "arch": (30, 56, 70),  "hi": (106, 168, 190), "flora": (76, 176, 166)},
    3:  {"sky": (7, 20, 19),  "surf": (124, 224, 192), "bed": (6, 17, 16),  "edge": (44, 102, 86), "arch": (28, 62, 54),  "hi": (104, 178, 154), "flora": (94, 202, 146)},
    4:  {"sky": (11, 10, 26), "surf": (162, 158, 245), "bed": (9, 9, 22),   "edge": (66, 62, 122), "arch": (38, 36, 76),  "hi": (132, 128, 210), "flora": (122, 142, 228)},
    5:  {"sky": (18, 13, 19), "surf": (228, 176, 154), "bed": (14, 10, 14), "edge": (98, 62, 68),  "arch": (78, 32, 36),  "hi": (196, 98, 86),   "flora": (118, 176, 142)},
    6:  {"sky": (20, 14, 10), "surf": (222, 178, 116), "bed": (15, 10, 7),  "edge": (92, 66, 42),  "arch": (52, 40, 30),  "hi": (176, 138, 92),  "flora": (112, 152, 92)},
    7:  {"sky": (7, 10, 22),  "surf": (104, 198, 214), "bed": (6, 8, 18),   "edge": (44, 78, 102), "arch": (24, 38, 56),  "hi": (88, 176, 196),  "flora": (74, 188, 198)},
    8:  {"sky": (10, 16, 24), "surf": (158, 206, 226), "bed": (8, 14, 20),  "edge": (56, 84, 104), "arch": (46, 56, 66),  "hi": (144, 168, 186), "flora": (88, 162, 152)},
    9:  {"sky": (9, 15, 30),  "surf": (126, 204, 242), "bed": (8, 13, 24),  "edge": (52, 86, 126), "arch": (36, 48, 72),  "hi": (126, 158, 206), "flora": (98, 168, 214)},
    10: {"sky": (14, 16, 26), "surf": (236, 212, 162), "bed": (10, 13, 20), "edge": (88, 84, 72),  "arch": (44, 48, 62),  "hi": (198, 178, 136), "flora": (104, 182, 152)},
}

_NOVEL_BG_CACHE = {}


def get_novelty_backdrop(ep_num: int):
    if ep_num in _NOVEL_BG_CACHE:
        return _NOVEL_BG_CACHE[ep_num].copy()

    th = NOCTURNE_THEMES[ep_num]
    arr = np.zeros((H, W, 3), dtype=np.uint8)
    grad_h = int(H * 0.34)
    g = np.linspace(0.0, 1.0, grad_h)[:, None]
    top = np.array(th["sky"], dtype=np.float32)[None, :]
    arr[:grad_h, :, :] = (top * (1.0 - g) ** 1.25).astype(np.uint8)[:, None, :]

    img = Image.fromarray(arr, mode="RGB")
    d = ImageDraw.Draw(img)
    arch, hi, bed, edge = th["arch"], th["hi"], th["bed"], th["edge"]

    # Unique architectural / coastal silhouette per episode (pure OLED contrast)
    if ep_num == 1:
        # Sunken Wooden Harbor Pier & Deck Pilings descending from above water
        deck_y = px(WATER_Y - 12)
        d.rectangle((0, deck_y - 10, px(136), deck_y + 2), fill=arch, outline=hi, width=2)
        for px_u in (24, 68, 112):
            d.rectangle((px(px_u - 5), deck_y, px(px_u + 5), px(WORLD_H - 22)), fill=blend(bed, arch, 0.55), outline=arch, width=2)
            draw_round_line(d, px(px_u - 5), deck_y, px(px_u - 5), px(WORLD_H - 28), 3.0, hi)
        # Cross-brace beams
        draw_round_line(d, px(24), px(WATER_Y + 34), px(68), px(WATER_Y + 86), 4.0, arch)
        draw_round_line(d, px(68), px(WATER_Y + 86), px(112), px(WATER_Y + 34), 4.0, arch)
        # Hanging lantern hook arm
        draw_round_line(d, px(112), deck_y - 10, px(112), deck_y - 42, 4.5, hi)
        draw_round_line(d, px(112), deck_y - 42, px(134), deck_y - 42, 4.5, hi)

    elif ep_num == 2:
        # Dramatic Underwater Basalt Sea Arch spanning left-to-right seabed
        pts_l = [(0, H), (0, px(340)), (px(54), px(365)), (px(94), px(425)), (px(122), H)]
        pts_r = [(W, H), (W, px(345)), (px(266), px(370)), (px(226), px(430)), (px(198), H)]
        d.polygon(pts_l, fill=blend(bed, arch, 0.45), outline=arch)
        d.polygon(pts_r, fill=blend(bed, arch, 0.45), outline=arch)
        # Curved stone bridge arch overhead near seabed
        d.arc((px(52), px(352), px(268), px(535)), 195, 345, fill=hi, width=10)
        d.arc((px(62), px(364), px(258), px(528)), 200, 340, fill=arch, width=6)

    elif ep_num == 3:
        # Submerged Ancient Ruin Columns & Broken Architrave
        for cx, ch, broken in [(46, 175, False), (96, 128, True), (224, 140, True), (274, 185, False)]:
            y_bot = px(WORLD_H - 26)
            y_top = y_bot - px(ch)
            d.rectangle((px(cx - 10), y_top, px(cx + 10), y_bot), fill=blend(bed, arch, 0.42), outline=arch, width=2)
            draw_round_line(d, px(cx - 4), y_top + 12, px(cx - 4), y_bot - 12, 2.2, hi)
            draw_round_line(d, px(cx + 4), y_top + 12, px(cx + 4), y_bot - 12, 2.2, hi)
            if not broken:
                d.rectangle((px(cx - 15), y_top - 10, px(cx + 15), y_top + 4), fill=arch, outline=hi, width=2)
        draw_round_line(d, px(31), px(WORLD_H - 208), px(108), px(WORLD_H - 208), 5.0, hi)

    elif ep_num == 4:
        # Deep Kelp Cathedral Rib Silhouettes framing the abyssal sides
        for side in (-1, 1):
            base_x = 18 if side == -1 else WORLD_W - 18
            for k in range(3):
                pts = []
                for s in range(14):
                    u = s / 13.0
                    kx = base_x + side * (k * 16 + math.sin(u * 3.1) * 26)
                    ky = (WORLD_H - 26) - u * (290 + k * 45)
                    pts.append((px(kx), px(ky)))
                d.line(pts, fill=arch if k > 0 else hi, width=5 if k == 0 else 3)

    elif ep_num == 5:
        # Floating Torii Shrine Gate Silhouette standing in still water
        wl = px(WATER_Y)
        # Twin pillars rising above water + submerged reflections
        for tx in (110, 210):
            d.rectangle((px(tx - 5), wl - 148, px(tx + 5), wl + 2), fill=arch, outline=hi, width=2)
            # Soft submerged pillar shadow fading down
            d.rectangle((px(tx - 4), wl + 4, px(tx + 4), wl + 82), fill=blend((0, 0, 0), arch, 0.35))
        # Upper curved kasagi lintel & lower nuki crossbeam
        d.polygon([(px(78), wl - 152), (px(160), wl - 140), (px(242), wl - 152), (px(236), wl - 134), (px(160), wl - 126), (px(84), wl - 134)], fill=arch, outline=hi)
        d.rectangle((px(94), wl - 110, px(226), wl - 98), fill=arch, outline=hi, width=2)
        d.rectangle((px(153), wl - 132, px(167), wl - 108), fill=hi)

    elif ep_num == 6:
        # Coastal Cliff & Lonely Midnight Lighthouse Silhouette above the storm horizon
        wl = px(WATER_Y)
        cliff = [(px(210), wl + 2), (px(236), wl - 38), (px(274), wl - 44), (W, wl - 26), (W, wl + 2)]
        d.polygon(cliff, fill=arch, outline=hi)
        # Lighthouse tower
        tower = [(px(252), wl - 42), (px(258), wl - 134), (px(270), wl - 134), (px(276), wl - 42)]
        d.polygon(tower, fill=blend(bed, arch, 0.7), outline=hi)
        # Lantern room dome
        d.rectangle((px(256), wl - 150, px(272), wl - 134), fill=(255, 224, 152))
        d.polygon([(px(254), wl - 150), (px(264), wl - 164), (px(274), wl - 150)], fill=hi)

    elif ep_num == 7:
        # Towering Abyssal Trench Canyon Walls closing inward + vent fissures
        left_wall = [(0, px(WATER_Y + 28)), (px(38), px(185)), (px(24), px(310)), (px(66), px(445)), (px(94), H), (0, H)]
        right_wall = [(W, px(WATER_Y + 38)), (px(282), px(205)), (px(296), px(325)), (px(252), px(455)), (px(226), H), (W, H)]
        d.polygon(left_wall, fill=blend(bed, arch, 0.45), outline=arch)
        d.polygon(right_wall, fill=blend(bed, arch, 0.45), outline=arch)
        draw_round_line(d, px(38), px(185), px(24), px(310), 3.5, hi)
        draw_round_line(d, px(282), px(205), px(296), px(325), 3.5, hi)

    elif ep_num == 8:
        # Driftwood Cove Boughs arching gracefully from the left & right seabed
        draw_round_line(d, px(8), px(WORLD_H - 22), px(58), px(WORLD_H - 96), 8.5, arch)
        draw_round_line(d, px(58), px(WORLD_H - 96), px(96), px(WORLD_H - 138), 5.5, hi)
        draw_round_line(d, px(58), px(WORLD_H - 96), px(44), px(WORLD_H - 148), 4.5, arch)
        draw_round_line(d, px(312), px(WORLD_H - 20), px(262), px(WORLD_H - 88), 8.5, arch)
        draw_round_line(d, px(262), px(WORLD_H - 88), px(224), px(WORLD_H - 122), 5.5, hi)

    elif ep_num == 9:
        # Monumental Terraced Coastal Stone Slabs rising high on the left horizon
        wl = px(WATER_Y)
        slab1 = [(0, wl + 2), (0, wl - 172), (px(54), wl - 172), (px(62), wl - 108), (px(98), wl - 108), (px(108), wl - 48), (px(138), wl - 48), (px(146), wl + 2)]
        d.polygon(slab1, fill=arch, outline=hi)
        # Crisp moonlit top ledges of the stone slabs
        draw_round_line(d, 0, wl - 172, px(54), wl - 172, 4.0, hi)
        draw_round_line(d, px(62), wl - 108, px(98), wl - 108, 4.0, hi)
        draw_round_line(d, px(108), wl - 48, px(138), wl - 48, 4.0, hi)
        # Submerged rocky ledge continuation beneath the water
        sub_slab = [(0, wl + 4), (px(146), wl + 4), (px(92), px(285)), (px(42), px(415)), (0, px(445))]
        d.polygon(sub_slab, fill=blend((0, 0, 0), arch, 0.35), outline=arch)

    elif ep_num == 10:
        # Distant Mirror-Water Arch Islands + Subtle Star Constellation Lines in Sky
        wl = px(WATER_Y)
        d.polygon([(0, wl + 2), (px(24), wl - 26), (px(64), wl - 16), (px(96), wl + 2)], fill=arch, outline=hi)
        d.polygon([(px(232), wl + 2), (px(266), wl - 22), (px(302), wl - 30), (W, wl - 14), (W, wl + 2)], fill=arch, outline=hi)
        # Delicate constellation map lines in the midnight sky (left & center)
        c_pts = [(px(34), px(26)), (px(66), px(18)), (px(98), px(32)), (px(134), px(22)), (px(164), px(36))]
        for i in range(len(c_pts) - 1):
            d.line((c_pts[i], c_pts[i + 1]), fill=blend(th["sky"], hi, 0.42), width=2)
        for sx, sy in c_pts:
            d.ellipse((sx - 3.5, sy - 3.5, sx + 3.5, sy + 3.5), fill=(252, 240, 206))

    # Crisp contoured seabed curve
    pts = [(0, H)]
    for i in range(41):
        xu = WORLD_W * (i / 40.0)
        yu = WORLD_H - 34.0 - 11.0 * math.sin((i / 40.0) * math.pi + ep_num * 0.5)
        pts.append((px(xu), px(yu)))
    pts.append((W, H))
    d.polygon(pts, fill=bed)
    d.line(pts[1:-1], fill=edge, width=4)

    _NOVEL_BG_CACHE[ep_num] = img
    return img.copy()


def draw_nocturne_water_and_flora(d, ep_num: int, t: float):
    th = NOCTURNE_THEMES[ep_num]
    surf, flora = th["surf"], th["flora"]
    pts = [(px(WORLD_W * (i / 56.0)), px(surface_wave_y(WORLD_W * (i / 56.0), t))) for i in range(57)]
    d.line(pts, fill=surf, width=5)

    # Gentle swaying seabed kelp/reeds placed away from center text
    reeds = [22, 46, 268, 294] if ep_num not in (2, 7) else [128, 192]
    for idx, rx in enumerate(reeds):
        by = WORLD_H - 34.0 - 11.0 * math.sin((rx / WORLD_W) * math.pi + ep_num * 0.5)
        rh = 42.0 + (idx % 3) * 14.0
        sway = math.sin(t * 0.95 + rx * 0.08) * 6.5
        mid_x = rx + sway * 0.45
        tip_x = rx + sway
        draw_round_line(d, px(rx), px(by + 4), px(mid_x), px(by - rh * 0.5), 4.2, flora)
        draw_round_line(d, px(mid_x), px(by - rh * 0.5), px(tip_x), px(by - rh), 3.4, blend(flora, (255, 255, 255), 0.35))

    # Sparse drifting micro-bubbles
    for i in range(7):
        bx = (32.0 + i * 44.0 + math.sin(t * 0.6 + i * 1.9) * 12.0) % WORLD_W
        by = (WORLD_H - 42.0 - ((t * (14.0 + (i % 3) * 4.5) + i * 71.0) % (WORLD_H - WATER_Y - 48.0)))
        r = 2.0 + (i % 2) * 1.4
        d.ellipse((px(bx - r), px(by - r), px(bx + r), px(by + r)), outline=surf, width=2)


# ---------------------------------------------------------------------------
# Melancholic Nocturne Overlay, Rich Firefly Field & Animated Quill Card
# ---------------------------------------------------------------------------
def draw_rich_fireflies(od, t, seed=1, gold_count=18, silver_count=9):
    vol2.draw_magic_fireflies(od, t, rgb=(255, 218, 128), count=gold_count, allow_sky=True, seed=seed)
    vol2.draw_magic_fireflies(od, t, rgb=(175, 228, 245), count=silver_count, allow_sky=True, seed=seed + 53)


def draw_nocturne_overlay(
    img,
    ep_num,
    ep_title,
    species_tag,
    t,
    dur,
    poem_text=None,
    poem_alpha=0.0,
    echo_text=None,
    echo_alpha=0.0,
    cta_text=None,
    cta_alpha=0.0,
    scene_fn=None,
):
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)

    if scene_fn is not None:
        scene_fn(od)

    # Subtle Pixel Pond nocturne header pill + delicate species showcase tag
    badge_a = base.smooth_window(t, 0.45, 1.30, 4.6, 5.6)
    if badge_a > 0.02:
        label = f"PIXEL POND  •  EP {ep_num:02d} / 10  •  {ep_title.upper()}"
        bbox = od.textbbox((0, 0), label, font=F_BADGE)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        pw, ph = tw + 54, th + 24
        x0 = (W - pw) * 0.5
        y0 = 232
        od.rounded_rectangle(
            (x0, y0, x0 + pw, y0 + ph),
            radius=ph * 0.5,
            fill=(14, 16, 22, int(208 * badge_a)),
            outline=(198, 182, 146, int(130 * badge_a)),
            width=2,
        )
        od.text((x0 + 27, y0 + (ph - th) * 0.5 - 3), label, font=F_BADGE, fill=(236, 228, 210, int(235 * badge_a)))
        if species_tag:
            base.draw_centered_text(od, y0 + ph + 12, species_tag, F_SPEC, (186, 212, 224, int(205 * badge_a)))

    # Literary Serif reflection text
    y_after = 425
    if poem_text and poem_alpha > 0.02:
        a = int(244 * poem_alpha)
        lines = base.wrap_lines(od, poem_text, F_POEM, W - 150)
        y = 368
        for ln in lines:
            base.draw_centered_text(od, y + 3, ln, F_POEM, (0, 0, 0, int(170 * poem_alpha)))
            base.draw_centered_text(od, y, ln, F_POEM, (242, 240, 234, a))
            y += 61
        y_after = y
    if echo_text and echo_alpha > 0.02:
        ey = max(488, y_after + 26)
        lines = base.wrap_lines(od, echo_text, F_POEM_ITAL, W - 170)
        for ln in lines:
            base.draw_centered_text(od, ey + 2, ln, F_POEM_ITAL, (0, 0, 0, int(150 * echo_alpha)))
            base.draw_centered_text(od, ey, ln, F_POEM_ITAL, (218, 210, 190, int(234 * echo_alpha)))
            ey += 47
    if cta_text and cta_alpha > 0.02:
        a = int(232 * cta_alpha)
        base.draw_centered_text(od, 1510 + 2, cta_text, F_CTA, (0, 0, 0, int(160 * cta_alpha)))
        base.draw_centered_text(od, 1510, cta_text, F_CTA, (228, 212, 176, a))

    # Silky fade-in (0.95s) and fade-out (1.15s) to pure #000000 OLED black
    fade = 1.0
    if t < 0.95:
        fade = t / 0.95
    elif t > dur - 1.15:
        fade = max(0.0, (dur - t) / 1.15)
    if fade < 0.995:
        od.rectangle((0, 0, W, H), fill=(0, 0, 0, int(255 * (1.0 - fade))))

    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")


def draw_quill_bottle_card(img, alpha, title, body, signature, art_progress):
    if alpha <= 0.02:
        return img
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)

    od.rectangle((0, 0, W, H), fill=(0, 0, 0, int(135 * alpha)))
    card_w, card_h = 880, 880
    card_x0 = (W - card_w) // 2
    card_y0 = 465
    card_y1 = card_y0 + card_h
    a_bg, a_tx = int(244 * alpha), int(255 * alpha)
    parch = (234, 214, 174, a_tx)

    od.rounded_rectangle(
        (card_x0, card_y0, card_x0 + card_w, card_y1),
        radius=44,
        fill=(15, 17, 22, a_bg),
        outline=(50, 54, 66, a_tx),
        width=3,
    )
    pad = 58
    cy = card_y0 + 50
    sx, sy_star = card_x0 + pad + 10, cy + 13
    od.polygon(
        [
            (sx, sy_star - 10), (sx + 3, sy_star - 3),
            (sx + 10, sy_star), (sx + 3, sy_star + 3),
            (sx, sy_star + 10), (sx - 3, sy_star + 3),
            (sx - 10, sy_star), (sx - 3, sy_star - 3),
        ],
        fill=parch,
    )
    od.text((card_x0 + pad + 32, cy), "NOCTURNE  •  PIXEL POND", font=base.F_TAG, fill=parch)
    cy += 52
    od.text((card_x0 + pad, cy), title, font=base.F_CARD_TITLE, fill=(242, 244, 248, a_tx))
    cy += 76

    ax0, ay0, ax1, ay1 = card_x0 + pad, cy, card_x0 + card_w - pad, cy + 295
    od.rounded_rectangle((ax0, ay0, ax1, ay1), radius=28, fill=(9, 11, 16, a_bg), outline=(36, 42, 54, a_tx), width=2)
    acx, acy = (ax0 + ax1) * 0.5, (ay0 + ay1) * 0.5 + 12
    p = max(0.0, min(1.0, art_progress))
    ivory = (242, 234, 214, a_tx)
    gold = (246, 208, 128, a_tx)
    aqua = (128, 216, 232, a_tx)

    quill_pts = [(acx - 36, acy + 56), (acx - 14, acy + 18), (acx + 18, acy - 34), (acx + 56, acy - 82), (acx + 88, acy - 100)]
    vane_pts = [(acx - 14, acy + 18), (acx - 24, acy - 24), (acx + 8, acy - 70), (acx + 56, acy - 96), (acx + 88, acy - 100), (acx + 68, acy - 52), (acx + 30, acy - 12), (acx - 14, acy + 18)]
    n_q = max(0, int(len(quill_pts) * min(1.0, p / 0.45)))
    if n_q > 1:
        od.line(quill_pts[:n_q], fill=gold, width=5)
    if p > 0.30:
        n_v = max(0, int(len(vane_pts) * min(1.0, (p - 0.30) / 0.35)))
        if n_v > 1:
            od.line(vane_pts[:n_v], fill=ivory, width=4)

    if p > 0.50:
        rp = min(1.0, (p - 0.50) / 0.42)
        wave_pts = [((acx - 190) + (i / 36.0) * 380.0, acy + 60 + math.sin((i / 36.0) * 12.56) * 7.5) for i in range(int(36 * rp) + 1)]
        if len(wave_pts) > 1:
            od.line(wave_pts, fill=aqua, width=4)
        for stx, sty, sr, sc in [(acx - 145, acy - 68, 11, gold), (acx + 148, acy - 50, 9, ivory)]:
            rr = sr * rp
            od.line((stx - rr, sty, stx + rr, sty), fill=sc, width=3)
            od.line((stx, sty - rr, stx, sty + rr), fill=sc, width=3)

    cy = ay1 + 28
    for ln in base.wrap_lines(od, body, base.F_CARD_BODY, card_w - pad * 2):
        od.text((card_x0 + pad, cy), ln, font=base.F_CARD_BODY, fill=(220, 224, 232, a_tx))
        cy += 48

    div_y = card_y1 - 106
    od.line((card_x0 + pad, div_y, card_x0 + card_w - pad, div_y), fill=(42, 48, 60, a_tx), width=2)
    sig_w = od.textbbox((0, 0), signature, font=base.F_CARD_SIG)[2]
    od.text((card_x0 + card_w - pad - sig_w, div_y + 22), signature, font=base.F_CARD_SIG, fill=parch)

    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")


# ---------------------------------------------------------------------------
# 10 Sequential Episodes — 100% Original Reflections + 10 Species + 10 Worlds
# ---------------------------------------------------------------------------
def build_episode(ep_num: int):
    # Returns (dur_sec, rain, droplet_rate, swell_a, swell_b, preview_t, frame_fn)

    if ep_num == 1:
        def fn(t, dur):
            img = get_novelty_backdrop(1)
            d = ImageDraw.Draw(img)
            draw_nocturne_water_and_flora(d, 1, t)
            f1 = base.smooth_fish_state(t, WORLD_W * 0.56, 78.0, 340.0, 40.0, 0.25, 0.4)
            base.draw_bone_fish(d, *f1, SP_VEIL_BETTA)
            p_txt, p_a, e_txt, e_a = (
                ("They say a life only matters once you study every corner of it.", base.smooth_window(t, 1.3, 2.5, 9.5, 10.8),
                 "Yet a stillness you never step into leaves no ripples behind.", base.smooth_window(t, 4.2, 5.4, 9.5, 10.8))
                if t < 10.8 else
                ("Stand at the edge long enough, and the tide begins to speak.", base.smooth_window(t, 11.0, 12.1, 16.0, 17.2), None, 0.0)
            )
            cta_a = base.smooth_window(t, 14.4, 15.3, 17.1, 18.0)

            def draw_scene(od):
                vol2.draw_sky_moon_and_stars(od, 246.0, 31.0, 12.0, t, moon_rgb=(236, 232, 220), sky_bg=NOCTURNE_THEMES[1]["sky"])
                vol2.draw_moonlight_rays(od, t, ray_rgb=(125, 185, 230), strength=0.68)
                # Gently swaying hanging pier lantern + shimmer reflection
                sw = math.sin(t * 1.1) * 3.0
                lx, ly = px(134) + sw, px(WATER_Y - 40)
                od.line((px(134), px(WATER_Y - 54), lx, ly - 10), fill=(158, 178, 210, 210), width=3)
                vol2.draw_glow_orb(od, lx, ly, 86.0, (255, 206, 122), alpha=0.62)
                od.rounded_rectangle((lx - 11, ly - 13, lx + 11, ly + 13), radius=6, fill=(255, 224, 148, 240), outline=(146, 110, 62, 240), width=2)
                for r_i in range(5):
                    rw = 24 - r_i * 3
                    ry = px(WATER_Y + 6 + r_i * 8)
                    od.line((lx - rw + sw * 0.4, ry, lx + rw + sw * 0.4, ry), fill=(255, 214, 134, max(25, 130 - r_i * 24)), width=3)
                draw_rich_fireflies(od, t, seed=401, gold_count=18, silver_count=9)

            return draw_nocturne_overlay(
                img, 1, "The Quiet Shore", "Moonlit Veiltail Betta  •  Sunken Harbor Pier", t, dur, p_txt, p_a, e_txt, e_a,
                "Next: Ep 02 — Entering the Water  •  Pixel Pond", cta_a, scene_fn=draw_scene,
            )
        return (18.0, False, 0.45, 9.6, 15.1, 6.2, fn)

    if ep_num == 2:
        def fn(t, dur):
            img = get_novelty_backdrop(2)
            d = ImageDraw.Draw(img)
            draw_nocturne_water_and_flora(d, 2, t)
            f1 = base.smooth_fish_state(t, WORLD_W * 0.50, 84.0, 330.0, 42.0, 0.24, 1.3)
            base.draw_bone_fish(d, *f1, SP_MIDNIGHT_DISCUS)
            p_txt, p_a, e_txt, e_a = (
                ("What is there left to ponder if you spent your years only watching from shore?", base.smooth_window(t, 1.3, 2.5, 9.6, 10.8),
                 "Dry hands keep clean pages, never knowing how cold the ocean feels.", base.smooth_window(t, 4.4, 5.6, 9.6, 10.8))
                if t < 10.8 else
                ("Step past the reflection. Let the surface break.", base.smooth_window(t, 11.0, 12.1, 16.0, 17.2), None, 0.0)
            )
            cta_a = base.smooth_window(t, 14.4, 15.3, 17.1, 18.0)
            return draw_nocturne_overlay(
                img, 2, "Entering the Water", "Midnight Banded Discus  •  Basalt Sea Arch", t, dur, p_txt, p_a, e_txt, e_a,
                "Next: Ep 03 — The Art of Noticing  •  Pixel Pond", cta_a,
                scene_fn=lambda od: (
                    vol2.draw_sky_moon_and_stars(od, 76.0, 31.0, 11.5, t, moon_rgb=(242, 232, 206), sky_bg=NOCTURNE_THEMES[2]["sky"]),
                    vol2.draw_moonlight_rays(od, t, ray_rgb=(110, 208, 225), strength=0.68),
                    draw_rich_fireflies(od, t, seed=402, gold_count=20, silver_count=8),
                ),
            )
        return (18.0, False, 0.55, 10.1, 16.0, 6.4, fn)

    if ep_num == 3:
        def fn(t, dur):
            img = get_novelty_backdrop(3)
            d = ImageDraw.Draw(img)
            draw_nocturne_water_and_flora(d, 3, t)
            base.draw_seahorse(d, 224.0 - t * 4.5, 345.0 + math.sin(t * 1.3) * 11.0, -1, t * 1.9)
            # Graceful trio of translucent silver-emerald needlefish gliding between ruin columns
            for m_i in range(3):
                mx = ((52.0 + t * (19.0 + m_i * 2.5) + m_i * 34.0) % (WORLD_W + 40.0)) - 20.0
                my = 278.0 + m_i * 24.0 + math.sin(t * 1.5 + m_i * 1.3) * 9.0
                draw_needle_minnow(d, mx, my, 1, t * 4.2 + m_i, hex_rgb(0x74F2CE), hex_rgb(0xE8FFF6))
            p_txt, p_a, e_txt, e_a = (
                ("Nothing is truly wasted when you keep your eyes open to the dark.", base.smooth_window(t, 1.3, 2.5, 9.8, 11.0),
                 "A swaying reed, a warm lantern, a slow breath beneath the stars.", base.smooth_window(t, 4.6, 5.8, 9.8, 11.0))
                if t < 11.0 else
                ("Every quiet second counts if you are awake to hold it.", base.smooth_window(t, 11.2, 12.3, 16.0, 17.2), None, 0.0)
            )
            cta_a = base.smooth_window(t, 14.4, 15.3, 17.1, 18.0)
            return draw_nocturne_overlay(
                img, 3, "The Art of Noticing", "Golden Seahorse & Glass Needlefish  •  Sunken Ruin Columns", t, dur, p_txt, p_a, e_txt, e_a,
                "Next: Ep 04 — An Unlikely Miracle  •  Pixel Pond", cta_a,
                scene_fn=lambda od: (
                    vol2.draw_sky_moon_and_stars(od, 242.0, 31.0, 11.5, t, moon_rgb=(232, 245, 236), sky_bg=NOCTURNE_THEMES[3]["sky"]),
                    vol2.draw_moonlight_rays(od, t, ray_rgb=(130, 230, 200), strength=0.68),
                    draw_rich_fireflies(od, t, seed=403, gold_count=22, silver_count=10),
                ),
            )
        return (18.0, False, 0.50, 9.8, 14.8, 6.8, fn)

    if ep_num == 4:
        def fn(t, dur):
            img = get_novelty_backdrop(4)
            d = ImageDraw.Draw(img)
            draw_nocturne_water_and_flora(d, 4, t)
            base.draw_moon_jelly(d, 82.0 + t * 7.8, 235.0 + math.sin(t * 1.0) * 14.0, t * 2.0)
            base.draw_moon_jelly(d, 248.0 - t * 6.0, 320.0 + math.cos(t * 0.9) * 12.0, t * 1.8 + 1.5)
            f1 = base.smooth_fish_state(t, WORLD_W * 0.50, 76.0, 390.0, 34.0, 0.25, 2.0)
            base.draw_bone_fish(d, *f1, SP_OPAL_CLOWN)
            p_txt, p_a, e_txt, e_a = (
                ("At midnight it still feels impossible that any of this is real.", base.smooth_window(t, 1.3, 2.5, 9.6, 10.8),
                 "Out of a vast, silent void — ocean swell, starlight, and drifting glow.", base.smooth_window(t, 4.4, 5.6, 9.6, 10.8))
                if t < 10.8 else
                ("And somehow the current keeps carrying us forward.", base.smooth_window(t, 11.0, 12.1, 16.0, 17.2), None, 0.0)
            )
            cta_a = base.smooth_window(t, 14.4, 15.3, 17.1, 18.0)
            return draw_nocturne_overlay(
                img, 4, "An Unlikely Miracle", "Twin Moon Jellyfish & Opal Clownfish  •  Deep Kelp Cathedral", t, dur, p_txt, p_a, e_txt, e_a,
                "Next: Ep 05 — This Single Witness  •  Pixel Pond", cta_a,
                scene_fn=lambda od: (
                    vol2.draw_sky_moon_and_stars(od, 160.0, 30.0, 12.5, t, moon_rgb=(218, 232, 250), sky_bg=NOCTURNE_THEMES[4]["sky"]),
                    vol2.draw_moonlight_rays(od, t, ray_rgb=(145, 180, 255), strength=0.84),
                    draw_rich_fireflies(od, t, seed=404, gold_count=18, silver_count=12),
                ),
            )
        return (18.0, False, 0.40, 10.4, 16.2, 6.4, fn)

    if ep_num == 5:
        def fn(t, dur):
            img = get_novelty_backdrop(5)
            d = ImageDraw.Draw(img)
            draw_nocturne_water_and_flora(d, 5, t)
            f1 = base.smooth_fish_state(t, WORLD_W * 0.50, 86.0, 345.0, 42.0, 0.25, 0.8)
            base.draw_bone_fish(d, *f1, SP_KOHAKU_KOI)
            p_txt, p_a, e_txt, e_a = (
                ("Stranger still that I happen to be the one watching it tonight.", base.smooth_window(t, 1.3, 2.5, 10.2, 11.5),
                 "One small heartbeat floating between the seabed and the moon.", base.smooth_window(t, 4.8, 6.0, 10.2, 11.5))
                if t < 11.5 else
                ("No reason at all — and yet, here we are.", base.smooth_window(t, 11.7, 12.8, 17.8, 19.0), None, 0.0)
            )
            cta_a = base.smooth_window(t, 16.2, 17.1, 19.0, 20.0)
            return draw_nocturne_overlay(
                img, 5, "This Single Witness", "Calico Kohaku Koi  •  Floating Torii Shrine", t, dur, p_txt, p_a, e_txt, e_a,
                "Next: Ep 06 — On the Heavier Nights  •  Pixel Pond", cta_a,
                scene_fn=lambda od: (
                    vol2.draw_sky_moon_and_stars(od, 256.0, 31.0, 12.0, t, sky_bg=NOCTURNE_THEMES[5]["sky"]),
                    vol2.draw_floating_paper_lantern(od, 112.0 + t * 4.5, surface_wave_y(112.0 + t * 4.5, t) + 1.0, t, 0.4, 1.02),
                    draw_rich_fireflies(od, t, seed=405, gold_count=22, silver_count=8),
                ),
            )
        return (20.0, False, 0.48, 9.9, 15.6, 7.2, fn)

    if ep_num == 6:
        def fn(t, dur):
            img = get_novelty_backdrop(6)
            d = ImageDraw.Draw(img)
            draw_nocturne_water_and_flora(d, 6, t)
            ax, ay, a_sc, a_p, a_sw, _ = base.smooth_fish_state(t, WORLD_W * 0.48, 76.0, 355.0, 38.0, 0.24, 1.2)
            draw_royal_angelfish(d, ax, ay, a_sc, a_p, a_sw, hex_rgb(0xFF9C5E), hex_rgb(0xFFD88A), hex_rgb(0xFFF6E8))
            p_txt, p_a, e_txt, e_a = (
                ("When the rain turns cold and the week feels too heavy, I come back to that thought.", base.smooth_window(t, 1.3, 2.5, 10.2, 11.5),
                 "Even through the ache, simply being awake in this world is astonishing.", base.smooth_window(t, 4.8, 6.0, 10.2, 11.5))
                if t < 11.5 else
                ("Let the storm wash over the glass. Stay until it clears.", base.smooth_window(t, 11.7, 12.8, 17.8, 19.0), None, 0.0)
            )
            cta_a = base.smooth_window(t, 16.2, 17.1, 19.0, 20.0)

            def draw_storm_lighthouse(od):
                # Slow breathing lighthouse light beam across the rainy midnight sky
                wl = px(WATER_Y)
                lx, ly = px(264), wl - 142
                pulse = 0.45 + 0.55 * (0.5 + 0.5 * math.sin(t * 0.85))
                vol2.draw_glow_orb(od, lx, ly, 78.0, (255, 220, 140), alpha=0.65 * pulse)
                od.polygon([(lx - 4, ly - 5), (0, ly - 75), (0, ly + 42), (lx - 4, ly + 5)], fill=(255, 224, 152, int(28 * pulse)))
                vol2.draw_midnight_rain(od, t, rain_rgb=(202, 218, 232), ripple_rgb=(255, 206, 130))
                draw_rich_fireflies(od, t, seed=406, gold_count=20, silver_count=8)

            return draw_nocturne_overlay(
                img, 6, "On the Heavier Nights", "Royal Ember Angelfish  •  Stormy Coastal Lighthouse", t, dur, p_txt, p_a, e_txt, e_a,
                "Next: Ep 07 — What Refuses to Fade  •  Pixel Pond", cta_a, scene_fn=draw_storm_lighthouse,
            )
        return (20.0, True, 0.85, 9.4, 14.5, 7.4, fn)

    if ep_num == 7:
        def fn(t, dur):
            img = get_novelty_backdrop(7)
            d = ImageDraw.Draw(img)
            draw_nocturne_water_and_flora(d, 7, t)
            ax, ay, a_sc, a_p, a_sw, a_tb = base.smooth_fish_state(t, WORLD_W * 0.50, 74.0, 335.0, 44.0, 0.25, 0.2)
            base.draw_bone_fish(d, ax, ay, a_sc, a_p, a_sw, a_tb, SP_LANTERN_ANGLER)
            eff_d = a_sc if abs(a_sc) >= 0.14 else (0.14 if a_sc >= 0 else -0.14)
            lx, ly = ax + eff_d * 40.0, ay - 4.0
            p_txt, p_a, e_txt, e_a = (
                ("Deep down, the dreaming part of us never really accepts an ending.", base.smooth_window(t, 1.3, 2.5, 9.6, 10.8),
                 "Even in the blackest trench, it still reaches out with a tiny spark.", base.smooth_window(t, 4.4, 5.6, 9.6, 10.8))
                if t < 10.8 else
                ("Wonder keeps swimming long after daylight is gone.", base.smooth_window(t, 11.0, 12.1, 16.0, 17.2), None, 0.0)
            )
            cta_a = base.smooth_window(t, 14.4, 15.3, 17.1, 18.0)
            return draw_nocturne_overlay(
                img, 7, "What Refuses to Fade", "Deep-Sea Lantern Angler  •  Abyssal Canyon Chasm", t, dur, p_txt, p_a, e_txt, e_a,
                "Next: Ep 08 — Marks in the Dark  •  Pixel Pond", cta_a,
                scene_fn=lambda od: (
                    vol2.draw_sky_moon_and_stars(od, 246.0, 31.0, 12.0, t, moon_rgb=(218, 236, 255), sky_bg=NOCTURNE_THEMES[7]["sky"]),
                    vol2.draw_glow_orb(od, px(lx), px(ly), 135.0, (128, 252, 232), alpha=0.58),
                    vol2.draw_glow_orb(od, px(lx), px(ly), 60.0, (255, 240, 182), alpha=0.78),
                    draw_rich_fireflies(od, t, seed=407, gold_count=20, silver_count=10),
                ),
            )
        return (18.0, False, 0.42, 10.2, 15.8, 6.5, fn)

    if ep_num == 8:
        def fn(t, dur):
            img = get_novelty_backdrop(8)
            d = ImageDraw.Draw(img)
            draw_nocturne_water_and_flora(d, 8, t)
            if t < 4.9:
                bx = 46.0 + t * 22.0
                base.draw_floating_bottle(d, bx, surface_wave_y(bx, t) + 1.8, math.sin(t * 1.5) * 0.12 - 0.06, 1, t * 2.0, NOCTURNE_THEMES[8]["surf"])
            mx = 54.0 + t * 11.2
            my = 412.0 + math.sin(t * 0.9) * 14.0
            card_a = base.smooth_window(t, 5.0, 6.1, 15.8, 16.9)
            art_p = max(0.0, min(1.0, (t - 5.6) / 5.4))

            # Render Manta Ray & Fireflies first on an ambient overlay, then Bottle Card cleanly on top
            amb = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ad = ImageDraw.Draw(amb)
            vol3.draw_manta_ray(d, ad, mx, my, 1, t * 2.2, glow_strength=0.95)
            draw_rich_fireflies(ad, t, seed=408, gold_count=18, silver_count=8)
            img = Image.alpha_composite(img.convert("RGBA"), amb).convert("RGB")

            img = draw_quill_bottle_card(
                img, card_a, "Ink Against the Tide",
                "Perhaps putting words to paper is how a fleeting heart argues with time — carving a small lamp out of ink so something warm outlives the night.",
                "— Notes by the midnight cove", art_p,
            )
            p_a = base.smooth_window(t, 1.1, 2.1, 4.2, 5.0)
            cta_a = base.smooth_window(t, 16.6, 17.5, 19.1, 20.0)
            return draw_nocturne_overlay(
                img, 8, "Marks in the Dark", "Silver Moon Manta Ray  •  Driftwood Cove", t, dur,
                "A sealed bottle drifted into the cove carrying a late-night thought...", p_a,
                cta_text="Next: Ep 09 — The Reckless Plunge  •  Pixel Pond", cta_alpha=cta_a,
            )
        return (20.0, False, 0.55, 9.7, 15.2, 11.8, fn)

    if ep_num == 9:
        def fn(t, dur):
            img = get_novelty_backdrop(9)
            d = ImageDraw.Draw(img)
            draw_nocturne_water_and_flora(d, 9, t)
            # Graceful plunge from high beside the coastal stone slabs down into luminous depths
            u = min(1.0, max(0.0, (t - 1.4) / 14.2))
            ease = u * u * (3.0 - 2.0 * u)
            dx = 88.0 + ease * 158.0 + math.sin(t * 0.9) * 12.0
            dy = 175.0 + ease * 195.0 + math.sin(t * 1.3) * 9.0
            draw_swordtail_fish(d, dx, dy, 0.92, 0.24 * (1.0 - u * 0.72), t * 4.4, hex_rgb(0x64B8FF), hex_rgb(0x98ECFF), hex_rgb(0xF4FAFF))
            base.draw_sea_turtle(d, 278.0 - t * 10.5, 275.0 + math.sin(t * 1.1) * 12.0, -1, t * 2.0)
            p_txt, p_a, e_txt, e_a = (
                ("The same unnamed pulse that once made me leap from high coastal stone into deep water...", base.smooth_window(t, 1.3, 2.5, 10.6, 11.8),
                 "Before I knew all the careful reasons to stay dry on the ledge...", base.smooth_window(t, 5.2, 6.4, 10.6, 11.8))
                if t < 11.8 else
                ("Never really left. It only grew quieter.", base.smooth_window(t, 12.0, 13.1, 17.8, 19.0), None, 0.0)
            )
            cta_a = base.smooth_window(t, 16.2, 17.1, 19.0, 20.0)
            return draw_nocturne_overlay(
                img, 9, "The Reckless Plunge", "Sapphire Swordtail & Sea Turtle  •  Coastal Stone Cliffs", t, dur, p_txt, p_a, e_txt, e_a,
                "Next: Ep 10 — Why We Keep Writing (Finale)", cta_a,
                scene_fn=lambda od: (
                    vol2.draw_sky_moon_and_stars(od, 248.0, 31.0, 12.0, t, sky_bg=NOCTURNE_THEMES[9]["sky"]),
                    vol2.draw_origami_paper_boat(od, 146.0 + t * 7.2, surface_wave_y(146.0 + t * 7.2, t) + 1.0, math.sin(t * 1.5) * 0.10, t, 1.06),
                    vol2.draw_moonlight_rays(od, t, ray_rgb=(115, 205, 245), strength=0.72),
                    draw_rich_fireflies(od, t, seed=409, gold_count=20, silver_count=10),
                ),
            )
        return (20.0, False, 0.50, 9.5, 14.9, 7.6, fn)

    # EPISODE 10 (22s — FINALE)
    def fn10(t, dur):
        img = get_novelty_backdrop(10)
        d = ImageDraw.Draw(img)
        draw_nocturne_water_and_flora(d, 10, t)
        bx = WORLD_W - 42.0 - t * 9.8
        base.draw_floating_bottle(d, bx, surface_wave_y(bx, t) + 1.8, math.sin(t * 1.5) * 0.12 + 0.08, -1, t * 2.0, NOCTURNE_THEMES[10]["surf"])
        f1 = base.smooth_fish_state(t, WORLD_W * 0.48, 84.0, 315.0, 42.0, 0.25, 0.4)
        f2 = base.smooth_fish_state(t, WORLD_W * 0.52, 82.0, 400.0, 36.0, 0.22, 3.2)
        base.draw_bone_fish(d, *f1, SP_CELESTIAL_BETTA)
        base.draw_bone_fish(d, *f2, SP_GOLD_KOI)

        p_txt, p_a, e_txt, e_a = None, 0.0, None, 0.0
        if t < 7.6:
            p_txt = "...is the very same pulse that moves my hand across a blank page tonight."
            p_a = base.smooth_window(t, 1.2, 2.4, 6.4, 7.6)
            e_txt = "Even a faint light changes the shape of the night."
            e_a = base.smooth_window(t, 3.0, 4.2, 6.4, 7.6)
        elif t < 14.8:
            p_txt = "Not to outrun the dark — only to leave a warm trail before the tide turns."
            p_a = base.smooth_window(t, 7.8, 9.0, 13.6, 14.8)
        else:
            p_txt = "Stay awake. Dive deep."
            p_a = base.smooth_window(t, 15.0, 16.2, 20.2, 21.3)
            e_txt = "It is a strange wonder to be alive."
            e_a = base.smooth_window(t, 16.2, 17.3, 20.2, 21.3)

        cta_a = base.smooth_window(t, 17.4, 18.4, 21.0, 22.0)
        return draw_nocturne_overlay(
            img, 10, "Why We Keep Writing", "Celestial Betta & Gold Koi  •  Constellation Horizon", t, dur, p_txt, p_a, e_txt, e_a,
            "Pixel Pond  •  The Melancholy Tide  (10 / 10)", cta_a,
            scene_fn=lambda od: (
                vol2.draw_sky_moon_and_stars(od, 246.0, 30.0, 12.5, t, moon_rgb=(252, 240, 212), sky_bg=NOCTURNE_THEMES[10]["sky"]),
                vol2.draw_moonlight_rays(od, t, ray_rgb=(255, 224, 152), strength=0.68),
                vol2.draw_floating_paper_lantern(od, 62.0 + t * 4.8, surface_wave_y(62.0 + t * 4.8, t) + 1.0, t, 0.2, 1.04),
                draw_rich_fireflies(od, t, seed=410, gold_count=24, silver_count=12),
            ),
        )
    return (22.0, False, 0.45, 10.0, 15.8, 18.8, fn10)


def render_episode(ep_num: int):
    dur, rain, drop_rate, sw_a, sw_b, preview_t, frame_fn = build_episode(ep_num)
    fname = f"Melancholy Tide - Episode {ep_num:02d}.mp4"
    mp4_path = OUT_DIR / fname
    wav_path = OUT_DIR / f"melancholy_tide_ep_{ep_num:02d}.wav"

    synthesize_pure_ocean_waves(
        wav_path, dur, rain=rain, droplet_rate=drop_rate,
        swell_period_a=sw_a, swell_period_b=sw_b, seed=4000 + ep_num * 41,
    )

    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", str(wav_path),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest", "-movflags", "+faststart",
        str(mp4_path),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    total_frames = int(dur * FPS)
    preview_idx = int(preview_t * FPS)

    for fi in range(total_frames):
        t = fi / float(FPS)
        img = frame_fn(t, dur)
        if fi == preview_idx:
            img.save(PREVIEW_DIR / f"Melancholy Tide - Episode {ep_num:02d}.jpg", quality=88)
        proc.stdin.write(img.tobytes())

    proc.stdin.close()
    ret = proc.wait()
    wav_path.unlink(missing_ok=True)
    if ret != 0:
        raise RuntimeError(f"FFmpeg failed on {fname} (exit {ret})")
    sz_mb = mp4_path.stat().st_size / (1024 * 1024)
    return f"{fname} ({dur:.0f}s, {sz_mb:.2f} MB) OK"


def main():
    if len(sys.argv) > 2:
        episodes = [int(a) for a in sys.argv[2:]]
    else:
        episodes = list(range(1, 11))

    print(f"Rendering {len(episodes)} upgraded episodes of Pixel Pond — The Melancholy Tide into {OUT_DIR}...", flush=True)
    with concurrent.futures.ProcessPoolExecutor(max_workers=2) as pool:
        for res in pool.map(render_episode, episodes):
            print(f"  -> {res}", flush=True)
    print("ALL 10 UPGRADED MELANCHOLY TIDE EPISODES GENERATED SUCCESSFULLY!", flush=True)


if __name__ == "__main__":
    main()
