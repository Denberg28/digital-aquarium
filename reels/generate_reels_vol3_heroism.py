#!/usr/bin/env python3
"""
Generate Volume III (Reels 11-15) — Heroism of the Deep (3-Act Micro-Cinema)
9:16 vertical (1080x1920, 30 FPS, H.264 + 44.1kHz stereo AAC) for YouTube Shorts
and Facebook Reels.

Each reel is a complete 3-act visual heroism storyboard acted out live by
Digital Aquarium's kinetic-bone fish & ocean guardians, paired with a custom
cinematic Heroic Rhodes + warm low cello/pad swell + stereo ocean tide score.
"""

import math
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import generate_reels as base
import generate_reels_vol2 as vol2

W, H, FPS, SR = base.W, base.H, base.FPS, base.SR
UNIT_SCALE, WORLD_W, WORLD_H, WATER_Y = base.UNIT_SCALE, base.WORLD_W, base.WORLD_H, base.WATER_Y
px = base.px
hex_rgb = base.hex_rgb
blend = base.blend
surface_wave_y = base.surface_wave_y

OUT_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else SCRIPT_DIR
OUT_DIR.mkdir(parents=True, exist_ok=True)
PREVIEW_DIR = OUT_DIR / "previews"
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# Cinematic Heroic Audio Engine (Heroic Rhodes + Warm Cello/Pad Swell + Tide)
# ---------------------------------------------------------------------------
HERO_PROGS = {
    # Reel 11: Dm9 -> Fmaj7 -> Gsus4 -> A7sus4 -> Dmaj9 (Upstream Courage -> Golden Breakthrough!)
    "upstream": (
        0.88,
        [
            (146.83, 220.00, [261.63, 293.66, 329.63, 349.23, 440.00, 523.25]),
            (174.61, 261.63, [261.63, 329.63, 349.23, 392.00, 440.00, 523.25]),
            (196.00, 293.66, [293.66, 329.63, 392.00, 440.00, 523.25, 587.33]),
            (146.83, 220.00, [293.66, 369.99, 440.00, 554.37, 587.33, 739.99]),
        ],
        [587.33, 739.99, 880.00],
    ),
    # Reel 12: Am9 -> Fmaj9 -> Cmaj9 -> G6/9 (Tender Light in the Abyss)
    "lantern_hero": (
        0.94,
        [
            (110.00, 164.81, [246.94, 261.63, 329.63, 392.00, 440.00, 523.25]),
            (174.61, 220.00, [261.63, 329.63, 349.23, 392.00, 440.00, 523.25]),
            (130.81, 196.00, [261.63, 293.66, 329.63, 392.00, 493.88, 523.25]),
            (196.00, 146.83, [246.94, 293.66, 329.63, 392.00, 440.00, 587.33]),
        ],
        [523.25, 659.25, 783.99],
    ),
    # Reel 13: Cm9 -> Abmaj7 -> Ebmaj9 -> Bb6/9 (Noble Guardian Shield)
    "guardian": (
        0.90,
        [
            (130.81, 196.00, [233.08, 261.63, 293.66, 311.13, 392.00, 466.16]),
            (103.83, 155.56, [233.08, 261.63, 311.13, 349.23, 392.00, 466.16]),
            (155.56, 233.08, [293.66, 311.13, 349.23, 392.00, 466.16, 587.33]),
            (116.54, 174.61, [233.08, 261.63, 293.66, 349.23, 466.16, 587.33]),
        ],
        [587.33, 698.46, 932.33],
    ),
    # Reel 14: Ebmaj9 -> Cm9 -> Abmaj9 -> Bb11 (The Unbroken Lighthouse)
    "unbroken": (
        0.92,
        [
            (155.56, 233.08, [293.66, 311.13, 349.23, 392.00, 466.16, 587.33]),
            (130.81, 196.00, [233.08, 293.66, 311.13, 349.23, 392.00, 466.16]),
            (103.83, 155.56, [261.63, 311.13, 349.23, 392.00, 466.16, 523.25]),
            (116.54, 174.61, [233.08, 261.63, 293.66, 349.23, 466.16, 587.33]),
        ],
        [587.33, 783.99, 932.33],
    ),
    # Reel 15: Em9 -> Cmaj9 -> Gmaj9 -> Dsus4 -> Gmaj9 (Wings Over the Storm -> Dawn Finale)
    "wings": (
        0.90,
        [
            (164.81, 246.94, [246.94, 293.66, 329.63, 392.00, 493.88, 587.33]),
            (130.81, 196.00, [246.94, 293.66, 329.63, 392.00, 493.88, 523.25]),
            (196.00, 293.66, [246.94, 293.66, 329.63, 392.00, 440.00, 587.33]),
            (146.83, 220.00, [293.66, 329.63, 369.99, 440.00, 587.33, 739.99]),
        ],
        [587.33, 739.99, 880.00],
    ),
}


