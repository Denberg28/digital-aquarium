#!/usr/bin/env python3
"""
Generate Volume II (Reels 06-10) — Nostalgic & Magical Floating-in-Water series
9:16 vertical (1080x1920, 30 FPS, H.264 + 44.1kHz stereo AAC) for YouTube Shorts
and Facebook Reels.

Reuses the exact Digital Aquarium OLED dark-glass vector engine from
generate_reels.py while adding nostalgic magical visuals (floating paper lanterns,
origami paper boat + animated doodle card, moonlight god-rays, bioluminescent
sea-fireflies, midnight rain ripples, sky crescent moon) and vintage tape-warm
Deep Sleep Rhodes + music-box shimmer + stereo deep-sea ocean waves.
"""

import math
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

# Ensure sibling import works regardless of working directory
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import generate_reels as base

W, H, FPS, SR = base.W, base.H, base.FPS, base.SR
UNIT_SCALE, WORLD_W, WORLD_H, WATER_Y = base.UNIT_SCALE, base.WORLD_W, base.WORLD_H, base.WATER_Y
px = base.px
hex_rgb = base.hex_rgb
blend = base.blend
surface_wave_y = base.surface_wave_y
floor_y = base.floor_y

OUT_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else SCRIPT_DIR
OUT_DIR.mkdir(parents=True, exist_ok=True)
PREVIEW_DIR = OUT_DIR / "previews"
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# Nostalgic & Magical Audio Engine (Vintage Rhodes + Starlight Celesta + Waves)
# ---------------------------------------------------------------------------
MAGIC_PROGS = {
    # Fmaj9 -> Dm9 -> Bbmaj7 -> C9sus4 (Warm nostalgic lantern feel)
    "lantern": (
        1.02,
        [
            (174.61, 220.00, [261.63, 329.63, 349.23, 392.00, 440.00, 523.25]),
            (146.83, 220.00, [261.63, 329.63, 349.23, 392.00, 440.00, 523.25]),
            (116.54, 174.61, [220.00, 261.63, 293.66, 349.23, 440.00, 523.25]),
            (130.81, 196.00, [233.08, 261.63, 293.66, 349.23, 392.00, 523.25]),
        ],
        [523.25, 659.25, 783.99],
    ),
    # Gmaj9 -> Em11 -> Cmaj9 -> D11 (Childhood origami dream)
    "origami": (
        0.98,
        [
            (196.00, 146.83, [246.94, 293.66, 329.63, 369.99, 440.00, 587.33]),
            (164.81, 123.47, [246.94, 293.66, 329.63, 392.00, 493.88, 587.33]),
            (130.81, 196.00, [246.94, 293.66, 329.63, 392.00, 493.88, 523.25]),
            (146.83, 220.00, [246.94, 293.66, 329.63, 392.00, 440.00, 587.33]),
        ],
        [587.33, 739.99, 880.00],
    ),
    # Dmaj9 -> Bm11 -> Gmaj9 -> A11 (Weightless bioluminescent float)
    "weightless": (
        1.06,
        [
            (146.83, 220.00, [277.18, 293.66, 329.63, 369.99, 440.00, 554.37]),
            (123.47, 185.00, [246.94, 293.66, 329.63, 369.99, 440.00, 493.88]),
            (196.00, 146.83, [246.94, 293.66, 329.63, 369.99, 493.88, 587.33]),
            (110.00, 164.81, [246.94, 277.18, 329.63, 369.99, 440.00, 554.37]),
        ],
        [554.37, 659.25, 880.00],
    ),
    # Cmaj9 -> Am11 -> Fmaj9 -> G11 (Warm midnight rain nostalgia)
    "rain": (
        1.04,
        [
            (130.81, 196.00, [246.94, 261.63, 293.66, 329.63, 392.00, 493.88]),
            (110.00, 164.81, [246.94, 261.63, 293.66, 329.63, 392.00, 440.00]),
            (174.61, 220.00, [261.63, 293.66, 329.63, 349.23, 440.00, 523.25]),
            (196.00, 146.83, [246.94, 261.63, 293.66, 349.23, 392.00, 493.88]),
        ],
        [523.25, 587.33, 783.99],
    ),
    # Ebmaj9 -> Cm11 -> Abmaj9 -> Bb11 (Ghibli-esque twilight tide)
    "constellation": (
        1.00,
        [
            (155.56, 233.08, [293.66, 311.13, 349.23, 392.00, 466.16, 587.33]),
            (130.81, 196.00, [233.08, 293.66, 311.13, 349.23, 392.00, 466.16]),
            (207.65, 155.56, [261.63, 311.13, 349.23, 392.00, 466.16, 523.25]),
            (116.54, 174.61, [233.08, 261.63, 311.13, 349.23, 466.16, 587.33]),
        ],
        [587.33, 698.46, 932.33],
    ),
}


