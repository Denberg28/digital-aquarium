#!/usr/bin/env python3
"""
TANK MATES — Sample Episode 01: "The Last Pellet" (Reusable Template Pilot)
Output: reels/tank_mates/Tank Mates - Episode 01.mp4
Format: 1080x1920 (9:16), 30 FPS, H.264 + 44.1 kHz stereo AAC

Zero Text Narration · Zero Background Music · 100% Pure Physical Comedy!
Cast:
  - PIP   (small cyan schemer — Mr. Bean / Chaplin energy)
  - BUBBA (big golden discus — gentle giant / Curly energy)
  - CLACK (grumpy red crab — Moe / grumpy landlord energy)
"""

import math
from pathlib import Path
from PIL import Image, ImageDraw

import comic_engine as ce

OUT_DIR = Path(__file__).resolve().parent
DUR = 20.0


def build_foley():
    f = ce.FoleyTimeline(DUR, seed=7101)

    # Beat 1: Golden super-pellet splashes into the tank + twin shock pops!
    f.plop(0.65, pan=0.0, amp=0.40)
    f.water_whistle_drop(0.75, dur=0.95, f_start=860.0, f_end=360.0, pan=0.0, amp=0.14)
    f.pop_alert(1.55, pitch=660.0, pan=-0.42, amp=0.30)  # Pip "!"
    f.pop_alert(1.70, pitch=440.0, pan=0.42, amp=0.30)   # Bubba "!"

    # Beat 2: Mr. Bean stealth tip-toe sneak -> Bubba's casual bubble-yawn puffs pellet away -> Pip snaps empty water!
    for i, tt in enumerate([2.55, 3.05, 3.55, 4.15, 4.65]):
        f.tiptoe(tt, pitch=310.0 + (i % 2) * 55.0, pan=-0.30 + i * 0.08, amp=0.22)
    f.puff(5.05, pan=0.22, amp=0.30)       # Bubba casual yawn puff!
    f.snap_clamp(5.28, pan=-0.05, amp=0.34)  # Pip bites empty water!
    f.pop_alert(5.55, pitch=520.0, pan=-0.05, amp=0.24)  # Pip "?"

    # Beat 3: Lightbulb "aha!" -> sneaky tail boop distraction -> gullible Bubba turns left!
    f.sparkle_ting(6.20, pan=-0.10, amp=0.22)
    f.tiptoe(6.85, pitch=390.0, pan=0.15, amp=0.20)
    f.tiptoe(7.25, pitch=440.0, pan=0.35, amp=0.20)
    f.pop_alert(7.72, pitch=760.0, pan=0.45, amp=0.30)  # Tail BOOP!
    f.pop_alert(8.05, pitch=410.0, pan=0.28, amp=0.28)  # Bubba "?" turning left!
    f.tiptoe(8.85, pitch=360.0, pan=-0.30, amp=0.20)    # Pip backing up smugly

    # Beat 4: ALL-IN ROCKET WIND-UP -> MACH-5 LAUNCH -> THREE STOOGES GLASS WALL BONK!
    f.rev_up(9.65, dur=1.10, pan=-0.42, amp=0.26)
    f.rocket_zoom(10.75, dur=0.68, amp=0.38)
    f.glass_bonk_boing(11.42, pan=0.72, amp=0.58)
    f.dizzy_twinkles(11.65, dur=2.10, pan=0.65, amp=0.14)

    # Beat 5: Effortless Bubba GLOMP + happy burp-bubble + tiny crumb wakes grumpy Clack!
    f.gulp(14.55, pan=0.08, amp=0.42)
    f.tiny_bubble(15.05, pitch=340.0, pan=0.10, amp=0.26)
    f.tiny_bubble(15.22, pitch=520.0, pan=0.12, amp=0.22)
    f.pop_alert(15.85, pitch=920.0, pan=0.55, amp=0.22)   # Crumb bonks Clack's head!
    f.snap_clamp(16.12, pan=0.58, amp=0.36)               # CLACK!
    f.snap_clamp(16.28, pan=0.58, amp=0.36)               # CLACK!

    # Beat 6: Mr. Bean 4th-wall deadpan stare -> blink... blink... -> one single tiny defeated bubble!
    f.blink_tick(17.92, pan=0.0, amp=0.14)
    f.blink_tick(18.45, pan=0.0, amp=0.14)
    f.tiny_bubble(18.92, pitch=540.0, pan=0.0, amp=0.26)

    return f