def synthesize_heroic_audio(wav_path: Path, dur_sec: float, mood_key: str, climax_time: float, chime_times=None, storm_rain=False, seed=1100):
    rng = np.random.default_rng(seed)
    n_samples = int(dur_sec * SR)
    dry_l = np.zeros(n_samples, dtype=np.float64)
    dry_r = np.zeros(n_samples, dtype=np.float64)
    pad_l = np.zeros(n_samples, dtype=np.float64)
    pad_r = np.zeros(n_samples, dtype=np.float64)

    beat, bars, chimes = HERO_PROGS[mood_key]
    motifs = [[0, 2, 4, 5], [1, 3, 4, 5], [2, 4, 5, 3], [0, 3, 5, 4]]

    def add_hero_rhodes(t0, freq, vel, note_dur, pan=0.0):
        s0 = int(t0 * SR)
        if s0 >= n_samples:
            return
        length = min(int(note_dur * SR), n_samples - s0)
        if length <= 16:
            return
        t = np.arange(length, dtype=np.float64) / SR
        atk = np.minimum(1.0, t / 0.042)
        atk_env = 0.5 - 0.5 * np.cos(atk * math.pi)
        ratio = t / note_dur
        dec_env = np.exp(-2.8 * ratio) * (1.0 - ratio * ratio)
        env = atk_env * dec_env * vel
        w = 2.0 * math.pi * freq * t
        sig = (
            np.sin(w)
            + np.sin(w * 2.0 + 0.45 * t) * (0.28 * np.exp(-1.4 * ratio))
            + np.sin(w * 3.0 - 0.20 * t) * (0.08 * np.exp(-2.4 * ratio))
        ) * env
        ang = (max(-0.85, min(0.85, pan)) + 1.0) * (math.pi * 0.25)
        dry_l[s0 : s0 + length] += sig * math.cos(ang)
        dry_r[s0 : s0 + length] += sig * math.sin(ang)

    def add_warm_cello_pad(t0, root_hz, fifth_hz, vel, note_dur):
        s0 = int(t0 * SR)
        if s0 >= n_samples:
            return
        length = min(int(note_dur * SR), n_samples - s0)
        if length <= 32:
            return
        t = np.arange(length, dtype=np.float64) / SR
        # Smooth bowed swell envelope (slow cinematic rise & release)
        u = t / note_dur
        swell = np.sin(np.clip(u, 0.0, 1.0) * math.pi) ** 1.15
        low_hz = root_hz * 0.5 if root_hz > 125.0 else root_hz
        # Lush stereo detuned cello/brass warmth (pure low-mid harmonics, zero buzz)
        s_l = (
            np.sin(2.0 * math.pi * low_hz * t) * 0.65
            + np.sin(2.0 * math.pi * (low_hz * 2.002) * t) * 0.30
            + np.sin(2.0 * math.pi * (fifth_hz * 0.999) * t) * 0.22
        ) * swell * vel
        s_r = (
            np.sin(2.0 * math.pi * (low_hz * 0.999) * t) * 0.65
            + np.sin(2.0 * math.pi * (low_hz * 1.998) * t) * 0.30
            + np.sin(2.0 * math.pi * (fifth_hz * 1.001) * t) * 0.22
        ) * swell * vel
        pad_l[s0 : s0 + length] += s_l
        pad_r[s0 : s0 + length] += s_r

    def add_triumph_bell(t0, freq, vel, note_dur, pan=0.0):
        s0 = int(t0 * SR)
        if s0 >= n_samples:
            return
        length = min(int(note_dur * SR), n_samples - s0)
        if length <= 16:
            return
        t = np.arange(length, dtype=np.float64) / SR
        atk = np.minimum(1.0, t / 0.018)
        atk_env = 0.5 - 0.5 * np.cos(atk * math.pi)
        ratio = t / note_dur
        env = atk_env * np.exp(-3.6 * ratio) * (1.0 - ratio * ratio) * vel
        sig = (
            np.sin(2.0 * math.pi * freq * t)
            + 0.24 * np.sin(2.0 * math.pi * (freq * 2.0) * t) * np.exp(-2.5 * ratio)
        ) * env
        ang = (max(-0.85, min(0.85, pan)) + 1.0) * (math.pi * 0.25)
        dry_l[s0 : s0 + length] += sig * math.cos(ang)
        dry_r[s0 : s0 + length] += sig * math.sin(ang)

    # Dynamic 3-act emotional intensity curve (intimate Act I -> rising Act II -> triumphant Act III)
    t_cur = 0.20
    bar_idx = 0
    while t_cur < dur_sec - 0.8:
        root, color, mel = bars[bar_idx % len(bars)]
        act_boost = 0.82 if t_cur < 5.5 else (1.02 if t_cur < climax_time else 1.22)
        add_hero_rhodes(t_cur, root, 0.19 * act_boost, beat * 4.5, pan=-0.16)
        add_hero_rhodes(t_cur + 0.10, color, 0.15 * act_boost, beat * 4.1, pan=0.14)
        add_warm_cello_pad(t_cur, root, color, 0.115 * act_boost, beat * 4.4)

        m = motifs[bar_idx % len(motifs)]
        add_hero_rhodes(t_cur + beat * 0.85, mel[m[0]], 0.155 * act_boost, beat * 3.6, pan=-0.20)
        add_hero_rhodes(t_cur + beat * 1.85, mel[m[1]], 0.165 * act_boost, beat * 3.5, pan=0.20)
        add_hero_rhodes(t_cur + beat * 2.85, mel[m[2]], 0.15 * act_boost, beat * 3.4, pan=-0.10)
        if t_cur >= climax_time - 2.0:
            # Rising heroic upper octave shimmer during Act II climax & Act III dawn
            add_triumph_bell(t_cur + beat * 1.0, mel[m[3]] * 2.0, 0.048, 3.2, pan=0.28)
            add_hero_rhodes(t_cur + beat * 3.45, mel[m[3]], 0.14 * act_boost, beat * 3.0, pan=0.12)
        bar_idx += 1
        t_cur += beat * 4.0

    # Triumphant rising arpeggio on heroic breakthrough moments
    if chime_times:
        for ct in chime_times:
            add_hero_rhodes(ct, chimes[0] * 0.5, 0.20, 4.2, pan=-0.24)
            add_triumph_bell(ct + 0.06, chimes[0], 0.072, 3.8, pan=-0.12)
            add_triumph_bell(ct + 0.18, chimes[1], 0.070, 4.0, pan=0.10)
            add_triumph_bell(ct + 0.30, chimes[2], 0.075, 4.4, pan=0.28)

    # Grand 3.2s warm cinematic hall reverb
    ir_len = int(3.2 * SR)
    ir_t = np.arange(ir_len, dtype=np.float64) / SR
    ir_env = np.exp(-2.2 * ir_t) * np.minimum(1.0, ir_t / 0.025)
    ir_l = rng.standard_normal(ir_len) * ir_env
    ir_r = rng.standard_normal(ir_len) * ir_env
    freqs_ir = np.fft.rfftfreq(ir_len, 1.0 / SR)
    lp_ir = 1.0 / (1.0 + (freqs_ir / 1600.0) ** 2)
    ir_l = np.fft.irfft(np.fft.rfft(ir_l) * lp_ir, n=ir_len)
    ir_r = np.fft.irfft(np.fft.rfft(ir_r) * lp_ir, n=ir_len)
    ir_norm = max(np.sqrt(np.sum(ir_l ** 2)), 1e-6)
    ir_l /= ir_norm
    ir_r /= ir_norm

    n_fft = 1 << (n_samples + ir_len - 1).bit_length()
    wet_l = np.fft.irfft(np.fft.rfft(dry_l + pad_l * 0.6, n=n_fft) * np.fft.rfft(ir_l, n=n_fft), n=n_fft)[:n_samples]
    wet_r = np.fft.irfft(np.fft.rfft(dry_r + pad_r * 0.6, n=n_fft) * np.fft.rfft(ir_r, n=n_fft), n=n_fft)[:n_samples]
    music_l = dry_l * 0.64 + pad_l * 0.62 + wet_l * 0.56
    music_r = dry_r * 0.64 + pad_r * 0.62 + wet_r * 0.56

    # Surging stereo deep-sea ocean swell (calms smoothly after climax!)
    t_arr = np.arange(n_samples, dtype=np.float64) / SR
    wn_l = rng.standard_normal(n_samples)
    wn_r = rng.standard_normal(n_samples)
    freqs = np.fft.rfftfreq(n_samples, 1.0 / SR)
    deep_filt = 1.0 / (1.0 + (freqs / 180.0) ** 2)
    foam_filt = (1.0 / (1.0 + (freqs / 620.0) ** 2)) * (freqs / (freqs + 80.0))
    deep_l = np.fft.irfft(np.fft.rfft(wn_l) * deep_filt, n=n_samples)
    deep_r = np.fft.irfft(np.fft.rfft(wn_r) * deep_filt, n=n_samples)
    foam_l = np.fft.irfft(np.fft.rfft(wn_l) * foam_filt, n=n_samples)
    foam_r = np.fft.irfft(np.fft.rfft(wn_r) * foam_filt, n=n_samples)
    deep_l /= max(np.std(deep_l), 1e-6)
    deep_r /= max(np.std(deep_r), 1e-6)
    foam_l /= max(np.std(foam_l), 1e-6)
    foam_r /= max(np.std(foam_r), 1e-6)

    swell = 0.5 - 0.5 * np.cos(2.0 * math.pi * (t_arr / 8.8 + 0.18))
    surf_env = 0.18 + (swell ** 1.35) * 0.82
    w_l = deep_l * 0.085 * (0.45 + surf_env * 0.55) + foam_l * 0.030 * (surf_env ** 1.4)
    w_r = deep_r * 0.085 * (0.45 + surf_env * 0.55) + foam_r * 0.030 * (surf_env ** 1.4)

    if storm_rain:
        # Soft storm rain during Act I & II that clears smoothly into dawn at climax_time!
        rain_fade = np.clip((climax_time + 1.5 - t_arr) / 3.5, 0.0, 1.0)
        rn_l = rng.standard_normal(n_samples)
        rn_r = rng.standard_normal(n_samples)
        rain_filt = (1.0 / (1.0 + (freqs / 2300.0) ** 2)) * (freqs / (freqs + 380.0))
        r_l = np.fft.irfft(np.fft.rfft(rn_l) * rain_filt, n=n_samples)
        r_r = np.fft.irfft(np.fft.rfft(rn_r) * rain_filt, n=n_samples)
        r_l /= max(np.std(r_l), 1e-6)
        r_r /= max(np.std(r_r), 1e-6)
        w_l += r_l * 0.040 * rain_fade
        w_r += r_r * 0.040 * rain_fade

    out_l = music_l + w_l
    out_r = music_r + w_r

    fi, fo = int(0.8 * SR), int(1.6 * SR)
    out_l[:fi] *= np.linspace(0.0, 1.0, fi)
    out_r[:fi] *= np.linspace(0.0, 1.0, fi)
    out_l[-fo:] *= np.linspace(1.0, 0.0, fo)
    out_r[-fo:] *= np.linspace(1.0, 0.0, fo)

    out_l = np.tanh(out_l * 1.15) * 0.90
    out_r = np.tanh(out_r * 1.15) * 0.90
    interleaved = np.empty(n_samples * 2, dtype=np.int16)
    interleaved[0::2] = np.clip(out_l * 32767.0, -32767, 32767).astype(np.int16)
    interleaved[1::2] = np.clip(out_r * 32767.0, -32767, 32767).astype(np.int16)

    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(interleaved.tobytes())