def synthesize_nostalgic_audio(wav_path: Path, dur_sec: float, mood_key: str, chime_times=None, rain=False, seed=700):
    rng = np.random.default_rng(seed)
    n_samples = int(dur_sec * SR)
    dry_l = np.zeros(n_samples, dtype=np.float64)
    dry_r = np.zeros(n_samples, dtype=np.float64)

    beat, bars, chimes = MAGIC_PROGS[mood_key]
    motifs = [[0, 2, 4], [1, 3, 5], [2, 4, 3], [4, 2, 1]]

    def add_vintage_rhodes(t0, freq, vel, note_dur, pan=0.0):
        s0 = int(t0 * SR)
        if s0 >= n_samples:
            return
        length = min(int(note_dur * SR), n_samples - s0)
        if length <= 16:
            return
        t = np.arange(length, dtype=np.float64) / SR
        # Silky 68ms bloom attack + long warm decay
        atk = np.minimum(1.0, t / 0.068)
        atk_env = 0.5 - 0.5 * np.cos(atk * math.pi)
        ratio = t / note_dur
        dec_env = np.exp(-3.0 * ratio) * (1.0 - ratio * ratio)
        env = atk_env * dec_env * vel

        # Gentle nostalgic tape wow/flutter (±0.11% slow drift)
        phase_mod = 0.0011 * np.sin(2.0 * math.pi * 0.44 * (t + t0))
        w = 2.0 * math.pi * freq * (t + phase_mod * 0.16)
        p1 = np.sin(w)
        p2 = np.sin(w * 2.0 + 0.55 * t) * (0.23 * np.exp(-1.5 * ratio))
        p3 = np.sin(w * 3.0 - 0.25 * t) * (0.055 * np.exp(-2.8 * ratio))
        sig = (p1 + p2 + p3) * env

        ang = (max(-0.85, min(0.85, pan)) + 1.0) * (math.pi * 0.25)
        dry_l[s0 : s0 + length] += sig * math.cos(ang)
        dry_r[s0 : s0 + length] += sig * math.sin(ang)

    def add_starlight_celesta(t0, freq, vel, note_dur, pan=0.0):
        s0 = int(t0 * SR)
        if s0 >= n_samples:
            return
        length = min(int(note_dur * SR), n_samples - s0)
        if length <= 16:
            return
        t = np.arange(length, dtype=np.float64) / SR
        atk = np.minimum(1.0, t / 0.024)
        atk_env = 0.5 - 0.5 * np.cos(atk * math.pi)
        ratio = t / note_dur
        env = atk_env * np.exp(-4.2 * ratio) * (1.0 - ratio * ratio) * vel
        sig = (
            np.sin(2.0 * math.pi * freq * t)
            + 0.18 * np.sin(2.0 * math.pi * (freq * 2.0) * t) * np.exp(-3.0 * ratio)
        ) * env
        ang = (max(-0.85, min(0.85, pan)) + 1.0) * (math.pi * 0.25)
        dry_l[s0 : s0 + length] += sig * math.cos(ang)
        dry_r[s0 : s0 + length] += sig * math.sin(ang)

    t_cur = 0.22
    bar_idx = 0
    while t_cur < dur_sec - 0.9:
        root, color, mel = bars[bar_idx % len(bars)]
        add_vintage_rhodes(t_cur, root, 0.19, beat * 4.5, pan=-0.16)
        add_vintage_rhodes(t_cur + 0.14, color, 0.145, beat * 4.1, pan=0.14)
        m = motifs[bar_idx % len(motifs)]
        add_vintage_rhodes(t_cur + beat * 1.0, mel[m[0]], 0.16, beat * 3.8, pan=-0.22)
        add_vintage_rhodes(t_cur + beat * 2.18, mel[m[1]], 0.145, beat * 3.6, pan=0.22)
        add_vintage_rhodes(t_cur + beat * 3.22, mel[m[2]], 0.12, beat * 3.3, pan=-0.06)
        # Delicate high-octave starlight celesta sparkle (1 or 2 drops per bar)
        add_starlight_celesta(t_cur + beat * 1.55, mel[m[2]] * 2.0, 0.036, 2.8, pan=0.34 if bar_idx % 2 == 0 else -0.34)
        if bar_idx % 2 == 1:
            add_starlight_celesta(t_cur + beat * 3.60, mel[m[0]] * 2.0, 0.028, 2.6, pan=-0.28)
        bar_idx += 1
        t_cur += beat * 4.0

    if chime_times:
        for ct in chime_times:
            add_vintage_rhodes(ct, chimes[0] * 0.5, 0.15, 3.8, pan=-0.22)
            add_starlight_celesta(ct + 0.08, chimes[0], 0.060, 3.4, pan=-0.10)
            add_starlight_celesta(ct + 0.22, chimes[1], 0.055, 3.6, pan=0.14)
            add_starlight_celesta(ct + 0.36, chimes[2], 0.048, 3.8, pan=0.30)

    # Lush 3.0s velvet stereo shimmer reverb
    ir_len = int(3.0 * SR)
    ir_t = np.arange(ir_len, dtype=np.float64) / SR
    ir_env = np.exp(-2.35 * ir_t) * np.minimum(1.0, ir_t / 0.022)
    ir_l = rng.standard_normal(ir_len) * ir_env
    ir_r = rng.standard_normal(ir_len) * ir_env
    ir_fft_l = np.fft.rfft(ir_l)
    ir_fft_r = np.fft.rfft(ir_r)
    freqs_ir = np.fft.rfftfreq(ir_len, 1.0 / SR)
    lp_ir = 1.0 / (1.0 + (freqs_ir / 1450.0) ** 2)
    ir_l = np.fft.irfft(ir_fft_l * lp_ir, n=ir_len)
    ir_r = np.fft.irfft(ir_fft_r * lp_ir, n=ir_len)
    ir_norm = max(np.sqrt(np.sum(ir_l ** 2)), 1e-6)
    ir_l /= ir_norm
    ir_r /= ir_norm

    n_fft = 1 << (n_samples + ir_len - 1).bit_length()
    wet_l = np.fft.irfft(np.fft.rfft(dry_l, n=n_fft) * np.fft.rfft(ir_l, n=n_fft), n=n_fft)[:n_samples]
    wet_r = np.fft.irfft(np.fft.rfft(dry_r, n=n_fft) * np.fft.rfft(ir_r, n=n_fft), n=n_fft)[:n_samples]
    rhodes_l = dry_l * 0.62 + wet_l * 0.56
    rhodes_r = dry_r * 0.62 + wet_r * 0.56

    # Infinite Stereo Deep Sea Ocean Waves (warm weightless surf swell)
    t_arr = np.arange(n_samples, dtype=np.float64) / SR
    wn_l = rng.standard_normal(n_samples)
    wn_r = rng.standard_normal(n_samples)
    freqs = np.fft.rfftfreq(n_samples, 1.0 / SR)
    deep_filt = 1.0 / (1.0 + (freqs / 170.0) ** 2)
    foam_filt = (1.0 / (1.0 + (freqs / 560.0) ** 2)) * (freqs / (freqs + 75.0))
    deep_l = np.fft.irfft(np.fft.rfft(wn_l) * deep_filt, n=n_samples)
    deep_r = np.fft.irfft(np.fft.rfft(wn_r) * deep_filt, n=n_samples)
    foam_l = np.fft.irfft(np.fft.rfft(wn_l) * foam_filt, n=n_samples)
    foam_r = np.fft.irfft(np.fft.rfft(wn_r) * foam_filt, n=n_samples)
    deep_l /= max(np.std(deep_l), 1e-6)
    deep_r /= max(np.std(deep_r), 1e-6)
    foam_l /= max(np.std(foam_l), 1e-6)
    foam_r /= max(np.std(foam_r), 1e-6)

    sw_a = 0.5 - 0.5 * np.cos(2.0 * math.pi * (t_arr / 9.2 + 0.14))
    sw_b = 0.5 - 0.5 * np.cos(2.0 * math.pi * (t_arr / 14.3 + 0.58))
    swell = np.clip(sw_a * 0.65 + sw_b * 0.35, 0.0, 1.0)
    surf_env = 0.16 + (swell ** 1.35) * 0.84
    pan_lfo = np.sin(2.0 * math.pi * t_arr / 17.0) * 0.22
    w_l = (deep_l * 0.082 * (0.45 + surf_env * 0.55) + foam_l * 0.028 * (surf_env ** 1.5)) * (1.0 - pan_lfo)
    w_r = (deep_r * 0.082 * (0.45 + surf_env * 0.55) + foam_r * 0.028 * (surf_env ** 1.5)) * (1.0 + pan_lfo)

    # Optional soft midnight rain silk & quiet droplet plinks (Reel 09)
    if rain:
        rn_l = rng.standard_normal(n_samples)
        rn_r = rng.standard_normal(n_samples)
        rain_filt = (1.0 / (1.0 + (freqs / 2400.0) ** 2)) * (freqs / (freqs + 420.0))
        r_l = np.fft.irfft(np.fft.rfft(rn_l) * rain_filt, n=n_samples)
        r_r = np.fft.irfft(np.fft.rfft(rn_r) * rain_filt, n=n_samples)
        r_l /= max(np.std(r_l), 1e-6)
        r_r /= max(np.std(r_r), 1e-6)
        w_l += r_l * 0.032
        w_r += r_r * 0.032
        # Soft water-surface droplet resonances
        for _ in range(int(dur_sec * 3.8)):
            dt = rng.uniform(0.3, dur_sec - 0.6)
            s0 = int(dt * SR)
            dlen = min(int(0.085 * SR), n_samples - s0)
            if dlen > 16:
                tt = np.arange(dlen, dtype=np.float64) / SR
                f0 = rng.uniform(720.0, 1650.0)
                chirp = f0 * (1.0 + 0.55 * (tt / 0.085))
                drop = np.sin(2.0 * math.pi * chirp * tt) * np.exp(-38.0 * tt) * rng.uniform(0.012, 0.028)
                dp = rng.uniform(-0.7, 0.7)
                w_l[s0 : s0 + dlen] += drop * (0.5 - 0.4 * dp)
                w_r[s0 : s0 + dlen] += drop * (0.5 + 0.4 * dp)

    out_l = rhodes_l + w_l
    out_r = rhodes_r + w_r

    # Smooth fade-in (1.0s) and fade-out (1.6s)
    fi = int(1.0 * SR)
    fo = int(1.6 * SR)
    out_l[:fi] *= np.linspace(0.0, 1.0, fi)
    out_r[:fi] *= np.linspace(0.0, 1.0, fi)
    out_l[-fo:] *= np.linspace(1.0, 0.0, fo)
    out_r[-fo:] *= np.linspace(1.0, 0.0, fo)

    out_l = np.tanh(out_l * 1.12) * 0.88
    out_r = np.tanh(out_r * 1.12) * 0.88
    interleaved = np.empty(n_samples * 2, dtype=np.int16)
    interleaved[0::2] = np.clip(out_l * 32767.0, -32767, 32767).astype(np.int16)
    interleaved[1::2] = np.clip(out_r * 32767.0, -32767, 32767).astype(np.int16)

    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(interleaved.tobytes())


