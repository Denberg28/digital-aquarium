#!/usr/bin/env python3
"""
Generate 5 ready-to-upload 9:16 (1080x1920, 30 FPS, H.264 + 44.1kHz stereo AAC)
YouTube Shorts / Facebook Reels samples for Digital Aquarium.
Matches the exact OLED dark-glass vector aesthetic, smooth 3D turning fish,
living guests, floating Message in a Bottle + Doodle Art, and seamless
Deep Sleep Rhodes + Stereo Deep Sea Ocean Waves soundtrack.
"""

import math
import os
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
FPS = 30
SR = 44100
UNIT_SCALE = W / 320.0  # 3.375 px per world unit (matches Android portrait world: 320 x 568.9)
WORLD_W = W / UNIT_SCALE
WORLD_H = H / UNIT_SCALE
WATER_Y = 66.0  # Safe below top status bar / Reels header

OUT_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("./reels")
OUT_DIR.mkdir(parents=True, exist_ok=True)
PREVIEW_DIR = OUT_DIR / "previews"
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# Font helpers
# ---------------------------------------------------------------------------
def load_font(candidates, size):
    for p in candidates:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


SANS_BOLD = [
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]
SANS_REG = [
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]
SERIF_BOLD = [
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
]
SERIF_REG = [
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
]
SERIF_ITAL = [
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf",
]

F_HOOK = load_font(SANS_BOLD, 50)
F_SUB = load_font(SANS_REG, 34)
F_TAG = load_font(SANS_BOLD, 28)
F_CARD_TITLE = load_font(SERIF_BOLD, 48)
F_CARD_BODY = load_font(SERIF_REG, 36)
F_CARD_SIG = load_font(SERIF_ITAL, 31)
F_PILL = load_font(SANS_BOLD, 30)
F_CTA = load_font(SANS_BOLD, 36)


# ---------------------------------------------------------------------------
# Exact Digital Aquarium Color Palettes & Biomes
# ---------------------------------------------------------------------------
def hex_rgb(h):
    return ((h >> 16) & 255, (h >> 8) & 255, h & 255)


def blend(c1, c2, t):
    t = max(0.0, min(1.0, t))
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )


BIOMES = {
    "iwagumi": {
        "name": "Iwagumi Nature",
        "bg_top": hex_rgb(0x051829),
        "surf_line": hex_rgb(0x4EE8FF),
        "surf_glow": hex_rgb(0x0B4B6B),
        "seabed_fill": hex_rgb(0x071219),
        "seabed_edge": hex_rgb(0x1B4657),
        "flora": hex_rgb(0x36E896),
        "flora_hi": hex_rgb(0x9CFFD0),
        "hard": hex_rgb(0x2E5D75),
        "hard_hi": hex_rgb(0x70B4CF),
        "fish1": ("sleek", hex_rgb(0x3CF5FF), hex_rgb(0x1FA0E8), hex_rgb(0xE8FFFF), 58.0, 21.0, 3),
        "fish2": ("sleek", hex_rgb(0xFF7B54), hex_rgb(0xFFB347), hex_rgb(0xFFF3E6), 54.0, 20.0, 3),
    },
    "koi": {
        "name": "Zen Koi Pond",
        "bg_top": hex_rgb(0x071E1C),
        "surf_line": hex_rgb(0x7FFFD4),
        "surf_glow": hex_rgb(0x134E46),
        "seabed_fill": hex_rgb(0x081410),
        "seabed_edge": hex_rgb(0x285A46),
        "flora": hex_rgb(0x4AE08C),
        "flora_hi": hex_rgb(0xC6FFE0),
        "hard": hex_rgb(0x3A6B5C),
        "hard_hi": hex_rgb(0x88C9B2),
        "fish1": ("koi", hex_rgb(0xFFFFFF), hex_rgb(0xFF4F38), hex_rgb(0xFFE0B2), 68.0, 22.0, 4),
        "fish2": ("koi", hex_rgb(0xFFD54F), hex_rgb(0xFF9E2C), hex_rgb(0xFFFBE0), 64.0, 21.0, 4),
    },
    "coral": {
        "name": "Coral Reef Lagoon",
        "bg_top": hex_rgb(0x061938),
        "surf_line": hex_rgb(0x52F0FF),
        "surf_glow": hex_rgb(0x12477A),
        "seabed_fill": hex_rgb(0x0B1522),
        "seabed_edge": hex_rgb(0x33658A),
        "flora": hex_rgb(0xFF6B9D),
        "flora_hi": hex_rgb(0xFFC2D9),
        "hard": hex_rgb(0xFF8C61),
        "hard_hi": hex_rgb(0xFFD1B3),
        "fish1": ("clown", hex_rgb(0xFF7722), hex_rgb(0xFFFFFF), hex_rgb(0xFFF4E6), 54.0, 24.0, 3),
        "fish2": ("clown", hex_rgb(0x2B7BFF), hex_rgb(0xFFE033), hex_rgb(0xE6F4FF), 56.0, 24.0, 3),
    },
    "bamboo": {
        "name": "Bamboo Sanctuary",
        "bg_top": hex_rgb(0x051F16),
        "surf_line": hex_rgb(0x69F5AD),
        "surf_glow": hex_rgb(0x12543B),
        "seabed_fill": hex_rgb(0x06140F),
        "seabed_edge": hex_rgb(0x276148),
        "flora": hex_rgb(0x52E88E),
        "flora_hi": hex_rgb(0xC2FFD9),
        "hard": hex_rgb(0x3E8A63),
        "hard_hi": hex_rgb(0x8FE3B5),
        "fish1": ("betta", hex_rgb(0x47B5FF), hex_rgb(0x9C6BFF), hex_rgb(0xE8F6FF), 56.0, 21.0, 3),
        "fish2": ("betta", hex_rgb(0xFF6BA9), hex_rgb(0xFFB3D9), hex_rgb(0xFFF0F7), 54.0, 20.0, 3),
    },
    "abyssal": {
        "name": "Abyssal Trench",
        "bg_top": hex_rgb(0x090826),
        "surf_line": hex_rgb(0x7E8CFF),
        "surf_glow": hex_rgb(0x231E63),
        "seabed_fill": hex_rgb(0x070714),
        "seabed_edge": hex_rgb(0x37347A),
        "flora": hex_rgb(0x52C7FF),
        "flora_hi": hex_rgb(0xC4EDFF),
        "hard": hex_rgb(0x3E3B78),
        "hard_hi": hex_rgb(0x8884E0),
        "fish1": ("angler", hex_rgb(0x5EC8FF), hex_rgb(0xB88CFF), hex_rgb(0x7BFFEA), 60.0, 23.0, 3),
        "fish2": ("sleek", hex_rgb(0xC07EFF), hex_rgb(0x52E5FF), hex_rgb(0xF2E6FF), 52.0, 19.0, 3),
    },
    "amazon": {
        "name": "Amazon Blackwater",
        "bg_top": hex_rgb(0x1E1208),
        "surf_line": hex_rgb(0xF5B971),
        "surf_glow": hex_rgb(0x5C3919),
        "seabed_fill": hex_rgb(0x120B06),
        "seabed_edge": hex_rgb(0x5A3B22),
        "flora": hex_rgb(0x7BD667),
        "flora_hi": hex_rgb(0xD5FFBF),
        "hard": hex_rgb(0x7D5432),
        "hard_hi": hex_rgb(0xC79563),
        "fish1": ("discus", hex_rgb(0x3CE0E8), hex_rgb(0xFF9F43), hex_rgb(0xE8FFFF), 52.0, 32.0, 4),
        "fish2": ("discus", hex_rgb(0xFF8C42), hex_rgb(0xFFE0B2), hex_rgb(0xFFF5E6), 50.0, 30.0, 4),
    },
}