def render_frame(t: float, dur: float):
    img = ce.get_comic_stage("classic_pond")
    d = ImageDraw.Draw(img)
    ce.draw_stage_water(d, t, splash_x=160.0, splash_age=t - 0.65)

    # Overlay layer for glowing pellet, bubbles, emotes, speed-lines, shockwaves
    ov = Image.new("RGBA", (ce.W, ce.H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)

    # =========================================================================
    # 1. GIANT GOLDEN SUPER-PELLET TRAJECTORY
    # =========================================================================
    pellet_alive = True
    pellet_x, pellet_y = 160.0, ce.WATER_Y - 12.0
    if t < 0.65:
        pellet_alive = False
    elif t < 1.95:
        u = ce.ease_in_out((t - 0.65) / 1.30)
        pellet_y = ce.WATER_Y + u * 185.0
        pellet_x = 160.0 + math.sin(u * 5.0) * 5.0
    elif t < 5.05:
        pellet_x = 160.0 + math.sin((t - 1.95) * 1.4) * 4.0
        pellet_y = ce.WATER_Y + 185.0 + math.sin((t - 1.95) * 2.1) * 6.0
    elif t < 6.0:
        # Puffed upward & slightly right by Bubba's casual yawn!
        u = ce.ease_in_out((t - 5.05) / 0.95)
        pellet_x = 160.0 + u * 26.0
        pellet_y = (ce.WATER_Y + 185.0) - math.sin(u * math.pi * 0.85) * 56.0
    elif t < 10.90:
        # Floating innocently on upper-right waiting for Pip's rocket dash...
        pellet_x = 186.0 + math.sin(t * 1.5) * 4.0
        pellet_y = ce.WATER_Y + 150.0 + math.sin(t * 2.0) * 5.0
    elif t < 12.10:
        # COMIC MISS! Casually drifts 54 units DOWN right as rocket Pip streaks past overhead!
        u = ce.ease_in_out((t - 10.90) / 1.20)
        pellet_x = 186.0 - u * 18.0
        pellet_y = (ce.WATER_Y + 150.0) + u * 86.0
    elif t < 14.55:
        # Waiting right in front of Bubba's nose!
        pellet_x = 168.0 + math.sin(t * 1.6) * 3.0
        pellet_y = ce.WATER_Y + 236.0 + math.sin(t * 2.2) * 4.0
    else:
        pellet_alive = False

    if pellet_alive:
        pulse = 1.0 + 0.08 * math.sin(t * 5.5)
        ce.draw_golden_pellet(od, pellet_x, pellet_y, r_u=8.2, glow_pulse=pulse)

    # Tiny leftover golden crumb falling onto sleeping Clack the Crab's head!
    if 14.60 <= t <= 16.12:
        u = ce.clamp01((t - 14.60) / 1.25)
        crumb_x = 168.0 + u * 92.0
        crumb_y = (ce.WATER_Y + 236.0) + (u ** 1.45) * (ce.WORLD_H - 88.0 - (ce.WATER_Y + 236.0))
        if t > 15.85:
            # Tiny bounce off Clack's head before he snatches it!
            bu = (t - 15.85) / 0.27
            crumb_y = (ce.WORLD_H - 88.0) - math.sin(bu * math.pi) * 16.0
        ce.draw_golden_pellet(od, crumb_x, crumb_y, r_u=3.6, glow_pulse=1.0)

    # =========================================================================
    # 2. CLACK THE CRAB (Grumpy Rock Landlord)
    # =========================================================================
    crab_x, crab_y = 260.0, ce.WORLD_H - 80.0
    crab_awake = t >= 15.85
    crab_angry = t >= 15.92
    claw_open = 0.22
    scuttle = 0.0
    if 16.05 <= t <= 16.45:
        claw_open = 0.95 if ((int(t * 14) % 2) == 0) else 0.05
    elif t > 16.55:
        u = ce.clamp01((t - 16.55) / 2.0)
        crab_x = 260.0 + u * 118.0  # Stomps cleanly off stage right indignantly!
        scuttle = t * 24.0
        claw_open = 0.65

    ce.draw_comic_crab(d, crab_x, crab_y, t, awake=crab_awake, angry=crab_angry, claw_open=claw_open, scuttle_phase=scuttle)
    if not crab_awake:
        ce.draw_emote(od, crab_x + 12.0, crab_y - 24.0, "zzz", 1.0, t)
    elif t < 17.5:
        ce.draw_emote(od, crab_x - 16.0, crab_y - 34.0, "anger", ce.pop_scale(t, 15.88, 17.4), t)

    # =========================================================================
    # 3. BUBBA (Big Gentle Golden Giant — Slow, Effortless, Unbothered)
    # =========================================================================
    bub_x, bub_y = 244.0, ce.WATER_Y + 190.0
    bub_dir = -1.0
    bub_sx, bub_sy = 1.0, 1.0
    bub_look_x, bub_look_y = 0.45, 0.0
    bub_eye = 1.0
    bub_blink = 0.0
    bub_brow = "none"
    bub_mouth = "neutral"

    if t < 1.70:
        bub_y += math.sin(t * 1.4) * 6.0
        bub_blink = 1.0 if (0.9 <= t <= 1.08) else 0.0
    elif t < 2.35:
        # Sees giant pellet -> wide-eyed "!"
        bub_eye = 1.25
        bub_mouth = "o_shock"
        bub_look_x = 0.65
    elif t < 5.0:
        # Unhurried float, occasionally blinking slowly
        bub_y += math.sin(t * 1.3) * 6.0
        bub_blink = 1.0 if (3.2 <= t <= 3.42) else 0.0
    elif t < 5.55:
        # Innocent casual bubble-yawn that ruins Pip's stealth sneak!
        yu = ce.clamp01((t - 5.0) / 0.55)
        bub_mouth = "open"
        bub_sx = 1.0 - 0.08 * math.sin(yu * math.pi)
        bub_sy = 1.0 + 0.10 * math.sin(yu * math.pi)
        bub_blink = 0.75
        # Draw gentle puff bubbles drifting toward pellet
        for bi in range(4):
            bx = 210.0 - yu * (52.0 + bi * 14.0)
            by = bub_y - yu * (20.0 + bi * 8.0) + math.sin(bi * 2.1) * 5.0
            br = ce.px(2.5 + bi * 1.1)
            od.ellipse((ce.px(bx) - br, ce.px(by) - br, ce.px(bx) + br, ce.px(by) + br), outline=(210, 245, 255, int(210 * (1.0 - yu))), width=3)
    elif t < 7.72:
        bub_y += math.sin(t * 1.3) * 6.0
    elif t < 8.35:
        # Poked on tail by Pip -> jumps slightly!
        ju = ce.clamp01((t - 7.72) / 0.45)
        bub_y -= math.sin(ju * math.pi) * 14.0
        bub_eye = 1.32
        bub_mouth = "o_shock"
    elif t < 12.80:
        # Gullibly swims left to look at nothing!
        u = ce.ease_in_out((t - 8.35) / 1.80)
        bub_x = 244.0 - u * 168.0
        bub_y = ce.WATER_Y + 190.0 + math.sin(t * 1.6) * 8.0
        bub_dir = -1.0
        bub_look_x = 0.6
        if t > 10.2:
            bub_blink = 1.0 if (11.1 <= t <= 11.30) else 0.0
    elif t < 14.55:
        # Casually turns around, glides right up to the waiting golden pellet!
        u = ce.ease_in_out((t - 12.80) / 1.75)
        bub_x = 76.0 + u * 66.0
        bub_y = (ce.WATER_Y + 190.0) + u * 46.0
        bub_dir = 1.0
        bub_look_x = 0.65
        if t > 14.10:
            bub_mouth = "open"
    elif t < 15.65:
        # Satisfied effortless GLOMP + happy chew + burp bubbles!
        gu = ce.clamp01((t - 14.55) / 0.45)
        bub_x, bub_y = 142.0, ce.WATER_Y + 236.0
        bub_dir = 1.0
        bub_sx = 1.0 + 0.14 * math.sin(gu * math.pi)
        bub_sy = 1.0 + 0.14 * math.sin(gu * math.pi)
        bub_mouth = "chew" if t < 15.20 else "grin"
        bub_blink = 0.85 if t > 15.05 else 0.0
        if 15.02 <= t <= 15.85:
            bu = (t - 15.02) / 0.83
            for bi, (dx, r) in enumerate([(22.0, 4.5), (30.0, 3.0)]):
                bx = bub_x + dx + math.sin(bu * 6.0 + bi) * 4.0
                by = bub_y - 12.0 - bu * (68.0 + bi * 22.0)
                rr = ce.px(r)
                od.ellipse((ce.px(bx) - rr, ce.px(by) - rr, ce.px(bx) + rr, ce.px(by) + rr), outline=(255, 232, 162, int(230 * (1.0 - bu))), width=3)
    else:
        # Floats peacefully off stage right, completely unbothered!
        u = ce.ease_in_out((t - 15.65) / 3.4)
        bub_x = 142.0 + u * 235.0
        bub_y = ce.WATER_Y + 236.0 - u * 40.0 + math.sin(t * 2.0) * 6.0
        bub_dir = 1.0
        bub_mouth = "grin"

    ce.draw_comic_fish(
        d, bub_x, bub_y, facing=bub_dir, pitch=0.0, swim_phase=t * 3.8,
        scale_x=bub_sx, scale_y=bub_sy, style="bubba",
        look_x=bub_look_x, look_y=bub_look_y, eye_scale=bub_eye,
        blink=bub_blink, brow=bub_brow, mouth=bub_mouth,
    )
    # Bubba non-verbal beat cues
    ce.draw_emote(od, bub_x, bub_y - 42.0, "!", ce.pop_scale(t, 1.70, 2.55), t)
    ce.draw_emote(od, bub_x, bub_y - 42.0, "?", ce.pop_scale(t, 8.05, 9.85), t)

    # =========================================================================
    # 4. PIP (Small Hyper-Clever Cyan Schemer — Mr. Bean / Chaplin Lead!)
    # =========================================================================
    pip_x, pip_y = 74.0, ce.WATER_Y + 195.0
    pip_dir = 1.0
    pip_pitch = 0.0
    pip_sx, pip_sy = 1.0, 1.0
    pip_look_x, pip_look_y = 0.4, 0.0
    pip_eye = 1.0
    pip_blink = 0.0
    pip_brow = "none"
    pip_mouth = "neutral"
    pip_swim = t * 5.2
    pip_bent = False
    speed_a = 0.0

    if t < 1.55:
        pip_y += math.sin(t * 2.2) * 7.0
    elif t < 2.40:
        # Shock freeze + huge wide eyes locking onto golden pellet!
        pip_eye = 1.38
        pip_mouth = "o_shock"
        pip_look_x = 0.7
    elif t < 5.05:
        # MR. BEAN STEALTH SNEAK: squints slyly, creeps inch-by-inch in 5 tip-toe bursts!
        sneak_u = ce.clamp01((t - 2.40) / 2.65)
        # Stepped comical tip-toe progression!
        stepped = (math.floor(sneak_u * 5.0) + ce.ease_in_out((sneak_u * 5.0) % 1.0)) / 5.0
        pip_x = 74.0 + stepped * 62.0
        pip_y = ce.WATER_Y + 190.0 + math.sin(stepped * math.pi * 5.0) * 3.5
        pip_brow = "squint"
        pip_mouth = "grin" if t < 4.75 else "open"
        pip_look_x = 0.65 if (int(t * 2.5) % 2 == 0) else 0.15  # Glances between pellet & Bubba!
    elif t < 6.05:
        # Pellet puffed away! Pip clamps empty water, freezes in disbelief ("?")
        pip_x, pip_y = 138.0, ce.WATER_Y + 190.0
        pip_sx = 1.15 if t < 5.38 else 1.0
        pip_sy = 0.88 if t < 5.38 else 1.0
        pip_mouth = "flat"
        pip_eye = 1.22
        pip_look_x, pip_look_y = 0.45, -0.55  # Looks up at drifting pellet!
    elif t < 6.65:
        # Lightbulb "AHA!" moment (smug grin!)
        pip_x, pip_y = 138.0, ce.WATER_Y + 190.0
        pip_brow = "smug"
        pip_mouth = "grin"
        pip_look_x = 0.0  # Quick cheeky glance at the audience!
    elif t < 7.80:
        # Zips sneakily around behind Bubba and BOOPS Bubba's tail!
        u = ce.ease_in_out((t - 6.65) / 1.05)
        pip_x = 138.0 + math.sin(u * math.pi * 0.5) * 140.0
        pip_y = (ce.WATER_Y + 190.0) - math.sin(u * math.pi) * 65.0
        pip_dir = 1.0 if u < 0.72 else -1.0
        pip_brow = "squint"
        pip_mouth = "grin"
        pip_swim = t * 11.0
    elif t < 9.60:
        # Zips back to far left runway to line up his "genius" rocket shot!
        u = ce.ease_in_out((t - 7.80) / 1.55)
        pip_x = 278.0 - u * 228.0
        pip_y = (ce.WATER_Y + 190.0) - u * 40.0 + math.sin(u * math.pi) * 28.0
        pip_dir = -1.0 if u < 0.82 else 1.0
        pip_brow = "smug"
        pip_mouth = "grin"
        pip_swim = t * 10.0
    elif t < 10.75:
        # ANTICIPATION WIND-UP! Squashes back tight & vibrates furiously!
        wu = ce.clamp01((t - 9.60) / 1.15)
        vib = math.sin(t * 58.0) * (1.8 + wu * 3.8)
        pip_x = 50.0 - wu * 14.0 + vib
        pip_y = ce.WATER_Y + 150.0 + math.cos(t * 64.0) * (1.2 + wu * 2.2)
        pip_sx = 1.0 - wu * 0.30   # Tight coiled spring squash!
        pip_sy = 1.0 + wu * 0.30
        pip_brow = "angry"
        pip_mouth = "flat"
        pip_swim = t * (16.0 + wu * 26.0)
        # Tiny comic rev-up bubbles spitting from tail
        for bi in range(3):
            bu = (t * 4.5 + bi * 0.33) % 1.0
            bx = pip_x - 24.0 - bu * 22.0
            by = pip_y + (bi - 1) * 7.0
            br = ce.px(3.2 * (1.0 - bu * 0.6))
            od.ellipse((ce.px(bx) - br, ce.px(by) - br, ce.px(bx) + br, ce.px(by) + br), outline=(140, 240, 255, int(220 * (1.0 - bu))), width=2)
    elif t < 11.42:
        # MACH-5 ROCKET LAUNCH!! Stretches long with comic speed-lines!
        lu = ce.clamp01((t - 10.75) / 0.67)
        pip_x = 36.0 + (lu ** 1.25) * (ce.WORLD_W - 58.0)
        pip_y = ce.WATER_Y + 150.0
        pip_sx = 1.40
        pip_sy = 0.72
        pip_brow = "angry"
        pip_mouth = "open"
        pip_swim = t * 34.0
        speed_a = 1.0
    elif t < 12.15:
        # THREE STOOGES GLASS WALL PANCAKE BONK + ELASTIC BOING!
        bu = ce.clamp01((t - 11.42) / 0.73)
        wobble = math.exp(-bu * 5.2) * math.cos(bu * 26.0)
        pip_x = ce.WORLD_W - 22.0 - max(0.0, (bu - 0.15) * 10.0)
        pip_y = ce.WATER_Y + 150.0 + bu * 18.0
        pip_sx = 0.44 + (1.0 - abs(wobble)) * 0.48
        pip_sy = 1.48 - (1.0 - abs(wobble)) * 0.42
        pip_brow = "dizzy"
        pip_mouth = "o_shock"
        pip_bent = True
    elif t < 15.80:
        # Slides slowly & pathetically down the right glass wall with spinning stars!
        su = ce.clamp01((t - 12.15) / 3.65)
        pip_x = ce.WORLD_W - 34.0 + math.sin(t * 2.4) * 3.0
        pip_y = (ce.WATER_Y + 168.0) + su * 145.0
        pip_pitch = 0.35 * (1.0 - su * 0.4)
        pip_brow = "dizzy" if t < 14.3 else "worried"
        pip_mouth = "flat"
        pip_look_x = -0.65  # Watches helplessly as Bubba eats the pellet!
        pip_bent = True
        pip_swim = t * 2.0
    elif t < 17.30:
        # Peels weakly off the glass & floats slowly to dead-center stage
        u = ce.ease_in_out((t - 15.80) / 1.50)
        pip_x = (ce.WORLD_W - 34.0) * (1.0 - u) + 160.0 * u
        pip_y = (ce.WATER_Y + 313.0) * (1.0 - u) + (ce.WATER_Y + 215.0) * u
        pip_dir = -1.0 if u < 0.78 else 1.0
        pip_mouth = "flat"
        pip_brow = "worried"
        pip_bent = True
        pip_swim = t * 2.6
    else:
        # MR. BEAN FOURTH-WALL DEADPAN ENDING: stares straight at viewer -> blink... blink... -> "...bloop."
        pip_x = 160.0
        pip_y = ce.WATER_Y + 215.0 + math.sin(t * 1.4) * 3.0
        pip_dir = 1.0
        pip_look_x, pip_look_y = 0.0, 0.0  # Direct dead-center stare into the camera!
        pip_mouth = "flat"
        pip_brow = "squint"
        pip_bent = True
        pip_swim = t * 1.8
        # Two crisp comedic blinks!
        if (17.90 <= t <= 18.06) or (18.43 <= t <= 18.59):
            pip_blink = 1.0
        # One single tiny defeated rising bubble at t = 18.90s!
        if t >= 18.90:
            bu = ce.clamp01((t - 18.90) / 1.05)
            bx = pip_x + 22.0 + math.sin(bu * 6.0) * 3.0
            by = pip_y - 2.0 - bu * 56.0
            br = ce.px(3.2)
            od.ellipse((ce.px(bx) - br, ce.px(by) - br, ce.px(bx) + br, ce.px(by) + br), outline=(196, 242, 255, int(235 * (1.0 - bu * 0.6))), width=3)

    if speed_a > 0.02:
        ce.draw_speed_lines(od, pip_x, pip_y, pip_dir, speed_a)

    ce.draw_comic_fish(
        d, pip_x, pip_y, facing=pip_dir, pitch=pip_pitch, swim_phase=pip_swim,
        scale_x=pip_sx, scale_y=pip_sy, style="pip",
        look_x=pip_look_x, look_y=pip_look_y, eye_scale=pip_eye,
        blink=pip_blink, brow=pip_brow, mouth=pip_mouth,
        dizzy_t=t, bent_fin=pip_bent,
    )

    # Pip's zero-word visual beat cues!
    ce.draw_emote(od, pip_x, pip_y - 34.0, "!", ce.pop_scale(t, 1.55, 2.38), t)
    ce.draw_emote(od, pip_x, pip_y - 34.0, "?", ce.pop_scale(t, 5.45, 6.12), t)
    ce.draw_emote(od, pip_x, pip_y - 36.0, "spark", ce.pop_scale(t, 6.18, 6.72), t)
    ce.draw_bonk_shockwave(od, ce.WORLD_W - 6.0, ce.WATER_Y + 150.0, t - 11.42)
    if 11.48 <= t <= 14.35:
        ce.draw_emote(od, pip_x - 4.0, pip_y - 28.0, "stars_orbit", ce.pop_scale(t, 11.48, 14.35), t)

    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")


def main():
    print("Rendering Sample Pilot — 'Tank Mates - Episode 01: The Last Pellet' (Zero Text, Zero Music)...")
    foley = build_foley()
    preview_beats = {
        "ep01_beat1_shock": 1.85,
        "ep01_beat2_sneak": 4.20,
        "ep01_beat3_revup": 10.45,
        "ep01_beat4_bonk": 11.50,
        "ep01_beat5_gulp": 14.52,
        "ep01_beat6_deadpan": 19.15,
    }
    mp4_path, size = ce.encode_comic_episode(
        OUT_DIR,
        "Tank Mates - Episode 01.mp4",
        "EP 01",
        DUR,
        render_frame,
        foley,
        preview_beats,
    )
    print(f"  [OK] {mp4_path.name} ({size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