# ---------------------------------------------------------------------------
# Heroism Micro-Cinema Visual Primitives
# ---------------------------------------------------------------------------
def draw_rushing_current(od, t, strength, rgb=(115, 228, 255), vertical=True):
    if strength <= 0.02:
        return
    count = 20
    for i in range(count):
        if vertical:
            # Downward cascading river current (Koi swimming upstream against it!)
            speed = 115.0 + (i % 4) * 32.0
            cx = 22.0 + ((i * 39.7) % (WORLD_W - 44.0)) + math.sin(t * 2.2 + i) * 6.0
            cy = WATER_Y + ((t * speed + i * 73.0) % (WORLD_H - WATER_Y - 50.0))
            ln = 24.0 + (i % 3) * 14.0
            a = int(min(175, (75 + (i % 3) * 32) * strength))
            od.line((px(cx), px(cy), px(cx - 3.5), px(cy + ln)), fill=(*rgb, a), width=3)
        else:
            # Diagonal storm surge sweeping right-to-left across upper reef!
            speed = 155.0 + (i % 4) * 35.0
            cx = WORLD_W + 24.0 - ((t * speed + i * 61.0) % (WORLD_W + 70.0))
            cy = WATER_Y + 18.0 + ((i * 29.3) % 210.0) + math.sin(t * 3.0 + i) * 5.0
            ln = 32.0 + (i % 3) * 18.0
            a = int(min(185, (85 + (i % 3) * 34) * strength))
            od.line((px(cx), px(cy), px(cx + ln), px(cy - ln * 0.24)), fill=(*rgb, a), width=3)


def draw_dawn_beams(od, t, progress, rgb=(255, 224, 146)):
    if progress <= 0.02:
        return
    beams = [(48, 60, 0.0), (130, 82, 1.3), (225, 68, 2.5)]
    for bx_u, bw_u, ph in beams:
        sway = math.sin(t * 0.45 + ph) * 12.0
        x0, x1 = px(bx_u + sway), px(bx_u + bw_u + sway)
        y_top, y_bot = px(WATER_Y + 2), px(WORLD_H - 70)
        slant = px(56)
        a = int(34 * progress)
        if a > 1:
            od.polygon([(x0, y_top), (x1, y_top), (x1 + slant, y_bot), (x0 + slant * 0.65, y_bot)], fill=(*rgb, a))