# Biome harmonic 4-bar chord progressions matching AquariumSoundEngine.kt
CHORD_PROGS = {
    "iwagumi": (
        0.96,
        [
            (130.81, 196.00, [261.63, 293.66, 329.63, 392.00, 493.88, 587.33]),
            (110.00, 164.81, [246.94, 261.63, 329.63, 392.00, 440.00, 523.25]),
            (174.61, 220.00, [261.63, 329.63, 349.23, 392.00, 440.00, 523.25]),
            (196.00, 146.83, [246.94, 293.66, 329.63, 392.00, 440.00, 587.33]),
        ],
        [587.33, 659.25, 783.99],
    ),
    "abyssal": (
        1.02,
        [
            (146.83, 220.00, [261.63, 293.66, 329.63, 349.23, 440.00, 523.25]),
            (130.81, 196.00, [246.94, 261.63, 329.63, 392.00, 493.88, 523.25]),
            (196.00, 146.83, [220.00, 261.63, 293.66, 349.23, 392.00, 440.00]),
            (110.00, 164.81, [220.00, 261.63, 329.63, 392.00, 440.00, 523.25]),
        ],
        [523.25, 587.33, 659.25],
    ),
    "koi": (
        1.00,
        [
            (146.83, 220.00, [293.66, 329.63, 392.00, 440.00, 587.33, 659.25]),
            (123.47, 196.00, [246.94, 293.66, 329.63, 440.00, 493.88, 587.33]),
            (196.00, 146.83, [246.94, 293.66, 392.00, 440.00, 493.88, 587.33]),
            (110.00, 164.81, [293.66, 329.63, 392.00, 440.00, 493.88, 659.25]),
        ],
        [587.33, 659.25, 880.00],
    ),
    "coral": (
        0.94,
        [
            (174.61, 220.00, [261.63, 329.63, 349.23, 392.00, 440.00, 523.25]),
            (196.00, 246.94, [293.66, 329.63, 392.00, 440.00, 493.88, 587.33]),
            (146.83, 220.00, [261.63, 293.66, 329.63, 349.23, 440.00, 523.25]),
            (130.81, 196.00, [261.63, 293.66, 329.63, 392.00, 493.88, 523.25]),
        ],
        [523.25, 659.25, 783.99],
    ),
    "bamboo": (
        0.96,
        [
            (196.00, 146.83, [246.94, 293.66, 329.63, 392.00, 440.00, 587.33]),
            (164.81, 123.47, [246.94, 293.66, 329.63, 392.00, 493.88, 587.33]),
            (130.81, 196.00, [246.94, 293.66, 329.63, 392.00, 440.00, 523.25]),
            (146.83, 220.00, [293.66, 329.63, 392.00, 440.00, 493.88, 587.33]),
        ],
        [587.33, 659.25, 783.99],
    ),
}


# ---------------------------------------------------------------------------
# Studio-grade Vectorized Deep Sleep Rhodes + Stereo Deep Sea Ocean Waves
# ---------------------------------------------------------------------------
def synthesize_audio(wav_path: Path, dur_sec: float, biome_key: str, chime_times=None, seed=42):
    rng = np.random.default_rng(seed)
    n_samples = int(dur_sec * SR)
    dry_l = np.zeros(n_samples, dtype=np.float64)
    dry_r = np.zeros(n_samples, dtype=np.float64)

    beat, bars, chimes = CHORD_PROGS[biome_key]
    motifs = [[1, 3, 4], [2, 4, 3], [0, 2, 5], [4, 2, 1]]

    def add_rhodes_note(t0, freq, vel, note_dur, pan=0.0):
        s0 = int(t0 * SR)
        if s0 >= n_samples:
            return
        length = min(int(note_dur * SR), n_samples - s0)
        if length <= 16:
            return
        t = np.arange(length, dtype=np.float64) / SR
        # 58ms cosine-curved attack + silky exponential decay
        atk = np.minimum(1.0, t / 0.058)
        atk_env = 0.5 - 0.5 * np.cos(atk * math.pi)
        ratio = t / note_dur
        dec_env = np.exp(-3.4 * ratio) * (1.0 - ratio * ratio)
        env = atk_env * dec_env * vel

        # Deep Sleep Rhodes warm harmonics (smoothly damped overtones)
        p1 = np.sin(2.0 * math.pi * freq * t)
        p2 = np.sin(2.0 * math.pi * (freq * 2.0 + 0.62) * t) * (0.24 * np.exp(-1.5 * ratio))
        p3 = np.sin(2.0 * math.pi * (freq * 3.0 - 0.28) * t) * (0.06 * np.exp(-2.6 * ratio))
        sig = (p1 + p2 + p3) * env

        ang = (max(-0.8, min(0.8, pan)) + 1.0) * (math.pi * 0.25)
        dry_l[s0 : s0 + length] += sig * math.cos(ang)
        dry_r[s0 : s0 + length] += sig * math.sin(ang)

    # Schedule seamless 4-bar harmonious progression
    t_cur = 0.25
    bar_idx = 0
    motif_idx = 0
    while t_cur < dur_sec - 0.8:
        root, color, mel = bars[bar_idx % len(bars)]
        add_rhodes_note(t_cur, root, 0.20, beat * 4.4, pan=-0.12)
        add_rhodes_note(t_cur + 0.12, color, 0.15, beat * 3.9, pan=0.10)
        m = motifs[motif_idx % len(motifs)]
        add_rhodes_note(t_cur + beat * 1.02, mel[m[0]], 0.17, beat * 3.6, pan=-0.20)
        add_rhodes_note(t_cur + beat * 2.24, mel[m[1]], 0.15, beat * 3.4, pan=0.20)
        if bar_idx % 2 == 1 or motif_idx % 2 == 0:
            add_rhodes_note(t_cur + beat * 3.25, mel[m[2]], 0.125, beat * 3.2, pan=0.04)
        bar_idx += 1
        motif_idx += 1
        t_cur += beat * 4.0

    # Magical 3-note Rhodes bloom chimes (e.g. Bottle opening / Food drop)
    if chime_times:
        for ct in chime_times:
            add_rhodes_note(ct, chimes[0] * 0.5, 0.17, 3.6, pan=-0.20)
            add_rhodes_note(ct + 0.14, chimes[0], 0.14, 3.5, pan=0.04)
            add_rhodes_note(ct + 0.28, chimes[2], 0.12, 3.8, pan=0.22)

    # Warm stereo room reverb via FFT convolution (2.5s damped velvet tail)
    ir_len = int(2.5 * SR)
    ir_t = np.arange(ir_len, dtype=np.float64) / SR
    ir_env = np.power(1.0 - ir_t / 2.5, 2.8)
    fft_n = 1 << (n_samples + ir_len - 1).bit_length()
    freqs = np.fft.rfftfreq(fft_n, d=1.0 / SR)
    reverb_lp = 1.0 / (1.0 + (freqs / 950.0) ** 2)

    def convolve_ch(dry, s_seed):
        r = np.random.default_rng(s_seed)
        ir = r.standard_normal(ir_len) * ir_env * 0.030
        wet = np.fft.irfft(np.fft.rfft(dry, fft_n) * np.fft.rfft(ir, fft_n) * reverb_lp, fft_n)[:n_samples]
        return dry + wet

    rhodes_l = convolve_ch(dry_l, seed + 10)
    rhodes_r = convolve_ch(dry_r, seed + 20)

    # Calming Stereo Deep Sea Ocean Waves (sub-ocean 45-120 Hz + silky wash 160-480 Hz)
    t_all = np.arange(n_samples, dtype=np.float64) / SR
    tide = 0.86 + 0.14 * np.sin(2.0 * math.pi * t_all / 29.0 + 0.6)
    swell_l = ((0.5 - 0.5 * np.cos(2.0 * math.pi * t_all / 11.2 + 0.8)) ** 2) * tide
    swell_r = ((0.5 - 0.5 * np.cos(2.0 * math.pi * t_all / 11.2 + 1.6)) ** 2) * tide

    def make_ocean_noise(s_seed):
        r = np.random.default_rng(s_seed)
        white = r.standard_normal(n_samples)
        w_fft = np.fft.rfft(white, fft_n)
        # Pink spectral tilt + dual bands
        pink_tilt = 1.0 / np.maximum(1.0, np.sqrt(freqs / 40.0))
        sub_mask = pink_tilt / (1.0 + (freqs / 115.0) ** 3)
        wash_mask = pink_tilt / (1.0 + (freqs / 420.0) ** 3)
        sub = np.fft.irfft(w_fft * sub_mask, fft_n)[:n_samples]
        wash = np.fft.irfft(w_fft * wash_mask, fft_n)[:n_samples]
        sub /= (np.std(sub) + 1e-9)
        wash /= (np.std(wash) + 1e-9)
        return sub, wash

    sub_l, wash_l = make_ocean_noise(seed + 30)
    sub_r, wash_r = make_ocean_noise(seed + 40)

    ocean_l = (sub_l * 0.085 + wash_l * 0.048 * (0.35 + 0.65 * swell_l)) * (0.38 + 0.62 * swell_l)
    ocean_r = (sub_r * 0.085 + wash_r * 0.048 * (0.35 + 0.65 * swell_r)) * (0.38 + 0.62 * swell_r)

    # Mix + smooth fade-in (0.8s) & fade-out (1.6s) + warm tape soft clip
    fade = np.ones(n_samples, dtype=np.float64)
    fi = int(0.8 * SR)
    fo = int(1.6 * SR)
    fade[:fi] = np.linspace(0.0, 1.0, fi)
    fade[-fo:] = np.linspace(1.0, 0.0, fo)

    mix_l = np.tanh((rhodes_l * 0.92 + ocean_l * 0.95) * fade * 1.15)
    mix_r = np.tanh((rhodes_r * 0.92 + ocean_r * 0.95) * fade * 1.15)

    pcm = np.empty(n_samples * 2, dtype=np.int16)
    pcm[0::2] = np.clip(mix_l * 31000, -32767, 32767).astype(np.int16)
    pcm[1::2] = np.clip(mix_r * 31000, -32767, 32767).astype(np.int16)

    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


