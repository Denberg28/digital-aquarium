#!/usr/bin/env python3
"""
Generate the 20-Episode Vertical Mini-Series: "Finding You"
Output: reels/finding_you/episode_01.mp4 .. episode_20.mp4
Format: 1080x1920 (9:16), 30 FPS, H.264 (yuv420p) + 44.1 kHz stereo AAC

Story Arc:
  Act I   (Ep 01-05): Kai searches for purpose in the wide quiet ocean
  Act II  (Ep 06-10): Meets Sora (his better half) & discovers shared joy
  Act III (Ep 11-15): Builds connections & weathers the storm with friends
  Act IV  (Ep 16-20): Realizes being alive is sharing the present -> Newborn Finale

Musicality Engine:
  Expressive Felt-Rhodes + Singing Legato Cello + Harp Arpeggios + Lullaby Celesta
  woven around a recurring 4-note "Finding You" leitmotif that evolves emotionally
  from fragile solo A-minor (Ep 01) into a radiant full-harmony C-major lullaby (Ep 20).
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
floor_y = base.floor_y

OUT_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else SERIES_DIR
OUT_DIR.mkdir(parents=True, exist_ok=True)
PREVIEW_DIR = OUT_DIR / "previews"
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

# Consistent cast across all 20 episodes!
KAI_SPEC = ("sleek", hex_rgb(0x3CF5FF), hex_rgb(0x1FA0E8), hex_rgb(0xE8FFFF), 58.0, 21.0, 3)
SORA_SPEC = ("sleek", hex_rgb(0xFF7B54), hex_rgb(0xFFB84D), hex_rgb(0xFFF3E6), 54.0, 20.0, 3)
LUMI_SPEC = ("sleek", hex_rgb(0xFFE58F), hex_rgb(0x7CFFF0), hex_rgb(0xFFFFFF), 30.0, 12.5, 2)
ELDER_KOI_SPEC = ("koi", hex_rgb(0xFFFFFF), hex_rgb(0xFF5A42), hex_rgb(0xFFE0B2), 70.0, 23.0, 4)
MINNOW_SPEC = ("sleek", hex_rgb(0x88FFE0), hex_rgb(0x4CE2FF), hex_rgb(0xFFFFFF), 26.0, 10.5, 2)

F_EP_BADGE = base.load_font(base.SANS_BOLD, 26)


# ---------------------------------------------------------------------------
# Expressive Heart-Touching Series Score Engine ("Finding You" Leitmotif)
# ---------------------------------------------------------------------------
# Each musical palette defines:
#   beat_sec, bars[(root, fifth, melody_pool[6])], leitmotif_hz[4], cello_notes[4], style flags
SCORE_MOODS = {
    "solitude": (
        1.04,
        [
            (110.00, 164.81, [220.00, 246.94, 261.63, 329.63, 392.00, 440.00]),  # Am9
            (174.61, 220.00, [261.63, 293.66, 329.63, 349.23, 440.00, 523.25]),  # Fmaj9
            (146.83, 220.00, [261.63, 293.66, 329.63, 349.23, 440.00, 523.25]),  # Dm9
            (164.81, 123.47, [246.94, 293.66, 329.63, 392.00, 440.00, 493.88]),  # Em7
        ],
        [329.63, 392.00, 440.00, 392.00],  # Fragile minor leitmotif (E-G-A-G)
        [110.00, 87.31, 146.83, 123.47],
    ),
    "wonder": (
        0.98,
        [
            (146.83, 220.00, [261.63, 293.66, 329.63, 392.00, 440.00, 523.25]),  # Dm9
            (196.00, 146.83, [246.94, 293.66, 329.63, 392.00, 440.00, 587.33]),  # G6/9
            (130.81, 196.00, [261.63, 293.66, 329.63, 392.00, 493.88, 523.25]),  # Cmaj9
            (110.00, 164.81, [246.94, 261.63, 329.63, 392.00, 440.00, 523.25]),  # Am9
        ],
        [329.63, 392.00, 493.88, 523.25],  # Rising curious leitmotif (E-G-B-C)
        [146.83, 98.00, 130.81, 110.00],
    ),
    "first_spark": (
        0.92,
        [
            (174.61, 261.63, [261.63, 329.63, 349.23, 392.00, 440.00, 523.25]),  # Fmaj9
            (196.00, 293.66, [293.66, 329.63, 392.00, 440.00, 493.88, 587.33]),  # G6
            (164.81, 246.94, [246.94, 293.66, 329.63, 392.00, 493.88, 587.33]),  # Em9
            (130.81, 196.00, [261.63, 293.66, 329.63, 392.00, 493.88, 523.25]),  # Cmaj9
        ],
        [392.00, 440.00, 523.25, 659.25],  # Radiant major spark (G-A-C-E)
        [174.61, 196.00, 164.81, 130.81],
    ),
    "romance": (
        0.96,
        [
            (174.61, 220.00, [261.63, 329.63, 349.23, 392.00, 440.00, 523.25]),  # Fmaj9
            (146.83, 220.00, [261.63, 293.66, 349.23, 392.00, 440.00, 523.25]),  # Dm9
            (116.54, 174.61, [220.00, 261.63, 293.66, 349.23, 440.00, 523.25]),  # Bbmaj7
            (130.81, 196.00, [261.63, 293.66, 329.63, 392.00, 440.00, 523.25]),  # Cmaj9
        ],
        [440.00, 523.25, 587.33, 523.25],  # Tender glowing lantern theme (A-C-D-C)
        [174.61, 146.83, 116.54, 130.81],
    ),
    "warm_bonds": (
        0.94,
        [
            (196.00, 146.83, [246.94, 293.66, 329.63, 392.00, 440.00, 587.33]),  # Gmaj9
            (164.81, 123.47, [246.94, 293.66, 329.63, 392.00, 493.88, 587.33]),  # Em11
            (130.81, 196.00, [261.63, 293.66, 329.63, 392.00, 493.88, 523.25]),  # Cmaj9
            (146.83, 220.00, [293.66, 329.63, 369.99, 440.00, 493.88, 587.33]),  # Dmaj9
        ],
        [392.00, 440.00, 493.88, 587.33],  # Warm fellowship theme (G-A-B-D)
        [196.00, 164.81, 130.81, 146.83],
    ),
    "storm_heart": (
        0.92,
        [
            (130.81, 196.00, [233.08, 261.63, 293.66, 311.13, 392.00, 466.16]),  # Cm9
            (103.83, 155.56, [233.08, 261.63, 311.13, 349.23, 392.00, 466.16]),  # Abmaj7
            (155.56, 233.08, [293.66, 311.13, 349.23, 392.00, 466.16, 587.33]),  # Ebmaj9
            (116.54, 174.61, [233.08, 261.63, 293.66, 349.23, 466.16, 587.33]),  # Bb6/9
        ],
        [392.00, 466.16, 523.25, 466.16],  # Devotion through storm (G-Bb-C-Bb)
        [130.81, 103.83, 155.56, 116.54],
    ),
    "present_peace": (
        1.00,
        [
            (146.83, 220.00, [277.18, 293.66, 329.63, 369.99, 440.00, 554.37]),  # Dmaj9
            (123.47, 185.00, [246.94, 293.66, 329.63, 369.99, 440.00, 493.88]),  # Bm11
            (196.00, 146.83, [246.94, 293.66, 329.63, 369.99, 493.88, 587.33]),  # Gmaj9
            (110.00, 164.81, [246.94, 277.18, 329.63, 369.99, 440.00, 554.37]),  # A11
        ],
        [369.99, 440.00, 493.88, 587.33],  # Serene gratitude theme (F#-A-B-D)
        [146.83, 123.47, 98.00, 110.00],
    ),
    "lullaby_finale": (
        0.96,
        [
            (130.81, 196.00, [261.63, 293.66, 329.63, 392.00, 493.88, 523.25]),  # Cmaj9
            (123.47, 196.00, [246.94, 293.66, 329.63, 392.00, 493.88, 587.33]),  # G/B
            (110.00, 164.81, [261.63, 293.66, 329.63, 392.00, 440.00, 523.25]),  # Am9
            (174.61, 261.63, [261.63, 329.63, 349.23, 392.00, 440.00, 523.25]),  # Fmaj9
        ],
        [392.00, 440.00, 523.25, 659.25],  # Full blooming "Finding You" lullaby (G-A-C-E)
        [130.81, 123.47, 110.00, 87.31],
    ),
}


def synthesize_series_score(
    wav_path: Path,
    dur_sec: float,
    mood_key: str,
    cello_amount: float = 0.75,
    celesta_amount: float = 0.65,
    duet: bool = True,
    rain: bool = False,
    bloom_times=None,
    seed: int = 2001,
):
    rng = np.random.default_rng(seed)
    n_samples = int(dur_sec * SR)
    dry_l = np.zeros(n_samples, dtype=np.float64)
    dry_r = np.zeros(n_samples, dtype=np.float64)
    cello_l = np.zeros(n_samples, dtype=np.float64)
    cello_r = np.zeros(n_samples, dtype=np.float64)

    beat, bars, leitmotif, cello_roots = SCORE_MOODS[mood_key]

    def add_felt_rhodes(t0, freq, vel, note_dur, pan=0.0):
        s0 = int(t0 * SR)
        if s0 >= n_samples:
            return
        length = min(int(note_dur * SR), n_samples - s0)
        if length <= 16:
            return
        t = np.arange(length, dtype=np.float64) / SR
        # Warm felt-hammer attack (45ms) + singing sustain
        atk = np.minimum(1.0, t / 0.045)
        atk_env = 0.5 - 0.5 * np.cos(atk * math.pi)
        ratio = t / note_dur
        dec_env = np.exp(-2.65 * ratio) * (1.0 - ratio * ratio)
        env = atk_env * dec_env * vel

        # Gentle nostalgic warmth (tiny organic pitch drift)
        w = 2.0 * math.pi * freq * (t + 0.00018 * np.sin(2.0 * math.pi * 0.42 * (t + t0)))
        sig = (
            np.sin(w)
            + np.sin(w * 2.0 + 0.45 * t) * (0.24 * np.exp(-1.5 * ratio))
            + np.sin(w * 3.0 - 0.20 * t) * (0.06 * np.exp(-2.8 * ratio))
        ) * env

        ang = (max(-0.85, min(0.85, pan)) + 1.0) * (math.pi * 0.25)
        dry_l[s0 : s0 + length] += sig * math.cos(ang)
        dry_r[s0 : s0 + length] += sig * math.sin(ang)

    def add_singing_cello(t0, freq, vel, note_dur):
        if vel <= 0.005:
            return
        s0 = int(t0 * SR)
        if s0 >= n_samples:
            return
        length = min(int(note_dur * SR), n_samples - s0)
        if length <= 32:
            return
        t = np.arange(length, dtype=np.float64) / SR
        u = np.clip(t / note_dur, 0.0, 1.0)
        # Expressive bowed cello swell + gentle 4.8 Hz emotional vibrato that enters after bow attack
        bow_env = (np.sin(u * math.pi) ** 1.15) * np.minimum(1.0, t / 0.35)
        vib = 0.0038 * np.minimum(1.0, t / 0.65) * np.sin(2.0 * math.pi * 4.8 * t)
        ph = 2.0 * math.pi * freq * (t + vib / (2.0 * math.pi * 4.8))
        # Rich mellow wood harmonics (fundamental + 2nd + soft 3rd)
        body_l = (np.sin(ph) * 0.68 + np.sin(ph * 2.001) * 0.26 + np.sin(ph * 3.0) * 0.08) * bow_env * vel
        body_r = (np.sin(ph * 0.9995) * 0.68 + np.sin(ph * 1.999) * 0.26 + np.sin(ph * 3.001) * 0.08) * bow_env * vel
        cello_l[s0 : s0 + length] += body_l
        cello_r[s0 : s0 + length] += body_r

    def add_lullaby_celesta(t0, freq, vel, note_dur, pan=0.0):
        if vel <= 0.003:
            return
        s0 = int(t0 * SR)
        if s0 >= n_samples:
            return
        length = min(int(note_dur * SR), n_samples - s0)
        if length <= 16:
            return
        t = np.arange(length, dtype=np.float64) / SR
        atk = np.minimum(1.0, t / 0.016)
        atk_env = 0.5 - 0.5 * np.cos(atk * math.pi)
        ratio = t / note_dur
        env = atk_env * np.exp(-3.9 * ratio) * (1.0 - ratio * ratio) * vel
        sig = (
            np.sin(2.0 * math.pi * freq * t)
            + 0.20 * np.sin(2.0 * math.pi * (freq * 2.0) * t) * np.exp(-2.6 * ratio)
        ) * env
        ang = (max(-0.85, min(0.85, pan)) + 1.0) * (math.pi * 0.25)
        dry_l[s0 : s0 + length] += sig * math.cos(ang)
        dry_r[s0 : s0 + length] += sig * math.sin(ang)

    # Expressive multi-bar musical phrasing (breathes & swells emotionally!)
    t_cur = 0.25
    bar_idx = 0
    while t_cur < dur_sec - 0.85:
        b_i = bar_idx % len(bars)
        root, fifth, mel = bars[b_i]
        # Musical phrasing arc: gentle rise through the middle of the episode, tender settle at end
        arc = 0.88 + 0.26 * math.sin(min(1.0, t_cur / max(1.0, dur_sec)) * math.pi)
        rubato = beat * (1.0 + 0.025 * math.sin(bar_idx * 1.3))

        # Left hand: rolled warm harp-like Rhodes chord
        add_felt_rhodes(t_cur, root, 0.175 * arc, rubato * 4.6, pan=-0.18)
        add_felt_rhodes(t_cur + 0.11, fifth, 0.135 * arc, rubato * 4.2, pan=0.12)
        add_felt_rhodes(t_cur + 0.24, mel[0], 0.11 * arc, rubato * 3.8, pan=-0.06)

        # Singing legato warm cello counter-melody
        if cello_amount > 0.05:
            c_hz = cello_roots[b_i]
            add_singing_cello(t_cur + 0.05, c_hz, 0.125 * cello_amount * arc, rubato * 4.3)
            # Expressive upper-octave cello sigh on bars 1 & 3
            if duet and b_i in (1, 3):
                add_singing_cello(t_cur + rubato * 1.4, mel[2] * 0.5, 0.085 * cello_amount * arc, rubato * 2.9)

        # Recurring 4-note "Finding You" Leitmotif (bars 0 & 2) + tender duet answer (bars 1 & 3)
        if b_i in (0, 2):
            phrase_offsets = [0.65, 1.50, 2.30, 3.25]
            phrase_vels = [0.145, 0.165, 0.190, 0.155]
            for ni in range(4):
                nt = t_cur + rubato * phrase_offsets[ni]
                if nt < dur_sec - 0.7:
                    nf = leitmotif[ni] * (1.0 if b_i == 0 else (1.0 if ni < 3 else 1.0))
                    add_felt_rhodes(nt, nf, phrase_vels[ni] * arc, rubato * 2.8, pan=-0.15 + ni * 0.10)
                    if celesta_amount > 0.15 and ni in (2, 3):
                        add_lullaby_celesta(nt + 0.02, nf * 2.0, 0.036 * celesta_amount * arc, 3.0, pan=0.26)
        else:
            # Tender answering duet phrase
            ans_idx = [4, 3, 2, 5] if duet else [2, 1, 0, 2]
            for ni, m_i in enumerate(ans_idx):
                nt = t_cur + rubato * (0.80 + ni * 0.82)
                if nt < dur_sec - 0.7:
                    nf = mel[m_i]
                    v = (0.14 if ni != 2 else 0.17) * arc
                    add_felt_rhodes(nt, nf, v, rubato * 2.7, pan=0.22 - ni * 0.12)
                    if celesta_amount > 0.15 and ni == 3:
                        add_lullaby_celesta(nt, nf * 2.0, 0.042 * celesta_amount * arc, 3.4, pan=-0.26)

        bar_idx += 1
        t_cur += rubato * 4.0

    # Magical heart-blooming harp/celesta shimmer at story turning points!
    if bloom_times:
        for bt in bloom_times:
            add_felt_rhodes(bt, leitmotif[0] * 0.5, 0.17, 4.0, pan=-0.20)
            for ci, cf in enumerate(leitmotif):
                add_lullaby_celesta(bt + ci * 0.11, cf * 2.0, 0.058 * max(0.55, celesta_amount), 3.8, pan=-0.24 + ci * 0.16)

    # Lush 3.1s warm concert-hall stereo reverb
    ir_len = int(3.1 * SR)
    ir_t = np.arange(ir_len, dtype=np.float64) / SR
    ir_env = np.exp(-2.25 * ir_t) * np.minimum(1.0, ir_t / 0.024)
    ir_l = rng.standard_normal(ir_len) * ir_env
    ir_r = rng.standard_normal(ir_len) * ir_env
    freqs_ir = np.fft.rfftfreq(ir_len, 1.0 / SR)
    lp_ir = 1.0 / (1.0 + (freqs_ir / 1550.0) ** 2)
    ir_l = np.fft.irfft(np.fft.rfft(ir_l) * lp_ir, n=ir_len)
    ir_r = np.fft.irfft(np.fft.rfft(ir_r) * lp_ir, n=ir_len)
    ir_norm = max(np.sqrt(np.sum(ir_l ** 2)), 1e-6)
    ir_l /= ir_norm
    ir_r /= ir_norm

    n_fft = 1 << (n_samples + ir_len - 1).bit_length()
    wet_l = np.fft.irfft(np.fft.rfft(dry_l + cello_l * 0.55, n=n_fft) * np.fft.rfft(ir_l, n=n_fft), n=n_fft)[:n_samples]
    wet_r = np.fft.irfft(np.fft.rfft(dry_r + cello_r * 0.55, n=n_fft) * np.fft.rfft(ir_r, n=n_fft), n=n_fft)[:n_samples]
    music_l = dry_l * 0.64 + cello_l * 0.68 + wet_l * 0.58
    music_r = dry_r * 0.64 + cello_r * 0.68 + wet_r * 0.58

    # Gentle stereo deep-sea ocean swell (+ optional midnight rain for Ep 12-13)
    t_arr = np.arange(n_samples, dtype=np.float64) / SR
    wn_l = rng.standard_normal(n_samples)
    wn_r = rng.standard_normal(n_samples)
    freqs = np.fft.rfftfreq(n_samples, 1.0 / SR)
    deep_filt = 1.0 / (1.0 + (freqs / 165.0) ** 2)
    foam_filt = (1.0 / (1.0 + (freqs / 540.0) ** 2)) * (freqs / (freqs + 75.0))
    deep_l = np.fft.irfft(np.fft.rfft(wn_l) * deep_filt, n=n_samples)
    deep_r = np.fft.irfft(np.fft.rfft(wn_r) * deep_filt, n=n_samples)
    foam_l = np.fft.irfft(np.fft.rfft(wn_l) * foam_filt, n=n_samples)
    foam_r = np.fft.irfft(np.fft.rfft(wn_r) * foam_filt, n=n_samples)
    deep_l /= max(np.std(deep_l), 1e-6)
    deep_r /= max(np.std(deep_r), 1e-6)
    foam_l /= max(np.std(foam_l), 1e-6)
    foam_r /= max(np.std(foam_r), 1e-6)

    swell = 0.5 - 0.5 * np.cos(2.0 * math.pi * (t_arr / 9.6 + 0.16))
    surf_env = 0.18 + (swell ** 1.35) * 0.82
    w_l = deep_l * 0.072 * (0.45 + surf_env * 0.55) + foam_l * 0.024 * (surf_env ** 1.4)
    w_r = deep_r * 0.072 * (0.45 + surf_env * 0.55) + foam_r * 0.024 * (surf_env ** 1.4)

    if rain:
        rn_l = rng.standard_normal(n_samples)
        rn_r = rng.standard_normal(n_samples)
        rain_filt = (1.0 / (1.0 + (freqs / 2300.0) ** 2)) * (freqs / (freqs + 400.0))
        r_l = np.fft.irfft(np.fft.rfft(rn_l) * rain_filt, n=n_samples)
        r_r = np.fft.irfft(np.fft.rfft(rn_r) * rain_filt, n=n_samples)
        r_l /= max(np.std(r_l), 1e-6)
        r_r /= max(np.std(r_r), 1e-6)
        w_l += r_l * 0.036
        w_r += r_r * 0.036

    out_l = music_l + w_l
    out_r = music_r + w_r

    # Silky episode-to-episode audio crossfade envelope
    fi, fo = int(0.95 * SR), int(1.65 * SR)
    out_l[:fi] *= np.linspace(0.0, 1.0, fi)
    out_r[:fi] *= np.linspace(0.0, 1.0, fi)
    out_l[-fo:] *= np.linspace(1.0, 0.0, fo)
    out_r[-fo:] *= np.linspace(1.0, 0.0, fo)

    out_l = np.tanh(out_l * 1.12) * 0.89
    out_r = np.tanh(out_r * 1.12) * 0.89
    interleaved = np.empty(n_samples * 2, dtype=np.int16)
    interleaved[0::2] = np.clip(out_l * 32767.0, -32767, 32767).astype(np.int16)
    interleaved[1::2] = np.clip(out_r * 32767.0, -32767, 32767).astype(np.int16)

    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(interleaved.tobytes())


# ---------------------------------------------------------------------------
# Series-Wide Smooth Episode Transition, Matte Episode Pill & Heart Doodle Card
# ---------------------------------------------------------------------------
def draw_episode_overlay(
    img,
    ep_num,
    ep_title,
    t,
    dur,
    hook_text=None,
    hook_alpha=0.0,
    sub_text=None,
    sub_alpha=0.0,
    cta_text=None,
    cta_alpha=0.0,
    magic_fn=None,
):
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)

    if magic_fn is not None:
        magic_fn(od)

    # Subtle matte episode title pill (fades in smoothly during opening 5.2s)
    badge_a = base.smooth_window(t, 0.45, 1.25, 4.4, 5.4)
    if badge_a > 0.02:
        label = f"FINDING YOU  •  EP {ep_num:02d} / 20  •  {ep_title.upper()}"
        bbox = od.textbbox((0, 0), label, font=F_EP_BADGE)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        pw, ph = tw + 56, th + 24
        x0 = (W - pw) * 0.5
        y0 = 250
        od.rounded_rectangle(
            (x0, y0, x0 + pw, y0 + ph),
            radius=ph * 0.5,
            fill=(15, 18, 24, int(210 * badge_a)),
            outline=(120, 198, 224, int(130 * badge_a)),
            width=2,
        )
        od.text((x0 + 28, y0 + (ph - th) * 0.5 - 3), label, font=F_EP_BADGE, fill=(226, 236, 246, int(235 * badge_a)))

    # Dynamic multi-line story text (zero overlap!)
    y_after_hook = 400
    if hook_text and hook_alpha > 0.02:
        a = int(245 * hook_alpha)
        lines = base.wrap_lines(od, hook_text, base.F_HOOK, W - 160)
        y = 358
        for ln in lines:
            base.draw_centered_text(od, y + 3, ln, base.F_HOOK, (0, 0, 0, int(155 * hook_alpha)))
            base.draw_centered_text(od, y, ln, base.F_HOOK, (244, 247, 252, a))
            y += 64
        y_after_hook = y
    if sub_text and sub_alpha > 0.02:
        sub_y = max(475, y_after_hook + 24)
        base.draw_centered_text(od, sub_y + 2, sub_text, base.F_SUB, (0, 0, 0, int(135 * sub_alpha)))
        base.draw_centered_text(od, sub_y, sub_text, base.F_SUB, (218, 230, 242, int(240 * sub_alpha)))
    if cta_text and cta_alpha > 0.02:
        a = int(238 * cta_alpha)
        base.draw_centered_text(od, 1495 + 2, cta_text, base.F_CTA, (0, 0, 0, int(145 * cta_alpha)))
        base.draw_centered_text(od, 1495, cta_text, base.F_CTA, (238, 220, 182, a))

    # Smooth episode fade-in (0.85s) and fade-out (1.10s) to pure #000000 black
    fade = 1.0
    if t < 0.85:
        fade = t / 0.85
    elif t > dur - 1.10:
        fade = max(0.0, (dur - t) / 1.10)
    if fade < 0.995:
        od.rectangle((0, 0, W, H), fill=(0, 0, 0, int(255 * (1.0 - fade))))

    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")


def draw_heart_wave_doodle_card(img, alpha, title, body, signature, art_progress):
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
    od.text((card_x0 + pad + 32, cy), "LIVING PRESENT", font=base.F_TAG, fill=parch)
    cy += 52
    od.text((card_x0 + pad, cy), title, font=base.F_CARD_TITLE, fill=(244, 247, 252, a_tx))
    cy += 78

    ax0, ay0, ax1, ay1 = card_x0 + pad, cy, card_x0 + card_w - pad, cy + 315
    od.rounded_rectangle((ax0, ay0, ax1, ay1), radius=28, fill=(10, 13, 18, a_bg), outline=(38, 46, 58, a_tx), width=2)
    acx, acy = (ax0 + ax1) * 0.5, (ay0 + ay1) * 0.5 + 4
    p = max(0.0, min(1.0, art_progress))
    cyan = (102, 240, 255, a_tx)
    coral = (255, 162, 108, a_tx)
    gold = (250, 216, 132, a_tx)
    ivory = (245, 238, 218, a_tx)

    # Animated twin infinity/heart arcs representing Kai & Sora swimming together!
    pts_left = []
    pts_right = []
    steps = 36
    max_s = int(steps * min(1.0, p / 0.72))
    for i in range(max_s + 1):
        u = (i / float(steps)) * math.pi
        # Left cyan heart-wave curve (Kai)
        lx = acx - math.sin(u) * 115.0 * (0.5 + 0.5 * math.sin(u))
        ly = acy - math.cos(u) * 68.0 - math.sin(u * 2.0) * 18.0
        pts_left.append((lx, ly))
        # Right coral heart-wave curve (Sora)
        rx = acx + math.sin(u) * 115.0 * (0.5 + 0.5 * math.sin(u))
        ry = acy - math.cos(u) * 68.0 - math.sin(u * 2.0) * 18.0
        pts_right.append((rx, ry))

    if len(pts_left) > 1:
        od.line(pts_left, fill=cyan, width=6)
        od.line(pts_right, fill=coral, width=6)

    if p > 0.65:
        sp = min(1.0, (p - 0.65) / 0.30)
        for stx, sty, sr, sc in [(acx, acy - 102, 15, gold), (acx - 145, acy - 68, 10, ivory), (acx + 145, acy - 68, 10, ivory)]:
            rr = sr * sp
            od.line((stx - rr, sty, stx + rr, sty), fill=sc, width=4)
            od.line((stx, sty - rr, stx, sty + rr), fill=sc, width=4)
        for i, rw in enumerate([150, 96]):
            ry = acy + 92 + i * 22
            od.line((acx - rw * sp, ry, acx + rw * sp, ry), fill=cyan if i == 0 else gold, width=4)

    cy = ay1 + 32
    for ln in base.wrap_lines(od, body, base.F_CARD_BODY, card_w - pad * 2):
        od.text((card_x0 + pad, cy), ln, font=base.F_CARD_BODY, fill=(220, 226, 236, a_tx))
        cy += 50

    div_y = card_y1 - 112
    od.line((card_x0 + pad, div_y, card_x0 + card_w - pad, div_y), fill=(42, 48, 62, a_tx), width=2)
    sig_w = od.textbbox((0, 0), signature, font=base.F_CARD_SIG)[2]
    od.text((card_x0 + card_w - pad - sig_w, div_y + 24), signature, font=base.F_CARD_SIG, fill=parch)

    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")


# ---------------------------------------------------------------------------
# Episode Choreographies (Episodes 01..20 — Connected Narrative!)
# ---------------------------------------------------------------------------
def smooth_kai_sora_duet(t, center_x=160.0, amp_x=86.0, center_y=320.0, amp_y=46.0, speed=0.34, phase=0.4):
    k = base.smooth_fish_state(t, center_x, amp_x, center_y - 24.0, amp_y, speed, phase)
    s = base.smooth_fish_state(t, center_x, amp_x, center_y + 28.0, amp_y * 0.92, speed, phase - 0.55)
    return k, s


def build_episode_spec(ep_num: int):
    # Returns (dur_sec, mood_key, cello_amt, celesta_amt, duet, rain, bloom_times, preview_t, frame_fn)

    if ep_num == 1:
        def fn(t, dur):
            b = base.BIOMES["iwagumi"]
            img = base.get_base_backdrop("iwagumi")
            d = ImageDraw.Draw(img)
            base.draw_water_surface(d, "iwagumi", t)
            base.draw_ambient_particles(d, t, "iwagumi")
            base.draw_seaweeds(d, "iwagumi", t)
            kai = base.smooth_fish_state(t, WORLD_W * 0.50, 82.0, 330.0, 44.0, 0.28, 0.3)
            base.draw_bone_fish(d, *kai, KAI_SPEC)
            h_txt, h_a, s_txt, s_a = (
                ("Every day, he swam the same quiet circles.", base.smooth_window(t, 1.2, 2.2, 8.2, 9.4), None, 0.0)
                if t < 9.5 else
                ("Wondering if drifting was all life was meant to be.", base.smooth_window(t, 9.6, 10.6, 15.8, 17.0), None, 0.0)
            )
            cta_a = base.smooth_window(t, 14.5, 15.4, 17.2, 18.0)
            return draw_episode_overlay(
                img, 1, "The Quiet Drift", t, dur, h_txt, h_a, s_txt, s_a,
                "Next: Ep 02 — The Bottle on the Surface", cta_a,
                magic_fn=lambda od: (
                    vol2.draw_sky_moon_and_stars(od, 248.0, 31.0, 12.0, t, sky_bg=b["bg_top"]),
                    vol2.draw_moonlight_rays(od, t, ray_rgb=(105, 195, 235), strength=0.65),
                ),
            )
        return (18.0, "solitude", 0.45, 0.35, False, False, None, 4.0, fn)

    if ep_num == 2:
        def fn(t, dur):
            b = base.BIOMES["iwagumi"]
            img = base.get_base_backdrop("iwagumi")
            d = ImageDraw.Draw(img)
            base.draw_water_surface(d, "iwagumi", t)
            base.draw_ambient_particles(d, t, "iwagumi")
            base.draw_seaweeds(d, "iwagumi", t)
            if t < 5.2:
                bx = 44.0 + t * 22.0
                base.draw_floating_bottle(d, bx, surface_wave_y(bx, t) + 1.8, math.sin(t * 1.6) * 0.12 - 0.08, 1, t * 2.1, b["surf_line"])
            kai = base.smooth_fish_state(t, WORLD_W * 0.50, 86.0, 295.0, 54.0, 0.32, 0.8)
            base.draw_bone_fish(d, *kai, KAI_SPEC)
            card_a = base.smooth_window(t, 5.2, 6.2, 14.4, 15.4)
            img = base.draw_bottle_letter_card(
                img, card_a, "MESSAGE IN A BOTTLE", "The First Ripple",
                "Purpose is not found by waiting on the floor. Swim toward what makes your heart glow.",
                "— From beyond the reef",
            )
            h_a = base.smooth_window(t, 1.0, 1.9, 4.4, 5.2)
            cta_a = base.smooth_window(t, 15.2, 16.0, 17.3, 18.0)
            return draw_episode_overlay(
                img, 2, "The Bottle", t, dur,
                "Then a message floated down from above the waves...", h_a,
                cta_text="Next: Ep 03 — Leaving the Familiar", cta_alpha=cta_a,
                magic_fn=lambda od: vol2.draw_magic_fireflies(od, t, rgb=(255, 224, 145), count=10, allow_sky=True, seed=202),
            )
        return (18.0, "solitude", 0.55, 0.55, False, False, [5.2], 10.0, fn)

    if ep_num == 3:
        def fn(t, dur):
            b = base.BIOMES["koi"]
            img = base.get_base_backdrop("koi")
            d = ImageDraw.Draw(img)
            base.draw_water_surface(d, "koi", t)
            base.draw_ambient_particles(d, t, "koi")
            base.draw_seaweeds(d, "koi", t)
            elder = base.smooth_fish_state(t, WORLD_W * 0.52, 84.0, 265.0, 36.0, 0.24, 3.0)
            kai = base.smooth_fish_state(t, WORLD_W * 0.48, 88.0, 365.0, 44.0, 0.31, 0.4)
            base.draw_bone_fish(d, *elder, ELDER_KOI_SPEC)
            base.draw_bone_fish(d, *kai, KAI_SPEC)
            h_txt, h_a, s_txt, s_a = (
                ("He swam beyond the only stones he had ever known.", base.smooth_window(t, 1.1, 2.0, 8.2, 9.4), None, 0.0)
                if t < 9.4 else
                ("An elder Koi whispered: 'Never hurry past the water you are in.'", base.smooth_window(t, 9.6, 10.6, 15.8, 17.0), None, 0.0)
            )
            cta_a = base.smooth_window(t, 14.8, 15.6, 17.2, 18.0)
            return draw_episode_overlay(
                img, 3, "Leaving Home", t, dur, h_txt, h_a, s_txt, s_a,
                "Next: Ep 04 — Wonder in the Dark", cta_a,
                magic_fn=lambda od: (
                    vol2.draw_floating_paper_lantern(od, 82.0 + t * 4.0, surface_wave_y(82.0 + t * 4.0, t) + 1.0, t, 0.5, 0.92),
                    vol2.draw_floating_paper_lantern(od, 224.0 + t * 3.2, surface_wave_y(224.0 + t * 3.2, t) + 1.0, t, 2.1, 0.78),
                    vol2.draw_magic_fireflies(od, t, rgb=(255, 214, 128), count=12, allow_sky=True, seed=303),
                ),
            )
        return (18.0, "wonder", 0.65, 0.50, False, False, None, 11.5, fn)

    if ep_num == 4:
        def fn(t, dur):
            b = base.BIOMES["abyssal"]
            img = base.get_base_backdrop("abyssal")
            d = ImageDraw.Draw(img)
            base.draw_water_surface(d, "abyssal", t)
            base.draw_ambient_particles(d, t, "abyssal")
            base.draw_seaweeds(d, "abyssal", t)
            base.draw_moon_jelly(d, 72.0 + t * 9.5, 215.0 + math.sin(t * 1.1) * 14.0, t * 2.2)
            base.draw_moon_jelly(d, 255.0 - t * 6.0, 395.0 + math.cos(t * 1.0) * 12.0, t * 2.0 + 1.4)
            kai = base.smooth_fish_state(t, WORLD_W * 0.50, 86.0, 310.0, 48.0, 0.30, 1.0)
            base.draw_bone_fish(d, *kai, KAI_SPEC)
            h_txt, h_a = (
                ("Even in the deepest blue, he found beauty he never expected.", base.smooth_window(t, 1.1, 2.0, 8.2, 9.4))
                if t < 9.4 else
                ("Maybe being lost was just learning how to see.", base.smooth_window(t, 9.6, 10.6, 15.8, 17.0))
            )
            cta_a = base.smooth_window(t, 14.8, 15.6, 17.2, 18.0)
            return draw_episode_overlay(
                img, 4, "Wonder in the Dark", t, dur, h_txt, h_a,
                cta_text="Next: Ep 05 — The Little Glow", cta_alpha=cta_a,
                magic_fn=lambda od: (
                    vol2.draw_sky_moon_and_stars(od, 160.0, 30.0, 12.0, t, moon_rgb=(210, 232, 255), sky_bg=b["bg_top"]),
                    vol2.draw_moonlight_rays(od, t, ray_rgb=(135, 195, 255), strength=0.95),
                    vol2.draw_magic_fireflies(od, t, rgb=(160, 216, 255), count=14, allow_sky=False, seed=404),
                ),
            )
        return (18.0, "wonder", 0.65, 0.72, False, False, None, 11.2, fn)

    if ep_num == 5:
        def fn(t, dur):
            b = base.BIOMES["bamboo"]
            img = base.get_base_backdrop("bamboo")
            d = ImageDraw.Draw(img)
            base.draw_water_surface(d, "bamboo", t)
            base.draw_ambient_particles(d, t, "bamboo")
            base.draw_seaweeds(d, "bamboo", t)
            base.draw_seahorse(d, 238.0 - t * 4.5, 345.0 + math.sin(t * 1.4) * 10.0, -1, t * 2.2)
            kai = base.smooth_fish_state(t, WORLD_W * 0.48, 86.0, 285.0, 48.0, 0.32, 0.2)
            base.draw_bone_fish(d, *kai, KAI_SPEC)
            h_txt, h_a = (
                ("Small kindnesses along the way began to warm his chest.", base.smooth_window(t, 1.1, 2.0, 8.2, 9.4))
                if t < 9.4 else
                ("He still didn't know who he was searching for — until tomorrow.", base.smooth_window(t, 9.6, 10.6, 15.8, 17.0))
            )
            cta_a = base.smooth_window(t, 14.8, 15.6, 17.2, 18.0)
            return draw_episode_overlay(
                img, 5, "The Little Glow", t, dur, h_txt, h_a,
                cta_text="Next: Ep 06 — First Sight (She Arrives)", cta_alpha=cta_a,
                magic_fn=lambda od: (
                    vol2.draw_moonlight_rays(od, t, ray_rgb=(135, 240, 210), strength=0.82),
                    vol2.draw_magic_fireflies(od, t, rgb=(175, 255, 224), count=14, allow_sky=True, seed=505),
                ),
            )
        return (18.0, "wonder", 0.65, 0.70, False, False, [10.0], 11.5, fn)

    if ep_num == 6:
        # SORA ENTERS — First Sight!
        def fn(t, dur):
            b = base.BIOMES["coral"]
            img = base.get_base_backdrop("coral")
            d = ImageDraw.Draw(img)
            base.draw_water_surface(d, "coral", t)
            base.draw_ambient_particles(d, t, "coral")
            base.draw_seaweeds(d, "coral", t)
            # Kai swims calmly from left; Sora glides gracefully from right -> meet in the golden center!
            meet_u = min(1.0, max(0.0, t / 9.5))
            ease = meet_u * meet_u * (3.0 - 2.0 * meet_u)
            kx = 58.0 + ease * 72.0 + math.sin(t * 0.7) * 14.0
            ky = 315.0 + math.sin(t * 1.1) * 18.0
            sx = WORLD_W - 24.0 - ease * 102.0 + math.cos(t * 0.7) * 14.0
            sy = 292.0 + math.cos(t * 1.1) * 18.0
            base.draw_bone_fish(d, kx, ky, 0.94, math.cos(t * 1.1) * 0.10, t * 4.8, 0.0, KAI_SPEC)
            base.draw_bone_fish(d, sx, sy, -0.94, -math.sin(t * 1.1) * 0.10, t * 5.0 + 1.2, 0.0, SORA_SPEC)
            spark_p = max(0.0, min(1.0, (t - 7.5) / 3.0))
            h_txt, h_a, s_txt, s_a = (
                ("And then, across a sunlit reef, she swam into view.", base.smooth_window(t, 1.1, 2.1, 8.6, 9.8), None, 0.0)
                if t < 9.8 else
                ("For the first time, the whole ocean went quiet.", base.smooth_window(t, 10.0, 11.0, 17.5, 18.8), "Meet Sora.", base.smooth_window(t, 11.4, 12.3, 17.5, 18.8))
            )
            cta_a = base.smooth_window(t, 16.5, 17.3, 19.2, 20.0)
            return draw_episode_overlay(
                img, 6, "First Sight", t, dur, h_txt, h_a, s_txt, s_a,
                "Next: Ep 07 — The Shy Orbit", cta_a,
                magic_fn=lambda od: (
                    vol3.draw_dawn_beams(od, t, 0.55 + 0.45 * spark_p, rgb=(255, 228, 152)),
                    vol2.draw_glow_orb(od, px((kx + sx) * 0.5), px((ky + sy) * 0.5), 145.0 * spark_p, (255, 214, 138), alpha=0.52 * spark_p),
                    vol2.draw_magic_fireflies(od, t, rgb=(255, 224, 148), count=16, allow_sky=True, seed=606),
                ),
            )
        return (20.0, "first_spark", 0.78, 0.80, True, False, [8.5], 12.6, fn)

    if ep_num == 7:
        def fn(t, dur):
            img = base.get_base_backdrop("coral")
            d = ImageDraw.Draw(img)
            base.draw_water_surface(d, "coral", t)
            base.draw_ambient_particles(d, t, "coral")
            base.draw_seaweeds(d, "coral", t)
            # Playful mirrored carousel orbit!
            ang = t * 0.72
            cx, cy = WORLD_W * 0.50, 325.0
            for idx, (sp, off) in enumerate([(KAI_SPEC, 0.0), (SORA_SPEC, math.pi)]):
                a = ang + off
                fx = cx + math.cos(a) * 84.0
                fy = cy + math.sin(a) * 44.0
                vx = -math.sin(a) * 60.0
                vy = math.cos(a) * 32.0
                sc = math.tanh(vx / 14.0)
                bend = (1.0 - abs(sc)) * (6.5 if vx >= 0 else -6.5)
                base.draw_bone_fish(d, fx, fy, sc, max(-0.3, min(0.3, vy / 55.0)), t * 5.2 + idx, bend, sp)
            h_txt, h_a = (
                ("Neither had to pretend. Neither had to swim ahead.", base.smooth_window(t, 1.1, 2.0, 8.2, 9.4))
                if t < 9.4 else
                ("Their rhythms simply fell into step.", base.smooth_window(t, 9.6, 10.6, 15.8, 17.0))
            )
            cta_a = base.smooth_window(t, 14.8, 15.6, 17.2, 18.0)
            return draw_episode_overlay(
                img, 7, "The Shy Orbit", t, dur, h_txt, h_a,
                cta_text="Next: Ep 08 — Sharing the Feast", cta_alpha=cta_a,
                magic_fn=lambda od: (
                    vol3.draw_dawn_beams(od, t, 0.65, rgb=(140, 232, 255)),
                    vol2.draw_magic_fireflies(od, t, rgb=(255, 224, 152), count=12, allow_sky=True, seed=707),
                ),
            )
        return (18.0, "first_spark", 0.72, 0.75, True, False, None, 10.5, fn)

    if ep_num == 8:
        def fn(t, dur):
            img = base.get_base_backdrop("coral")
            d = ImageDraw.Draw(img)
            base.draw_water_surface(d, "coral", t)
            base.draw_ambient_particles(d, t, "coral")
            base.draw_seaweeds(d, "coral", t)
            base.draw_sea_turtle(d, -20.0 + t * 20.0, 185.0 + math.sin(t * 1.3) * 10.0, 1, t * 2.2)
            # Golden pellets drifting gently down
            for pi, (ox, spd, t0) in enumerate([(-18, 22, 2.0), (8, 25, 3.2), (-6, 20, 4.6), (20, 24, 6.0)]):
                if t > t0:
                    py = WATER_Y + 8.0 + (t - t0) * spd
                    if py < 325.0:
                        d.ellipse((px(160 + ox) - 8, px(py) - 8, px(160 + ox) + 8, px(py) + 8), fill=hex_rgb(0xFFCB5C))
            k, s = smooth_kai_sora_duet(t, amp_x=78.0, center_y=325.0, speed=0.36, phase=0.2)
            base.draw_bone_fish(d, *k, KAI_SPEC)
            base.draw_bone_fish(d, *s, SORA_SPEC)
            h_txt, h_a = (
                ("He realized joy doubles the moment you give it away.", base.smooth_window(t, 1.1, 2.0, 8.2, 9.4))
                if t < 9.4 else
                ("Every small meal felt like a celebration with you.", base.smooth_window(t, 9.6, 10.6, 15.8, 17.0))
            )
            cta_a = base.smooth_window(t, 14.8, 15.6, 17.2, 18.0)
            return draw_episode_overlay(
                img, 8, "Sharing the Feast", t, dur, h_txt, h_a,
                cta_text="Next: Ep 09 — Paper Lanterns for Two", cta_alpha=cta_a,
                magic_fn=lambda od: vol2.draw_magic_fireflies(od, t, rgb=(255, 224, 140), count=12, allow_sky=True, seed=808),
            )
        return (18.0, "warm_bonds", 0.72, 0.70, True, False, [3.2], 9.8, fn)

    if ep_num == 9:
        def fn(t, dur):
            b = base.BIOMES["koi"]
            img = base.get_base_backdrop("koi")
            d = ImageDraw.Draw(img)
            base.draw_water_surface(d, "koi", t)
            base.draw_ambient_particles(d, t, "koi")
            base.draw_seaweeds(d, "koi", t)
            k, s = smooth_kai_sora_duet(t, amp_x=86.0, center_y=320.0, speed=0.29, phase=0.5)
            base.draw_bone_fish(d, *k, KAI_SPEC)
            base.draw_bone_fish(d, *s, SORA_SPEC)
            h_txt, h_a, s_txt, s_a = (
                ("Under drifting lanterns, he finally understood.", base.smooth_window(t, 1.1, 2.1, 8.8, 10.0), None, 0.0)
                if t < 10.0 else
                ("Home was never a corner of the tank.", base.smooth_window(t, 10.2, 11.2, 17.8, 19.0), "Home was swimming beside you.", base.smooth_window(t, 11.4, 12.3, 17.8, 19.0))
            )
            cta_a = base.smooth_window(t, 16.5, 17.4, 19.2, 20.0)
            return draw_episode_overlay(
                img, 9, "Lanterns for Two", t, dur, h_txt, h_a, s_txt, s_a,
                "Next: Ep 10 — Quiet Friends", cta_a,
                magic_fn=lambda od: (
                    vol2.draw_sky_moon_and_stars(od, 250.0, 31.0, 12.0, t, sky_bg=b["bg_top"]),
                    vol3.draw_dawn_beams(od, t, 0.55, rgb=(255, 208, 128)),
                    vol2.draw_floating_paper_lantern(od, 64.0 + t * 5.0, surface_wave_y(64.0 + t * 5.0, t) + 1.0, t, 0.2, 1.02),
                    vol2.draw_floating_paper_lantern(od, 175.0 + t * 4.2, surface_wave_y(175.0 + t * 4.2, t) + 1.0, t, 1.9, 0.88),
                    vol2.draw_magic_fireflies(od, t, rgb=(255, 214, 122), count=16, allow_sky=True, seed=909),
                ),
            )
        return (20.0, "romance", 0.88, 0.78, True, False, [10.2], 12.8, fn)

    if ep_num == 10:
        def fn(t, dur):
            img = base.get_base_backdrop("bamboo")
            d = ImageDraw.Draw(img)
            base.draw_water_surface(d, "bamboo", t)
            base.draw_ambient_particles(d, t, "bamboo")
            base.draw_seaweeds(d, "bamboo", t)
            # Humble Janitor Fish climbing right glass cleanly inside frame + Golden Seahorse
            jy = 470.0 - t * 11.0
            base.draw_janitor_fish(d, WORLD_W - 11.5, jy, -90.0, 1.0, t * 3.0)
            base.draw_seahorse(d, 74.0 + t * 4.5, 375.0 + math.sin(t * 1.4) * 10.0, 1, t * 2.1)
            k, s = smooth_kai_sora_duet(t, center_x=152.0, amp_x=76.0, center_y=290.0, speed=0.31, phase=0.8)
            base.draw_bone_fish(d, *k, KAI_SPEC)
            base.draw_bone_fish(d, *s, SORA_SPEC)
            h_txt, h_a = (
                ("Love didn't close them off from the world — it opened their eyes to it.", base.smooth_window(t, 1.1, 2.0, 8.2, 9.4))
                if t < 9.4 else
                ("They began to notice every quiet soul sharing the water.", base.smooth_window(t, 9.6, 10.6, 15.8, 17.0))
            )
            cta_a = base.smooth_window(t, 14.8, 15.6, 17.2, 18.0)
            return draw_episode_overlay(
                img, 10, "Quiet Friends", t, dur, h_txt, h_a,
                cta_text="Next: Ep 11 — The Origami Dream", cta_alpha=cta_a,
                magic_fn=lambda od: (
                    vol2.draw_moonlight_rays(od, t, ray_rgb=(135, 240, 210), strength=0.72),
                    vol2.draw_magic_fireflies(od, t, rgb=(175, 255, 224), count=14, allow_sky=True, seed=1010),
                ),
            )
        return (18.0, "warm_bonds", 0.72, 0.65, True, False, None, 11.0, fn)

    if ep_num == 11:
        def fn(t, dur):
            img = base.get_base_backdrop("amazon")
            d = ImageDraw.Draw(img)
            base.draw_water_surface(d, "amazon", t)
            base.draw_ambient_particles(d, t, "amazon")
            base.draw_seaweeds(d, "amazon", t)
            # Minnows joining Kai & Sora beneath floating origami boat
            for mi in range(3):
                m = base.smooth_fish_state(t, WORLD_W * 0.50, 96.0, 390.0 + (mi - 1) * 20.0, 26.0, 0.36, 1.8 + mi * 0.45)
                base.draw_bone_fish(d, *m, MINNOW_SPEC)
            k, s = smooth_kai_sora_duet(t, amp_x=82.0, center_y=280.0, speed=0.31, phase=0.4)
            base.draw_bone_fish(d, *k, KAI_SPEC)
            base.draw_bone_fish(d, *s, SORA_SPEC)
            h_txt, h_a = (
                ("Friends gathered where warmth lived.", base.smooth_window(t, 1.1, 2.0, 8.2, 9.4))
                if t < 9.4 else
                ("One gentle ripple became a circle of belonging.", base.smooth_window(t, 9.6, 10.6, 15.8, 17.0))
            )
            cta_a = base.smooth_window(t, 14.8, 15.6, 17.2, 18.0)
            return draw_episode_overlay(
                img, 11, "Circle of Belonging", t, dur, h_txt, h_a,
                cta_text="Next: Ep 12 — Midnight Rain", cta_alpha=cta_a,
                magic_fn=lambda od: (
                    vol2.draw_origami_paper_boat(od, 45.0 + t * 12.0, surface_wave_y(45.0 + t * 12.0, t) + 1.0, math.sin(t * 1.6) * 0.1, t, 1.12),
                    vol2.draw_magic_fireflies(od, t, rgb=(255, 206, 126), count=14, allow_sky=True, seed=1111),
                ),
            )
        return (18.0, "warm_bonds", 0.76, 0.78, True, False, None, 10.5, fn)

    if ep_num == 12:
        def fn(t, dur):
            img = base.get_base_backdrop("amazon")
            d = ImageDraw.Draw(img)
            base.draw_water_surface(d, "amazon", t)
            base.draw_ambient_particles(d, t, "amazon")
            base.draw_seaweeds(d, "amazon", t)
            # Kai & Sora swimming tightly side-by-side through midnight rain
            k, s = smooth_kai_sora_duet(t, amp_x=66.0, center_y=345.0, amp_y=32.0, speed=0.28, phase=0.2)
            base.draw_bone_fish(d, *k, KAI_SPEC)
            base.draw_bone_fish(d, *s, SORA_SPEC)
            h_txt, h_a, s_txt, s_a = (
                ("Not every season stays calm and bright.", base.smooth_window(t, 1.1, 2.1, 8.8, 10.0), None, 0.0)
                if t < 10.0 else
                ("When the cold rain fell, he didn't swim away.", base.smooth_window(t, 10.2, 11.2, 17.8, 19.0), "He swam closer.", base.smooth_window(t, 11.4, 12.3, 17.8, 19.0))
            )
            cta_a = base.smooth_window(t, 16.5, 17.4, 19.2, 20.0)
            return draw_episode_overlay(
                img, 12, "Midnight Rain", t, dur, h_txt, h_a, s_txt, s_a,
                "Next: Ep 13 — Holding the Shelter", cta_a,
                magic_fn=lambda od: (
                    vol2.draw_midnight_rain(od, t, rain_rgb=(198, 218, 236), ripple_rgb=(255, 204, 128)),
                    vol2.draw_glow_orb(od, px((k[0] + s[0]) * 0.5), px((k[1] + s[1]) * 0.5), 115.0, (255, 204, 134), alpha=0.35),
                ),
            )
        return (20.0, "storm_heart", 0.90, 0.45, True, True, None, 12.6, fn)

    if ep_num == 13:
        def fn(t, dur):
            img = base.get_base_backdrop("coral")
            d = ImageDraw.Draw(img)
            base.draw_water_surface(d, "coral", t)
            base.draw_ambient_particles(d, t, "coral")
            base.draw_seaweeds(d, "coral", t)
            tx = WORLD_W * 0.50 + math.sin(t * 0.8) * 16.0
            ty = 255.0 + math.sin(t * 1.4) * 6.0
            base.draw_sea_turtle(d, tx, ty, 1, t * 2.3)
            k, s = smooth_kai_sora_duet(t, amp_x=52.0, center_y=365.0, amp_y=22.0, speed=0.34, phase=0.5)
            base.draw_bone_fish(d, *k, KAI_SPEC)
            base.draw_bone_fish(d, *s, SORA_SPEC)
            h_txt, h_a, s_txt, s_a = (
                ("And the friends they had loved showed up when the tide turned rough.", base.smooth_window(t, 1.1, 2.1, 8.8, 10.0), None, 0.0)
                if t < 10.0 else
                ("No one is meant to weather the deep alone.", base.smooth_window(t, 10.2, 11.2, 17.8, 19.0), None, 0.0)
            )
            cta_a = base.smooth_window(t, 16.5, 17.4, 19.2, 20.0)
            return draw_episode_overlay(
                img, 13, "Holding the Shelter", t, dur, h_txt, h_a, s_txt, s_a,
                "Next: Ep 14 — After the Storm", cta_a,
                magic_fn=lambda od: (
                    vol3.draw_rushing_current(od, t, max(0.0, min(1.0, (14.5 - t) / 3.0)), rgb=(125, 198, 245), vertical=False),
                    vol3.draw_guardian_shield_arc(od, tx, ty + 18.0, 66.0, t, base.smooth_window(t, 1.5, 3.0, 14.0, 16.5)),
                    vol3.draw_dawn_beams(od, t, max(0.0, min(1.0, (t - 13.5) / 3.5)), rgb=(255, 228, 152)),
                ),
            )
        return (20.0, "storm_heart", 0.92, 0.65, True, True, [13.5], 10.5, fn)

    if ep_num == 14:
        def fn(t, dur):
            b = base.BIOMES["abyssal"]
            img = base.get_base_backdrop("abyssal")
            d = ImageDraw.Draw(img)
            base.draw_water_surface(d, "abyssal", t)
            base.draw_ambient_particles(d, t, "abyssal")
            base.draw_seaweeds(d, "abyssal", t)
            base.draw_moon_jelly(d, 74.0 + t * 8.5, 205.0 + math.sin(t * 1.1) * 12.0, t * 2.1)
            k, s = smooth_kai_sora_duet(t, amp_x=84.0, center_y=330.0, speed=0.28, phase=0.7)
            base.draw_bone_fish(d, *k, KAI_SPEC)
            base.draw_bone_fish(d, *s, SORA_SPEC)
            h_txt, h_a = (
                ("After the storm, the water felt clearer than ever.", base.smooth_window(t, 1.1, 2.0, 8.2, 9.4))
                if t < 9.4 else
                ("They stopped fearing tomorrow — and began resting in now.", base.smooth_window(t, 9.6, 10.6, 15.8, 17.0))
            )
            cta_a = base.smooth_window(t, 14.8, 15.6, 17.2, 18.0)
            return draw_episode_overlay(
                img, 14, "After the Storm", t, dur, h_txt, h_a,
                cta_text="Next: Ep 15 — The Circle of Friends", cta_alpha=cta_a,
                magic_fn=lambda od: (
                    vol2.draw_sky_moon_and_stars(od, 160.0, 30.0, 12.0, t, moon_rgb=(215, 238, 255), sky_bg=b["bg_top"]),
                    vol2.draw_moonlight_rays(od, t, ray_rgb=(135, 205, 255), strength=0.98),
                    vol2.draw_magic_fireflies(od, t, rgb=(142, 238, 255), count=16, allow_sky=True, seed=1414),
                ),
            )
        return (18.0, "present_peace", 0.80, 0.80, True, False, None, 11.0, fn)

    if ep_num == 15:
        def fn(t, dur):
            img = base.get_base_backdrop("iwagumi")
            d = ImageDraw.Draw(img)
            base.draw_water_surface(d, "iwagumi", t)
            base.draw_ambient_particles(d, t, "iwagumi")
            base.draw_seaweeds(d, "iwagumi", t)
            mx = -38.0 + (t / dur) * (WORLD_W + 86.0)
            my = 195.0 + math.sin(t * 1.1) * 12.0
            base.draw_seahorse(d, 252.0 - t * 4.0, 405.0 + math.sin(t * 1.4) * 9.0, -1, t * 2.1)
            for mi in range(3):
                m = base.smooth_fish_state(t, WORLD_W * 0.50, 94.0, 265.0 + mi * 18.0, 24.0, 0.36, 2.2 + mi * 0.5)
                base.draw_bone_fish(d, *m, MINNOW_SPEC)
            k, s = smooth_kai_sora_duet(t, amp_x=86.0, center_y=345.0, speed=0.31, phase=0.3)
            base.draw_bone_fish(d, *k, KAI_SPEC)
            base.draw_bone_fish(d, *s, SORA_SPEC)
            h_txt, h_a, s_txt, s_a = (
                ("Look around at the lives braided into yours.", base.smooth_window(t, 1.1, 2.1, 8.8, 10.0), None, 0.0)
                if t < 10.0 else
                ("Purpose isn't a prize to chase.", base.smooth_window(t, 10.2, 11.2, 17.8, 19.0), "It is the love you leave in every wake.", base.smooth_window(t, 11.4, 12.3, 17.8, 19.0))
            )
            cta_a = base.smooth_window(t, 16.5, 17.4, 19.2, 20.0)
            return draw_episode_overlay(
                img, 15, "Circle of Friends", t, dur, h_txt, h_a, s_txt, s_a,
                "Next: Ep 16 — The Art of Being Here", cta_a,
                magic_fn=lambda od: (
                    vol3.draw_dawn_beams(od, t, 0.85, rgb=(255, 228, 150)),
                    vol3.draw_manta_ray(d, od, mx, my, 1, t * 2.3, glow_strength=0.9),
                    vol2.draw_magic_fireflies(od, t, rgb=(255, 226, 146), count=16, allow_sky=True, seed=1515),
                ),
            )
        return (20.0, "warm_bonds", 0.85, 0.80, True, False, [10.2], 12.2, fn)

    if ep_num == 16:
        def fn(t, dur):
            b = base.BIOMES["koi"]
            img = base.get_base_backdrop("koi")
            d = ImageDraw.Draw(img)
            base.draw_water_surface(d, "koi", t)
            base.draw_ambient_particles(d, t, "koi")
            base.draw_seaweeds(d, "koi", t)
            # Shared gentle surface kiss at t=8.5s blooming concentric golden ripples!
            rise = math.sin(max(0.0, min(1.0, (t - 4.0) / 8.5)) * math.pi)
            kx = 126.0 + math.sin(t * 0.55) * 28.0
            sx = 194.0 - math.sin(t * 0.55) * 28.0
            ky = 310.0 - rise * 208.0
            sy = 318.0 - rise * 212.0
            base.draw_bone_fish(d, kx, ky, 0.88, -0.24 * math.cos(max(0.0, min(1.0, (t - 4.0) / 8.5)) * math.pi), t * 4.5, 0.0, KAI_SPEC)
            base.draw_bone_fish(d, sx, sy, -0.88, -0.24 * math.cos(max(0.0, min(1.0, (t - 4.0) / 8.5)) * math.pi), t * 4.5 + 1.0, 0.0, SORA_SPEC)
            h_txt, h_a = (
                ("No rushing to the next shore. No regrets behind the tail.", base.smooth_window(t, 1.1, 2.0, 8.2, 9.4))
                if t < 9.4 else
                ("Just this breath, this ripple, this heartbeat together.", base.smooth_window(t, 9.6, 10.6, 15.8, 17.0))
            )
            cta_a = base.smooth_window(t, 14.8, 15.6, 17.2, 18.0)

            def draw_kiss_ripples(od):
                vol2.draw_sky_moon_and_stars(od, 160.0, 30.0, 12.0, t, sky_bg=b["bg_top"])
                if 7.8 <= t <= 12.8:
                    rp = (t - 7.8) / 5.0
                    for ri in range(3):
                        rr = px(10.0 + max(0.0, rp - ri * 0.16) * 95.0)
                        ra = int(200 * max(0.0, 1.0 - max(0.0, rp - ri * 0.16)))
                        if ra > 4:
                            od.ellipse((px(160) - rr, px(WATER_Y + 2) - rr * 0.25, px(160) + rr, px(WATER_Y + 2) + rr * 0.25), outline=(255, 226, 146, ra), width=4)
                vol2.draw_magic_fireflies(od, t, rgb=(255, 224, 146), count=14, allow_sky=True, seed=1616)

            return draw_episode_overlay(
                img, 16, "Being Here", t, dur, h_txt, h_a,
                cta_text="Next: Ep 17 — The Letter They Left", cta_alpha=cta_a,
                magic_fn=draw_kiss_ripples,
            )
        return (18.0, "present_peace", 0.85, 0.78, True, False, [8.2], 9.2, fn)

    if ep_num == 17:
        def fn(t, dur):
            b = base.BIOMES["iwagumi"]
            img = base.get_base_backdrop("iwagumi")
            d = ImageDraw.Draw(img)
            base.draw_water_surface(d, "iwagumi", t)
            base.draw_ambient_particles(d, t, "iwagumi")
            base.draw_seaweeds(d, "iwagumi", t)
            if t < 4.8:
                bx = 64.0 + t * 20.0
                base.draw_floating_bottle(d, bx, surface_wave_y(bx, t) + 1.8, math.sin(t * 1.5) * 0.12, 1, t * 2.0, b["surf_line"])
            k, s = smooth_kai_sora_duet(t, amp_x=86.0, center_y=335.0, speed=0.29, phase=0.4)
            base.draw_bone_fish(d, *k, KAI_SPEC)
            base.draw_bone_fish(d, *s, SORA_SPEC)
            card_a = base.smooth_window(t, 4.9, 5.9, 15.6, 16.6)
            art_p = max(0.0, min(1.0, (t - 5.4) / 5.2))
            img = draw_heart_wave_doodle_card(
                img, card_a, "What It Means to Be Alive",
                "Being alive was never about swimming alone to the farthest wall. It is sharing this single glowing moment with the souls beside you.",
                "— Kai & Sora", art_p,
            )
            h_a = base.smooth_window(t, 1.0, 1.9, 4.2, 4.9)
            cta_a = base.smooth_window(t, 16.5, 17.3, 19.2, 20.0)
            return draw_episode_overlay(
                img, 17, "The Present", t, dur,
                "Together, they released a note of their own...", h_a,
                cta_text="Next: Ep 18 — Building a Quiet Nest", cta_alpha=cta_a,
                magic_fn=lambda od: vol2.draw_magic_fireflies(od, t, rgb=(255, 224, 146), count=14, allow_sky=True, seed=1717),
            )
        return (20.0, "romance", 0.88, 0.82, True, False, [4.9], 11.8, fn)

    if ep_num == 18:
        def fn(t, dur):
            img = base.get_base_backdrop("bamboo")
            d = ImageDraw.Draw(img)
            base.draw_water_surface(d, "bamboo", t)
            base.draw_ambient_particles(d, t, "bamboo")
            base.draw_seaweeds(d, "bamboo", t)
            # Kai & Sora weaving calmly above a softly glowing pearl-gold nest near the reeds
            k, s = smooth_kai_sora_duet(t, amp_x=72.0, center_y=345.0, amp_y=32.0, speed=0.28, phase=0.2)
            base.draw_bone_fish(d, *k, KAI_SPEC)
            base.draw_bone_fish(d, *s, SORA_SPEC)
            h_txt, h_a = (
                ("Down among the quiet reeds, they prepared a gentle place.", base.smooth_window(t, 1.1, 2.0, 8.2, 9.4))
                if t < 9.4 else
                ("Not for themselves alone — for a tiny spark about to wake.", base.smooth_window(t, 9.6, 10.6, 15.8, 17.0))
            )
            cta_a = base.smooth_window(t, 14.8, 15.6, 17.2, 18.0)

            def draw_nest(od):
                pulse = 0.78 + 0.22 * math.sin(t * 2.8)
                nx, ny = px(WORLD_W * 0.50), px(floor_y(WORLD_W * 0.50, "bamboo") - 10.0)
                vol2.draw_glow_orb(od, nx, ny, 92.0 * pulse, (255, 224, 138), alpha=0.65 * pulse)
                od.ellipse((nx - 12, ny - 12, nx + 12, ny + 12), fill=(255, 246, 212, 235))
                vol2.draw_magic_fireflies(od, t, rgb=(255, 228, 148), count=16, allow_sky=True, seed=1818)

            return draw_episode_overlay(
                img, 18, "A Quiet Nest", t, dur, h_txt, h_a,
                cta_text="Next: Ep 19 — The Night Before Dawn", cta_alpha=cta_a,
                magic_fn=draw_nest,
            )
        return (18.0, "romance", 0.82, 0.88, True, False, [9.6], 11.2, fn)

    if ep_num == 19:
        def fn(t, dur):
            b = base.BIOMES["koi"]
            img = base.get_base_backdrop("koi")
            d = ImageDraw.Draw(img)
            base.draw_water_surface(d, "koi", t)
            base.draw_ambient_particles(d, t, "koi")
            base.draw_seaweeds(d, "koi", t)
            # Kai & Sora keeping loving watch over the softly pulsing golden pearl orb
            kx = 108.0 + math.sin(t * 0.7) * 14.0
            sx = 212.0 - math.sin(t * 0.7) * 14.0
            ky = 395.0 + math.sin(t * 1.1) * 10.0
            sy = 395.0 + math.cos(t * 1.1) * 10.0
            base.draw_bone_fish(d, kx, ky, 0.92, 0.08, t * 3.8, 0.0, KAI_SPEC)
            base.draw_bone_fish(d, sx, sy, -0.92, 0.08, t * 3.8 + 1.0, 0.0, SORA_SPEC)
            h_txt, h_a, s_txt, s_a = (
                ("All night, they kept watch beneath a quiet moon.", base.smooth_window(t, 1.1, 2.1, 8.8, 10.0), None, 0.0)
                if t < 10.0 else
                ("Listening for the smallest heartbeat in the world.", base.smooth_window(t, 10.2, 11.2, 17.8, 19.0), "Tomorrow begins the finale.", base.smooth_window(t, 12.2, 13.1, 17.8, 19.0))
            )
            cta_a = base.smooth_window(t, 16.5, 17.4, 19.2, 20.0)

            def draw_watch(od):
                vol2.draw_sky_moon_and_stars(od, 245.0, 31.0, 12.0, t, sky_bg=b["bg_top"])
                vol2.draw_floating_paper_lantern(od, 160.0 + math.sin(t * 0.4) * 14.0, surface_wave_y(160.0, t) + 1.0, t, 0.0, 1.04)
                pulse = 0.75 + 0.25 * math.sin(t * 3.4)
                nx, ny = px(160.0), px(455.0)
                vol2.draw_glow_orb(od, nx, ny, 125.0 * pulse, (255, 226, 140), alpha=0.72 * pulse)
                od.ellipse((nx - 15, ny - 15, nx + 15, ny + 15), fill=(255, 248, 224, 245))
                vol2.draw_magic_fireflies(od, t, rgb=(255, 224, 138), count=16, allow_sky=True, seed=1919)

            return draw_episode_overlay(
                img, 19, "Before Dawn", t, dur, h_txt, h_a, s_txt, s_a,
                "Next: Ep 20 — Welcome, Little Light (Finale)", cta_a,
                magic_fn=draw_watch,
            )
        return (20.0, "lullaby_finale", 0.90, 0.95, True, False, [10.2], 12.4, fn)

    # EPISODE 20 (22s — GRAND FINALE: THE NEWBORN!)
    def fn20(t, dur):
        b = base.BIOMES["iwagumi"]
        img = base.get_base_backdrop("iwagumi")
        d = ImageDraw.Draw(img)
        base.draw_water_surface(d, "iwagumi", t)
        base.draw_ambient_particles(d, t, "iwagumi")
        base.draw_seaweeds(d, "iwagumi", t)

        hatch_t = 6.5
        if t < hatch_t:
            # Kai & Sora tenderly flanking the radiant pearl orb right before hatching
            kx = 104.0 + math.sin(t * 0.9) * 10.0
            sx = 216.0 - math.sin(t * 0.9) * 10.0
            ky = 405.0 + math.sin(t * 1.3) * 8.0
            sy = 405.0 + math.cos(t * 1.3) * 8.0
            base.draw_bone_fish(d, kx, ky, 0.94, 0.08, t * 4.2, 0.0, KAI_SPEC)
            base.draw_bone_fish(d, sx, sy, -0.94, 0.08, t * 4.2 + 1.0, 0.0, SORA_SPEC)
            lx, ly = 160.0, 448.0
        else:
            # LITTLE LUMI HATCHES! Family of 3 rises joyfully together into golden dawn!
            u = (t - hatch_t) / (dur - hatch_t)
            ease = 1.0 - (1.0 - u) ** 2
            lx = 160.0 + math.sin((t - hatch_t) * 0.85) * 44.0
            ly = 445.0 - ease * 175.0 + math.sin((t - hatch_t) * 1.8) * 12.0
            lvx = math.cos((t - hatch_t) * 0.85) * 38.0
            l_sc = math.tanh(lvx / 12.0)

            kx = lx - 48.0 + math.sin((t - hatch_t) * 0.65) * 18.0
            ky = ly + 36.0 + math.cos((t - hatch_t) * 1.2) * 12.0
            sx = lx + 48.0 + math.cos((t - hatch_t) * 0.65) * 18.0
            sy = ly + 32.0 + math.sin((t - hatch_t) * 1.2) * 12.0
            kvx = lvx + math.cos((t - hatch_t) * 0.65) * 12.0
            svx = lvx - math.sin((t - hatch_t) * 0.65) * 12.0

            base.draw_bone_fish(d, kx, ky, math.tanh(kvx / 13.5), -0.18 * (1.0 - u * 0.6), t * 4.8, 0.0, KAI_SPEC)
            base.draw_bone_fish(d, sx, sy, math.tanh(svx / 13.5), -0.18 * (1.0 - u * 0.6), t * 4.8 + 0.8, 0.0, SORA_SPEC)
            base.draw_bone_fish(d, lx, ly, l_sc, -0.22 * (1.0 - u * 0.5), t * 6.8, (1.0 - abs(l_sc)) * 4.5, LUMI_SPEC)

        def draw_finale_magic(od):
            vol2.draw_sky_moon_and_stars(od, 248.0, 30.0, 12.0, t, moon_rgb=(255, 244, 212), sky_bg=b["bg_top"])
            dawn_p = max(0.0, min(1.0, (t - hatch_t + 0.3) / 3.2))
            vol3.draw_dawn_beams(od, t, 0.25 + 0.75 * dawn_p, rgb=(255, 226, 146))
            if t < hatch_t:
                pulse = 0.72 + 0.28 * math.sin(t * 5.2)
                vol2.draw_glow_orb(od, px(160.0), px(448.0), 135.0 * pulse, (255, 232, 150), alpha=0.80 * pulse)
                od.ellipse((px(160.0) - 16, px(448.0) - 16, px(160.0) + 16, px(448.0) + 16), fill=(255, 252, 232, 250))
            else:
                # Radiant birth ring + golden halo following Little Lumi!
                if t <= hatch_t + 3.2:
                    bp = (t - hatch_t) / 3.2
                    br = px(14.0 + bp * 115.0)
                    ba = int(235 * (1.0 - bp))
                    od.ellipse((px(160.0) - br, px(448.0) - br * 0.55, px(160.0) + br, px(448.0) + br * 0.55), outline=(255, 234, 152, ba), width=5)
                vol2.draw_glow_orb(od, px(lx), px(ly), 105.0, (255, 234, 156), alpha=0.62)
            vol2.draw_magic_fireflies(od, t, rgb=(255, 228, 142), count=20, allow_sky=True, seed=2020)

        hook_txt, hook_a, sub_txt, sub_a = None, 0.0, None, 0.0
        if t < 6.4:
            hook_txt = "At first light, the smallest ripple stirred the water..."
            hook_a = base.smooth_window(t, 1.0, 2.0, 5.4, 6.4)
        elif t < 13.4:
            hook_txt = "And a brand-new life opened its eyes to the glow."
            hook_a = base.smooth_window(t, 6.8, 7.8, 12.2, 13.4)
            sub_txt = "Welcome to the present, little one."
            sub_a = base.smooth_window(t, 8.0, 9.0, 12.2, 13.4)
        else:
            hook_txt = "This is why we swim."
            hook_a = base.smooth_window(t, 13.8, 14.8, 20.2, 21.4)
            sub_txt = "To love, to connect, and to share the light."
            sub_a = base.smooth_window(t, 15.0, 16.0, 20.2, 21.4)

        cta_a = base.smooth_window(t, 17.5, 18.5, 21.1, 22.0)
        return draw_episode_overlay(
            img, 20, "Welcome, Little Light", t, dur, hook_txt, hook_a, sub_txt, sub_a,
            "Finding You  •  Episode 20 / 20  (Finale)", cta_a,
            magic_fn=draw_finale_magic,
        )

    return (22.0, "lullaby_finale", 0.95, 1.0, True, False, [6.5, 13.8], 11.4, fn20)


def render_single_episode(ep_num: int):
    dur, mood_key, cello_amt, celesta_amt, duet, rain, bloom_times, preview_t, frame_fn = build_episode_spec(ep_num)
    fname = f"episode_{ep_num:02d}.mp4"
    mp4_path = OUT_DIR / fname
    wav_path = OUT_DIR / f"episode_{ep_num:02d}.wav"

    synthesize_series_score(
        wav_path, dur, mood_key,
        cello_amount=cello_amt, celesta_amount=celesta_amt,
        duet=duet, rain=rain, bloom_times=bloom_times,
        seed=2000 + ep_num * 37,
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
            img.save(PREVIEW_DIR / f"episode_{ep_num:02d}.jpg", quality=88)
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
        episodes = list(range(1, 21))

    print(f"Rendering {len(episodes)} episodes of 'Finding You' into {OUT_DIR}...", flush=True)
    with concurrent.futures.ProcessPoolExecutor(max_workers=2) as pool:
        for res in pool.map(render_single_episode, episodes):
            print(f"  -> {res}", flush=True)
    print("ALL REQUESTED 'FINDING YOU' EPISODES GENERATED SUCCESSFULLY!", flush=True)


if __name__ == "__main__":
    main()