def draw_lantern_cone(od, lx_u, ly_u, tx_u, ty_u, t, strength):
    if strength <= 0.02:
        return
    lx, ly = px(lx_u), px(ly_u)
    tx, ty = px(tx_u), px(ty_u)
    pulse = 0.88 + 0.12 * math.sin(t * 3.8)
    # Soft volumetric glow stream reaching from the Angler's lantern toward the lost hatchling
    for step in range(1, 5):
        frac = step / 5.0
        gx = lx + (tx - lx) * frac
        gy = ly + (ty - ly) * frac
        gr = (75.0 + frac * 110.0) * strength * pulse
        vol2.draw_glow_orb(od, gx, gy, gr, (128, 252, 232), alpha=(0.34 - frac * 0.14) * strength)
    # Radiant golden-turquoise lantern core right at the lure orb
    vol2.draw_glow_orb(od, lx, ly, 175 * strength * pulse, (112, 255, 232), alpha=0.68 * strength)
    vol2.draw_glow_orb(od, lx, ly, 78 * strength * pulse, (255, 242, 188), alpha=0.86 * strength)


def draw_guardian_shield_arc(od, x_u, y_u, r_u, t, alpha):
    if alpha <= 0.02:
        return
    cx, cy, r = px(x_u), px(y_u), px(r_u)
    pulse = 0.85 + 0.15 * math.sin(t * 4.5)
    vol2.draw_glow_orb(od, cx, cy, r * 1.15, (82, 235, 188), alpha=0.28 * alpha * pulse)
    # Crisp luminous protective dome arc deflecting the storm above the hatchlings
    for dr, w, col, am in [(0, 6, (130, 255, 214), 0.85), (14, 3, (255, 232, 164), 0.55)]:
        rr = r + dr
        od.arc((cx - rr, cy - rr, cx + rr, cy + rr), start=198, end=342, fill=(*col, int(255 * alpha * am * pulse)), width=w)


def draw_manta_ray(draw, od, x_u, y_u, facing, phase, glow_strength=1.0):
    col = hex_rgb(0x4CE2FF)
    acc = hex_rgb(0xE8FFFF)
    gold = (255, 226, 152)
    d = float(facing)
    flap = math.sin(phase) * 9.5
    tail_sway = math.sin(phase - 1.5) * 5.0

    # Majestic glowing wingtip starlight ribbons!
    for i in range(7):
        frac = i / 6.0
        rx = px(x_u - d * (12.0 + i * 16.0))
        ry_top = px(y_u - 17.0 + flap * 0.7 + math.sin(phase - i * 0.6) * 4.0)
        ry_bot = px(y_u + 17.0 - flap * 0.4 + math.cos(phase - i * 0.6) * 4.0)
        a = (0.55 - frac * 0.45) * glow_strength
        vol2.draw_glow_orb(od, rx, ry_top, 18.0 - i * 1.8, (112, 236, 255), alpha=a)
        vol2.draw_glow_orb(od, rx, ry_bot, 16.0 - i * 1.6, gold, alpha=a * 0.85)

    vol2.draw_glow_orb(od, px(x_u), px(y_u), 130.0 * glow_strength, (76, 226, 255), alpha=0.24 * glow_strength)

    segs = [
        ((26, 0), (5, -20 + flap), 8.2, col),
        ((5, -20 + flap), (-15, -3), 8.2, col),
        ((26, 0), (5, 20 - flap * 0.5), 8.2, col),
        ((5, 20 - flap * 0.5), (-15, 3), 8.2, col),
        ((14, 0), (-12, 0), 4.6, acc),
        ((-15, 0), (-32, tail_sway * 0.5), 5.6, col),
        ((-32, tail_sway * 0.5), (-46, tail_sway), 4.2, acc),
    ]
    for (x0, y0), (x1, y1), w, c in segs:
        base.draw_round_line(draw, px(x_u + d * x0), px(y_u + y0), px(x_u + d * x1), px(y_u + y1), w, c)


