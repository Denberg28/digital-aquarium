#!/usr/bin/env python3
"""
Pixel Bone — Director's Cut v2 (60 fps Smooth-Flowing Cinema Edition):
"Full Speed Ahead"

Inspired by:
  "Gentle reminder. If something excites you and scares you at the same time,
   go full speed ahead."

Upgrades in Director's Cut v2:
  - True 60 fps smooth animation (1,500 frames @ 1080x1920, H.264 + 48 kHz stereo AAC)
  - Real 10-node Verlet cloth physics for Marrow's 3-strand scarlet cape & scarf
  - 28-point velocity ribbon trails for the calligraphic Swallow & soul-ember flight wake
  - Variable-width tapered sumi-e brush-ribbon renderer (draw_brush_ribbon)
  - Continuous joint-angle skeleton pose blender (anticipation crouch -> explosive push-off ->
    weightless chasm leap -> one-knee shock-absorbing hero landing -> triumphant rise)
  - 5-layer parallax world (undulating silk aurora, mountain cathedral peaks, ancient broken
    bridge pillars, wind-bent cliff flora & leaning signpost, foreground bokeh speed-embers)
  - Living cinema camera (1.18x slow heartbeat push-in -> 0.32x takeoff slow-motion dilation ->
    0.90x wide chasm pull-back -> peaceful dawn settle)
  - Animated hand-drawn editorial quote annotations (brush underline under "excites",
    hand-drawn circle around "scares", luminous highlight sweep behind "go full speed ahead.")
  - Cinema-grade stereo audio with a 0.40s "silence before the drop" heartbeat & breath!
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
# Output & Video Configuration (True 60 fps Vertical HD Cinema!)
# ---------------------------------------------------------------------------
OUT_DIR = Path(__file__).resolve().parent
PREVIEW_DIR = OUT_DIR / "previews"
W, H = 1080, 1920
FPS = 60
SR = 48000
DURATION = 25.0
TOTAL_FRAMES = int(round(DURATION * FPS))

SCALE = W / 320.0  # 3.375 px per logical unit
WORLD_W = 320.0
WORLD_H = H / SCALE  # 568.8889

FONT_SERIF_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
FONT_SANS_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

# Rich OLED Cinema Palette
SKY_TOP = (10, 22, 54)
MOON_COL = (240, 248, 255)
GOLD_BRIGHT = (255, 232, 148)
EMBER_OUTER = (248, 122, 48)
SCARF_RED = (218, 74, 66)
SCARF_HI = (255, 166, 130)
SWALLOW_CYAN = (170, 238, 255)
AURORA_TEAL = (76, 214, 186)
AURORA_VIOLET = (128, 102, 224)
CLIFF_EDGE = (126, 152, 186)
MIST_BLUE = (68, 110, 168)
HIGHLIGHT_MINT = (118, 216, 174)


def ps(s: float) -> float:
    return s * SCALE


def lerp(a: float, b: float, u: float) -> float:
    return a + (b - a) * u


def clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


def smoothstep(u: float) -> float:
    u = clamp(u, 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def smootherstep(u: float) -> float:
    u = clamp(u, 0.0, 1.0)
    return u * u * u * (u * (u * 6.0 - 15.0) + 10.0)


def rgba(rgb: Tuple[int, int, int], a: float) -> Tuple[int, int, int, int]:
    return (rgb[0], rgb[1], rgb[2], int(clamp(a, 0.0, 255.0)))


def quad_pts(p0, p1, p2, steps: int = 14) -> List[Tuple[float, float]]:
    pts = []
    for i in range(steps + 1):
        t = i / steps
        mt = 1.0 - t
        pts.append((
            mt * mt * p0[0] + 2.0 * mt * t * p1[0] + t * t * p2[0],
            mt * mt * p0[1] + 2.0 * mt * t * p1[1] + t * t * p2[1],
        ))
    return pts


def draw_brush_ribbon(
    d: ImageDraw.ImageDraw,
    pts_px: List[Tuple[float, float]],
    widths_px: List[float],
    fill_rgba: Tuple[int, int, int, int],
    edge_rgba: Tuple[int, int, int, int] | None = None,
) -> None:
    """Draw an organic variable-width tapered sumi-e calligraphic ribbon polygon."""
    n = len(pts_px)
    if n < 2:
        return
    left_side: List[Tuple[float, float]] = []
    right_side: List[Tuple[float, float]] = []
    for i in range(n):
        p_prev = pts_px[max(0, i - 1)]
        p_next = pts_px[min(n - 1, i + 1)]
        dx = p_next[0] - p_prev[0]
        dy = p_next[1] - p_prev[1]
        L = math.hypot(dx, dy)
        if L < 1e-4:
            nx, ny = 0.0, -1.0
        else:
            nx, ny = -dy / L, dx / L
        hw = max(0.35, widths_px[i] * 0.5)
        left_side.append((pts_px[i][0] + nx * hw, pts_px[i][1] + ny * hw))
        right_side.append((pts_px[i][0] - nx * hw, pts_px[i][1] - ny * hw))
    poly = left_side + list(reversed(right_side))
    d.polygon(poly, fill=fill_rgba)
    if edge_rgba is not None:
        d.line(left_side, fill=edge_rgba, width=1)


# ---------------------------------------------------------------------------
# Continuous Kinematic Pose & Pre-Simulated Physics Timeline (1,500 frames)
# ---------------------------------------------------------------------------
@dataclass
class MarrowPose:
    wx: float
    wy: float
    crouch: float
    lean: float
    # Joint angles in degrees relative to vertical-down (0 = down, + = forward/right, - = back/left)
    l_thigh: float
    l_shin: float
    r_thigh: float
    r_shin: float
    l_arm: float
    l_fore: float
    r_arm: float
    r_fore: float
    head_pitch: float
    happy_u: float
    fierce_u: float
    heart_pulse: float
    one_knee_u: float


@dataclass
class FrameSim:
    fi: int
    t: float
    sim_t: float
    time_scale: float
    cam_x: float
    cam_y: float
    cam_zoom: float
    speed_amt: float
    marrow: MarrowPose
    cape_strands: List[List[Tuple[float, float]]]  # 3 Verlet cloth strands (10 nodes each)
    swallow_pos: Tuple[float, float] | None
    swallow_angle: float
    swallow_trail: List[Tuple[float, float]]       # 28-point velocity ribbon history
    ember_trail: List[Tuple[float, float]]         # Marrow's blazing flight wake
    wolf_pos: Tuple[float, float, float, float, float, float, float, float]  # (wx, wy, facing, wa, wp, bow, leap_u, sit_u)


def _blend_pose(a: MarrowPose, b: MarrowPose, u: float) -> MarrowPose:
    u = smootherstep(u)
    return MarrowPose(
        wx=lerp(a.wx, b.wx, u), wy=lerp(a.wy, b.wy, u),
        crouch=lerp(a.crouch, b.crouch, u), lean=lerp(a.lean, b.lean, u),
        l_thigh=lerp(a.l_thigh, b.l_thigh, u), l_shin=lerp(a.l_shin, b.l_shin, u),
        r_thigh=lerp(a.r_thigh, b.r_thigh, u), r_shin=lerp(a.r_shin, b.r_shin, u),
        l_arm=lerp(a.l_arm, b.l_arm, u), l_fore=lerp(a.l_fore, b.l_fore, u),
        r_arm=lerp(a.r_arm, b.r_arm, u), r_fore=lerp(a.r_fore, b.r_fore, u),
        head_pitch=lerp(a.head_pitch, b.head_pitch, u),
        happy_u=lerp(a.happy_u, b.happy_u, u), fierce_u=lerp(a.fierce_u, b.fierce_u, u),
        heart_pulse=lerp(a.heart_pulse, b.heart_pulse, u), one_knee_u=lerp(a.one_knee_u, b.one_knee_u, u),
    )


def sample_marrow_pose(t: float, sim_t: float, cliff_y: float) -> MarrowPose:
    """Continuously blended kinematic pose with anticipation, squash/stretch, leap & one-knee landing."""
    cy = cliff_y
    sy = cy - 12.0  # elevated far summit

    # Heartbeat visual pulse accelerating during Acts 1-2!
    if t < 11.4:
        hb_freq = lerp(1.15, 2.25, clamp(t / 11.4, 0.0, 1.0))
        hp = 0.85 + 0.55 * (max(0.0, math.sin(t * math.pi * 2.0 * hb_freq)) ** 4)
    elif t < 18.6:
        hp = 1.45 + 0.25 * math.sin(t * 9.0)
    else:
        hp = 0.95 + 0.16 * math.sin(t * 2.4)

    # Pose library helpers
    def pose_stand(wx: float, wy: float, lean: float = 1.5, pitch: float = 0.0, happy: float = 0.0, raise_u: float = 0.0) -> MarrowPose:
        br = math.sin(sim_t * 2.4) * 0.7
        return MarrowPose(
            wx, wy, 0.5 + br * 0.25, lean,
            -14.0, -8.0, 18.0, 6.0,
            16.0, 34.0, lerp(-8.0, 128.0, raise_u), lerp(18.0, 152.0, raise_u),
            pitch, happy, 0.0, hp, 0.0,
        )

    def pose_walk(wx: float, wy: float, ph: float, speed: float = 1.0) -> MarrowPose:
        sw = math.sin(ph)
        l_th = sw * 34.0 * speed
        r_th = -sw * 34.0 * speed
        l_sh = l_th - max(0.0, -math.cos(ph)) * 38.0 * speed - 8.0
        r_sh = r_th - max(0.0, math.cos(ph)) * 38.0 * speed - 8.0
        return MarrowPose(
            wx, wy - abs(math.cos(ph)) * 2.5 * speed, 2.8 * speed, 4.5 + 8.5 * speed,
            l_th, l_sh, r_th, r_sh,
            -sw * 42.0 * speed, -sw * 42.0 * speed + 35.0,
            sw * 46.0 * speed, sw * 46.0 * speed + 40.0,
            3.0 * speed, 0.0, speed, hp, 0.0,
        )

    def pose_crouch(wx: float, wy: float) -> MarrowPose:
        return MarrowPose(
            wx, wy, 9.5, 11.5,
            -38.0, -72.0, 46.0, -8.0,
            -32.0, -18.0, 26.0, 10.0,
            -6.0, 0.0, 1.0, hp * 1.15, 0.0,
        )

    def pose_leap(wx: float, wy: float, u: float) -> MarrowPose:
        # Takeoff push-off stretch (u<0.18) -> iconic forward runner-leap (u=0.18..0.82) -> landing prep (u>0.82)
        if u < 0.18:
            su = smoothstep(u / 0.18)
            return MarrowPose(
                wx, wy, lerp(6.0, 2.0, su), lerp(13.0, 15.5, su),
                lerp(-42.0, -56.0, su), lerp(-68.0, -64.0, su),
                lerp(54.0, 74.0, su), lerp(-10.0, -28.0, su),
                lerp(-46.0, -68.0, su), lerp(-35.0, -58.0, su),
                lerp(48.0, 72.0, su), lerp(68.0, 96.0, su),
                -8.0, 0.0, 1.0, hp, 0.0,
            )
        if u < 0.84:
            # Weightless soaring arc with subtle rhythmic mid-air hover drift!
            fl = math.sin(u * math.pi * 2.0) * 5.0
            return MarrowPose(
                wx, wy, 2.5, 15.5,
                -54.0 - fl, -68.0 - fl,
                74.0 + fl, -22.0 + fl * 0.5,
                -66.0 - fl, -54.0,
                76.0 + fl * 0.6, 102.0 + fl * 0.5,
                -9.0, 0.0, 1.0, hp, 0.0,
            )
        lu = smoothstep((u - 0.84) / 0.16)
        return MarrowPose(
            wx, wy, lerp(2.5, 8.5, lu), lerp(15.5, 11.0, lu),
            lerp(-54.0, -32.0, lu), lerp(-68.0, -76.0, lu),
            lerp(74.0, 48.0, lu), lerp(-22.0, -6.0, lu),
            lerp(-66.0, -38.0, lu), lerp(-54.0, -22.0, lu),
            lerp(76.0, 32.0, lu), lerp(102.0, 18.0, lu),
            lerp(-9.0, 8.0, lu), 0.0, 1.0 - lu * 0.5, hp, lu,
        )

    def pose_one_knee(wx: float, wy: float) -> MarrowPose:
        # Classic heroic Dark Souls / anime one-knee landing absorbing momentum!
        return MarrowPose(
            wx, wy, 10.5, 10.0,
            -30.0, -82.0, 52.0, -4.0,
            -42.0, -28.0, 26.0, 4.0,
            12.0, 0.0, 0.4, hp, 1.0,
        )

    # Smooth timeline with generous overlap cross-fades!
    if t < 5.6:
        return pose_stand(116.0, cy, lean=2.0, pitch=2.0)
    if t < 7.6:
        u = (t - 5.6) / 2.0
        wx = lerp(116.0, 148.0, smootherstep(u))
        w_p = pose_walk(wx, cy, u * math.pi * 2.2, speed=0.55)
        if u < 0.25:
            return _blend_pose(pose_stand(wx, cy, 2.0, 2.0), w_p, u / 0.25)
        if u > 0.72:
            return _blend_pose(w_p, pose_stand(wx, cy, 5.5, 14.0), (u - 0.72) / 0.28)
        return w_p
    if t < 9.8:
        # Peer nervously over the crumbling abyss edge
        u = (t - 7.6) / 2.2
        return pose_stand(148.0, cy, lean=5.5 + math.sin(u * math.pi) * 2.0, pitch=lerp(14.0, -4.0, smoothstep((u - 0.55) / 0.45)))
    if t < 11.4:
        # Step back & coil deep into sprinter's anticipation crouch!
        u = (t - 9.8) / 1.6
        wx = lerp(148.0, 128.0, smootherstep(u))
        return _blend_pose(pose_stand(wx, cy, 5.0, -4.0), pose_crouch(wx, cy), u)
    if t < 13.15:
        # FULL SPEED ACCELERATION SPRINT to cliff edge (x = 128 -> 174)!
        u = (t - 11.4) / 1.75
        wx = lerp(128.0, 174.0, u * u)
        sp = pose_walk(wx, cy, sim_t * 14.5, speed=1.18)
        if u < 0.22:
            return _blend_pose(pose_crouch(wx, cy), sp, u / 0.22)
        if u > 0.85:
            return _blend_pose(sp, pose_leap(wx, cy, 0.0), (u - 0.85) / 0.15)
        return sp
    if t < 18.30:
        # SOARING HEROIC CHASM LEAP (with apex weightlessness & takeoff slow-mo dilation!)
        u = (t - 13.15) / 5.15
        # Slightly stretched horizontal motion near takeoff, smooth float at apex!
        hx = lerp(174.0, 490.0, u)
        arc = (math.sin(u * math.pi) ** 0.88) * 124.0
        hy = lerp(cy, sy, u) - arc
        return pose_leap(hx, hy, u)
    if t < 20.6:
        # One-knee hero slide across summit (18.3..19.3), hold breath, then smoothly rise tall!
        u = (t - 18.30) / 2.30
        wx = lerp(490.0, 526.0, 1.0 - (1.0 - min(1.0, u * 1.45)) ** 2.6)
        ok = pose_one_knee(wx, sy)
        if u < 0.45:
            return ok
        ru = (u - 0.45) / 0.55
        return _blend_pose(ok, pose_stand(wx, sy, lean=1.5, pitch=-6.0, happy=1.0, raise_u=0.0), ru)
    # Triumphant Dawn Summit Finale!
    vu = smoothstep((t - 20.8) / 1.4)
    return pose_stand(526.0, sy, lean=1.2, pitch=-8.0, happy=1.0, raise_u=vu * 0.85)


def simulate_timeline() -> List[FrameSim]:
    """Pre-simulate all 1,500 frames (60 fps) of Verlet cloth, Swallow wake, wolf & living cinema camera."""
    cliff_y = 428.0
    dt_real = 1.0 / FPS

    # Initialize 3 Verlet cape strands (10 nodes each)
    n_nodes = 10
    seg_len = 3.8
    strands_curr = [[(114.0 - i * seg_len, cliff_y - 42.0 + i * 2.2) for i in range(n_nodes)] for _ in range(3)]
    strands_prev = [list(s) for s in strands_curr]

    swallow_trail: List[Tuple[float, float]] = []
    ember_trail: List[Tuple[float, float]] = []

    cam_x, cam_y, cam_zoom = 0.0, 0.0, 1.0
    sim_t = 0.0
    frames: List[FrameSim] = []

    for fi in range(TOTAL_FRAMES):
        t = fi * dt_real

        # Heroic 0.32x takeoff slow-motion dilation right as rear boot leaves cliff (t=13.05..13.85)!
        if 13.00 <= t <= 13.95:
            su = (t - 13.00) / 0.95
            time_scale = 1.0 - 0.68 * (math.sin(su * math.pi) ** 1.4)
        else:
            time_scale = 1.0
        sim_t += dt_real * time_scale

        # Speed intensity curve (11.4..18.5)
        speed_amt = 0.0
        if 11.4 <= t <= 18.6:
            speed_amt = smootherstep(min((t - 11.4) / 0.75, (18.6 - t) / 0.9))

        m = sample_marrow_pose(t, sim_t, cliff_y)

        # Living Cinema Camera targets (push-in on heartbeat -> pull-back over vast chasm -> warm settle)
        if t < 11.5:
            tz = lerp(1.00, 1.18, smootherstep(clamp((t - 1.5) / 9.2, 0.0, 1.0)))
        elif t < 15.0:
            tz = lerp(1.18, 0.90, smootherstep((t - 11.5) / 3.5))
        elif t < 18.6:
            tz = lerp(0.90, 0.94, smootherstep((t - 15.0) / 3.6))
        else:
            tz = lerp(0.94, 1.04, smootherstep(clamp((t - 18.6) / 3.5, 0.0, 1.0)))

        tx = clamp(m.wx - 132.0 + (24.0 if 11.5 <= t <= 18.4 else 0.0), -8.0, 392.0)
        ty = clamp((m.wy - cliff_y) * 0.42 - (12.0 if t >= 20.5 else 0.0), -54.0, 6.0)
        # Smooth critically-damped camera follow + organic breath drift
        cam_x += (tx - cam_x) * (1.0 - math.exp(-dt_real * 5.2))
        cam_y += (ty - cam_y) * (1.0 - math.exp(-dt_real * 5.2))
        cam_zoom += (tz - cam_zoom) * (1.0 - math.exp(-dt_real * 3.8))
        breath_x = math.sin(t * 0.75) * 1.1
        breath_y = math.cos(t * 0.58) * 1.3

        # Impact camera tremble on takeoff & one-knee summit landing
        sh_x, sh_y = 0.0, 0.0
        for st, pk in [(13.15, 3.8), (18.30, 4.4)]:
            dt_e = t - st
            if 0.0 <= dt_e <= 0.42:
                amp = pk * math.exp(-dt_e * 9.5)
                sh_x += math.sin(t * 92.0) * amp
                sh_y += math.cos(t * 116.0) * amp * 0.7

        # Update 3 Verlet Cloth Cape Strands anchored to Marrow's shoulders!
        hip_y = m.wy - 23.0 + m.crouch
        sh_x_a = m.wx + 2.5 + m.lean - 4.0
        sh_y_a = hip_y - 20.0 + m.crouch * 0.25
        wind_x = -24.0 - speed_amt * 125.0 + math.sin(sim_t * 3.8) * 12.0
        wind_y = -6.0 - speed_amt * 28.0 + math.cos(sim_t * 4.5) * 9.0
        dt_c = dt_real * time_scale

        for si in range(3):
            curr = strands_curr[si]
            prev = strands_prev[si]
            anchor = (sh_x_a - si * 0.8, sh_y_a + 1.5 + si * 1.6)
            curr[0] = anchor
            prev[0] = anchor
            grav = 76.0 + si * 10.0
            for i in range(1, n_nodes):
                cx, cy = curr[i]
                px0, py0 = prev[i]
                vx = (cx - px0) * 0.945
                vy = (cy - py0) * 0.945
                flut = math.sin(sim_t * (8.5 + si * 1.3) - i * 0.75) * (16.0 + speed_amt * 36.0)
                nx = cx + vx + (wind_x - si * 6.0) * dt_c * dt_c * 8.5
                ny = cy + vy + (grav + wind_y + flut) * dt_c * dt_c * 5.2
                # Prevent cloth sinking below cliff floor
                floor_y = (cliff_y - 12.0) if nx > 456.0 else cliff_y
                if nx < 178.0 or nx > 456.0:
                    if ny > floor_y - 1.5:
                        ny = floor_y - 1.5
                prev[i] = (cx, cy)
                curr[i] = (nx, ny)
            # Distance constraint solver (4 iterations for silky inextensible ribbon!)
            s_len = seg_len * (1.0 + si * 0.08)
            for _ in range(4):
                curr[0] = anchor
                for i in range(1, n_nodes):
                    x0, y0 = curr[i - 1]
                    x1, y1 = curr[i]
                    dx, dy = x1 - x0, y1 - y0
                    dist = max(1e-4, math.hypot(dx, dy))
                    diff = (dist - s_len) / dist
                    if i == 1:
                        curr[i] = (x1 - dx * diff, y1 - dy * diff)
                    else:
                        curr[i - 1] = (x0 + dx * diff * 0.35, y0 + dy * diff * 0.35)
                        curr[i] = (x1 - dx * diff * 0.65, y1 - dy * diff * 0.65)

        # Marrow blazing flight wake ribbon (active during sprint & leap!)
        if 11.4 <= t <= 18.8:
            ember_trail.insert(0, (m.wx + m.lean * 0.3, hip_y - 6.0))
            if len(ember_trail) > 26:
                ember_trail.pop()
        elif ember_trail:
            ember_trail.pop()

        # Luminous Ink-Brush Swallow flight path + 28-point velocity ribbon trail!
        sw_pos = None
        sw_ang = 0.0
        if t >= 6.8:
            if t < 11.4:
                u = (t - 6.8) / 4.6
                sx = lerp(-24.0, 292.0, smootherstep(u))
                sy = lerp(196.0, 286.0, u) + math.sin(u * math.pi) * 92.0
            elif t < 18.6:
                u = (t - 11.4) / 7.2
                sx = lerp(218.0, 578.0, u)
                sy = lerp(304.0, 126.0, u) - math.sin(u * math.pi) * 24.0
            else:
                u = (t - 18.6) / 6.4
                sx = 578.0 + math.sin(u * math.pi * 1.5) * 42.0 - u * 58.0
                sy = lerp(126.0, 96.0, smootherstep(u))
            sw_pos = (sx, sy)
            if swallow_trail:
                sw_ang = math.atan2(sy - swallow_trail[0][1], sx - swallow_trail[0][0])
            swallow_trail.insert(0, sw_pos)
            if len(swallow_trail) > 28:
                swallow_trail.pop()

        # Silver Woodland Wolf companion (steps to cliff rim FIRST, looks back encouragingly, bows, leaps ahead!)
        if t < 6.0:
            wolf_pos = (-40.0, cliff_y + 2.0, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0)
        elif t < 8.6:
            # Trots past Marrow right up to the cliff rim (cleanly ahead at x=169)!
            u = smootherstep((t - 6.0) / 2.6)
            wx_w = lerp(24.0, 169.0, u)
            wolf_pos = (wx_w, cliff_y + 2.0, 1.0, max(0.0, math.sin(u * math.pi)) ** 0.45, sim_t * 8.0, 0.0, 0.0, 0.0)
        elif t < 10.6:
            # Turns back toward Marrow with encouraging play-bow!
            u = (t - 8.6) / 2.0
            bow = math.sin(u * math.pi)
            wolf_pos = (169.0, cliff_y + 2.0, -1.0, 0.0, 0.0, bow, 0.0, 0.0)
        elif t < 12.2:
            # Turns forward & springs off the rim cleanly ahead!
            u = (t - 10.6) / 1.6
            wx_w = lerp(169.0, 178.0, smoothstep(u))
            wolf_pos = (wx_w, cliff_y + 2.0, 1.0, 0.75 * smoothstep(u), sim_t * 10.0, 0.0, 0.0, 0.0)
        elif t < 17.6:
            # Soaring fearless leap across the chasm cleanly ahead & beneath Marrow!
            u = (t - 12.2) / 5.4
            wx_w = lerp(178.0, 480.0, u)
            wy_w = lerp(cliff_y + 2.0, cliff_y - 10.0, u) - (math.sin(u * math.pi) ** 0.9) * 86.0
            wolf_pos = (wx_w, wy_w, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0)
        else:
            u = smootherstep(clamp((t - 17.6) / 1.5, 0.0, 1.0))
            wx_w = lerp(480.0, 492.0, u)
            sit_u = smootherstep(clamp((t - 19.6) / 1.2, 0.0, 1.0))
            wolf_pos = (wx_w, cliff_y - 10.0, 1.0, max(0.0, math.sin(u * math.pi)), sim_t * 7.0, 0.0, 0.0, sit_u)

        frames.append(FrameSim(
            fi=fi, t=t, sim_t=sim_t, time_scale=time_scale,
            cam_x=cam_x + breath_x + sh_x, cam_y=cam_y + breath_y + sh_y, cam_zoom=cam_zoom,
            speed_amt=speed_amt, marrow=m,
            cape_strands=[list(s) for s in strands_curr],
            swallow_pos=sw_pos, swallow_angle=sw_ang,
            swallow_trail=list(swallow_trail),
            ember_trail=list(ember_trail),
            wolf_pos=wolf_pos,
        ))
    return frames


# ---------------------------------------------------------------------------
# Cinema-Grade 48 kHz Stereo Audio ("Silence Before the Drop" Edition!)
# ---------------------------------------------------------------------------
def synthesize_audio(wav_path: Path) -> None:
    rng = np.random.default_rng(202612132)
    n = int(round(DURATION * SR))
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
        gl = gain * (max(0.0, 0.5 * (1.0 - pan)) ** 0.5) * 1.414
        gr = gain * (max(0.0, 0.5 * (1.0 + pan)) ** 0.5) * 1.414
        chunk = sig[s0 : s0 + length]
        left[d0 : d0 + length] += chunk * gl
        right[d0 : d0 + length] += chunk * gr

    # Vacuum duck envelope: dips smoothly to 12% right before launch (t=12.68..13.10) so the drop hits HARD!
    vacuum = 1.0 - 0.88 * np.exp(-((t - 12.90) ** 2) / 0.025)

    # 1. Mountain summit wind + exhilarating leap rush
    noise = rng.standard_normal(n)
    wind = np.convolve(noise, np.ones(44) / 44.0, mode="same")
    leap_wind = (1.0 + 2.8 * np.exp(-((t - 15.0) ** 2) / 6.2)) * vacuum
    left += wind * 0.052 * leap_wind
    right += np.roll(wind, 820) * 0.052 * leap_wind

    # 2. Accelerating Heartbeat (t=1.0..11.2) + ONE crystal-clear dramatic heartbeat inside the 0.40s vacuum drop (t=12.82)!
    hb_times = []
    hb_t = 1.0
    while hb_t < 11.2:
        hb_times.append((hb_t, clamp((hb_t - 1.0) / 10.2, 0.0, 1.0)))
        hb_t += lerp(1.06, 0.50, clamp((hb_t - 1.0) / 10.2, 0.0, 1.0))
    hb_times.append((12.78, 1.35))  # Iconic crystal heartbeat inside silence before takeoff!
    for ht0, prog in hb_times:
        for sub_o, f0, g0 in [(0.0, 70.0, 0.22), (0.19, 54.0, 0.14)]:
            hlen = int(0.19 * SR)
            ht = np.arange(hlen) / SR
            hf = f0 * np.exp(-ht * 10.0) + 27.0
            hph = 2 * np.pi * np.cumsum(hf) / SR
            add_seg(ht0 + sub_o, np.sin(hph) * np.exp(-ht * 15.5), pan=0.0, gain=g0 * (0.72 + 0.42 * prog))

    # 3. Swallow swoop (t=8.5), Launch Whoosh + Sub-Drop Boom (t=13.15), One-Knee Slide Landing (t=18.30)!
    for wt, dur, pan0, g0 in [(8.45, 0.55, 0.18, 0.22), (13.12, 0.85, 0.0, 0.36), (18.25, 0.55, 0.1, 0.22)]:
        wlen = int(dur * SR)
        wdt = np.arange(wlen) / SR
        wenv = np.sin(np.pi * wdt / dur) ** 1.15
        wsig = np.convolve(rng.standard_normal(wlen), np.ones(12) / 12.0, mode="same") * wenv
        add_seg(wt, wsig, pan=pan0, gain=g0)

    for bt, g0 in [(13.15, 0.44), (18.30, 0.32)]:
        blen = int(1.05 * SR)
        bdt = np.arange(blen) / SR
        bf = 136.0 * np.exp(-bdt * 7.8) + 32.0
        bph = 2 * np.pi * np.cumsum(bf) / SR
        add_seg(bt, np.sin(bph) * np.exp(-bdt * 3.6), pan=0.0, gain=g0)

    # 4. Heroic Taiko Drums during Soaring Leap (t=13.15 .. 18.20)
    bt = 13.15
    bi = 0
    while bt <= 18.15:
        dlen = int(0.30 * SR)
        ddt = np.arange(dlen) / SR
        accent = (bi % 4 == 0)
        f0 = 104.0 if accent else 138.0
        fenv = f0 * np.exp(-ddt * 13.0) + (42.0 if accent else 60.0)
        ph = 2 * np.pi * np.cumsum(fenv) / SR
        drum = np.sin(ph) * np.exp(-ddt * (8.5 if accent else 14.5)) + rng.standard_normal(dlen) * np.exp(-ddt * 48.0) * 0.22
        add_seg(bt, drum, pan=(-0.22 if bi % 2 == 0 else 0.22), gain=(0.26 if accent else 0.13))
        bt += 0.33
        bi += 1

    # 5. Emotional Musical Arc: Pensive E-minor -> Silence Drop -> Soaring G-Major Anthem + Shimmer Octaves!
    notes = [
        # Act 1: Gentle reminder
        (0.8, 329.63, 2.2, 0.13), (1.8, 392.00, 2.0, 0.13), (2.8, 493.88, 2.4, 0.14),
        (4.1, 440.00, 2.2, 0.13), (5.2, 392.00, 2.0, 0.12),
        # Act 2: Excitement + fear building
        (6.2, 329.63, 1.5, 0.14), (7.0, 392.00, 1.5, 0.14), (7.8, 493.88, 1.6, 0.15),
        (8.6, 587.33, 1.8, 0.16), (9.4, 659.25, 1.6, 0.16), (10.2, 739.99, 1.6, 0.17),
        (11.0, 783.99, 1.5, 0.18), (11.7, 880.00, 1.1, 0.16),
        # (12.68..13.12 = SILENCE DROP!)
        # Act 3: FULL SPEED AHEAD! Lush cascading G-major soaring anthem!
        (13.15, 783.99, 2.4, 0.22), (13.15, 392.00, 2.8, 0.18), (13.15, 1567.98, 1.9, 0.11),
        (13.85, 880.00, 1.7, 0.19), (14.45, 987.77, 1.9, 0.21), (15.10, 1174.66, 2.4, 0.22),
        (15.10, 587.33, 2.6, 0.16), (15.85, 1318.51, 1.8, 0.18), (16.50, 1174.66, 1.8, 0.19),
        (17.15, 987.77, 1.8, 0.19), (17.75, 1174.66, 1.8, 0.20),
        # Act 4: Triumphant summit resolve bloom!
        (18.30, 783.99, 4.4, 0.22), (18.30, 392.00, 4.8, 0.19), (18.75, 987.77, 4.0, 0.18),
        (19.25, 1174.66, 4.2, 0.19), (20.10, 1567.98, 4.0, 0.15), (21.20, 1174.66, 3.4, 0.13),
    ]
    for nt, freq, dur, gn in notes:
        mlen = int(dur * SR)
        mt = np.arange(mlen) / SR
        env = np.minimum(mt / 0.010, 1.0) * np.exp(-mt * (1.7 if nt >= 13.1 else 2.2))
        sig = (
            0.56 * np.sin(2 * np.pi * freq * mt)
            + 0.27 * np.sin(2 * np.pi * freq * 2.0 * mt) * np.exp(-mt * 3.4)
            + 0.13 * np.sin(2 * np.pi * freq * 3.0 * mt) * np.exp(-mt * 6.8)
        ) * env
        add_seg(nt, sig, pan=0.26 * math.sin(nt * 1.15), gain=gn)

    # Lush warm soaring string pad blooming right on the takeoff drop (t=13.15..24.5)
    pad_env = np.clip((t - 13.12) / 0.45, 0.0, 1.0) * np.clip((DURATION - t) / 1.6, 0.0, 1.0)
    pad = (
        0.052 * np.sin(2 * np.pi * 196.00 * t)
        + 0.038 * np.sin(2 * np.pi * 293.66 * t)
        + 0.030 * np.sin(2 * np.pi * 392.00 * t)
        + 0.022 * np.sin(2 * np.pi * 493.88 * t)
    ) * pad_env
    left += pad
    right += pad

    # Joyful distant wolf howl at the summit (t=20.6s)
    hlen = int(1.55 * SR)
    hdt = np.arange(hlen) / SR
    hf = 355.0 + 185.0 * np.sin(np.pi * np.clip(hdt / 1.15, 0, 1)) - 52.0 * hdt
    hph = 2 * np.pi * np.cumsum(hf) / SR
    henv = np.minimum(hdt / 0.18, 1.0) * np.exp(-np.maximum(0.0, hdt - 0.55) * 2.6)
    add_seg(20.6, (np.sin(hph) * 0.65 + 0.22 * np.sin(2 * hph)) * henv, pan=-0.28, gain=0.13)

    fade = np.clip(t / 0.65, 0.0, 1.0) * np.clip((DURATION - t) / 1.2, 0.0, 1.0)
    left = np.tanh(left * fade * 1.15) * 0.88
    right = np.tanh(right * fade * 1.15) * 0.88

    stereo = np.stack([left, right], axis=1)
    pcm = np.clip(stereo * 32767.0, -32767, 32767).astype(np.int16)
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


# ---------------------------------------------------------------------------
# Director's Cut v2 Cinema Renderer (5-Layer Parallax + Tapered Brush Art!)
# ---------------------------------------------------------------------------
class DirectorsCutRenderer:
    def __init__(self):
        self.cliff_y = 428.0
        self.rng = np.random.default_rng(121320262)

        self.font_pill = ImageFont.truetype(FONT_SANS_BOLD, 30)
        self.font_title = ImageFont.truetype(FONT_SERIF_BOLD, 44)
        self.font_caption = ImageFont.truetype(FONT_SERIF_BOLD, 48)
        self.font_hero_cap = ImageFont.truetype(FONT_SERIF_BOLD, 56)

        y_arr = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
        sky_w = np.clip(1.0 - y_arr / 0.68, 0.0, 1.0) ** 1.5
        sky_rgb = np.zeros((H, W, 3), dtype=np.uint8)
        for c in range(3):
            sky_rgb[:, :, c] = np.clip(SKY_TOP[c] * sky_w, 0, 255).astype(np.uint8)
        self.sky_base = Image.fromarray(sky_rgb, mode="RGB").convert("RGBA")

        self.stars = [
            (
                float(self.rng.uniform(0, 820)),
                float(self.rng.uniform(16, 300)),
                float(self.rng.uniform(0.65, 1.85)),
                float(self.rng.uniform(0, 6.28)),
                float(self.rng.uniform(1.0, 2.8)),
            )
            for _ in range(125)
        ]

        # Foreground bokeh wind-embers (1.55x parallax rushing past camera during leap!)
        self.bokeh = [
            (
                float(self.rng.uniform(0, 900)),
                float(self.rng.uniform(250, WORLD_H - 30)),
                float(self.rng.uniform(3.2, 8.5)),
                float(self.rng.uniform(0, 6.28)),
                bool(i % 3 != 0),
            )
            for i in range(22)
        ]

        # Tapered diagonal sumi-e speed-strokes (strictly below moon & typography!)
        self.speed_lines = [
            (
                float(self.rng.uniform(-40, WORLD_W + 40)),
                float(self.rng.uniform(258, WORLD_H - 42)),
                float(self.rng.uniform(46.0, 128.0)),
                float(self.rng.uniform(1.2, 3.0)),
                float(self.rng.uniform(0.0, 1.0)),
            )
            for _ in range(26)
        ]

        self.sparks = [
            (
                float(self.rng.uniform(-1.3, 0.7)),
                float(self.rng.uniform(-1.4, 0.05)),
                float(self.rng.uniform(30.0, 92.0)),
                float(self.rng.uniform(0.9, 2.4)),
            )
            for _ in range(34)
        ]

        self._gd = None
        self._cam_x = 0.0
        self._cam_y = 0.0
        self._zoom = 1.0

    def _px(self, wx: float) -> float:
        # World -> zoomed cinema screen X centered around (WORLD_W/2, cliff_y - 45)
        sx = (wx - self._cam_x - WORLD_W * 0.5) * self._zoom + WORLD_W * 0.5
        return sx * SCALE

    def _py(self, wy: float) -> float:
        pivot_y = self.cliff_y - 45.0
        sy = (wy - self._cam_y - pivot_y) * self._zoom + pivot_y
        return sy * SCALE

    def _ps(self, s: float) -> float:
        return s * SCALE * self._zoom

    def _glow_oval(self, wx: float, wy: float, rx: float, ry: float, rgb: Tuple[int, int, int], alpha: float):
        if self._gd is None or alpha <= 1.0 or rx <= 0.1 or ry <= 0.1:
            return
        g = 0.25
        cx, cy = self._px(wx) * g, self._py(wy) * g
        rrx, rry = self._ps(rx) * g, self._ps(ry) * g
        self._gd.ellipse((cx - rrx, cy - rry, cx + rrx, cy + rry), fill=rgba(rgb, alpha))

    def _glow_line(self, p0, p1, rgb: Tuple[int, int, int], alpha: float, width: float):
        if self._gd is None or alpha <= 1.0:
            return
        g = 0.25
        self._gd.line(
            [(self._px(p0[0]) * g, self._py(p0[1]) * g), (self._px(p1[0]) * g, self._py(p1[1]) * g)],
            fill=rgba(rgb, alpha),
            width=max(1, int(round(self._ps(width) * g))),
        )

    def render_frame(self, st: FrameSim) -> Image.Image:
        self._cam_x, self._cam_y, self._zoom = st.cam_x, st.cam_y, st.cam_zoom
        t, sim_t = st.t, st.sim_t

        base = self.sky_base.copy()
        glow = Image.new("RGBA", (W // 4, H // 4), (0, 0, 0, 0))
        self._gd = ImageDraw.Draw(glow, "RGBA")
        overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay, "RGBA")

        # Layer 0: Starfield, Undulating Silk Aurora Borealis & Giant Crescent Moon
        self._draw_sky_and_aurora(d, t, sim_t)

        # Layer 1 & 2: Far Mountain Cathedral Peaks, Ancient Broken Bridge Pillars & Chasm Mist
        self._draw_mountains_bridge_and_cliffs(d, t, sim_t)

        # Kinetic Tapered Sumi-e Wind Speed-Strokes during Sprint & Leap
        if st.speed_amt > 0.02:
            self._draw_speed_strokes(d, sim_t, st.speed_amt)

        # Luminous Ink-Brush Swallow + 28-Point Flowing Calligraphic Velocity Wake!
        if st.swallow_pos is not None:
            self._draw_swallow_and_wake(d, sim_t, st.swallow_pos, st.swallow_angle, st.swallow_trail)

        # Silver Woodland Wolf Companion (Encouraging Bow + Fearless First Leap!)
        self._draw_wolf(d, t, sim_t, st.wolf_pos)

        # MARROW — Continuous Blended Skeleton + Real 10-Node Verlet Silk Cape + Heartbeat Rings!
        self._draw_marrow(d, st)

        # Launch Slow-Mo Spark Burst, One-Knee Slide Sparks & Exhaled Glowing Breath
        self._draw_sparks_and_breath(d, st)

        # Layer 4: Foreground Bokeh Wind-Embers rushing past lens for 3D depth!
        if st.speed_amt > 0.05:
            self._draw_foreground_bokeh(d, t, st.speed_amt)

        # Editorial Hand-Annotated Typography (animated underline on "excites", circle on "scares", sweep on "go full speed ahead.")
        self._draw_editorial_typography(d, t)

        glow_soft = glow.filter(ImageFilter.GaussianBlur(radius=9.5)).resize((W, H), Image.Resampling.BILINEAR)
        out = Image.alpha_composite(Image.alpha_composite(base, glow_soft), overlay).convert("RGB")

        fade = clamp(min(t / 0.65, (DURATION - t) / 1.15), 0.0, 1.0)
        if fade < 0.995:
            out = Image.eval(out, lambda v: int(v * fade))
        return out

    # -----------------------------------------------------------------------
    # Layer 0: Starfield, Undulating Silk Aurora Curtains & Crescent Moon
    # -----------------------------------------------------------------------
    def _draw_sky_and_aurora(self, d: ImageDraw.ImageDraw, t: float, sim_t: float):
        # Soft undulating Aurora Borealis curtains in upper sky!
        g = 0.25
        for ci in range(11):
            ax = 35.0 + ci * 28.0 + math.sin(sim_t * 0.45 + ci * 0.65) * 14.0
            ay = 140.0 + math.cos(sim_t * 0.38 + ci * 0.5) * 18.0
            col = AURORA_TEAL if ci % 2 == 0 else AURORA_VIOLET
            a = 28.0 + 18.0 * math.sin(sim_t * 0.7 + ci * 0.9)
            self._gd.ellipse(((ax - 24) * SCALE * g, (ay - 52) * SCALE * g, (ax + 24) * SCALE * g, (ay + 52) * SCALE * g), fill=rgba(col, a))

        # Parallax stars (0.22x camera)
        for sx, sy, sz, ph, sp in self.stars:
            vx = sx - self._cam_x * 0.22
            if -10 <= vx <= WORLD_W + 10:
                tw = 0.45 + 0.55 * math.sin(t * sp + ph)
                r = ps(sz * 0.60)
                d.ellipse((vx * SCALE - r, (sy - self._cam_y * 0.15) * SCALE - r, vx * SCALE + r, (sy - self._cam_y * 0.15) * SCALE + r), fill=rgba(MOON_COL, 55 + 190 * tw))

        # Hopeful Dawn Valley Glow rising across the far horizon as Marrow leaps!
        dawn_u = smootherstep(clamp((t - 13.0) / 7.0, 0.0, 1.0))
        self._glow_oval(self._cam_x + 225.0, self.cliff_y + 22.0, 195.0, 82.0, MIST_BLUE, 52 + 22 * dawn_u)
        if dawn_u > 0.02:
            self._glow_oval(self._cam_x + 245.0, self.cliff_y - 26.0, 155.0, 68.0, GOLD_BRIGHT, 62 * dawn_u)

        # Giant Crescent Moon (screen-anchored subtle parallax so it stays majestic!)
        mx_u = 258.0 - self._cam_x * 0.06
        my_u = 94.0 - self._cam_y * 0.08
        self._gd.ellipse(((mx_u - 44) * SCALE * g, (my_u - 44) * SCALE * g, (mx_u + 44) * SCALE * g, (my_u + 44) * SCALE * g), fill=rgba(MOON_COL, 72))
        self._gd.ellipse(((mx_u - 22) * SCALE * g, (my_u - 22) * SCALE * g, (mx_u + 22) * SCALE * g, (my_u + 22) * SCALE * g), fill=rgba(MOON_COL, 112))
        mx, my, mr = mx_u * SCALE, my_u * SCALE, ps(15.5)
        pts = [(mx + math.cos(math.radians(52.0 + 256.0 * i / 24.0)) * mr, my + math.sin(math.radians(52.0 + 256.0 * i / 24.0)) * mr) for i in range(25)]
        pts.extend(quad_pts(pts[-1], (mx - mr * 0.42, my), pts[0], 16)[1:-1])
        d.polygon(pts, fill=rgba(MOON_COL, 248))

    # -----------------------------------------------------------------------
    # Layers 1-3: Mountain Peaks, Ancient Broken Bridge Pillars, Flora & Cliffs
    # -----------------------------------------------------------------------
    def _draw_mountains_bridge_and_cliffs(self, d: ImageDraw.ImageDraw, t: float, sim_t: float):
        cy = self.cliff_y

        # Layer 1: Distant snow-rimmed mountain cathedral peaks (0.45x parallax)
        p_off = self._cam_x * 0.55
        peaks = [(-60, cy + 16), (62, cy - 92), (175, cy - 30), (305, cy - 126), (425, cy - 44), (555, cy - 112), (710, cy - 18)]
        d.line([(self._px(x + p_off), self._py(y)) for x, y in peaks], fill=(64, 88, 124, 138), width=max(1, int(ps(1.35))))

        # Layer 2: Ancient Broken Stone Bridge Pillars in the Chasm (tells the story: old road ended!)
        for px0, py0, w0 in [(232.0, cy + 28.0, 14.0), (322.0, cy + 46.0, 16.0), (402.0, cy + 22.0, 14.0)]:
            pil = [
                (self._px(px0 - w0 * 0.55), self._py(WORLD_H + 60)),
                (self._px(px0 - w0 * 0.50), self._py(py0 + 4)),
                (self._px(px0 - w0 * 0.15), self._py(py0 - 5)),
                (self._px(px0 + w0 * 0.45), self._py(py0 + 2)),
                (self._px(px0 + w0 * 0.55), self._py(WORLD_H + 60)),
            ]
            d.polygon(pil, fill=(7, 10, 17, 232))
            d.line(pil[1:4], fill=(82, 104, 138, 165), width=max(1, int(self._ps(1.3))))

        # Swirling cold indigo abyss mist curling up around the broken pillars!
        for mi in range(5):
            mx = 212.0 + mi * 58.0 + math.sin(sim_t * 0.75 + mi * 1.4) * 18.0
            my = cy + 62.0 + (mi % 2) * 20.0
            self._glow_oval(mx, my, 66.0, 20.0, MIST_BLUE, 58)

        # Layer 3A: LEFT LAUNCH CLIFF + Broken Bridge Stub + Leaning Wooden Signpost + Swaying Grass!
        left_cliff = [
            (self._px(-60), self._py(WORLD_H + 80)),
            (self._px(-60), self._py(cy + 4)),
            (self._px(148), self._py(cy - 2)),
            (self._px(178), self._py(cy + 2)),
            (self._px(166), self._py(cy + 46)),
            (self._px(148), self._py(cy + 115)),
            (self._px(136), self._py(WORLD_H + 80)),
        ]
        d.polygon(left_cliff, fill=(5, 8, 13, 248))
        d.line(left_cliff[1:6], fill=rgba(CLIFF_EDGE, 232), width=max(1, int(self._ps(1.75))))
        # Broken stone bridge railing stub jutting slightly past cliff rim
        d.line([(self._px(164), self._py(cy + 1)), (self._px(184), self._py(cy + 4))], fill=(116, 138, 170, 205), width=max(1, int(self._ps(2.2))))
        # Leaning weathered wooden trail signpost at x=72
        d.line([(self._px(72), self._py(cy + 2)), (self._px(76), self._py(cy - 34))], fill=(134, 114, 96, 210), width=max(1, int(self._ps(1.8))))
        d.polygon([(self._px(66), self._py(cy - 30)), (self._px(88), self._py(cy - 28)), (self._px(93), self._py(cy - 24)), (self._px(87), self._py(cy - 21)), (self._px(66), self._py(cy - 23))], fill=(16, 14, 16, 236), outline=(176, 152, 126, 215))

        # Wind-bent cliff grass blades & glowing mountain wildflowers!
        gust = 4.5 + math.sin(sim_t * 3.2) * 2.5
        for gx, gh, has_fl in [(46, 11, False), (54, 14, True), (94, 12, False), (102, 10, True), (154, 11, False), (168, 9, True)]:
            pts_g = quad_pts((self._px(gx), self._py(cy + 1)), (self._px(gx + gust * 0.5), self._py(cy - gh * 0.5)), (self._px(gx + gust), self._py(cy - gh)), 6)
            d.line(pts_g, fill=(76, 122, 128, 185), width=max(1, int(self._ps(1.0))))
            if has_fl:
                fx, fy = gx + gust, cy - gh
                self._glow_oval(fx, fy, 4.2, 4.2, GOLD_BRIGHT, 115)
                r = self._ps(1.1)
                d.ellipse((self._px(fx) - r, self._py(fy) - r, self._px(fx) + r, self._py(fy) + r), fill=rgba(GOLD_BRIGHT, 240))

        # Crumbling pebbles tumbling off rim during Act 2 fear beat (t=7.0..9.6)!
        if 7.0 <= t <= 9.8:
            for pi in range(4):
                pt = t - (7.0 + pi * 0.45)
                if 0.0 <= pt <= 1.8:
                    px_p = 178.0 + pt * (12.0 + pi * 3.0)
                    py_p = cy + 3.0 + pt * pt * 66.0
                    fa = clamp(1.0 - pt / 1.8, 0.0, 1.0)
                    r = self._ps(1.3)
                    d.ellipse((self._px(px_p) - r, self._py(py_p) - r, self._px(px_p) + r, self._py(py_p) + r), fill=rgba(CLIFF_EDGE, 215 * fa))

        # Layer 3B: FAR GOLDEN SUMMIT CLIFF (x = 456..820) + Twinkling Distant Valley Campfires!
        sy = cy - 12.0
        self._glow_oval(526.0, sy + 2.0, 96.0, 24.0, GOLD_BRIGHT, 64)
        right_cliff = [
            (self._px(492), self._py(WORLD_H + 80)),
            (self._px(472), self._py(sy + 86)),
            (self._px(456), self._py(sy + 4)),
            (self._px(498), self._py(sy - 2)),
            (self._px(820), self._py(sy + 14)),
            (self._px(820), self._py(WORLD_H + 80)),
        ]
        d.polygon(right_cliff, fill=(7, 10, 16, 248))
        d.line(right_cliff[1:5], fill=rgba(GOLD_BRIGHT, 224), width=max(1, int(self._ps(1.9))))
        # Swaying summit golden wildflowers welcoming Marrow!
        for gx, gh in [(504, 12), (552, 13), (586, 11), (620, 14)]:
            pts_g = quad_pts((self._px(gx), self._py(sy + 1)), (self._px(gx + gust * 0.4), self._py(sy - gh * 0.5)), (self._px(gx + gust * 0.8), self._py(sy - gh)), 6)
            d.line(pts_g, fill=(142, 164, 140, 185), width=max(1, int(self._ps(1.0))))
            self._glow_oval(gx + gust * 0.8, sy - gh, 4.5, 4.5, GOLD_BRIGHT, 125)

    # -----------------------------------------------------------------------
    # Tapered Sumi-e Kinetic Wind Speed-Strokes
    # -----------------------------------------------------------------------
    def _draw_speed_strokes(self, d: ImageDraw.ImageDraw, sim_t: float, amt: float):
        for x0, y0, ln, w_u, ph in self.speed_lines:
            u = (sim_t * 3.1 + ph) % 1.0
            sx = WORLD_W + 55.0 - u * (WORLD_W + 155.0)
            sy = y0 - (sx - x0) * 0.24
            ex = sx - ln * (0.65 + 0.55 * amt)
            ey = sy + ln * 0.24
            pts_px = [
                (sx * SCALE, sy * SCALE),
                (((sx + ex) * 0.5) * SCALE, ((sy + ey) * 0.5) * SCALE),
                (ex * SCALE, ey * SCALE),
            ]
            widths = [0.5, ps(w_u * amt * 1.15), 0.3]
            col = GOLD_BRIGHT if int(ph * 10) % 3 == 0 else SWALLOW_CYAN
            draw_brush_ribbon(d, pts_px, widths, rgba((255, 252, 244), 170 * amt))
            g = 0.25
            self._gd.line([(sx * SCALE * g, sy * SCALE * g), (ex * SCALE * g, ey * SCALE * g)], fill=rgba(col, 85 * amt), width=max(1, int(ps(w_u * 2.0) * g)))

    # -----------------------------------------------------------------------
    # Luminous Calligraphic Ink-Brush Swallow + 28-Point Flowing Velocity Wake!
    # -----------------------------------------------------------------------
    def _draw_swallow_and_wake(self, d: ImageDraw.ImageDraw, sim_t: float, pos: Tuple[float, float], ang: float, trail: List[Tuple[float, float]]):
        sx, sy = pos
        # 28-point silky tapered wake ribbon remembering true flight curvature!
        if len(trail) >= 3:
            pts_px = [(self._px(x), self._py(y)) for x, y in trail]
            n = len(pts_px)
            widths = [self._ps(3.8 * ((1.0 - i / (n - 1)) ** 1.25)) for i in range(n)]
            for i in range(0, n - 1, 2):
                fa = (1.0 - i / n) * 0.85
                self._glow_line(trail[i], trail[i + 1], SWALLOW_CYAN if i % 4 else GOLD_BRIGHT, 145 * fa, 4.5 * fa + 1.0)
            draw_brush_ribbon(d, pts_px, widths, rgba((226, 248, 255), 165), rgba((255, 255, 255), 210))

        flap = math.sin(sim_t * 11.0)
        self._glow_oval(sx, sy, 28.0, 22.0, SWALLOW_CYAN, 118)
        self._glow_oval(sx, sy, 13.0, 11.0, GOLD_BRIGHT, 132)

        # Sweeping tapered brush wings (true sumi-e crescent silhouette from user's screenshot!)
        uw_pts = quad_pts((self._px(sx + 3), self._py(sy - 2)), (self._px(sx - 10), self._py(sy - 21 + flap * 10)), (self._px(sx - 28), self._py(sy - 29 + flap * 17)), 10)
        draw_brush_ribbon(d, uw_pts, [self._ps(lerp(5.2, 0.5, (i / 10.0) ** 0.85)) for i in range(11)], (232, 248, 255, 248), (255, 255, 255, 255))

        lw_pts = quad_pts((self._px(sx + 1), self._py(sy + 2)), (self._px(sx - 7), self._py(sy + 15 - flap * 8)), (self._px(sx - 20), self._py(sy + 22 - flap * 13)), 10)
        draw_brush_ribbon(d, lw_pts, [self._ps(lerp(4.4, 0.4, (i / 10.0) ** 0.85)) for i in range(11)], rgba(SWALLOW_CYAN, 242), (255, 255, 255, 245))

        # Streamlined head + forked brush tail!
        body_pts = [(self._px(sx + 12), self._py(sy - 2)), (self._px(sx + 1), self._py(sy - 3)), (self._px(sx - 12), self._py(sy + 2))]
        draw_brush_ribbon(d, body_pts, [self._ps(1.6), self._ps(5.8), self._ps(2.4)], (12, 20, 32, 248), (255, 252, 244, 255))
        t1 = quad_pts((self._px(sx - 9), self._py(sy + 2)), (self._px(sx - 22), self._py(sy + 4)), (self._px(sx - 34), self._py(sy + 1)), 8)
        t2 = quad_pts((self._px(sx - 9), self._py(sy + 3)), (self._px(sx - 20), self._py(sy + 10)), (self._px(sx - 30), self._py(sy + 12)), 8)
        draw_brush_ribbon(d, t1, [self._ps(lerp(2.4, 0.3, i / 8.0)) for i in range(9)], (240, 252, 255, 245))
        draw_brush_ribbon(d, t2, [self._ps(lerp(2.0, 0.3, i / 8.0)) for i in range(9)], rgba(SWALLOW_CYAN, 235))

    # -----------------------------------------------------------------------
    # Silver Woodland Wolf Companion (Play-Bow Encouragement + Outstretched Leap!)
    # -----------------------------------------------------------------------
    def _draw_wolf(self, d: ImageDraw.ImageDraw, t: float, sim_t: float, wp_t):
        wx, wy, f, wa, wp, bow, leap_u, sit = wp_t
        if wx < -30.0:
            return
        fur = (206, 226, 246, 246)
        far = (118, 142, 170, 220)
        happy = (t >= 10.0)

        sh_x, sh_y = wx + f * 7.0, wy - 13.5 - sit * 2.5 + bow * 5.0
        hp_x, hp_y = wx - f * 8.5, wy - 12.0 + sit * 7.0 - bow * 2.0

        for ax, ay, ph_o, is_f, is_near in [
            (hp_x - f * 1.0, hp_y + 2.0, math.pi, False, False),
            (sh_x - f * 1.0, sh_y + 2.2, 0.0, True, False),
            (hp_x + f * 1.0, hp_y + 2.0, 0.0, False, True),
            (sh_x + f * 1.0, sh_y + 2.2, math.pi, True, True),
        ]:
            if leap_u > 0.5:
                px_ft = ax + f * (12.0 if is_f else -13.0) + (1.8 if is_near else -1.5)
                py_ft = ay + (4.2 if is_f else 6.2)
                kx, ky = (ax + px_ft) * 0.5 + f * (1.5 if is_f else -1.5), (ay + py_ft) * 0.5 + 1.5
            else:
                sw = math.sin(wp + ph_o) * wa
                lift = max(0.0, -math.cos(wp + ph_o)) * wa * 4.5
                px_ft = ax + f * (sw * 7.5 + (6.0 * bow if is_f else 0.0) + (3.0 if (sit > 0.3 and not is_f) else 0.0))
                py_ft = wy - lift
                kx = (ax + px_ft) * 0.5 + f * (2.0 if not is_f else -1.4)
                ky = (ay + py_ft) * 0.5
            d.line([(self._px(ax), self._py(ay)), (self._px(kx), self._py(ky)), (self._px(px_ft), self._py(py_ft))], fill=fur if is_near else far, width=max(1, int(self._ps(1.45))))

        # Tapered fluffy brush wolf tail!
        wag = math.sin(sim_t * (8.5 if happy else 3.4)) * (4.5 if happy else 2.2)
        t_pts = quad_pts((self._px(hp_x - f * 3.0), self._py(hp_y)), (self._px(hp_x - f * 12.0), self._py(hp_y - 3.5 + wag * 0.5)), (self._px(hp_x - f * 18.5), self._py(hp_y - 9.0 + wag)), 8)
        draw_brush_ribbon(d, t_pts, [self._ps(lerp(3.2, 0.8, i / 8.0)) for i in range(9)], fur)

        bt = quad_pts((self._px(sh_x + f * 4.5), self._py(sh_y - 3.2)), (self._px(wx), self._py(lerp(sh_y, hp_y, 0.5) - 5.0)), (self._px(hp_x - f * 3.8), self._py(hp_y - 2.0)), 10)
        bb = quad_pts((self._px(hp_x - f * 3.0), self._py(hp_y + 4.0)), (self._px(wx + f * 1.5), self._py(lerp(sh_y, hp_y, 0.5) + 4.4)), (self._px(sh_x + f * 3.8), self._py(sh_y + 5.0)), 10)
        d.polygon(bt + bb, fill=(6, 9, 14, 246))
        d.line(bt + bb + [bt[0]], fill=fur, width=max(1, int(self._ps(1.45))))

        hx, hy = sh_x + f * 7.5, sh_y - 6.2
        hd = [(self._px(hx - f * 4.0), self._py(hy + 3.8)), (self._px(hx - f * 4.4), self._py(hy - 3.8)), (self._px(hx + f * 2.0), self._py(hy - 4.2)), (self._px(hx + f * 8.5), self._py(hy - 0.4)), (self._px(hx + f * 4.8), self._py(hy + 3.4))]
        d.polygon(hd, fill=(6, 9, 14, 248))
        d.line(hd + [hd[0]], fill=fur, width=max(1, int(self._ps(1.4))))
        d.polygon([(self._px(hx - f * 2.4), self._py(hy - 3.8)), (self._px(hx - f * 4.0), self._py(hy - 9.4)), (self._px(hx + f * 0.6), self._py(hy - 4.2))], fill=(6, 9, 14, 245), outline=fur)
        if happy:
            eye_p = quad_pts((self._px(hx + f * 0.8), self._py(hy - 0.8)), (self._px(hx + f * 2.4), self._py(hy - 2.3)), (self._px(hx + f * 4.0), self._py(hy - 0.8)), 8)
            d.line(eye_p, fill=rgba(GOLD_BRIGHT, 255), width=max(1, int(self._ps(1.4))))
        else:
            d.ellipse((self._px(hx + f * 2.2 - 1.3), self._py(hy - 2.3), self._px(hx + f * 2.2 + 1.3), self._py(hy)), fill=rgba(GOLD_BRIGHT, 255))

    # -----------------------------------------------------------------------
    # MARROW — Continuous Kinematic Skeleton + Real Verlet Silk Cape + Heartbeat Rings!
    # -----------------------------------------------------------------------
    def _draw_marrow(self, d: ImageDraw.ImageDraw, st: FrameSim):
        m = st.marrow
        edge_col = (206, 224, 244, 248)
        dim_edge = (120, 142, 168, 222)
        trim_col = (238, 202, 140, 244)
        eye_col = (255, 228, 136, 255)

        hip_x, hip_y = m.wx, m.wy - 23.0 + m.crouch
        sh_x, sh_y = hip_x + 2.5 + m.lean, hip_y - 20.0 + m.crouch * 0.25

        # 0. Blazing Golden Flight Wake Ribbon behind Marrow during Sprint & Leap!
        if len(st.ember_trail) >= 3:
            pts_e = [(self._px(x), self._py(y)) for x, y in st.ember_trail]
            n = len(pts_e)
            ws = [self._ps(8.5 * ((1.0 - i / (n - 1)) ** 1.35)) for i in range(n)]
            for i in range(0, n - 1, 2):
                fa = (1.0 - i / n) * 0.8
                self._glow_line(st.ember_trail[i], st.ember_trail[i + 1], EMBER_OUTER if i > 8 else GOLD_BRIGHT, 140 * fa, 11.0 * fa + 2.0)
            draw_brush_ribbon(d, pts_e, ws, rgba(GOLD_BRIGHT, 115))

        # 1. Real 10-Node Verlet Cloth Silk Cape (3 tapered calligraphic brush ribbons!)
        cape_cols = [
            (rgba(SCARF_HI, 238), rgba((255, 232, 200), 220), 4.2),
            (rgba(SCARF_RED, 232), None, 3.6),
            (rgba(GOLD_BRIGHT, 210), None, 2.8),
        ]
        for si, strand in enumerate(st.cape_strands):
            c_fill, c_edge, w_max = cape_cols[si]
            pts_px = [(self._px(x), self._py(y)) for x, y in strand]
            n = len(pts_px)
            ws = [self._ps(w_max * (0.45 + 0.55 * math.sin((i / (n - 1)) * math.pi * 0.85)) * (1.0 - 0.55 * (i / (n - 1)))) for i in range(n)]
            for i in range(0, n - 1, 3):
                self._glow_line(strand[i], strand[i + 1], SCARF_RED if si < 2 else GOLD_BRIGHT, 65, 5.0)
            draw_brush_ribbon(d, pts_px, ws, c_fill, c_edge)

        # Forward-kinematics limb helper
        def fk(p0, deg, length):
            r = math.radians(deg)
            return (p0[0] + math.sin(r) * length, p0[1] + math.cos(r) * length)

        # 2. Articulated Armored Legs (smoothly blended across stand -> crouch -> sprint -> leap -> one-knee!)
        for side, th, sh, col in [(-1, m.l_thigh, m.l_shin, dim_edge), (1, m.r_thigh, m.r_shin, edge_col)]:
            h0 = (hip_x + side * 1.6, hip_y)
            kn = fk(h0, th, 11.8)
            ft = fk(kn, sh, 11.6)
            self._draw_limb(d, h0, kn, 2.5, 2.0, col, dim_edge)
            self._draw_limb(d, kn, ft, 2.0, 2.2, col, dim_edge)
            d.rounded_rectangle((self._px(ft[0] - 3.2), self._py(ft[1] - 2.6), self._px(ft[0] + 5.2), self._py(ft[1] + 2.0)), radius=max(1, int(self._ps(1.5))), fill=(6, 8, 12, 248), outline=col, width=max(1, int(self._ps(1.35))))

        # 3. Far Arm
        l_el = fk((sh_x + 2.0, sh_y + 2.0), m.l_arm, 9.8)
        l_hn = fk(l_el, m.l_fore, 9.4)
        self._draw_limb(d, (sh_x + 2.0, sh_y + 2.0), l_el, 2.0, 1.7, dim_edge, dim_edge)
        self._draw_limb(d, l_el, l_hn, 1.7, 2.0, edge_col, dim_edge)

        # 4. Cuirass Torso + Glowing Ribs + Visible Heartbeat Ripples (Acts 1-2 Fear & Excitement!)
        torso = [
            (self._px(sh_x - 5.5), self._py(sh_y + 1.0)), (self._px(sh_x + 6.5), self._py(sh_y + 1.5)),
            (self._px(hip_x + 5.0), self._py(hip_y)), (self._px(hip_x - 4.8), self._py(hip_y)),
        ]
        d.polygon(torso, fill=(6, 8, 12, 246))
        d.line(torso + [torso[0]], fill=edge_col, width=max(1, int(self._ps(1.55))))
        hx_c, hy_c = lerp(hip_x, sh_x, 0.58) + 2.0, lerp(hip_y, sh_y, 0.58)
        self._glow_oval(hx_c, hy_c, 10.5 * m.heart_pulse, 10.5 * m.heart_pulse, GOLD_BRIGHT, 138 * min(1.35, m.heart_pulse))
        # Subtle golden heartbeat ripple ring pulsing outward during edge hesitation!
        if 1.0 <= st.t <= 11.4 and m.heart_pulse > 1.05:
            rp = clamp((m.heart_pulse - 1.05) / 0.35, 0.0, 1.0)
            rr = 7.0 + rp * 18.0
            d.ellipse((self._px(hx_c - rr), self._py(hy_c - rr), self._px(hx_c + rr), self._py(hy_c + rr)), outline=rgba(GOLD_BRIGHT, 105 * (1.0 - rp * 0.7)), width=max(1, int(self._ps(1.0))))
        for ri in range(3):
            ry = sh_y + 5.0 + ri * 3.6
            rx = lerp(sh_x, hip_x, 0.25 + ri * 0.22) + 1.8
            d.line([(self._px(rx - 3.6), self._py(ry)), (self._px(rx + 3.6), self._py(ry))], fill=(240, 232, 216, 230), width=max(1, int(self._ps(1.25))))
        d.ellipse((self._px(hx_c - 2.0), self._py(hy_c - 2.0), self._px(hx_c + 2.0), self._py(hy_c + 2.0)), fill=rgba(GOLD_BRIGHT, 255))

        # 5. Near Arm + Sculpted Fluted Pauldron
        r_el = fk((sh_x - 3.0, sh_y + 2.0), m.r_arm, 10.0)
        r_hn = fk(r_el, m.r_fore, 9.6)
        self._draw_limb(d, (sh_x - 3.0, sh_y + 2.0), r_el, 2.2, 1.85, edge_col, dim_edge)
        self._draw_limb(d, r_el, r_hn, 1.85, 2.1, edge_col, dim_edge)
        d.rounded_rectangle((self._px(sh_x - 7.5), self._py(sh_y - 2.0), self._px(sh_x + 2.5), self._py(sh_y + 5.8)), radius=max(1, int(self._ps(3.6))), fill=(6, 8, 12, 248), outline=edge_col, width=max(1, int(self._ps(1.5))))

        # 6. Dark Souls 3/4 Fluted Knight Helmet with Pitch Tilt & Expressive Eyes
        hx, hy = sh_x + 1.8, sh_y - 10.2
        rad = math.radians(m.head_pitch)
        cs, sn = math.cos(rad), math.sin(rad)

        def rt(lx, ly):
            dx, dy = lx, ly - 8.0
            return (self._px(hx + dx * cs - dy * sn), self._py(hy + 8.0 + dx * sn + dy * cs))

        helm = [rt(-5.4, 7.4), rt(-8.2, 1.0), rt(-7.0, -5.5), rt(-1.0, -9.8), rt(6.4, -5.8), rt(9.8, -0.8), rt(6.4, 6.2), rt(-0.2, 8.6)]
        d.polygon(helm, fill=(6, 8, 12, 250))
        d.line(helm + [helm[0]], fill=edge_col, width=max(1, int(self._ps(1.55))))
        d.line([helm[4], helm[5], helm[6]], fill=rgba(GOLD_BRIGHT, 232), width=max(1, int(self._ps(1.7))))
        d.line([rt(-0.8, -0.9), rt(8.6, -0.9)], fill=trim_col, width=max(1, int(self._ps(1.1))))
        for ex, erx in [(2.2, 1.85), (6.0, 1.25)]:
            self._glow_oval(hx + ex, hy - 0.8, 4.6, 4.6, GOLD_BRIGHT, 155)
            if m.happy_u > 0.5:
                d.line(quad_pts(rt(ex - erx, -0.3), rt(ex, -2.3), rt(ex + erx, -0.3), 8), fill=eye_col, width=max(1, int(self._ps(1.65))))
            elif m.fierce_u > 0.45:
                d.polygon([rt(ex - erx, -1.8), rt(ex + erx, -0.9), rt(ex + erx * 0.4, 0.7), rt(ex - erx * 0.8, 0.3)], fill=eye_col)
            else:
                d.polygon([rt(ex - erx, -1.4), rt(ex, -2.1), rt(ex + erx, -1.2), rt(ex, 0.6)], fill=eye_col)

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
        d.line([poly[0], poly[1]], fill=c_hi, width=max(1, int(self._ps(1.35))))
        d.line([poly[3], poly[2]], fill=c_lo, width=max(1, int(self._ps(1.15))))

    # -----------------------------------------------------------------------
    # Spark Bursts on Takeoff & One-Knee Slide + Glowing Breath Plume!
    # -----------------------------------------------------------------------
    def _draw_sparks_and_breath(self, d: ImageDraw.ImageDraw, st: FrameSim):
        t = st.t
        for et, ex0, ey0 in [(13.15, 174.0, self.cliff_y), (18.30, 494.0, self.cliff_y - 12.0)]:
            dt = t - et
            if 0.0 <= dt <= 1.55:
                u = dt / 1.55
                self._glow_oval(ex0, ey0 - 6.0, 36.0 * (1.0 - u * 0.35), 24.0 * (1.0 - u * 0.35), GOLD_BRIGHT, 185 * (1.0 - u))
                for dx, dy, spd, sz in self.sparks:
                    sx = ex0 + dx * spd * u
                    sy = ey0 - 4.0 + dy * spd * u + u * u * 34.0
                    fa = max(0.0, 1.0 - u) ** 0.72
                    self._glow_oval(sx, sy, 5.5 * fa, 5.5 * fa, GOLD_BRIGHT, 130 * fa)
                    r = self._ps(sz * fa)
                    d.ellipse((self._px(sx) - r, self._py(sy) - r, self._px(sx) + r, self._py(sy) + r), fill=rgba((255, 255, 255), 248 * fa))

        # Subtle glowing breath exhale mist while catching breath on one knee (t=18.8..20.2)!
        if 18.8 <= t <= 20.3:
            bu = (t - 18.8) / 1.5
            bx = st.marrow.wx + 18.0 + bu * 22.0
            by = st.marrow.wy - 40.0 - bu * 10.0
            self._glow_oval(bx, by, 8.0 + bu * 10.0, 4.5 + bu * 5.0, SWALLOW_CYAN, 75 * math.sin(bu * math.pi))

    # -----------------------------------------------------------------------
    # Layer 4: Foreground Out-of-Focus Bokeh Wind-Embers (3D Speed Parallax!)
    # -----------------------------------------------------------------------
    def _draw_foreground_bokeh(self, d: ImageDraw.ImageDraw, t: float, amt: float):
        g = 0.25
        for bx0, by0, rad, ph, warm in self.bokeh:
            vx = (bx0 - self._cam_x * 1.65 - t * 42.0) % (WORLD_W + 60.0) - 30.0
            vy = by0 + math.sin(t * 2.2 + ph) * 12.0
            col = GOLD_BRIGHT if warm else SWALLOW_CYAN
            self._gd.ellipse(((vx - rad) * SCALE * g, (vy - rad) * SCALE * g, (vx + rad) * SCALE * g, (vy + rad) * SCALE * g), fill=rgba(col, 62 * amt))

    # -----------------------------------------------------------------------
    # Editorial Hand-Annotated Typography (Direct Homage to User's Screenshot!)
    # -----------------------------------------------------------------------
    def _draw_editorial_typography(self, d: ImageDraw.ImageDraw, t: float):
        badge = "PIXEL BONE  ·  GENTLE REMINDER"
        tb = d.textbbox((0, 0), badge, font=self.font_pill)
        d.text(((W - (tb[2] - tb[0])) / 2, 102), badge, font=self.font_pill, fill=(218, 232, 248, 185))

        title = "Full Speed Ahead"
        tt = d.textbbox((0, 0), title, font=self.font_title)
        d.text(((W - (tt[2] - tt[0])) / 2, 148), title, font=self.font_title, fill=rgba(GOLD_BRIGHT, 240))

        # Act 1: "Gentle reminder."
        if 0.9 <= t <= 5.3:
            a = smoothstep(min(clamp((t - 0.9) / 0.55, 0.0, 1.0), clamp((5.3 - t) / 0.55, 0.0, 1.0)))
            s = "Gentle reminder."
            b = d.textbbox((0, 0), s, font=self.font_caption)
            lx, ly = (W - (b[2] - b[0])) / 2, 628.0 + (1.0 - a) * 14.0
            d.text((lx + 2, ly + 3), s, font=self.font_caption, fill=(0, 0, 0, int(200 * a)))
            d.text((lx, ly), s, font=self.font_caption, fill=(252, 248, 240, int(248 * a)))

        # Act 2: "If something excites you / and scares you at the same time," + animated brush underline & circle!
        if 5.7 <= t <= 11.1:
            a = smoothstep(min(clamp((t - 5.7) / 0.55, 0.0, 1.0), clamp((11.1 - t) / 0.55, 0.0, 1.0)))
            l1, l2 = "If something excites you", "and scares you at the same time,"
            y1 = 602.0 + (1.0 - a) * 14.0
            y2 = y1 + 72.0

            b1 = d.textbbox((0, 0), l1, font=self.font_caption)
            x1 = (W - (b1[2] - b1[0])) / 2
            b2 = d.textbbox((0, 0), l2, font=self.font_caption)
            x2 = (W - (b2[2] - b2[0])) / 2

            # Animated golden brush underline drawing left-to-right beneath "excites" (t=6.5..7.4)!
            ul_u = smootherstep(clamp((t - 6.5) / 0.85, 0.0, 1.0))
            if ul_u > 0.02:
                pre = d.textbbox((0, 0), "If something ", font=self.font_caption)[2]
                w_ex = d.textbbox((0, 0), "excites", font=self.font_caption)[2]
                ux0, ux1 = x1 + pre - 4, x1 + pre + w_ex * ul_u + 4
                uy = y1 + 58.0
                d.line(quad_pts((ux0, uy), ((ux0 + ux1) * 0.5, uy + 5.0), (ux1, uy - 2.0), 12), fill=rgba(GOLD_BRIGHT, 235 * a), width=5)

            # Animated hand-drawn organic circle sketching itself around "scares" (t=7.6..8.6)!
            ci_u = smootherstep(clamp((t - 7.6) / 0.95, 0.0, 1.0))
            if ci_u > 0.02:
                pre2 = d.textbbox((0, 0), "and ", font=self.font_caption)[2]
                w_sc = d.textbbox((0, 0), "scares", font=self.font_caption)[2]
                cx = x2 + pre2 + w_sc * 0.5
                cy = y2 + 28.0
                rx, ry = w_sc * 0.62, 38.0
                steps = max(2, int(round(32 * ci_u)))
                c_pts = []
                for k in range(steps + 1):
                    ang = -math.pi * 0.65 + (k / 32.0) * math.pi * 2.15
                    c_pts.append((cx + math.cos(ang) * rx, cy + math.sin(ang) * ry + math.sin(ang * 2.0) * 2.5))
                d.line(c_pts, fill=rgba(SWALLOW_CYAN, 225 * a), width=4, joint="curve")

            for lx, ly, line in [(x1, y1, l1), (x2, y2, l2)]:
                d.text((lx + 2, ly + 3), line, font=self.font_caption, fill=(0, 0, 0, int(205 * a)))
                d.text((lx, ly), line, font=self.font_caption, fill=(252, 248, 240, int(250 * a)))

        # Act 3: "go full speed ahead." with smooth glowing mint-gold watercolor highlight sweep!
        if 11.6 <= t <= 18.0:
            a = smoothstep(min(clamp((t - 11.6) / 0.45, 0.0, 1.0), clamp((18.0 - t) / 0.6, 0.0, 1.0)))
            s = "go full speed ahead."
            b = d.textbbox((0, 0), s, font=self.font_hero_cap)
            lw = b[2] - b[0]
            lx, ly = (W - lw) / 2, 624.0 + (1.0 - a) * 14.0
            sw_u = smootherstep(clamp((t - 11.8) / 1.15, 0.0, 1.0))
            if sw_u > 0.02:
                # Glowing editorial highlight ribbon sweeping smoothly left-to-right behind the phrase!
                hx1 = lx - 22 + (lw + 44) * sw_u
                d.rounded_rectangle((lx - 22, ly + 10, hx1, ly + 66), radius=14, fill=rgba(HIGHLIGHT_MINT, 78 * a))
                d.line([(lx - 14, ly + 64), (hx1 - 8, ly + 64)], fill=rgba(GOLD_BRIGHT, 210 * a), width=4)
            d.text((lx + 2, ly + 3), s, font=self.font_hero_cap, fill=(0, 0, 0, int(215 * a)))
            d.text((lx, ly), s, font=self.font_hero_cap, fill=rgba(GOLD_BRIGHT, 252 * a))

        # Act 4: "The leap is where / your story begins."
        if 19.1 <= t <= 24.4:
            a = smoothstep(min(clamp((t - 19.1) / 0.65, 0.0, 1.0), clamp((24.4 - t) / 0.75, 0.0, 1.0)))
            base_y = 616.0 + (1.0 - a) * 14.0
            for li, line in enumerate(["The leap is where", "your story begins."]):
                b = d.textbbox((0, 0), line, font=self.font_caption)
                lx, ly = (W - (b[2] - b[0])) / 2, base_y + li * 68.0
                d.text((lx + 2, ly + 3), line, font=self.font_caption, fill=(0, 0, 0, int(205 * a)))
                d.text((lx, ly), line, font=self.font_caption, fill=(252, 248, 240, int(250 * a)))


# ---------------------------------------------------------------------------
# Parallel 2-Core 60 fps Segment Encoder + Seamless FFmpeg Concat & Audio Mux
# ---------------------------------------------------------------------------
def _encode_chunk(args: Tuple[int, List[FrameSim], str]) -> str:
    chunk_id, chunk_frames, seg_path = args
    renderer = DirectorsCutRenderer()
    preview_map = {
        int(round(9.10 * FPS)): PREVIEW_DIR / "beat_01_edge_and_swallow.jpg",
        int(round(13.35 * FPS)): PREVIEW_DIR / "beat_02_takeoff_slowmo.jpg",
        int(round(15.40 * FPS)): PREVIEW_DIR / "beat_03_full_speed_leap.jpg",
        int(round(19.60 * FPS)): PREVIEW_DIR / "beat_04_summit_victory.jpg",
    }
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{W}x{H}", "-pix_fmt", "rgb24", "-r", str(FPS),
        "-i", "-",
        "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
        seg_path,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None
    try:
        for st in chunk_frames:
            frame = renderer.render_frame(st)
            if st.fi in preview_map:
                frame.save(preview_map[st.fi], quality=92)
            proc.stdin.write(frame.tobytes())
    finally:
        proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"FFmpeg chunk {chunk_id} failed with code {rc}")
    return seg_path


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

    mp4_path = OUT_DIR / "Pixel Bone - Full Speed Ahead.mp4"
    wav_path = OUT_DIR / ".tmp_full_speed_ahead_v2.wav"
    concat_txt = OUT_DIR / ".tmp_concat.txt"

    print(f"Pre-simulating {TOTAL_FRAMES} frames @ {FPS} fps (Verlet cloth + cinema camera)...", flush=True)
    all_frames = simulate_timeline()

    print(f"Synthesizing cinema stereo audio (with silence-before-the-drop) -> {wav_path}", flush=True)
    synthesize_audio(wav_path)

    mid = TOTAL_FRAMES // 2
    seg0 = str(OUT_DIR / ".tmp_seg0.mp4")
    seg1 = str(OUT_DIR / ".tmp_seg1.mp4")
    print(f"Rendering {TOTAL_FRAMES} frames in parallel across 2 cores...", flush=True)
    with Pool(processes=2) as pool:
        pool.map(_encode_chunk, [(0, all_frames[:mid], seg0), (1, all_frames[mid:], seg1)])

    concat_txt.write_text(f"file '{seg0}'\nfile '{seg1}'\n")
    mux_cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "concat", "-safe", "0", "-i", str(concat_txt),
        "-i", str(wav_path),
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k", "-ar", str(SR),
        "-movflags", "+faststart", "-shortest",
        str(mp4_path),
    ]
    subprocess.run(mux_cmd, check=True)

    for p in (wav_path, concat_txt, Path(seg0), Path(seg1)):
        if p.exists():
            p.unlink()

    size_mb = mp4_path.stat().st_size / (1024 * 1024)
    print(f"[OK] {mp4_path.name} ({size_mb:.2f} MB) @ {FPS} fps!", flush=True)


if __name__ == "__main__":
    main()