# ---------------------------------------------------------------------------
# Magical & Nostalgic Floating-in-Water Visual Primitives
# ---------------------------------------------------------------------------
def draw_glow_orb(od, x_px, y_px, radius_px, rgb, alpha=1.0):
    if alpha <= 0.01 or radius_px <= 1:
        return
    # Soft 4-ring radial aura (crisp & luminous on pure #000000 OLED)
    layers = [(1.0, 0.09), (0.68, 0.16), (0.40, 0.30), (0.18, 0.72)]
    for scale, a_mul in layers:
        r = radius_px * scale
        a = int(255 * alpha * a_mul)
        if a > 1:
            od.ellipse((x_px - r, y_px - r, x_px + r, y_px + r), fill=(rgb[0], rgb[1], rgb[2], a))


def draw_sky_moon_and_stars(od, x_u, y_u, r_u, t, moon_rgb=(245, 234, 206), sky_bg=(5, 16, 26)):
    mx, my, mr = px(x_u), px(y_u), px(r_u)
    draw_glow_orb(od, mx, my, mr * 2.8, moon_rgb, alpha=0.35)
    od.ellipse((mx - mr, my - mr, mx + mr, my + mr), fill=(*moon_rgb, 240))
    # Crescent shadow cutout
    od.ellipse(
        (mx + mr * 0.40 - mr * 0.88, my - mr * 0.22 - mr * 0.88, mx + mr * 0.40 + mr * 0.88, my - mr * 0.22 + mr * 0.88),
        fill=(*sky_bg, 245),
    )
    # Soft twinkling stars in the upper night band above WATER_Y
    stars = [(44, 28), (92, 42), (146, 22), (205, 38), (278, 30), (68, 52), (235, 50)]
    for i, (sx_u, sy_u) in enumerate(stars):
        tw = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(t * (1.4 + i * 0.27) + i * 1.7))
        sx, sy = px(sx_u), px(sy_u)
        sr = (3.5 + (i % 2) * 2.5) * tw
        a = int(215 * tw)
        od.line((sx - sr, sy, sx + sr, sy), fill=(*moon_rgb, a), width=2)
        od.line((sx, sy - sr, sx, sy + sr), fill=(*moon_rgb, a), width=2)


