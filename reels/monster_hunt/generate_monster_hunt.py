#!/usr/bin/env python3
"""
Pixel Bone — 5-Episode Monster-Hunting Action Anthology:
"Blades of the Night"

Generates 5 HD vertical 9:16 (1080x1920, 30 fps) MP4 action episodes with stereo 48 kHz
synthesized heroic drums, steel sword clashes, parry sparks, monster roars, and victory
harp chords, plus preview JPG frames for visual QA.

Episodes:
  01. The Thornback Slime  (Whispering Pines)    — Shield parry + dash slash + plunging finisher
  02. The Hollow Wraith    (Misty Lake)          — Dodge-roll under scythe + owl dive + cross-slash
  03. The Crag Golem       (Ruined Arch)         — Leap over magma wave + wolf flank + sunfire uppercut
  04. The Abyssal Serpent  (Birch Lantern Woods) — Lightning shield deflection + parry + crescent sever
  05. The Ashen Wyvern     (Starlight Ridge)     — Dragonfire roll + owl/wolf combo + starfall finisher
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
# Output & Video Configuration
# ---------------------------------------------------------------------------
OUT_DIR = Path(__file__).resolve().parent
PREVIEW_DIR = OUT_DIR / "previews"
W, H = 1080, 1920
FPS = 30
SR = 48000

SCALE = W / 320.0  # 3.375 px per world unit
WORLD_W = 320.0
WORLD_H = H / SCALE  # 568.8889

FONT_SERIF_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
FONT_SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
FONT_SANS_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def px(x: float) -> float:
    return x * SCALE


def py(y: float) -> float:
    return y * SCALE


def ps(s: float) -> float:
    return s * SCALE


def lerp(a: float, b: float, u: float) -> float:
    return a + (b - a) * u


def clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


def smoothstep(u: float) -> float:
    u = clamp(u, 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def quad_pts(p0, p1, p2, steps: int = 16) -> List[Tuple[float, float]]:
    pts = []
    for i in range(steps + 1):
        t = i / steps
        mt = 1.0 - t
        x = mt * mt * p0[0] + 2.0 * mt * t * p1[0] + t * t * p2[0]
        y = mt * mt * p0[1] + 2.0 * mt * t * p1[1] + t * t * p2[1]
        pts.append((x, y))
    return pts


def draw_quad(draw: ImageDraw.ImageDraw, p0, p1, p2, color, width: float, steps: int = 16):
    pts = quad_pts(p0, p1, p2, steps)
    draw.line(pts, fill=color, width=max(1, int(round(width))), joint="curve")


def rgba(rgb: Tuple[int, int, int], a: float) -> Tuple[int, int, int, int]:
    return (rgb[0], rgb[1], rgb[2], int(clamp(a, 0.0, 255.0)))


# ---------------------------------------------------------------------------
# Episode Definitions — 5 Monster Boss Encounters
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class EpisodeSpec:
    num: int
    slug: str
    title: str
    boss_name: str
    biome: str
    duration: float
    sky_top: Tuple[int, int, int]
    moon_col: Tuple[int, int, int]
    accent_main: Tuple[int, int, int]
    accent_bright: Tuple[int, int, int]
    fire_outer: Tuple[int, int, int]
    fire_inner: Tuple[int, int, int]
    ground_col: Tuple[int, int, int]
    hit_times: Tuple[float, float]       # (mid_hit_t, finisher_t)
    parry_times: Tuple[float, ...]       # shield parry / clang SFX timestamps
    roar_times: Tuple[float, ...]        # monster roar/screech timestamps
    captions: List[Tuple[float, float, str]]
    melody_notes: List[Tuple[float, float, float]]
    preview_t: float


EPISODES: List[EpisodeSpec] = [
    EpisodeSpec(
        num=1,
        slug="episode_01_the_thornback_slime",
        title="The Thornback Slime",
        boss_name="THORNBACK SLIME",
        biome="WHISPERING_PINES",
        duration=19.0,
        sky_top=(10, 28, 36),
        moon_col=(226, 248, 240),
        accent_main=(74, 232, 152),
        accent_bright=(188, 255, 214),
        fire_outer=(238, 122, 46),
        fire_inner=(255, 224, 134),
        ground_col=(34, 62, 52),
        hit_times=(8.6, 12.8),
        parry_times=(4.5, 5.4, 6.2),
        roar_times=(1.8, 10.6),
        captions=[
            (0.9, 4.0, "Something stirred beneath\nthe pine roots."),
            (7.4, 11.4, "Raise the shield —\nthen strike like ember."),
            (14.5, 18.4, "The clearing is quiet again."),
        ],
        # Brisk heroic D-Dorian battle motif + warm victory resolve
        melody_notes=[
            (0.5, 293.66, 0.8), (1.1, 349.23, 0.7), (1.7, 440.00, 0.9), (2.5, 392.00, 0.8),
            (3.4, 440.00, 0.7), (4.0, 523.25, 0.7), (4.6, 587.33, 0.9), (5.5, 523.25, 0.8),
            (6.4, 440.00, 0.7), (7.1, 523.25, 0.6), (7.7, 587.33, 0.8), (8.4, 659.25, 1.0),
            (9.4, 587.33, 0.8), (10.2, 523.25, 0.7), (11.0, 587.33, 0.8), (11.8, 659.25, 0.9),
            (12.6, 880.00, 1.4), (14.4, 587.33, 1.3), (15.3, 659.25, 1.4), (16.2, 739.99, 1.6),
            (17.1, 880.00, 2.0),
        ],
        preview_t=8.55,
    ),
    EpisodeSpec(
        num=2,
        slug="episode_02_the_hollow_wraith",
        title="The Hollow Wraith",
        boss_name="HOLLOW WRAITH",
        biome="MISTY_LAKE",
        duration=19.0,
        sky_top=(12, 24, 52),
        moon_col=(214, 242, 255),
        accent_main=(78, 214, 246),
        accent_bright=(206, 248, 255),
        fire_outer=(240, 112, 56),
        fire_inner=(255, 224, 142),
        ground_col=(36, 56, 74),
        hit_times=(9.4, 12.6),
        parry_times=(5.0, 9.2),
        roar_times=(1.6, 10.6),
        captions=[
            (0.9, 4.0, "Cold mist rose from the lake,\ncarrying a phantom blade."),
            (7.4, 11.4, "Slip beneath the scythe —\nanswer with fire."),
            (14.5, 18.4, "Only moonlight remains\non the water."),
        ],
        # Haunting swift E-minor combat melody
        melody_notes=[
            (0.6, 329.63, 0.8), (1.2, 392.00, 0.8), (1.9, 493.88, 0.9), (2.8, 440.00, 0.8),
            (3.7, 392.00, 0.7), (4.4, 493.88, 0.7), (5.1, 587.33, 0.8), (5.9, 659.25, 1.0),
            (7.0, 587.33, 0.7), (7.8, 493.88, 0.7), (8.5, 659.25, 0.8), (9.3, 739.99, 0.9),
            (10.3, 659.25, 0.8), (11.1, 739.99, 0.8), (11.9, 783.99, 0.9), (12.6, 987.77, 1.5),
            (14.5, 659.25, 1.4), (15.4, 783.99, 1.5), (16.4, 987.77, 2.2),
        ],
        preview_t=9.35,
    ),
    EpisodeSpec(
        num=3,
        slug="episode_03_the_crag_golem",
        title="The Crag Golem",
        boss_name="CRAG GOLEM",
        biome="RUINED_ARCH",
        duration=20.0,
        sky_top=(34, 16, 24),
        moon_col=(255, 232, 206),
        accent_main=(255, 112, 48),
        accent_bright=(255, 224, 134),
        fire_outer=(248, 108, 38),
        fire_inner=(255, 226, 138),
        ground_col=(64, 44, 42),
        hit_times=(9.8, 13.4),
        parry_times=(5.3, 13.4),
        roar_times=(2.0, 5.1, 11.2),
        captions=[
            (0.9, 4.2, "Ancient stone awakened\nin the ruined arch."),
            (7.6, 12.0, "Outrun the quake —\naim straight for the core."),
            (15.2, 19.2, "Even mountains yield\nto a steady heart."),
        ],
        # Heavy pounding C-minor epic theme
        melody_notes=[
            (0.5, 261.63, 0.9), (1.3, 311.13, 0.8), (2.1, 392.00, 1.0), (3.1, 349.23, 0.8),
            (4.0, 392.00, 0.8), (4.8, 466.16, 0.8), (5.6, 523.25, 0.9), (6.6, 466.16, 0.8),
            (7.5, 392.00, 0.8), (8.4, 523.25, 0.8), (9.2, 587.33, 0.9), (10.0, 622.25, 1.0),
            (11.0, 587.33, 0.8), (11.8, 523.25, 0.8), (12.6, 622.25, 0.9), (13.4, 783.99, 1.5),
            (15.2, 523.25, 1.4), (16.1, 659.25, 1.5), (17.1, 783.99, 2.2),
        ],
        preview_t=9.72,
    ),
    EpisodeSpec(
        num=4,
        slug="episode_04_the_abyssal_serpent",
        title="The Abyssal Serpent",
        boss_name="ABYSSAL SERPENT",
        biome="BIRCH_LANTERN",
        duration=20.0,
        sky_top=(26, 14, 48),
        moon_col=(240, 224, 255),
        accent_main=(188, 108, 255),
        accent_bright=(238, 198, 255),
        fire_outer=(244, 134, 58),
        fire_inner=(255, 230, 152),
        ground_col=(52, 42, 66),
        hit_times=(10.0, 13.6),
        parry_times=(5.3, 6.2, 9.9),
        roar_times=(1.8, 4.9, 11.4),
        captions=[
            (0.9, 4.2, "Violet lightning coiled\nbetween the lantern trees."),
            (5.0, 10.6, "Turn the storm aside —\ncarve through the dark."),
            (15.2, 19.2, "The lanterns sway in peace."),
        ],
        # Electric swift A-minor serpent duel
        melody_notes=[
            (0.5, 440.00, 0.7), (1.1, 523.25, 0.7), (1.7, 587.33, 0.8), (2.4, 659.25, 0.9),
            (3.3, 587.33, 0.7), (4.0, 523.25, 0.7), (4.7, 659.25, 0.8), (5.5, 783.99, 0.9),
            (6.5, 659.25, 0.7), (7.3, 587.33, 0.7), (8.1, 659.25, 0.8), (8.9, 783.99, 0.8),
            (9.8, 880.00, 1.0), (10.9, 783.99, 0.8), (11.8, 880.00, 0.8), (12.7, 987.77, 0.9),
            (13.6, 1046.50, 1.5), (15.4, 659.25, 1.3), (16.3, 783.99, 1.4), (17.2, 880.00, 2.2),
        ],
        preview_t=5.8,
    ),
    EpisodeSpec(
        num=5,
        slug="episode_05_the_ashen_wyvern",
        title="The Ashen Wyvern",
        boss_name="ASHEN WYVERN",
        biome="STARLIGHT_RIDGE",
        duration=22.0,
        sky_top=(28, 12, 34),
        moon_col=(255, 240, 224),
        accent_main=(255, 78, 72),
        accent_bright=(255, 214, 146),
        fire_outer=(248, 114, 46),
        fire_inner=(255, 232, 152),
        ground_col=(56, 38, 52),
        hit_times=(11.1, 14.5),
        parry_times=(9.6, 11.0, 14.5),
        roar_times=(1.8, 5.0, 12.2),
        captions=[
            (0.9, 4.4, "At the highest ridge,\nthe sky itself breathed fire."),
            (8.2, 14.8, "Side by side — steel,\nwing, fang, and starlight."),
            (16.8, 21.2, "Dawn belongs to the brave."),
        ],
        # Climactic heroic D-minor -> D-major triumphant finale
        melody_notes=[
            (0.5, 293.66, 0.8), (1.1, 440.00, 0.8), (1.8, 523.25, 0.9), (2.6, 587.33, 1.0),
            (3.6, 523.25, 0.8), (4.4, 440.00, 0.8), (5.2, 587.33, 0.8), (6.0, 659.25, 0.9),
            (7.0, 698.46, 0.9), (7.9, 659.25, 0.8), (8.7, 587.33, 0.8), (9.5, 659.25, 0.8),
            (10.3, 783.99, 0.9), (11.1, 880.00, 1.0), (12.2, 783.99, 0.8), (13.0, 880.00, 0.9),
            (13.8, 1046.50, 0.9), (14.5, 1174.66, 1.8),
            (16.6, 587.33, 1.4), (17.5, 739.99, 1.4), (18.4, 880.00, 1.6), (19.3, 1174.66, 2.4),
        ],
        preview_t=14.42,
    ),
]


# ---------------------------------------------------------------------------
# Procedural Stereo 48 kHz Heroic Combat Audio Engine
# ---------------------------------------------------------------------------
def synthesize_episode_audio(ep: EpisodeSpec, wav_path: Path) -> None:
    rng = np.random.default_rng(700 + ep.num * 53)
    n = int(round(ep.duration * SR))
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
        gl = gain * (0.5 * (1.0 - pan)) ** 0.5 * 1.414
        gr = gain * (0.5 * (1.0 + pan)) ** 0.5 * 1.414
        chunk = sig[s0 : s0 + length]
        left[d0 : d0 + length] += chunk * gl
        right[d0 : d0 + length] += chunk * gr

    # 1. Atmospheric nocturnal wind & low tension drone (softens after boss defeat)
    fin_t = ep.hit_times[1]
    noise = rng.standard_normal(n)
    # Simple low-pass moving average for wind & fire rumble
    k_wind = np.ones(64) / 64.0
    wind_sig = np.convolve(noise, k_wind, mode="same")
    tension_env = np.clip(1.0 - (t - fin_t) / 2.0, 0.25, 1.0)
    drone_f = [73.42, 82.41, 65.41, 110.0, 73.42][ep.num - 1]
    drone = (
        0.045 * np.sin(2 * np.pi * drone_f * t)
        + 0.025 * np.sin(2 * np.pi * drone_f * 1.5 * t)
    ) * tension_env
    left += wind_sig * 0.06 + drone
    right += np.roll(wind_sig, 900) * 0.06 + drone

    # 2. Driving Taiko / Frame War-Drums during active combat (t=0.4 .. fin_t)
    beat_dt = 0.42 if ep.num != 3 else 0.48
    bt = 0.45
    bi = 0
    while bt < fin_t - 0.15:
        d_len = int(0.32 * SR)
        dt = np.arange(d_len) / SR
        is_accent = (bi % 4 == 0)
        f0 = 96.0 if is_accent else 128.0
        f_env = f0 * np.exp(-dt * 12.0) + (42.0 if is_accent else 58.0)
        phase = 2.0 * np.pi * np.cumsum(f_env) / SR
        drum = np.sin(phase) * np.exp(-dt * (8.5 if is_accent else 14.0))
        slap = rng.standard_normal(d_len) * np.exp(-dt * 55.0) * 0.28
        add_seg(bt, drum + slap, pan=(-0.18 if bi % 2 == 0 else 0.18), gain=(0.24 if is_accent else 0.12))
        bt += beat_dt
        bi += 1

    # 3. Heroic Plucked Steel-Harp / Lute Melody
    for nt, freq, dur in ep.melody_notes:
        mlen = int(dur * SR)
        mt = np.arange(mlen) / SR
        env = np.minimum(mt / 0.012, 1.0) * np.exp(-mt * (2.6 if nt < fin_t else 1.5))
        note = (
            0.55 * np.sin(2 * np.pi * freq * mt)
            + 0.26 * np.sin(2 * np.pi * freq * 2.0 * mt) * np.exp(-mt * 4.0)
            + 0.12 * np.sin(2 * np.pi * freq * 3.0 * mt) * np.exp(-mt * 7.0)
        ) * env
        pan = 0.22 * math.sin(nt * 1.4)
        add_seg(nt, note, pan=pan, gain=0.16)

    # 4. Crisp Sword Draw at Battle Opening (t=0.7s)
    sd_len = int(0.45 * SR)
    sdt = np.arange(sd_len) / SR
    shing = (
        np.sin(2 * np.pi * (1650.0 + 950.0 * sdt) * sdt) * 0.35
        + np.sin(2 * np.pi * (2840.0 + 600.0 * sdt) * sdt) * 0.22
        + rng.standard_normal(sd_len) * 0.15
    ) * np.minimum(sdt / 0.04, 1.0) * np.exp(-sdt * 7.5)
    add_seg(0.7, shing, pan=-0.25, gain=0.22)

    # 5. Monster Roars / Screeches / Thunder
    for rt in ep.roar_times:
        rlen = int(0.85 * SR)
        rdt = np.arange(rlen) / SR
        env = np.minimum(rdt / 0.08, 1.0) * np.exp(-rdt * 3.0)
        if ep.num == 1:  # Bubbly slime hiss-growl
            rf = 160.0 + 45.0 * np.sin(2 * np.pi * 16.0 * rdt)
        elif ep.num == 2:  # Spectral eerie wail
            rf = 520.0 - 190.0 * rdt + 25.0 * np.sin(2 * np.pi * 8.0 * rdt)
        elif ep.num == 3:  # Deep rocky golem rumble
            rf = 82.0 - 24.0 * rdt
        elif ep.num == 4:  # Electric serpent hiss + crackle
            rf = 310.0 + 90.0 * np.sin(2 * np.pi * 24.0 * rdt)
        else:  # Majestic Wyvern dragon roar
            rf = 155.0 - 48.0 * rdt + 22.0 * np.sin(2 * np.pi * 14.0 * rdt)
        ph = 2 * np.pi * np.cumsum(rf) / SR
        roar = (np.tanh(2.4 * np.sin(ph)) * 0.45 + rng.standard_normal(rlen) * 0.25) * env
        add_seg(rt, roar, pan=0.35, gain=0.22)

    # 6. Metallic Shield Parry Clangs!
    for pt in ep.parry_times:
        plen = int(0.55 * SR)
        pdt = np.arange(plen) / SR
        clang = (
            np.sin(2 * np.pi * 1240.0 * pdt) * np.exp(-pdt * 8.5)
            + 0.7 * np.sin(2 * np.pi * 1915.0 * pdt) * np.exp(-pdt * 11.0)
            + 0.5 * np.sin(2 * np.pi * 3180.0 * pdt) * np.exp(-pdt * 15.0)
            + 0.35 * rng.standard_normal(plen) * np.exp(-pdt * 42.0)
        )
        add_seg(pt, clang, pan=-0.12, gain=0.25)

    # 7. Sweeping Sword Slash Whooshes + Heavy Impact Finisher & Spirit Shatter!
    for idx, ht in enumerate(ep.hit_times):
        is_fin = (idx == 1)
        # Whoosh just before hit
        wlen = int(0.28 * SR)
        wdt = np.arange(wlen) / SR
        w_env = np.sin(np.pi * wdt / 0.28)
        whoosh = np.convolve(rng.standard_normal(wlen), np.ones(12) / 12.0, mode="same") * w_env
        add_seg(ht - 0.16, whoosh, pan=0.0, gain=0.36)

        # Impact boom + steel ring
        ilen = int((1.35 if is_fin else 0.55) * SR)
        idt = np.arange(ilen) / SR
        sub_f = (135.0 if is_fin else 110.0) * np.exp(-idt * 9.0) + 34.0
        sub_ph = 2 * np.pi * np.cumsum(sub_f) / SR
        boom = np.sin(sub_ph) * np.exp(-idt * (3.2 if is_fin else 8.0))
        slash_ring = (
            np.sin(2 * np.pi * 1520.0 * idt) * np.exp(-idt * 7.0)
            + 0.5 * np.sin(2 * np.pi * 2410.0 * idt) * np.exp(-idt * 11.0)
        )
        add_seg(ht, boom * 0.8 + slash_ring * 0.35, pan=0.1, gain=(0.40 if is_fin else 0.28))

        # Boss shatter crystalline spirit chimes on finisher!
        if is_fin:
            for ci, cf in enumerate([880.0, 1174.66, 1318.51, 1567.98, 1760.0, 2093.0]):
                clen = int(1.1 * SR)
                cdt = np.arange(clen) / SR
                chime = np.sin(2 * np.pi * cf * cdt) * np.exp(-cdt * 3.8)
                add_seg(ht + 0.18 + ci * 0.09, chime, pan=lerp(-0.45, 0.45, ci / 5.0), gain=0.09)

    # 8. Wolf celebratory bark/howl or Owl hoot in victory epilogue
    if ep.num in (1, 3, 5):
        # Warm celebratory wolf howl after victory
        hlen = int(1.4 * SR)
        hdt = np.arange(hlen) / SR
        hf = 340.0 + 170.0 * np.sin(np.pi * np.clip(hdt / 1.1, 0, 1)) - 60.0 * hdt
        hph = 2 * np.pi * np.cumsum(hf) / SR
        henv = np.minimum(hdt / 0.18, 1.0) * np.exp(-np.maximum(0.0, hdt - 0.55) * 2.8)
        howl = (np.sin(hph) * 0.65 + 0.22 * np.sin(2 * hph)) * henv
        add_seg(fin_t + 2.4, howl, pan=-0.3, gain=0.14)
    else:
        # Soft owl double-hoot in victory night
        for oi, ot in enumerate([fin_t + 2.1, fin_t + 2.65]):
            olen = int(0.42 * SR)
            odt = np.arange(olen) / SR
            of = 480.0 - 45.0 * odt if oi == 0 else 440.0 - 55.0 * odt
            oph = 2 * np.pi * np.cumsum(of) / SR
            oenv = np.sin(np.pi * odt / 0.42) ** 1.4
            add_seg(ot, np.sin(oph) * oenv, pan=0.35, gain=0.14)

    # Smooth fade-in / fade-out + soft limiter
    fade_in = np.clip(t / 0.5, 0.0, 1.0)
    fade_out = np.clip((ep.duration - t) / 0.9, 0.0, 1.0)
    env_master = fade_in * fade_out
    left = np.tanh(left * env_master * 1.15) * 0.88
    right = np.tanh(right * env_master * 1.15) * 0.88

    stereo = np.stack([left, right], axis=1)
    pcm = np.clip(stereo * 32767.0, -32767, 32767).astype(np.int16)
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


# ---------------------------------------------------------------------------
# Scene Renderer — Flowing Calligraphic Action Cinema on Deep OLED
# ---------------------------------------------------------------------------
class MonsterHuntRenderer:
    def __init__(self, ep: EpisodeSpec):
        self.ep = ep
        self.ground_y = 434.0
        self.rng = np.random.default_rng(1200 + ep.num * 79)

        self.font_pill = ImageFont.truetype(FONT_SANS_BOLD, 31)
        self.font_title = ImageFont.truetype(FONT_SERIF_BOLD, 44)
        self.font_boss = ImageFont.truetype(FONT_SANS_BOLD, 24)
        self.font_caption = ImageFont.truetype(FONT_SERIF_BOLD, 50)
        self.font_victory = ImageFont.truetype(FONT_SERIF_BOLD, 54)

        # Precompute nocturnal OLED gradient sky background
        y_arr = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
        sky_w = np.clip(1.0 - y_arr / 0.66, 0.0, 1.0) ** 1.55
        sky_rgb = np.zeros((H, W, 3), dtype=np.uint8)
        for c in range(3):
            sky_rgb[:, :, c] = np.clip(ep.sky_top[c] * sky_w, 0, 255).astype(np.uint8)
        self.sky_base = Image.fromarray(sky_rgb, mode="RGB").convert("RGBA")

        # Stars
        self.stars = [
            (
                float(self.rng.uniform(8, WORLD_W - 8)),
                float(self.rng.uniform(18, 250)),
                float(self.rng.uniform(0.7, 1.8)),
                float(self.rng.uniform(0, 6.28)),
                float(self.rng.uniform(1.0, 2.8)),
            )
            for _ in range(56)
        ]

        # Ambient motes / embers
        self.motes = [
            (
                float(self.rng.uniform(14, WORLD_W - 14)),
                float(self.rng.uniform(195, self.ground_y - 8)),
                float(self.rng.uniform(6, 20)),
                float(self.rng.uniform(5, 16)),
                float(self.rng.uniform(0.45, 1.25)),
                float(self.rng.uniform(0, 6.28)),
                bool(i % 2 == 0),
            )
            for i in range(18)
        ]

        # Precomputed shatter particle directions for boss defeat burst
        self.shatter = [
            (
                float(self.rng.uniform(-1.0, 1.0)),
                float(self.rng.uniform(-1.35, 0.35)),
                float(self.rng.uniform(35.0, 125.0)),
                float(self.rng.uniform(1.0, 2.8)),
                float(self.rng.uniform(0.0, 6.28)),
            )
            for _ in range(44)
        ]

        self._gd = None
        self._cam_x = 0.0
        self._cam_y = 0.0

    def _px(self, x: float) -> float:
        return (x + self._cam_x) * SCALE

    def _py(self, y: float) -> float:
        return (y + self._cam_y) * SCALE

    def _glow_oval(self, cx: float, cy: float, rx: float, ry: float, rgb: Tuple[int, int, int], alpha: float):
        if self._gd is None or alpha <= 1.0 or rx <= 0.1 or ry <= 0.1:
            return
        g = 0.25
        x0, y0 = self._px(cx - rx) * g, self._py(cy - ry) * g
        x1, y1 = self._px(cx + rx) * g, self._py(cy + ry) * g
        self._gd.ellipse((x0, y0, x1, y1), fill=rgba(rgb, alpha))

    def _glow_line(self, p0, p1, rgb: Tuple[int, int, int], alpha: float, width: float):
        if self._gd is None or alpha <= 1.0:
            return
        g = 0.25
        self._gd.line(
            [(self._px(p0[0]) * g, self._py(p0[1]) * g), (self._px(p1[0]) * g, self._py(p1[1]) * g)],
            fill=rgba(rgb, alpha),
            width=max(1, int(round(ps(width) * g))),
        )

    def _boss_hp(self, t: float) -> float:
        h1, h2 = self.ep.hit_times
        if t < h1:
            return 1.0
        if t < h1 + 0.35:
            return lerp(1.0, 0.48, smoothstep((t - h1) / 0.35))
        if t < h2:
            return 0.48
        if t < h2 + 0.30:
            return lerp(0.48, 0.0, smoothstep((t - h2) / 0.30))
        return 0.0

    def _camera_shake(self, t: float) -> Tuple[float, float]:
        ep = self.ep
        amp = 0.0
        events = list(ep.hit_times) + list(ep.parry_times)
        if ep.num == 3:
            events.extend([1.4, 2.5, 5.2])  # heavy golem stomps & slam
        for et in events:
            dt = t - et
            if 0.0 <= dt <= 0.38:
                peak = 5.5 if et == ep.hit_times[1] else (3.6 if et == ep.hit_times[0] else 2.0)
                amp += peak * math.exp(-dt * 11.0)
        if amp < 0.08:
            return (0.0, 0.0)
        return (math.sin(t * 92.0) * amp, math.cos(t * 118.0) * amp * 0.72)

    def render_frame(self, t: float) -> Image.Image:
        ep = self.ep
        self._cam_x, self._cam_y = self._camera_shake(t)

        base = self.sky_base.copy()
        glow = Image.new("RGBA", (W // 4, H // 4), (0, 0, 0, 0))
        self._gd = ImageDraw.Draw(glow, "RGBA")
        overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay, "RGBA")

        flicker = 0.88 + 0.12 * math.sin(t * 7.0) + 0.06 * math.sin(t * 13.0)
        wind = 0.35 + 0.22 * math.sin(t * 0.9)

        # 1. Sky, constellations, moon
        self._draw_sky(d, t)

        # 2. Biome backdrop
        self._draw_biome(d, t, wind)

        # 3. Ground & arena atmospheric glow
        self._draw_ground(d, t, flicker)

        # 4. Small warm hearth bonfire on far left (grounding the Pixel Bone world!)
        self._draw_side_bonfire(d, t, flicker, wind)

        # 5. Monster Boss + Boss Attacks + Defeat Spirit-Shatter!
        boss_x, boss_y = self._draw_monster_and_attacks(d, t)

        # 6. Companion Support (Silver Wolf & Great Horned Owl!)
        self._draw_companions(d, t, flicker, boss_x, boss_y)

        # 7. MARROW — Dynamic Standing Combat Knight + Sword Slash Ribbons + Parry Sparks!
        self._draw_marrow_combat(d, t, flicker, wind, boss_x, boss_y)

        # 8. Ambient glowing motes / embers
        self._draw_motes(d, t)

        # 9. Dramatic Localized Impact Star-Burst & Speed Lines (keeps deep OLED sky jet-black!)
        for idx, ht in enumerate(ep.hit_times):
            dt = t - ht
            if 0.0 <= dt <= 0.24:
                iu = dt / 0.24
                fa = (1.0 - iu) ** 1.15
                ix, iy = boss_x - 14.0, boss_y - 34.0
                rad = (68.0 if idx == 1 else 42.0) * (0.65 + 0.55 * iu)
                self._glow_oval(ix, iy, rad, rad, ep.fire_inner, 225 * fa)
                self._glow_oval(ix, iy, rad * 0.45, rad * 0.45, (255, 255, 255), 240 * fa)
                for ki in range(10):
                    ang = ki * (math.pi / 5.0) + 0.22 * idx
                    r0, r1 = 8.0 + iu * 18.0, (32.0 if idx == 0 else 58.0) + iu * 42.0
                    d.line(
                        [(self._px(ix + math.cos(ang) * r0), self._py(iy + math.sin(ang) * r0)),
                         (self._px(ix + math.cos(ang) * r1), self._py(iy + math.sin(ang) * r1))],
                        fill=rgba((255, 250, 232), 235 * fa),
                        width=max(1, int(ps(2.2 * fa + 0.8))),
                    )

        # 10. UI: Series Badge, Boss Name + Smooth Ember HP Bar, Victory Banner & Captions
        self._draw_hud_and_captions(d, t)

        # Composite velvety Gaussian glow behind crisp calligraphic line art
        glow_soft = glow.filter(ImageFilter.GaussianBlur(radius=9.5)).resize((W, H), Image.Resampling.BILINEAR)
        out = Image.alpha_composite(Image.alpha_composite(base, glow_soft), overlay).convert("RGB")

        # Gentle fade-in / fade-out
        fade = clamp(min(t / 0.55, (ep.duration - t) / 0.85), 0.0, 1.0)
        if fade < 0.995:
            out = Image.eval(out, lambda v: int(v * fade))
        return out

    # -----------------------------------------------------------------------
    # Sky & Moon
    # -----------------------------------------------------------------------
    def _draw_sky(self, d: ImageDraw.ImageDraw, t: float):
        ep = self.ep
        for sx, sy, sz, ph, sp in self.stars:
            tw = 0.45 + 0.55 * math.sin(t * sp + ph)
            r = ps(sz * 0.6)
            cx, cy = self._px(sx), self._py(sy)
            d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=rgba(ep.moon_col, 60 + 185 * tw))

        # Starlight Ridge constellations in Ep 5 (bloom brighter after Wyvern turns to stars!)
        if ep.num == 5:
            ca = 0.28 + 0.72 * smoothstep((t - ep.hit_times[1] - 0.5) / 2.2)
            for grp in (
                [(0.14, 0.23), (0.26, 0.19), (0.38, 0.22), (0.50, 0.17), (0.61, 0.22)],
                [(0.18, 0.31), (0.31, 0.28), (0.44, 0.32), (0.56, 0.29)],
            ):
                for i in range(len(grp) - 1):
                    d.line(
                        [(self._px(grp[i][0] * WORLD_W), self._py(grp[i][1] * WORLD_H)),
                         (self._px(grp[i + 1][0] * WORLD_W), self._py(grp[i + 1][1] * WORLD_H))],
                        fill=rgba(ep.moon_col, 95 * ca),
                        width=max(1, int(ps(0.9))),
                    )
                for gx, gy in grp:
                    ux, uy = gx * WORLD_W, gy * WORLD_H
                    self._glow_oval(ux, uy, 6.0, 6.0, ep.fire_inner, 110 * ca)
                    r = ps(1.5)
                    d.ellipse((self._px(ux) - r, self._py(uy) - r, self._px(ux) + r, self._py(uy) + r), fill=rgba((255, 255, 255), 240 * ca))

        # Crescent Moon with velvety radial halo
        mux, muy = WORLD_W * 0.82, WORLD_H * 0.205
        mx, my, mr = self._px(mux), self._py(muy), ps(14.5)
        self._glow_oval(mux, muy, 38.0, 38.0, ep.moon_col, 70)
        self._glow_oval(mux, muy, 20.0, 20.0, ep.moon_col, 108)
        pts = []
        for i in range(25):
            ang = math.radians(50.0 + 258.0 * (i / 24.0))
            pts.append((mx + math.cos(ang) * mr, my + math.sin(ang) * mr))
        inner = quad_pts(pts[-1], (mx - mr * 0.42, my), pts[0], 16)
        pts.extend(inner[1:-1])
        d.polygon(pts, fill=rgba(ep.moon_col, 248))

    # -----------------------------------------------------------------------
    # 5 Distinct Nocturnal Combat Arenas
    # -----------------------------------------------------------------------
    def _draw_biome(self, d: ImageDraw.ImageDraw, t: float, wind: float):
        ep = self.ep
        gy = self.ground_y
        sway = math.sin(t * 1.1) * 2.2 + wind * 3.0

        if ep.biome == "WHISPERING_PINES":
            for bx, bh in [(20, 146), (48, 118), (274, 128), (300, 152)]:
                tip_x, tip_y = bx + sway * 0.7, gy - bh
                d.line([(self._px(bx), self._py(gy + 4)), (self._px(tip_x), self._py(tip_y))], fill=(58, 92, 86, 170), width=max(1, int(ps(1.6))))
                for b in range(5):
                    frac = 0.22 + b * 0.16
                    rx, ry = lerp(bx, tip_x, frac), lerp(gy, tip_y, frac)
                    sp = (1.0 - frac * 0.72) * 24.0
                    d.line([(self._px(rx - sp), self._py(ry + 12)), (self._px(rx), self._py(ry)), (self._px(rx + sp), self._py(ry + 12))], fill=(62, 102, 92, 165), width=max(1, int(ps(1.15))))

        elif ep.biome == "MISTY_LAKE":
            lake_top = gy - 54.0
            self._glow_oval(160.0, gy - 30.0, 145.0, 22.0, (82, 164, 218), 60)
            d.line([(self._px(14), self._py(lake_top)), (self._px(306), self._py(lake_top))], fill=rgba(ep.moon_col, 78), width=max(1, int(ps(1.0))))
            for ri in range(8):
                ry = lake_top + 6.0 + ri * 5.2
                sh = math.sin(t * 1.5 + ri * 0.9) * 5.0
                d.line([(self._px(24 + sh), self._py(ry)), (self._px(296 + sh), self._py(ry))], fill=rgba(ep.moon_col, 50 + (ri % 3) * 16), width=max(1, int(ps(1.0))))
            for bx, bh in [(22, 134), (298, 138)]:
                d.line([(self._px(bx), self._py(gy + 4)), (self._px(bx), self._py(gy - bh))], fill=(64, 94, 122, 150), width=max(1, int(ps(1.5))))
                for b in range(4):
                    frac = 0.28 + b * 0.17
                    ry = lerp(gy, gy - bh, frac)
                    sp = (1.0 - frac * 0.7) * 22.0
                    d.line([(self._px(bx - sp), self._py(ry + 11)), (self._px(bx), self._py(ry)), (self._px(bx + sp), self._py(ry + 11))], fill=(64, 98, 128, 145), width=max(1, int(ps(1.1))))

        elif ep.biome == "RUINED_ARCH":
            # Broken gothic stone pillars & crumbling arch silhouette
            for px0, h0 in [(28, 152), (292, 140)]:
                d.polygon(
                    [(self._px(px0 - 11), self._py(gy + 4)), (self._px(px0 - 9), self._py(gy - h0)),
                     (self._px(px0 + 9), self._py(gy - h0 + 10)), (self._px(px0 + 11), self._py(gy + 4))],
                    fill=(10, 8, 12, 232),
                    outline=(128, 96, 86, 175),
                )
            draw_quad(d, (self._px(28), self._py(gy - 144)), (self._px(160), self._py(gy - 210)), (self._px(292), self._py(gy - 134)), (114, 86, 78, 120), ps(2.2), 20)
            self._glow_oval(160.0, gy - 20.0, 110.0, 24.0, ep.accent_main, 42)

        elif ep.biome == "BIRCH_LANTERN":
            for i, xf in enumerate([0.07, 0.16, 0.84, 0.93]):
                bx = WORLD_W * xf
                hu = 152.0 + (i % 2) * 26.0
                lean = (1.0 if i < 2 else -1.0) * 5.0 + sway * 0.5
                d.line([(self._px(bx), self._py(gy + 6)), (self._px(bx + lean), self._py(gy - hu))], fill=(186, 180, 206, 160), width=max(1, int(ps(4.0))))
                for k in range(5):
                    fr = 0.2 + k * 0.16
                    lx, ly = bx + lean * fr, gy - hu * fr
                    d.line([(self._px(lx - 2.0), self._py(ly)), (self._px(lx + 2.0), self._py(ly))], fill=(96, 88, 118, 165), width=max(1, int(ps(0.9))))
            for idx, (lx, ly) in enumerate([(44.0, 296.0), (274.0, 302.0)]):
                lsw = math.sin(t * 1.8 + idx * 2.1) * 3.5 + wind * 2.5
                cx, cy = lx + lsw, ly + 12.0
                d.line([(self._px(lx), self._py(ly - 16.0)), (self._px(cx), self._py(cy - 5.0))], fill=(195, 178, 152, 145), width=max(1, int(ps(0.85))))
                self._glow_oval(cx, cy, 18.0, 18.0, ep.fire_inner, 100)
                d.ellipse((self._px(cx - 4.2), self._py(cy - 5.2), self._px(cx + 4.2), self._py(cy + 5.2)), fill=(14, 10, 16, 230), outline=rgba(ep.fire_inner, 225), width=max(1, int(ps(1.3))))
                d.ellipse((self._px(cx - 1.8), self._py(cy - 1.8), self._px(cx + 1.8), self._py(cy + 1.8)), fill=(255, 248, 214, 235))

        elif ep.biome == "STARLIGHT_RIDGE":
            draw_quad(d, (self._px(0), self._py(gy - 18)), (self._px(160), self._py(gy - 58)), (self._px(WORLD_W), self._py(gy - 14)), (92, 74, 108, 155), ps(1.5), 24)
            for bx, bh in [(22, 116), (298, 122)]:
                d.line([(self._px(bx), self._py(gy + 4)), (self._px(bx), self._py(gy - bh))], fill=(88, 72, 98, 155), width=max(1, int(ps(1.4))))
                for b in range(4):
                    fr = 0.25 + b * 0.18
                    ry = lerp(gy, gy - bh, fr)
                    sp = (1.0 - fr * 0.7) * 19.0
                    d.line([(self._px(bx - sp), self._py(ry + 10)), (self._px(bx), self._py(ry)), (self._px(bx + sp), self._py(ry + 10))], fill=(88, 74, 102, 150), width=max(1, int(ps(1.05))))

    def _draw_ground(self, d: ImageDraw.ImageDraw, t: float, flicker: float):
        ep = self.ep
        gy = self.ground_y
        self._glow_oval(160.0, gy + 8.0, 155.0, 34.0, ep.ground_col, 72)
        self._glow_oval(46.0, gy + 4.0, 62.0, 22.0, ep.fire_outer, 78 * flicker)
        draw_quad(d, (self._px(0), self._py(gy + 2)), (self._px(160), self._py(gy - 4)), (self._px(WORLD_W), self._py(gy + 3)), rgba(ep.ground_col, 200), ps(1.45), 24)
        for gx in [28, 86, 148, 212, 268, 298]:
            d.line([(self._px(gx - 3), self._py(gy + 16)), (self._px(gx), self._py(gy + 24)), (self._px(gx + 3.5), self._py(gy + 16))], fill=rgba(ep.ground_col, 130), width=max(1, int(ps(0.95))))

    def _draw_side_bonfire(self, d: ImageDraw.ImageDraw, t: float, flicker: float, wind: float):
        ep = self.ep
        fx, fy = 40.0, self.ground_y + 2.0
        self._glow_oval(fx, fy - 10.0, 24.0 * flicker, 22.0 * flicker, ep.fire_outer, 95 * flicker)
        self._glow_oval(fx, fy - 8.0, 12.0 * flicker, 13.0 * flicker, ep.fire_inner, 115 * flicker)
        d.line([(self._px(fx - 12), self._py(fy + 2)), (self._px(fx + 12), self._py(fy - 2))], fill=(124, 88, 64, 235), width=max(1, int(ps(2.8))))
        d.line([(self._px(fx - 11), self._py(fy - 2)), (self._px(fx + 12), self._py(fy + 2))], fill=(104, 72, 52, 235), width=max(1, int(ps(2.8))))
        for idx, (wu, hu, col, ph) in enumerate([(9.5, 22.0, ep.fire_outer, 0.0), (6.5, 16.5, ep.fire_inner, 1.5), (3.4, 10.5, (255, 250, 228), 3.0)]):
            sw = math.sin(t * (4.2 + idx) + ph) * 2.0 + wind * 3.0
            fh = hu * flicker
            p_l = quad_pts((self._px(fx - wu), self._py(fy)), (self._px(fx - wu * 0.6), self._py(fy - fh * 0.5)), (self._px(fx + sw), self._py(fy - fh)), 10)
            p_r = quad_pts((self._px(fx + sw), self._py(fy - fh)), (self._px(fx + wu * 0.6), self._py(fy - fh * 0.5)), (self._px(fx + wu), self._py(fy)), 10)
            d.polygon(p_l + p_r, fill=rgba(col, 210 if idx == 0 else (230 if idx == 1 else 248)))

    # -----------------------------------------------------------------------
    # 5 Distinct Flowing Calligraphic Monsters + Attacks + Spirit Shatter
    # -----------------------------------------------------------------------
    def _draw_monster_and_attacks(self, d: ImageDraw.ImageDraw, t: float) -> Tuple[float, float]:
        ep = self.ep
        gy = self.ground_y
        h1, h2 = ep.hit_times

        # Boss hit flash recoil
        recoil = 0.0
        for ht in (h1, h2):
            dt = t - ht
            if 0.0 <= dt <= 0.32:
                recoil += math.sin((dt / 0.32) * math.pi) * 14.0

        # Base anchor per boss
        bx, by = 232.0 + recoil, gy
        if ep.num == 1:
            # Thornback Slime bouncing entry + lunge
            if t < 2.2:
                u = smoothstep(t / 2.2)
                bx = lerp(338.0, 232.0, u)
                by = gy - abs(math.sin(u * math.pi * 2.0)) * 28.0
            elif 11.2 <= t <= 12.8:
                u = (t - 11.2) / 1.6
                bx = lerp(232.0, 178.0, smoothstep(u)) + recoil
                by = gy - math.sin(u * math.pi) * 52.0
        elif ep.num == 2:
            # Hollow Wraith floating gracefully
            if t < 2.2:
                bx = lerp(325.0, 230.0, smoothstep(t / 2.2))
            elif 4.4 <= t <= 6.2:
                u = (t - 4.4) / 1.8
                bx = lerp(230.0, 152.0, math.sin(u * math.pi)) + recoil
            by = gy - 54.0 + math.sin(t * 2.4) * 8.0
        elif ep.num == 3:
            # Crag Golem stomping in
            if t < 2.6:
                bx = lerp(342.0, 234.0, smoothstep(t / 2.6))
            by = gy + recoil * 0.1
        elif ep.num == 4:
            # Abyssal Serpent weaving high & lunging
            if t < 2.4:
                bx = lerp(336.0, 230.0, smoothstep(t / 2.4))
            elif 9.1 <= t <= 10.7:
                u = (t - 9.1) / 1.6
                bx = lerp(230.0, 146.0, math.sin(u * math.pi)) + recoil
            by = gy - 56.0 + math.sin(t * 2.8) * 12.0
        elif ep.num == 5:
            # Ashen Wyvern soaring down from upper right sky!
            if t < 2.8:
                u = smoothstep(t / 2.8)
                bx = lerp(336.0, 230.0, u)
                by = lerp(220.0, gy - 82.0, u)
            elif 10.6 <= t <= 14.5:
                # Dips lower after Owl + Wolf teamwork stagger!
                u = smoothstep((t - 10.6) / 1.4)
                bx = lerp(230.0, 206.0, u) + recoil
                by = lerp(gy - 82.0, gy - 52.0, u) + math.sin(t * 3.5) * 6.0
            else:
                by = gy - 82.0 + math.sin(t * 2.3) * 11.0

        # If boss already vanquished: draw luminous spirit shatter burst!
        if t >= h2 + 0.18:
            dt = t - (h2 + 0.18)
            if dt < 3.6:
                u = dt / 3.6
                # Expanding spirit ring
                if dt < 0.85:
                    ru = dt / 0.85
                    rr = 14.0 + ru * 96.0
                    self._glow_oval(bx, by - 26.0, rr * 0.65, rr * 0.65, ep.accent_bright, 115 * (1.0 - ru))
                    d.ellipse((self._px(bx - rr), self._py(by - 26.0 - rr), self._px(bx + rr), self._py(by - 26.0 + rr)), outline=rgba(ep.accent_bright, 220 * (1.0 - ru)), width=max(1, int(ps(2.2 * (1.0 - ru) + 0.8))))
                for dx, dy, spd, sz, ph in self.shatter:
                    px_s = bx + dx * spd * u + math.sin(dt * 3.5 + ph) * 8.0 * u
                    py_s = (by - 24.0) + dy * spd * u - (u * u) * 78.0
                    fa = (1.0 - u) ** 0.7
                    col = ep.fire_inner if int(ph * 10) % 2 == 0 else ep.accent_bright
                    self._glow_oval(px_s, py_s, 6.5 * fa, 6.5 * fa, col, 130 * fa)
                    r = ps(sz * fa)
                    d.ellipse((self._px(px_s) - r, self._py(py_s) - r, self._px(px_s) + r, self._py(py_s) + r), fill=rgba((255, 255, 255), 245 * fa))
            # Cute tiny baby slime hops away peacefully in Ep 1 after defeat!
            if ep.num == 1 and t >= h2 + 1.0:
                bt = t - (h2 + 1.0)
                sx = bx + bt * 24.0
                sy = gy - abs(math.sin(bt * 5.2)) * 12.0
                if sx < WORLD_W + 20:
                    self._glow_oval(sx, sy - 5.0, 10.0, 8.0, ep.accent_main, 90)
                    d.pieslice((self._px(sx - 9), self._py(sy - 12), self._px(sx + 9), self._py(sy + 4)), 180, 360, fill=(8, 22, 16, 235), outline=rgba(ep.accent_bright, 235), width=max(1, int(ps(1.3))))
                    d.ellipse((self._px(sx - 3.5), self._py(sy - 6.5), self._px(sx - 1.5), self._py(sy - 4.5)), fill=(255, 232, 134, 245))
                    d.ellipse((self._px(sx + 1.5), self._py(sy - 6.5), self._px(sx + 3.5), self._py(sy - 4.5)), fill=(255, 232, 134, 245))
            return (bx, by)

        # Active Monster Drawing
        hit_white = any(0.0 <= t - ht <= 0.14 for ht in (h1, h2))
        col_main = (255, 252, 238) if hit_white else ep.accent_main
        col_hi = (255, 255, 255) if hit_white else ep.accent_bright

        if ep.num == 1:
            self._draw_slime_boss(d, bx, by, t, col_main, col_hi)
            # Emerald Thorn-Spike Volley (t=3.9..6.5) deflected by Marrow's shield!
            for idx, st0 in enumerate([3.9, 4.8, 5.6]):
                if st0 <= t <= st0 + 0.65:
                    u = (t - st0) / 0.65
                    sx = lerp(bx - 22.0, 126.0, u)
                    sy = lerp(by - 28.0, gy - 32.0 + (idx - 1) * 7.0, u)
                    self._glow_oval(sx, sy, 8.5, 4.5, ep.accent_main, 145)
                    d.polygon([(self._px(sx - 9), self._py(sy)), (self._px(sx + 7), self._py(sy - 3.5)), (self._px(sx + 7), self._py(sy + 3.5))], fill=rgba(ep.accent_bright, 245))

        elif ep.num == 2:
            self._draw_wraith_boss(d, bx, by, t, col_main, col_hi)
            # Sweeping Cyan Phantom Scythe Wave (t=4.6..6.4) that Marrow dodge-rolls under!
            if 4.5 <= t <= 6.2:
                u = (t - 4.5) / 1.7
                wx = lerp(bx - 24.0, 58.0, u)
                wy = gy - 44.0
                self._glow_oval(wx, wy, 20.0, 26.0, ep.accent_main, 140 * math.sin(u * math.pi))
                draw_quad(d, (self._px(wx + 10), self._py(wy - 26)), (self._px(wx - 22), self._py(wy)), (self._px(wx + 10), self._py(wy + 24)), rgba(ep.accent_bright, 245 * math.sin(u * math.pi)), ps(3.2), 14)

        elif ep.num == 3:
            self._draw_golem_boss(d, bx, by, t, col_main, col_hi)
            # Molten Ground Shockwave Spikes (t=5.2..7.6) that Marrow leaps right over!
            if 5.2 <= t <= 7.6:
                u = (t - 5.2) / 2.4
                front_x = lerp(bx - 24.0, 36.0, u)
                for si in range(5):
                    sx = front_x + si * 24.0
                    if 48.0 < sx < bx - 10.0:
                        sh = max(0.0, 1.0 - abs(sx - front_x) / 68.0) * 34.0 * math.sin(u * math.pi)
                        if sh > 2.0:
                            self._glow_oval(sx, gy - sh * 0.45, 11.0, sh * 0.6, ep.accent_main, 130)
                            d.polygon([(self._px(sx - 7), self._py(gy + 2)), (self._px(sx), self._py(gy - sh)), (self._px(sx + 7), self._py(gy + 2))], fill=(18, 8, 6, 235), outline=rgba(ep.accent_bright, 245))

        elif ep.num == 4:
            self._draw_serpent_boss(d, bx, by, t, col_main, col_hi)
            # Crackling Violet Lightning Breath Beam (t=5.0..6.9) deflected off Marrow's shield!
            if 5.0 <= t <= 6.9:
                beam_a = max(0.0, math.sin(((t - 5.0) / 1.9) * math.pi)) ** 0.45
                pts = []
                for k in range(11):
                    f = k / 10.0
                    lx = lerp(bx - 22.0, 126.0, f)
                    ly = lerp(by - 28.0, gy - 32.0, f) + (0.0 if k in (0, 10) else math.sin(t * 48.0 + k * 2.3) * 6.5)
                    pts.append((self._px(lx), self._py(ly)))
                    self._glow_oval(lx, ly, 10.0, 10.0, ep.accent_main, 125 * beam_a)
                d.line(pts, fill=rgba(ep.accent_bright, 248 * beam_a), width=max(1, int(ps(2.6))))
                # Deflected bolt ricocheting skyward off Marrow's shield!
                r_pts = []
                for k in range(7):
                    f = k / 6.0
                    rx = lerp(126.0, 178.0, f)
                    ry = lerp(gy - 32.0, gy - 148.0, f) + math.sin(t * 55.0 + k * 3.1) * 5.0
                    r_pts.append((self._px(rx), self._py(ry)))
                    self._glow_oval(rx, ry, 8.0, 8.0, ep.fire_inner, 110 * beam_a)
                d.line(r_pts, fill=rgba((255, 244, 210), 235 * beam_a), width=max(1, int(ps(2.0))))

        elif ep.num == 5:
            self._draw_wyvern_boss(d, bx, by, t, col_main, col_hi)
            # Roaring Crimson Dragonfire Stream (t=5.2..7.5) sweeping the ridge!
            if 5.2 <= t <= 7.5:
                u = (t - 5.2) / 2.3
                fa = max(0.0, math.sin(u * math.pi)) ** 0.45
                sw_x = lerp(168.0, 74.0, u)
                hx, hy = bx - 30.0, by - 4.0
                for k in range(9):
                    f = k / 8.0
                    fx_f = lerp(hx, sw_x, f)
                    fy_f = lerp(hy, gy - 4.0, f) + math.sin(t * 28.0 + k * 1.6) * (3.0 + f * 6.0)
                    rad = 6.0 + f * 18.0
                    self._glow_oval(fx_f, fy_f, rad * 1.4, rad * 1.1, ep.accent_main, 130 * fa)
                    self._glow_oval(fx_f, fy_f, rad * 0.7, rad * 0.6, ep.fire_inner, 135 * fa)
                draw_quad(d, (self._px(hx), self._py(hy)), (self._px((hx + sw_x) * 0.5), self._py(lerp(hy, gy, 0.55))), (self._px(sw_x), self._py(gy - 2)), rgba(ep.fire_inner, 235 * fa), ps(3.6), 14)

        return (bx, by)

    def _draw_slime_boss(self, d: ImageDraw.ImageDraw, bx: float, by: float, t: float, c_main, c_hi):
        sq = 1.0 + 0.11 * math.sin(t * 5.2)
        rx = 34.0 * sq
        ry = 30.0 / sq
        self._glow_oval(bx, by - ry * 0.5, rx * 1.45, ry * 1.25, c_main, 105)
        # Flowing calligraphic dome silhouette
        p_l = quad_pts((self._px(bx - rx), self._py(by + 2)), (self._px(bx - rx * 1.05), self._py(by - ry * 1.25)), (self._px(bx), self._py(by - ry * 1.45)), 14)
        p_r = quad_pts((self._px(bx), self._py(by - ry * 1.45)), (self._px(bx + rx * 1.05), self._py(by - ry * 1.25)), (self._px(bx + rx), self._py(by + 2)), 14)
        poly = p_l + p_r + [(self._px(bx - rx), self._py(by + 2))]
        d.polygon(poly, fill=(6, 20, 14, 238))
        d.line(poly, fill=rgba(c_hi, 248), width=max(1, int(ps(2.1))))
        # Inner gelatinous highlight wave
        draw_quad(d, (self._px(bx - rx * 0.62), self._py(by - ry * 0.45)), (self._px(bx), self._py(by - ry * 1.15)), (self._px(bx + rx * 0.58), self._py(by - ry * 0.55)), rgba(c_main, 195), ps(1.4), 12)
        # 5 glowing crystal back-thorns!
        for ang_deg in [-55, -26, 2, 30, 56]:
            ang = math.radians(ang_deg - 90)
            b0 = (bx + math.cos(ang) * rx * 0.78, by - ry * 0.55 + math.sin(ang) * ry * 0.78)
            tip = (bx + math.cos(ang) * (rx + 14.0), by - ry * 0.55 + math.sin(ang) * (ry + 16.0))
            d.polygon(
                [(self._px(b0[0] - 4.0), self._py(b0[1])), (self._px(tip[0]), self._py(tip[1])), (self._px(b0[0] + 4.0), self._py(b0[1]))],
                fill=(10, 30, 22, 240),
                outline=rgba(c_hi, 245),
            )
        # 3 fierce glowing amber eyes facing left toward Marrow
        for ex, ey, er in [(-15.0, -ry * 0.62, 3.6), (-5.5, -ry * 0.85, 2.8), (-2.0, -ry * 0.48, 2.5)]:
            self._glow_oval(bx + ex, by + ey, er * 2.2, er * 2.2, (255, 198, 72), 140)
            d.ellipse((self._px(bx + ex - er), self._py(by + ey - er), self._px(bx + ex + er), self._py(by + ey + er)), fill=(255, 224, 112, 250))
            d.ellipse((self._px(bx + ex - er * 0.5), self._py(by + ey - er * 0.4), self._px(bx + ex + er * 0.1), self._py(by + ey + er * 0.4)), fill=(16, 12, 6, 245))

    def _draw_wraith_boss(self, d: ImageDraw.ImageDraw, bx: float, by: float, t: float, c_main, c_hi):
        self._glow_oval(bx, by - 4.0, 38.0, 48.0, c_main, 95)
        # 7 flowing spectral calligraphic robe ribbons
        for si in range(7):
            f = (si - 3.0) / 3.0
            sx = bx + f * 18.0
            sw = math.sin(t * 3.8 + si * 0.85) * 9.0
            draw_quad(
                d,
                (self._px(bx + f * 10.0), self._py(by - 28.0)),
                (self._px(sx + sw * 0.5), self._py(by + 6.0)),
                (self._px(sx + sw), self._py(by + 44.0 - abs(f) * 10.0)),
                rgba(c_hi if si in (0, 3, 6) else c_main, 235 if si in (0, 3, 6) else 175),
                ps(2.0 if si in (0, 6) else 1.4),
                14,
            )
        # Hooded horned skull crown
        d.ellipse((self._px(bx - 13), self._py(by - 48), self._px(bx + 13), self._py(by - 22)), fill=(5, 12, 20, 248), outline=rgba(c_hi, 248), width=max(1, int(ps(1.8))))
        # Twin curving spectral horns
        draw_quad(d, (self._px(bx - 10), self._py(by - 42)), (self._px(bx - 22), self._py(by - 58)), (self._px(bx - 12), self._py(by - 68)), rgba(c_hi, 245), ps(2.0), 10)
        draw_quad(d, (self._px(bx + 10), self._py(by - 42)), (self._px(bx + 22), self._py(by - 58)), (self._px(bx + 12), self._py(by - 68)), rgba(c_hi, 245), ps(2.0), 10)
        # Piercing twin cyan-white phantom eyes
        for ex in (-6.5, -1.0):
            self._glow_oval(bx + ex, by - 35.0, 5.5, 4.0, c_hi, 160)
            d.ellipse((self._px(bx + ex - 2.3), self._py(by - 36.8), self._px(bx + ex + 2.3), self._py(by - 33.2)), fill=(255, 255, 255, 255))
        # Giant curved spectral scythe!
        sw_ang = -0.35 + math.sin(t * 2.8) * 0.25
        if 4.2 <= t <= 5.2:
            sw_ang = lerp(-1.2, 0.9, smoothstep((t - 4.2) / 1.0))
        st_x, st_y = bx - 22.0 + math.sin(sw_ang) * 18.0, by - 46.0 + math.cos(sw_ang) * 10.0
        sb_x, sb_y = bx + 16.0, by + 26.0
        d.line([(self._px(sb_x), self._py(sb_y)), (self._px(st_x), self._py(st_y))], fill=rgba(c_main, 235), width=max(1, int(ps(2.2))))
        self._glow_line((st_x, st_y), (st_x - 30.0, st_y + 18.0), c_hi, 145, 5.0)
        draw_quad(d, (self._px(st_x), self._py(st_y)), (self._px(st_x - 26.0), self._py(st_y - 4.0)), (self._px(st_x - 32.0), self._py(st_y + 24.0)), rgba(c_hi, 250), ps(3.2), 12)

    def _draw_golem_boss(self, d: ImageDraw.ImageDraw, bx: float, by: float, t: float, c_main, c_hi):
        bob = math.sin(t * 3.0) * 3.0
        slam = 0.0
        if 4.0 <= t <= 5.6:
            u = (t - 4.0) / 1.6
            slam = -34.0 * smoothstep(u / 0.65) if u < 0.65 else lerp(-34.0, 26.0, smoothstep((u - 0.65) / 0.35))
        self._glow_oval(bx, by - 46.0, 50.0, 54.0, c_main, 95)
        # Chiseled floating obsidian legs
        for side in (-1, 1):
            lx = bx + side * 16.0
            leg = [(self._px(lx - 8), self._py(by + 2)), (self._px(lx - 12), self._py(by - 14)), (self._px(lx - 9), self._py(by - 28)), (self._px(lx + 10), self._py(by - 26)), (self._px(lx + 11), self._py(by - 10)), (self._px(lx + 7), self._py(by + 2))]
            d.polygon(leg, fill=(12, 9, 13, 246))
            d.line(leg + [leg[0]], fill=rgba((186, 142, 124), 225), width=max(1, int(ps(1.6))))
        # Rugged jagged obsidian torso with glowing magma fissure veins
        ty = by - 58.0 + bob
        torso = [
            (self._px(bx - 30), self._py(ty - 14)), (self._px(bx - 18), self._py(ty - 24)),
            (self._px(bx + 18), self._py(ty - 24)), (self._px(bx + 29), self._py(ty - 10)),
            (self._px(bx + 22), self._py(ty + 18)), (self._px(bx + 6), self._py(ty + 26)),
            (self._px(bx - 14), self._py(ty + 24)), (self._px(bx - 25), self._py(ty + 12)),
        ]
        d.polygon(torso, fill=(11, 8, 12, 248))
        d.line(torso + [torso[0]], fill=rgba(c_main, 245), width=max(1, int(ps(2.2))))
        # Glowing molten fissure cracks radiating from chest core
        for cr in [[(bx - 4, ty + 2), (bx - 18, ty - 8), (bx - 24, ty - 4)], [(bx - 4, ty + 2), (bx + 14, ty - 10), (bx + 22, ty - 4)], [(bx - 4, ty + 2), (bx + 8, ty + 18)]]:
            d.line([(self._px(x), self._py(y)) for x, y in cr], fill=rgba(c_hi, 200), width=max(1, int(ps(1.3))))
        # Pulsing molten furnace chest core
        pulse = 0.85 + 0.15 * math.sin(t * 7.0)
        self._glow_oval(bx - 4.0, ty + 2.0, 20.0 * pulse, 20.0 * pulse, c_hi, 185)
        d.ellipse((self._px(bx - 11.5), self._py(ty - 5.5), self._px(bx + 3.5), self._py(ty + 9.5)), fill=rgba(c_main, 238), outline=rgba(c_hi, 255), width=max(1, int(ps(1.6))))
        d.ellipse((self._px(bx - 7.0), self._py(ty - 1.0), self._px(bx - 1.0), self._py(ty + 5.0)), fill=(255, 252, 224, 255))
        # Crowned stone monolith head + fiery visor eye
        hd = [(self._px(bx - 13), self._py(ty - 24)), (self._px(bx - 15), self._py(ty - 36)), (self._px(bx - 6), self._py(ty - 44)), (self._px(bx + 10), self._py(ty - 42)), (self._px(bx + 14), self._py(ty - 24))]
        d.polygon(hd, fill=(11, 8, 12, 248))
        d.line(hd + [hd[0]], fill=rgba(c_hi, 240), width=max(1, int(ps(1.8))))
        self._glow_oval(bx - 6.0, ty - 33.0, 10.0, 4.5, c_hi, 175)
        d.line([(self._px(bx - 12), self._py(ty - 33)), (self._px(bx + 1), self._py(ty - 33))], fill=(255, 244, 198, 255), width=max(1, int(ps(2.5))))
        # Jagged floating obsidian magma-fists
        for side, fx_o in [(-1, -35.0), (1, 34.0)]:
            fy_f = ty + 18.0 + slam + side * math.sin(t * 3.0) * 6.0
            fx_f = bx + fx_o - (12.0 if slam > 10 else 0.0)
            fist = [(self._px(fx_f - 13), self._py(fy_f - 6)), (self._px(fx_f - 6), self._py(fy_f - 13)), (self._px(fx_f + 9), self._py(fy_f - 11)), (self._px(fx_f + 13), self._py(fy_f + 4)), (self._px(fx_f + 4), self._py(fy_f + 13)), (self._px(fx_f - 10), self._py(fy_f + 10))]
            d.polygon(fist, fill=(12, 9, 13, 248))
            d.line(fist + [fist[0]], fill=rgba(c_hi, 242), width=max(1, int(ps(1.9))))
            self._glow_oval(fx_f, fy_f, 13.0, 13.0, c_main, 120)

    def _draw_serpent_boss(self, d: ImageDraw.ImageDraw, bx: float, by: float, t: float, c_main, c_hi):
        # 14-segment flowing calligraphic Abyssal Serpent!
        pts = []
        for i in range(14):
            f = i / 13.0
            sx = bx - 16.0 + f * 74.0 + math.sin(t * 4.2 - i * 0.55) * (6.0 + f * 12.0)
            sy = by - 28.0 + math.sin(f * math.pi * 1.45 + t * 2.6) * 28.0 + f * 36.0
            pts.append((sx, sy))
        # Draw back-to-front glowing scales & spine
        for i in range(13, 0, -1):
            p0, p1 = pts[i], pts[i - 1]
            rad = lerp(11.5, 3.2, i / 13.0)
            self._glow_oval(p0[0], p0[1], rad * 1.6, rad * 1.6, c_main, 90)
            d.ellipse((self._px(p0[0] - rad), self._py(p0[1] - rad), self._px(p0[0] + rad), self._py(p0[1] + rad)), fill=(12, 6, 24, 245), outline=rgba(c_hi if i % 2 == 0 else c_main, 240), width=max(1, int(ps(1.6))))
        # Fierce horned dragon-serpent head at pts[0]
        hx, hy = pts[0]
        self._glow_oval(hx, hy, 22.0, 18.0, c_hi, 120)
        head = [(self._px(hx - 20), self._py(hy + 2)), (self._px(hx - 6), self._py(hy - 11)), (self._px(hx + 12), self._py(hy - 9)), (self._px(hx + 10), self._py(hy + 10)), (self._px(hx - 14), self._py(hy + 9))]
        d.polygon(head, fill=(12, 6, 24, 248))
        d.line(head + [head[0]], fill=rgba(c_hi, 250), width=max(1, int(ps(2.0))))
        # Twin sweeping horns
        draw_quad(d, (self._px(hx + 6), self._py(hy - 8)), (self._px(hx + 22), self._py(hy - 22)), (self._px(hx + 34), self._py(hy - 16)), rgba(c_hi, 245), ps(2.1), 10)
        draw_quad(d, (self._px(hx + 2), self._py(hy - 10)), (self._px(hx + 16), self._py(hy - 28)), (self._px(hx + 28), self._py(hy - 24)), rgba(c_main, 235), ps(1.7), 10)
        # Glowing electric-gold serpent eye
        self._glow_oval(hx - 6.0, hy - 2.0, 6.5, 5.0, (255, 226, 128), 165)
        d.ellipse((self._px(hx - 8.5), self._py(hy - 4.2), self._px(hx - 3.5), self._py(hy + 0.2)), fill=(255, 240, 154, 255))

    def _draw_wyvern_boss(self, d: ImageDraw.ImageDraw, bx: float, by: float, t: float, c_main, c_hi):
        flap = math.sin(t * 4.8)
        self._glow_oval(bx, by, 58.0, 44.0, c_main, 95)
        # Sweeping barbed wyvern tail
        t_mid = (bx + 44.0, by + 26.0 + math.sin(t * 3.6) * 10.0)
        t_tip = (bx + 76.0, by + 10.0 + math.cos(t * 3.6) * 14.0)
        draw_quad(d, (self._px(bx + 16), self._py(by + 10)), (self._px(t_mid[0]), self._py(t_mid[1])), (self._px(t_tip[0]), self._py(t_tip[1])), rgba(c_main, 242), ps(3.0), 14)
        d.polygon([(self._px(t_tip[0]), self._py(t_tip[1])), (self._px(t_tip[0] + 10), self._py(t_tip[1] - 5)), (self._px(t_tip[0] + 5), self._py(t_tip[1] + 7))], fill=rgba(c_hi, 245))
        # Far calligraphic curved bat-wing
        w1_el = (bx + 16.0, by - 46.0 - flap * 24.0)
        w1_tp = (bx + 62.0, by - 58.0 - flap * 32.0)
        w1_b = (bx + 36.0, by - 8.0 - flap * 10.0)
        fw_pts = quad_pts((self._px(bx + 4), self._py(by - 8)), (self._px(bx + 8), self._py(by - 34 - flap * 12)), (self._px(w1_el[0]), self._py(w1_el[1])), 8) + quad_pts((self._px(w1_el[0]), self._py(w1_el[1])), (self._px(bx + 42), self._py(by - 62 - flap * 28)), (self._px(w1_tp[0]), self._py(w1_tp[1])), 8) + quad_pts((self._px(w1_tp[0]), self._py(w1_tp[1])), (self._px(bx + 42), self._py(by - 28 - flap * 14)), (self._px(w1_b[0]), self._py(w1_b[1])), 8)
        d.polygon(fw_pts, fill=(18, 6, 12, 228))
        d.line(fw_pts, fill=rgba(c_main, 230), width=max(1, int(ps(1.8))))
        # Muscular calligraphic wyvern chest & arched neck
        b_top = quad_pts((self._px(bx - 14), self._py(by + 2)), (self._px(bx + 6), self._py(by - 16)), (self._px(bx + 24), self._py(by + 8)), 10)
        b_bot = quad_pts((self._px(bx + 24), self._py(by + 8)), (self._px(bx + 4), self._py(by + 24)), (self._px(bx - 14), self._py(by + 2)), 10)
        d.polygon(b_top + b_bot, fill=(14, 6, 10, 248))
        d.line(b_top + b_bot, fill=rgba(c_hi, 245), width=max(1, int(ps(2.0))))
        # Near sweeping curved calligraphic bat-wing with scalloped membrane!
        w2_el = (bx + 2.0, by - 36.0 + flap * 26.0)
        w2_tp = (bx + 54.0, by - 46.0 + flap * 36.0)
        w2_b1 = (bx + 40.0, by + 8.0 + flap * 14.0)
        w2_b2 = (bx + 20.0, by + 12.0 + flap * 8.0)
        nw_lead = quad_pts((self._px(bx), self._py(by - 4)), (self._px(bx - 2), self._py(by - 24 + flap * 14)), (self._px(w2_el[0]), self._py(w2_el[1])), 8) + quad_pts((self._px(w2_el[0]), self._py(w2_el[1])), (self._px(bx + 32), self._py(by - 54 + flap * 32)), (self._px(w2_tp[0]), self._py(w2_tp[1])), 8)
        nw_sc1 = quad_pts((self._px(w2_tp[0]), self._py(w2_tp[1])), (self._px(bx + 38), self._py(by - 18 + flap * 20)), (self._px(w2_b1[0]), self._py(w2_b1[1])), 8)
        nw_sc2 = quad_pts((self._px(w2_b1[0]), self._py(w2_b1[1])), (self._px(bx + 28), self._py(by + 2 + flap * 10)), (self._px(w2_b2[0]), self._py(w2_b2[1])), 8)
        nw_sc3 = quad_pts((self._px(w2_b2[0]), self._py(w2_b2[1])), (self._px(bx + 8), self._py(by + 4)), (self._px(bx), self._py(by - 4)), 6)
        d.polygon(nw_lead + nw_sc1 + nw_sc2 + nw_sc3, fill=(16, 5, 10, 236))
        d.line(nw_lead, fill=rgba(c_hi, 252), width=max(1, int(ps(2.4))))
        d.line(nw_sc1 + nw_sc2 + nw_sc3, fill=rgba(c_main, 235), width=max(1, int(ps(1.65))))
        draw_quad(d, (self._px(w2_el[0]), self._py(w2_el[1])), (self._px(bx + 24), self._py(by - 12 + flap * 18)), (self._px(w2_b1[0]), self._py(w2_b1[1])), rgba(c_main, 215), ps(1.4), 8)
        draw_quad(d, (self._px(w2_el[0]), self._py(w2_el[1])), (self._px(bx + 14), self._py(by - 10 + flap * 14)), (self._px(w2_b2[0]), self._py(w2_b2[1])), rgba(c_main, 215), ps(1.4), 8)
        # Fierce horned Wyvern head facing left
        hx, hy = bx - 26.0, by - 10.0 + math.sin(t * 3.0) * 3.0
        draw_quad(d, (self._px(bx - 4), self._py(by)), (self._px(bx - 16), self._py(by - 12)), (self._px(hx + 6), self._py(hy)), rgba(c_hi, 240), ps(3.6), 10)
        hd = [(self._px(hx - 18), self._py(hy + 2)), (self._px(hx - 4), self._py(hy - 9)), (self._px(hx + 12), self._py(hy - 7)), (self._px(hx + 8), self._py(hy + 8)), (self._px(hx - 12), self._py(hy + 9))]
        d.polygon(hd, fill=(14, 6, 10, 250))
        d.line(hd + [hd[0]], fill=rgba(c_hi, 250), width=max(1, int(ps(2.0))))
        draw_quad(d, (self._px(hx + 4), self._py(hy - 7)), (self._px(hx + 18), self._py(hy - 22)), (self._px(hx + 28), self._py(hy - 16)), rgba(c_hi, 245), ps(2.0), 10)
        self._glow_oval(hx - 5.0, hy - 2.0, 6.5, 5.0, (255, 224, 122), 175)
        d.ellipse((self._px(hx - 7.5), self._py(hy - 4.0), self._px(hx - 2.5), self._py(hy + 0.2)), fill=(255, 248, 178, 255))

    # -----------------------------------------------------------------------
    # Silver Woodland Wolf & Great Horned Owl Companions (Active Combat Assists!)
    # -----------------------------------------------------------------------
    def _draw_companions(self, d: ImageDraw.ImageDraw, t: float, flicker: float, boss_x: float, boss_y: float):
        ep = self.ep
        gy = self.ground_y
        h2 = ep.hit_times[1]

        # 1. Great Horned Owl (continuous 3D swoops — dives to stagger Wraith in Ep 2 & Wyvern in Ep 5!)
        if ep.num in (2, 5):
            # Swooping attack dive right around t=8.4..10.6!
            if 7.6 <= t <= 11.4:
                u = (t - 7.6) / 3.8
                ox = lerp(-24.0, WORLD_W + 28.0, u)
                oy = lerp(168.0, boss_y - 16.0, math.sin(u * math.pi))
                yaw = 0.0
                # Moonlight dive-slash sparkle when passing boss!
                if 0.42 <= u <= 0.62:
                    self._glow_oval(ox, oy, 22.0, 14.0, ep.moon_col, 145)
            else:
                # High moonlit patrol
                u = (t * 0.085) % 1.0
                ox = lerp(WORLD_W + 22.0, -22.0, u)
                oy = 152.0 + math.sin(t * 1.4) * 14.0
                yaw = math.pi
        else:
            u = ((t * 0.065) + ep.num * 0.23) % 1.0
            ox = lerp(-24.0, WORLD_W + 24.0, u)
            oy = 156.0 + math.sin(t * 1.3) * 14.0
            yaw = 0.0
        self._draw_owl_3d(d, ox, oy, yaw, t)

        # 2. Silver Woodland Wolf Companion (flanks Golem in Ep 3, leaps at Wyvern in Ep 5, celebrates in Ep 1/3/5!)
        if ep.num == 1:
            if t < h2 + 1.4:
                return
            u = smoothstep((t - (h2 + 1.4)) / 2.2)
            wx = lerp(-28.0, 68.0, u)
            self._draw_wolf(d, wx, gy + 10.0, facing=1.0, walk_amt=max(0.0, math.sin(u * math.pi)) ** 0.4, walk_ph=t * 7.0, hop=0.0, sit=smoothstep((t - (h2 + 3.6)) / 0.8), happy=True, t=t, flicker=flicker)
        elif ep.num == 3:
            # Wolf dashes in from left (t=7.6..10.4) to flank Golem, leaps back, then sits beside Marrow in victory!
            if t < 7.2:
                return
            if t < 10.2:
                u = (t - 7.2) / 3.0
                wx = lerp(-24.0, 186.0, math.sin(u * math.pi * 0.5))
                hop = abs(math.sin(t * 8.0)) * 5.0
                self._draw_wolf(d, wx, gy + 10.0, facing=1.0, walk_amt=0.95, walk_ph=t * 9.5, hop=hop, sit=0.0, happy=False, t=t, flicker=flicker)
                if 9.3 <= t <= 10.1:
                    self._glow_oval(wx + 18, gy - 10, 16.0, 12.0, (214, 240, 255), 140)
            elif t < 12.2:
                u = smoothstep((t - 10.2) / 2.0)
                wx = lerp(186.0, 66.0, u)
                self._draw_wolf(d, wx, gy + 10.0, facing=-1.0, walk_amt=0.9, walk_ph=t * 9.0, hop=0.0, sit=0.0, happy=False, t=t, flicker=flicker)
            else:
                sit = smoothstep((t - (h2 + 1.6)) / 0.9)
                self._draw_wolf(d, 66.0, gy + 10.0, facing=1.0, walk_amt=0.0, walk_ph=0.0, hop=0.0, sit=sit, happy=(t > h2 + 0.5), t=t, flicker=flicker)
        elif ep.num == 5:
            # Wolf fights alongside Marrow in the Wyvern finale: dodges fire, leaps in silver strike at t=11.0, sits proudly at end!
            if t < 6.0:
                wx = 62.0
                hop = math.sin(clamp((t - 5.4) / 0.6, 0, 1) * math.pi) * 14.0
                self._draw_wolf(d, wx, gy + 10.0, facing=1.0, walk_amt=0.0, walk_ph=0.0, hop=hop, sit=0.0, happy=False, t=t, flicker=flicker)
            elif t < 12.6:
                u = (t - 6.0) / 6.6
                if t < 9.6:
                    wx = 62.0
                    hop = 0.0
                    wa = 0.0
                    fc = 1.0
                elif t < 11.4:
                    lu = (t - 9.6) / 1.8
                    wx = lerp(62.0, 186.0, smoothstep(lu))
                    hop = math.sin(lu * math.pi) * 44.0
                    wa = 0.95
                    fc = 1.0
                    if 10.6 <= t <= 11.4:
                        self._glow_oval(wx + 12, gy - 26, 22.0, 16.0, (220, 244, 255), 160)
                else:
                    ru = smoothstep((t - 11.4) / 1.2)
                    wx = lerp(186.0, 68.0, ru)
                    hop = 0.0
                    wa = 0.9
                    fc = -1.0
                self._draw_wolf(d, wx, gy + 10.0, facing=fc, walk_amt=wa, walk_ph=t * 9.5, hop=hop, sit=0.0, happy=False, t=t, flicker=flicker)
            else:
                sit = smoothstep((t - (h2 + 1.8)) / 1.0)
                self._draw_wolf(d, 68.0, gy + 10.0, facing=1.0, walk_amt=0.0, walk_ph=0.0, hop=0.0, sit=sit, happy=(t > h2 + 0.6), t=t, flicker=flicker)

    def _draw_owl_3d(self, d: ImageDraw.ImageDraw, ox: float, oy: float, yaw: float, t: float):
        ep = self.ep
        cos_y, sin_y = math.cos(yaw), abs(math.sin(yaw))
        wing_col = (196, 214, 232, 240)
        moon_col = rgba(ep.moon_col, 245)
        flap = math.sin(t * 7.2) * 0.72
        for side in (-1.0, 1.0):
            w_up = -4.5 + flap * 10.0
            t_up = -10.5 + flap * 17.0
            wx, wy = side * 12.0 * cos_y, w_up
            tx, ty = side * 24.0 * cos_y, t_up
            p1 = quad_pts((self._px(ox), self._py(oy)), (self._px(ox + wx * 0.5), self._py(oy + wy - 2.0)), (self._px(ox + wx), self._py(oy + wy)), 8)
            p2 = quad_pts((self._px(ox + wx), self._py(oy + wy)), (self._px(ox + (wx + tx) * 0.5), self._py(oy + (wy + ty) * 0.5 - 1.5)), (self._px(ox + tx), self._py(oy + ty)), 8)
            d.line(p1 + p2, fill=moon_col if side > 0 else wing_col, width=max(1, int(ps(1.6))))
        d.ellipse((self._px(ox - 6.5), self._py(oy - 3.6), self._px(ox + 6.5), self._py(oy + 3.6)), fill=(5, 7, 12, 240), outline=wing_col, width=max(1, int(ps(1.4))))
        hx = ox + 6.0 * (1.0 if cos_y >= 0 else -1.0)
        d.ellipse((self._px(hx - 3.2), self._py(oy - 4.2), self._px(hx + 3.2), self._py(oy + 2.2)), fill=(5, 7, 12, 242), outline=wing_col, width=max(1, int(ps(1.3))))
        d.ellipse((self._px(hx + 0.8 * (1 if cos_y >= 0 else -1) - 1.1), self._py(oy - 2.2), self._px(hx + 0.8 * (1 if cos_y >= 0 else -1) + 1.1), self._py(oy)), outline=(255, 206, 108, 250), width=max(1, int(ps(1.1))))

    def _draw_wolf(self, d: ImageDraw.ImageDraw, wx: float, wy: float, facing: float, walk_amt: float, walk_ph: float, hop: float, sit: float, happy: bool, t: float, flicker: float):
        fur = (196, 216, 236, 242)
        far = (112, 136, 164, 215)
        f = facing
        by = wy - hop
        sh_x, sh_y = wx + f * 7.0, by - 14.0 - sit * 2.5
        hp_x, hp_y = wx - f * 9.0, by - 12.5 + sit * 7.5
        # 2-segment forward-gait legs (rc.9 accurate!)
        for idx, (ax, ay, ph_o, is_f, is_near) in enumerate([
            (hp_x - f * 1.2, hp_y + 2.0, math.pi, False, False),
            (sh_x - f * 1.2, sh_y + 2.5, 0.0, True, False),
            (hp_x + f * 1.0, hp_y + 2.0, 0.0, False, True),
            (sh_x + f * 1.0, sh_y + 2.5, math.pi, True, True),
        ]):
            col = fur if is_near else far
            sw = math.sin(walk_ph + ph_o) * walk_amt
            lift = max(0.0, -math.cos(walk_ph + ph_o)) * walk_amt * 4.5
            px_ft = ax + f * sw * 7.0 + (f * 3.0 if (sit > 0.3 and not is_f) else 0.0)
            py_ft = by - lift
            kx = (ax + px_ft) * 0.5 + (f * 2.2 if not is_f else -f * 1.4)
            ky = (ay + py_ft) * 0.5
            d.line([(self._px(ax), self._py(ay)), (self._px(kx), self._py(ky)), (self._px(px_ft), self._py(py_ft))], fill=col, width=max(1, int(ps(1.5))))
        # Bushy wagging tail
        wag = math.sin(t * (7.5 if happy else 3.2)) * 4.0
        draw_quad(d, (self._px(hp_x - f * 3.0), self._py(hp_y)), (self._px(hp_x - f * 12.0), self._py(hp_y - 3.0 + wag * 0.5)), (self._px(hp_x - f * 17.5), self._py(hp_y - 8.5 + wag)), fur, ps(2.1), 10)
        # Flowing calligraphic wolf torso silhouette (graceful arched back & tucked belly!)
        b_top = quad_pts((self._px(sh_x + f * 4.5), self._py(sh_y - 3.5)), (self._px(wx), self._py(lerp(sh_y, hp_y, 0.5) - 5.2)), (self._px(hp_x - f * 4.0), self._py(hp_y - 2.0)), 10)
        b_bot = quad_pts((self._px(hp_x - f * 3.2), self._py(hp_y + 4.2)), (self._px(wx + f * 1.5), self._py(lerp(sh_y, hp_y, 0.5) + 4.6)), (self._px(sh_x + f * 3.8), self._py(sh_y + 5.2)), 10)
        d.polygon(b_top + b_bot, fill=(6, 9, 14, 246))
        d.line(b_top + b_bot + [b_top[0]], fill=fur, width=max(1, int(ps(1.5))))
        # Head + alert ears + glowing eye
        hx, hy = sh_x + f * 8.0, sh_y - 6.5
        hd = [(self._px(hx - f * 4.0), self._py(hy + 4.0)), (self._px(hx - f * 4.5), self._py(hy - 4.0)), (self._px(hx + f * 2.0), self._py(hy - 4.5)), (self._px(hx + f * 8.5), self._py(hy - 0.5)), (self._px(hx + f * 5.0), self._py(hy + 3.5))]
        d.polygon(hd, fill=(6, 9, 14, 248))
        d.line(hd + [hd[0]], fill=fur, width=max(1, int(ps(1.45))))
        d.polygon([(self._px(hx - f * 2.5), self._py(hy - 4.0)), (self._px(hx - f * 4.2), self._py(hy - 9.8)), (self._px(hx + f * 0.6), self._py(hy - 4.5))], fill=(6, 9, 14, 245), outline=fur)
        if happy:
            draw_quad(d, (self._px(hx + f * 0.8), self._py(hy - 0.8)), (self._px(hx + f * 2.4), self._py(hy - 2.3)), (self._px(hx + f * 4.0), self._py(hy - 0.8)), (255, 214, 114, 250), ps(1.35), 8)
        else:
            d.ellipse((self._px(hx + f * 2.2 - 1.3), self._py(hy - 2.4), self._px(hx + f * 2.2 + 1.3), self._py(hy)), fill=(255, 214, 114, 250))

    # -----------------------------------------------------------------------
    # MARROW — Dynamic Standing Combat Knight + Sword Slash Ribbons + Parry!
    # -----------------------------------------------------------------------
    def _draw_marrow_combat(self, d: ImageDraw.ImageDraw, t: float, flicker: float, wind: float, boss_x: float, boss_y: float):
        ep = self.ep
        gy = self.ground_y
        h1, h2 = ep.hit_times

        edge_col = (198, 216, 236, 246)
        dim_edge = (118, 138, 162, 220)
        trim_col = (232, 196, 134, 242)
        scarf_col = (204, 88, 72, 242)
        scarf_hi = (248, 152, 116, 248)
        fire_rim = rgba(ep.fire_inner, 218 * flicker)
        eye_col = (255, 222, 130, 255)

        # Choreograph Marrow's position, jump height, roll angle, stance & sword arc!
        mx = 104.0
        jump_y = 0.0
        roll_u = 0.0       # 0..1 when doing a Dark Souls dodge-roll
        shield_up = 0.0    # 0..1 when bracing shield
        sword_ang = -0.75  # radians (0 = right, -pi/2 = up, +pi/2 = down)
        slash_arc = None   # (cx, cy, r, a0, a1, alpha, style)
        happy = (t >= h2 + 1.8)
        plant_sword = (t >= h2 + 1.2)
        dash_trail = False

        if ep.num == 1:
            # Brace shield against thorns (3.9..6.6) -> blazing dash-slash (7.6..9.6) -> plunging finisher (11.8..13.8)
            if 3.7 <= t <= 6.8:
                shield_up = smoothstep(min((t - 3.7) / 0.25, (6.8 - t) / 0.3))
                mx = 106.0 - 4.0 * shield_up
            elif 7.5 <= t <= 9.8:
                u = (t - 7.5) / 2.3
                if u < 0.52:
                    mx = lerp(104.0, 206.0, smoothstep(u / 0.52))
                    dash_trail = True
                    sword_ang = lerp(-2.2, 0.9, smoothstep((u - 0.30) / 0.25))
                else:
                    mx = lerp(206.0, 108.0, smoothstep((u - 0.52) / 0.48))
                    jump_y = math.sin(((u - 0.52) / 0.48) * math.pi) * 20.0
                if 8.35 <= t <= 9.0:
                    su = (t - 8.35) / 0.65
                    slash_arc = (mx + 14.0, gy - 32.0, 44.0, -135, 40, math.sin(su * math.pi), "ember")
            elif 11.7 <= t <= 13.8:
                u = (t - 11.7) / 2.1
                mx = lerp(108.0, 152.0, smoothstep(min(1.0, u / 0.6)))
                jump_y = math.sin(min(1.0, u / 0.62) * math.pi) * 72.0
                sword_ang = lerp(-2.4, 0.95, smoothstep((u - 0.35) / 0.28))
                dash_trail = (u < 0.62)
                if 12.55 <= t <= 13.25:
                    su = (t - 12.55) / 0.70
                    slash_arc = (mx + 22.0, gy - 38.0 - jump_y * 0.4, 56.0, -145, 55, math.sin(su * math.pi), "sunfire")
            elif plant_sword:
                mx = lerp(152.0, 118.0, smoothstep((t - 13.8) / 1.2))

        elif ep.num == 2:
            # Dark Souls Dodge-Roll under scythe wave (4.7..6.1) -> Dash strike (8.8..10.2) -> 360 Cross-Slash Finisher (11.8..13.4)!
            if 4.7 <= t <= 6.1:
                roll_u = (t - 4.7) / 1.4
                mx = lerp(104.0, 142.0, smoothstep(roll_u))
            elif 6.1 < t < 8.5:
                mx = lerp(142.0, 106.0, smoothstep((t - 6.1) / 1.2))
            elif 8.5 <= t <= 10.2:
                u = (t - 8.5) / 1.7
                mx = lerp(106.0, 184.0, math.sin(u * math.pi))
                jump_y = math.sin(u * math.pi) * 32.0
                dash_trail = True
                sword_ang = lerp(-2.1, 0.7, smoothstep((u - 0.35) / 0.3))
                if 9.15 <= t <= 9.8:
                    slash_arc = (mx + 20.0, gy - 44.0 - jump_y * 0.4, 48.0, -125, 45, math.sin(((t - 9.15) / 0.65) * math.pi), "ember")
            elif 11.7 <= t <= 13.6:
                u = (t - 11.7) / 1.9
                mx = lerp(106.0, 196.0, smoothstep(min(1.0, u / 0.55)))
                jump_y = math.sin(min(1.0, u / 0.7) * math.pi) * 58.0
                dash_trail = (u < 0.65)
                sword_ang = lerp(-2.3, 1.1, smoothstep((u - 0.35) / 0.25))
                if 12.35 <= t <= 13.15:
                    slash_arc = (mx + 18.0, gy - 48.0 - jump_y * 0.3, 58.0, -155, 65, math.sin(((t - 12.35) / 0.8) * math.pi), "cross")
            elif plant_sword:
                mx = lerp(196.0, 118.0, smoothstep((t - 13.6) / 1.4))

        elif ep.num == 3:
            # High acrobatic leap over magma shockwave (5.4..7.2) -> Counter lunge (9.2..10.6) -> Sunfire Core Uppercut (12.4..14.4)!
            if 5.4 <= t <= 7.2:
                u = (t - 5.4) / 1.8
                jump_y = math.sin(u * math.pi) * 66.0
                mx = 104.0 + math.sin(u * math.pi) * 14.0
                sword_ang = -1.35
            elif 9.1 <= t <= 10.6:
                u = (t - 9.1) / 1.5
                mx = lerp(104.0, 184.0, math.sin(u * math.pi))
                dash_trail = True
                sword_ang = lerp(-1.8, 0.6, smoothstep((u - 0.35) / 0.3))
                if 9.55 <= t <= 10.2:
                    slash_arc = (mx + 22.0, gy - 42.0, 48.0, -110, 40, math.sin(((t - 9.55) / 0.65) * math.pi), "ember")
            elif 12.3 <= t <= 14.4:
                u = (t - 12.3) / 2.1
                mx = lerp(104.0, 186.0, smoothstep(min(1.0, u / 0.55)))
                jump_y = math.sin(min(1.0, u / 0.72) * math.pi) * 76.0
                dash_trail = (u < 0.62)
                sword_ang = lerp(0.9, -2.1, smoothstep((u - 0.35) / 0.3))
                if 13.15 <= t <= 13.95:
                    slash_arc = (mx + 22.0, gy - 54.0 - jump_y * 0.25, 60.0, -135, 70, math.sin(((t - 13.15) / 0.8) * math.pi), "sunfire")
            elif plant_sword:
                mx = lerp(186.0, 118.0, smoothstep((t - 14.4) / 1.4))

        elif ep.num == 4:
            # Heroic shield deflection of violet lightning (4.8..7.0) -> Counter parry slash (9.4..10.6) -> Crescent Moon Sever (12.6..14.6)!
            if 4.7 <= t <= 7.1:
                shield_up = smoothstep(min((t - 4.7) / 0.25, (7.1 - t) / 0.3))
                mx = 104.0 - 5.0 * shield_up
            elif 9.3 <= t <= 10.8:
                u = (t - 9.3) / 1.5
                mx = lerp(104.0, 162.0, math.sin(u * math.pi))
                dash_trail = True
                sword_ang = lerp(-2.1, 0.8, smoothstep((u - 0.3) / 0.3))
                if 9.75 <= t <= 10.4:
                    slash_arc = (mx + 20.0, gy - 42.0, 48.0, -130, 50, math.sin(((t - 9.75) / 0.65) * math.pi), "ember")
            elif 12.5 <= t <= 14.6:
                u = (t - 12.5) / 2.1
                mx = lerp(104.0, 188.0, smoothstep(min(1.0, u / 0.55)))
                jump_y = math.sin(min(1.0, u / 0.72) * math.pi) * 74.0
                dash_trail = (u < 0.65)
                sword_ang = lerp(-2.4, 1.0, smoothstep((u - 0.35) / 0.28))
                if 13.35 <= t <= 14.2:
                    slash_arc = (mx + 22.0, gy - 52.0 - jump_y * 0.25, 62.0, -155, 65, math.sin(((t - 13.35) / 0.85) * math.pi), "cross")
            elif plant_sword:
                mx = lerp(188.0, 118.0, smoothstep((t - 14.6) / 1.4))

        elif ep.num == 5:
            # Dragonfire Dodge-Roll (5.6..7.2) -> Soaring Starfall Plunging Slash Finisher (13.2..15.8)!
            if 5.6 <= t <= 7.1:
                roll_u = (t - 5.6) / 1.5
                mx = lerp(104.0, 144.0, smoothstep(roll_u))
            elif 7.1 < t < 13.2:
                mx = lerp(144.0, 108.0, smoothstep((t - 7.1) / 1.6))
                # Sword charges with golden starlight before leap!
                if t >= 11.4:
                    sword_ang = -1.75
            elif 13.2 <= t <= 15.8:
                u = (t - 13.2) / 2.6
                mx = lerp(108.0, 178.0, smoothstep(min(1.0, u / 0.52)))
                jump_y = math.sin(min(1.0, u / 0.74) * math.pi) * 92.0
                dash_trail = (u < 0.65)
                sword_ang = lerp(-2.5, 1.15, smoothstep((u - 0.36) / 0.24))
                if 14.25 <= t <= 15.3:
                    slash_arc = (mx + 24.0, gy - 58.0 - jump_y * 0.25, 72.0, -160, 75, math.sin(((t - 14.25) / 1.05) * math.pi), "starfall")
            elif plant_sword:
                mx = lerp(178.0, 118.0, smoothstep((t - 15.8) / 1.5))

        # Dash afterimage ribbons behind Marrow during high-speed bursts!
        if dash_trail:
            for ai in range(1, 4):
                ax = mx - ai * 12.0
                ay = gy - 26.0 - jump_y * (1.0 - ai * 0.12)
                self._glow_oval(ax, ay, 14.0, 22.0, ep.fire_inner, 65 / ai)
                d.line([(self._px(ax - 8), self._py(ay - 12)), (self._px(ax + 8), self._py(ay + 12))], fill=rgba(ep.fire_inner, 115 / ai), width=max(1, int(ps(2.0))))

        # Dodge-Roll compact spinning knight silhouette with glowing scarlet cape swirl!
        if roll_u > 0.0:
            rcx, rcy = mx, gy - 14.0 - math.sin(roll_u * math.pi) * 8.0
            ang = roll_u * math.pi * 2.0
            self._glow_oval(rcx, rcy, 20.0, 20.0, ep.fire_outer, 110)
            d.ellipse((self._px(rcx - 13), self._py(rcy - 13), self._px(rcx + 13), self._py(rcy + 13)), fill=(6, 8, 12, 244), outline=edge_col, width=max(1, int(ps(1.8))))
            for ri in range(3):
                ra = ang + ri * 2.1
                draw_quad(d, (self._px(rcx + math.cos(ra) * 14), self._py(rcy + math.sin(ra) * 14)), (self._px(rcx + math.cos(ra + 0.9) * 18), self._py(rcy + math.sin(ra + 0.9) * 18)), (self._px(rcx + math.cos(ra + 1.8) * 13), self._py(rcy + math.sin(ra + 1.8) * 13)), scarf_hi, ps(1.9), 8)
            return

        # Standing / Jumping Action Knight Rig!
        breath = math.sin(t * 3.4) * 1.1
        foot_y = gy + 2.0 - jump_y
        hip_x, hip_y = mx, foot_y - 23.0 - breath * 0.4
        sh_x, sh_y = hip_x + 3.0, hip_y - 21.0 - breath

        # 1. Flowing 4-strand heroic battle cape streaming dynamically behind Marrow!
        cape_drag = 22.0 + (18.0 if dash_trail else 0.0) + wind * 8.0
        for ci in range(4):
            f = ci / 3.0
            cw = math.sin(t * 6.5 - ci * 0.9) * 4.2
            c_col = scarf_hi if ci == 0 else (fire_rim if ci == 3 else scarf_col)
            draw_quad(
                d,
                (self._px(sh_x - 4.0), self._py(sh_y + 2.0 + f * 2.0)),
                (self._px(hip_x - cape_drag * 0.55), self._py(hip_y + 4.0 + cw * 0.5)),
                (self._px(hip_x - cape_drag - f * 5.0), self._py(foot_y - 3.0 - jump_y * 0.1 + cw)),
                c_col,
                ps(1.75 if ci in (0, 3) else 1.25),
                12,
            )

        # 2. Articulated armored legs (heroic wide combat stance!)
        stride = 9.0 if jump_y < 4.0 else 6.0
        for side, lx_off, col_l in [(-1, -stride, dim_edge), (1, stride + 2.0, edge_col)]:
            ft_x = hip_x + lx_off
            ft_y = foot_y - (4.0 if (jump_y > 6.0 and side > 0) else 0.0)
            kn_x = (hip_x + ft_x) * 0.5 + 3.2
            kn_y = (hip_y + ft_y) * 0.5
            self._draw_limb(d, (hip_x + side * 2.0, hip_y), (kn_x, kn_y), 2.5, 2.0, col_l, dim_edge)
            self._draw_limb(d, (kn_x, kn_y), (ft_x, ft_y - 3.0), 2.0, 2.2, col_l, dim_edge)
            # Armored greave boot
            d.rounded_rectangle((self._px(ft_x - 3.5), self._py(ft_y - 4.5), self._px(ft_x + 5.5), self._py(ft_y + 0.5)), radius=int(ps(1.5)), fill=(6, 8, 12, 248), outline=col_l, width=max(1, int(ps(1.4))))

        # 3. Far arm + Fluted Heater Shield (raises brightly to block/parry!)
        l_el = (sh_x + 7.0 + shield_up * 4.0, sh_y + 8.0 - shield_up * 4.0)
        l_hn = (sh_x + 13.5 + shield_up * 6.0, sh_y + 9.0 - shield_up * 7.0)
        self._draw_limb(d, (sh_x + 2.0, sh_y + 2.0), l_el, 2.0, 1.7, dim_edge, dim_edge)
        self._draw_limb(d, l_el, l_hn, 1.7, 2.0, edge_col, dim_edge)

        # 4. Sculpted cuirass torso + glowing ember ribcage & heart
        torso = [
            (self._px(sh_x - 5.5), self._py(sh_y + 1.0)),
            (self._px(sh_x + 6.5), self._py(sh_y + 1.5)),
            (self._px(hip_x + 5.0), self._py(hip_y)),
            (self._px(hip_x - 4.8), self._py(hip_y)),
        ]
        d.polygon(torso, fill=(6, 8, 12, 246))
        d.line(torso + [torso[0]], fill=edge_col, width=max(1, int(ps(1.55))))
        hx_c, hy_c = lerp(hip_x, sh_x, 0.58) + 2.0, lerp(hip_y, sh_y, 0.58)
        self._glow_oval(hx_c, hy_c, 8.5, 8.5, ep.fire_inner, 115)
        for ri in range(3):
            ry = sh_y + 5.0 + ri * 3.8
            d.line([(self._px(hx_c - 3.6), self._py(ry)), (self._px(hx_c + 3.6), self._py(ry))], fill=(238, 230, 214, 225), width=max(1, int(ps(1.25))))
        d.ellipse((self._px(hx_c - 1.8), self._py(hy_c - 1.8), self._px(hx_c + 1.8), self._py(hy_c + 1.8)), fill=rgba(ep.fire_inner, 245))

        # 5. Heater Shield on far hand (glowing trim + parry spark bursts!)
        sx, sy = l_hn[0] + 2.5, l_hn[1] + 1.0
        if shield_up > 0.25:
            self._glow_oval(sx + 3.0, sy, 14.0 * shield_up, 18.0 * shield_up, ep.fire_inner, 125 * shield_up)
        sh_poly = [
            (self._px(sx - 4.5), self._py(sy - 11.0)),
            (self._px(sx + 6.5), self._py(sy - 10.5)),
            (self._px(sx + 7.2), self._py(sy + 2.0)),
            (self._px(sx + 1.2), self._py(sy + 12.0)),
            (self._px(sx - 4.8), self._py(sy + 2.0)),
        ]
        d.polygon(sh_poly, fill=(8, 10, 16, 246))
        d.line(sh_poly + [sh_poly[0]], fill=fire_rim if shield_up > 0.3 else trim_col, width=max(1, int(ps(1.75))))
        d.line([(self._px(sx + 1.0), self._py(sy - 7.5)), (self._px(sx + 1.0), self._py(sy + 8.0))], fill=trim_col, width=max(1, int(ps(1.1))))

        # Parry Spark Bursts!
        for pt in ep.parry_times:
            dt = t - pt
            if 0.0 <= dt <= 0.35:
                pu = dt / 0.35
                sp_x, sp_y = sx + 7.0, sy - 2.0
                self._glow_oval(sp_x, sp_y, 24.0 * (1.0 - pu * 0.3), 24.0 * (1.0 - pu * 0.3), ep.fire_inner, 185 * (1.0 - pu))
                for ki in range(8):
                    ang = ki * (math.pi / 4.0) + 0.3
                    r0, r1 = 4.0 + pu * 14.0, 12.0 + pu * 30.0
                    d.line(
                        [(self._px(sp_x + math.cos(ang) * r0), self._py(sp_y + math.sin(ang) * r0)),
                         (self._px(sp_x + math.cos(ang) * r1), self._py(sp_y + math.sin(ang) * r1))],
                        fill=rgba((255, 250, 224), 248 * (1.0 - pu)),
                        width=max(1, int(ps(1.8))),
                    )

        # 6. Near sword arm + Ember-Forged Greatsword!
        if plant_sword:
            r_el = (sh_x + 4.0, sh_y + 10.0)
            r_hn = (sh_x + 11.5, sh_y + 14.5)
            sw_p0 = (r_hn[0] + 1.0, r_hn[1] - 6.0)
            sw_p1 = (r_hn[0] + 1.0, gy + 2.0)
        else:
            r_el = (sh_x - 4.0 + math.cos(sword_ang) * 6.0, sh_y + 9.0 + math.sin(sword_ang) * 4.0)
            r_hn = (r_el[0] + math.cos(sword_ang) * 9.5, r_el[1] + math.sin(sword_ang) * 9.5)
            sw_len = 36.0
            sw_p0 = r_hn
            sw_p1 = (r_hn[0] + math.cos(sword_ang) * sw_len, r_hn[1] + math.sin(sword_ang) * sw_len)

        self._draw_limb(d, (sh_x - 3.0, sh_y + 2.0), r_el, 2.2, 1.85, edge_col, dim_edge)
        self._draw_limb(d, r_el, r_hn, 1.85, 2.1, edge_col, dim_edge)
        # Fluted pauldron
        d.rounded_rectangle((self._px(sh_x - 8.0), self._py(sh_y - 2.0), self._px(sh_x + 2.0), self._py(sh_y + 5.8)), radius=int(ps(3.6)), fill=(6, 8, 12, 248), outline=edge_col, width=max(1, int(ps(1.5))))
        # Glowing Greatsword blade & crossguard!
        blade_glow_a = 175 if (dash_trail or (ep.num == 5 and t >= 11.4 and not plant_sword)) else 105
        self._glow_line(sw_p0, sw_p1, ep.fire_inner, blade_glow_a, 6.5)
        d.line([(self._px(sw_p0[0]), self._py(sw_p0[1])), (self._px(sw_p1[0]), self._py(sw_p1[1]))], fill=(255, 248, 224, 255), width=max(1, int(ps(2.6))))
        # Crossguard perpendicular to blade
        bdx, bdy = sw_p1[0] - sw_p0[0], sw_p1[1] - sw_p0[1]
        bl = max(1.0, math.hypot(bdx, bdy))
        nx, ny = -bdy / bl, bdx / bl
        gx_c, gy_c = sw_p0[0] + bdx / bl * 4.5, sw_p0[1] + bdy / bl * 4.5
        d.line([(self._px(gx_c - nx * 6.5), self._py(gy_c - ny * 6.5)), (self._px(gx_c + nx * 6.5), self._py(gy_c + ny * 6.5))], fill=trim_col, width=max(1, int(ps(2.0))))

        # 7. Dark Souls 3/4 Fluted Knight Helmet + Expressive Glowing Ember Eyes
        hx, hy = sh_x + 1.5, sh_y - 10.2
        helm = [
            (self._px(hx - 5.4), self._py(hy + 7.4)), (self._px(hx - 8.2), self._py(hy + 1.0)),
            (self._px(hx - 7.0), self._py(hy - 5.5)), (self._px(hx - 1.0), self._py(hy - 9.8)),
            (self._px(hx + 6.4), self._py(hy - 5.8)), (self._px(hx + 9.8), self._py(hy - 0.8)),
            (self._px(hx + 6.4), self._py(hy + 6.2)), (self._px(hx - 0.2), self._py(hy + 8.6)),
        ]
        d.polygon(helm, fill=(6, 8, 12, 250))
        d.line(helm + [helm[0]], fill=edge_col, width=max(1, int(ps(1.55))))
        d.line([helm[4], helm[5], helm[6]], fill=fire_rim, width=max(1, int(ps(1.7))))
        d.line([(self._px(hx - 0.8), self._py(hy - 0.9)), (self._px(hx + 8.6), self._py(hy - 0.9))], fill=trim_col, width=max(1, int(ps(1.1))))
        for ex, erx in [(2.2, 1.85), (6.0, 1.25)]:
            self._glow_oval(hx + ex, hy - 0.8, 4.2, 4.2, ep.fire_inner, 145)
            if happy:
                draw_quad(d, (self._px(hx + ex - erx), self._py(hy - 0.3)), (self._px(hx + ex), self._py(hy - 2.3)), (self._px(hx + ex + erx), self._py(hy - 0.3)), eye_col, ps(1.65), 8)
            else:
                # Fierce focused glowing knight eyes!
                d.polygon([(self._px(hx + ex - erx), self._py(hy - 1.7)), (self._px(hx + ex + erx), self._py(hy - 0.9)), (self._px(hx + ex + erx * 0.4), self._py(hy + 0.7)), (self._px(hx + ex - erx * 0.8), self._py(hy + 0.3))], fill=eye_col)

        # 8. Sweeping Tapered Calligraphic Sword Slash Ribbon (velvety glow + razor crescent!)
        if slash_arc is not None:
            scx, scy, sr, a0, a1, sa, style = slash_arc
            outer_u, inner_u = [], []
            for k in range(25):
                f = k / 24.0
                ang = math.radians(lerp(a0, a1, f))
                # Taper needle-thin at tail (f=0), swell wide near leading blade edge (f=0.72), sharpen to tip (f=1)
                thick = (max(0.0, math.sin(f * math.pi)) ** 0.7) * (0.45 + 0.55 * f) * (10.5 if style in ("sunfire", "starfall") else 8.2) * sa
                ro = sr + thick * 0.42
                ri = sr - thick * 0.78
                outer_u.append((scx + math.cos(ang) * ro, scy + math.sin(ang) * ro))
                inner_u.append((scx + math.cos(ang) * ri, scy + math.sin(ang) * ri))
            for k in range(len(outer_u) - 1):
                self._glow_line(outer_u[k], outer_u[k + 1], ep.fire_outer if style != "starfall" else (255, 218, 122), 205 * sa, 12.0)
                self._glow_line(outer_u[k], outer_u[k + 1], (255, 250, 228), 185 * sa, 5.0)
            ribbon_px = [(self._px(x), self._py(y)) for x, y in outer_u] + [(self._px(x), self._py(y)) for x, y in reversed(inner_u)]
            d.polygon(ribbon_px, fill=rgba(ep.fire_inner, 220 * sa))
            d.line([(self._px(x), self._py(y)) for x, y in outer_u], fill=rgba((255, 254, 244), 255 * sa), width=max(1, int(ps(2.2 * sa + 0.8))), joint="curve")
            if style in ("cross", "starfall"):
                # Second tapered diagonal energy slash!
                o2, i2 = [], []
                for k in range(19):
                    f = k / 18.0
                    cx2 = scx - 40.0 + f * 82.0
                    cy2 = scy - 26.0 + f * 52.0 - math.sin(f * math.pi) * 10.0
                    th2 = math.sin(f * math.pi) * 4.8 * sa
                    o2.append((cx2 - th2 * 0.5, cy2 - th2))
                    i2.append((cx2 + th2 * 0.5, cy2 + th2))
                for k in range(len(o2) - 1):
                    self._glow_line(o2[k], o2[k + 1], ep.accent_bright if style == "cross" else ep.fire_inner, 185 * sa, 9.5)
                d.polygon([(self._px(x), self._py(y)) for x, y in o2] + [(self._px(x), self._py(y)) for x, y in reversed(i2)], fill=rgba((255, 252, 238), 235 * sa))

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
        d.line([poly[0], poly[1]], fill=c_hi, width=max(1, int(ps(1.35))))
        d.line([poly[3], poly[2]], fill=c_lo, width=max(1, int(ps(1.15))))

    # -----------------------------------------------------------------------
    # Ambient Glowing Motes
    # -----------------------------------------------------------------------
    def _draw_motes(self, d: ImageDraw.ImageDraw, t: float):
        ep = self.ep
        for bx, by, rx, ry, sp, ph, warm in self.motes:
            fx = bx + math.sin(t * sp + ph) * rx
            fy = by + math.cos(t * sp * 1.2 + ph) * ry
            pulse = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(t * 2.8 + ph * 2.0))
            col = ep.fire_inner if warm else ep.accent_bright
            self._glow_oval(fx, fy, 7.5, 7.5, col, 125 * pulse)
            r = ps(1.55)
            d.ellipse((self._px(fx) - r, self._py(fy) - r, self._px(fx) + r, self._py(fy) + r), fill=rgba(col, 215 * pulse))
            r2 = ps(0.65)
            d.ellipse((self._px(fx) - r2, self._py(fy) - r2, self._px(fx) + r2, self._py(fy) + r2), fill=(255, 255, 255, int(245 * pulse)))

    # -----------------------------------------------------------------------
    # Series Badge, Dark Souls–Inspired Sleek Boss HP Bar & Story Captions
    # -----------------------------------------------------------------------
    def _draw_hud_and_captions(self, d: ImageDraw.ImageDraw, t: float):
        ep = self.ep
        # Top episode header
        badge = f"PIXEL BONE  ·  EPISODE 0{ep.num} / 05"
        tb = d.textbbox((0, 0), badge, font=self.font_pill)
        d.text(((W - (tb[2] - tb[0])) / 2, 102), badge, font=self.font_pill, fill=(215, 224, 238, 178))

        tt = d.textbbox((0, 0), ep.title, font=self.font_title)
        d.text(((W - (tt[2] - tt[0])) / 2, 146), ep.title, font=self.font_title, fill=rgba(ep.fire_inner, 236))

        # Sleek Boss HP Bar (visible from t=1.2 until 1.2s after defeat)
        hp = self._boss_hp(t)
        h2 = ep.hit_times[1]
        if 1.0 <= t <= h2 + 1.4:
            ba = smoothstep(min((t - 1.0) / 0.5, (h2 + 1.4 - t) / 0.6))
            bar_w = 540.0
            bx0, by0 = (W - bar_w) / 2.0, 266.0
            bn = d.textbbox((0, 0), ep.boss_name, font=self.font_boss)
            d.text(((W - (bn[2] - bn[0])) / 2, by0 - 36), ep.boss_name, font=self.font_boss, fill=rgba(ep.accent_bright, 220 * ba))
            d.rounded_rectangle((bx0, by0, bx0 + bar_w, by0 + 13), radius=6, fill=(14, 14, 20, int(195 * ba)), outline=rgba(ep.moon_col, 135 * ba), width=2)
            if hp > 0.005:
                d.rounded_rectangle((bx0 + 2, by0 + 2, bx0 + 2 + (bar_w - 4) * hp, by0 + 11), radius=5, fill=rgba(ep.accent_main, 240 * ba))
        elif h2 + 1.4 < t <= h2 + 4.0:
            # Golden "FOE VANQUISHED" flourish!
            va = smoothstep(min((t - (h2 + 1.4)) / 0.45, (h2 + 4.0 - t) / 0.65))
            vtxt = "FOE VANQUISHED"
            vb = d.textbbox((0, 0), vtxt, font=self.font_victory)
            vw = vb[2] - vb[0]
            vx, vy = (W - vw) / 2, 244.0
            d.text((vx + 2, vy + 3), vtxt, font=self.font_victory, fill=(0, 0, 0, int(195 * va)))
            d.text((vx, vy), vtxt, font=self.font_victory, fill=rgba(ep.fire_inner, 245 * va))

        # Crisp story captions in upper-mid sky (never colliding with moon, owl, or combat!)
        for t0, t1, text in ep.captions:
            if t0 <= t <= t1:
                a = smoothstep(min(clamp((t - t0) / 0.55, 0.0, 1.0), clamp((t1 - t) / 0.55, 0.0, 1.0)))
                lines = text.split("\n")
                base_y = 612.0 + (1.0 - a) * 14.0
                for li, line in enumerate(lines):
                    lb = d.textbbox((0, 0), line, font=self.font_caption)
                    lx = (W - (lb[2] - lb[0])) / 2
                    ly = base_y + li * 66.0
                    d.text((lx + 2, ly + 3), line, font=self.font_caption, fill=(0, 0, 0, int(200 * a)))
                    d.text((lx, ly), line, font=self.font_caption, fill=(252, 246, 236, int(248 * a)))


# ---------------------------------------------------------------------------
# Episode Builder Worker
# ---------------------------------------------------------------------------
def build_episode(ep_idx: int) -> Tuple[int, str, str, int]:
    ep = EPISODES[ep_idx]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

    mp4_path = OUT_DIR / f"Blades of the Night - Episode 0{ep.num} - {ep.title}.mp4"
    wav_path = OUT_DIR / f".tmp_ep0{ep.num}.wav"
    preview_path = PREVIEW_DIR / f"episode_0{ep.num}.jpg"

    synthesize_episode_audio(ep, wav_path)

    renderer = MonsterHuntRenderer(ep)
    total_frames = int(round(ep.duration * FPS))
    preview_idx = int(round(ep.preview_t * FPS))

    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{W}x{H}", "-pix_fmt", "rgb24", "-r", str(FPS),
        "-i", "-",
        "-i", str(wav_path),
        "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", str(SR),
        "-movflags", "+faststart", "-shortest",
        str(mp4_path),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None
    try:
        for fi in range(total_frames):
            frame = renderer.render_frame(fi / FPS)
            if fi == preview_idx:
                frame.save(preview_path, quality=92)
            proc.stdin.write(frame.tobytes())
    finally:
        proc.stdin.close()
    rc = proc.wait()
    if wav_path.exists():
        wav_path.unlink()
    if rc != 0:
        raise RuntimeError(f"FFmpeg failed on Episode {ep.num} with code {rc}")
    return (ep.num, mp4_path.name, str(preview_path), mp4_path.stat().st_size)


def main():
    print(f"Rendering 5 Pixel Bone monster-hunting episodes -> {OUT_DIR}", flush=True)
    with Pool(processes=5) as pool:
        results = pool.map(build_episode, range(len(EPISODES)))
    for num, name, prev, size in sorted(results):
        print(f"  [OK] Ep 0{num}: {name} ({size / (1024 * 1024):.2f} MB) | preview: {prev}", flush=True)


if __name__ == "__main__":
    main()