# ---------------------------------------------------------------------------
# World Geometry & Crisp OLED Vector Drawing Helpers
# ---------------------------------------------------------------------------
def floor_y(x_u, biome_key):
    u = max(0.0, min(1.0, x_u / WORLD_W))
    base = WORLD_H - 36.0
    if biome_key == "iwagumi":
        return base - 16.0 * math.exp(-((u - 0.25) / 0.22) ** 2) - 9.0 * math.exp(-((u - 0.78) / 0.20) ** 2)
    if biome_key == "koi":
        return base - 12.0 * math.sin(u * math.pi)
    if biome_key == "coral":
        return base - 20.0 * math.exp(-((u - 0.18) / 0.18) ** 2) - 18.0 * math.exp(-((u - 0.82) / 0.18) ** 2)
    if biome_key == "bamboo":
        return base - 8.0 * math.cos(u * math.pi * 2.0)
    if biome_key == "abyssal":
        return base - 24.0 * math.exp(-((u - 0.15) / 0.14) ** 2) - 24.0 * math.exp(-((u - 0.85) / 0.14) ** 2)
    return base - 10.0 * math.sin(u * math.pi * 1.5)


def surface_wave_y(x_u, t):
    return WATER_Y + math.sin(x_u * 0.022 + t * 1.15) * 1.45 + math.sin(x_u * 0.048 - t * 0.82) * 0.55


def px(u):
    return u * UNIT_SCALE


def draw_round_line(draw, x0, y0, x1, y1, width_px, color):
    w = max(1, int(round(width_px)))
    draw.line((x0, y0, x1, y1), fill=color, width=w)
    r = w * 0.48
    if r >= 1.5:
        draw.ellipse((x0 - r, y0 - r, x0 + r, y0 + r), fill=color)
        draw.ellipse((x1 - r, y1 - r, x1 + r, y1 + r), fill=color)


_BG_CACHE = {}


def get_base_backdrop(biome_key):
    if biome_key in _BG_CACHE:
        return _BG_CACHE[biome_key].copy()
    b = BIOMES[biome_key]
    arr = np.zeros((H, W, 3), dtype=np.uint8)
    grad_h = int(H * 0.44)
    t = np.linspace(0.0, 1.0, grad_h)[:, None]
    top = np.array(b["bg_top"], dtype=np.float32)[None, :]
    grad = (top * (1.0 - t)).astype(np.uint8)
    arr[:grad_h, :, :] = grad[:, None, :]
    img = Image.fromarray(arr, mode="RGB")
    draw = ImageDraw.Draw(img)

    # Background hardscape per biome (crisp OLED architectural lines)
    hc = b["hard"]
    hhi = b["hard_hi"]
    if biome_key == "iwagumi":
        # 3 Seiryu stones (Oyaishi, Fukuishi, Soeishi)
        for sx, sw, sh in [(0.24, 34, 46), (0.37, 22, 28), (0.76, 26, 32)]:
            cx = px(sx * WORLD_W)
            by = px(floor_y(sx * WORLD_W, biome_key) + 6)
            pts = [(cx - px(sw), by), (cx - px(sw * 0.45), by - px(sh)), (cx + px(sw * 0.55), by - px(sh * 0.72)), (cx + px(sw), by)]
            draw.polygon(pts, fill=blend(b["seabed_fill"], hc, 0.35), outline=hc)
            draw_round_line(draw, pts[1][0], pts[1][1], pts[2][0], pts[2][1], 4.5, hhi)
    elif biome_key == "koi":
        # Floating lily pads & lotus blooms
        for lx, lr in [(0.22, 26), (0.77, 22)]:
            cx, cy = px(lx * WORLD_W), px(WATER_Y + 3)
            draw.pieslice((cx - px(lr), cy - px(7), cx + px(lr), cy + px(7)), 20, 340, fill=hex_rgb(0x144535), outline=b["flora"], width=3)
            # Pink lotus petals
            for ang in (-24, 0, 24):
                rad = math.radians(ang)
                draw_round_line(draw, cx, cy - 4, cx + math.sin(rad) * 32, cy - 34, 7, hex_rgb(0xFF9AC2))
    elif biome_key == "coral":
        # Branching neon Staghorn corals
        for rx, side in [(0.18, 1), (0.82, -1)]:
            bx = px(rx * WORLD_W)
            by = px(floor_y(rx * WORLD_W, biome_key))
            draw_round_line(draw, bx, by, bx + side * 42, by - 140, 8, hc)
            draw_round_line(draw, bx + side * 20, by - 65, bx - side * 36, by - 125, 6, hhi)
            draw_round_line(draw, bx + side * 30, by - 100, bx + side * 80, by - 165, 6, hhi)
    elif biome_key == "bamboo":
        # Tall segmented underwater bamboo culms
        for bx_f in (0.14, 0.24, 0.78, 0.88):
            bx = px(bx_f * WORLD_W)
            by = px(floor_y(bx_f * WORLD_W, biome_key))
            ty = px(WATER_Y + 12)
            draw_round_line(draw, bx, by, bx, ty, 9, hc)
            y = by - 140
            while y > ty + 60:
                draw_round_line(draw, bx - 10, y, bx + 10, y, 4, hhi)
                draw_round_line(draw, bx, y, bx + (34 if bx_f < 0.5 else -34), y - 24, 5, b["flora"])
                y -= 175
    elif biome_key == "abyssal":
        # Twin volcanic hydrothermal vent chimneys
        for vx in (0.20, 0.80):
            cx = px(vx * WORLD_W)
            by = px(floor_y(vx * WORLD_W, biome_key) + 8)
            pts = [(cx - 56, by), (cx - 24, by - 145), (cx + 24, by - 145), (cx + 56, by)]
            draw.polygon(pts, fill=hex_rgb(0x111026), outline=hc)
            draw_round_line(draw, cx - 22, by - 145, cx + 22, by - 145, 7, hex_rgb(0x64F2FF))
    elif biome_key == "amazon":
        # Overhanging cypress root arches
        draw_round_line(draw, 0, px(WATER_Y + 28), px(82), px(WATER_Y + 125), 11, hc)
        draw_round_line(draw, px(82), px(WATER_Y + 125), px(120), px(WATER_Y + 215), 7, hhi)
        draw_round_line(draw, W, px(WATER_Y + 20), W - px(90), px(WATER_Y + 115), 11, hc)

    # Seabed contour fill & luminous rim
    pts = [(px(i * WORLD_W / 40.0), px(floor_y(i * WORLD_W / 40.0, biome_key))) for i in range(41)]
    poly = pts + [(W, H), (0, H)]
    draw.polygon(poly, fill=b["seabed_fill"])
    for i in range(len(pts) - 1):
        draw_round_line(draw, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], 4.5, b["seabed_edge"])

    _BG_CACHE[biome_key] = img
    return img.copy()


