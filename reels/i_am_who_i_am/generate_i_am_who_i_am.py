#!/usr/bin/env python3
"""
Pixel Bone — 5-Episode Sequential Light Adventure Anthology:
"I Am, Who I Am" (inspired by "I am, who I am, and I am the present" — light, warm & whimsical!)

Generates 5 HD vertical 9:16 (1080x1920, 30 fps) MP4 episodes with stereo 48 kHz
synthesized cozy bonfire + bright acoustic harp/kalimba + woodland foley audio,
plus crisp preview JPG frames for inspection.

Visuals follow the latest Pixel Bone (v0.1.0-rc.10) flowing calligraphic luminous line art
on pure #000000 OLED:
  - Marrow (3/4 Dark Souls knight with expressive soul-ember eyes & crescent smiles,
    smooth Side <-> Back-View stargazing swivel, 3/4 isometric open book & hinged page flip,
    golden harp, foamy mug & rib-drip gag, firewood toss, and 5-strand flowing cape)
  - Silver Woodland Wolf companion (authentic 2-segment forward trot, deep cat-like play-bow
    stretch, playful firefly hop, and snug curled hearth sleep)
  - Great Horned Nocturnal Owl (unified continuous 3D yaw Side <-> Front <-> Side banked turns)
"""

from __future__ import annotations

import math
import os
import subprocess
import sys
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

# Logical world units matching Pixel Bone Android (320 x 568 scaled cleanly to 1080 x 1920)
SCALE = W / 320.0  # 3.375 px per unit
WORLD_W = 320.0
WORLD_H = H / SCALE  # 568.8889

FONT_SERIF_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
FONT_SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
FONT_SANS_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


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
# Episode Definitions — 5 Sequential Light-Hearted Adventure Chapters
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class EpisodeSpec:
    num: int
    slug: str
    title: str
    biome: str
    duration: float
    sky_top: Tuple[int, int, int]
    moon_col: Tuple[int, int, int]
    fire_outer: Tuple[int, int, int]
    fire_inner: Tuple[int, int, int]
    ground_col: Tuple[int, int, int]
    ff_primary: Tuple[int, int, int]
    ff_secondary: Tuple[int, int, int]
    captions: List[Tuple[float, float, str]]  # (t_start, t_end, text)
    melody_notes: List[Tuple[float, float, float]]  # (t_sec, freq_hz, dur)
    preview_t: float


EPISODES: List[EpisodeSpec] = [
    EpisodeSpec(
        num=1,
        slug="episode_01_the_map_was_upside_down",
        title="The Map Was Upside Down",
        biome="WHISPERING_PINES",
        duration=19.0,
        sky_top=(14, 24, 52),
        moon_col=(236, 242, 255),
        fire_outer=(238, 122, 46),
        fire_inner=(255, 224, 134),
        ground_col=(36, 58, 54),
        ff_primary=(255, 226, 128),
        ff_secondary=(146, 238, 188),
        captions=[
            (1.2, 6.2, "I used to worry about\nlosing my way."),
            (7.0, 12.6, "Turns out, the map was\njust upside down."),
            (13.3, 18.2, "I am still figuring it out —\nand that's okay."),
        ],
        # Light, bouncy C-major pentatonic acoustic harp & kalimba motif
        melody_notes=[
            (0.8, 523.25, 1.4), (1.5, 587.33, 1.2), (2.2, 659.25, 1.5), (3.1, 783.99, 1.8),
            (4.4, 659.25, 1.3), (5.1, 587.33, 1.6),
            (6.8, 523.25, 1.1), (7.3, 659.25, 1.1), (7.8, 783.99, 1.3), (8.6, 1046.50, 1.6),
            (9.6, 880.00, 1.2), (10.3, 783.99, 1.6), (11.3, 659.25, 1.8),
            (13.1, 523.25, 1.4), (13.9, 659.25, 1.4), (14.7, 783.99, 1.5), (15.5, 880.00, 1.6),
            (16.4, 1046.50, 2.4), (17.2, 783.99, 2.0),
        ],
        preview_t=9.8,
    ),
    EpisodeSpec(
        num=2,
        slug="episode_02_the_hat_that_didnt_fit",
        title="The Hat That Didn't Fit",
        biome="BIRCH_LANTERN",
        duration=19.0,
        sky_top=(34, 22, 48),
        moon_col=(255, 238, 214),
        fire_outer=(244, 134, 58),
        fire_inner=(255, 230, 152),
        ground_col=(62, 54, 48),
        ff_primary=(255, 206, 124),
        ff_secondary=(255, 170, 136),
        captions=[
            (1.2, 6.2, "I tried wearing a few different\ntitles along the road."),
            (7.0, 12.6, "None of them fit as nicely\nas being myself."),
            (13.3, 18.2, "I am who I am —\nrattle, lantern, and all."),
        ],
        # Playful warm G-major waltz-like harp plucks
        melody_notes=[
            (0.9, 392.00, 1.3), (1.5, 493.88, 1.2), (2.1, 587.33, 1.4), (2.9, 659.25, 1.5),
            (3.9, 587.33, 1.2), (4.6, 493.88, 1.5), (5.4, 440.00, 1.6),
            (6.9, 392.00, 1.2), (7.5, 587.33, 1.2), (8.2, 659.25, 1.4), (9.0, 783.99, 1.7),
            (10.1, 659.25, 1.2), (10.8, 587.33, 1.5), (11.7, 493.88, 1.7),
            (13.2, 440.00, 1.3), (13.9, 493.88, 1.3), (14.6, 587.33, 1.5), (15.5, 783.99, 2.2),
            (16.5, 659.25, 1.8), (17.2, 783.99, 2.0),
        ],
        preview_t=8.6,
    ),
    EpisodeSpec(
        num=3,
        slug="episode_03_a_detour_worth_taking",
        title="A Detour Worth Taking",
        biome="FIREFLY_MEADOW",
        duration=20.0,
        sky_top=(12, 38, 46),
        moon_col=(224, 250, 240),
        fire_outer=(238, 132, 48),
        fire_inner=(255, 228, 138),
        ground_col=(36, 74, 58),
        ff_primary=(255, 232, 124),
        ff_secondary=(124, 248, 186),
        captions=[
            (1.2, 6.5, "The shortest road isn't always\nthe sweetest one."),
            (7.3, 13.0, "Sometimes a tiny detour\nis the whole adventure."),
            (13.8, 19.2, "Right here is already a\npretty good place to be."),
        ],
        # Joyful sparkling F-Lydian firefly harp dance
        melody_notes=[
            (0.7, 349.23, 1.2), (1.2, 440.00, 1.1), (1.7, 523.25, 1.3), (2.3, 659.25, 1.5),
            (3.1, 587.33, 1.2), (3.7, 523.25, 1.4), (4.5, 440.00, 1.5),
            (6.0, 523.25, 1.1), (6.5, 659.25, 1.1), (7.0, 783.99, 1.3), (7.6, 880.00, 1.4),
            (8.3, 987.77, 1.3), (8.9, 1046.50, 1.6), (9.8, 880.00, 1.3), (10.5, 783.99, 1.5),
            (11.6, 659.25, 1.3), (12.3, 523.25, 1.5),
            (13.6, 440.00, 1.2), (14.2, 523.25, 1.2), (14.8, 659.25, 1.4), (15.5, 783.99, 1.6),
            (16.4, 880.00, 1.8), (17.3, 1046.50, 2.4),
        ],
        preview_t=10.4,
    ),
    EpisodeSpec(
        num=4,
        slug="episode_04_two_bowls_by_the_fire",
        title="Two Bowls by the Fire",
        biome="MISTY_LAKE",
        duration=19.0,
        sky_top=(14, 30, 56),
        moon_col=(228, 242, 255),
        fire_outer=(242, 126, 48),
        fire_inner=(255, 224, 136),
        ground_col=(42, 62, 74),
        ff_primary=(255, 222, 132),
        ff_secondary=(144, 218, 255),
        captions=[
            (1.2, 6.2, "Funny how lighter the pack feels\nwhen you stop carrying yesterday."),
            (7.0, 12.6, "A warm fire, a quiet friend,\nand nowhere to rush."),
            (13.3, 18.2, "I don't need everything figured out\nto enjoy tonight."),
        ],
        # Cozy warm D-major evening hearth melody
        melody_notes=[
            (0.9, 293.66, 1.5), (1.7, 369.99, 1.3), (2.4, 440.00, 1.5), (3.3, 587.33, 1.7),
            (4.5, 554.37, 1.3), (5.2, 440.00, 1.6),
            (6.9, 369.99, 1.2), (7.6, 440.00, 1.3), (8.3, 587.33, 1.4), (9.1, 659.25, 1.6),
            (10.2, 739.99, 1.5), (11.1, 587.33, 1.7),
            (13.1, 440.00, 1.4), (13.9, 554.37, 1.4), (14.7, 587.33, 1.6), (15.6, 739.99, 1.8),
            (16.6, 880.00, 2.2), (17.4, 587.33, 2.0),
        ],
        preview_t=11.0,
    ),
    EpisodeSpec(
        num=5,
        slug="episode_05_here_right_now",
        title="Here, Right Now",
        biome="STARLIGHT_RIDGE",
        duration=21.0,
        sky_top=(16, 22, 54),
        moon_col=(244, 242, 255),
        fire_outer=(244, 130, 52),
        fire_inner=(255, 228, 146),
        ground_col=(44, 54, 72),
        ff_primary=(255, 228, 138),
        ff_secondary=(176, 212, 255),
        captions=[
            (1.2, 6.4, "No heavy past.\nNo noisy hurry."),
            (7.2, 13.0, "Just good company\nbeneath an open sky."),
            (13.8, 20.0, "I am who I am —\nand I am the present."),
        ],
        # Uplifting serene C-major + add9 finale chord progression
        melody_notes=[
            (0.9, 523.25, 1.5), (1.7, 659.25, 1.4), (2.5, 783.99, 1.6), (3.5, 987.77, 1.8),
            (4.8, 783.99, 1.5), (5.7, 659.25, 1.6),
            (7.3, 587.33, 1.4), (8.1, 659.25, 1.4), (8.9, 783.99, 1.6), (9.8, 1046.50, 1.9),
            (11.0, 1174.66, 1.7), (12.0, 1046.50, 1.9),
            (13.8, 523.25, 2.2), (14.6, 659.25, 2.2), (15.4, 783.99, 2.4), (16.3, 1046.50, 3.0),
            (17.4, 1174.66, 2.8), (18.4, 1046.50, 3.0),
        ],
        preview_t=15.5,
    ),
]