def draw_moonlight_rays(od, t, ray_rgb=(120, 215, 245), strength=1.0):
    # Subtle slanted underwater god-rays swaying gently from the water surface
    rays = [(65, 52, 0.0), (145, 68, 1.4), (228, 56, 2.7)]
    for base_x_u, width_u, ph in rays:
        sway = math.sin(t * 0.55 + ph) * 14.0
        pulse = (0.55 + 0.45 * math.sin(t * 0.7 + ph)) * strength
        x0 = px(base_x_u + sway)
        x1 = px(base_x_u + width_u + sway)
        y_top = px(WATER_Y + 2)
        y_bot = px(WORLD_H - 95)
        slant = px(48 + math.sin(t * 0.35 + ph) * 12)
        a = int(20 * pulse)
        if a > 1:
            od.polygon(
                [(x0, y_top), (x1, y_top), (x1 + slant, y_bot), (x0 + slant * 0.7, y_bot)],
                fill=(ray_rgb[0], ray_rgb[1], ray_rgb[2], a),
            )


def draw_floating_paper_lantern(od, x_u, y_u, t, phase=0.0, scale=1.0):
    lx, ly = px(x_u), px(y_u)
    flicker = 0.88 + 0.12 * math.sin(t * 5.2 + phase)
    warm_gold = (255, 206, 118)
    deep_amber = (255, 146, 68)
    cream = (255, 244, 214)

    # Warm ambient halo above & around the lantern
    draw_glow_orb(od, lx, ly - 24 * scale, 118 * scale, warm_gold, alpha=0.58 * flicker)

    # Shimmering reflection bars rippling downward into the dark water!
    for ri in range(7):
        ry = ly + 18 * scale + ri * 22 * scale
        rw = (38 - ri * 4.5) * scale + math.sin(t * 3.1 + ri * 0.9 + phase) * 8.0
        ra = int(max(12, (165 - ri * 22) * flicker))
        rcol = warm_gold if ri % 2 == 0 else deep_amber
        od.line((lx - rw, ry, lx + rw, ry), fill=(*rcol, ra), width=max(2, int(5 * scale)))

    # Wooden raft base floating flush on the wave
    bw = 30 * scale
    od.rounded_rectangle((lx - bw, ly - 4 * scale, lx + bw, ly + 8 * scale), radius=4, fill=(92, 62, 42, 235))
    # Translucent glowing paper lantern body
    lw, lh = 22 * scale, 48 * scale
    od.rounded_rectangle(
        (lx - lw, ly - lh - 2 * scale, lx + lw, ly - 2 * scale),
        radius=8,
        fill=(255, 184, 92, int(218 * flicker)),
        outline=(255, 238, 198, 230),
        width=2,
    )
    # Inner candle flame glow
    od.ellipse(
        (lx - 10 * scale, ly - lh * 0.56 - 10 * scale, lx + 10 * scale, ly - lh * 0.56 + 10 * scale),
        fill=(*cream, int(235 * flicker)),
    )
    # Lantern top rim
    od.line((lx - lw + 3, ly - lh - 2 * scale, lx + lw - 3, ly - lh - 2 * scale), fill=(120, 78, 48, 220), width=4)


def draw_origami_paper_boat(od, x_u, y_u, tilt, t, scale=1.0):
    bx, by = px(x_u), px(y_u)
    ca, sa = math.cos(tilt), math.sin(tilt)

    def xf(lx, ly):
        lx *= scale * UNIT_SCALE
        ly *= scale * UNIT_SCALE
        return bx + lx * ca - ly * sa, by + lx * sa + ly * ca

    ivory = (245, 240, 224)
    gold = (245, 214, 146)
    aqua = (134, 232, 245)

    # Soft dreamy glow halo around the floating paper boat
    draw_glow_orb(od, bx, by - 14 * scale, 105 * scale, gold, alpha=0.45)

    # Trailing stardust wake behind the boat
    for i in range(6):
        tx = bx - (26 + i * 24) * scale
        ty = by + 6 + math.sin(t * 2.8 + i) * 5.0
        a = int(max(18, 175 - i * 28))
        r = max(2.0, (5.5 - i * 0.7) * scale)
        od.ellipse((tx - r, ty - r, tx + r, ty + r), fill=(*aqua, a))

    # Rippling silver water lines right beneath the hull
    for ri in range(3):
        ry = by + (14 + ri * 15) * scale
        rw = (46 - ri * 12) * scale + math.sin(t * 2.6 + ri) * 6.0
        od.line((bx - rw, ry, bx + rw, ry), fill=(*aqua, int(130 - ri * 35)), width=3)

    # Crisp folded origami hull + central triangular sail
    hull = [xf(-17, -4), xf(17, -4), xf(10, 4), xf(-10, 4)]
    sail = [xf(-8, -4), xf(0, -19), xf(8, -4)]
    crease = [xf(0, -19), xf(0, 4)]
    od.polygon(hull, fill=(*ivory, 225), outline=(*gold, 245))
    od.polygon(sail, fill=(255, 250, 236, 235), outline=(*gold, 250))
    od.line(crease, fill=(210, 184, 130, 210), width=3)


def draw_magic_fireflies(od, t, rgb=(255, 224, 138), count=16, allow_sky=True, seed=1):
    for i in range(count):
        # Smooth organic drifting paths
        fx_u = ((i * 41.7 + seed * 13.0 + t * (4.5 + (i % 4) * 1.4)) % (WORLD_W + 16)) - 8
        y_min = 18.0 if (allow_sky and i % 3 == 0) else (WATER_Y + 14.0)
        y_span = (WORLD_H - 95.0) - y_min
        fy_u = y_min + ((i * 79.3 + seed * 29.0 - t * (3.2 + (i % 3) * 1.1)) % y_span) + math.sin(t * 1.3 + i) * 7.0
        pulse = 0.25 + 0.75 * (0.5 + 0.5 * math.sin(t * (1.8 + (i % 5) * 0.35) + i * 2.1))
        r = (14.0 + (i % 3) * 6.0) * (0.75 + 0.25 * pulse)
        draw_glow_orb(od, px(fx_u), px(fy_u), r, rgb, alpha=0.82 * pulse)