def draw_water_surface(draw, biome_key, t):
    b = BIOMES[biome_key]
    pts = []
    for i in range(0, 33):
        xu = (i / 32.0) * WORLD_W
        pts.append((px(xu), px(surface_wave_y(xu, t))))
    glow_pts = [(x, y + 4.5) for x, y in pts]
    draw.line(glow_pts, fill=b["surf_glow"], width=6)
    draw.line(pts, fill=b["surf_line"], width=5)
    # Surface glints
    glint = blend(b["surf_line"], (255, 255, 255), 0.6)
    for xu in range(20, int(WORLD_W) - 20, 24):
        s = math.sin(xu * 0.022 + t * 1.15)
        if s > 0.72:
            gy = px(surface_wave_y(xu, t))
            draw_round_line(draw, px(xu - 4), gy, px(xu + 4), gy, 4, glint)


def draw_seaweeds(draw, biome_key, t):
    b = BIOMES[biome_key]
    anchors = [0.10, 0.20, 0.72, 0.84, 0.92]
    heights = [76, 58, 82, 64, 52]
    for idx, (af, h_u) in enumerate(zip(anchors, heights)):
        bx_u = af * WORLD_W
        by_u = floor_y(bx_u, biome_key) + 2.0
        segs = 6
        prev_x, prev_y = px(bx_u), px(by_u)
        for s in range(1, segs + 1):
            frac = s / segs
            sway = math.sin(t * 1.55 + idx * 1.3 - frac * 2.4) * (9.5 * frac * frac)
            nx = px(bx_u + sway)
            ny = px(by_u - h_u * frac)
            col = blend(b["flora"], b["flora_hi"], frac * 0.55)
            draw_round_line(draw, prev_x, prev_y, nx, ny, 6.2 - frac * 2.2, col)
            prev_x, prev_y = nx, ny


def draw_bone_fish(draw, x_u, y_u, facing_scale, pitch, swim_phase, turn_bend, spec):
    breed, core, sec, acc, body_len, body_h, ribs = spec
    d = facing_scale if abs(facing_scale) >= 0.14 else (0.14 if facing_scale >= 0 else -0.14)
    cp, sp = math.cos(pitch), math.sin(pitch)
    scale = body_len / 58.0
    sw = 5.4 * UNIT_SCALE * 0.45  # crisp hero vector stroke
    fw = 3.2 * UNIT_SCALE * 0.45

    def to_xy(lx, ly):
        wx = x_u + d * (lx * cp - ly * sp)
        wy = y_u + (lx * sp + ly * cp)
        return px(wx), px(wy)

    def stroke(x0, y0, x1, y1, w, col):
        p0 = to_xy(x0, y0)
        p1 = to_xy(x1, y1)
        draw_round_line(draw, p0[0], p0[1], p1[0], p1[1], w, col)

    def spine(u):
        return (math.sin(swim_phase - u * 3.1) * (1.0 + u * 4.8) + (u * u) * turn_bend) * scale

    hl = body_len * 0.5
    hh = body_h * 0.5
    ny = spine(0.0)
    bx = hl * (0.54 if breed == "discus" else 0.60)
    bh = hh * (0.58 if breed == "clown" else 0.50)
    stroke(hl, ny, bx, ny - bh, sw, core)
    stroke(hl, ny, bx, ny + bh, sw, core)

    if breed == "koi":
        ww = math.sin(swim_phase + 0.8) * 2.0 * scale
        stroke(hl, ny + 1.5 * scale, hl + 6.5 * scale, ny + 5.0 * scale + ww, fw, sec)
        stroke(hl, ny - 1.5 * scale, hl + 5.5 * scale, ny - 4.5 * scale - ww, fw, sec)
    elif breed == "angler":
        lb = math.sin(swim_phase * 0.85) * 2.5 * scale
        stroke(bx, ny - bh, hl + 3 * scale, ny - hh * 0.92, fw, sec)
        stroke(hl + 3 * scale, ny - hh * 0.92, hl + 11.5 * scale, ny - hh * 0.35 + lb, fw, sec)
        lx, ly = to_xy(hl + 11.5 * scale, ny - hh * 0.35 + lb)
        r = 3.2 * UNIT_SCALE
        draw.ellipse((lx - r, ly - r, lx + r, ly + r), fill=acc)

    rf, rb = hl * 0.12, -hl * 0.44
    for r_i in range(ribs):
        tr = r_i / (ribs - 1) if ribs > 1 else 0.5
        rx = rf + (rb - rf) * tr
        u = 0.28 + tr * 0.42
        wy = spine(u)
        hs = (1.06 - abs(tr - 0.42) * 0.65) if breed == "discus" else ((1.02 - tr * 0.24) if breed == "clown" else (0.96 - tr * 0.34))
        rh = hh * hs
        cdx = (5.2 if breed == "discus" else 3.8) * scale * hs
        tdx = math.sin(swim_phase - u * 3.1 + 1.2) * 1.2 * scale
        rc = sec if ((breed in ("koi", "clown") and r_i == 1) or (breed == "discus" and (r_i & 1) == 1)) else core
        stroke(rx - cdx + tdx, wy - rh, rx, wy, sw, rc)
        stroke(rx, wy, rx - cdx - tdx, wy + rh, sw, rc)

    cx = -hl * 0.68
    cy = spine(0.76)
    ty = spine(1.0)
    if breed == "betta":
        vx = -hl * 1.28
        vh = hh * 1.15
        swv = math.sin(swim_phase - 3.6) * 3.2 * scale
        stroke(cx, cy, vx, ty - vh + swv, sw * 0.88, core)
        stroke(cx, cy, vx - 3.0 * scale, ty + swv * 0.6, fw, sec)
        stroke(cx, cy, vx, ty + vh - swv, sw * 0.88, core)
        stroke(hl * 0.05, spine(0.32) - hh * 1.05, -hl * 0.62, cy - hh * 1.15, fw, sec)
    else:
        fx = -hl * (1.16 if breed == "koi" else 1.08)
        fh = hh * (0.72 if breed == "discus" else 0.88)
        tc = sec if breed == "clown" else core
        stroke(cx, cy, fx, ty - fh, sw, tc)
        stroke(cx, cy, fx, ty + fh, sw, tc)

    ex, ey = to_xy(hl * 0.36, spine(0.16))
    er = 3.8 * UNIT_SCALE
    draw.ellipse((ex - er, ey - er, ex + er, ey + er), fill=acc)
    ir = er * 0.50
    draw.ellipse((ex - ir, ey - ir, ex + ir, ey + ir), fill=(0, 0, 0))