# ---------------------------------------------------------------------------
# Audio Synthesis — Cozy, Light, Airy Stereo Bonfire + Acoustic Harp/Kalimba
# ---------------------------------------------------------------------------
def synthesize_episode_audio(ep: EpisodeSpec, wav_path: Path) -> None:
    n = int(ep.duration * SR)
    rng = np.random.default_rng(1000 + ep.num * 77)
    t = np.arange(n, dtype=np.float64) / SR
    left = np.zeros(n, dtype=np.float64)
    right = np.zeros(n, dtype=np.float64)

    # 1. Gentle warm bonfire rumble + airy night breeze (very soft, light, never harsh)
    wn = rng.standard_normal(n)
    # 3-pass simple moving-average lowpass for velvety hearth rumble
    kernel = np.ones(180) / 180.0
    rumble = np.convolve(wn, kernel, mode="same")
    rumble = np.convolve(rumble, np.ones(120) / 120.0, mode="same")
    breeze_env = 0.72 + 0.28 * np.sin(2.0 * math.pi * 0.14 * t + ep.num)
    left += rumble * 0.16 * breeze_env
    right += np.roll(rumble, 420) * 0.16 * breeze_env

    # Soft hearth ember crackles (delicate tiny pops)
    n_pops = int(ep.duration * 9)
    for _ in range(n_pops):
        pos = int(rng.uniform(0.2, ep.duration - 0.3) * SR)
        plen = int(rng.uniform(0.006, 0.020) * SR)
        if pos + plen >= n:
            continue
        pt = np.arange(plen) / SR
        freq = rng.uniform(950.0, 2600.0)
        pop = np.sin(2.0 * math.pi * freq * pt) * np.exp(-pt * rng.uniform(160.0, 340.0)) * rng.uniform(0.025, 0.075)
        pan = rng.uniform(0.35, 0.72)
        left[pos : pos + plen] += pop * (1.0 - pan)
        right[pos : pos + plen] += pop * pan

    # 2. Warm major pad drone (super soft airy fifths so it feels uplifting & cozy)
    root_hz = {1: 130.81, 2: 146.83, 3: 174.61, 4: 146.83, 5: 130.81}[ep.num]
    pad = (
        0.55 * np.sin(2.0 * math.pi * root_hz * t)
        + 0.30 * np.sin(2.0 * math.pi * (root_hz * 1.5) * t + 0.4)
        + 0.18 * np.sin(2.0 * math.pi * (root_hz * 2.0) * t + 1.1)
    )
    pad_env = 0.032 * (0.75 + 0.25 * np.sin(2.0 * math.pi * 0.11 * t))
    left += pad * pad_env
    right += pad * pad_env * 0.96

    # 3. Light, sparkling acoustic harp + kalimba plucks!
    for idx, (t0, freq, dur) in enumerate(ep.melody_notes):
        pos = int(t0 * SR)
        mlen = int(min(dur, ep.duration - t0) * SR)
        if pos < 0 or mlen <= 0 or pos >= n:
            continue
        mlen = min(mlen, n - pos)
        nt = np.arange(mlen) / SR
        # Soft plucked harp attack + warm harmonic sparkle
        attack = np.minimum(1.0, nt / 0.012)
        decay = np.exp(-nt * 2.2)
        body = (
            1.00 * np.sin(2.0 * math.pi * freq * nt)
            + 0.36 * np.sin(2.0 * math.pi * (freq * 2.0) * nt) * np.exp(-nt * 3.8)
            + 0.14 * np.sin(2.0 * math.pi * (freq * 3.0) * nt) * np.exp(-nt * 6.5)
        )
        note = body * attack * decay * 0.115
        pan = 0.36 + 0.28 * (idx % 3) / 2.0
        left[pos : pos + mlen] += note * (1.0 - pan * 0.5)
        right[pos : pos + mlen] += note * (0.5 + pan * 0.5)

    # 4. Gentle playful episode foley accents
    # Soft distant nocturnal owl coo (warm gentle sine glide, light & cozy!)
    if ep.num in (1, 2, 3, 5):
        owl_t = {1: 4.0, 2: 7.4, 3: 11.4, 5: 10.6}[ep.num]
        for h_off, h_dur, h_f0, h_f1 in [(0.0, 0.24, 430.0, 390.0), (0.36, 0.42, 415.0, 350.0)]:
            pos = int((owl_t + h_off) * SR)
            hlen = int(h_dur * SR)
            if pos + hlen < n:
                ht = np.arange(hlen) / SR
                f_inst = h_f0 + (h_f1 - h_f0) * (ht / h_dur)
                phase = 2.0 * math.pi * np.cumsum(f_inst) / SR
                env = np.sin(math.pi * ht / h_dur) ** 1.4
                hoo = np.sin(phase) * env * 0.048
                left[pos : pos + hlen] += hoo * 0.38
                right[pos : pos + hlen] += hoo * 0.62

    # Ep 4 cheerful mug clink & firewood whoosh-burst!
    if ep.num == 4:
        # Firewood log landing burst at t=5.4s
        pos = int(5.4 * SR)
        blen = int(0.45 * SR)
        if pos + blen < n:
            bt = np.arange(blen) / SR
            burst = rng.standard_normal(blen) * np.exp(-bt * 9.0) * 0.14
            burst = np.convolve(burst, np.ones(18) / 18.0, mode="same")
            left[pos : pos + blen] += burst * 0.5
            right[pos : pos + blen] += burst * 0.6
        # Cozy glass/tankard chime at t=10.6s
        pos = int(10.6 * SR)
        clen = int(0.55 * SR)
        if pos + clen < n:
            ct = np.arange(clen) / SR
            clink = (np.sin(2.0 * math.pi * 1760.0 * ct) + 0.5 * np.sin(2.0 * math.pi * 2637.0 * ct)) * np.exp(-ct * 8.5) * 0.055
            left[pos : pos + clen] += clink * 0.55
            right[pos : pos + clen] += clink * 0.45

    # Soft evening meadow crickets (very airy subtle shimmer)
    c_env = (np.sin(2.0 * math.pi * 2.2 * t) > 0.35).astype(np.float64)
    c_smooth = np.convolve(c_env, np.ones(600) / 600.0, mode="same")
    cricket = np.sin(2.0 * math.pi * 4180.0 * t) * c_smooth * 0.008
    left += cricket * 0.65
    right += cricket * 0.35

    # Gentle fade-in (0.8s) and fade-out (1.3s)
    fade_in = np.minimum(1.0, t / 0.8)
    fade_out = np.minimum(1.0, (ep.duration - t) / 1.3)
    env_all = np.clip(fade_in * fade_out, 0.0, 1.0)
    left = np.tanh(left * env_all * 1.15) * 0.86
    right = np.tanh(right * env_all * 1.15) * 0.86

    stereo = np.empty(n * 2, dtype=np.int16)
    stereo[0::2] = np.clip(left * 32767.0, -32767, 32767).astype(np.int16)
    stereo[1::2] = np.clip(right * 32767.0, -32767, 32767).astype(np.int16)

    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(stereo.tobytes())


