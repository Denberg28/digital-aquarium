#!/usr/bin/env python3
"""
Generate Pixel Pond — 10-Episode Sequential Melancholy Series: "The Melancholy Tide"
Output: reels/melancholy_tide/episode_01.mp4 .. episode_10.mp4
Format: 1080x1920 (9:16), 30 FPS, H.264 (yuv420p) + 44.1 kHz stereo AAC

Audio Design (STRICTLY ZERO BACKGROUND MUSIC):
  Pure organic stereo deep-sea ocean waves (abyssal 35-130 Hz rolling swell +
  140-520 Hz receding shoreline foam wash + whisper-soft coastal mist),
  subtle nocturnal water droplets, and optional midnight rain in Episode 06.
  Zero piano, zero chords, zero melodic instruments.

Visual Design:
  Pure #000000 OLED Pixel Pond nocturnal atmosphere with drifting warm golden
  & pale-silver fireflies, crescent moon skies, solitary unhurried fish,
  paper lanterns, origami boat, animated Quill & Wave doodle card (Ep 08),
  poetic Serif typography, and silky fade-in/fade-out transitions.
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
surface_wave_y = base.surface_wave_y

OUT_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else SERIES_DIR
OUT_DIR.mkdir(parents=True, exist_ok=True)
PREVIEW_DIR = OUT_DIR / "previews"
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

# Poetic nocturnal Serif typography for contemplative literary mood
F_BADGE = base.load_font(base.SANS_BOLD, 25)
F_POEM = base.load_font(base.SERIF_REG, 48)
F_POEM_ITAL = base.load_font(base.SERIF_ITAL, 36)
F_CTA = base.load_font(base.SANS_BOLD, 32)

LONE_CYAN = ("sleek", hex_rgb(0x4EE8FF), hex_rgb(0x1C7FA8), hex_rgb(0xE8FFFF), 56.0, 20.0, 3)
LONE_KOI = ("koi", hex_rgb(0xFFF6EA), hex_rgb(0xE86A4A), hex_rgb(0xFFE0B2), 66.0, 22.0, 4)
LONE_ANGLER = ("angler", hex_rgb(0x52F0D8), hex_rgb(0x7C9BFF), hex_rgb(0xFFF2C2), 58.0, 21.0, 3)
LONE_EMBER = ("sleek", hex_rgb(0xFF985E), hex_rgb(0xD8683A), hex_rgb(0xFFF2E2), 52.0, 19.0, 3)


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

    # Independent stereo Gaussian sources shaped into 3 organic coastal wave bands
    wn_l = rng.standard_normal(n_samples)
    wn_r = rng.standard_normal(n_samples)
    fft_l = np.fft.rfft(wn_l)
    fft_r = np.fft.rfft(wn_r)

    # Band 1: Deep abyssal ocean rumble (30-135 Hz — warm enveloping chest-level calm)
    deep_filt = (1.0 / (1.0 + (freqs / 135.0) ** 2)) * (freqs / (freqs + 24.0))
    # Band 2: Silky receding shoreline foam wash (140-540 Hz)
    wash_filt = (1.0 / (1.0 + (freqs / 540.0) ** 2)) * (freqs / (freqs + 95.0))
    # Band 3: Whisper-soft coastal night air / fine sea mist (550-1900 Hz, ultra gentle)
    mist_filt = (1.0 / (1.0 + (freqs / 1850.0) ** 2)) * (freqs / (freqs + 480.0))

    deep_l = np.fft.irfft(fft_l * deep_filt, n=n_samples)
    deep_r = np.fft.irfft(fft_r * deep_filt, n=n_samples)
    wash_l = np.fft.irfft(fft_l * wash_filt, n=n_samples)
    wash_r = np.fft.irfft(fft_r * wash_filt, n=n_samples)
    mist_l = np.fft.irfft(fft_l * mist_filt, n=n_samples)
    mist_r = np.fft.irfft(fft_r * mist_filt, n=n_samples)

    for arr in (deep_l, deep_r, wash_l, wash_r, mist_l, mist_r):
        arr /= max(np.std(arr), 1e-6)

    # Organic asymmetrical stereo rolling ocean swells (left & right shore drift ~1.5s apart)
    ph_a_l = 2.0 * math.pi * (t_arr / swell_period_a + 0.12)
    ph_a_r = 2.0 * math.pi * (t_arr / swell_period_a + 0.27)
    ph_b = 2.0 * math.pi * (t_arr / swell_period_b + 0.45)

    swell_l = np.clip((0.5 - 0.5 * np.cos(ph_a_l)) * 0.68 + (0.5 - 0.5 * np.cos(ph_b)) * 0.32, 0.0, 1.0)
    swell_r = np.clip((0.5 - 0.5 * np.cos(ph_a_r)) * 0.68 + (0.5 - 0.5 * np.cos(ph_b)) * 0.32, 0.0, 1.0)

    # Gentle shore cresting curve (calm trough -> warm rolling crest -> long soft exhale)
    env_deep_l = 0.42 + 0.58 * (swell_l ** 1.15)
    env_deep_r = 0.42 + 0.58 * (swell_r ** 1.15)
    env_wash_l = 0.14 + 0.86 * (swell_l ** 1.75)
    env_wash_r = 0.14 + 0.86 * (swell_r ** 1.75)
    env_mist_l = 0.10 + 0.90 * (swell_l ** 2.15)
    env_mist_r = 0.10 + 0.90 * (swell_r ** 2.15)

    out_l = deep_l * 0.28 * env_deep_l + wash_l * 0.165 * env_wash_l + mist_l * 0.042 * env_mist_l
    out_r = deep_r * 0.28 * env_deep_r + wash_r * 0.165 * env_wash_r + mist_r * 0.042 * env_mist_r

    # Subtle organic water-surface droplet ripples (calming ASMR pond acoustics, non-musical)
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

    # Optional gentle nocturnal rain on dark water (Episode 06)
    if rain:
        rn_l = rng.standard_normal(n_samples)
        rn_r = rng.standard_normal(n_samples)
        rain_filt = (1.0 / (1.0 + (freqs / 2400.0) ** 2)) * (freqs / (freqs + 420.0))
        r_l = np.fft.irfft(np.fft.rfft(rn_l) * rain_filt, n=n_samples)
        r_r = np.fft.irfft(np.fft.rfft(rn_r) * rain_filt, n=n_samples)
        r_l /= max(np.std(r_l), 1e-6)
        r_r /= max(np.std(r_r), 1e-6)
        out_l += r_l * 0.075
        out_r += r_r * 0.075

    # Silky episode-to-episode ocean breath crossfade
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
# Melancholic Nocturne Overlay, Rich Firefly Field & Animated Quill Card
# ---------------------------------------------------------------------------
def draw_rich_fireflies(od, t, seed=1, gold_count=18, silver_count=8):
    # Warm golden-amber fireflies drifting softly above & beneath the dark water
    vol2.draw_magic_fireflies(od, t, rgb=(255, 218, 128), count=gold_count, allow_sky=True, seed=seed)
    # Pale moonlit silver-aqua fireflies drifting slower in the depths
    vol2.draw_magic_fireflies(od, t, rgb=(175, 228, 245), count=silver_count, allow_sky=True, seed=seed + 53)


def draw_nocturne_overlay(
    img,
    ep_num,
    ep_title,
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

    # Subtle Pixel Pond nocturne header pill
    badge_a = base.smooth_window(t, 0.45, 1.30, 4.4, 5.4)
    if badge_a > 0.02:
        label = f"PIXEL POND  •  EP {ep_num:02d} / 10  •  {ep_title.upper()}"
        bbox = od.textbbox((0, 0), label, font=F_BADGE)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        pw, ph = tw + 56, th + 24
        x0 = (W - pw) * 0.5
        y0 = 248
        od.rounded_rectangle(
            (x0, y0, x0 + pw, y0 + ph),
            radius=ph * 0.5,
            fill=(14, 16, 22, int(205 * badge_a)),
            outline=(198, 182, 146, int(125 * badge_a)),
            width=2,
        )
        od.text((x0 + 28, y0 + (ph - th) * 0.5 - 3), label, font=F_BADGE, fill=(232, 224, 206, int(232 * badge_a)))

    # Literary Serif reflection text (dynamic spacing — zero overlap)
    y_after = 410
    if poem_text and poem_alpha > 0.02:
        a = int(244 * poem_alpha)
        lines = base.wrap_lines(od, poem_text, F_POEM, W - 150)
        y = 355
        for ln in lines:
            base.draw_centered_text(od, y + 3, ln, F_POEM, (0, 0, 0, int(165 * poem_alpha)))
            base.draw_centered_text(od, y, ln, F_POEM, (242, 240, 234, a))
            y += 62
        y_after = y
    if echo_text and echo_alpha > 0.02:
        ey = max(475, y_after + 26)
        lines = base.wrap_lines(od, echo_text, F_POEM_ITAL, W - 170)
        for ln in lines:
            base.draw_centered_text(od, ey + 2, ln, F_POEM_ITAL, (0, 0, 0, int(145 * echo_alpha)))
            base.draw_centered_text(od, ey, ln, F_POEM_ITAL, (218, 210, 190, int(234 * echo_alpha)))
            ey += 48
    if cta_text and cta_alpha > 0.02:
        a = int(230 * cta_alpha)
        base.draw_centered_text(od, 1495 + 2, cta_text, F_CTA, (0, 0, 0, int(150 * cta_alpha)))
        base.draw_centered_text(od, 1495, cta_text, F_CTA, (226, 210, 174, a))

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
    card_w, card_h = 880, 860
    card_x0 = (W - card_w) // 2
    card_y0 = 475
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
    cy += 78

    # Animated Doodle Art: Glowing Quill Pen Writing Ripples Across Dark Water
    ax0, ay0, ax1, ay1 = card_x0 + pad, cy, card_x0 + card_w - pad, cy + 310
    od.rounded_rectangle((ax0, ay0, ax1, ay1), radius=28, fill=(9, 11, 16, a_bg), outline=(36, 42, 54, a_tx), width=2)
    acx, acy = (ax0 + ax1) * 0.5, (ay0 + ay1) * 0.5 + 12
    p = max(0.0, min(1.0, art_progress))
    ivory = (242, 234, 214, a_tx)
    gold = (246, 208, 128, a_tx)
    aqua = (128, 216, 232, a_tx)

    # Quill shaft & feather curve drawing stroke-by-stroke
    quill_pts = [
        (acx - 36, acy + 58),
        (acx - 14, acy + 18),
        (acx + 18, acy - 34),
        (acx + 56, acy - 84),
        (acx + 88, acy - 104),
    ]
    vane_pts = [
        (acx - 14, acy + 18),
        (acx - 24, acy - 26),
        (acx + 8, acy - 72),
        (acx + 56, acy - 98),
        (acx + 88, acy - 104),
        (acx + 68, acy - 54),
        (acx + 30, acy - 12),
        (acx - 14, acy + 18),
    ]
    n_q = max(0, int(len(quill_pts) * min(1.0, p / 0.45)))
    if n_q > 1:
        od.line(quill_pts[:n_q], fill=gold, width=5)
    if p > 0.30:
        n_v = max(0, int(len(vane_pts) * min(1.0, (p - 0.30) / 0.35)))
        if n_v > 1:
            od.line(vane_pts[:n_v], fill=ivory, width=4)

    # Glowing ink ripple lines flowing outward from the quill nib
    if p > 0.50:
        rp = min(1.0, (p - 0.50) / 0.42)
        wave_pts = []
        for i in range(int(36 * rp) + 1):
            u = i / 36.0
            wx = (acx - 190) + u * 380.0
            wy = acy + 62 + math.sin(u * 12.56) * 7.5
            wave_pts.append((wx, wy))
        if len(wave_pts) > 1:
            od.line(wave_pts, fill=aqua, width=4)
        for stx, sty, sr, sc in [(acx - 145, acy - 72, 11, gold), (acx + 148, acy - 52, 9, ivory)]:
            rr = sr * rp
            od.line((stx - rr, sty, stx + rr, sty), fill=sc, width=3)
            od.line((stx, sty - rr, stx, sty + rr), fill=sc, width=3)

    cy = ay1 + 32
    for ln in base.wrap_lines(od, body, base.F_CARD_BODY, card_w - pad * 2):
        od.text((card_x0 + pad, cy), ln, font=base.F_CARD_BODY, fill=(220, 224, 232, a_tx))
        cy += 50

    div_y = card_y1 - 112
    od.line((card_x0 + pad, div_y, card_x0 + card_w - pad, div_y), fill=(42, 48, 60, a_tx), width=2)
    sig_w = od.textbbox((0, 0), signature, font=base.F_CARD_SIG)[2]
    od.text((card_x0 + card_w - pad - sig_w, div_y + 24), signature, font=base.F_CARD_SIG, fill=parch)

    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")


# ---------------------------------------------------------------------------
# 10 Sequential Episodes — The Melancholy Tide
# ---------------------------------------------------------------------------
def build_episode(ep_num: int):
    # Returns (dur_sec, rain, droplet_rate, swell_a, swell_b, preview_t, frame_fn)

    if ep_num == 1:
        def fn(t, dur):
            b = base.BIOMES["abyssal"]
            img = base.get_base_backdrop("abyssal")
            d = ImageDraw.Draw(img)
            base.draw_water_surface(d, "abyssal", t)
            base.draw_ambient_particles(d, t, "abyssal")
            base.draw_seaweeds(d, "abyssal", t)
            f1 = base.smooth_fish_state(t, WORLD_W * 0.50, 82.0, 335.0, 42.0, 0.25, 0.3)
            base.draw_bone_fish(d, *f1, LONE_CYAN)
            p_txt, p_a, e_txt, e_a = (
                ("Socrates says the unexamined life is not worth living.", base.smooth_window(t, 1.3, 2.5, 9.5, 10.8),
                 "And yet at midnight, the water asks a quieter question...", base.smooth_window(t, 4.2, 5.4, 9.5, 10.8))
                if t < 10.8 else
                ("Listen closely to the tide before you answer.", base.smooth_window(t, 11.0, 12.1, 16.0, 17.2), None, 0.0)
            )
            cta_a = base.smooth_window(t, 14.4, 15.3, 17.1, 18.0)
            return draw_nocturne_overlay(
                img, 1, "The Examined Silence", t, dur, p_txt, p_a, e_txt, e_a,
                "Next: Ep 02 — The Unlived Life  •  Pixel Pond", cta_a,
                scene_fn=lambda od: (
                    vol2.draw_sky_moon_and_stars(od, 246.0, 31.0, 12.0, t, moon_rgb=(236, 232, 220), sky_bg=b["bg_top"]),
                    vol2.draw_moonlight_rays(od, t, ray_rgb=(125, 185, 230), strength=0.72),
                    draw_rich_fireflies(od, t, seed=301, gold_count=18, silver_count=9),
                ),
            )
        return (18.0, False, 0.45, 9.6, 15.1, 6.2, fn)

    if ep_num == 2:
        def fn(t, dur):
            b = base.BIOMES["iwagumi"]
            img = base.get_base_backdrop("iwagumi")
            d = ImageDraw.Draw(img)
            base.draw_water_surface(d, "iwagumi", t)
            base.draw_ambient_particles(d, t, "iwagumi")
            base.draw_seaweeds(d, "iwagumi", t)
            f1 = base.smooth_fish_state(t, WORLD_W * 0.50, 86.0, 345.0, 44.0, 0.26, 1.2)
            base.draw_bone_fish(d, *f1, LONE_CYAN)
            p_txt, p_a, e_txt, e_a = (
                ("I'd say the unlived life is not worth examining.", base.smooth_window(t, 1.3, 2.5, 9.6, 10.8),
                 "What use is a map of water you never dared to enter?", base.smooth_window(t, 4.4, 5.6, 9.6, 10.8))
                if t < 10.8 else
                ("Step away from the glass. Feel the depth.", base.smooth_window(t, 11.0, 12.1, 16.0, 17.2), None, 0.0)
            )
            cta_a = base.smooth_window(t, 14.4, 15.3, 17.1, 18.0)
            return draw_nocturne_overlay(
                img, 2, "The Unlived Life", t, dur, p_txt, p_a, e_txt, e_a,
                "Next: Ep 03 — Paying Attention  •  Pixel Pond", cta_a,
                scene_fn=lambda od: (
                    vol2.draw_sky_moon_and_stars(od, 74.0, 31.0, 11.5, t, moon_rgb=(242, 232, 206), sky_bg=b["bg_top"]),
                    vol2.draw_moonlight_rays(od, t, ray_rgb=(110, 200, 225), strength=0.68),
                    draw_rich_fireflies(od, t, seed=302, gold_count=20, silver_count=8),
                ),
            )
        return (18.0, False, 0.55, 10.1, 16.0, 6.4, fn)

    if ep_num == 3:
        def fn(t, dur):
            b = base.BIOMES["bamboo"]
            img = base.get_base_backdrop("bamboo")
            d = ImageDraw.Draw(img)
            base.draw_water_surface(d, "bamboo", t)
            base.draw_ambient_particles(d, t, "bamboo")
            base.draw_seaweeds(d, "bamboo", t)
            base.draw_seahorse(d, 236.0 - t * 4.2, 375.0 + math.sin(t * 1.3) * 10.0, -1, t * 1.9)
            f1 = base.smooth_fish_state(t, WORLD_W * 0.48, 80.0, 295.0, 42.0, 0.25, 0.5)
            base.draw_bone_fish(d, *f1, LONE_CYAN)
            p_txt, p_a, e_txt, e_a = (
                ("But of course, no life goes unlived if we are paying attention.", base.smooth_window(t, 1.3, 2.5, 9.8, 11.0),
                 "Every ripple, every breath, every quiet glow counts.", base.smooth_window(t, 4.6, 5.8, 9.8, 11.0))
                if t < 11.0 else
                ("Notice the fireflies drifting above the dark.", base.smooth_window(t, 11.2, 12.3, 16.0, 17.2), None, 0.0)
            )
            cta_a = base.smooth_window(t, 14.4, 15.3, 17.1, 18.0)
            return draw_nocturne_overlay(
                img, 3, "Paying Attention", t, dur, p_txt, p_a, e_txt, e_a,
                "Next: Ep 04 — The Fact of Existence  •  Pixel Pond", cta_a,
                scene_fn=lambda od: (
                    vol2.draw_sky_moon_and_stars(od, 242.0, 31.0, 11.5, t, moon_rgb=(232, 245, 236), sky_bg=b["bg_top"]),
                    vol2.draw_moonlight_rays(od, t, ray_rgb=(130, 230, 200), strength=0.68),
                    draw_rich_fireflies(od, t, seed=303, gold_count=20, silver_count=10),
                ),
            )
        return (18.0, False, 0.50, 9.8, 14.8, 6.8, fn)

    if ep_num == 4:
        def fn(t, dur):
            b = base.BIOMES["abyssal"]
            img = base.get_base_backdrop("abyssal")
            d = ImageDraw.Draw(img)
            base.draw_water_surface(d, "abyssal", t)
            base.draw_ambient_particles(d, t, "abyssal")
            base.draw_seaweeds(d, "abyssal", t)
            base.draw_moon_jelly(d, 76.0 + t * 8.2, 225.0 + math.sin(t * 1.0) * 14.0, t * 2.0)
            f1 = base.smooth_fish_state(t, WORLD_W * 0.52, 82.0, 365.0, 44.0, 0.24, 2.2)
            base.draw_bone_fish(d, *f1, LONE_CYAN)
            p_txt, p_a, e_txt, e_a = (
                ("I still find the fact of existence unbelievable...", base.smooth_window(t, 1.3, 2.5, 9.6, 10.8),
                 "That out of endless dark, anything breathes or glows at all.", base.smooth_window(t, 4.4, 5.6, 9.6, 10.8))
                if t < 10.8 else
                ("And still the ocean keeps moving.", base.smooth_window(t, 11.0, 12.1, 16.0, 17.2), None, 0.0)
            )
            cta_a = base.smooth_window(t, 14.4, 15.3, 17.1, 18.0)
            return draw_nocturne_overlay(
                img, 4, "Fact of Existence", t, dur, p_txt, p_a, e_txt, e_a,
                "Next: Ep 05 — More Unbelievable Yet  •  Pixel Pond", cta_a,
                scene_fn=lambda od: (
                    vol2.draw_sky_moon_and_stars(od, 160.0, 30.0, 12.5, t, moon_rgb=(218, 232, 250), sky_bg=b["bg_top"]),
                    vol2.draw_moonlight_rays(od, t, ray_rgb=(135, 195, 255), strength=0.92),
                    draw_rich_fireflies(od, t, seed=304, gold_count=18, silver_count=12),
                ),
            )
        return (18.0, False, 0.40, 10.4, 16.2, 6.4, fn)

    if ep_num == 5:
        def fn(t, dur):
            b = base.BIOMES["koi"]
            img = base.get_base_backdrop("koi")
            d = ImageDraw.Draw(img)
            base.draw_water_surface(d, "koi", t)
            base.draw_ambient_particles(d, t, "koi")
            base.draw_seaweeds(d, "koi", t)
            f1 = base.smooth_fish_state(t, WORLD_W * 0.50, 86.0, 340.0, 44.0, 0.25, 0.8)
            base.draw_bone_fish(d, *f1, LONE_KOI)
            p_txt, p_a, e_txt, e_a = (
                ("...and my own existence more unbelievable yet.", base.smooth_window(t, 1.3, 2.5, 10.2, 11.5),
                 "Here, tonight, watching light tremble on dark water.", base.smooth_window(t, 4.8, 6.0, 10.2, 11.5))
                if t < 11.5 else
                ("One quiet witness beneath an infinite sky.", base.smooth_window(t, 11.7, 12.8, 17.8, 19.0), None, 0.0)
            )
            cta_a = base.smooth_window(t, 16.2, 17.1, 19.0, 20.0)
            return draw_nocturne_overlay(
                img, 5, "More Unbelievable Yet", t, dur, p_txt, p_a, e_txt, e_a,
                "Next: Ep 06 — When Things Aren't Great  •  Pixel Pond", cta_a,
                scene_fn=lambda od: (
                    vol2.draw_sky_moon_and_stars(od, 250.0, 31.0, 12.0, t, sky_bg=b["bg_top"]),
                    vol2.draw_floating_paper_lantern(od, 108.0 + t * 4.5, surface_wave_y(108.0 + t * 4.5, t) + 1.0, t, 0.4, 1.02),
                    draw_rich_fireflies(od, t, seed=305, gold_count=22, silver_count=8),
                ),
            )
        return (20.0, False, 0.48, 9.9, 15.6, 7.2, fn)

    if ep_num == 6:
        def fn(t, dur):
            img = base.get_base_backdrop("amazon")
            d = ImageDraw.Draw(img)
            base.draw_water_surface(d, "amazon", t)
            base.draw_ambient_particles(d, t, "amazon")
            base.draw_seaweeds(d, "amazon", t)
            f1 = base.smooth_fish_state(t, WORLD_W * 0.50, 72.0, 360.0, 36.0, 0.24, 1.4)
            base.draw_bone_fish(d, *f1, LONE_EMBER)
            p_txt, p_a, e_txt, e_a = (
                ("I remind myself of that when things aren't going so great.", base.smooth_window(t, 1.3, 2.5, 10.2, 11.5),
                 "Even on the heaviest nights, being here is still a miracle.", base.smooth_window(t, 4.8, 6.0, 10.2, 11.5))
                if t < 11.5 else
                ("Let the rain fall. Let the fireflies stay.", base.smooth_window(t, 11.7, 12.8, 17.8, 19.0), None, 0.0)
            )
            cta_a = base.smooth_window(t, 16.2, 17.1, 19.0, 20.0)
            return draw_nocturne_overlay(
                img, 6, "Heavy Nights", t, dur, p_txt, p_a, e_txt, e_a,
                "Next: Ep 07 — Refusing the Dark  •  Pixel Pond", cta_a,
                scene_fn=lambda od: (
                    vol2.draw_midnight_rain(od, t, rain_rgb=(202, 218, 232), ripple_rgb=(255, 206, 130)),
                    draw_rich_fireflies(od, t, seed=306, gold_count=20, silver_count=8),
                ),
            )
        return (20.0, True, 0.85, 9.4, 14.5, 7.4, fn)

    if ep_num == 7:
        def fn(t, dur):
            b = base.BIOMES["abyssal"]
            img = base.get_base_backdrop("abyssal")
            d = ImageDraw.Draw(img)
            base.draw_water_surface(d, "abyssal", t)
            base.draw_ambient_particles(d, t, "abyssal")
            base.draw_seaweeds(d, "abyssal", t)
            ax, ay, a_sc, a_p, a_sw, a_tb = base.smooth_fish_state(t, WORLD_W * 0.50, 84.0, 330.0, 44.0, 0.25, 0.2)
            base.draw_bone_fish(d, ax, ay, a_sc, a_p, a_sw, a_tb, LONE_ANGLER)
            eff_d = a_sc if abs(a_sc) >= 0.14 else (0.14 if a_sc >= 0 else -0.14)
            lx, ly = ax + eff_d * 39.0, ay - 4.0
            p_txt, p_a, e_txt, e_a = (
                ("My guess is our imagination doesn't believe in death.", base.smooth_window(t, 1.3, 2.5, 9.6, 10.8),
                 "It keeps building lanterns long after the sun has gone.", base.smooth_window(t, 4.4, 5.6, 9.6, 10.8))
                if t < 10.8 else
                ("And refuses to surrender its quiet wonder.", base.smooth_window(t, 11.0, 12.1, 16.0, 17.2), None, 0.0)
            )
            cta_a = base.smooth_window(t, 14.4, 15.3, 17.1, 18.0)
            return draw_nocturne_overlay(
                img, 7, "Refusing the Dark", t, dur, p_txt, p_a, e_txt, e_a,
                "Next: Ep 08 — Defying Extinction  •  Pixel Pond", cta_a,
                scene_fn=lambda od: (
                    vol2.draw_sky_moon_and_stars(od, 246.0, 31.0, 12.0, t, moon_rgb=(218, 236, 255), sky_bg=b["bg_top"]),
                    vol2.draw_glow_orb(od, px(lx), px(ly), 135.0, (128, 252, 232), alpha=0.58),
                    vol2.draw_glow_orb(od, px(lx), px(ly), 60.0, (255, 240, 182), alpha=0.78),
                    draw_rich_fireflies(od, t, seed=307, gold_count=20, silver_count=10),
                ),
            )
        return (18.0, False, 0.42, 10.2, 15.8, 6.5, fn)

    if ep_num == 8:
        def fn(t, dur):
            b = base.BIOMES["iwagumi"]
            img = base.get_base_backdrop("iwagumi")
            d = ImageDraw.Draw(img)
            base.draw_water_surface(d, "iwagumi", t)
            base.draw_ambient_particles(d, t, "iwagumi")
            base.draw_seaweeds(d, "iwagumi", t)
            if t < 4.9:
                bx = 46.0 + t * 22.0
                base.draw_floating_bottle(d, bx, surface_wave_y(bx, t) + 1.8, math.sin(t * 1.5) * 0.12 - 0.06, 1, t * 2.0, b["surf_line"])
            f1 = base.smooth_fish_state(t, WORLD_W * 0.50, 86.0, 330.0, 44.0, 0.27, 0.7)
            base.draw_bone_fish(d, *f1, LONE_CYAN)
            card_a = base.smooth_window(t, 5.0, 6.1, 15.8, 16.9)
            art_p = max(0.0, min(1.0, (t - 5.6) / 5.4))
            img = draw_quill_bottle_card(
                img, card_a, "Ink on Dark Water",
                "I say that because writing seems to me one way our imagination defies our inevitable extinction.",
                "— Notes beside dark water", art_p,
            )
            p_a = base.smooth_window(t, 1.1, 2.1, 4.2, 5.0)
            cta_a = base.smooth_window(t, 16.6, 17.5, 19.1, 20.0)
            return draw_nocturne_overlay(
                img, 8, "Defying Extinction", t, dur,
                "A bottle drifted in carrying a midnight thought...", p_a,
                cta_text="Next: Ep 09 — The Height of the Slabs  •  Pixel Pond", cta_alpha=cta_a,
                scene_fn=lambda od: draw_rich_fireflies(od, t, seed=308, gold_count=18, silver_count=8),
            )
        return (20.0, False, 0.55, 9.7, 15.2, 11.8, fn)

    if ep_num == 9:
        def fn(t, dur):
            b = base.BIOMES["coral"]
            img = base.get_base_backdrop("coral")
            d = ImageDraw.Draw(img)
            base.draw_water_surface(d, "coral", t)
            base.draw_ambient_particles(d, t, "coral")
            base.draw_seaweeds(d, "coral", t)
            # Graceful dive from high near surface downward into deep luminous calm
            u = min(1.0, max(0.0, (t - 1.5) / 14.0))
            ease = u * u * (3.0 - 2.0 * u)
            dx = 68.0 + ease * 175.0 + math.sin(t * 0.9) * 14.0
            dy = 155.0 + ease * 215.0 + math.sin(t * 1.3) * 10.0
            base.draw_bone_fish(d, dx, dy, 0.92, 0.24 * (1.0 - u * 0.7), t * 4.5, 0.0, LONE_CYAN)
            base.draw_sea_turtle(d, 275.0 - t * 11.5, 250.0 + math.sin(t * 1.1) * 12.0, -1, t * 2.0)
            p_txt, p_a, e_txt, e_a = (
                ("Whatever made me dive from the height of the slabs then, before I read my book...", base.smooth_window(t, 1.3, 2.5, 10.6, 11.8),
                 "That wild, quiet hunger to feel the water close around me...", base.smooth_window(t, 5.2, 6.4, 10.6, 11.8))
                if t < 11.8 else
                ("Still lives inside every word I leave behind.", base.smooth_window(t, 12.0, 13.1, 17.8, 19.0), None, 0.0)
            )
            cta_a = base.smooth_window(t, 16.2, 17.1, 19.0, 20.0)
            return draw_nocturne_overlay(
                img, 9, "The Height of the Slabs", t, dur, p_txt, p_a, e_txt, e_a,
                "Next: Ep 10 — Makes Me Want to Write Now (Finale)", cta_a,
                scene_fn=lambda od: (
                    vol2.draw_sky_moon_and_stars(od, 245.0, 31.0, 12.0, t, sky_bg=b["bg_top"]),
                    vol2.draw_origami_paper_boat(od, 52.0 + t * 10.5, surface_wave_y(52.0 + t * 10.5, t) + 1.0, math.sin(t * 1.5) * 0.10, t, 1.08),
                    vol2.draw_moonlight_rays(od, t, ray_rgb=(115, 215, 235), strength=0.78),
                    draw_rich_fireflies(od, t, seed=309, gold_count=20, silver_count=10),
                ),
            )
        return (20.0, False, 0.50, 9.5, 14.9, 7.6, fn)

    # EPISODE 10 (22s — FINALE)
    def fn10(t, dur):
        b = base.BIOMES["koi"]
        img = base.get_base_backdrop("koi")
        d = ImageDraw.Draw(img)
        base.draw_water_surface(d, "koi", t)
        base.draw_ambient_particles(d, t, "koi")
        base.draw_seaweeds(d, "koi", t)
        bx = WORLD_W - 35.0 - t * 10.5
        base.draw_floating_bottle(d, bx, surface_wave_y(bx, t) + 1.8, math.sin(t * 1.5) * 0.12 + 0.08, -1, t * 2.0, b["surf_line"])
        f1 = base.smooth_fish_state(t, WORLD_W * 0.50, 86.0, 310.0, 44.0, 0.26, 0.4)
        f2 = base.smooth_fish_state(t, WORLD_W * 0.50, 82.0, 395.0, 38.0, 0.23, 3.2)
        base.draw_bone_fish(d, *f1, LONE_CYAN)
        base.draw_bone_fish(d, *f2, LONE_EMBER)

        p_txt, p_a, e_txt, e_a = None, 0.0, None, 0.0
        if t < 7.6:
            p_txt = "...makes me want to write now."
            p_a = base.smooth_window(t, 1.2, 2.4, 6.4, 7.6)
            e_txt = "Not to escape the dark — but to answer it."
            e_a = base.smooth_window(t, 3.0, 4.2, 6.4, 7.6)
        elif t < 14.8:
            p_txt = "To leave a small warm light on the water before the tide moves on."
            p_a = base.smooth_window(t, 7.8, 9.0, 13.6, 14.8)
        else:
            p_txt = "Pay attention. Dive in."
            p_a = base.smooth_window(t, 15.0, 16.2, 20.2, 21.3)
            e_txt = "You are impossibly alive."
            e_a = base.smooth_window(t, 16.2, 17.3, 20.2, 21.3)

        cta_a = base.smooth_window(t, 17.4, 18.4, 21.0, 22.0)
        return draw_nocturne_overlay(
            img, 10, "Makes Me Want to Write Now", t, dur, p_txt, p_a, e_txt, e_a,
            "Pixel Pond  •  The Melancholy Tide  (10 / 10)", cta_a,
            scene_fn=lambda od: (
                vol2.draw_sky_moon_and_stars(od, 246.0, 30.0, 12.5, t, moon_rgb=(252, 240, 212), sky_bg=b["bg_top"]),
                vol2.draw_moonlight_rays(od, t, ray_rgb=(255, 224, 152), strength=0.70),
                vol2.draw_floating_paper_lantern(od, 62.0 + t * 4.8, surface_wave_y(62.0 + t * 4.8, t) + 1.0, t, 0.2, 1.04),
                draw_rich_fireflies(od, t, seed=310, gold_count=24, silver_count=12),
            ),
        )
    return (22.0, False, 0.45, 10.0, 15.8, 18.8, fn10)


def render_episode(ep_num: int):
    dur, rain, drop_rate, sw_a, sw_b, preview_t, frame_fn = build_episode(ep_num)
    fname = f"episode_{ep_num:02d}.mp4"
    mp4_path = OUT_DIR / fname
    wav_path = OUT_DIR / f"episode_{ep_num:02d}.wav"

    synthesize_pure_ocean_waves(
        wav_path, dur, rain=rain, droplet_rate=drop_rate,
        swell_period_a=sw_a, swell_period_b=sw_b, seed=3000 + ep_num * 41,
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
        episodes = list(range(1, 11))

    print(f"Rendering {len(episodes)} episodes of Pixel Pond — The Melancholy Tide into {OUT_DIR}...", flush=True)
    with concurrent.futures.ProcessPoolExecutor(max_workers=2) as pool:
        for res in pool.map(render_episode, episodes):
            print(f"  -> {res}", flush=True)
    print("ALL 10 MELANCHOLY TIDE EPISODES GENERATED SUCCESSFULLY!", flush=True)


if __name__ == "__main__":
    main()