def draw_lighthouse_doodle_card(img, alpha, title, body, signature, art_progress):
    if alpha <= 0.02:
        return img
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)

    od.rectangle((0, 0, W, H), fill=(0, 0, 0, int(132 * alpha)))
    card_w, card_h = 880, 860
    card_x0 = (W - card_w) // 2
    card_y0 = 475
    card_y1 = card_y0 + card_h

    a_bg, a_tx = int(244 * alpha), int(255 * alpha)
    parch = (238, 214, 166, a_tx)

    od.rounded_rectangle(
        (card_x0, card_y0, card_x0 + card_w, card_y1),
        radius=44,
        fill=(17, 19, 23, a_bg),
        outline=(52, 58, 70, a_tx),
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
    od.text((card_x0 + pad + 32, cy), "HEROIC SKETCH", font=base.F_TAG, fill=parch)
    cy += 52
    od.text((card_x0 + pad, cy), title, font=base.F_CARD_TITLE, fill=(244, 247, 252, a_tx))
    cy += 78

    # Animated Doodle Art Box: Minimalist Lighthouse + Twin Sweeping Golden Beams + North Star + Waves
    ax0, ay0, ax1, ay1 = card_x0 + pad, cy, card_x0 + card_w - pad, cy + 315
    od.rounded_rectangle((ax0, ay0, ax1, ay1), radius=28, fill=(10, 13, 18, a_bg), outline=(38, 46, 58, a_tx), width=2)
    acx, acy = (ax0 + ax1) * 0.5, (ay0 + ay1) * 0.5 + 22
    p = max(0.0, min(1.0, art_progress))
    ivory = (245, 238, 218, a_tx)
    gold = (250, 212, 128, a_tx)
    aqua = (122, 224, 240, a_tx)

    def draw_seg(q0, q1, frac, col, width=5):
        if frac <= 0.0:
            return
        f = min(1.0, frac)
        od.line((q0[0], q0[1], q0[0] + (q1[0] - q0[0]) * f, q0[1] + (q1[1] - q0[1]) * f), fill=col, width=width)

    # Lighthouse tower + lantern room + rock base
    segs = [
        ((acx - 84, acy + 62), (acx + 84, acy + 62), aqua),
        ((acx - 28, acy + 62), (acx - 16, acy - 52), ivory),
        ((acx + 28, acy + 62), (acx + 16, acy - 52), ivory),
        ((acx - 22, acy - 52), (acx + 22, acy - 52), gold),
        ((acx - 16, acy - 52), (acx - 16, acy - 78), ivory),
        ((acx + 16, acy - 52), (acx + 16, acy - 78), ivory),
        ((acx - 22, acy - 78), (acx, acy - 98), gold),
        ((acx + 22, acy - 78), (acx, acy - 98), gold),
        ((acx - 22, acy + 8), (acx + 22, acy + 8), gold),
    ]
    for i, (q0, q1, col) in enumerate(segs):
        draw_seg(q0, q1, (p - i * 0.055) / 0.12, col, width=5)

    # Radiant lighthouse beacon + twin sweeping golden beams
    if p > 0.48:
        bp = min(1.0, (p - 0.48) / 0.30)
        ly_lamp = acy - 65
        beam_a = int(58 * alpha * bp)
        od.polygon([(acx, ly_lamp), (acx - 290 * bp, ly_lamp - 42), (acx - 290 * bp, ly_lamp + 28)], fill=(255, 218, 128, beam_a))
        od.polygon([(acx, ly_lamp), (acx + 290 * bp, ly_lamp - 42), (acx + 290 * bp, ly_lamp + 28)], fill=(255, 218, 128, beam_a))
        rr = 11 * bp
        od.ellipse((acx - rr, ly_lamp - rr, acx + rr, ly_lamp + rr), fill=gold)

    # North Star Compass above + rolling waves below
    if p > 0.62:
        sp = min(1.0, (p - 0.62) / 0.30)
        for stx, sty, sr, sc in [(acx + 160, acy - 105, 16, gold), (acx - 168, acy - 96, 11, ivory)]:
            rr = sr * sp
            od.line((stx - rr, sty, stx + rr, sty), fill=sc, width=4)
            od.line((stx, sty - rr, stx, sty + rr), fill=sc, width=4)
        for i, rw in enumerate([165, 112]):
            ry = acy + 84 + i * 22
            od.line((acx - rw * sp, ry, acx + rw * sp, ry), fill=aqua if i == 0 else ivory, width=4)

    cy = ay1 + 32
    for ln in base.wrap_lines(od, body, base.F_CARD_BODY, card_w - pad * 2):
        od.text((card_x0 + pad, cy), ln, font=base.F_CARD_BODY, fill=(220, 226, 236, a_tx))
        cy += 50

    div_y = card_y1 - 112
    od.line((card_x0 + pad, div_y, card_x0 + card_w - pad, div_y), fill=(42, 48, 62, a_tx), width=2)
    sig_w = od.textbbox((0, 0), signature, font=base.F_CARD_SIG)[2]
    od.text((card_x0 + card_w - pad - sig_w, div_y + 24), signature, font=base.F_CARD_SIG, fill=parch)

    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")


def encode_vol3_reel(filename, dur_sec, mood_key, climax_time, chime_times, frame_fn, preview_time_sec, seed, storm_rain=False):
    mp4_path = OUT_DIR / filename
    wav_path = OUT_DIR / (Path(filename).stem + ".wav")
    print(f"Rendering {filename} ({dur_sec:.0f}s)...", flush=True)

    synthesize_heroic_audio(wav_path, dur_sec, mood_key, climax_time=climax_time, chime_times=chime_times, storm_rain=storm_rain, seed=seed)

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
# Build Volume III — 5 Heroism Storyboard Reels (11-15)
# ---------------------------------------------------------------------------
def build_vol3_reels():
    only = set(sys.argv[2:])

    # REEL 11 (22s): Koi Against the Current — Courage Against Impossible Odds
    def reel11_frame(t, dur):
        b = base.BIOMES["koi"]
        img = base.get_base_backdrop("koi")
        d = ImageDraw.Draw(img)
        base.draw_water_surface(d, "koi", t)
        base.draw_ambient_particles(d, t, "koi")
        base.draw_seaweeds(d, "koi", t)

        # Act I (0..6): Hold near bottom; Act II (6..13.5): Swim bravely upward; Act III (13.5..22): Golden victory glide!
        if t < 6.0:
            kx = WORLD_W * 0.50 + math.sin(t * 0.9) * 38.0
            ky = 425.0 + math.sin(t * 1.4) * 10.0
            kvx = math.cos(t * 0.9) * 34.0
            pitch = -0.06
            swim_spd = 5.0
            gold_glow = 0.15
        elif t < 13.5:
            u = (t - 6.0) / 7.5
            ease = u * u * (3.0 - 2.0 * u)
            kx = WORLD_W * 0.50 + math.sin(t * 1.45) * 44.0 * (1.0 - 0.35 * u)
            ky = 425.0 - ease * 275.0
            kvx = math.cos(t * 1.45) * 36.0
            pitch = -0.34  # Climbing steeply upward into the cascade!
            swim_spd = 7.4
            gold_glow = 0.25 + 0.75 * ease
        else:
            u = (t - 13.5) / 8.5
            kx = WORLD_W * 0.50 + math.sin((t - 13.5) * 0.65) * 92.0
            ky = 150.0 + math.sin((t - 13.5) * 1.2) * 28.0
            kvx = math.cos((t - 13.5) * 0.65) * 60.0
            pitch = math.cos((t - 13.5) * 1.2) * 0.12
            swim_spd = 5.2
            gold_glow = 1.0

        f_scale = math.tanh(kvx / 14.0)
        t_bend = (1.0 - abs(f_scale)) * (6.5 if kvx >= 0 else -6.5)
        # Transition Koi colors into blazing liquid gold after breakthrough!
        koi_spec = b["fish1"] if t < 13.5 else ("koi", hex_rgb(0xFFD95A), hex_rgb(0xFF942E), hex_rgb(0xFFFDF0), 72.0, 23.0, 4)
        base.draw_bone_fish(d, kx, ky, f_scale, pitch, t * swim_spd, t_bend, koi_spec)

        # Companion lower Koi watching calmly from below
        f2 = base.smooth_fish_state(t, WORLD_W * 0.52, 74.0, 455.0, 26.0, 0.28, 2.8)
        base.draw_bone_fish(d, *f2, b["fish2"])

        def draw_cinematic(od):
            vol2.draw_sky_moon_and_stars(od, 248.0, 31.0, 12.0, t, moon_rgb=(255, 242, 206), sky_bg=b["bg_top"])
            current_str = 1.0 if t < 13.5 else max(0.0, 1.0 - (t - 13.5) / 2.2)
            draw_rushing_current(od, t, current_str, rgb=(115, 238, 224), vertical=True)
            dawn_p = max(0.0, min(1.0, (t - 13.3) / 2.4))
            draw_dawn_beams(od, t, dawn_p, rgb=(255, 218, 128))
            # Heroic golden aura around climbing Koi
            vol2.draw_glow_orb(od, px(kx), px(ky), 115.0 * gold_glow, (255, 210, 110), alpha=0.55 * gold_glow)
            # Triumphant golden burst ring at breakthrough (t=13.5s)
            if 13.4 <= t <= 16.2:
                bp = (t - 13.4) / 2.8
                br = px(14.0 + bp * 95.0)
                ba = int(220 * (1.0 - bp))
                od.ellipse((px(kx) - br, px(ky) - br * 0.55, px(kx) + br, px(ky) + br * 0.55), outline=(255, 228, 140, ba), width=5)
            if dawn_p > 0.05:
                vol2.draw_magic_fireflies(od, t, rgb=(255, 222, 126), count=16, allow_sky=True, seed=11)

        img = vol2.composite_rgba(img, draw_cinematic)

        hook_txt, hook_a, sub_txt, sub_a = None, 0.0, None, 0.0
        if t < 6.0:
            hook_txt = "Everyone else drifted back with the current."
            hook_a = base.smooth_window(t, 0.3, 1.1, 5.0, 6.0)
        elif t < 13.0:
            hook_txt = "Even when the water pushed twice as hard..."
            hook_a = base.smooth_window(t, 6.3, 7.2, 12.0, 13.0)
        elif t < 19.2:
            hook_txt = "Heroes aren't born without fear."
            hook_a = base.smooth_window(t, 13.6, 14.5, 18.2, 19.2)
            sub_txt = "They swim upward anyway."
            sub_a = base.smooth_window(t, 14.6, 15.4, 18.2, 19.2)

        cta_a = base.smooth_window(t, 18.4, 19.2, 21.3, 22.0)
        return vol2.draw_vol2_hook_and_cta(img, hook_txt, hook_a, sub_txt, sub_a, "Keep swimming upstream  •  Digital Aquarium", cta_a)

    if not only or "11" in only:
        encode_vol3_reel("reel_11_koi_against_the_current.mp4", 22.0, "upstream", 13.5, [13.5], reel11_frame, preview_time_sec=14.6, seed=1111)

    # REEL 12 (22s): Lantern in the Abyss — Being the Light for Someone Lost
    def reel12_frame(t, dur):
        b = base.BIOMES["abyssal"]
        img = base.get_base_backdrop("abyssal")
        d = ImageDraw.Draw(img)
        base.draw_water_surface(d, "abyssal", t)
        base.draw_ambient_particles(d, t, "abyssal")
        base.draw_seaweeds(d, "abyssal", t)

        # Tiny lost hatchling in the deep -> rescued & ascending with the Lantern Angler!
        if t < 11.5:
            bx = 96.0 + math.sin(t * 2.2) * 14.0
            by = 420.0 + math.sin(t * 1.6) * 9.0
            b_scale = math.tanh(math.cos(t * 2.2) * 2.0)
            b_pitch = 0.0
        else:
            u = (t - 11.5) / 10.5
            bx = 96.0 + u * 115.0 + math.sin(t * 1.2) * 16.0
            by = 420.0 - u * 235.0
            b_scale = 0.92
            b_pitch = -0.26

        # Heroic Lantern Angler descends to meet the baby (t=4..11.5), then leads upward together!
        if t < 11.5:
            u = min(1.0, max(0.0, (t - 1.5) / 9.0))
            ease = u * u * (3.0 - 2.0 * u)
            ax = 275.0 - ease * 110.0
            ay = 225.0 + ease * 168.0
            a_scale = -0.95 if u < 0.92 else math.tanh(((t - 10.7) * 2.5))
            a_pitch = 0.24 * (1.0 - ease)
        else:
            u = (t - 11.5) / 10.5
            ax = 165.0 + u * 105.0 + math.sin(t * 0.9) * 12.0
            ay = 393.0 - u * 240.0
            a_scale = 0.95
            a_pitch = -0.26

        baby_spec = ("sleek", hex_rgb(0xFFDF85), hex_rgb(0xFFAA44), hex_rgb(0xFFFFFF), 30.0, 12.0, 2)
        base.draw_bone_fish(d, bx, by, b_scale, b_pitch, t * 6.5, 0.0, baby_spec)
        base.draw_bone_fish(d, ax, ay, a_scale, a_pitch, t * 4.4, (1.0 - abs(a_scale)) * 5.0, b["fish1"])

        # Exact foreshortened lure orb world coordinates matching draw_bone_fish()
        eff_d = a_scale if abs(a_scale) >= 0.14 else (0.14 if a_scale >= 0 else -0.14)
        lure_x = ax + eff_d * 39.0
        lure_y = ay - 4.0

        def draw_cinematic(od):
            vol2.draw_sky_moon_and_stars(od, 160.0, 30.0, 12.0, t, moon_rgb=(210, 240, 255), sky_bg=b["bg_top"])
            beam_str = min(1.0, max(0.35, (t - 1.5) / 4.5))
            draw_lantern_cone(od, lure_x, lure_y, bx, by, t, beam_str)
            # Warm comforting glow blooms around the tiny fish as the lantern reaches it
            rescue_p = max(0.0, min(1.0, (t - 7.5) / 4.0))
            if rescue_p > 0.02:
                vol2.draw_glow_orb(od, px(bx), px(by), 86.0 * rescue_p, (255, 224, 130), alpha=0.58 * rescue_p)
                draw_dawn_beams(od, t, rescue_p * 0.72, rgb=(142, 242, 255))
                vol2.draw_magic_fireflies(od, t, rgb=(135, 255, 238), count=16, allow_sky=True, seed=12)

        img = vol2.composite_rgba(img, draw_cinematic)

        hook_txt, hook_a, sub_txt, sub_a = None, 0.0, None, 0.0
        if t < 6.0:
            hook_txt = "In the deepest trench, no sunlight ever reaches."
            hook_a = base.smooth_window(t, 0.3, 1.1, 5.0, 6.0)
        elif t < 12.6:
            hook_txt = "So one quiet soul became the light instead."
            hook_a = base.smooth_window(t, 6.3, 7.2, 11.6, 12.6)
        elif t < 19.2:
            hook_txt = "True heroism is lighting the dark"
            hook_a = base.smooth_window(t, 13.0, 13.9, 18.2, 19.2)
            sub_txt = "for someone smaller than you."
            sub_a = base.smooth_window(t, 14.0, 14.8, 18.2, 19.2)

        cta_a = base.smooth_window(t, 18.4, 19.2, 21.3, 22.0)
        return vol2.draw_vol2_hook_and_cta(img, hook_txt, hook_a, sub_txt, sub_a, "Be someone's lantern tonight  •  Digital Aquarium", cta_a)

    if not only or "12" in only:
        encode_vol3_reel("reel_12_lantern_in_the_abyss.mp4", 22.0, "lantern_hero", 11.5, [11.5], reel12_frame, preview_time_sec=9.2, seed=1212)

    # REEL 13 (22s): Shield of the Reef — The Quiet Guardian Sea Turtle
    def reel13_frame(t, dur):
        b = base.BIOMES["coral"]
        img = base.get_base_backdrop("coral")
        d = ImageDraw.Draw(img)
        base.draw_water_surface(d, "coral", t)
        base.draw_ambient_particles(d, t, "coral")
        base.draw_seaweeds(d, "coral", t)

        # Two little coral fish shelter near the reef during storm, then rise safely with the Sea Turtle!
        rise_u = max(0.0, min(1.0, (t - 13.8) / 7.5))
        f1 = base.smooth_fish_state(t, WORLD_W * 0.48, 36.0 + rise_u * 45.0, 395.0 - rise_u * 95.0, 22.0, 0.44, 0.5)
        f2 = base.smooth_fish_state(t, WORLD_W * 0.54, 34.0 + rise_u * 42.0, 425.0 - rise_u * 85.0, 20.0, 0.40, 3.3)
        tiny1 = ("clown", hex_rgb(0xFF7B24), hex_rgb(0xFFFFFF), hex_rgb(0xFFF4E6), 34.0, 17.0, 3)
        tiny2 = ("clown", hex_rgb(0x389BFF), hex_rgb(0xFFE642), hex_rgb(0xE6F4FF), 36.0, 17.0, 3)
        base.draw_bone_fish(d, *f1, tiny1)
        base.draw_bone_fish(d, *f2, tiny2)

        # Guardian Sea Turtle sweeps in at t=5.0s, hovers bravely above the little fish during storm, then glides into calm sunlight
        if t >= 4.2:
            if t < 9.2:
                u = (t - 4.2) / 5.0
                ease = 1.0 - (1.0 - u) ** 2
                tx = -30.0 + ease * (WORLD_W * 0.50 + 30.0)
                ty = 265.0 + math.sin(t * 1.4) * 8.0
            elif t < 14.0:
                tx = WORLD_W * 0.50 + math.sin((t - 9.2) * 1.2) * 14.0
                ty = 265.0 + math.sin(t * 1.8) * 6.0
            else:
                u = (t - 14.0) / 8.0
                tx = WORLD_W * 0.50 + u * 115.0
                ty = 265.0 - u * 75.0 + math.sin(t * 1.5) * 8.0
            base.draw_sea_turtle(d, tx, ty, 1, t * 2.5)
        else:
            tx, ty = -50.0, 265.0

        def draw_cinematic(od):
            storm_str = base.smooth_window(t, 2.5, 5.2, 12.2, 14.5)
            draw_rushing_current(od, t, storm_str, rgb=(125, 198, 245), vertical=False)
            shield_a = base.smooth_window(t, 6.4, 7.6, 12.6, 14.4)
            draw_guardian_shield_arc(od, tx, ty + 18.0, 62.0, t, shield_a)
            dawn_p = max(0.0, min(1.0, (t - 13.8) / 2.8))
            draw_dawn_beams(od, t, dawn_p, rgb=(255, 230, 152))
            if dawn_p > 0.05:
                vol2.draw_magic_fireflies(od, t, rgb=(122, 255, 214), count=14, allow_sky=True, seed=13)

        img = vol2.composite_rgba(img, draw_cinematic)

        hook_txt, hook_a, sub_txt, sub_a = None, 0.0, None, 0.0
        if t < 5.6:
            hook_txt = "A storm surge rolled into the quiet reef."
            hook_a = base.smooth_window(t, 0.3, 1.1, 4.6, 5.6)
        elif t < 13.0:
            hook_txt = "Without a sound, a guardian stepped between them and the storm."
            hook_a = base.smooth_window(t, 6.0, 7.0, 12.0, 13.0)
        elif t < 19.2:
            hook_txt = "Real strength isn't loud."
            hook_a = base.smooth_window(t, 13.6, 14.5, 18.2, 19.2)
            sub_txt = "It protects what cannot protect itself."
            sub_a = base.smooth_window(t, 14.6, 15.4, 18.2, 19.2)

        cta_a = base.smooth_window(t, 18.4, 19.2, 21.3, 22.0)
        return vol2.draw_vol2_hook_and_cta(img, hook_txt, hook_a, sub_txt, sub_a, "Honor the quiet protectors  •  Digital Aquarium", cta_a)

    if not only or "13" in only:
        encode_vol3_reel("reel_13_shield_of_the_reef.mp4", 22.0, "guardian", 13.5, [7.2, 13.8], reel13_frame, preview_time_sec=10.5, seed=1313, storm_rain=True)

    # REEL 14 (22s): Bottle of the Unbroken — Animated Lighthouse Heroic Sketch
    def reel14_frame(t, dur):
        b = base.BIOMES["iwagumi"]
        img = base.get_base_backdrop("iwagumi")
        d = ImageDraw.Draw(img)
        base.draw_water_surface(d, "iwagumi", t)
        base.draw_ambient_particles(d, t, "iwagumi")
        base.draw_seaweeds(d, "iwagumi", t)

        if t < 5.5:
            bx = 42.0 + t * 22.0
            by = surface_wave_y(bx, t) + 1.8 + math.sin(t * 2.0) * 1.2
            base.draw_floating_bottle(d, bx, by, math.sin(t * 1.6) * 0.14 - 0.08, 1, t * 2.2, b["surf_line"])

        f1 = base.smooth_fish_state(t, WORLD_W * 0.50, 92.0, 290.0, 52.0, 0.36, 0.3)
        f2 = base.smooth_fish_state(t, WORLD_W * 0.50, 86.0, 385.0, 44.0, 0.32, 3.2)
        base.draw_bone_fish(d, *f1, b["fish1"])
        base.draw_bone_fish(d, *f2, b["fish2"])

        def draw_cinematic(od):
            vol2.draw_sky_moon_and_stars(od, 245.0, 31.0, 12.0, t, moon_rgb=(255, 240, 200), sky_bg=b["bg_top"])
            dawn_p = 0.45 + 0.55 * max(0.0, min(1.0, (t - 15.0) / 4.0))
            draw_dawn_beams(od, t, dawn_p, rgb=(255, 222, 142))
            vol2.draw_magic_fireflies(od, t, rgb=(255, 218, 134), count=14, allow_sky=True, seed=14)

        img = vol2.composite_rgba(img, draw_cinematic)

        hook_a = base.smooth_window(t, 0.3, 1.1, 4.7, 5.5)
        card_a = base.smooth_window(t, 5.6, 6.5, 16.8, 17.8)
        art_p = max(0.0, min(1.0, (t - 6.1) / 5.5))
        cta_a = base.smooth_window(t, 17.8, 18.6, 21.3, 22.0)
        img = draw_lighthouse_doodle_card(
            img, card_a,
            "The Lighthouse & The Compass",
            "The bravest battles leave no medals — only the quiet courage to wake up, hold your compass steady, and shine anyway.",
            "— To the unbroken",
            art_progress=art_p,
        )
        return vol2.draw_vol2_hook_and_cta(
            img,
            hook_text="A letter washed ashore for anyone fighting a silent battle...",
            hook_alpha=hook_a,
            cta_text="Send this to someone who never gave up  •  Digital Aquarium",
            cta_alpha=cta_a,
        )

    if not only or "14" in only:
        encode_vol3_reel("reel_14_bottle_of_the_unbroken.mp4", 22.0, "unbroken", 12.0, [5.6], reel14_frame, preview_time_sec=12.6, seed=1414)

    # REEL 15 (24s): Wings Over the Storm — Majestic Manta Ray Guiding the Lost School Home
    def reel15_frame(t, dur):
        b = base.BIOMES["amazon"]
        img = base.get_base_backdrop("amazon")
        d = ImageDraw.Draw(img)
        base.draw_water_surface(d, "amazon", t)
        base.draw_ambient_particles(d, t, "amazon")
        base.draw_seaweeds(d, "amazon", t)

        # Manta Ray sweeps heroically from left -> center -> soaring into dawn!
        if t < 6.0:
            mx, my = -65.0, 265.0
        else:
            u = (t - 6.0) / 18.0
            mx = -48.0 + u * (WORLD_W + 105.0)
            my = 275.0 - max(0.0, (u - 0.35)) * 125.0 + math.sin(t * 1.1) * 14.0

        # Three little minnows: scattered & uneasy in Act I, then uniting gracefully in formation behind the Manta's wake!
        minnow_spec = ("sleek", hex_rgb(0x8CFFE2), hex_rgb(0x4CE2FF), hex_rgb(0xFFFFFF), 28.0, 11.0, 2)
        join_u = max(0.0, min(1.0, (t - 8.2) / 4.2))
        join_ease = join_u * join_u * (3.0 - 2.0 * join_u)
        offsets = [(-44.0, -24.0), (-62.0, 14.0), (-82.0, -6.0)]
        for mi, (ox, oy) in enumerate(offsets):
            # Scattered restless drift before Manta arrives
            sx = 75.0 + mi * 78.0 + math.sin(t * (1.7 + mi * 0.3) + mi) * 26.0
            sy = 375.0 + (mi - 1) * 32.0 + math.cos(t * 1.5 + mi) * 14.0
            # Reunited heroic formation gliding in Manta's luminous wake!
            fx = mx + ox
            fy = my + oy + math.sin(t * 2.2 + mi) * 6.0
            cur_x = sx + (fx - sx) * join_ease
            cur_y = sy + (fy - sy) * join_ease
            f_sc = math.tanh(((fx - sx) * 0.08 + 18.0) / 14.0) if join_u > 0.1 else math.tanh(math.cos(t * 1.7 + mi) * 2.0)
            base.draw_bone_fish(d, cur_x, cur_y, f_sc, -0.14 * join_ease, t * 6.5 + mi, 0.0, minnow_spec)

        def draw_cinematic(od):
            rain_fade = max(0.0, min(1.0, (14.5 - t) / 3.2))
            if rain_fade > 0.02:
                vol2.draw_midnight_rain(od, t, rain_rgb=(205, 224, 240), ripple_rgb=(255, 206, 134))
            dawn_p = max(0.0, min(1.0, (t - 13.5) / 3.5))
            if dawn_p > 0.02:
                vol2.draw_sky_moon_and_stars(od, 248.0, 31.0, 12.0, t, moon_rgb=(255, 240, 202), sky_bg=b["bg_top"])
                draw_dawn_beams(od, t, dawn_p, rgb=(255, 222, 140))
                vol2.draw_magic_fireflies(od, t, rgb=(255, 226, 140), count=16, allow_sky=True, seed=15)
            if t >= 6.0:
                draw_manta_ray(d, od, mx, my, 1, t * 2.5, glow_strength=0.65 + 0.35 * dawn_p)

        img = vol2.composite_rgba(img, draw_cinematic)

        hook_txt, hook_a, sub_txt, sub_a = None, 0.0, None, 0.0
        if t < 6.2:
            hook_txt = "When the night feels too dark to find your way home..."
            hook_a = base.smooth_window(t, 0.3, 1.2, 5.1, 6.2)
        elif t < 13.5:
            hook_txt = "Rise anyway."
            hook_a = base.smooth_window(t, 6.6, 7.5, 12.4, 13.5)
            sub_txt = "Someone behind you is following your wake."
            sub_a = base.smooth_window(t, 7.6, 8.5, 12.4, 13.5)
        elif t < 20.5:
            hook_txt = "Be the courage that guides others safely through the storm."
            hook_a = base.smooth_window(t, 14.0, 14.9, 19.4, 20.5)
            sub_txt = "Heroic Rhodes  •  Deep Sea Tide"
            sub_a = base.smooth_window(t, 15.1, 16.0, 19.4, 20.5)

        cta_a = base.smooth_window(t, 19.6, 20.5, 23.2, 24.0)
        return vol2.draw_vol2_hook_and_cta(img, hook_txt, hook_a, sub_txt, sub_a, "Rise & lead with heart  •  Digital Aquarium", cta_a)

    if not only or "15" in only:
        encode_vol3_reel("reel_15_wings_over_the_storm.mp4", 24.0, "wings", 14.0, [8.5, 14.0], reel15_frame, preview_time_sec=15.6, seed=1515, storm_rain=True)


if __name__ == "__main__":
    build_vol3_reels()
    print("ALL VOLUME III HEROISM REELS GENERATED SUCCESSFULLY!")