# ---------------------------------------------------------------------------
# Procedural Pixel Bone Flowing Line-Art Frame Renderer
# ---------------------------------------------------------------------------
class PixelBoneSceneRenderer:
    def __init__(self, ep: EpisodeSpec):
        self.ep = ep
        self.rng = np.random.default_rng(4200 + ep.num * 91)
        self.ground_y = 434.0
        self.hero_x = 122.0
        self.hero_y = self.ground_y - 11.0
        self.fire_x = 190.0
        self.fire_y = self.ground_y - 3.0
        self.sword_x = 236.0
        self.sword_y = self.ground_y + 2.0

        # Precompute sky backdrop gradient (pure OLED #000000 below 44%)
        self.sky_bg = Image.new("RGB", (W, H), (0, 0, 0))
        top_h = int(H * 0.44)
        arr = np.zeros((H, W, 3), dtype=np.uint8)
        ys = np.linspace(0.0, 1.0, top_h)[:, None]
        for c in range(3):
            arr[:top_h, :, c] = np.clip(ep.sky_top[c] * (1.0 - ys) ** 1.35, 0, 255).astype(np.uint8)
        self.sky_bg = Image.fromarray(arr, mode="RGB")

        # Stars
        self.stars = [
            (
                float(self.rng.uniform(0.04, 0.96)) * WORLD_W,
                float(self.rng.uniform(0.04, 0.46)) * WORLD_H,
                float(self.rng.uniform(0.85, 2.0)),
                float(self.rng.uniform(0.0, 6.28)),
                float(self.rng.uniform(0.9, 2.3)),
            )
            for _ in range(44)
        ]

        # Fireflies
        n_ff = 22 if ep.biome == "FIREFLY_MEADOW" else 13
        self.fireflies = [
            (
                float(self.rng.uniform(16.0, WORLD_W - 16.0)),
                float(self.rng.uniform(160.0, self.ground_y - 24.0)),
                float(self.rng.uniform(10.0, 26.0)),
                float(self.rng.uniform(6.0, 18.0)),
                float(self.rng.uniform(0.28, 0.65)),
                float(self.rng.uniform(0.0, 6.28)),
                bool(i % 3 != 0),
            )
            for i in range(n_ff)
        ]

        # Fonts
        self.font_pill = ImageFont.truetype(FONT_SANS_BOLD, 26)
        self.font_title = ImageFont.truetype(FONT_SERIF, 34)
        self.font_caption = ImageFont.truetype(FONT_SERIF_BOLD, 50)

    def _glow_oval(self, cx_u: float, cy_u: float, rx_u: float, ry_u: float, rgb: Tuple[int, int, int], alpha: float):
        gx, gy = px(cx_u) * 0.25, py(cy_u) * 0.25
        grx, gry = ps(rx_u) * 0.25, ps(ry_u) * 0.25
        self._gd.ellipse((gx - grx, gy - gry, gx + grx, gy + gry), fill=rgba(rgb, alpha))

    def render_frame(self, t: float) -> Image.Image:
        ep = self.ep
        base = self.sky_bg.copy().convert("RGBA")
        glow = Image.new("RGBA", (W // 4, H // 4), (0, 0, 0, 0))
        self._gd = ImageDraw.Draw(glow, "RGBA")
        overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay, "RGBA")

        flicker = 0.93 + 0.045 * math.sin(t * 4.6) + 0.025 * math.sin(t * 8.1 + 1.1)
        if ep.num == 4 and 5.3 <= t <= 7.8:
            # Stoked bonfire burst when Marrow tosses wood in Ep 4!
            flicker += 0.45 * math.exp(-((t - 5.6) ** 2) / 0.9)
        wind = 0.25 + 0.20 * math.sin(t * 0.55)

        # 1. Stars, constellations (Ep 5 blooms strongly!), shooting star, crescent moon
        self._draw_sky_elements(d, t)

        # 2. Biome backdrop (pines, curved birch + hanging lanterns, meadow hills, misty lake, valley ridge)
        self._draw_biome_backdrop(d, t, wind)

        # 3. Mossy ground + warm breathing firelight glow pool
        self._draw_ground_and_fire_glow(d, t, flicker)

        # 4. Sitting log, trail lantern staff, backpack, pierced Dark Souls sword
        self._draw_camp_props(d, t, flicker)

        # 5. Soft curling bonfire smoke wisps
        self._draw_smoke(d, t, wind)

        # 6. MARROW — Flowing Calligraphic Knight (episode-specific light adventure choreography!)
        self._draw_marrow(d, t, flicker, wind)

        # 7. Calm hypnotic multi-ribbon bonfire + rising embers
        self._draw_bonfire_and_embers(d, t, flicker, wind)

        # 8. SILVER WOODLAND WOLF COMPANION (forward 2-segment trot, cat-stretch, firefly hop, curled nap!)
        self._draw_wolf_companion(d, t, flicker)

        # 9. GREAT HORNED OWL (unified continuous 3D yaw Side <-> Front <-> Side flight!)
        self._draw_owl_3d(d, t)

        # 10. Dancing nocturnal fireflies
        self._draw_fireflies(d, t)

        # 11. Subtle top series badge + light airy story captions
        self._draw_typography(d, t)

        # Composite velvety Gaussian-blurred glow layer cleanly between sky backdrop and crisp calligraphic line art!
        glow_soft = glow.filter(ImageFilter.GaussianBlur(radius=9.5)).resize((W, H), Image.Resampling.BILINEAR)
        out = Image.alpha_composite(Image.alpha_composite(base, glow_soft), overlay).convert("RGB")

        # Gentle fade-in / fade-out
        fade = clamp(min(t / 0.65, (ep.duration - t) / 0.85), 0.0, 1.0)
        if fade < 0.995:
            out = Image.eval(out, lambda v: int(v * fade))
        return out

    # -----------------------------------------------------------------------
    # Sky, Constellations & Crescent Moon
    # -----------------------------------------------------------------------
    def _draw_sky_elements(self, d: ImageDraw.ImageDraw, t: float):
        ep = self.ep
        for sx, sy, sz, ph, sp in self.stars:
            tw = 0.45 + 0.55 * math.sin(t * sp + ph)
            a = int(55 + 185 * tw)
            r = ps(sz * 0.62)
            d.ellipse((px(sx) - r, py(sy) - r, px(sx) + r, py(sy) + r), fill=rgba(ep.moon_col, a))

        # Blooming golden constellations (prominent in Ep 5 Starlight Ridge, gentle hint in Ep 3)
        const_alpha = 0.0
        if ep.num == 5:
            const_alpha = smoothstep((t - 6.5) / 4.0) * (0.72 + 0.28 * math.sin(t * 0.9))
        elif ep.num == 3:
            const_alpha = 0.22 * (0.65 + 0.35 * math.sin(t * 0.8))
        if const_alpha > 0.03:
            c_a = [(0.16, 0.22), (0.27, 0.18), (0.39, 0.21), (0.48, 0.16), (0.58, 0.21)]
            c_b = [(0.19, 0.31), (0.31, 0.28), (0.43, 0.33), (0.54, 0.29)]
            for grp in (c_a, c_b):
                for i in range(len(grp) - 1):
                    x0, y0 = px(grp[i][0] * WORLD_W), py(grp[i][1] * WORLD_H)
                    x1, y1 = px(grp[i + 1][0] * WORLD_W), py(grp[i + 1][1] * WORLD_H)
                    d.line([(x0, y0), (x1, y1)], fill=rgba(ep.moon_col, 95 * const_alpha), width=max(1, int(ps(0.85))))
                for gx, gy in grp:
                    ux, uy = gx * WORLD_W, gy * WORLD_H
                    cx, cy = px(ux), py(uy)
                    r = ps(1.55)
                    self._glow_oval(ux, uy, 6.5, 6.5, ep.moon_col, 110 * const_alpha)
                    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=rgba((255, 255, 255), 235 * const_alpha))

        # Shooting star sparkle once per episode
        st_t0 = 3.6 + ep.num * 2.1
        if st_t0 <= t <= st_t0 + 0.85:
            u = (t - st_t0) / 0.85
            sx = lerp(WORLD_W * 0.16, WORLD_W * 0.62, u)
            sy = lerp(WORLD_H * 0.10, WORLD_H * 0.22, u)
            fa = math.sin(u * math.pi)
            d.line([(px(sx - 24), py(sy - 8)), (px(sx), py(sy))], fill=rgba((255, 246, 214), 235 * fa), width=int(ps(1.6)))
            r = ps(2.0)
            self._glow_oval(sx, sy, 6.0, 6.0, (255, 246, 214), 140 * fa)
            d.ellipse((px(sx) - r, py(sy) - r, px(sx) + r, py(sy) + r), fill=rgba((255, 255, 255), 245 * fa))

        # Pure vector crescent moon + velvety soft radial moon halo!
        mux, muy = WORLD_W * 0.78, WORLD_H * 0.165
        mx, my, mr = px(mux), py(muy), ps(14.0)
        self._glow_oval(mux, muy, 36.0, 36.0, ep.moon_col, 68)
        self._glow_oval(mux, muy, 20.0, 20.0, ep.moon_col, 105)
        pts = []
        for i in range(25):
            ang = math.radians(52.0 + 256.0 * (i / 24.0))
            pts.append((mx + math.cos(ang) * mr, my + math.sin(ang) * mr))
        p_end = pts[-1]
        p_start = pts[0]
        inner = quad_pts(p_end, (mx - mr * 0.42, my), p_start, steps=16)
        pts.extend(inner[1:-1])
        d.polygon(pts, fill=rgba(ep.moon_col, 248))

    # -----------------------------------------------------------------------
    # 5 Distinct Sequential Biome Backdrops
    # -----------------------------------------------------------------------
    def _draw_biome_backdrop(self, d: ImageDraw.ImageDraw, t: float, wind: float):
        ep = self.ep
        gy = self.ground_y
        sway = math.sin(t * 0.85) * 2.0 + wind * 3.2

        if ep.biome == "BIRCH_LANTERN":
            trunks = [0.06, 0.15, 0.24, 0.78, 0.87, 0.95]
            for i, xf in enumerate(trunks):
                bx = WORLD_W * xf
                h_u = 148.0 + (i % 3) * 32.0
                lean = (1.0 if i < 3 else -1.0) * (4.0 + (i % 2) * 3.0) + sway * 0.6
                hb = 3.2 - (i % 3) * 0.4
                ht = hb * 0.48
                mid_x, mid_y = bx + lean * 0.45, gy - h_u * 0.52
                top_x, top_y = bx + lean, gy - h_u
                p_l = quad_pts((px(bx - hb), py(gy + 8)), (px(mid_x - hb * 0.72), py(mid_y)), (px(top_x - ht), py(top_y)), 12)
                p_r = quad_pts((px(top_x + ht), py(top_y)), (px(mid_x + hb * 0.72), py(mid_y)), (px(bx + hb), py(gy + 8)), 12)
                d.polygon(p_l + p_r, fill=(5, 7, 11, 232))
                d.line(p_l, fill=(195, 204, 218, 175), width=max(1, int(ps(1.25))))
                d.line(p_r, fill=(140, 152, 170, 145), width=max(1, int(ps(1.05))))
                for k in range(5):
                    frac = 0.18 + k * 0.15
                    lx = bx + lean * frac
                    ly = gy - h_u * frac
                    d.line([(px(lx - 1.5), py(ly)), (px(lx + 1.5), py(ly))], fill=(140, 152, 168, 130), width=max(1, int(ps(0.75))))
            # Hanging glowing warm lanterns with velvety soft radial light halos!
            for idx, (lx, ly) in enumerate([(52.0, 290.0), (88.0, 316.0), (266.0, 296.0), (294.0, 326.0)]):
                lsw = math.sin(t * 1.4 + idx * 1.7) * 3.0 + wind * 2.5
                cx, cy = lx + lsw, ly + 12.0
                d.line([(px(lx), py(ly - 18.0)), (px(cx), py(cy - 5.0))], fill=(195, 176, 150, 140), width=max(1, int(ps(0.8))))
                self._glow_oval(cx, cy, 18.0, 18.0, ep.fire_inner, 105)
                d.ellipse((px(cx - 4.4), py(cy - 5.4), px(cx + 4.4), py(cy + 5.4)), fill=(16, 12, 8, 225), outline=rgba(ep.fire_inner, 225), width=max(1, int(ps(1.3))))
                d.ellipse((px(cx - 2.0), py(cy - 2.0), px(cx + 2.0), py(cy + 2.0)), fill=rgba((255, 246, 210), 225))

        elif ep.biome == "MISTY_LAKE":
            # Luminous moonlit lake shimmer band clearly visible behind the hearth clearing!
            lake_top = gy - 54.0
            self._glow_oval(160.0, gy - 32.0, 140.0, 22.0, (96, 148, 212), 55)
            d.line([(px(16), py(lake_top)), (px(304), py(lake_top))], fill=rgba(ep.moon_col, 72), width=max(1, int(ps(1.0))))
            for ri in range(8):
                ry = lake_top + 6.0 + ri * 5.2
                sh = math.sin(t * 1.3 + ri * 0.9) * 5.0
                d.line([(px(28 + sh), py(ry)), (px(292 + sh), py(ry))], fill=rgba(ep.moon_col, 52 + (ri % 3) * 16), width=max(1, int(ps(1.05))))
            # Shimmering moon reflection column on lake
            for ri in range(7):
                ry = lake_top + 5.0 + ri * 5.8
                rw = 18.0 - ri * 1.5 + math.sin(t * 2.1 + ri) * 3.0
                d.line([(px(248 - rw), py(ry)), (px(248 + rw), py(ry))], fill=rgba(ep.moon_col, 145 - ri * 14), width=max(1, int(ps(1.35))))
            for bx, bh in [(24.0, 142.0), (48.0, 112.0), (276.0, 118.0), (300.0, 148.0)]:
                self._draw_pine(d, bx, gy - 8.0, bh, sway, (66, 94, 116))

        elif ep.biome == "STARLIGHT_RIDGE":
            pts_far = quad_pts((px(0), py(gy - 34)), (px(160), py(gy - 78)), (px(320), py(gy - 30)), 24)
            d.polygon(pts_far + [(W, py(gy + 10)), (0, py(gy + 10))], fill=(6, 10, 20, 225))
            d.line(pts_far, fill=rgba(ep.moon_col, 72), width=max(1, int(ps(1.1))))
            for vx, vy, vp in [(58, gy - 26, 0.3), (84, gy - 20, 1.4), (242, gy - 24, 2.2), (268, gy - 18, 3.1)]:
                tw = 0.65 + 0.35 * math.sin(t * 2.0 + vp)
                r = ps(1.4)
                self._glow_oval(vx, vy, 5.5, 5.5, ep.fire_inner, 105 * tw)
                d.ellipse((px(vx) - r, py(vy) - r, px(vx) + r, py(vy) + r), fill=rgba(ep.fire_inner, 215 * tw))
            for bx, bh in [(22.0, 128.0), (296.0, 132.0)]:
                self._draw_pine(d, bx, gy - 2.0, bh, sway, (76, 94, 124))

        elif ep.biome == "FIREFLY_MEADOW":
            pts_h = quad_pts((px(0), py(gy - 22)), (px(160), py(gy - 58)), (px(320), py(gy - 18)), 24)
            d.polygon(pts_h + [(W, py(gy + 10)), (0, py(gy + 10))], fill=(5, 13, 12, 230))
            d.line(pts_h, fill=(68, 126, 98, 125), width=max(1, int(ps(1.15))))
            for rx in [20, 36, 54, 72, 256, 274, 290, 304]:
                rh = 24.0 + (rx % 17)
                rsw = sway * 1.4 + math.sin(t * 1.5 + rx * 0.2) * 2.5
                draw_quad(d, (px(rx), py(gy + 4)), (px(rx + rsw * 0.4), py(gy - rh * 0.55)), (px(rx + rsw), py(gy - rh)), (74, 134, 102, 165), ps(1.15), 10)
            for bx, bh in [(24.0, 120.0), (296.0, 126.0)]:
                self._draw_pine(d, bx, gy - 4.0, bh, sway, (56, 104, 88))

        else:
            for bx, bh in [(22.0, 152.0), (48.0, 122.0), (74.0, 96.0), (252.0, 102.0), (278.0, 130.0), (302.0, 156.0)]:
                self._draw_pine(d, bx, gy - 2.0, bh, sway, (64, 92, 108))

    def _draw_pine(self, d: ImageDraw.ImageDraw, bx: float, by: float, h_u: float, sway: float, col: Tuple[int, int, int]):
        top_x = bx + sway * 0.65
        top_y = by - h_u
        d.line([(px(bx), py(by + 8)), (px(top_x), py(top_y + 10))], fill=rgba(col, 115), width=max(1, int(ps(1.5))))
        for tier in range(4):
            f = tier / 4.0
            ty = by - h_u * (0.28 + f * 0.68)
            tx = bx + sway * (0.2 + f * 0.45)
            w_u = (1.0 - f * 0.62) * 22.0
            draw_quad(d, (px(tx - w_u), py(ty + 11)), (px(tx - w_u * 0.35), py(ty + 1)), (px(tx), py(ty - 8)), rgba(col, 170), ps(1.25), 10)
            draw_quad(d, (px(tx), py(ty - 8)), (px(tx + w_u * 0.35), py(ty + 1)), (px(tx + w_u), py(ty + 11)), rgba(col, 155), ps(1.25), 10)

    # -----------------------------------------------------------------------
    # Ground & Breathing Firelight Pool
    # -----------------------------------------------------------------------
    def _draw_ground_and_fire_glow(self, d: ImageDraw.ImageDraw, t: float, flicker: float):
        ep = self.ep
        gy = self.ground_y
        pts = []
        for i in range(33):
            x = WORLD_W * (i / 32.0)
            y = gy + math.sin(i * 0.38 + ep.num) * 2.6
            pts.append((px(x), py(y)))
        d.polygon(pts + [(W, H), (0, H)], fill=(3, 5, 7, 175))
        d.line(pts, fill=rgba(ep.ground_col, 195), width=max(1, int(ps(1.5))))

        # Velvety breathing warm campfire glow pool (drawn onto soft radial glow layer!)
        self._glow_oval(self.fire_x, self.fire_y + 4.0, 128.0 * flicker, 42.0 * flicker, ep.fire_outer, 110)
        self._glow_oval(self.fire_x, self.fire_y - 6.0, 62.0 * flicker, 36.0 * flicker, ep.fire_inner, 105)

        for gx in [24, 56, 94, 152, 224, 272, 298]:
            sw = math.sin(t * 1.7 + gx * 0.15) * 1.8
            gy0 = gy + 16.0 + (gx % 14)
            draw_quad(d, (px(gx), py(gy0)), (px(gx - 2 + sw * 0.5), py(gy0 - 4)), (px(gx - 4 + sw), py(gy0 - 7.5)), rgba(ep.ground_col, 165), ps(1.0), 6)
            draw_quad(d, (px(gx), py(gy0)), (px(gx + 2 + sw * 0.5), py(gy0 - 4.5)), (px(gx + 4 + sw), py(gy0 - 8.2)), rgba(ep.ground_col, 145), ps(1.0), 6)

    # -----------------------------------------------------------------------
    # Sitting Log, Trail Lantern Staff, Backpack & Pierced Sword
    # -----------------------------------------------------------------------
    def _draw_camp_props(self, d: ImageDraw.ImageDraw, t: float, flicker: float):
        ep = self.ep
        hx, hy = self.hero_x, self.hero_y

        lift_lantern = smoothstep((t - 16.8) / 1.4) if ep.num == 5 else 0.0
        if lift_lantern < 0.85:
            st_x0, st_y0 = hx - 22.0, hy + 16.0
            st_x1, st_y1 = hx - 30.0, hy - 48.0
            d.line([(px(st_x0), py(st_y0)), (px(st_x1), py(st_y1))], fill=(142, 114, 90, 215), width=max(1, int(ps(1.8))))
            draw_quad(d, (px(st_x1), py(st_y1)), (px(st_x1 + 5.5), py(st_y1 - 4.5)), (px(st_x1 + 9.0), py(st_y1 + 2.0)), (178, 148, 116, 215), ps(1.4), 8)
            sw = math.sin(t * 1.8) * 1.4
            lx, ly = st_x1 + 9.0 + sw, st_y1 + 8.5
            self._glow_oval(lx, ly, 16.0, 16.0, ep.fire_inner, 115 * flicker)
            d.rounded_rectangle((px(lx - 3.6), py(ly - 4.5), px(lx + 3.6), py(ly + 4.5)), radius=int(ps(1.6)), fill=(10, 9, 8, 235), outline=rgba(ep.fire_inner, 235), width=max(1, int(ps(1.3))))
            d.ellipse((px(lx - 1.6), py(ly - 1.6), px(lx + 1.6), py(ly + 1.6)), fill=(255, 248, 218, 235))

        px0, py0 = hx - 24.0, hy + 10.0
        d.rounded_rectangle((px(px0 - 7.5), py(py0 - 7.5), px(px0 + 7.5), py(py0 + 6.5)), radius=int(ps(3.2)), fill=(7, 9, 13, 240), outline=(146, 116, 88, 215), width=max(1, int(ps(1.4))))
        d.line([(px(px0 - 5.5), py(py0 - 1.5)), (px(px0 + 5.5), py(py0 - 1.5))], fill=(198, 162, 116, 195), width=max(1, int(ps(1.1))))

        log_l, log_r, log_y = hx - 23.0, hx + 21.0, hy + 7.5
        d.rounded_rectangle((px(log_l), py(log_y - 5.8), px(log_r), py(log_y + 6.2)), radius=int(ps(5.0)), fill=(6, 8, 11, 245), outline=(156, 116, 84, 225), width=max(1, int(ps(1.55))))
        d.ellipse((px(log_r - 9.5), py(log_y - 5.4), px(log_r - 0.5), py(log_y + 5.8)), fill=(9, 10, 14, 245), outline=rgba(ep.fire_inner, 195 * flicker), width=max(1, int(ps(1.4))))
        d.ellipse((px(log_r - 6.8), py(log_y - 2.6), px(log_r - 3.2), py(log_y + 2.8)), outline=(188, 144, 102, 165), width=max(1, int(ps(0.95))))

        sx, sy = self.sword_x, self.sword_y
        d.line([(px(sx), py(sy)), (px(sx + 6.5), py(sy - 36.0))], fill=(198, 214, 232, 225), width=max(1, int(ps(2.2))))
        d.line([(px(sx + 1.0), py(sy - 1.0)), (px(sx + 6.5), py(sy - 35.0))], fill=rgba(ep.fire_inner, 165 * flicker), width=max(1, int(ps(1.1))))
        draw_quad(d, (px(sx - 2.5), py(sy - 30.5)), (px(sx + 5.5), py(sy - 29.0)), (px(sx + 13.5), py(sy - 33.5)), (226, 194, 134, 235), ps(2.1), 10)
        d.line([(px(sx + 6.5), py(sy - 31.0)), (px(sx + 8.5), py(sy - 41.0))], fill=(168, 136, 104, 225), width=max(1, int(ps(1.8))))
        r_p = ps(1.9)
        d.ellipse((px(sx + 8.5) - r_p, py(sy - 41.5) - r_p, px(sx + 8.5) + r_p, py(sy - 41.5) + r_p), fill=(12, 14, 18, 240), outline=(232, 198, 138, 235), width=max(1, int(ps(1.25))))

    # -----------------------------------------------------------------------
    # Soft Curling Smoke Wisps (feathered on glow layer!)
    # -----------------------------------------------------------------------
    def _draw_smoke(self, d: ImageDraw.ImageDraw, t: float, wind: float):
        for i in range(6):
            u = ((t * 0.24 + i / 6.0) % 1.0)
            sx = self.fire_x + math.sin(u * 5.2 + i) * 7.0 + wind * u * 22.0
            sy = self.fire_y - 24.0 - u * 88.0
            sr = 6.0 + u * 11.0
            a = math.sin(u * math.pi) * 44.0
            self._glow_oval(sx, sy, sr, sr, (170, 190, 214), a)

    # -----------------------------------------------------------------------
    # MARROW — Latest Flowing Calligraphic Dark Souls Knight (v0.1.0-rc.10!)
    # -----------------------------------------------------------------------
    def _draw_marrow(self, d: ImageDraw.ImageDraw, t: float, flicker: float, wind: float):
        ep = self.ep
        hip_x = self.hero_x + 1.5
        hip_y = self.hero_y - 3.5
        breath = math.sin(t * 1.45) * 0.75

        edge_col = (188, 206, 226, 240)
        dim_edge = (114, 132, 154, 210)
        trim_col = (224, 188, 130, 235)
        scarf_col = (198, 92, 74, 235)
        scarf_hi = (242, 152, 118, 240)
        fire_rim = rgba(ep.fire_inner, 205 * flicker)
        eye_col = (255, 206, 108, 250)

        # Episode 5 smooth Side -> Back-View Stargazing swivel (starts at t=5.0s, completes smoothly by t=6.8s!)
        if ep.num == 5 and t >= 5.0:
            bv = smoothstep((t - 5.0) / 1.8)
            if bv >= 0.50:
                self._draw_marrow_back_view(d, t, hip_x, hip_y, flicker, wind, (bv - 0.50) / 0.50)
                return
            turn_u = smoothstep(bv / 0.50)
        else:
            turn_u = 0.0

        # Episode-specific light pose expressions & kinematics!
        happy = False
        head_tilt = math.sin(t * 0.8) * 2.5
        lean = 1.0
        if ep.num == 1:
            # Reading upside-down map-book -> curious head tilts -> wolf nudges -> realizes & laughs (t>=10.5)!
            lean = 2.8 if t < 11.5 else 0.8
            if t < 8.5:
                head_tilt = 14.0 + math.sin(t * 1.8) * 6.0
            elif t < 10.6:
                head_tilt = 18.0 * math.sin((t - 8.5) * 3.2)  # funny double-take tilt!
            else:
                head_tilt = -5.0 + math.sin(t * 2.2) * 3.0
                happy = True
        elif ep.num == 2:
            # Trying funny wizard hat (t:2..7) -> owl swoops -> chuckles & clinks foamy mug (t>=10.5)!
            happy = t >= 8.2
            head_tilt = -8.0 if t >= 10.5 else math.sin(t * 1.4) * 5.0
        elif ep.num == 3:
            # Strumming joyful harp while wolf chases fireflies!
            happy = t >= 4.0
            head_tilt = math.sin(t * 2.2) * 6.5 - 2.0
            lean = 1.5
        elif ep.num == 4:
            # Tossing firewood log (t:4.4..5.4) -> cozy mug toast with funny rib-drip!
            if 4.0 <= t <= 5.4:
                lean = 5.5
                head_tilt = 8.0
            else:
                happy = t >= 6.8
                head_tilt = -10.0 * smoothstep(math.sin(max(0.0, t - 9.0) * 1.4)) if t >= 9.0 else 4.0
        elif ep.num == 5:
            happy = t >= 2.0
            lean = (1.0 - turn_u) * 1.0

        sh_x = hip_x + lean
        sh_y = hip_y - 22.0 + breath
        far_sh_x = lerp(sh_x + 4.0, hip_x + 7.4, turn_u)
        near_sh_x = lerp(sh_x - 1.8, hip_x - 7.4, turn_u)

        # Arm targets per episode
        l_el = (sh_x + 7.0, sh_y + 10.5)
        l_hn = (hip_x + 11.0, hip_y + 3.0)
        r_el = (sh_x - 3.0, sh_y + 10.5)
        r_hn = (hip_x + 6.0, hip_y + 2.5)
        page_pg = 0.0
        book_flip_upside_down = False
        mug_lift = 0.0

        if ep.num == 1:
            # 3/4 isometric open map-book!
            bx, by = sh_x + 15.0, sh_y + 9.2
            l_el, l_hn = (sh_x + 8.6, sh_y + 10.6), (bx - 1.0, by + 4.2)
            # Flip a page at t=3.2..4.6, flip map right-side up at t=10.6!
            if 3.2 <= t <= 4.8:
                page_pg = (t - 3.2) / 1.6
            book_flip_upside_down = t < 10.6
            rest_r = (bx + 3.4, by + 5.2)
            if 0.01 < page_pg < 0.72:
                p = smoothstep(page_pg / 0.72)
                ang = math.pi * p
                c, s = 0.5 + 0.5 * math.cos(ang), math.sin(ang)
                ox = lerp(-7.2, 7.8, c) - s * 4.8
                oy = lerp(-3.0, 1.8, c) - s * 8.2
                r_hn = (bx - 3.2 + ox * 0.84, by + 3.7 + oy * 0.84)
                r_el = (sh_x + 5.6 + ox * 0.16, sh_y + 11.2 - s * 2.8)
            elif page_pg >= 0.72:
                rs = smoothstep((page_pg - 0.72) / 0.28)
                r_hn = (lerp(bx - 9.2, rest_r[0], rs), lerp(by + 1.2, rest_r[1], rs) + math.sin(rs * math.pi) * 1.4)
                r_el = (sh_x + 6.0, sh_y + 11.4)
            else:
                r_hn = rest_r
                r_el = (sh_x + 6.2, sh_y + 11.4)
        elif ep.num == 2:
            if t < 9.5:
                # Reaching lightly up to adjust comical oversized wizard hat!
                adj = smoothstep(math.sin(clamp((t - 2.0) / 5.5, 0.0, 1.0) * math.pi))
                r_el = (lerp(sh_x - 2.0, sh_x + 6.0, adj), lerp(sh_y + 10.0, sh_y - 4.0, adj))
                r_hn = (lerp(hip_x + 6.0, sh_x + 7.0, adj), lerp(hip_y + 2.0, sh_y - 14.0, adj))
            else:
                # Cheerful foamy ale mug toast!
                mug_lift = smoothstep((t - 10.0) / 1.0) * (0.75 + 0.25 * math.sin(t * 2.2))
                r_el = (sh_x + 5.8, sh_y + 9.2 - mug_lift * 6.0)
                r_hn = (sh_x + 14.2 - mug_lift * 1.8, sh_y + 3.6 - mug_lift * 8.5)
        elif ep.num == 3:
            # Bouncy golden harp strumming!
            hx0, hy0 = sh_x + 14.5, sh_y + 6.0
            pluck = math.sin(t * 5.2) * 4.5
            l_el, l_hn = (sh_x + 8.5, sh_y + 10.0), (hx0 + 3.2, hy0 + 4.2)
            r_el, r_hn = (sh_x + 5.2, sh_y + 10.2), (hx0 - 0.8, hy0 + pluck)
        elif ep.num == 4:
            if t < 5.3:
                # Winding up and tossing firewood log into bonfire!
                wind_u = smoothstep((t - 3.6) / 1.2)
                l_el = (sh_x + 8.5 + wind_u * 5.0, sh_y + 10.0 - wind_u * 4.0)
                l_hn = (sh_x + 16.5 + wind_u * 8.0, sh_y + 9.2 - wind_u * 5.8)
                r_el = (sh_x + 5.8 + wind_u * 6.0, sh_y + 10.2 - wind_u * 4.2)
                r_hn = (sh_x + 14.5 + wind_u * 9.0, sh_y + 9.6 - wind_u * 6.0)
            elif t < 8.4:
                # Warming gauntlets joyfully over newly stoked fire!
                rub = math.sin(t * 5.0) * 1.4
                l_el, l_hn = (sh_x + 10.5, sh_y + 9.2), (sh_x + 21.0, sh_y + 6.2 - rub)
                r_el, r_hn = (sh_x + 7.2, sh_y + 10.4), (sh_x + 19.0, sh_y + 7.4 + rub)
            else:
                # Cheerful foamy mug toast + classic funny rib-drip!
                mug_lift = smoothstep((t - 9.0) / 0.9) * (0.65 + 0.35 * math.sin((t - 9.0) * 1.8))
                r_el = (sh_x + 5.8, sh_y + 9.2 - mug_lift * 6.0)
                r_hn = (sh_x + 13.8 - mug_lift * 2.0, sh_y + 3.6 - mug_lift * 8.4)
        elif ep.num == 5:
            # Smoothly braces hands onto log as he swivels into back-view!
            l_el = (lerp(sh_x + 7.0, hip_x + 7.2, turn_u), sh_y + 10.6)
            l_hn = (lerp(hip_x + 10.5, hip_x + 9.2, turn_u), hip_y + 3.0)
            r_el = (lerp(sh_x - 3.0, hip_x - 7.2, turn_u), sh_y + 10.6)
            r_hn = (lerp(hip_x + 5.5, hip_x - 9.2, turn_u), hip_y + 3.0)

        # 1. Flowing 3-strand cape behind back
        w1 = math.sin(t * 2.1) * 2.2 + wind * 4.0
        w2 = math.sin(t * 2.1 - 1.35) * 3.4 + wind * 5.8
        for si in range(3):
            bx0 = lerp(sh_x - 5.2 + si * 1.2, near_sh_x + 1.0 + si * 1.6, turn_u)
            by0 = sh_y + 2.0 + si * 1.0
            mx0 = hip_x - 13.0 + si * 1.4 - w1 * (0.85 - si * 0.14)
            my0 = hip_y - 5.0 + si * 1.8
            tx0 = hip_x - 19.5 + si * 3.2 - w2 * (1.0 - si * 0.16)
            ty0 = hip_y + 9.6 - si * 1.1 + math.sin(t * 2.4 - si) * 1.4
            col = scarf_hi if si == 0 else (scarf_col if si == 1 else (138, 66, 56, 200))
            draw_quad(d, (px(bx0), py(by0)), (px(mx0), py(my0)), (px(tx0), py(ty0)), col, ps(1.55 - si * 0.22), 14)

        # 2. Far arm
        self._draw_armor_limb(d, (far_sh_x, sh_y + 2.0), l_el, 2.2, 1.8, dim_edge, dim_edge, None)
        self._draw_armor_limb(d, l_el, l_hn, 1.8, 2.1, dim_edge, dim_edge, None)

        # 3. Armored legs (swinging gently on log, tucking away cleanly during Ep 5 turn!)
        if turn_u < 0.92:
            lq = 1.0 - turn_u * 0.85
            sw_a = math.sin(t * 1.7) * 2.4 * lq
            sw_b = math.sin(t * 1.7 + 2.1) * 2.4 * lq
            # Far leg
            kb = (hip_x + 8.8 * lq, hip_y + 3.8)
            fb = (kb[0] + (1.6 + sw_b) * lq, kb[1] + 12.2)
            self._draw_armor_limb(d, (hip_x + 2.2 * lq, hip_y + 0.6), kb, 2.5, 2.0, dim_edge, dim_edge, None)
            self._draw_armor_limb(d, kb, fb, 2.0, 1.8, dim_edge, dim_edge, None)
            d.rounded_rectangle((px(fb[0] - 2.2), py(fb[1] - 1.6), px(fb[0] + 4.8), py(fb[1] + 2.2)), radius=int(ps(1.4)), fill=(6, 8, 12, 240), outline=dim_edge, width=max(1, int(ps(1.2))))
            # Near leg
            ka = (hip_x + 6.0 * lq, hip_y + 4.4)
            fa = (ka[0] + (1.0 + sw_a) * lq, ka[1] + 12.2)
            self._draw_armor_limb(d, (hip_x - 1.2 * lq, hip_y + 0.6), ka, 2.6, 2.1, edge_col, dim_edge, fire_rim)
            self._draw_armor_limb(d, ka, fa, 2.1, 1.9, edge_col, dim_edge, fire_rim)
            d.rounded_rectangle((px(fa[0] - 2.2), py(fa[1] - 1.6), px(fa[0] + 5.2), py(fa[1] + 2.2)), radius=int(ps(1.4)), fill=(6, 8, 12, 245), outline=edge_col, width=max(1, int(ps(1.3))))

        # 4. 3/4 Dark Souls Cuirass, Glowing Ribs & Pulsing Soul-Ember Heart
        mid_x, mid_y = (sh_x + hip_x) * 0.5, (sh_y + hip_y) * 0.5
        c_pts = (
            [(px(sh_x - 5.6), py(sh_y + 1.4))]
            + quad_pts((px(sh_x - 5.6), py(sh_y + 1.4)), (px(sh_x + 0.6), py(sh_y - 1.2)), (px(sh_x + 6.4), py(sh_y + 1.8)), 8)
            + quad_pts((px(sh_x + 6.4), py(sh_y + 1.8)), (px(mid_x + 7.8), py(mid_y - 1.2)), (px(hip_x + 5.4), py(hip_y - 3.0)), 8)
            + [(px(hip_x - 4.8), py(hip_y - 3.0))]
            + quad_pts((px(hip_x - 4.8), py(hip_y - 3.0)), (px(mid_x - 6.2), py(mid_y + 0.5)), (px(sh_x - 5.6), py(sh_y + 1.4)), 8)
        )
        d.polygon(c_pts, fill=(5, 7, 11, 242))
        draw_quad(d, (px(sh_x - 5.6), py(sh_y + 1.4)), (px(mid_x - 6.2), py(mid_y + 0.5)), (px(hip_x - 4.8), py(hip_y - 3.0)), edge_col, ps(1.45), 10)
        draw_quad(d, (px(sh_x + 6.4), py(sh_y + 1.8)), (px(mid_x + 7.8), py(mid_y - 1.2)), (px(hip_x + 5.4), py(hip_y - 3.0)), fire_rim, ps(1.6), 10)

        # Glowing ribs & ember heart
        hp = 0.82 + 0.18 * math.sin(t * 2.5)
        hx_c, hy_c = lerp(hip_x, sh_x, 0.56) + 2.2, lerp(hip_y, sh_y, 0.56)
        self._glow_oval(hx_c, hy_c, 8.2, 8.2, ep.fire_inner, 118 * hp)
        for ri in range(3):
            rf = 0.24 + ri * 0.21
            rx = lerp(sh_x, hip_x, rf) + 1.8
            ry = sh_y + 5.2 + ri * 3.8
            rw = 4.5 - ri * 0.5
            draw_quad(d, (px(rx - rw), py(ry - 0.8)), (px(rx + 0.8), py(ry + 1.9)), (px(rx + rw), py(ry - 0.6)), (235, 228, 212, 230), ps(1.3), 8)
        d.ellipse((px(hx_c - 2.0 * hp), py(hy_c - 2.0 * hp), px(hx_c + 2.0 * hp), py(hy_c + 2.0 * hp)), fill=rgba(ep.fire_inner, 240))
        d.ellipse((px(hx_c - 0.8), py(hy_c - 0.8), px(hx_c + 0.8), py(hy_c + 0.8)), fill=(255, 255, 255, 255))

        # 5. Sweeping back-cape curtain during Ep 5 turn
        if turn_u > 0.08:
            sw = (turn_u - 0.08) / 0.92
            ct_l, ct_r = near_sh_x + 0.8, lerp(sh_x - 3.5, far_sh_x - 0.6, sw)
            cb_l, cb_r = hip_x - 9.8, lerp(hip_x - 4.0, hip_x + 8.6, sw)
            d.polygon([(px(ct_l), py(sh_y + 2.4)), (px(cb_l), py(hip_y + 13.8)), (px(cb_r), py(hip_y + 13.4)), (px(ct_r), py(sh_y + 2.4))], fill=(5, 7, 11, int(242 * sw)))

        # Scarf collar & flowing ribbons
        draw_quad(d, (px(sh_x - 5.2), py(sh_y + 0.2)), (px(sh_x + 0.8), py(sh_y + 2.4)), (px(sh_x + 5.8), py(sh_y + 0.6)), scarf_col, ps(2.0), 10)
        sc_m = (sh_x - 12.0 - wind * 4.5, sh_y + 4.4 + math.sin(t * 2.4) * 2.0)
        sc_t = (sc_m[0] - 12.5 - wind * 6.0, sc_m[1] + 2.6 + math.sin(t * 2.4 - 1.3) * 3.2)
        draw_quad(d, (px(sh_x - 4.2), py(sh_y + 0.8)), (px(sc_m[0]), py(sc_m[1])), (px(sc_t[0]), py(sc_t[1])), scarf_hi, ps(1.55), 12)

        # 6. Episode Activity Props (3/4 Open Map-Book, Golden Harp, Foamy Tankard & Rib-Drip, Split Firewood!)
        if ep.num == 1:
            self._draw_book_34(d, l_hn[0] + 1.0, l_hn[1] - 4.2, page_pg, upside_down=book_flip_upside_down, t=t)
        elif ep.num == 2 and t >= 9.5:
            self._draw_tankard(d, r_hn[0] + 2.0, r_hn[1] - 1.2, mug_lift)
        elif ep.num == 3:
            self._draw_harp(d, l_hn[0] - 3.2, l_hn[1] - 4.2, t)
        elif ep.num == 4:
            if t < 5.0:
                # Holding split firewood log before toss
                wx, wy = (l_hn[0] + r_hn[0]) * 0.5, (l_hn[1] + r_hn[1]) * 0.5
                d.rounded_rectangle((px(wx - 8.0), py(wy - 2.6), px(wx + 8.0), py(wy + 2.6)), radius=int(ps(2.0)), fill=(8, 9, 12, 240), outline=(192, 138, 96, 240), width=max(1, int(ps(1.45))))
            elif t < 5.65:
                # Spinning flying firewood log arcing into bonfire!
                u = (t - 5.0) / 0.65
                lx = lerp(r_hn[0], self.fire_x, u)
                ly = lerp(r_hn[1], self.fire_y - 2.0, u) - math.sin(u * math.pi) * 26.0
                ang = u * 2.8
                dx_l, dy_l = math.cos(ang) * 7.5, math.sin(ang) * 7.5
                d.line([(px(lx - dx_l), py(ly - dy_l)), (px(lx + dx_l), py(ly + dy_l))], fill=(214, 152, 102, 245), width=max(1, int(ps(4.2))))
            elif t >= 8.8:
                self._draw_tankard(d, r_hn[0] + 2.0, r_hn[1] - 1.2, mug_lift)
                # Classic funny golden foam drop slipping gently through Marrow's glowing ribs!
                du = ((t - 9.2) % 1.6) / 1.6
                if t >= 9.4 and du < 0.85:
                    ddx = hip_x + 3.0 + math.sin(du * 6.0) * 1.2
                    ddy = hip_y - 14.0 + du * du * 24.0
                    dr = ps(1.55)
                    d.ellipse((px(ddx) - dr, py(ddy) - dr, px(ddx) + dr, py(ddy) + dr), fill=(255, 214, 114, 235))

        # 7. Near arm + Sculpted Fluted Pauldron
        self._draw_armor_limb(d, (near_sh_x, sh_y + 2.6), r_el, 2.2, 1.85, edge_col, dim_edge, fire_rim)
        self._draw_armor_limb(d, r_el, r_hn, 1.85, 2.2, edge_col, dim_edge, fire_rim)
        d.rounded_rectangle((px(r_hn[0] - 2.4), py(r_hn[1] - 1.8), px(r_hn[0] + 2.4), py(r_hn[1] + 1.8)), radius=int(ps(1.4)), fill=(6, 8, 12, 245), outline=edge_col, width=max(1, int(ps(1.25))))
        # Near fluted pauldron
        d.rounded_rectangle((px(near_sh_x - 4.8), py(sh_y - 1.4), px(near_sh_x + 4.8), py(sh_y + 6.0)), radius=int(ps(3.8)), fill=(6, 8, 12, 245), outline=edge_col, width=max(1, int(ps(1.45))))
        draw_quad(d, (px(near_sh_x - 4.2), py(sh_y + 4.0)), (px(near_sh_x), py(sh_y + 6.4)), (px(near_sh_x + 4.2), py(sh_y + 3.8)), trim_col, ps(1.15), 8)

        # 8. True 3/4 Dark Souls Fluted Helmet with Expressive Soul-Ember Eyes!
        helm_x = lerp(sh_x + 1.2, hip_x, turn_u)
        helm_y = sh_y - 10.6
        self._draw_helmet_34(d, helm_x, helm_y, head_tilt, happy, t, edge_col, trim_col, fire_rim, eye_col, ep)

        # Ep 2 comical oversized wizard hat balanced playfully on Marrow's helmet (t=1.2..8.2)!
        if ep.num == 2 and 0.8 <= t <= 9.2:
            if t < 7.8:
                wob = math.sin(t * 2.8) * 2.2
                hx_w, hy_w = helm_x + wob * 0.4, helm_y - 5.2
                hat_pts = [(px(hx_w - 14.5), py(hy_w)), (px(hx_w - 4.0), py(hy_w - 22.0 + wob * 0.5)), (px(hx_w + 14.5), py(hy_w + 0.5))]
                d.polygon(hat_pts, fill=(10, 12, 24, 240))
                d.line(hat_pts + [hat_pts[0]], fill=(166, 134, 234, 240), width=max(1, int(ps(1.5))))
                d.line([(px(hx_w - 8.5), py(hy_w - 2.6)), (px(hx_w + 8.5), py(hy_w - 2.4))], fill=trim_col, width=max(1, int(ps(1.3))))
            else:
                # Gently blown aside by the passing owl's breeze & tumbling softly onto the grass!
                u = (t - 7.8) / 1.4
                hx_w = helm_x - u * 34.0
                hy_w = helm_y - 5.2 + u * u * 38.0 - math.sin(u * math.pi) * 10.0
                d.polygon([(px(hx_w - 11), py(hy_w)), (px(hx_w - 2), py(hy_w - 16)), (px(hx_w + 11), py(hy_w))], fill=(10, 12, 24, int(230 * (1 - u * 0.3))), outline=(166, 134, 234, int(230 * (1 - u * 0.3))))

    def _draw_marrow_back_view(self, d: ImageDraw.ImageDraw, t: float, cx: float, hip_y: float, flicker: float, wind: float, turn_v: float):
        ep = self.ep
        v = smoothstep(turn_v)
        edge_col = (188, 206, 226, 240)
        dim_edge = (114, 132, 154, 210)
        trim_col = (224, 188, 130, 235)
        scarf_col = (198, 92, 74, 235)
        scarf_hi = (242, 152, 118, 240)
        fire_rim = rgba(ep.fire_inner, 205 * flicker)

        slow_breath = math.sin(t * 0.65) * 0.95 * v
        gaze_yaw = math.sin(t * 0.35) * 2.2 * v
        sh_y = hip_y - 22.0 - slow_breath
        sh_half = lerp(7.4, 10.6, v)
        sh_l, sh_r = cx - sh_half, cx + sh_half

        # Left arm rests calmly on log; right arm lifts glowing trail lantern in cheerful final toast (t >= 16.5)!
        toast_u = smoothstep((t - 16.5) / 1.4)
        l_el, l_hn = (lerp(cx - 7.2, sh_l - 4.8, v), sh_y + 10.8), (lerp(cx - 9.2, cx - 17.5, v), hip_y + 3.2)
        r_el = (lerp(cx + 7.2, sh_r + 5.2, v), lerp(sh_y + 10.8, sh_y - 1.5, toast_u))
        r_hn = (lerp(cx + 9.2, cx + 16.8, v) + toast_u * 4.0, lerp(hip_y + 2.8, sh_y - 15.0, toast_u))
        self._draw_armor_limb(d, (sh_l, sh_y + 2.2), l_el, 2.2, 1.85, edge_col, dim_edge, None)
        self._draw_armor_limb(d, l_el, l_hn, 1.85, 2.2, edge_col, dim_edge, None)
        self._draw_armor_limb(d, (sh_r, sh_y + 2.2), r_el, 2.2, 1.85, fire_rim, dim_edge, fire_rim)
        self._draw_armor_limb(d, r_el, r_hn, 1.85, 2.2, fire_rim, dim_edge, fire_rim)

        # Cheerful raised golden trail lantern toast in Ep 5 finale!
        if toast_u > 0.15:
            lx, ly = r_hn[0] + 2.0, r_hn[1] - 4.0
            self._glow_oval(lx, ly, 20.0 * toast_u, 20.0 * toast_u, ep.fire_inner, 135 * toast_u * flicker)
            d.rounded_rectangle((px(lx - 3.8), py(ly - 5.0), px(lx + 3.8), py(ly + 4.5)), radius=int(ps(1.6)), fill=(10, 9, 8, int(240 * toast_u)), outline=rgba(ep.fire_inner, 240 * toast_u), width=max(1, int(ps(1.4))))
            d.ellipse((px(lx - 1.8), py(ly - 1.8), px(lx + 1.8), py(ly + 1.8)), fill=rgba((255, 250, 224), 245 * toast_u))

        # 5-Strand Flowing Calligraphic Knight Cape draping over the timber log!
        w1 = math.sin(t * 1.6) * 2.0 + wind * 3.0
        w2 = math.sin(t * 1.6 - 1.25) * 3.2 + wind * 4.5
        cb_y = hip_y + 14.0
        cb_l = cx - lerp(9.8, 14.8, v) - w2 * 0.42
        cb_r = cx + lerp(8.6, 14.2, v) - w2 * 0.32
        d.polygon(
            [(px(sh_l + 0.8), py(sh_y + 2.5)), (px(cb_l), py(cb_y)), (px((cb_l + cb_r) * 0.5), py(cb_y + 2.6)), (px(cb_r), py(cb_y - 0.4)), (px(sh_r - 0.8), py(sh_y + 2.5))],
            fill=(5, 7, 11, 245),
        )
        for si in range(5):
            f = si / 4.0
            bx0 = lerp(sh_l + 0.8, sh_r - 0.8, f)
            ex0 = lerp(cb_l, cb_r, f)
            mx0 = lerp(bx0, ex0, 0.55) - w1 * 0.30
            col = fire_rim if si == 4 else (scarf_hi if si == 0 else (scarf_col if si in (1, 3) else (160, 98, 86, 210)))
            draw_quad(d, (px(bx0), py(sh_y + 2.6)), (px(mx0), py(lerp(sh_y, hip_y, 0.58))), (px(ex0), py(cb_y - abs(f - 0.5) * 1.5)), col, ps(1.4 if si in (0, 4) else 1.1), 12)
        draw_quad(d, (px(cb_l), py(cb_y)), (px((cb_l + cb_r) * 0.5), py(cb_y + 2.6)), (px(cb_r), py(cb_y - 0.4)), scarf_hi, ps(1.2), 12)

        # Twin symmetrical fluted pauldrons
        for side in (-1, 1):
            px_p = cx + side * sh_half
            d.rounded_rectangle((px(px_p - 4.8), py(sh_y - 1.6), px(px_p + 4.8), py(sh_y + 5.5)), radius=int(ps(3.6)), fill=(6, 8, 12, 245), outline=fire_rim if side > 0 else edge_col, width=max(1, int(ps(1.45))))
            draw_quad(d, (px(px_p - 4.0), py(sh_y + 3.2)), (px(px_p), py(sh_y + 5.6)), (px(px_p + 4.0), py(sh_y + 3.2)), trim_col, ps(1.1), 8)

        # Back-view fluted knight helmet gazing gently up at the constellations!
        hx = cx + gaze_yaw * 0.35
        hy = sh_y - 10.2 - math.sin(t * 0.42) * 0.9 * v
        crest_x = hx + (1.0 - v) * 4.0 + gaze_yaw * 0.65
        d.ellipse((px(hx - 7.8), py(hy - 9.2), px(hx + 7.8), py(hy + 8.6)), fill=(5, 7, 11, 248), outline=edge_col, width=max(1, int(ps(1.5))))
        draw_quad(d, (px(crest_x), py(hy - 8.6)), (px(crest_x + gaze_yaw * 0.15), py(hy)), (px(hx + (1.0 - v) * 3.0), py(hy + 8.2)), (236, 232, 220, 235), ps(1.35), 10)
        draw_quad(d, (px(hx + 7.4), py(hy - 4.2)), (px(hx + 8.2), py(hy + 2.0)), (px(hx + 5.4), py(hy + 7.6)), fire_rim, ps(1.6), 10)
        draw_quad(d, (px(hx - 6.6), py(hy + 4.4)), (px(hx), py(hy + 6.6)), (px(hx + 6.6), py(hy + 4.4)), trim_col, ps(1.15), 8)

    def _draw_armor_limb(self, d: ImageDraw.ImageDraw, p0, p1, w0, w1, c_hi, c_lo, fire_rim):
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dy)
        if L < 0.4:
            return
        nx, ny = -dy / L, dx / L
        a0, b0 = (p0[0] + nx * w0, p0[1] + ny * w0), (p0[0] - nx * w0, p0[1] - ny * w0)
        a1, b1 = (p1[0] + nx * w1, p1[1] + ny * w1), (p1[0] - nx * w1, p1[1] - ny * w1)
        d.polygon([(px(a0[0]), py(a0[1])), (px(a1[0]), py(a1[1])), (px(b1[0]), py(b1[1])), (px(b0[0]), py(b0[1]))], fill=(5, 7, 11, 238))
        d.line([(px(a0[0]), py(a0[1])), (px(a1[0]), py(a1[1]))], fill=fire_rim or c_hi, width=max(1, int(ps(1.35))))
        d.line([(px(b0[0]), py(b0[1])), (px(b1[0]), py(b1[1]))], fill=c_lo, width=max(1, int(ps(1.15))))

    def _draw_helmet_34(self, d: ImageDraw.ImageDraw, hx: float, hy: float, tilt_deg: float, happy: bool, t: float, edge_col, trim_col, fire_rim, eye_col, ep: EpisodeSpec):
        # Rotate local helmet points around neck base (hx, hy + 8)
        rad = math.radians(tilt_deg)
        cs, sn = math.cos(rad), math.sin(rad)

        def rt(lx: float, ly: float) -> Tuple[float, float]:
            dx, dy = lx, ly - 8.0
            return (px(hx + dx * cs - dy * sn), py(hy + 8.0 + dx * sn + dy * cs))

        # Sculpted 3/4 Dark Souls Armet silhouette facing right (+X)
        poly = [
            rt(-5.4, 7.6), rt(-8.2, 1.2), rt(-7.2, -5.2), rt(-1.0, -9.8),
            rt(6.2, -5.8), rt(9.6, -0.8), rt(6.4, 6.2), rt(-0.2, 8.8),
        ]
        d.polygon(poly, fill=(5, 7, 11, 248))
        d.line(poly + [poly[0]], fill=edge_col, width=max(1, int(ps(1.5))))
        # Firelit pointed visor prow
        d.line([rt(6.2, -5.8), rt(9.6, -0.8), rt(6.4, 6.2)], fill=fire_rim, width=max(1, int(ps(1.65))))
        # Dark horizontal visor eye-slit band
        d.line([rt(-0.8, -0.9), rt(8.6, -0.9)], fill=trim_col, width=max(1, int(ps(1.1))))

        # Expressive luminous soul-ember eyes (smooth blink OR joyful upturned crescent smiles ^ ^!)
        blink_cycle = (t % 4.1)
        blink = math.sin(((blink_cycle - 3.85) / 0.25) * math.pi) if blink_cycle > 3.85 else 0.0
        open_y = clamp(1.0 - blink, 0.08, 1.0)
        near_e = (2.1, -0.8)
        far_e = (6.0, -0.8)
        for (ex, ey), rx in [(near_e, 1.85), (far_e, 1.22)]:
            cx, cy = rt(ex, ey)
            gr = ps(3.2)
            d.ellipse((cx - gr, cy - gr, cx + gr, cy + gr), fill=rgba((255, 204, 102), 48 * open_y))
            if open_y <= 0.22:
                draw_quad(d, rt(ex - rx, ey), rt(ex, ey + 0.55), rt(ex + rx, ey), eye_col, ps(1.4), 8)
            elif happy:
                # Joyful upturned happy crescent smile eyes!
                draw_quad(d, rt(ex - rx, ey + 0.45), rt(ex, ey - 1.55 * open_y), rt(ex + rx, ey + 0.45), eye_col, ps(1.65), 10)
                sx, sy = rt(ex - 0.3, ey - 0.7)
                sr = ps(0.48)
                d.ellipse((sx - sr, sy - sr, sx + sr, sy + sr), fill=(255, 255, 255, 230))
            else:
                ry = 1.65 * open_y
                p_top = quad_pts(rt(ex - rx, ey), rt(ex, ey - ry * 1.25), rt(ex + rx, ey), 8)
                p_bot = quad_pts(rt(ex + rx, ey), rt(ex, ey + ry * 1.10), rt(ex - rx, ey), 8)
                d.polygon(p_top + p_bot, fill=rgba((255, 206, 108), 105 * open_y))
                d.line(p_top + p_bot, fill=eye_col, width=max(1, int(ps(1.3))))
                sx, sy = rt(ex - 0.35, ey - ry * 0.28)
                sr = ps(0.52)
                d.ellipse((sx - sr, sy - sr, sx + sr, sy + sr), fill=(255, 255, 255, 245))

    def _draw_book_34(self, d: ImageDraw.ImageDraw, bx: float, by: float, pg: float, upside_down: bool, t: float):
        # True 3/4 isometric open map-book angled up-left squarely toward Marrow's visor!
        self._glow_oval(bx, by, 18.0, 18.0, (255, 224, 150), 92)
        sp_b = (bx - 3.8, by + 4.4)
        sp_t = (bx + 3.8, by - 5.0)
        l_off = (-7.2, -3.0)
        r_off = (7.8, 1.8)
        l_b, l_t = (sp_b[0] + l_off[0], sp_b[1] + l_off[1]), (sp_t[0] + l_off[0], sp_t[1] + l_off[1])
        r_b, r_t = (sp_b[0] + r_off[0], sp_b[1] + r_off[1]), (sp_t[0] + r_off[0], sp_t[1] + r_off[1])

        # Chestnut leather cover
        cov = [(px(l_t[0] - 0.8), py(l_t[1] + 1.0)), (px(l_b[0] - 0.8), py(l_b[1] + 1.6)), (px(sp_b[0]), py(sp_b[1] + 1.9)), (px(r_b[0] + 0.8), py(r_b[1] + 1.7)), (px(r_t[0] + 0.8), py(r_t[1] + 1.2)), (px(sp_t[0]), py(sp_t[1] + 1.2))]
        d.polygon(cov, fill=(7, 9, 13, 244))
        d.line(cov + [cov[0]], fill=(202, 134, 90, 245), width=max(1, int(ps(1.85))))

        # Open parchment pages
        pg_poly = [(px(l_t[0]), py(l_t[1])), (px(l_b[0]), py(l_b[1])), (px(sp_b[0]), py(sp_b[1])), (px(r_b[0]), py(r_b[1])), (px(r_t[0]), py(r_t[1])), (px(sp_t[0]), py(sp_t[1]))]
        d.polygon(pg_poly, fill=(22, 18, 14, 232))
        d.line(pg_poly + [pg_poly[0]], fill=(255, 244, 220, 245), width=max(1, int(ps(1.45))))
        d.line([(px(sp_b[0]), py(sp_b[1])), (px(sp_t[0]), py(sp_t[1]))], fill=(216, 188, 142, 215), width=max(1, int(ps(1.05))))

        # Dotted treasure-trail path & little compass X on map pages (comically inverted while upside_down!)
        trail_col = (242, 198, 126, 195)
        if upside_down:
            draw_quad(d, (px(sp_t[0] - 2.0), py(sp_t[1] + 0.8)), (px(bx - 3.5), py(by - 2.5)), (px(l_b[0] + 2.5), py(l_b[1] - 1.5)), trail_col, ps(0.95), 8)
            draw_quad(d, (px(sp_b[0] + 2.5), py(sp_b[1] - 0.5)), (px(bx + 5.0), py(by + 1.5)), (px(r_t[0] - 2.0), py(r_t[1] + 2.5)), trail_col, ps(0.95), 8)
        else:
            draw_quad(d, (px(l_b[0] + 2.0), py(l_b[1] - 1.5)), (px(bx - 1.5), py(by - 0.5)), (px(r_t[0] - 2.5), py(r_t[1] + 2.0)), (152, 238, 192, 215), ps(1.05), 10)

        # Diagonal spine-hinged 4-corner turning parchment sheet!
        if 0.01 < pg < 0.72:
            p = smoothstep(pg / 0.72)
            ang = math.pi * p
            c, s = 0.5 + 0.5 * math.cos(ang), math.sin(ang)
            pox = lerp(l_off[0], r_off[0], c) - s * 4.8
            poy = lerp(l_off[1], r_off[1], c) - s * 8.2
            pb = (sp_b[0] + pox, sp_b[1] + poy)
            pt = (sp_t[0] + pox, sp_t[1] + poy)
            sh = [(px(sp_b[0]), py(sp_b[1])), (px(pb[0]), py(pb[1])), (px(pt[0]), py(pt[1])), (px(sp_t[0]), py(sp_t[1]))]
            d.polygon(sh, fill=(44, 38, 28, 225))
            d.line(sh + [sh[0]], fill=(255, 250, 238, 250), width=max(1, int(ps(1.45))))

    def _draw_tankard(self, d: ImageDraw.ImageDraw, mx: float, my: float, lift: float):
        d.rounded_rectangle((px(mx - 4.5), py(my - 5.6), px(mx + 4.5), py(my + 5.6)), radius=int(ps(1.6)), fill=(7, 9, 12, 240), outline=(255, 228, 174, 245), width=max(1, int(ps(1.5))))
        d.rounded_rectangle((px(mx - 3.6), py(my - 1.8), px(mx + 3.6), py(my + 4.8)), radius=int(ps(1.0)), fill=(228, 152, 46, 130))
        draw_quad(d, (px(mx + 4.4), py(my - 3.0)), (px(mx + 8.6), py(my)), (px(mx + 4.4), py(my + 3.4)), (255, 212, 140, 240), ps(1.6), 8)
        draw_quad(d, (px(mx - 4.4), py(my - 5.4)), (px(mx), py(my - 9.2)), (px(mx + 4.4), py(my - 5.4)), (255, 250, 240, 248), ps(1.75), 10)

    def _draw_harp(self, d: ImageDraw.ImageDraw, hx: float, hy: float, t: float):
        pts = [(px(hx - 3.5), py(hy + 10.5)), (px(hx - 5.8), py(hy - 12.5))] + quad_pts((px(hx - 5.8), py(hy - 12.5)), (px(hx + 3.5), py(hy - 16.0)), (px(hx + 10.5), py(hy - 5.8)), 10) + [(px(hx - 3.5), py(hy + 10.5))]
        d.line(pts, fill=(242, 198, 112, 245), width=max(1, int(ps(2.1))))
        for si in range(4):
            sx = hx - 2.6 + si * 2.9
            vib = math.sin(t * 26.0 + si * 1.5) * 0.8
            d.line([(px(sx), py(hy - 10.8 + si * 1.6)), (px(sx + vib), py(hy + 7.4 - si * 2.7))], fill=(255, 245, 212, 225), width=max(1, int(ps(1.05))))
        # Floating golden musical spark motes!
        for mi in range(3):
            u = ((t * 0.55 + mi / 3.0) % 1.0)
            mx = hx + 4.0 + math.sin(u * 5.0 + mi) * 5.0
            my = hy - 14.0 - u * 26.0
            fa = math.sin(u * math.pi)
            r = ps(1.6)
            d.ellipse((px(mx) - r, py(my) - r, px(mx) + r, py(my) + r), fill=(255, 232, 146, int(235 * fa)))

    # -----------------------------------------------------------------------
    # Calm Multi-Ribbon Bonfire + Rising Embers
    # -----------------------------------------------------------------------
    def _draw_bonfire_and_embers(self, d: ImageDraw.ImageDraw, t: float, flicker: float, wind: float):
        ep = self.ep
        fx, fy = self.fire_x, self.fire_y
        # Crossed charred logs + velvety bonfire bloom
        self._glow_oval(fx, fy - 12.0, 28.0 * flicker, 26.0 * flicker, ep.fire_outer, 95 * flicker)
        self._glow_oval(fx, fy - 10.0, 15.0 * flicker, 16.0 * flicker, ep.fire_inner, 115 * flicker)
        d.line([(px(fx - 17), py(fy + 3)), (px(fx + 16), py(fy - 3))], fill=(124, 88, 64, 240), width=max(1, int(ps(3.4))))
        d.line([(px(fx - 15), py(fy - 3)), (px(fx + 17), py(fy + 3))], fill=(104, 72, 52, 240), width=max(1, int(ps(3.4))))

        # 3 flowing flame ribbons
        for idx, (w_u, h_u, col, ph) in enumerate([
            (13.5, 30.0, ep.fire_outer, 0.0),
            (9.2, 23.5, ep.fire_inner, 1.4),
            (4.8, 15.0, (255, 250, 226), 2.8),
        ]):
            sw = math.sin(t * (3.8 + idx * 0.9) + ph) * (2.6 - idx * 0.5) + wind * 4.5
            fh = h_u * flicker
            p_l = quad_pts((px(fx - w_u), py(fy)), (px(fx - w_u * 0.65), py(fy - fh * 0.52)), (px(fx + sw), py(fy - fh)), 12)
            p_r = quad_pts((px(fx + sw), py(fy - fh)), (px(fx + w_u * 0.65), py(fy - fh * 0.52)), (px(fx + w_u), py(fy)), 12)
            d.polygon(p_l + p_r, fill=rgba(col, 205 if idx == 0 else (225 if idx == 1 else 245)))

        # Rising golden embers
        for i in range(18):
            u = ((t * 0.34 + i / 18.0) % 1.0)
            ex = fx + math.sin(u * 6.5 + i * 1.9) * 12.0 + wind * u * 18.0
            ey = fy - 12.0 - u * 86.0
            fa = math.sin(u * math.pi)
            er = ps(1.1 + (i % 3) * 0.45)
            d.ellipse((px(ex) - er, py(ey) - er, px(ex) + er, py(ey) + er), fill=rgba(ep.fire_inner, 235 * fa))

    # -----------------------------------------------------------------------
    # SILVER WOODLAND WOLF COMPANION (Latest rc.9 Gait, Cat-Stretch & Curled Sleep!)
    # -----------------------------------------------------------------------
    def _draw_wolf_companion(self, d: ImageDraw.ImageDraw, t: float, flicker: float):
        ep = self.ep
        moon_col = rgba(ep.moon_col, 245)
        fur_col = (194, 214, 232, 240)
        far_col = (107, 133, 160, 215)
        fire_rim = rgba(ep.fire_inner, 195 * flicker)
        eye_col = (255, 202, 102, 250)

        # Episode choreography for our silver wolf companion
        wx = 248.0
        wy = self.ground_y + 12.0
        facing = -1.0  # -1 facing left toward fire & Marrow
        walk_amt = 0.0
        walk_ph = 0.0
        st = 0.0
        si = 0.0
        curl = 0.0
        happy = False
        hop_y = 0.0

        if ep.num == 1:
            # Trots in from right forest (t:2.5..6.8) -> big cat-stretch (t:7.0..10.5) -> sits happily wagging tail!
            if t < 2.2:
                return
            if t < 6.8:
                u = smoothstep((t - 2.2) / 4.6)
                wx = lerp(WORLD_W + 34.0, 244.0, u)
                walk_amt = math.sin(u * math.pi) ** 0.45
                walk_ph = (t - 2.2) * 5.2
            elif t < 11.2:
                wx = 244.0
                u = (t - 6.8) / 4.4
                raw = u / 0.28 if u < 0.28 else (1.0 if u < 0.72 else (1.0 - u) / 0.28)
                st = smoothstep(raw)
                happy = st > 0.3
            else:
                wx = 244.0
                si = smoothstep((t - 11.2) / 1.1)
                happy = True
        elif ep.num == 2:
            # Cozy curled sleeping wolf right by the fire, peeking happily when Marrow chuckles!
            wx = 248.0
            curl = 1.0
            happy = t >= 10.0
        elif ep.num == 3:
            # Playful cat-stretch (t:1..5) -> joyful firefly bounce & trot loop around the right meadow!
            if t < 5.2:
                wx = 246.0
                u = clamp((t - 0.8) / 4.4, 0.0, 1.0)
                raw = u / 0.28 if u < 0.28 else (1.0 if u < 0.72 else (1.0 - u) / 0.28)
                st = smoothstep(raw)
                happy = True
            else:
                p = (t - 5.2) * 0.55
                wx = 248.0 + math.sin(p) * 24.0
                facing = 1.0 if math.cos(p) > 0 else -1.0
                walk_amt = 0.85
                walk_ph = (t - 5.2) * 6.0
                hop_y = abs(math.sin((t - 5.2) * 3.1)) * 5.5
                happy = True
        elif ep.num == 4:
            # Sits proudly watching the log toss (t:0..8.5) -> smoothly curls into cozy sleeping ball beside fire!
            wx = 246.0
            if t < 7.8:
                si = 1.0
                happy = t >= 5.5
            elif t < 10.0:
                u = (t - 7.8) / 2.2
                si = 1.0 - smoothstep(min(1.0, u * 1.4))
                curl = smoothstep(u)
            else:
                curl = 1.0
                happy = t >= 13.5
        elif ep.num == 5:
            # Trots quietly in from left woods (t:4.5..9.2) beside Marrow's log -> curls snugly beside our stargazing knight!
            facing = 1.0
            if t < 4.0:
                return
            if t < 8.8:
                u = smoothstep((t - 4.0) / 4.8)
                wx = lerp(-34.0, 74.0, u)
                walk_amt = math.sin(u * math.pi) ** 0.45
                walk_ph = (t - 4.0) * 5.2
            elif t < 11.0:
                wx = 74.0
                curl = smoothstep((t - 8.8) / 2.2)
            else:
                wx = 74.0
                curl = 1.0
                happy = True

        wy -= hop_y
        breath = math.sin(t * 1.1) * 0.72

        def wp(lx: float, ly: float) -> Tuple[float, float]:
            return (px(wx + lx * facing), py(wy + ly))

        # Ground shadow
        d.ellipse((px(wx - 15), py(wy - 2.4), px(wx + 15), py(wy + 2.4)), fill=(2, 3, 5, 130))

        if curl > 0.52:
            # Snug curled sleeping wolf ball!
            bh = -10.4 - breath * 0.85
            dome = quad_pts(wp(-11.8, -1.0), wp(-11.6, bh - 0.8), wp(-1.8, bh), 10) + quad_pts(wp(-1.8, bh), wp(7.4, bh + 0.8), wp(10.8, -2.2), 10) + [wp(0.0, 2.0)]
            d.polygon(dome, fill=(5, 7, 11, 244))
            draw_quad(d, wp(-11.8, -1.0), wp(-11.6, bh - 0.8), wp(-1.8, bh), moon_col, ps(1.65), 10)
            draw_quad(d, wp(-1.8, bh), wp(6.4, bh + 0.6), wp(9.6, -3.8), moon_col, ps(1.65), 10)
            draw_quad(d, wp(4.2, bh + 1.8), wp(9.2, -6.4), wp(10.6, -2.2), fire_rim, ps(1.3), 8)
            # Tucked head & ears
            h_poly = [wp(1.2, -4.2), wp(5.2, -7.0), wp(8.8, -4.4), wp(11.4, -2.2), wp(8.6, -0.2), wp(3.2, -0.6)]
            d.polygon(h_poly, fill=(5, 7, 11, 246))
            d.line(h_poly + [h_poly[0]], fill=fur_col, width=max(1, int(ps(1.4))))
            d.line([wp(2.4, -5.6), wp(0.8, -9.4), wp(4.6, -6.4)], fill=moon_col, width=max(1, int(ps(1.3))))
            d.line([wp(4.8, -6.2), wp(3.8, -10.2), wp(7.0, -5.5)], fill=moon_col, width=max(1, int(ps(1.3))))
            # Peaceful smiling/sleeping eye
            dip = -1.0 if happy else 0.75
            draw_quad(d, wp(6.0, -3.8), wp(7.4, -3.8 + dip), wp(8.8, -3.8), eye_col, ps(1.3), 8)
            # Sweeping curled fluffy tail plume!
            tb = breath * 0.5 + (math.sin(t * 6.5) * 0.9 if happy else 0.0)
            draw_quad(d, wp(-11.2, -1.6), wp(-5.5, 3.2), wp(2.2, 2.0 + tb * 0.3), moon_col, ps(1.55), 10)
            draw_quad(d, wp(2.2, 2.0 + tb * 0.3), wp(7.6, 1.2), wp(9.4, -1.0 + tb * 0.4), fire_rim, ps(1.4), 8)
            return

        # Standing / Trotting / Cat-Stretching / Sitting Wolf (latest rc.9 forward-stepping biomechanics!)
        bounce = abs(math.sin(walk_ph)) * -1.0 * walk_amt
        rump_x = -8.5 - st * 1.2 + si * 1.6
        rump_y = -12.6 - st * 2.2 + si * 7.6 + bounce * 0.6
        chest_x = 7.0 + st * 1.4 - si * 2.6
        chest_y = -13.0 + st * 7.8 - si * 2.4 + bounce - breath * 0.45
        head_x = chest_x + 5.8 + st * 1.6 - si * 0.8
        head_y = chest_y - 4.8 + st * 2.4 - si * 1.2
        mid_x, mid_y = (rump_x + chest_x) * 0.5 - st * 0.8, (rump_y + chest_y) * 0.5 + st * 3.8 + si * 0.6

        # Fixed +cos(walk_ph) lift phase so paws lift ONLY while advancing forward!
        sA, sB = math.sin(walk_ph), math.sin(walk_ph + math.pi)
        liftA = max(0.0, math.cos(walk_ph)) * 3.6 * walk_amt
        liftB = max(0.0, math.cos(walk_ph + math.pi)) * 3.6 * walk_amt
        np_f = (1.0 - st) * (1.0 - si)

        fl_paw = (chest_x - 1.0 + sA * 4.6 * walk_amt + st * 11.2 + si * 1.8, -liftA * np_f)
        fr_paw = (chest_x + 0.6 + sB * 4.6 * walk_amt + st * 9.0 + si * 0.2, -0.5 - liftB * np_f)
        br_paw = (rump_x + 1.2 + sA * 4.4 * walk_amt - st * 0.6 + si * 3.2, -0.5 - liftA * np_f)
        bl_paw = (rump_x - 0.8 + sB * 4.4 * walk_amt - st * 1.8 + si * 5.6, -liftB * np_f)

        # Far legs (2-segment canine joints!)
        if si > 0.45:
            draw_quad(d, wp(rump_x + 1.2, rump_y + 2.6), wp(rump_x + 3.6, rump_y + 3.6), wp(br_paw[0], br_paw[1]), far_col, ps(1.45), 8)
        else:
            d.line([wp(rump_x + 1.2, rump_y + 2.6), wp(rump_x + 2.8 + sA * 1.4 * walk_amt, lerp(rump_y + 2.6, br_paw[1], 0.36)), wp(rump_x - 1.2 + sA * 2.2 * walk_amt, lerp(rump_y + 2.6, br_paw[1], 0.68)), wp(br_paw[0], br_paw[1]), wp(br_paw[0] + 1.6, br_paw[1])], fill=far_col, width=max(1, int(ps(1.45))))
        fr_el = (lerp(chest_x - 0.8, (chest_x + fr_paw[0]) * 0.5 - 1.8, 0.4 + st * 0.5), lerp((chest_y + fr_paw[1]) * 0.48, -1.5, st))
        d.line([wp(chest_x + 0.8, chest_y + 2.0), wp(fr_el[0], fr_el[1]), wp(fr_paw[0], fr_paw[1]), wp(fr_paw[0] + 1.6, fr_paw[1])], fill=far_col, width=max(1, int(ps(1.45))))

        # Flowing 3-strand bushy wolf tail (arches high like a cat during stretch, wags happily!)
        wag = math.sin(t * (7.2 if happy else 2.2)) * (3.8 if happy else 1.8)
        tb = (rump_x - 1.4, rump_y + 0.8)
        tt = (tb[0] - 11.2 + st * 2.6, lerp(tb[1] + 3.8, tb[1] - 9.8, st) * (1 - si) + (tb[1] + 3.6) * si + wag * 0.55)
        tc = ((tb[0] + tt[0]) * 0.5 - 1.8, lerp(tb[1] + 3.0, tb[1] - 6.8, st) * (1 - si) + (tb[1] + 4.4) * si + wag * 0.25)
        t_top = quad_pts(wp(tb[0], tb[1] - 0.8), wp(tc[0] + 0.6, tc[1] - 2.6), wp(tt[0], tt[1]), 10)
        t_bot = quad_pts(wp(tt[0], tt[1]), wp(tc[0] - 0.6, tc[1] + 2.6), wp(tb[0], tb[1] + 1.8), 10)
        d.polygon(t_top + t_bot, fill=(5, 7, 11, 240))
        d.line(t_top, fill=moon_col, width=max(1, int(ps(1.55))))
        d.line(t_bot, fill=fur_col, width=max(1, int(ps(1.15))))

        # Sculpted open-void wolf body + moonlit concave/smooth spine + firelit chest ruff!
        b_top = quad_pts(wp(head_x - 3.6, head_y - 1.2), wp(chest_x + 1.6, chest_y - 2.6), wp(mid_x, mid_y - 1.4), 10) + quad_pts(wp(mid_x, mid_y - 1.4), wp(rump_x + 1.8, rump_y - 2.4), wp(rump_x - 2.2, rump_y + 1.4), 10)
        b_bot = quad_pts(wp(rump_x - 1.2, rump_y + 4.4), wp((rump_x + chest_x) * 0.5 - 1.2, (rump_y + chest_y) * 0.5 + 5.4), wp(chest_x + 2.4, chest_y + 4.8), 10)
        d.polygon(b_top + b_bot + [wp(chest_x + 4.4, chest_y + 0.6)], fill=(5, 7, 11, 244))
        d.line(b_top, fill=moon_col, width=max(1, int(ps(1.75))))
        d.line(b_bot, fill=fur_col, width=max(1, int(ps(1.25))))
        draw_quad(d, wp(head_x - 0.8, head_y + 2.4), wp(chest_x + 4.8, chest_y + 0.8), wp(chest_x + 2.4, chest_y + 5.2), fire_rim, ps(1.45), 8)

        # Near legs (authentic 2-segment canine joints!)
        if si > 0.45:
            draw_quad(d, wp(rump_x - 1.2, rump_y + 1.2), wp(rump_x + 4.6, rump_y + 1.0), wp(bl_paw[0], bl_paw[1]), fur_col, ps(1.6), 8)
            d.line([wp(bl_paw[0], bl_paw[1]), wp(bl_paw[0] + 1.6, bl_paw[1])], fill=fur_col, width=max(1, int(ps(1.6))))
        else:
            d.line([wp(rump_x - 1.0, rump_y + 2.2), wp(rump_x + 1.6 + sB * 1.5 * walk_amt, lerp(rump_y + 2.2, bl_paw[1], 0.36)), wp(rump_x - 2.6 + sB * 2.2 * walk_amt, lerp(rump_y + 2.2, bl_paw[1], 0.68)), wp(bl_paw[0], bl_paw[1]), wp(bl_paw[0] + 1.9, bl_paw[1])], fill=fur_col, width=max(1, int(ps(1.6))))
        fl_el = (lerp(chest_x - 1.6, (chest_x + fl_paw[0]) * 0.5 - 2.0, 0.4 + st * 0.5), lerp((chest_y + fl_paw[1]) * 0.48, -1.2, st))
        d.line([wp(chest_x - 0.6, chest_y + 1.8), wp(fl_el[0], fl_el[1]), wp(fl_paw[0], fl_paw[1]), wp(fl_paw[0] + 2.0, fl_paw[1])], fill=moon_col if st > 0.25 else fur_col, width=max(1, int(ps(1.65))))

        # Sculpted triangular wolf head, pointed ears & expressive golden soul-eye!
        h_pts = [wp(head_x - 3.8, head_y - 2.2), wp(head_x + 0.4, head_y - 3.4), wp(head_x + 3.2, head_y - 1.4), wp(head_x + 7.4, head_y - 0.2), wp(head_x + 6.6, head_y + 1.5), wp(head_x - 2.6, head_y + 2.2)]
        d.polygon(h_pts, fill=(5, 7, 11, 248))
        d.line(h_pts[:4], fill=moon_col, width=max(1, int(ps(1.5))))
        d.line(h_pts[3:] + [h_pts[0]], fill=fire_rim, width=max(1, int(ps(1.25))))
        ef = st * 2.2
        d.line([wp(head_x - 2.4, head_y - 2.4), wp(head_x - 4.4 - ef, head_y - 7.6 + ef * 0.6), wp(head_x - 0.2, head_y - 2.8)], fill=moon_col, width=max(1, int(ps(1.35))))
        d.line([wp(head_x - 0.6, head_y - 2.8), wp(head_x - 2.0 - ef, head_y - 7.0 + ef * 0.6), wp(head_x + 1.4, head_y - 2.6)], fill=far_col, width=max(1, int(ps(1.2))))
        if st > 0.35 or happy:
            draw_quad(d, wp(head_x + 0.6, head_y - 0.2), wp(head_x + 2.0, head_y - 1.6), wp(head_x + 3.4, head_y - 0.2), eye_col, ps(1.35), 8)
        else:
            ec = wp(head_x + 2.0, head_y - 0.5)
            d.ellipse((ec[0] - ps(1.4), ec[1] - ps(1.1), ec[0] + ps(1.4), ec[1] + ps(1.1)), outline=eye_col, width=max(1, int(ps(1.25))))

    # -----------------------------------------------------------------------
    # GREAT HORNED OWL — Unified Continuous 3D Yaw Side <-> Front <-> Side!
    # -----------------------------------------------------------------------
    def _draw_owl_3d(self, d: ImageDraw.ImageDraw, t: float):
        ep = self.ep
        # Smooth graceful swoop with a gentle mid-sky banked 3D turn!
        t0 = {1: 2.5, 2: 4.5, 3: 6.5, 4: 4.0, 5: 6.0}[ep.num]
        dur = 11.5
        if not (t0 <= t <= t0 + dur):
            return
        u = (t - t0) / dur
        # S-curve figure across upper sky: enters right -> banks gracefully through frontal 3D turn -> glides right!
        ang_path = u * math.pi * 1.45
        ox = WORLD_W * 0.52 + math.cos(ang_path) * (WORLD_W * 0.44)
        oy = 158.0 + math.sin(u * math.pi * 2.0) * 26.0 - math.sin(u * math.pi) * 14.0
        vx = -math.sin(ang_path)
        cos_y = clamp(vx * 1.25, -1.0, 1.0)
        sin_y = math.sqrt(max(0.0, 1.0 - cos_y * cos_y))
        g = 0.72 if 0.32 < u < 0.72 else 0.15
        wp_o = t * 4.8
        s, s_lag = math.sin(wp_o), math.sin(wp_o - 0.55)

        moon_col = rgba(ep.moon_col, 240)
        wing_col = (154, 192, 220, 235)
        sec_col = (107, 146, 178, 200)

        def draw_wing(side: float):
            nf = clamp(0.5 + 0.5 * side * cos_y, 0.0, 1.0)
            fb = max(nf, sin_y)
            gs = side * cos_y * g * 5.2
            rx0, ry0 = 2.2 * cos_y + side * 3.0 * sin_y, -1.2 + side * 3.0 * cos_y * 0.22
            rx1, ry1 = -4.2 * cos_y + side * 2.8 * sin_y, 1.4 + side * 2.8 * cos_y * 0.22
            w_fwd, w_sp, w_up = lerp(1.6 + s * 0.9, 1.8, g), side * lerp(11.6, 12.6, g), lerp(-3.2 - s * 8.6, -3.4, g) + gs * 0.48
            t_fwd, t_sp, t_up = lerp(-8.4 - s_lag * 2.1, -9.4, g), side * lerp(22.0, 24.2, g), lerp(-1.8 - s_lag * 13.8, -3.6, g) + gs
            wx, wy = w_fwd * cos_y + w_sp * sin_y, w_up + w_sp * cos_y * 0.28
            tx, ty = t_fwd * cos_y + t_sp * sin_y, t_up + t_sp * cos_y * 0.28
            p1 = quad_pts((px(ox + rx0), py(oy + ry0)), (px(ox + (rx0 + wx) * 0.5), py(oy + lerp(ry0, wy, 0.6) - 2.0)), (px(ox + wx), py(oy + wy)), 8)
            p2 = quad_pts((px(ox + wx), py(oy + wy)), (px(ox + (wx + tx) * 0.5), py(oy + (wy + ty) * 0.5 - 1.5)), (px(ox + tx), py(oy + ty)), 8)
            p3 = quad_pts((px(ox + tx), py(oy + ty)), (px(ox + lerp(wx, rx1, 0.45)), py(oy + lerp(wy, ry1, 0.56))), (px(ox + rx1), py(oy + ry1)), 8)
            d.polygon(p1 + p2 + p3, fill=(4, 6, 10, int(185 + 40 * fb)))
            d.line(p1 + p2, fill=moon_col if fb > 0.45 else wing_col, width=max(1, int(ps(1.65))))
            d.line(p3, fill=wing_col if fb > 0.45 else sec_col, width=max(1, int(ps(1.2))))
            # 3 slotted primary wingtip feathers
            to_x = -3.8 * cos_y + side * 3.5 * sin_y
            for ki in range(3):
                d.line([(px(ox + tx - to_x * 0.15 * ki), py(oy + ty + ki * 1.0)), (px(ox + tx + to_x * (1.0 - ki * 0.18)), py(oy + ty - 1.0 + ki * 1.6))], fill=moon_col if fb > 0.45 else wing_col, width=max(1, int(ps(1.0))))

        far_s = -1.0 if cos_y >= 0.0 else 1.0
        draw_wing(far_s)
        # Tail
        for ti in (-1, 0, 1):
            d.line([(px(ox - 6.0 * cos_y), py(oy + lerp(1.2, 3.4, sin_y))), (px(ox - 14.0 * cos_y + ti * 3.6 * sin_y), py(oy + lerp(1.4 + ti * 2.0, 9.8, sin_y)))], fill=sec_col, width=max(1, int(ps(1.15))))
        # Body & head
        brx = math.hypot(6.8 * cos_y, 4.6 * sin_y)
        bry = lerp(3.4, 4.4, sin_y)
        bcy = lerp(0.0, 1.0, sin_y)
        d.ellipse((px(ox - brx), py(oy + bcy - bry), px(ox + brx), py(oy + bcy + bry)), fill=(4, 6, 10, 240), outline=wing_col, width=max(1, int(ps(1.45))))
        hx, hy, hr = ox + 6.4 * cos_y, oy + lerp(-1.0, -3.3, sin_y), lerp(3.3, 3.7, sin_y)
        d.ellipse((px(hx - hr), py(hy - hr), px(hx + hr), py(hy + hr)), fill=(4, 6, 10, 242), outline=wing_col, width=max(1, int(ps(1.45))))
        # Both glowing golden hollow-ring eyes!
        for es in (-1.0, 1.0):
            ev = clamp(sin_y * 1.15 + es * cos_y * 0.85 + 0.15, 0.0, 1.0)
            if ev > 0.10:
                ex, ey = ox + 7.4 * cos_y + es * 1.75 * sin_y, oy + lerp(-1.3, -3.6, sin_y)
                er = 1.25 * (0.55 + 0.45 * ev)
                d.ellipse((px(ex - er), py(ey - 1.25), px(ex + er), py(ey + 1.25)), outline=(255, 202, 102, int(255 * ev)), width=max(1, int(ps(1.25))))
        draw_wing(-far_s)

    # -----------------------------------------------------------------------
    # Dancing Nocturnal Fireflies
    # -----------------------------------------------------------------------
    def _draw_fireflies(self, d: ImageDraw.ImageDraw, t: float):
        ep = self.ep
        for bx, by, rx, ry, sp, ph, warm in self.fireflies:
            fx = bx + math.sin(t * sp + ph) * rx
            fy = by + math.cos(t * sp * 1.3 + ph) * ry
            pulse = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(t * 2.4 + ph * 2.0))
            col = ep.ff_primary if warm else ep.ff_secondary
            r = ps(1.85)
            self._glow_oval(fx, fy, 9.2, 9.2, col, 138 * pulse)
            d.ellipse((px(fx) - r * 1.15, py(fy) - r * 1.15, px(fx) + r * 1.15, py(fy) + r * 1.15), fill=rgba(col, 210 * pulse))
            d.ellipse((px(fx) - r * 0.55, py(fy) - r * 0.55, px(fx) + r * 0.55, py(fy) + r * 0.55), fill=(255, 255, 255, int(245 * pulse)))

    # -----------------------------------------------------------------------
    # Light, Airy Series Badge & Story Captions
    # -----------------------------------------------------------------------
    def _draw_typography(self, d: ImageDraw.ImageDraw, t: float):
        ep = self.ep
        # Subtle top header pill
        badge = f"PIXEL BONE  ·  EPISODE 0{ep.num} / 05"
        tb = d.textbbox((0, 0), badge, font=self.font_pill)
        bw = tb[2] - tb[0]
        d.text(((W - bw) / 2, 108), badge, font=self.font_pill, fill=(215, 224, 238, 175))

        # Subtle episode title beneath badge
        tt = d.textbbox((0, 0), ep.title, font=self.font_title)
        tw = tt[2] - tt[0]
        d.text(((W - tw) / 2, 152), ep.title, font=self.font_title, fill=rgba(ep.fire_inner, 225))

        # Active story caption in airy upper-mid sky (never overlaps moon, owl, or characters!)
        for t0, t1, text in ep.captions:
            if t0 <= t <= t1:
                fi = clamp((t - t0) / 0.65, 0.0, 1.0)
                fo = clamp((t1 - t) / 0.65, 0.0, 1.0)
                a = smoothstep(min(fi, fo))
                y_off = (1.0 - a) * 14.0
                lines = text.split("\n")
                base_y = 665.0 + y_off
                for li, line in enumerate(lines):
                    lb = d.textbbox((0, 0), line, font=self.font_caption)
                    lw = lb[2] - lb[0]
                    lx = (W - lw) / 2
                    ly = base_y + li * 68.0
                    # Soft dark readability halo + crisp warm ivory text
                    d.text((lx + 2, ly + 3), line, font=self.font_caption, fill=(0, 0, 0, int(190 * a)))
                    d.text((lx, ly), line, font=self.font_caption, fill=(252, 246, 234, int(248 * a)))