def draw_midnight_rain(od, t, rain_rgb=(196, 220, 240), ripple_rgb=(255, 206, 128)):
    # Gentle diagonal rain streaks above the water surface
    for i in range(22):
        cycle = (t * (1.35 + (i % 4) * 0.18) + i * 0.37) % 1.0
        rx_u = ((i * 23.9) % (WORLD_W + 20)) - 10 + cycle * 12.0
        ry_u = -12.0 + cycle * (WATER_Y + 14.0)
        if ry_u < WATER_Y:
            x0, y0 = px(rx_u), px(ry_u)
            x1, y1 = px(rx_u + 2.2), px(min(WATER_Y, ry_u + 11.5))
            od.line((x0, y0, x1, y1), fill=(*rain_rgb, 115), width=2)

    # Expanding concentric nostalgic ripple rings on the water surface
    for i in range(7):
        period = 2.4 + (i % 3) * 0.55
        phase = ((t + i * 0.83) % period) / period
        cx_u = 34.0 + ((i * 53.7) % (WORLD_W - 68.0))
        cy_u = surface_wave_y(cx_u, t) + 1.5
        rad = px(4.0 + phase * 32.0)
        a = int(195 * (1.0 - phase) * (1.0 - phase))
        if a > 4:
            od.ellipse(
                (px(cx_u) - rad, px(cy_u) - rad * 0.26, px(cx_u) + rad, px(cy_u) + rad * 0.26),
                outline=(*ripple_rgb, a),
                width=3,
            )


def draw_origami_doodle_card(img, alpha, title, body, signature, art_progress):
    if alpha <= 0.02:
        return img
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)

    od.rectangle((0, 0, W, H), fill=(0, 0, 0, int(130 * alpha)))
    card_w, card_h = 880, 845
    card_x0 = (W - card_w) // 2
    card_y0 = 485
    card_y1 = card_y0 + card_h

    a_bg, a_tx = int(244 * alpha), int(255 * alpha)
    parch = (234, 214, 174, a_tx)

    od.rounded_rectangle(
        (card_x0, card_y0, card_x0 + card_w, card_y1),
        radius=44,
        fill=(17, 19, 23, a_bg),
        outline=(46, 52, 64, a_tx),
        width=3,
    )

    pad = 58
    cy = card_y0 + 50
    # Custom crisp 4-point vector star (zero font-glyph risk)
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
    od.text((card_x0 + pad + 32, cy), "MAGICAL SKETCH", font=base.F_TAG, fill=parch)
    cy += 52
    od.text((card_x0 + pad, cy), title, font=base.F_CARD_TITLE, fill=(242, 245, 250, a_tx))
    cy += 78

    # Animated Doodle Art box: Origami Boat + Falling Stars + Silver Ripples
    ax0, ay0, ax1, ay1 = card_x0 + pad, cy, card_x0 + card_w - pad, cy + 310
    od.rounded_rectangle((ax0, ay0, ax1, ay1), radius=28, fill=(10, 14, 18, a_bg), outline=(36, 44, 54, a_tx), width=2)
    acx, acy = (ax0 + ax1) * 0.5, (ay0 + ay1) * 0.5 + 16
    p = max(0.0, min(1.0, art_progress))
    ivory = (244, 236, 212, a_tx)
    gold = (244, 206, 128, a_tx)
    aqua = (132, 226, 236, a_tx)

    def draw_partial_seg(p0, p1, frac, col, width=5):
        if frac <= 0.0:
            return
        f = min(1.0, frac)
        x_end = p0[0] + (p1[0] - p0[0]) * f
        y_end = p0[1] + (p1[1] - p0[1]) * f
        od.line((p0[0], p0[1], x_end, y_end), fill=col, width=width)

    # Origami boat outline strokes draw sequentially
    boat_segs = [
        ((acx - 104, acy + 8), (acx + 104, acy + 8), ivory),
        ((acx - 104, acy + 8), (acx - 62, acy + 44), ivory),
        ((acx + 104, acy + 8), (acx + 62, acy + 44), ivory),
        ((acx - 62, acy + 44), (acx + 62, acy + 44), ivory),
        ((acx - 48, acy + 8), (acx, acy - 78), gold),
        ((acx + 48, acy + 8), (acx, acy - 78), gold),
        ((acx, acy - 78), (acx, acy + 44), gold),
    ]
    for i, (q0, q1, col) in enumerate(boat_segs):
        seg_p = (p - i * 0.075) / 0.14
        draw_partial_seg(q0, q1, seg_p, col, width=5)

    # Twinkling stars blossom above the boat
    if p > 0.50:
        sp = min(1.0, (p - 0.50) / 0.25)
        for stx, sty, strad, stcol in [
            (acx - 135, acy - 76, 13, gold),
            (acx + 118, acy - 84, 15, ivory),
            (acx + 56, acy - 112, 9, aqua),
        ]:
            rr = strad * sp
            od.line((stx - rr, sty, stx + rr, sty), fill=stcol, width=4)
            od.line((stx, sty - rr, stx, sty + rr), fill=stcol, width=4)

    # Silver ripples beneath the origami boat
    if p > 0.62:
        rp = min(1.0, (p - 0.62) / 0.35)
        for i, rw in enumerate([138, 92, 48]):
            lp = max(0.0, min(1.0, rp * 3.0 - i * 0.55))
            if lp > 0:
                ry = acy + 68 + i * 24
                od.line((acx - rw * lp, ry, acx + rw * lp, ry), fill=aqua if i % 2 == 0 else ivory, width=4)

    cy = ay1 + 34
    for ln in base.wrap_lines(od, body, base.F_CARD_BODY, card_w - pad * 2):
        od.text((card_x0 + pad, cy), ln, font=base.F_CARD_BODY, fill=(217, 223, 232, a_tx))
        cy += 52

    div_y = card_y1 - 115
    od.line((card_x0 + pad, div_y, card_x0 + card_w - pad, div_y), fill=(40, 46, 58, a_tx), width=2)
    sig_w = od.textbbox((0, 0), signature, font=base.F_CARD_SIG)[2]
    od.text((card_x0 + card_w - pad - sig_w, div_y + 26), signature, font=base.F_CARD_SIG, fill=parch)

    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")