def draw_floating_bottle(draw, x_u, y_u, tilt_rad, direction, glow_phase, surf_col):
    pulse = 0.5 + 0.5 * math.sin(glow_phase)
    glass = blend(hex_rgb(0x9EEAF8), (255, 255, 255), 0.25 + pulse * 0.25)
    scroll = blend(hex_rgb(0xE8C884), hex_rgb(0xFFF3D4), 0.35 + pulse * 0.40)
    cork = hex_rgb(0xC8925A)
    ct, st = math.cos(tilt_rad), math.sin(tilt_rad)
    sc = 1.28  # slightly heroic for mobile Reel clarity

    def xf(lx, ly):
        lx *= direction * sc
        ly *= sc
        return px(x_u + lx * ct - ly * st), px(y_u + lx * st + ly * ct)

    # Warm parchment scroll lines inside
    draw_round_line(draw, *xf(-8.5, -1.6), *xf(2.8, -1.6), 6.0, scroll)
    draw_round_line(draw, *xf(-7.5, 1.4), *xf(1.8, 1.4), 5.0, scroll)

    # Translucent bottle silhouette
    pts = [xf(lx, ly) for lx, ly in [
        (-11.5, -4.8), (3.5, -4.8), (7.2, -2.5), (12.2, -2.5),
        (12.2, 2.5), (7.2, 2.5), (3.5, 4.8), (-11.5, 4.8), (-13.6, 0.0), (-11.5, -4.8)
    ]]
    for i in range(len(pts) - 1):
        draw_round_line(draw, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], 5.4, glass)
    # Cork
    c_pts = [xf(lx, ly) for lx, ly in [(12.0, -2.1), (15.4, -2.1), (15.4, 2.1), (12.0, 2.1)]]
    draw.polygon(c_pts, fill=cork)
    # Specular glint + water meniscus
    draw_round_line(draw, *xf(-9.2, -3.2), *xf(2.0, -3.2), 3.0, (255, 255, 255))
    draw_round_line(draw, px(x_u - 16), px(y_u + 4.5), px(x_u + 15), px(y_u + 4.5), 3.5, surf_col)


def draw_moon_jelly(draw, x_u, y_u, phase):
    col = hex_rgb(0xD28CFF)
    p = math.sin(phase) * 3.2
    bw, bh = 14.0 + p, 11.5 - p * 0.4
    draw.arc((px(x_u - bw), px(y_u - bh), px(x_u + bw), px(y_u + bh * 0.5)), 180, 360, fill=col, width=8)
    draw_round_line(draw, px(x_u - bw), px(y_u - 2), px(x_u + bw), px(y_u - 2), 4.5, hex_rgb(0xF3E6FF))
    for tx in (-7.0, 0.0, 7.0):
        s1 = math.sin(phase + tx * 0.45) * 4.0
        s2 = math.sin(phase - 1.3 + tx * 0.45) * 5.5
        draw_round_line(draw, px(x_u + tx), px(y_u + 1), px(x_u + tx + s1), px(y_u + 14), 5.0, col)
        draw_round_line(draw, px(x_u + tx + s1), px(y_u + 14), px(x_u + tx + s2), px(y_u + 28), 4.0, col)


def draw_seahorse(draw, x_u, y_u, facing, phase):
    col = hex_rgb(0xFFD166)
    acc = hex_rgb(0xFFF5DB)
    d = float(facing)
    ff = math.sin(phase * 3.2) * 3.2
    cs = math.sin(phase * 0.8) * 1.6
    segs = [
        ((-2, -14), (4, -11), 7.5, col), ((4, -11), (11, -10), 6.2, col),
        ((-2, -14), (-4, -5), 7.5, col), ((-4, -5), (3, 2), 8.2, col),
        ((3, 2), (-2, 10), 7.0, col),
        ((-2, 10), (2 + cs * d, 16), 6.0, col), ((2 + cs * d, 16), (5 + cs * d, 13), 5.2, col),
        ((-4, -3), (-9, -5 + ff), 4.8, acc), ((-3, 1), (-8, 2 + ff), 4.8, acc),
    ]
    for (x0, y0), (x1, y1), w, c in segs:
        draw_round_line(draw, px(x_u + d * x0), px(y_u + y0), px(x_u + d * x1), px(y_u + y1), w, c)
    ex, ey = px(x_u + d * 2.2), px(y_u - 11.0)
    draw.ellipse((ex - 7, ey - 7, ex + 7, ey + 7), fill=acc)
    draw.ellipse((ex - 3, ey - 3, ex + 3, ey + 3), fill=(0, 0, 0))


def draw_sea_turtle(draw, x_u, y_u, facing, phase):
    col = hex_rgb(0x52E5B8)
    acc = hex_rgb(0xD9FFF0)
    d = float(facing)
    st = math.sin(phase) * 7.8
    segs = [
        ((-14, 0), (-7, -9), 8.0, col), ((-7, -9), (8, -8), 8.0, col),
        ((8, -8), (14, 0), 8.0, col), ((-14, 0), (14, 0), 7.0, col),
        ((-6, -4.5), (6, -4.5), 4.2, acc), ((14, -1), (22, -3.5), 7.8, col),
        ((7, 1), (2, 13 + st), 7.5, col), ((7, -1), (10, -11 - st * 0.5), 6.0, col),
        ((-12, 1), (-19, 4 - st * 0.3), 6.0, col),
    ]
    for (x0, y0), (x1, y1), w, c in segs:
        draw_round_line(draw, px(x_u + d * x0), px(y_u + y0), px(x_u + d * x1), px(y_u + y1), w, c)
    ex, ey = px(x_u + d * 19.5), px(y_u - 4.0)
    draw.ellipse((ex - 5, ey - 5, ex + 5, ey + 5), fill=acc)


