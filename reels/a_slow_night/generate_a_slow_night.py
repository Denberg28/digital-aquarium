#!/usr/bin/env python3
"""
Generate "A Slow Night" — Two 60-Second Mathematically Seamless Looping Relaxation Reels
Output:
  - reels/a_slow_night/A Slow Night - Pixel Pond (60s Seamless Loop).mp4
  - reels/a_slow_night/A Slow Night - Pixel Bone (60s Seamless Loop).mp4
Format: 1080x1920 (9:16), 30 FPS, 60.0s exact seamless loop, H.264 (yuv420p) + 44.1 kHz stereo AAC

Design Philosophy:
  - Built to help the viewer decompress after a busy day: zero frantic edits, zero pop music,
    zero loud text clutter, pure #000000 OLED sanctuary.
  - Every motion (swim orbits, drifting lanterns, owl passes, star twinkle, embers, breathing,
    water waves, fireflies) is locked to exact integer harmonics of T = 60.0s so frame 0 and
    frame 1800 match seamlessly for infinite hypnosis.
  - Every stereo soundscape uses a 4-second equal-power cyclic crossfade so looping is seamless.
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
PRESENT_DIR = REELS_ROOT / "what_i_am_is_the_present"
for p in (REELS_ROOT, PRESENT_DIR):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import generate_reels as base
import generate_reels_vol2 as vol2
import generate_what_i_am_is_the_present as pb

W, H, FPS, SR = base.W, base.H, base.FPS, base.SR
DUR = 60.0
TAU = 2.0 * math.pi
UNIT_SCALE = W / 320.0
WORLD_W = 320.0
WORLD_H = H / UNIT_SCALE
WATER_Y = base.WATER_Y

OUT_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else SERIES_DIR
OUT_DIR.mkdir(parents=True, exist_ok=True)
PREVIEW_DIR = OUT_DIR / "previews"
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

F_PILL = base.load_font(base.SANS_BOLD, 24)

px = pb.px
lerp = pb.lerp
smoothstep = pb.smoothstep
dim_rgb = pb.dim_rgb
rgba = pb.rgba
quad_pts = pb.quad_pts
cubic_pts = pb.cubic_pts
draw_curve = pb.draw_curve
draw_seg = pb.draw_seg
rot_pt = pb.rot_pt


def omega(cycles_per_loop: int) -> float:
    return TAU * cycles_per_loop / DUR


# ---------------------------------------------------------------------------
# Cyclic Seamless Stereo Foley Audio Synthesizers (60.0s Equal-Power Loop!)
# ---------------------------------------------------------------------------
def _apply_cyclic_crossfade(buf_l: np.ndarray, buf_r: np.ndarray, dur_sec: float, xfade_sec: float = 4.0):
    """Wrap [dur_sec : dur_sec + xfade_sec] onto [0 : xfade_sec] with equal-power cosine blend."""
    n = int(round(dur_sec * SR))
    xf = int(round(xfade_sec * SR))
    out_l = buf_l[:n].copy()
    out_r = buf_r[:n].copy()
    tail_l = buf_l[n : n + xf]
    tail_r = buf_r[n : n + xf]
    ang = np.linspace(0.0, math.pi * 0.5, xf, dtype=np.float64)
    w_in = np.sin(ang)
    w_out = np.cos(ang)
    out_l[:xf] = out_l[:xf] * w_in + tail_l * w_out
    out_r[:xf] = out_r[:xf] * w_in + tail_r * w_out
    return out_l, out_r


def synthesize_pixel_pond_slow_night_audio(wav_path: Path, seed: int = 9101):
    """Ultra-serene 60s seamless nocturnal pond soundscape: slow shore wash, soft breeze, gentle droplets & bubbles."""
    xfade_sec = 4.0
    total_sec = DUR + xfade_sec
    n = int(round(total_sec * SR))
    t = np.arange(n, dtype=np.float64) / SR
    freqs = np.fft.rfftfreq(n, d=1.0 / SR)
    rng = np.random.default_rng(seed)

    def shaped(f_lo: float, f_hi: float):
        wl, wr = rng.standard_normal(n), rng.standard_normal(n)
        flt = (freqs / (freqs + f_lo)) * (1.0 / (1.0 + (freqs / f_hi) ** 2))
        sl = np.fft.irfft(np.fft.rfft(wl) * flt, n=n)
        sr = np.fft.irfft(np.fft.rfft(wr) * flt, n=n)
        return sl / max(np.std(sl), 1e-6), sr / max(np.std(sr), 1e-6)

    deep_l, deep_r = shaped(38.0, 210.0)
    wash_l, wash_r = shaped(220.0, 980.0)
    breeze_l, breeze_r = shaped(320.0, 1450.0)

    # Periodic slow ocean/pond breathing swells (exact integer cycles over 60s!)
    sw_l = 0.44 + 0.56 * (0.5 - 0.5 * np.cos(omega(5) * t))
    sw_r = 0.44 + 0.56 * (0.5 - 0.5 * np.cos(omega(5) * t + 0.55))
    br = 0.55 + 0.45 * np.sin(omega(3) * t + 0.8)

    buf_l = deep_l * 0.24 * sw_l + wash_l * 0.125 * (sw_l ** 1.55) + breeze_l * 0.036 * br
    buf_r = deep_r * 0.24 * sw_r + wash_r * 0.125 * (sw_r ** 1.55) + breeze_r * 0.036 * br

    # Soft water droplets & delicate rising bubbles spaced peacefully inside [4.5s .. 56.5s]
    def add_drop(t0, f0=640.0, f1=1140.0, amp=0.022):
        s0 = int(t0 * SR)
        dlen = min(int(0.11 * SR), n - s0)
        if dlen < 24:
            return
        tt = np.arange(dlen, dtype=np.float64) / SR
        u = tt / 0.11
        f = f0 + (f1 - f0) * (u ** 0.72)
        sig = np.sin(2.0 * math.pi * np.cumsum(f) / SR) * np.exp(-30.0 * tt) * amp
        pan = rng.uniform(-0.55, 0.55)
        buf_l[s0 : s0 + dlen] += sig * (0.5 - 0.38 * pan)
        buf_r[s0 : s0 + dlen] += sig * (0.5 + 0.38 * pan)

    def add_bubble(t0, amp=0.024):
        s0 = int(t0 * SR)
        blen = min(int(0.14 * SR), n - s0)
        if blen < 24:
            return
        tt = np.arange(blen, dtype=np.float64) / SR
        f0 = rng.uniform(240.0, 390.0)
        f = f0 * (1.0 + 0.95 * (tt / 0.14) ** 1.45)
        env = np.sin((tt / 0.14) * math.pi) ** 1.25
        sig = np.sin(2.0 * math.pi * np.cumsum(f) / SR) * env * amp
        pan = rng.uniform(-0.45, 0.45)
        buf_l[s0 : s0 + blen] += sig * (0.5 - 0.35 * pan)
        buf_r[s0 : s0 + blen] += sig * (0.5 + 0.35 * pan)

    for dt_s in (6.2, 13.8, 21.4, 29.6, 37.2, 45.8, 53.4):
        add_drop(dt_s, f0=rng.uniform(540.0, 740.0), f1=rng.uniform(980.0, 1320.0), amp=rng.uniform(0.017, 0.025))
    for bt_s in (9.5, 18.2, 26.8, 34.6, 42.4, 50.8):
        add_bubble(bt_s, amp=rng.uniform(0.018, 0.026))

    # Very subtle distant night crickets around the pond reeds
    for cf, rate, ph, pan in ((4180.0, 2.2, 0.2, -0.70), (4420.0, 2.0, 1.6, 0.72)):
        cyc = (t * rate + ph) % 1.0
        gate = (
            np.exp(-0.5 * ((cyc - 0.12) / 0.018) ** 2)
            + np.exp(-0.5 * ((cyc - 0.20) / 0.018) ** 2)
            + np.exp(-0.5 * ((cyc - 0.28) / 0.018) ** 2)
        )
        mod = 0.45 + 0.55 * np.sin(omega(2) * t + ph)
        sig = np.sin(2.0 * math.pi * cf * t) * gate * mod * 0.010
        buf_l += sig * (0.5 - 0.42 * pan)
        buf_r += sig * (0.5 + 0.42 * pan)

    out_l, out_r = _apply_cyclic_crossfade(buf_l, buf_r, DUR, xfade_sec)
    out_l = np.tanh(out_l * 1.12) * 0.86
    out_r = np.tanh(out_r * 1.12) * 0.86
    inter = np.empty(out_l.size * 2, dtype=np.int16)
    inter[0::2] = np.clip(out_l * 32767.0, -32767, 32767).astype(np.int16)
    inter[1::2] = np.clip(out_r * 32767.0, -32767, 32767).astype(np.int16)
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(inter.tobytes())


def synthesize_pixel_bone_slow_night_audio(wav_path: Path, seed: int = 9202):
    """60s seamless stargazing ridge soundscape: warm bonfire, ridge wind, crickets, 2 owl coos, 1 distant wolf howl."""
    xfade_sec = 4.0
    total_sec = DUR + xfade_sec
    n = int(round(total_sec * SR))
    t = np.arange(n, dtype=np.float64) / SR
    freqs = np.fft.rfftfreq(n, d=1.0 / SR)
    rng = np.random.default_rng(seed)

    def shaped(f_lo: float, f_hi: float):
        wl, wr = rng.standard_normal(n), rng.standard_normal(n)
        flt = (freqs / (freqs + f_lo)) * (1.0 / (1.0 + (freqs / f_hi) ** 2))
        sl = np.fft.irfft(np.fft.rfft(wl) * flt, n=n)
        sr = np.fft.irfft(np.fft.rfft(wr) * flt, n=n)
        return sl / max(np.std(sl), 1e-6), sr / max(np.std(sr), 1e-6)

    fire_lo_l, fire_lo_r = shaped(44.0, 175.0)
    fire_mid_l, fire_mid_r = shaped(210.0, 900.0)
    wind_l, wind_r = shaped(155.0, 620.0)

    flame = 0.80 + 0.13 * np.sin(omega(6) * t + 0.4) + 0.07 * np.sin(omega(11) * t + 1.5)
    w_sw_l = 0.48 + 0.52 * (0.5 - 0.5 * np.cos(omega(4) * t))
    w_sw_r = 0.48 + 0.52 * (0.5 - 0.5 * np.cos(omega(4) * t + 0.65))

    buf_l = fire_lo_l * 0.19 * flame + fire_mid_l * 0.065 * flame + wind_l * 0.078 * w_sw_l
    buf_r = fire_lo_r * 0.19 * flame + fire_mid_r * 0.065 * flame + wind_r * 0.078 * w_sw_r

    # Soft organic bonfire crackles across entire 64s buffer
    pop_t = 0.25
    while pop_t < total_sec - 0.25:
        s0 = int(pop_t * SR)
        clen = min(int(rng.uniform(0.008, 0.024) * SR), n - s0)
        if clen > 24:
            tt = np.arange(clen, dtype=np.float64) / SR
            fc = rng.uniform(1550.0, 4200.0)
            dec = rng.uniform(135.0, 310.0)
            amp = rng.uniform(0.10, 0.19) if rng.random() < 0.22 else rng.uniform(0.03, 0.075)
            sig = (np.sin(2.0 * math.pi * fc * tt) * 0.55 + rng.standard_normal(clen) * 0.45) * np.exp(-dec * tt) * amp
            pan = rng.uniform(-0.22, 0.22)
            buf_l[s0 : s0 + clen] += sig * (0.5 - 0.32 * pan)
            buf_r[s0 : s0 + clen] += sig * (0.5 + 0.32 * pan)
        pop_t += rng.uniform(0.10, 0.32)

    # Gentle night crickets
    for cf, rate, ph, pan in ((4220.0, 2.30, 0.1, -0.68), (4480.0, 2.10, 1.4, 0.72)):
        cyc = (t * rate + ph) % 1.0
        gate = (
            np.exp(-0.5 * ((cyc - 0.12) / 0.018) ** 2)
            + np.exp(-0.5 * ((cyc - 0.20) / 0.018) ** 2)
            + np.exp(-0.5 * ((cyc - 0.28) / 0.018) ** 2)
        )
        mod = 0.45 + 0.55 * np.sin(omega(2) * t + ph)
        sig = np.sin(2.0 * math.pi * cf * t) * gate * mod * 0.013
        buf_l += sig * (0.5 - 0.42 * pan)
        buf_r += sig * (0.5 + 0.42 * pan)

    # Peaceful woodland owl coos at t = 11.5s & t = 43.0s
    def add_owl(t_start, base_hz=344.0, amp=0.115, pan=-0.48):
        for off_s, d_n, fm, gm in ((0.0, 0.36, 1.0, 0.92), (0.68, 0.17, 1.03, 0.78), (0.92, 0.17, 1.0, 0.84), (1.22, 0.64, 0.95, 1.0)):
            s0 = int((t_start + off_s) * SR)
            nlen = int(d_n * SR)
            if s0 >= n or nlen < 40:
                continue
            tt = np.arange(nlen, dtype=np.float64) / SR
            u = tt / d_n
            f_inst = base_hz * fm * (1.0 + 0.025 * np.sin(u * math.pi) - 0.055 * (u ** 1.6))
            ph = 2.0 * math.pi * np.cumsum(f_inst) / SR
            env = np.sin(np.clip(u / 0.18, 0.0, 1.0) * math.pi * 0.5) * np.sin(np.clip((1.0 - u) / 0.32, 0.0, 1.0) * math.pi * 0.5)
            puff = rng.standard_normal(nlen) * np.exp(-26.0 * tt) * 0.06
            sig = (np.sin(ph) + 0.07 * np.sin(2.0 * ph) + puff) * env * amp * gm
            for d_s, eg, ep in ((0.0, 1.0, pan), (0.34, 0.24, -pan * 0.6)):
                ds = s0 + int(d_s * SR)
                es = min(n, ds + nlen)
                if ds < n and es > ds:
                    seg = sig[: es - ds] * eg
                    buf_l[ds:es] += seg * (0.5 - 0.40 * ep)
                    buf_r[ds:es] += seg * (0.5 + 0.40 * ep)

    # Single calm distant valley wolf howl at t = 27.5s
    def add_wolf(t_start, dur_h=3.6, base_hz=336.0, peak_hz=488.0, amp=0.125, pan=0.56):
        s0 = int(t_start * SR)
        hlen = int(dur_h * SR)
        tt = np.arange(hlen, dtype=np.float64) / SR
        u = tt / dur_h
        fall_u = np.maximum(0.0, (u - 0.64) / 0.36)
        pitch = np.where(
            u < 0.20,
            base_hz + (peak_hz - base_hz) * np.sin((u / 0.20) * math.pi * 0.5),
            np.where(u < 0.64, peak_hz + np.sin(2.0 * math.pi * 4.6 * tt) * 5.0 - (u - 0.20) * 30.0,
                     (peak_hz - 14.0) * (1.0 - (fall_u ** 1.35) * 0.42)),
        )
        phase = 2.0 * math.pi * np.cumsum(pitch) / SR
        env = (np.sin(np.clip(u / 0.18, 0.0, 1.0) * math.pi * 0.5) * np.sin(np.clip((1.0 - u) / 0.28, 0.0, 1.0) * math.pi * 0.5)) ** 1.15
        voice = (np.sin(phase) + 0.30 * np.sin(2.0 * phase + 0.3) + 0.10 * np.sin(3.0 * phase + 0.8)) * env
        vf = np.fft.rfftfreq(hlen, d=1.0 / SR)
        voice = np.fft.irfft(np.fft.rfft(voice) * (1.0 / (1.0 + (vf / 960.0) ** 2)), n=hlen)
        voice = voice / max(np.max(np.abs(voice)), 1e-6) * amp
        for d_s, eg, ep in ((0.0, 1.0, pan), (0.44, 0.34, -pan * 0.55), (0.92, 0.16, pan * 0.72), (1.42, 0.07, -pan * 0.85)):
            ds = s0 + int(d_s * SR)
            es = min(n, ds + hlen)
            if ds < n and es > ds:
                seg = voice[: es - ds] * eg
                buf_l[ds:es] += seg * (0.5 - 0.42 * ep)
                buf_r[ds:es] += seg * (0.5 + 0.42 * ep)

    add_owl(11.5, base_hz=348.0, amp=0.11, pan=-0.50)
    add_wolf(27.5, dur_h=3.6, base_hz=334.0, peak_hz=484.0, amp=0.125, pan=0.58)
    add_owl(43.5, base_hz=336.0, amp=0.105, pan=0.46)

    out_l, out_r = _apply_cyclic_crossfade(buf_l, buf_r, DUR, xfade_sec)
    out_l = np.tanh(out_l * 1.14) * 0.86
    out_r = np.tanh(out_r * 1.14) * 0.86
    inter = np.empty(out_l.size * 2, dtype=np.int16)
    inter[0::2] = np.clip(out_l * 32767.0, -32767, 32767).astype(np.int16)
    inter[1::2] = np.clip(out_r * 32767.0, -32767, 32767).astype(np.int16)
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(inter.tobytes())


# ---------------------------------------------------------------------------
# Minimal Whisper-Quiet Top Badge Helper (Zero Mid-Screen Clutter, Infinite Loop)
# ---------------------------------------------------------------------------
def draw_whisper_pill(od, label: str, edge_rgb):
    bbox = od.textbbox((0, 0), label, font=F_PILL)
    bw = bbox[2] - bbox[0]
    pw = bw + 56
    px0 = (W - pw) // 2
    py0 = 126
    od.rounded_rectangle(
        (px0, py0, px0 + pw, py0 + 52),
        radius=26,
        fill=(6, 9, 13, 148),
        outline=rgba(edge_rgb, 102),
        width=2,
    )
    base.draw_centered_text(od, py0 + 12, label, F_PILL, (232, 238, 246, 198))


def draw_periodic_fireflies(od, t: float, rgb, count: int, seed: int, y_min_u: float, y_max_u: float):
    rng = np.random.default_rng(seed)
    for i in range(count):
        bx = rng.uniform(18.0, WORLD_W - 18.0)
        by = rng.uniform(y_min_u, y_max_u)
        rx = rng.uniform(12.0, 34.0)
        ry = rng.uniform(7.0, 20.0)
        kx = int(rng.integers(1, 3))
        ky = int(rng.integers(1, 4))
        kp = int(rng.integers(4, 10))
        ph = rng.uniform(0.0, TAU)
        fx = bx + math.sin(omega(kx) * t + ph) * rx
        fy = by + math.cos(omega(ky) * t + ph * 0.7) * ry
        pulse = 0.25 + 0.75 * (0.5 + 0.5 * math.sin(omega(kp) * t + ph * 1.3))
        r = px(rng.uniform(1.6, 2.7))
        cx, cy = px(fx), px(fy)
        vol2.draw_glow_orb(od, cx, cy, r * 3.8, rgb, alpha=0.22 * pulse)
        od.ellipse((cx - r, cy - r, cx + r, cy + r), fill=rgba(rgb, int(190 * pulse)))
        od.ellipse((cx - r * 0.45, cy - r * 0.45, cx + r * 0.45, cy + r * 0.45), fill=(255, 255, 255, int(235 * pulse)))


# ---------------------------------------------------------------------------
# REEL 1: A Slow Night — Pixel Pond (Very Slow Swim + Drifting Paper Lanterns)
# ---------------------------------------------------------------------------
def build_pixel_pond_renderer():
    pond_water_y = 126.0
    # Static pure-#000000 OLED sky & deep indigo water backdrop cached once
    arr = np.zeros((H, W, 3), dtype=np.uint8)
    wy_px = int(px(pond_water_y))
    sky_top = np.array([10, 18, 34], dtype=np.float32)
    y_sky = np.linspace(0.0, 1.0, wy_px, dtype=np.float32)[:, None, None]
    arr[:wy_px, :, :] = np.clip(((1.0 - y_sky) ** 1.3) * sky_top[None, None, :], 0, 255).astype(np.uint8)
    # Subtle midnight pond water tint fading cleanly to pure #000000 OLED abyss
    y_w = np.linspace(0.0, 1.0, H - wy_px, dtype=np.float32)[:, None, None]
    water_surf = np.array([7, 18, 28], dtype=np.float32)
    arr[wy_px:, :, :] = np.clip(((1.0 - y_w) ** 1.8) * water_surf[None, None, :], 0, 255).astype(np.uint8)
    bg_base = Image.fromarray(arr, mode="RGB")

    # Precomputed stars for crisp periodic twinkle
    rng_s = np.random.default_rng(1401)
    stars = [
        (rng_s.uniform(12.0, WORLD_W - 12.0), rng_s.uniform(12.0, pond_water_y - 16.0),
         rng_s.uniform(0.8, 1.9), int(rng_s.integers(4, 11)), rng_s.uniform(0.0, TAU))
        for _ in range(38)
    ]

    # 3 Flowing Pixel Pond Fish Specs (ultra-slow dreamy harmonies!)
    fish_celestial = ("betta", base.hex_rgb(0xA6DCFF), base.hex_rgb(0xFFE09E), base.hex_rgb(0xFFFFFF), 58.0, 21.5, 3)
    fish_amber = ("koi", base.hex_rgb(0xFFBA74), base.hex_rgb(0xFFE8B8), base.hex_rgb(0xFFF9E8), 49.0, 17.5, 3)
    fish_azure = ("betta", base.hex_rgb(0x7CC8F8), base.hex_rgb(0xCBEAFF), base.hex_rgb(0xFFFFFF), 44.0, 16.5, 3)

    # Periodic figure-8 Lissajous fish state (100% periodic at T = 60.0s!)
    def periodic_fish(t: float, cx, ax, cy, ay, kx, ky, ph, tail_cycles):
        wx = omega(kx)
        wy = omega(ky)
        x = cx + ax * math.sin(wx * t + ph)
        y = cy + ay * math.sin(wy * t + ph * 0.65)
        vx = ax * wx * math.cos(wx * t + ph)
        vy = ay * wy * math.cos(wy * t + ph * 0.65)
        dir_x = math.tanh(vx * 0.28)
        if abs(dir_x) < 0.08:
            dir_x = 0.08 if vx >= 0 else -0.08
        pitch = math.atan2(vy, max(abs(vx), 3.8)) * 0.62
        tail_ph = omega(tail_cycles) * t + ph
        bend = math.sin(wx * t + ph) * 0.14
        return (x, y, dir_x, pitch, tail_ph, bend)

    def surf_y(xu: float, t: float) -> float:
        return pond_water_y + math.sin(xu * 0.045 + omega(12) * t) * 2.2 + math.cos(xu * 0.085 - omega(18) * t) * 1.1

    # 5 Drifting Floating Paper Lanterns (exact 1 wrap per 60s across [-44 .. WORLD_W + 44]!)
    span = WORLD_W + 88.0
    lanterns = [
        (0.08, 0.64, 0.0, 1),   # distant small warm lantern
        (0.28, 1.02, 1.2, 2),   # foreground hero lantern
        (0.50, 0.72, 2.5, 1),   # mid-distance lantern
        (0.72, 0.94, 3.8, 2),   # foreground companion lantern
        (0.91, 0.60, 5.1, 1),   # distant lantern
    ]

    def frame_fn(t: float):
        img = bg_base.copy()
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        od = ImageDraw.Draw(ov, "RGBA")

        moon_col = (248, 238, 206)
        # 1. Stars & Seamless Vector Crescent Moon high above the pond
        for sx, sy, sr, kc, ph in stars:
            tw = 0.38 + 0.62 * math.sin(omega(kc) * t + ph)
            r = px(sr * 0.56)
            od.ellipse((px(sx) - r, px(sy) - r, px(sx) + r, px(sy) + r), fill=rgba(moon_col, int(50 + 185 * tw)))

        mx_u, my_u, mr_u = WORLD_W * 0.78, 72.0, 13.5
        mx, my, mr = px(mx_u), px(my_u), px(mr_u)
        vol2.draw_glow_orb(od, mx, my, mr * 3.0, moon_col, alpha=0.14)
        vol2.draw_glow_orb(od, mx, my, mr * 1.7, moon_col, alpha=0.22)
        cpts = [(mx + math.cos(math.radians(50 + 260 * i / 27)) * mr,
                 my + math.sin(math.radians(50 + 260 * i / 27)) * mr) for i in range(28)]
        pt, pb_p, pc = cpts[-1], cpts[0], (mx - mr * 0.44, my)
        for i in range(1, 18):
            u = i / 18.0
            om = 1.0 - u
            cpts.append((om * om * pt[0] + 2 * om * u * pc[0] + u * u * pb_p[0],
                         om * om * pt[1] + 2 * om * u * pc[1] + u * u * pb_p[1]))
        od.polygon(cpts, fill=rgba(moon_col, 248))

        # 2. Distant Open-Void Torii Gate silhouette along shoreline
        tx, ty = WORLD_W * 0.19, pond_water_y + 2.0
        for xo in (-15.0, 15.0):
            draw_seg(d, tx + xo, ty, tx + xo, ty - 46.0, (74, 98, 120), 2.4)
        draw_curve(d, quad_pts((tx - 25.0, ty - 48.5), (tx, ty - 45.0), (tx + 25.0, ty - 48.5), 12), (146, 128, 114), 2.4)
        draw_seg(d, tx - 19.0, ty - 37.0, tx + 19.0, ty - 37.0, (74, 98, 120), 1.6)

        # Gentle slanted moonlight columns drifting slowly through water (exact periodic!)
        for bx, wu, ph in ((62, 48, 0.0), (148, 62, 1.8), (232, 50, 3.6)):
            sw = math.sin(omega(3) * t + ph) * 12.0
            pu = 0.55 + 0.45 * math.sin(omega(4) * t + ph)
            x0, x1 = px(bx + sw), px(bx + wu + sw)
            sl = px(42.0 + math.sin(omega(2) * t + ph) * 10.0)
            od.polygon([(x0, px(pond_water_y + 2)), (x1, px(pond_water_y + 2)), (x1 + sl, px(WORLD_H - 95)), (x0 + sl * 0.7, px(WORLD_H - 95))],
                       fill=(164, 214, 245, int(16 * pu)))

        # 3. Flowing Underwater Kelp & Pond Floor Contour (pure OLED calligraphic elegance!)
        bed_y = WORLD_H - 54.0
        bed_pts = [(px(WORLD_W * i / 28.0), px(bed_y + math.sin(i * 0.45) * 6.5)) for i in range(29)]
        d.polygon([(0, H)] + bed_pts + [(W, H)], fill=(5, 9, 14))
        draw_curve(d, bed_pts, (48, 84, 102), 1.4)

        for ki, (kx, kh, col) in enumerate((
            (26, 98, (46, 108, 108)), (42, 74, (58, 128, 118)), (74, 62, (42, 92, 98)),
            (248, 68, (42, 92, 98)), (278, 86, (58, 128, 118)), (296, 108, (46, 108, 108)),
        )):
            by = bed_y + math.sin(kx * 0.04) * 5.0 + 4.0
            sw1 = math.sin(omega(4) * t + ki * 1.1) * 9.0
            sw2 = math.sin(omega(4) * t + ki * 1.1 - 0.9) * 15.0
            kpts = quad_pts((kx, by), (kx + sw1, by - kh * 0.52), (kx + sw2, by - kh), 14)
            draw_curve(d, kpts, col, 1.5)

        # 4. Luminous Water Surface Ripple Ribbon
        s_pts = [(px(WORLD_W * i / 40.0), px(surf_y(WORLD_W * i / 40.0, t))) for i in range(41)]
        draw_curve(od, s_pts, (148, 208, 238, 190), 1.55)
        s_pts2 = [(p[0], p[1] + px(3.2)) for p in s_pts]
        draw_curve(od, s_pts2, (84, 142, 178, 85), 1.0)

        # 5. Ultra-Slow Harmonious Swimming Flowing Fish (exact 60s Lissajous orbits!)
        f3 = periodic_fish(t, 162.0, 92.0, 434.0, 32.0, kx=1, ky=2, ph=2.6, tail_cycles=26)
        base.draw_bone_fish(d, *f3, fish_azure)

        f2 = periodic_fish(t, 158.0, 98.0, 344.0, 38.0, kx=1, ky=2, ph=4.2, tail_cycles=24)
        base.draw_bone_fish(d, *f2, fish_amber)

        f1 = periodic_fish(t, 160.0, 102.0, 260.0, 38.0, kx=1, ky=2, ph=0.55, tail_cycles=22)
        base.draw_bone_fish(d, *f1, fish_celestial)
        # Soft luminous aura embracing our hero Celestial Betta
        vol2.draw_glow_orb(od, px(f1[0]), px(f1[1]), px(32.0), (255, 224, 158), alpha=0.14)

        # 6. Five Warm Drifting Floating Paper Lanterns + Shimmering Golden Water Reflections!
        u_loop = (t / DUR) % 1.0
        for x_frac, l_scale, ph, _ in lanterns:
            lx = ((x_frac * span + u_loop * span) % span) - 44.0
            ly = surf_y(lx, t) + (1.0 if l_scale > 0.8 else -3.5)
            # Periodic lantern flicker locked to exact harmonics of 60s
            t_per = (t % DUR)
            vol2.draw_floating_paper_lantern(od, lx, ly, t_per * (TAU * 24.0 / (DUR * 5.2)), ph, l_scale)

        # 7. Periodic Golden & Moonlight Fireflies floating gently above the lanterns & reeds
        draw_periodic_fireflies(od, t, (255, 226, 138), count=14, seed=4101, y_min_u=pond_water_y - 44.0, y_max_u=pond_water_y + 92.0)
        draw_periodic_fireflies(od, t, (192, 232, 255), count=8, seed=4102, y_min_u=pond_water_y - 26.0, y_max_u=WORLD_H - 120.0)

        draw_whisper_pill(od, "A SLOW NIGHT  •  PIXEL POND", (176, 214, 240))
        return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")

    return frame_fn


# ---------------------------------------------------------------------------
# REEL 2: A Slow Night — Pixel Bone (Back of the Adventurer Star Gazing!)
# ---------------------------------------------------------------------------
def draw_back_view_stargazing_knight(d, od, cx: float, log_y: float, t: float, flicker: float):
    """
    Pure Pixel Bone flowing calligraphic line-art BACK VIEW of Marrow sitting on the fallen log,
    gazing peacefully upward across a vast starry valley while warm bonfire light rims his armor!
    """
    armor_edge = (212, 226, 240)
    armor_dim = (128, 150, 174)
    armor_trim = (238, 200, 126)
    scarf_col = (176, 76, 52)
    scarf_hi = (248, 172, 98)
    fire_rim = dim_rgb((255, 192, 86), 0.92 * flicker)
    moon_rim = (234, 242, 255)

    # Calming 10-second breathing cycle (6 exact peaceful breaths per 60s!)
    # Slow inhale (rise 1.2u) + gentle unhurried exhale
    breath_ph = omega(6) * t
    breath = math.sin(breath_ph) * 1.15

    # Gentle stargazing head sway & upward tilt (1 slow cycle per 60s!)
    gaze_yaw = math.sin(omega(1) * t + 0.4) * 3.8       # shifts central crest gently left/right as he scans stars
    gaze_lift = math.sin(omega(2) * t - 0.5) * 1.4      # subtle upward chin tilt toward constellations

    hip_y = log_y - 3.0
    sh_y = hip_y - 30.5 - breath
    sh_l = cx - 15.5
    sh_r = cx + 15.5

    # 1. Cozy Bonfire resting cleanly to Marrow's front-right on the ridge (zero shoulder overlap!)
    fire_x = cx + 44.0
    fire_y = log_y - 10.0
    vol2.draw_glow_orb(od, px(fire_x), px(fire_y - 8.0), px(92.0 * flicker), (242, 108, 40), alpha=0.22)
    vol2.draw_glow_orb(od, px(fire_x), px(fire_y - 10.0), px(46.0 * flicker), (255, 196, 90), alpha=0.26)

    # Subtle crossed firewood & layered calligraphic flames
    draw_seg(d, fire_x - 13, fire_y + 3.0, fire_x + 10, fire_y - 2.8, (123, 80, 54), 1.8)
    draw_seg(d, fire_x + 13, fire_y + 3.0, fire_x - 10, fire_y - 2.8, (123, 80, 54), 1.8)
    sw1 = math.sin(omega(18) * t) * 3.4 + 1.1
    sw2 = math.cos(omega(24) * t + 0.8) * 2.4 + 0.7
    for cx_f, hw_f, hh_f, sw_f, col_f, st_u, ga in (
        (fire_x, 11.5, 32.0 * flicker, sw1, (242, 108, 40), 1.95, 48),
        (fire_x - 5.5, 6.2, 20.0 * flicker, sw2 - 1.8, (242, 108, 40), 1.55, 36),
        (fire_x + 5.5, 6.4, 21.0 * flicker, sw2 + 1.8, (242, 108, 40), 1.55, 36),
        (fire_x, 7.2, 22.5 * flicker, sw2 * 0.8, (255, 198, 92), 1.75, 64),
        (fire_x, 3.8, 12.5 * flicker, sw2 * 0.4, (255, 248, 220), 1.45, 96),
    ):
        mid_y = fire_y - hh_f * 0.46
        tx, ty = cx_f + sw_f, fire_y - hh_f
        lc = cubic_pts((cx_f, fire_y + 2.2), (cx_f - hw_f * 1.1, fire_y), (cx_f - hw_f * 0.8 - sw_f * 0.2, mid_y), (tx, ty), 12)
        rc = cubic_pts((tx, ty), (cx_f + hw_f * 0.8 + sw_f * 0.3, mid_y), (cx_f + hw_f * 1.1, fire_y), (cx_f, fire_y + 2.2), 12)
        od.polygon(lc + rc[1:], fill=rgba(col_f, ga))
        draw_curve(od, lc + rc[1:], rgba(col_f, 238), st_u)
    for ox_s, oy_s, rx_s, ry_s in ((-13, 4.5, 4.2, 2.5), (-4.5, 5.8, 4.8, 2.8), (4.8, 5.6, 4.6, 2.7), (13.2, 4.4, 4.0, 2.4)):
        box_s = (px(fire_x + ox_s - rx_s), px(fire_y + oy_s - ry_s), px(fire_x + ox_s + rx_s), px(fire_y + oy_s + ry_s))
        d.ellipse(box_s, fill=(5, 8, 13), outline=(86, 110, 128), width=max(1, int(px(1.1))))

    # Periodic rising curling smoke wisps & glowing embers drifting up toward the stars!
    for si in range(6):
        u = ((t / 10.0 + si / 6.0) % 1.0)  # exact 6 cycles / 60s!
        sx = fire_x + math.sin(omega(6) * t + si * 2.0) * (5.0 + u * 8.0) + u * 8.0
        sy = fire_y - 18.0 - u * 115.0
        env = math.sin(u * math.pi)
        sr = px(5.2 + u * 9.0)
        od.ellipse((px(sx) - sr, px(sy) - sr, px(sx) + sr, px(sy) + sr), fill=rgba(moon_rim, int(18 * env)))

    for ei in range(20):
        cycles = 8 + (ei % 4) * 2
        u = ((t * cycles / DUR + ei * 0.19) % 1.0)
        ex = fire_x + math.sin(omega(12) * t + ei * 1.7) * (8.0 + u * 20.0) + (ei % 5 - 2) * 4.5
        ey = fire_y - 4.0 - u * 155.0
        a = int((1.0 - u) * 235)
        col = (255, 198, 96) if u < 0.48 else (242, 108, 42)
        er = px((1.25 + (ei % 3) * 0.42) * (1.0 - u * 0.35))
        od.ellipse((px(ex) - er * 2.2, px(ey) - er * 2.2, px(ex) + er * 2.2, px(ey) + er * 2.2), fill=rgba(col, a // 3))
        od.ellipse((px(ex) - er, px(ey) - er, px(ex) + er, px(ey) + er), fill=rgba(col, a))

    # 2. Wide Foreground Fallen Sitting Log (seen directly from behind Marrow!)
    log_l, log_r = cx - 44.0, cx + 38.0
    d.rounded_rectangle((px(log_l), px(log_y - 6.0), px(log_r), px(log_y + 15.0)),
                        radius=px(9.5), fill=(6, 8, 11), outline=(154, 108, 74), width=max(1, int(px(1.75))))
    # Warm golden bonfire rim glowing along the upper-right edge of the log!
    draw_seg(d, log_l + 10.0, log_y - 5.8, log_r - 8.0, log_y - 5.8, fire_rim, 1.45)
    # Wood-grain flowing curves
    draw_curve(d, quad_pts((log_l + 16, log_y + 2.5), (cx - 8, log_y + 0.2), (cx + 18, log_y + 3.2), 12), (96, 66, 46), 1.05)
    draw_curve(d, quad_pts((cx - 18, log_y + 9.2), (cx + 4, log_y + 7.2), (log_r - 12, log_y + 9.8), 12), (96, 66, 46), 1.05)
    # Cut wood spiral rings on left end
    d.ellipse((px(log_l - 1.5), px(log_y - 4.2), px(log_l + 14.5), px(log_y + 12.8)),
              fill=(6, 8, 11), outline=(182, 130, 90), width=max(1, int(px(1.3))))
    d.ellipse((px(log_l + 2.8), px(log_y + 0.2), px(log_l + 10.2), px(log_y + 8.4)),
              outline=(182, 130, 90), width=max(1, int(px(1.0))))

    # 3. Leaning Trail Lantern Staff (Left) & Pierced Dark Souls Sword (Right) framing Marrow!
    sx0, sy0 = cx - 38.0, log_y + 10.0
    sx1, sy1 = cx - 49.0, log_y - 72.0
    draw_curve(d, quad_pts((sx0, sy0), (cx - 45.0, log_y - 32.0), (sx1, sy1), 12), (156, 114, 80), 1.95)
    lan_sw = math.sin(omega(8) * t) * 2.0 + 0.8
    hk_x = sx1 + 11.5
    draw_curve(d, quad_pts((sx1, sy1 + 2.0), (sx1 + 6.0, sy1 - 1.8), (hk_x, sy1 + 2.5), 8), (156, 114, 80), 1.35)
    lx, ly = hk_x + lan_sw, sy1 + 15.0
    draw_seg(d, hk_x, sy1 + 2.5, lx, ly - 5.2, (156, 114, 80), 1.25)
    lp = 0.88 + 0.12 * math.sin(omega(18) * t)
    vol2.draw_glow_orb(od, px(lx), px(ly), px(20.0), (255, 206, 112), alpha=0.24 * lp)
    d.rounded_rectangle((px(lx - 3.8), px(ly - 5.2), px(lx + 3.8), px(ly + 5.2)),
                        radius=px(2.2), fill=(6, 8, 12), outline=(218, 170, 110), width=max(1, int(px(1.3))))
    lr = px(2.0 * lp)
    d.ellipse((px(lx) - lr, px(ly + 0.5) - lr, px(lx) + lr, px(ly + 0.5) + lr), fill=(255, 236, 178))

    # Pierced Dark Souls Sword planted peacefully on right ridge beside bonfire!
    pb.draw_pierced_sword(d, cx + 80.0, log_y + 2.0, t, {
        "ground_fill": (7, 11, 18),
        "ground_edge": (82, 118, 154),
        "fire_inner": (255, 198, 96),
        "fire_core": (255, 248, 224),
    }, flicker)

    # 4. MARROW'S BACK-VIEW ARMORED ARMS (Left gauntleted hand braced peacefully on log, right arm relaxed!)
    # Left arm draping calmly down onto the log beside hip
    l_el = (sh_l - 7.5, sh_y + 15.0)
    l_hn = (cx - 26.5, log_y - 3.5)
    pb.draw_flowing_limb(d, sh_l, sh_y + 3.0, l_el[0], l_el[1], 3.0, 2.5, fire_rim, armor_dim, 1.4)
    pb.draw_flowing_limb(d, l_el[0], l_el[1], l_hn[0], l_hn[1], 2.5, 3.0, fire_rim, armor_dim, 1.4)
    # Gauntlet resting gently on top of log
    d.rounded_rectangle((px(l_hn[0] - 3.8), px(l_hn[1] - 2.6), px(l_hn[0] + 3.8), px(l_hn[1] + 2.8)),
                        radius=px(2.0), fill=(4, 6, 10), outline=fire_rim, width=max(1, int(px(1.3))))

    # Right arm relaxed casually toward right knee/side
    r_el = (sh_r + 8.0, sh_y + 14.5)
    r_hn = (cx + 24.5, log_y - 4.0)
    pb.draw_flowing_limb(d, sh_r, sh_y + 3.0, r_el[0], r_el[1], 3.0, 2.5, fire_rim, armor_dim, 1.4)
    pb.draw_flowing_limb(d, r_el[0], r_el[1], r_hn[0], r_hn[1], 2.5, 3.0, fire_rim, armor_dim, 1.4)
    d.rounded_rectangle((px(r_hn[0] - 3.8), px(r_hn[1] - 2.6), px(r_hn[0] + 3.8), px(r_hn[1] + 2.8)),
                        radius=px(2.0), fill=(4, 6, 10), outline=fire_rim, width=max(1, int(px(1.3))))

    # 5. Back-View Armored Torso Silhouette + Layered Flowing Calligraphic Knight Cape Draping Over Log!
    # Backplate open-void silhouette
    back_poly = [
        (px(sh_l - 1.5), px(sh_y + 2.0)),
        (px(sh_r + 1.5), px(sh_y + 2.0)),
        (px(cx + 13.0), px(hip_y + 1.0)),
        (px(cx - 13.0), px(hip_y + 1.0)),
    ]
    d.polygon(back_poly, fill=(4, 6, 10))
    # Outer firelit edges of back armor
    draw_curve(d, quad_pts((sh_l - 1.5, sh_y + 2.0), (cx - 16.5, lerp(sh_y, hip_y, 0.5)), (cx - 13.0, hip_y + 1.0), 10), fire_rim, 1.55)
    draw_curve(d, quad_pts((sh_r + 1.5, sh_y + 2.0), (cx + 16.5, lerp(sh_y, hip_y, 0.5)), (cx + 13.0, hip_y + 1.0), 10), fire_rim, 1.55)

    # 5-Strand Flowing Calligraphic Dark Souls Cape draping gracefully down over the back of the log!
    w1 = math.sin(omega(10) * t) * 2.8 + 1.8
    w2 = math.sin(omega(10) * t - 1.2) * 4.5 + 3.2
    # Subtle dark-void cape drape mask so log lines don't cut through cape
    c_left = quad_pts((sh_l + 1.0, sh_y + 3.5), (cx - 18.0 - w1 * 0.4, lerp(sh_y, log_y, 0.6)), (cx - 21.0 - w2 * 0.55, log_y + 19.0), 12)
    c_right = quad_pts((cx + 20.0 - w2 * 0.45, log_y + 18.0), (cx + 17.5 - w1 * 0.35, lerp(sh_y, log_y, 0.6)), (sh_r - 1.0, sh_y + 3.5), 12)
    c_bot = quad_pts((cx - 21.0 - w2 * 0.55, log_y + 19.0), (cx - w2 * 0.5, log_y + 22.5), (cx + 20.0 - w2 * 0.45, log_y + 18.0), 12)
    d.polygon(c_left + c_bot[1:] + c_right[1:], fill=(5, 7, 11))
    # 5 luminous flowing fabric fold lines rippling gently in the slow night breeze!
    for si in range(5):
        frac = (si / 4.0) - 0.5  # -0.5 .. +0.5
        bx0 = cx + frac * 26.0
        by0 = sh_y + 3.5 + abs(frac) * 1.8
        mx_c = cx + frac * 34.0 - w1 * (0.45 + 0.12 * si)
        my_c = lerp(sh_y, log_y, 0.58)
        ex_c = cx + frac * 40.0 - w2 * (0.55 + 0.12 * si)
        ey_c = log_y + 18.5 + math.sin(omega(10) * t + si * 0.9) * 1.4 - abs(frac) * 2.0
        col_c = scarf_hi if si in (0, 4) else (scarf_col if si in (1, 3) else dim_rgb(scarf_hi, 0.72))
        draw_curve(d, quad_pts((bx0, by0), (mx_c, my_c), (ex_c, ey_c), 14), col_c, 1.55 if si in (0, 4) else 1.25)
    # Soft scalloped bottom cape hem curve
    draw_curve(d, c_bot, dim_rgb(scarf_hi, 0.85), 1.35)

    # 6. Twin Symmetrical Sculpted Fluted Dark Souls Pauldrons (moonlit tops + warm firelit outer rims!)
    for side in (-1, 1):
        px_p = cx + side * 15.8
        py_p = sh_y + 1.8
        box = (px(px_p - 6.8), px(py_p - 4.4), px(px_p + 6.8), px(py_p + 5.6))
        d.rounded_rectangle(box, radius=px(4.8), fill=(4, 6, 10))
        # Cool moonlight highlight across upper dome
        d.arc(box, start=190 if side < 0 else 170, end=350 if side < 0 else 350, fill=armor_edge, width=max(1, int(px(1.6))))
        # Warm firelight reflection hugging outer edge!
        d.arc(box, start=130 if side < 0 else -50, end=220 if side < 0 else 50, fill=fire_rim, width=max(1, int(px(1.5))))
        # Layered scalloped lame ridges across back of pauldron
        draw_curve(d, quad_pts((px_p - 6.0, py_p + 1.8), (px_p, py_p + 5.2), (px_p + 6.0, py_p + 1.8), 8), armor_trim, 1.25)
        draw_curve(d, quad_pts((px_p - 5.2, py_p - 1.0), (px_p, py_p + 2.0), (px_p + 5.2, py_p - 1.0), 8), armor_dim, 1.05)

    # Dual-strand flowing scarf collar wrapping nape & streaming gently left
    draw_curve(d, quad_pts((cx - 10.5, sh_y + 0.5), (cx, sh_y + 4.4), (cx + 10.5, sh_y + 0.5), 10), scarf_col, 2.2)
    sc_m = (cx - 18.0 - w1 * 0.9, sh_y + 6.5 + math.sin(omega(10) * t) * 2.2)
    sc_e = (cx - 33.0 - w2 * 1.1, sh_y + 11.0 + math.sin(omega(10) * t - 1.3) * 3.5)
    draw_curve(d, quad_pts((cx - 8.2, sh_y + 1.5), sc_m, sc_e, 12), scarf_hi, 1.65)
    draw_curve(d, quad_pts((cx - 7.0, sh_y + 3.4), (sc_m[0] + 2.0, sc_m[1] + 2.8), (sc_e[0] + 4.5, sc_e[1] + 3.8), 12), scarf_col, 1.2)

    # 7. BACK VIEW OF DARK SOULS FLUTED KNIGHT HELMET (Tilted Gently Upward Star-Gazing!)
    hx = cx + gaze_yaw * 0.35
    hy = sh_y - 13.2 - gaze_lift
    # Open-void sculpted dome + nape guard (pure back view!)
    n_left = quad_pts((hx - 7.5, hy + 10.8), (hx - 11.4, hy + 3.5), (hx - 10.4, hy - 5.5), 10)
    crown = quad_pts((hx - 10.4, hy - 5.5), (hx + gaze_yaw * 0.2, hy - 14.2), (hx + 10.4, hy - 5.5), 14)
    n_right = quad_pts((hx + 10.4, hy - 5.5), (hx + 11.4, hy + 3.5), (hx + 7.5, hy + 10.8), 10)
    n_bot = quad_pts((hx + 7.5, hy + 10.8), (hx, hy + 12.8), (hx - 7.5, hy + 10.8), 10)
    h_poly = n_left + crown[1:] + n_right[1:] + n_bot[1:]
    d.polygon(h_poly, fill=(4, 6, 10))
    # Cool starlight crown outline + warm firelight cheek/nape rims on BOTH sides!
    draw_curve(d, crown, moon_rim, 1.65)
    draw_curve(d, n_left, fire_rim, 1.6)
    draw_curve(d, n_right, fire_rim, 1.6)
    draw_curve(d, n_bot, armor_edge, 1.4)

    # Iconic fluted vertical central crest ridge & twin subtle rib arcs along the back of the steel helm!
    crest_x = hx + gaze_yaw * 0.65
    draw_curve(d, quad_pts((crest_x, hy - 11.2), (crest_x + gaze_yaw * 0.15, hy - 1.0), (hx + gaze_yaw * 0.3, hy + 11.8), 10), (242, 240, 232), 1.45)
    draw_curve(d, quad_pts((hx - 6.2, hy - 7.0), (hx - 6.8 + gaze_yaw * 0.3, hy + 1.5), (hx - 4.4, hy + 10.2), 10), armor_dim, 1.0)
    draw_curve(d, quad_pts((hx + 6.2, hy - 7.0), (hx + 6.8 + gaze_yaw * 0.3, hy + 1.5), (hx + 4.4, hy + 10.2), 10), armor_dim, 1.0)
    # Curved horizontal articulated neck-lame line at base of back helm
    draw_curve(d, quad_pts((hx - 9.2, hy + 5.8), (hx, hy + 8.6), (hx + 9.2, hy + 5.8), 10), armor_trim, 1.25)

    # 3 Soft Wave-Animated Knight Plume Strands cascading gently down-left from the back crest!
    for si in range(3):
        pw1 = math.sin(omega(12) * t - si * 0.7) * 2.2 + 2.2
        pw2 = math.sin(omega(12) * t - 1.4 - si * 0.7) * 3.6 + 3.4
        pl = quad_pts(
            (crest_x - 0.5 + si * 0.8, hy - 10.2 + si * 0.7),
            (crest_x - 8.5 - pw1, hy - 12.2 + si * 2.2),
            (crest_x - 16.5 - pw2 + si * 1.6, hy - 1.5 + si * 3.0),
            12,
        )
        draw_curve(d, pl, scarf_hi if si == 0 else scarf_col, 1.45 - si * 0.22)


def build_pixel_bone_stargaze_renderer():
    # Pure #000000 OLED deep cosmos sky backdrop cached once
    arr = np.zeros((H, W, 3), dtype=np.uint8)
    top_h = int(H * 0.52)
    y = np.linspace(0.0, 1.0, top_h, dtype=np.float32)[:, None, None]
    top_col = np.array([10, 18, 36], dtype=np.float32)
    arr[:top_h, :, :] = np.clip(((1.0 - y) ** 1.35) * top_col[None, None, :], 0, 255).astype(np.uint8)
    bg_base = Image.fromarray(arr, mode="RGB")

    # Rich periodic twinkling starfield across the vast stargazing sky!
    rng_s = np.random.default_rng(2505)
    stars = [
        (rng_s.uniform(8.0, WORLD_W - 8.0), rng_s.uniform(12.0, WORLD_H * 0.62),
         rng_s.uniform(0.75, 2.05), int(rng_s.integers(4, 13)), rng_s.uniform(0.0, TAU))
        for _ in range(74)
    ]

    # Delicate luminous constellation patterns high in the midnight cosmos!
    constellations = [
        [(52, 118), (84, 136), (118, 124), (146, 152), (116, 174)],
        [(188, 168), (222, 182), (254, 164), (274, 196)],
        [(76, 232), (112, 248), (144, 236), (176, 256)],
    ]

    owl_theme = {
        "moon": (244, 240, 224),
    }

    ridge_y = WORLD_H * 0.77
    cx_hero = WORLD_W * 0.42
    log_y = ridge_y + 5.0

    def frame_fn(t: float):
        img = bg_base.copy()
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        od = ImageDraw.Draw(ov, "RGBA")

        moon_col = (244, 240, 224)
        flicker = 0.92 + 0.045 * math.sin(omega(24) * t) + 0.030 * math.sin(omega(38) * t + 1.1)

        # 1. Vast Twinkling Starfield + Softly Breathing Constellation Lines + Crescent Moon
        for sx, sy, sr, kc, ph in stars:
            tw = 0.36 + 0.64 * math.sin(omega(kc) * t + ph)
            r = px(sr * 0.54)
            od.ellipse((px(sx) - r, px(sy) - r, px(sx) + r, px(sy) + r), fill=rgba(moon_col, int(45 + 195 * tw)))

        for ci, poly in enumerate(constellations):
            ca = int(28 + 26 * (0.5 + 0.5 * math.sin(omega(2) * t + ci * 2.1)))
            for j in range(len(poly) - 1):
                p0, p1 = poly[j], poly[j + 1]
                draw_seg(od, p0[0], p0[1], p1[0], p1[1], (176, 212, 248, ca), 0.75)
            for p0 in poly:
                r = px(1.55)
                od.ellipse((px(p0[0]) - r, px(p0[1]) - r, px(p0[0]) + r, px(p0[1]) + r), fill=(242, 248, 255, min(230, ca * 4)))

        # Seamless vector crescent moon high right
        mx_u, my_u, mr_u = WORLD_W * 0.78, WORLD_H * 0.145, 14.5
        mx, my, mr = px(mx_u), px(my_u), px(mr_u)
        vol2.draw_glow_orb(od, mx, my, mr * 3.1, moon_col, alpha=0.14)
        vol2.draw_glow_orb(od, mx, my, mr * 1.7, moon_col, alpha=0.22)
        cpts = [(mx + math.cos(math.radians(50 + 260 * i / 27)) * mr,
                 my + math.sin(math.radians(50 + 260 * i / 27)) * mr) for i in range(28)]
        pt, pb_p, pc = cpts[-1], cpts[0], (mx - mr * 0.44, my)
        for i in range(1, 18):
            u = i / 18.0
            om = 1.0 - u
            cpts.append((om * om * pt[0] + 2 * om * u * pc[0] + u * u * pb_p[0],
                         om * om * pt[1] + 2 * om * u * pc[1] + u * u * pb_p[1]))
        od.polygon(cpts, fill=rgba(moon_col, 250))

        # 2 Slow Graceful Shooting Stars streaking calmly across the sky (t=17.5s & t=45.5s!)
        for st0, sx_a, sx_b, sy_a, sy_b in ((17.5, 42.0, 224.0, 58.0, 142.0), (45.5, 258.0, 86.0, 74.0, 154.0)):
            if st0 <= t <= st0 + 1.05:
                u = (t - st0) / 1.05
                x1, y1 = lerp(sx_a, sx_b, u), lerp(sy_a, sy_b, u)
                x0, y0 = lerp(sx_a, sx_b, max(0.0, u - 0.18)), lerp(sy_a, sy_b, max(0.0, u - 0.18))
                a = int(242 * math.sin(u * math.pi))
                draw_seg(od, x0, y0, x1, y1, (255, 246, 216, a), 1.6)
                r = px(2.0)
                od.ellipse((px(x1) - r, px(y1) - r, px(x1) + r, px(y1) + r), fill=(255, 255, 255, a))

        # 2. Broad-Winged Nocturnal Owl sweeping silently across the moonlit valley (2 exact 30s passes!)
        half_u = (t % 30.0) / 30.0
        going_right = t < 30.0
        ox = lerp(-34.0, WORLD_W + 34.0, half_u) if going_right else lerp(WORLD_W + 34.0, -34.0, half_u)
        dir_x = 1.0 if going_right else -1.0
        glide_wave = 0.5 + 0.5 * math.sin(omega(4) * t + 0.6)
        g_blend = smoothstep((glide_wave - 0.35) / 0.30)
        w_phase = omega(40) * t
        wing_lift = (1.0 - g_blend) * (-math.cos(w_phase) * 2.4)
        oy = WORLD_H * 0.43 + math.sin(omega(4) * t) * 14.0 + wing_lift
        bank = math.cos(omega(4) * t) * 6.5 * dir_x
        pb.draw_broad_winged_owl(d, od, ox, oy, dir_x, bank, w_phase, g_blend, owl_theme)

        # 3. Sweeping Open-Void Mountain & Pine Valley Ridges below the cliff overlook!
        sway = math.sin(omega(6) * t) * 2.0 + 0.8
        # Far mountain range contour
        m_far = quad_pts((0, ridge_y - 62), (WORLD_W * 0.30, ridge_y - 134), (WORLD_W * 0.62, ridge_y - 76), 16) + \
                quad_pts((WORLD_W * 0.62, ridge_y - 76), (WORLD_W * 0.84, ridge_y - 118), (WORLD_W, ridge_y - 58), 10)[1:]
        d.polygon([(0, px(ridge_y + 15))] + m_far + [(W, px(ridge_y + 15))], fill=(7, 11, 20))
        draw_curve(d, m_far, (64, 90, 122), 1.2)

        # Valley sentinel conifers framing left & right edges (leaving the center valley wide open!)
        pb.draw_pine_tree(d, WORLD_W * 0.04, ridge_y + 8, 152, 36, sway * 0.7, (16, 26, 38), None)
        pb.draw_pine_tree(d, WORLD_W * 0.13, ridge_y + 8, 118, 30, sway, (24, 38, 54), (108, 146, 186))
        pb.draw_pine_tree(d, WORLD_W * 0.87, ridge_y + 8, 122, 31, sway * 0.9, (24, 38, 54), (108, 146, 186))
        pb.draw_pine_tree(d, WORLD_W * 0.96, ridge_y + 8, 156, 37, sway * 0.7, (16, 26, 38), None)

        # Foreground mossy overlook ground contour
        g_pts = [(px(WORLD_W * i / 32.0), px(ridge_y - math.sin(i / 32.0 * math.pi) * 8.0)) for i in range(33)]
        d.polygon([(0, H)] + g_pts + [(W, H)], fill=(6, 10, 16))
        draw_curve(d, g_pts, (78, 114, 146), 1.55)
        for i, frac in enumerate((0.06, 0.14, 0.24, 0.78, 0.87, 0.94)):
            gx = WORLD_W * frac
            gy = ridge_y - math.sin(frac * math.pi) * 8.0 + 2.0
            gh = 9.5 + (i % 3) * 3.8
            sw = math.sin(omega(8) * t + i * 1.3) * 2.0 + 0.9
            draw_curve(d, quad_pts((gx, gy), (gx + sw * 0.3, gy - gh * 0.55), (gx + sw, gy - gh), 8), (82, 132, 136), 1.2)

        # 4. BACK VIEW OF MARROW STAR-GAZING ON THE FALLEN LOG!
        draw_back_view_stargazing_knight(d, od, cx_hero, log_y, t, flicker)

        # 5. Periodic Golden & Ice-Blue Fireflies floating serenely across the valley!
        draw_periodic_fireflies(od, t, (255, 226, 138), count=13, seed=5201, y_min_u=WORLD_H * 0.30, y_max_u=ridge_y - 10.0)
        draw_periodic_fireflies(od, t, (186, 228, 255), count=7, seed=5202, y_min_u=WORLD_H * 0.24, y_max_u=ridge_y - 18.0)

        draw_whisper_pill(od, "A SLOW NIGHT  •  PIXEL BONE", (214, 184, 136))
        return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")

    return frame_fn


# ---------------------------------------------------------------------------
# Parallel 60-Second Seamless Reel Encoder
# ---------------------------------------------------------------------------
def render_reel(kind: str):
    if kind == "pixel_pond":
        filename = "A Slow Night - Pixel Pond (60s Seamless Loop).mp4"
        preview_name = "pixel_pond_slow_night.jpg"
        preview_t = 18.0
        wav_path = OUT_DIR / ".tmp_slow_night_pond.wav"
        synthesize_pixel_pond_slow_night_audio(wav_path)
        frame_fn = build_pixel_pond_renderer()
    else:
        filename = "A Slow Night - Pixel Bone (60s Seamless Loop).mp4"
        preview_name = "pixel_bone_slow_night.jpg"
        preview_t = 18.0
        wav_path = OUT_DIR / ".tmp_slow_night_bone.wav"
        synthesize_pixel_bone_slow_night_audio(wav_path)
        frame_fn = build_pixel_bone_stargaze_renderer()

    mp4_path = OUT_DIR / filename
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{W}x{H}", "-pix_fmt", "rgb24", "-r", str(FPS), "-i", "-",
        "-i", str(wav_path),
        "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", str(SR),
        "-movflags", "+faststart", "-shortest",
        str(mp4_path),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    total_frames = int(round(DUR * FPS))
    preview_idx = int(round(preview_t * FPS))

    for fi in range(total_frames):
        t = fi / FPS
        frame = frame_fn(t)
        if fi == preview_idx:
            frame.save(PREVIEW_DIR / preview_name, quality=92)
        proc.stdin.write(frame.tobytes())

    proc.stdin.close()
    rc = proc.wait()
    if wav_path.exists():
        wav_path.unlink()
    if rc != 0:
        raise RuntimeError(f"ffmpeg failed on {kind} (exit {rc})")
    return kind, mp4_path.name, mp4_path.stat().st_size


def main():
    print("Rendering 'A Slow Night' — Two 60s Harmonious Seamless Loop Reels (Pixel Pond & Pixel Bone)...")
    with concurrent.futures.ProcessPoolExecutor(max_workers=2) as ex:
        futs = [ex.submit(render_reel, k) for k in ("pixel_pond", "pixel_bone")]
        for fut in concurrent.futures.as_completed(futs):
            kind, name, size = fut.result()
            print(f"  [OK] {kind}: {name} ({size / 1024:.0f} KB)")
    print("Both 60s seamless loops rendered cleanly.")


if __name__ == "__main__":
    main()