def draw_vol2_hook_and_cta(img, hook_text=None, hook_alpha=0.0, sub_text=None, sub_alpha=0.0, cta_text=None, cta_alpha=0.0):
    if max(hook_alpha, sub_alpha, cta_alpha) <= 0.01:
        return img
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    y_after_hook = 380
    if hook_text and hook_alpha > 0.02:
        a = int(245 * hook_alpha)
        lines = base.wrap_lines(od, hook_text, base.F_HOOK, W - 160)
        y = 350
        for ln in lines:
            base.draw_centered_text(od, y + 3, ln, base.F_HOOK, (0, 0, 0, int(155 * hook_alpha)))
            base.draw_centered_text(od, y, ln, base.F_HOOK, (244, 247, 252, a))
            y += 64
        y_after_hook = y
    if sub_text and sub_alpha > 0.02:
        sub_y = max(465, y_after_hook + 24)
        base.draw_centered_text(od, sub_y + 2, sub_text, base.F_SUB, (0, 0, 0, int(130 * sub_alpha)))
        base.draw_centered_text(od, sub_y, sub_text, base.F_SUB, (214, 226, 238, int(238 * sub_alpha)))
    if cta_text and cta_alpha > 0.02:
        a = int(238 * cta_alpha)
        base.draw_centered_text(od, 1495 + 2, cta_text, base.F_CTA, (0, 0, 0, int(140 * cta_alpha)))
        base.draw_centered_text(od, 1495, cta_text, base.F_CTA, (238, 220, 182, a))
    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")


def composite_rgba(img, draw_ov_fn):
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    draw_ov_fn(od)
    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")


def encode_vol2_reel(filename, dur_sec, mood_key, chime_times, frame_fn, preview_time_sec, seed, rain=False):
    mp4_path = OUT_DIR / filename
    wav_path = OUT_DIR / (Path(filename).stem + ".wav")
    print(f"Rendering {filename} ({dur_sec:.0f}s)...", flush=True)

    synthesize_nostalgic_audio(wav_path, dur_sec, mood_key, chime_times=chime_times, rain=rain, seed=seed)

    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", str(wav_path),
        "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest", "-movflags", "+faststart",
        str(mp4_path),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    total_frames = int(dur_sec * FPS)
    preview_idx = int(preview_time_sec * FPS)

    for fi in range(total_frames):
        t = fi / float(FPS)
        img = frame_fn(t, dur_sec)
        if fi == preview_idx:
            img.save(PREVIEW_DIR / (Path(filename).stem + ".jpg"), quality=90)
        proc.stdin.write(img.tobytes())

    proc.stdin.close()
    ret = proc.wait()
    wav_path.unlink(missing_ok=True)
    if ret != 0:
        raise RuntimeError(f"FFmpeg failed on {filename} (exit {ret})")
    sz_mb = mp4_path.stat().st_size / (1024 * 1024)
    print(f"  -> {mp4_path.name} ({sz_mb:.2f} MB) OK", flush=True)