def draw_janitor_fish(draw, x_u, y_u, angle_deg, sy, phase):
    col = hex_rgb(0xC2A878)
    acc = hex_rgb(0xFFF0D0)
    rad = math.radians(angle_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    wiggle = math.sin(phase * 2.2) * 2.8

    def xf(lx, ly):
        ly *= sy
        return px(x_u + lx * ca - ly * sa), px(y_u + lx * sa + ly * ca)

    # Flat belly against floor/glass, domed armored back & sail dorsal fin
    segs = [
        ((15, 3), (-14, 3), 7.0, col),
        ((15, 3), (8, -5), 7.5, col),
        ((8, -5), (-5, -6), 7.5, col),
        ((-5, -6), (-14, 1 + wiggle * 0.4), 6.5, col),
        ((4, -6), (-2, -13), 5.5, acc),
        ((-2, -13), (-7, -6), 5.5, acc),
        ((-14, 2 + wiggle * 0.4), (-22, -3 + wiggle), 6.0, col),
        ((-14, 2 + wiggle * 0.4), (-21, 5 + wiggle), 6.0, col),
    ]
    for p0, p1, w, c in segs:
        draw_round_line(draw, *xf(*p0), *xf(*p1), w, c)
    ex, ey = xf(8.5, -1.5)
    draw.ellipse((ex - 5, ey - 5, ex + 5, ey + 5), fill=acc)


# ---------------------------------------------------------------------------
# Minimalist Overlay Cards & Captions (Safe for YouTube Shorts & FB Reels!)
# ---------------------------------------------------------------------------
def draw_centered_text(overlay_draw, y_px, text, font, fill_rgba):
    bbox = overlay_draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    overlay_draw.text(((W - tw) * 0.5, y_px), text, font=font, fill=fill_rgba)


def wrap_lines(draw, text, font, max_w):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        test = f"{cur} {w}".strip()
        if draw.textbbox((0, 0), test, font=font)[2] <= max_w:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def draw_matte_pill(overlay_draw, y_px, text, accent_rgb, alpha):
    if alpha <= 0.02:
        return
    a = int(255 * alpha)
    bbox = overlay_draw.textbbox((0, 0), text, font=F_PILL)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    pw, ph = tw + 84, th + 34
    x0 = (W - pw) * 0.5
    overlay_draw.rounded_rectangle(
        (x0, y_px, x0 + pw, y_px + ph),
        radius=ph * 0.5,
        fill=(17, 19, 23, int(230 * alpha)),
        outline=(accent_rgb[0], accent_rgb[1], accent_rgb[2], int(170 * alpha)),
        width=2,
    )
    overlay_draw.ellipse((x0 + 26, y_px + ph * 0.5 - 7, x0 + 40, y_px + ph * 0.5 + 7), fill=(*accent_rgb, a))
    overlay_draw.text((x0 + 54, y_px + (ph - th) * 0.5 - 4), text, font=F_PILL, fill=(240, 242, 246, a))


def draw_bottle_letter_card(img, alpha, category, title, body, signature, art_progress=None):
    if alpha <= 0.02:
        return img
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)

    # Soft dim behind card
    od.rectangle((0, 0, W, H), fill=(0, 0, 0, int(130 * alpha)))

    card_w = 880
    card_x0 = (W - card_w) // 2
    card_y0 = 490 if art_progress is not None else 550
    card_h = 840 if art_progress is not None else 700
    card_y1 = card_y0 + card_h

    a_bg = int(244 * alpha)
    a_tx = int(255 * alpha)
    parch = (230, 213, 178, a_tx)

    od.rounded_rectangle(
        (card_x0, card_y0, card_x0 + card_w, card_y1),
        radius=44,
        fill=(17, 19, 23, a_bg),
        outline=(46, 52, 64, a_tx),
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
    od.text((card_x0 + pad + 32, cy), category, font=F_TAG, fill=parch)
    cy += 52
    od.text((card_x0 + pad, cy), title, font=F_CARD_TITLE, fill=(242, 245, 250, a_tx))
    cy += 78

    # Optional animated Doodle Art box (Moonlight on Still Water)
    if art_progress is not None:
        ax0, ay0, ax1, ay1 = card_x0 + pad, cy, card_x0 + card_w - pad, cy + 310
        od.rounded_rectangle((ax0, ay0, ax1, ay1), radius=28, fill=(10, 13, 18, a_bg), outline=(36, 42, 54, a_tx), width=2)
        acx, acy = (ax0 + ax1) * 0.5, (ay0 + ay1) * 0.5
        p = max(0.0, min(1.0, art_progress))
        ivory = (243, 231, 201, a_tx)
        gold = (234, 194, 122, a_tx)
        aqua = (127, 217, 232, a_tx)
        # Step 1: Crescent moon blooms
        if p > 0.05:
            mp = min(1.0, (p - 0.05) / 0.25)
            mr = 52 * mp
            mx, my = acx - 56, acy - 46
            od.ellipse((mx - mr, my - mr, mx + mr, my + mr), fill=ivory)
            od.ellipse((mx + 22 * mp - mr * 0.88, my - 13 * mp - mr * 0.88, mx + 22 * mp + mr * 0.88, my - 13 * mp + mr * 0.88), fill=(10, 13, 18, a_bg))
        # Step 2: Quiet stars appear
        if p > 0.30:
            sp = min(1.0, (p - 0.30) / 0.25)
            for sx, sy, sr, sc in [(acx + 95, acy - 72, 13, gold), (acx + 36, acy - 102, 8, ivory), (acx - 148, acy - 82, 9, aqua)]:
                rr = sr * sp
                od.line((sx - rr, sy, sx + rr, sy), fill=sc, width=4)
                od.line((sx, sy - rr, sx, sy + rr), fill=sc, width=4)
        # Step 3: Rippling silver moon reflection lines draw across the sea
        if p > 0.45:
            rp = min(1.0, (p - 0.45) / 0.45)
            widths = [135, 98, 64, 34]
            for i, rw in enumerate(widths):
                line_p = max(0.0, min(1.0, rp * 4.0 - i * 0.65))
                if line_p > 0:
                    ry = acy + 38 + i * 28
                    col = aqua if i % 2 == 0 else ivory
                    od.line((acx - rw * line_p, ry, acx + rw * line_p, ry), fill=col, width=5)
        cy = ay1 + 34

    # Body text
    lines = wrap_lines(od, body, F_CARD_BODY, card_w - pad * 2)
    for ln in lines:
        od.text((card_x0 + pad, cy), ln, font=F_CARD_BODY, fill=(217, 223, 232, a_tx))
        cy += 52

    # Divider + signature
    div_y = card_y1 - 115
    od.line((card_x0 + pad, div_y, card_x0 + card_w - pad, div_y), fill=(40, 46, 58, a_tx), width=2)
    sig_w = od.textbbox((0, 0), signature, font=F_CARD_SIG)[2]
    od.text((card_x0 + card_w - pad - sig_w, div_y + 26), signature, font=F_CARD_SIG, fill=parch)

    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")


# ---------------------------------------------------------------------------
# Smooth Non-Flipping Fish Choreography Helper
# ---------------------------------------------------------------------------
def smooth_fish_state(t, x_center, x_amp, y_center, y_amp, speed_rad, phase_off):
    ang = t * speed_rad + phase_off
    x = x_center + math.sin(ang) * x_amp
    y = y_center + math.sin(ang * 2.0) * y_amp * 0.48 + math.cos(ang * 0.7) * y_amp * 0.52
    vx = math.cos(ang) * x_amp * speed_rad
    vy = (math.cos(ang * 2.0) * 2.0 * y_amp * 0.48 - math.sin(ang * 0.7) * 0.7 * y_amp * 0.52) * speed_rad
    # Continuous smooth 3D turning (-1..+1): NEVER snaps!
    facing_scale = math.tanh(vx / 14.0)
    turn_bend = (1.0 - abs(facing_scale)) * (6.5 if vx >= 0 else -6.5)
    spd = math.hypot(vx, vy)
    pitch = max(-0.34, min(0.34, vy / max(10.0, spd)))
    swim_phase = t * 5.2 + phase_off
    return x, y, facing_scale, pitch, swim_phase, turn_bend


# ---------------------------------------------------------------------------
# Reel Pipeline: Pipe RGB24 frames directly to FFmpeg + mux stereo WAV
# ---------------------------------------------------------------------------
def encode_reel(filename, dur_sec, biome_audio, chime_times, frame_fn, preview_time_sec, seed):
    mp4_path = OUT_DIR / filename
    wav_path = OUT_DIR / (Path(filename).stem + ".wav")
    print(f"Rendering {filename} ({dur_sec:.0f}s)...", flush=True)

    synthesize_audio(wav_path, dur_sec, biome_audio, chime_times=chime_times, seed=seed)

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


def draw_ambient_particles(draw, t, biome_key, seed=1):
    b = BIOMES[biome_key]
    # Floating water motes
    for i in range(12):
        mx = ((i * 37.3 + t * (6.0 + (i % 3) * 2.2)) % (WORLD_W + 8)) - 4
        my = WATER_Y + 30 + ((i * 71.7) % (WORLD_H - WATER_Y - 100)) + math.sin(t * 1.1 + i) * 3.0
        r = 3.0 if i % 3 == 0 else 2.0
        draw.ellipse((px(mx) - r, px(my) - r, px(mx) + r, px(my) + r), fill=blend(b["surf_line"], (255, 255, 255), 0.35))
    # Gentle rising bubbles
    for i in range(7):
        period = 8.5 + (i % 4) * 1.6
        frac = ((t + i * 1.9) % period) / period
        bx = (0.14 + (i * 0.13)) * WORLD_W + math.sin(t * 3.2 + i) * 5.0
        by = (WORLD_H - 42) - frac * (WORLD_H - WATER_Y - 50)
        br = (2.0 + (i % 3) * 0.9) * UNIT_SCALE
        draw.ellipse((px(bx) - br, px(by) - br, px(bx) + br, px(by) + br), outline=b["surf_line"], width=3)


def draw_hook_and_cta(img, hook_text=None, hook_alpha=0.0, sub_text=None, sub_alpha=0.0, cta_text=None, cta_alpha=0.0, pill_text=None, pill_accent=(120, 220, 240), pill_alpha=0.0):
    if max(hook_alpha, sub_alpha, cta_alpha, pill_alpha) <= 0.01:
        return img
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    if hook_text and hook_alpha > 0.02:
        a = int(245 * hook_alpha)
        lines = wrap_lines(od, hook_text, F_HOOK, W - 160)
        y = 330
        for ln in lines:
            draw_centered_text(od, y + 3, ln, F_HOOK, (0, 0, 0, int(140 * hook_alpha)))
            draw_centered_text(od, y, ln, F_HOOK, (242, 246, 252, a))
            y += 64
    if sub_text and sub_alpha > 0.02:
        draw_centered_text(od, 470, sub_text, F_SUB, (205, 218, 232, int(235 * sub_alpha)))
    if pill_text and pill_alpha > 0.02:
        draw_matte_pill(od, 1380, pill_text, pill_accent, pill_alpha)
    if cta_text and cta_alpha > 0.02:
        a = int(235 * cta_alpha)
        draw_centered_text(od, 1495, cta_text, F_CTA, (230, 213, 178, a))
    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")


def smooth_window(t, t_in, t_full_in, t_full_out, t_out):
    if t <= t_in or t >= t_out:
        return 0.0
    if t < t_full_in:
        return (t - t_in) / max(0.01, t_full_in - t_in)
    if t > t_full_out:
        return (t_out - t) / max(0.01, t_out - t_full_out)
    return 1.0


# ---------------------------------------------------------------------------
# Build the 5 Curated 15s-24s Reels
# ---------------------------------------------------------------------------
def build_all_reels():
    # REEL 1 (22s): Floating Bottle Short Story — Iwagumi Nature
    def reel1_frame(t, dur):
        b = BIOMES["iwagumi"]
        img = get_base_backdrop("iwagumi")
        d = ImageDraw.Draw(img)
        draw_water_surface(d, "iwagumi", t)
        draw_ambient_particles(d, t, "iwagumi")
        draw_seaweeds(d, "iwagumi", t)

        # Bottle floats in until t=5.8s, then dissolves into golden ripple
        if t < 5.8:
            bx = 42.0 + t * 21.0
            by = surface_wave_y(bx, t) + 1.8 + math.sin(t * 1.9) * 1.1
            tilt = math.sin(t * 1.6) * 0.14 - 0.10
            draw_floating_bottle(d, bx, by, tilt, 1, t * 2.0, b["surf_line"])
        elif t < 7.8:
            rp = (t - 5.8) / 2.0
            rx = px(42.0 + 5.8 * 21.0)
            ry = px(WATER_Y + 2.0)
            rad = px(8.0 + rp * 42.0)
            col = blend((0, 0, 0), hex_rgb(0xFFE09E), 1.0 - rp)
            d.ellipse((rx - rad, ry - rad * 0.35, rx + rad, ry + rad * 0.35), outline=col, width=4)

        f1 = smooth_fish_state(t, WORLD_W * 0.50, 95.0, 275.0, 62.0, 0.38, 0.2)
        f2 = smooth_fish_state(t, WORLD_W * 0.50, 88.0, 365.0, 52.0, 0.33, 3.1)
        draw_bone_fish(d, *f1, b["fish1"])
        draw_bone_fish(d, *f2, b["fish2"])

        hook_a = smooth_window(t, 0.3, 1.1, 4.8, 5.7)
        card_a = smooth_window(t, 5.8, 6.6, 16.5, 17.6)
        cta_a = smooth_window(t, 17.6, 18.4, 21.2, 22.0)
        img = draw_bottle_letter_card(
            img, card_a,
            "SHORT STORY",
            "The Lantern Keeper's Duty",
            "Every dusk, an old keeper lit a single glass lantern by the pier even when no ships were due. When asked why, he smiled: 'You never know who is drifting in the dark, simply needing proof that a warm shore exists.'",
            "— From a quiet pier",
        )
        return draw_hook_and_cta(
            img,
            hook_text="A bottle floated into my midnight aquarium...",
            hook_alpha=hook_a,
            cta_text="Breathe slow  •  Follow for nightly notes",
            cta_alpha=cta_a,
        )

    only = set(sys.argv[2:])

    if not only or "1" in only:
        encode_reel("reel_01_bottle_story.mp4", 22.0, "iwagumi", [5.8], reel1_frame, preview_time_sec=10.5, seed=101)

    # REEL 2 (20s): Floating Bottle Minimalist Doodle Art — Abyssal Trench
    def reel2_frame(t, dur):
        b = BIOMES["abyssal"]
        img = get_base_backdrop("abyssal")
        d = ImageDraw.Draw(img)
        draw_water_surface(d, "abyssal", t)
        draw_ambient_particles(d, t, "abyssal")
        draw_seaweeds(d, "abyssal", t)

        # Pulsing Moon Jellyfish gliding calmly
        jx = 55.0 + t * 11.5
        jy = 215.0 + math.sin(t * 1.1) * 14.0
        draw_moon_jelly(d, jx, jy, t * 2.4)

        if t < 5.2:
            bx = WORLD_W - 36.0 - t * 22.0
            by = surface_wave_y(bx, t) + 1.8 + math.sin(t * 1.8) * 1.1
            draw_floating_bottle(d, bx, by, math.sin(t * 1.5) * 0.14 + 0.10, -1, t * 2.2, b["surf_line"])

        f1 = smooth_fish_state(t, WORLD_W * 0.48, 86.0, 315.0, 56.0, 0.34, 1.0)
        f2 = smooth_fish_state(t, WORLD_W * 0.52, 82.0, 395.0, 48.0, 0.30, 4.1)
        draw_bone_fish(d, *f1, b["fish1"])
        draw_bone_fish(d, *f2, b["fish2"])

        hook_a = smooth_window(t, 0.3, 1.0, 4.4, 5.2)
        card_a = smooth_window(t, 5.2, 6.0, 15.6, 16.6)
        art_p = max(0.0, min(1.0, (t - 5.8) / 5.2))
        cta_a = smooth_window(t, 16.5, 17.2, 19.3, 20.0)
        img = draw_bottle_letter_card(
            img, card_a,
            "DOODLE ART",
            "Moonlight on Still Water",
            "Even a slender crescent moon turns the darkest ocean into a path of silver.",
            "— Drawn by starlight",
            art_progress=art_p,
        )
        return draw_hook_and_cta(
            img,
            hook_text="Wait for the sketch inside the bottle...",
            hook_alpha=hook_a,
            cta_text="Save this for a quiet night  •  Digital Aquarium",
            cta_alpha=cta_a,
        )

    if not only or "2" in only:
        encode_reel("reel_02_bottle_doodle_art.mp4", 20.0, "abyssal", [5.2], reel2_frame, preview_time_sec=11.5, seed=202)

    # REEL 3 (24s): 2 AM Deep Sleep Breathing & Feeding — Zen Koi Pond
    def reel3_frame(t, dur):
        b = BIOMES["koi"]
        img = get_base_backdrop("koi")
        d = ImageDraw.Draw(img)
        draw_water_surface(d, "koi", t)
        draw_ambient_particles(d, t, "koi")
        draw_seaweeds(d, "koi", t)

        # Occasional golden seahorse drifting calmly
        draw_seahorse(d, 255.0 - t * 4.2, 345.0 + math.sin(t * 1.4) * 10.0, -1, t * 2.0)

        # Gentle golden food pellets dropped at t=11.5s
        if 11.5 <= t <= 18.5:
            age = t - 11.5
            for pi, (ox, sp) in enumerate([(-12, 26), (0, 31), (11, 24), (5, 29)]):
                py = WATER_Y + 6.0 + age * sp
                if py < 260.0:
                    ppx, ppy = px(WORLD_W * 0.50 + ox + math.sin(t * 2.2 + pi) * 4.5), px(py)
                    d.ellipse((ppx - 9, ppy - 9, ppx + 9, ppy + 9), fill=hex_rgb(0xFFBE55))

        f1 = smooth_fish_state(t, WORLD_W * 0.50, 92.0, 265.0, 48.0, 0.30, 0.5)
        f2 = smooth_fish_state(t, WORLD_W * 0.50, 86.0, 355.0, 46.0, 0.27, 3.6)
        draw_bone_fish(d, *f1, b["fish1"])
        draw_bone_fish(d, *f2, b["fish2"])

        hook_txt, hook_a, sub_txt, sub_a = None, 0.0, None, 0.0
        if t < 5.0:
            hook_txt = "POV: It's 2 AM and your mind won't slow down."
            hook_a = smooth_window(t, 0.3, 1.1, 4.1, 5.0)
        elif t < 10.2:
            hook_txt = "Drop your shoulders."
            hook_a = smooth_window(t, 5.2, 6.1, 9.2, 10.2)
            sub_txt = "Inhale slowly for 4 seconds..."
            sub_a = smooth_window(t, 6.2, 7.0, 9.2, 10.2)
        elif t < 16.5:
            hook_txt = "Exhale everything heavy."
            hook_a = smooth_window(t, 10.5, 11.4, 15.5, 16.5)
            sub_txt = "Deep Sleep Rhodes  •  Deep Sea Waves"
            sub_a = smooth_window(t, 11.5, 12.4, 15.5, 16.5)

        cta_a = smooth_window(t, 17.5, 18.4, 23.0, 24.0)
        return draw_hook_and_cta(
            img,
            hook_text=hook_txt, hook_alpha=hook_a,
            sub_text=sub_txt, sub_alpha=sub_a,
            cta_text="Full 8-hour dark OLED aquarium in bio",
            cta_alpha=cta_a,
        )

    if not only or "3" in only:
        encode_reel("reel_03_deep_sleep_2am.mp4", 24.0, "koi", [11.5], reel3_frame, preview_time_sec=8.0, seed=303)

    # REEL 4 (20s): Surprise Living Guests Showcase — Coral Reef Lagoon
    def reel4_frame(t, dur):
        b = BIOMES["coral"]
        img = get_base_backdrop("coral")
        d = ImageDraw.Draw(img)
        draw_water_surface(d, "coral", t)
        draw_ambient_particles(d, t, "coral")
        draw_seaweeds(d, "coral", t)

        f1 = smooth_fish_state(t, WORLD_W * 0.48, 86.0, 250.0, 42.0, 0.36, 0.4)
        f2 = smooth_fish_state(t, WORLD_W * 0.52, 84.0, 325.0, 42.0, 0.32, 3.5)
        draw_bone_fish(d, *f1, b["fish1"])
        draw_bone_fish(d, *f2, b["fish2"])

        pill, pill_col, pill_a = None, b["surf_line"], 0.0
        # 4.2..10.2s: Sea Turtle glides across upper reef
        if 3.8 <= t <= 10.5:
            u = (t - 3.8) / 6.7
            tx = -25.0 + u * (WORLD_W + 55.0)
            ty = 175.0 + math.sin(t * 1.4) * 10.0
            draw_sea_turtle(d, tx, ty, 1, t * 2.5)
            pill, pill_col, pill_a = "Sea Turtle", hex_rgb(0x52E5B8), smooth_window(t, 4.4, 5.1, 9.2, 10.0)

        # 9.8..16.2s: Janitor Fish grazes floor then climbs right glass wall cleanly inside frame
        if 9.5 <= t <= 16.5:
            lt = t - 9.5
            if lt < 2.6:
                jx = 160.0 + (lt / 2.6) * (WORLD_W - 171.0)
                jy = floor_y(jx, "coral") - 6.0
                draw_janitor_fish(d, jx, jy, 0.0, 1.0, t * 3.0)
            else:
                climb_u = (lt - 2.6) / 4.4
                jx = WORLD_W - 11.0
                jy = (floor_y(jx, "coral") - 12.0) - climb_u * 240.0
                draw_janitor_fish(d, jx, jy, -90.0, 1.0, t * 3.2)
            pill, pill_col, pill_a = "Janitor Fish (Glass Cleaner)", hex_rgb(0xC2A878), smooth_window(t, 10.2, 10.9, 15.2, 16.0)

        # 15.2..20s: Moon Jellyfish & Seahorse duet
        if t >= 14.8:
            draw_moon_jelly(d, 95.0 + (t - 14.8) * 14.0, 190.0, t * 2.6)
            draw_seahorse(d, 235.0 - (t - 14.8) * 8.0, 390.0, -1, t * 2.2)
            pill, pill_col, pill_a = "Moon Jelly & Seahorse", hex_rgb(0xD28CFF), smooth_window(t, 15.6, 16.3, 19.2, 20.0)

        hook_a = smooth_window(t, 0.3, 1.0, 4.0, 4.8)
        cta_a = smooth_window(t, 16.4, 17.2, 19.4, 20.0)
        return draw_hook_and_cta(
            img,
            hook_text="My minimalist OLED aquarium has surprise visitors...",
            hook_alpha=hook_a,
            pill_text=pill, pill_accent=pill_col, pill_alpha=pill_a,
            cta_text="Digital Aquarium  •  Live OLED Wallpaper",
            cta_alpha=cta_a,
        )

    if not only or "4" in only:
        encode_reel("reel_04_living_guests_showcase.mp4", 20.0, "coral", [10.0], reel4_frame, preview_time_sec=13.5, seed=404)

    # REEL 5 (18s): All 6 Calm Worlds Showcase (3s each + engagement CTA)
    order = ["iwagumi", "koi", "coral", "bamboo", "abyssal", "amazon"]

    def reel5_frame(t, dur):
        idx = min(5, int(t / 3.0))
        local_t = t - idx * 3.0
        bkey = order[idx]
        b = BIOMES[bkey]
        img = get_base_backdrop(bkey)
        d = ImageDraw.Draw(img)
        draw_water_surface(d, bkey, t)
        draw_ambient_particles(d, t, bkey)
        draw_seaweeds(d, bkey, t)

        f1 = smooth_fish_state(t, WORLD_W * 0.50, 92.0, 265.0, 48.0, 0.42, idx * 1.1)
        f2 = smooth_fish_state(t, WORLD_W * 0.50, 88.0, 355.0, 44.0, 0.36, idx * 1.1 + 3.0)
        draw_bone_fish(d, *f1, b["fish1"])
        draw_bone_fish(d, *f2, b["fish2"])

        # Smooth dark crossfade between worlds
        fade = 1.0
        if local_t < 0.28 and idx > 0:
            fade = local_t / 0.28
        elif local_t > 2.72 and idx < 5:
            fade = (3.0 - local_t) / 0.28
        if fade < 0.99:
            arr = (np.asarray(img, dtype=np.float32) * fade).astype(np.uint8)
            img = Image.fromarray(arr, mode="RGB")

        hook_a = smooth_window(t, 0.2, 0.8, 3.2, 4.0)
        pill_a = smooth_window(local_t, 0.15, 0.45, 2.55, 2.90)
        cta_a = smooth_window(t, 14.8, 15.5, 17.6, 18.0)
        return draw_hook_and_cta(
            img,
            hook_text="6 calm worlds in your pocket.",
            hook_alpha=hook_a,
            pill_text=f"{idx + 1}/6  {b['name']}",
            pill_accent=b["surf_line"],
            pill_alpha=pill_a,
            cta_text="Which world would you sleep to? Comment 1-6",
            cta_alpha=cta_a,
        )

    if not only or "5" in only:
        encode_reel("reel_05_six_worlds_random.mp4", 18.0, "bamboo", [3.0, 9.0, 15.0], reel5_frame, preview_time_sec=16.5, seed=505)


if __name__ == "__main__":
    build_all_reels()
    print("ALL REQUESTED REELS GENERATED SUCCESSFULLY!")