# ---------------------------------------------------------------------------
# Episode Video Encoder Worker
# ---------------------------------------------------------------------------
def build_episode(ep_idx: int) -> Tuple[int, str, str, int]:
    ep = EPISODES[ep_idx]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

    mp4_path = OUT_DIR / f"I Am Who I Am - Episode 0{ep.num} - {ep.title}.mp4"
    wav_path = OUT_DIR / f".tmp_ep0{ep.num}.wav"
    preview_path = PREVIEW_DIR / f"episode_0{ep.num}.jpg"

    synthesize_episode_audio(ep, wav_path)

    renderer = PixelBoneSceneRenderer(ep)
    total_frames = int(round(ep.duration * FPS))
    preview_frame_idx = int(round(ep.preview_t * FPS))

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
            t = fi / float(FPS)
            img = renderer.render_frame(t)
            if fi == preview_frame_idx:
                img.save(str(preview_path), quality=92)
            proc.stdin.write(img.tobytes())
    finally:
        proc.stdin.close()
        ret = proc.wait()
        if wav_path.exists():
            wav_path.unlink()
    if ret != 0:
        raise RuntimeError(f"ffmpeg failed on Episode {ep.num} with code {ret}")
    return (ep.num, mp4_path.name, str(preview_path), mp4_path.stat().st_size)


def main() -> None:
    print(f"Rendering 5 sequential Pixel Bone episodes -> {OUT_DIR}")
    with Pool(processes=min(5, os.cpu_count() or 2)) as pool:
        results = pool.map(build_episode, list(range(len(EPISODES))))
    for num, name, prev, size in sorted(results):
        print(f"  [OK] Ep 0{num}: {name} ({size / (1024 * 1024):.2f} MB) | preview: {prev}")


if __name__ == "__main__":
    main()