# ---------------------------------------------------------------------------
# Build Volume II — 5 Nostalgic & Magical Floating-in-Water Reels (06-10)
# ---------------------------------------------------------------------------
def build_vol2_reels():
    only = set(sys.argv[2:])

    # REEL 6 (22s): Floating Paper Lanterns Drift — Zen Koi Pond
    def reel6_frame(t, dur):
        b = base.BIOMES["koi"]
        img = base.get_base_backdrop("koi")
        d = ImageDraw.Draw(img)
        base.draw_water_surface(d, "koi", t)
        base.draw_ambient_particles(d, t, "koi")
        base.draw_seaweeds(d, "koi", t)

        f1 = base.smooth_fish_state(t, WORLD_W * 0.50, 92.0, 290.0, 48.0, 0.30, 0.4)
        f2 = base.smooth_fish_state(t, WORLD_W * 0.48, 86.0, 385.0, 44.0, 0.27, 3.3)
        base.draw_bone_fish(d, *f1, b["fish1"])
        base.draw_bone_fish(d, *f2, b["fish2"])

        def draw_magic(od):
            draw_sky_moon_and_stars(od, 255.0, 32.0, 12.0, t, sky_bg=b["bg_top"])
            draw_moonlight_rays(od, t, ray_rgb=(255, 210, 130), strength=0.75)
            # Three warm paper lanterns floating serenely across the water surface
            for lx0, spd, sc, ph in [(36.0, 6.2, 1.05, 0.0), (148.0, 5.1, 0.85, 2.1), (252.0, 4.4, 0.72, 4.2)]:
                lx = ((lx0 + t * spd) % (WORLD_W + 40.0)) - 20.0
                ly = surface_wave_y(lx, t) + 1.0 + math.sin(t * 1.7 + ph) * 1.2
                draw_floating_paper_lantern(od, lx, ly, t, phase=ph, scale=sc)
            draw_magic_fireflies(od, t, rgb=(255, 214, 122), count=16, allow_sky=True, seed=6)

        img = composite_rgba(img, draw_magic)

        hook_a = base.smooth_window(t, 0.3, 1.1, 4.8, 5.7)
        card_a = base.smooth_window(t, 6.0, 6.9, 16.5, 17.5)
        cta_a = base.smooth_window(t, 17.6, 18.4, 21.2, 22.0)
        img = base.draw_bottle_letter_card(
            img, card_a,
            "NOSTALGIA",
            "The Paper Lantern",
            "Somewhere downstream, every small wish you ever whispered to the dark is still glowing gently on the surface — never lost, only drifting until you are ready to see it again.",
            "— Carried by the tide",
        )
        return draw_vol2_hook_and_cta(
            img,
            hook_text="Do you remember when nights felt slow and endless?",
            hook_alpha=hook_a,
            cta_text="Float gently tonight  •  Digital Aquarium",
            cta_alpha=cta_a,
        )

    if not only or "6" in only:
        encode_vol2_reel("reel_06_paper_lantern_drift.mp4", 22.0, "lantern", [6.0], reel6_frame, preview_time_sec=3.6, seed=606)

    # REEL 7 (22s): Starlight Origami Paper Boat + Animated Doodle Art — Bamboo Stream
    def reel7_frame(t, dur):
        b = base.BIOMES["bamboo"]
        img = base.get_base_backdrop("bamboo")
        d = ImageDraw.Draw(img)
        base.draw_water_surface(d, "bamboo", t)
        base.draw_ambient_particles(d, t, "bamboo")
        base.draw_seaweeds(d, "bamboo", t)

        f1 = base.smooth_fish_state(t, WORLD_W * 0.50, 90.0, 295.0, 48.0, 0.32, 0.9)
        f2 = base.smooth_fish_state(t, WORLD_W * 0.50, 84.0, 390.0, 46.0, 0.28, 3.8)
        base.draw_bone_fish(d, *f1, b["fish1"])
        base.draw_bone_fish(d, *f2, b["fish2"])

        def draw_magic(od):
            draw_sky_moon_and_stars(od, 68.0, 32.0, 11.5, t, moon_rgb=(234, 250, 240), sky_bg=b["bg_top"])
            draw_moonlight_rays(od, t, ray_rgb=(135, 240, 210), strength=0.85)
            # Glowing origami boat gliding smoothly across the surface
            bx = 28.0 + t * 11.8
            by = surface_wave_y(bx, t) + 1.0 + math.sin(t * 2.0) * 1.2
            tilt = math.sin(t * 1.8) * 0.11
            draw_origami_paper_boat(od, bx, by, tilt, t, scale=1.18)
            draw_magic_fireflies(od, t, rgb=(175, 255, 224), count=15, allow_sky=True, seed=7)

        img = composite_rgba(img, draw_magic)

        hook_a = base.smooth_window(t, 0.3, 1.1, 4.7, 5.5)
        card_a = base.smooth_window(t, 5.6, 6.5, 16.6, 17.6)
        art_p = max(0.0, min(1.0, (t - 6.2) / 5.4))
        cta_a = base.smooth_window(t, 17.6, 18.4, 21.3, 22.0)
        img = draw_origami_doodle_card(
            img, card_a,
            "The Paper Boat",
            "You did not lose your childhood wonder. It simply sailed ahead to wait for you in quieter waters.",
            "— Folded from starlight",
            art_progress=art_p,
        )
        return draw_vol2_hook_and_cta(
            img,
            hook_text="A tiny paper boat drifting through a quiet dream...",
            hook_alpha=hook_a,
            cta_text="Save this dream for tonight  •  Digital Aquarium",
            cta_alpha=cta_a,
        )

    if not only or "7" in only:
        encode_vol2_reel("reel_07_starlight_origami_boat.mp4", 22.0, "origami", [5.6], reel7_frame, preview_time_sec=12.4, seed=707)

    # REEL 8 (24s): Weightless Bioluminescent Float — Abyssal Trench
    def reel8_frame(t, dur):
        b = base.BIOMES["abyssal"]
        img = base.get_base_backdrop("abyssal")
        d = ImageDraw.Draw(img)
        base.draw_water_surface(d, "abyssal", t)
        base.draw_ambient_particles(d, t, "abyssal")
        base.draw_seaweeds(d, "abyssal", t)

        # Two serene Moon Jellyfish pulsing through zero-gravity starlight
        base.draw_moon_jelly(d, 64.0 + t * 8.2, 200.0 + math.sin(t * 1.0) * 14.0, t * 2.1)
        base.draw_moon_jelly(d, 265.0 - t * 6.4, 345.0 + math.cos(t * 0.9) * 12.0, t * 1.8 + 2.0)

        f1 = base.smooth_fish_state(t, WORLD_W * 0.48, 86.0, 280.0, 50.0, 0.28, 0.6)
        f2 = base.smooth_fish_state(t, WORLD_W * 0.52, 82.0, 405.0, 44.0, 0.25, 3.7)
        base.draw_bone_fish(d, *f1, b["fish1"])
        base.draw_bone_fish(d, *f2, b["fish2"])

        def draw_magic(od):
            draw_sky_moon_and_stars(od, 160.0, 30.0, 12.5, t, moon_rgb=(210, 232, 255), sky_bg=b["bg_top"])
            draw_moonlight_rays(od, t, ray_rgb=(135, 195, 255), strength=1.10)
            draw_magic_fireflies(od, t, rgb=(112, 234, 255), count=14, allow_sky=False, seed=8)
            draw_magic_fireflies(od, t, rgb=(206, 152, 255), count=10, allow_sky=True, seed=18)

        img = composite_rgba(img, draw_magic)

        hook_txt, hook_a, sub_txt, sub_a = None, 0.0, None, 0.0
        if t < 5.8:
            hook_txt = "Imagine floating on your back in warm midnight water."
            hook_a = base.smooth_window(t, 0.3, 1.2, 4.7, 5.8)
        elif t < 11.8:
            hook_txt = "No clocks. No noise."
            hook_a = base.smooth_window(t, 6.0, 7.0, 10.7, 11.8)
            sub_txt = "Just starlight drifting above the surface."
            sub_a = base.smooth_window(t, 7.0, 7.9, 10.7, 11.8)
        elif t < 17.8:
            hook_txt = "Let the tide hold everything you are tired of carrying."
            hook_a = base.smooth_window(t, 12.0, 13.0, 16.7, 17.8)
            sub_txt = "Deep Sleep Rhodes  •  Deep Sea Waves"
            sub_a = base.smooth_window(t, 13.2, 14.0, 16.7, 17.8)

        cta_a = base.smooth_window(t, 18.2, 19.1, 23.0, 24.0)
        return draw_vol2_hook_and_cta(
            img,
            hook_text=hook_txt, hook_alpha=hook_a,
            sub_text=sub_txt, sub_alpha=sub_a,
            cta_text="Stay weightless a little longer  •  Digital Aquarium",
            cta_alpha=cta_a,
        )

    if not only or "8" in only:
        encode_vol2_reel("reel_08_bioluminescent_weightless.mp4", 24.0, "weightless", [6.0, 12.0], reel8_frame, preview_time_sec=9.0, seed=808)

    # REEL 9 (22s): Warm Midnight Rain on Memory Water — Amazon Blackwater
    def reel9_frame(t, dur):
        b = base.BIOMES["amazon"]
        img = base.get_base_backdrop("amazon")
        d = ImageDraw.Draw(img)
        base.draw_water_surface(d, "amazon", t)
        base.draw_ambient_particles(d, t, "amazon")
        base.draw_seaweeds(d, "amazon", t)

        # Gentle golden seahorse + floating glowing glass bottle in the rain
        base.draw_seahorse(d, 250.0 - t * 4.5, 360.0 + math.sin(t * 1.4) * 10.0, -1, t * 2.0)
        if t < 5.8:
            bx = 44.0 + t * 20.0
            by = surface_wave_y(bx, t) + 1.8 + math.sin(t * 1.9) * 1.1
            base.draw_floating_bottle(d, bx, by, math.sin(t * 1.5) * 0.14 - 0.08, 1, t * 2.2, b["surf_line"])

        f1 = base.smooth_fish_state(t, WORLD_W * 0.48, 88.0, 268.0, 48.0, 0.31, 0.3)
        f2 = base.smooth_fish_state(t, WORLD_W * 0.52, 82.0, 365.0, 42.0, 0.27, 3.2)
        base.draw_bone_fish(d, *f1, b["fish1"])
        base.draw_bone_fish(d, *f2, b["fish2"])

        def draw_magic(od):
            draw_midnight_rain(od, t, rain_rgb=(212, 224, 236), ripple_rgb=(255, 206, 130))
            draw_magic_fireflies(od, t, rgb=(255, 198, 114), count=14, allow_sky=True, seed=9)

        img = composite_rgba(img, draw_magic)

        hook_a = base.smooth_window(t, 0.3, 1.1, 4.9, 5.8)
        card_a = base.smooth_window(t, 5.9, 6.8, 16.5, 17.5)
        cta_a = base.smooth_window(t, 17.6, 18.4, 21.2, 22.0)
        img = base.draw_bottle_letter_card(
            img, card_a,
            "AWAKENING",
            "Rain on Still Water",
            "Rain never apologizes for falling, and the river never hurries to hold it. Some seasons only ask you to float, listen, and let your heart soften again.",
            "— After the rain",
        )
        return draw_vol2_hook_and_cta(
            img,
            hook_text="Midnight rain on quiet water hits a place words can't reach.",
            hook_alpha=hook_a,
            cta_text="Listen with headphones  •  Digital Aquarium",
            cta_alpha=cta_a,
        )

    if not only or "9" in only:
        encode_vol2_reel("reel_09_rain_on_memory_water.mp4", 22.0, "rain", [5.9], reel9_frame, preview_time_sec=3.5, seed=909, rain=True)

    # REEL 10 (20s): Firefly Constellation Tide & Sea Turtle — Coral Reef Lagoon
    def reel10_frame(t, dur):
        b = base.BIOMES["coral"]
        img = base.get_base_backdrop("coral")
        d = ImageDraw.Draw(img)
        base.draw_water_surface(d, "coral", t)
        base.draw_ambient_particles(d, t, "coral")
        base.draw_seaweeds(d, "coral", t)

        # Serene bioluminescent Sea Turtle gliding across the starry reef
        tx = -26.0 + (t / dur) * (WORLD_W + 58.0)
        ty = 205.0 + math.sin(t * 1.1) * 14.0
        base.draw_sea_turtle(d, tx, ty, 1, t * 2.1)

        f1 = base.smooth_fish_state(t, WORLD_W * 0.50, 90.0, 310.0, 46.0, 0.32, 1.2)
        f2 = base.smooth_fish_state(t, WORLD_W * 0.50, 84.0, 395.0, 42.0, 0.28, 4.1)
        base.draw_bone_fish(d, *f1, b["fish1"])
        base.draw_bone_fish(d, *f2, b["fish2"])

        def draw_magic(od):
            draw_sky_moon_and_stars(od, 245.0, 31.0, 12.5, t, moon_rgb=(255, 240, 200), sky_bg=b["bg_top"])
            draw_moonlight_rays(od, t, ray_rgb=(110, 232, 235), strength=0.95)
            # Subtle bioluminescent wake behind the gliding Sea Turtle
            for i in range(6):
                wx = px(tx - 18.0 - i * 11.0)
                wy = px(ty + math.sin(t * 2.2 + i) * 4.5)
                draw_glow_orb(od, wx, wy, 20.0 - i * 2.2, (118, 255, 214), alpha=0.55 - i * 0.08)
            # Warm floating lantern + golden sea-fireflies
            lx = 78.0 + t * 3.8
            ly = surface_wave_y(lx, t) + 1.0 + math.sin(t * 1.6) * 1.1
            draw_floating_paper_lantern(od, lx, ly, t, phase=1.4, scale=0.95)
            draw_magic_fireflies(od, t, rgb=(255, 228, 138), count=14, allow_sky=True, seed=10)
            draw_magic_fireflies(od, t, rgb=(112, 244, 224), count=10, allow_sky=False, seed=20)

        img = composite_rgba(img, draw_magic)

        hook_txt, hook_a, sub_txt, sub_a = None, 0.0, None, 0.0
        if t < 6.5:
            hook_txt = "Close your eyes for 10 seconds and float here."
            hook_a = base.smooth_window(t, 0.3, 1.2, 5.4, 6.5)
        elif t < 14.5:
            hook_txt = "The quietest places are where your soul remembers who it is."
            hook_a = base.smooth_window(t, 7.0, 8.0, 13.4, 14.5)
            sub_txt = "Nostalgic Rhodes  •  Deep Sea Tide"
            sub_a = base.smooth_window(t, 8.2, 9.1, 13.4, 14.5)

        cta_a = base.smooth_window(t, 15.0, 15.9, 19.2, 20.0)
        return draw_vol2_hook_and_cta(
            img,
            hook_text=hook_txt, hook_alpha=hook_a,
            sub_text=sub_txt, sub_alpha=sub_a,
            cta_text="Save this glow for a heavy night  •  Digital Aquarium",
            cta_alpha=cta_a,
        )

    if not only or "10" in only:
        encode_vol2_reel("reel_10_firefly_constellation_tide.mp4", 20.0, "constellation", [7.0, 14.8], reel10_frame, preview_time_sec=10.0, seed=1010)


if __name__ == "__main__":
    build_vol2_reels()
    print("ALL VOLUME II MAGICAL REELS GENERATED SUCCESSFULLY!")
