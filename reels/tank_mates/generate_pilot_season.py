#!/usr/bin/env python3
"""
Generate Pixel Pond — TANK MATES Season 1 Pilot Episodes 02 - 10
Output: reels/tank_mates/Tank Mates - Episode 02.mp4 .. Tank Mates - Episode 10.mp4
Format: 1080x1920 (9:16), 30 FPS, H.264 + 44.1 kHz stereo AAC

Strict Creative Rules:
  - ZERO speech bubbles, ZERO text narration (100% universal silent physical comedy)
  - ZERO background music (100% pure cartoon physical foley + comedic silence)
  - Iconic Anchor Locations: Pip's Teacup House (left), Bubba's Cozy Rock (center),
    and Clack's Shell Café (right) — our own Bikini Bottom / Mr. Bean neighborhood!
  - Recurring Cast: Pip, Bubba, Clack, Zap (Moon Jellyfish), Swipe (Janitor Fish),
    and Shelly (Sea Turtle Bus).
"""

import concurrent.futures
import math
import sys
from pathlib import Path
from PIL import Image, ImageDraw

TM_DIR = Path(__file__).resolve().parent
REELS_ROOT = TM_DIR.parent
for p in (TM_DIR, REELS_ROOT):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import generate_reels_vol2 as vol2
import comic_engine as ce

OUT_DIR = TM_DIR

EPISODE_TITLES = {
    2: "The Crooked Kelp",
    3: "The Shell Cafe Rush",
    4: "Jellyfish Trampoline",
    5: "The Midnight Snore",
    6: "The Shiny Coin",
    7: "The Window Cleaner",
    8: "Bubble Balloon",
    9: "The Turtle Bus",
    10: "Housewarming Party",
}


# ---------------------------------------------------------------------------
# EPISODE 02 — The Crooked Kelp (Mr. Bean Yard Obsession @ Pip's Teacup House)
# ---------------------------------------------------------------------------
def build_ep02():
    dur = 18.0
    f = ce.FoleyTimeline(dur, seed=7202)
    f.sparkle_ting(1.15, pan=-0.35, amp=0.22)
    f.pop_alert(2.45, pitch=660.0, pan=-0.20, amp=0.28)
    f.tiptoe(3.25, pitch=340.0, pan=-0.15, amp=0.22)
    f.boing_spring(4.25, base_f=210.0, pan=-0.10, amp=0.36)  # Try 1 spring back!
    f.pop_alert(4.75, pitch=520.0, pan=-0.15, amp=0.24)
    f.rev_up(5.85, dur=0.75, pan=-0.15, amp=0.22)
    f.boing_spring(6.85, base_f=175.0, pan=-0.10, amp=0.40)  # Try 2 snaps opposite!
    f.sparkle_ting(8.20, pan=-0.20, amp=0.22)                # Calls Bubba!
    f.tiptoe(9.20, pitch=260.0, pan=0.15, amp=0.24)
    f.gulp(10.85, pan=-0.05, amp=0.36)                       # Bubba plops down flat!
    f.sparkle_ting(12.20, pan=-0.25, amp=0.24)               # Pip celebrates!
    f.boing_spring(13.65, base_f=240.0, pan=-0.05, amp=0.44) # Kelp pops RIGHT back up!
    f.blink_tick(15.65, pan=-0.25, amp=0.14)
    f.blink_tick(16.25, pan=-0.25, amp=0.14)
    f.tiny_bubble(16.85, pitch=520.0, pan=-0.25, amp=0.24)

    def frame_fn(t, d_s):
        img = ce.get_comic_stage("neighborhood")
        d = ImageDraw.Draw(img)
        ov = Image.new("RGBA", (ce.W, ce.H), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        ce.draw_stage_water(d, t)
        ce.draw_neighborhood(d, od, t, tea_light=True, cafe_lit=True)

        # Clack napping calmly on Shell Café roof
        ce.draw_comic_crab(d, 258.0, ce.WORLD_H - 90.0, t, awake=False)
        ce.draw_emote(od, 270.0, ce.WORLD_H - 114.0, "zzz", 0.9, t)

        # Infuriatingly springy kelp right beside Pip's Teacup House (x=108)
        kelp_x = 108.0
        kelp_y = ce.WORLD_H - 35.0
        bend = 24.0
        squashed = 0.0
        if 3.6 <= t < 4.25:
            u = (t - 3.6) / 0.65
            bend = 24.0 * (1.0 - u)
        elif 4.25 <= t < 5.8:
            bu = t - 4.25
            bend = 24.0 - math.exp(-bu * 5.0) * math.cos(bu * 22.0) * 24.0
        elif 6.1 <= t < 6.85:
            u = (t - 6.1) / 0.75
            bend = 24.0 - u * 48.0
        elif 6.85 <= t < 10.85:
            bu = t - 6.85
            bend = -24.0 + math.exp(-bu * 4.8) * math.cos(bu * 20.0) * 28.0
        elif 10.85 <= t < 13.65:
            squashed = ce.clamp01((t - 10.85) / 0.30)
            bend = 0.0
        elif t >= 13.65:
            bu = t - 13.65
            squashed = max(0.0, 1.0 - bu * 6.0)
            bend = 26.0 + math.exp(-bu * 4.5) * math.cos(bu * 22.0) * 22.0
        ce.draw_crooked_kelp(d, kelp_x, kelp_y, bend, height_u=64.0, squashed=squashed)

        # Bubba arrives at t=9.0s to "help" sit on the kelp!
        bub_x, bub_y = 185.0, ce.WORLD_H - 135.0
        bub_dir, bub_mouth, bub_blink = -1.0, "grin", 0.0
        if t < 8.8:
            bub_y += math.sin(t * 1.4) * 6.0
        elif t < 10.85:
            u = ce.ease_in_out((t - 8.8) / 2.05)
            bub_x = 185.0 * (1.0 - u) + 112.0 * u
            bub_y = (ce.WORLD_H - 135.0) * (1.0 - u) + (ce.WORLD_H - 60.0) * u
        else:
            bub_x = 112.0
            bub_y = ce.WORLD_H - 60.0 + (math.sin((t - 13.65) * 18.0) * 5.0 * math.exp(-(t - 13.65) * 4.0) if t >= 13.65 else 0.0)
            bub_dir = 1.0
            bub_mouth = "grin"
            if 12.6 <= t <= 12.8:
                bub_blink = 1.0
        ce.draw_comic_fish(d, bub_x, bub_y, facing=bub_dir, swim_phase=t * 3.4, style="bubba", mouth=bub_mouth, blink=bub_blink)

        # Pip Mr.-Bean-obsessing over the kelp outside his Teacup House!
        pip_x, pip_y = 64.0, ce.WORLD_H - 102.0
        pip_dir, pip_brow, pip_mouth, pip_look_x, pip_blink = 1.0, "none", "grin", 0.45, 0.0
        if t < 2.4:
            pip_y += math.sin(t * 2.2) * 5.0
        elif t < 3.5:
            pip_x = 84.0
            pip_brow, pip_mouth = "angry", "flat"
        elif t < 4.25:
            u = (t - 3.5) / 0.75
            pip_x = 84.0 + u * 20.0
            pip_brow, pip_mouth = "squint", "flat"
        elif t < 5.8:
            pip_x = 82.0
            pip_brow, pip_mouth = "angry", "o_shock"
        elif t < 6.85:
            pip_x = 96.0 + math.sin(t * 44.0) * 2.5
            pip_brow, pip_mouth = "angry", "flat"
        elif t < 8.6:
            pip_x = 84.0
            pip_brow, pip_mouth = "smug", "grin"
        elif t < 13.65:
            pip_x, pip_y = 66.0, ce.WORLD_H - 138.0
            pip_brow, pip_mouth = "smug", "grin"
        else:
            # Deadpan 4th-wall stare at viewer after kelp pops right back up!
            pip_x, pip_y = 66.0, ce.WORLD_H - 138.0
            pip_brow, pip_mouth, pip_look_x = "squint", "flat", 0.0
            if (15.62 <= t <= 15.78) or (16.22 <= t <= 16.38):
                pip_blink = 1.0
            if t >= 16.82:
                bu = ce.clamp01((t - 16.82) / 1.1)
                bx, by = pip_x + 20.0, pip_y - 4.0 - bu * 48.0
                br = ce.px(3.0)
                od.ellipse((ce.px(bx) - br, ce.px(by) - br, ce.px(bx) + br, ce.px(by) + br), outline=(192, 244, 255, int(235 * (1.0 - bu * 0.5))), width=3)

        ce.draw_comic_fish(d, pip_x, pip_y, facing=pip_dir, swim_phase=t * 5.0, style="pip", brow=pip_brow, mouth=pip_mouth, look_x=pip_look_x, blink=pip_blink)
        ce.draw_emote(od, pip_x, pip_y - 34, "spark", ce.pop_scale(t, 1.10, 2.0) + ce.pop_scale(t, 8.15, 8.9) + ce.pop_scale(t, 12.15, 13.4), t)
        ce.draw_emote(od, pip_x, pip_y - 34, "anger", ce.pop_scale(t, 2.45, 3.6) + ce.pop_scale(t, 4.75, 5.75), t)
        ce.draw_emote(od, pip_x, pip_y - 34, "!", ce.pop_scale(t, 13.68, 14.8), t)

        return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")

    return dur, f, frame_fn, {"ep02_kelp_boing": 13.85, "ep02_deadpan": 16.95}


# ---------------------------------------------------------------------------
# EPISODE 03 — The Shell Café Rush (SpongeBob Krusty Krab Slapstick!)
# ---------------------------------------------------------------------------
def build_ep03():
    dur = 19.0
    f = ce.FoleyTimeline(dur, seed=7303)
    f.bell_ding(1.10, pan=0.45, amp=0.32)                     # Café order bell!
    f.pop_alert(1.55, pitch=720.0, pan=-0.10, amp=0.26)       # Chef Pip ready!
    f.rocket_zoom(3.10, dur=0.55, amp=0.28)                   # Patty launched sky high!
    f.plop(3.68, pan=0.0, amp=0.34)                           # Sticks to water ceiling!
    f.pop_alert(4.25, pitch=520.0, pan=0.0, amp=0.24)         # "?"
    f.boing_spring(6.45, base_f=165.0, pan=-0.15, amp=0.42)   # Pip bounces off Bubba's belly!
    f.boing_spring(7.85, base_f=215.0, pan=0.0, amp=0.40)     # Second mega bounce!
    f.plop(8.60, pan=0.05, amp=0.30)                          # Knocks patty loose!
    f.water_whistle_drop(8.75, dur=1.15, f_start=780.0, f_end=260.0, pan=0.35, amp=0.16)
    f.glass_bonk_boing(9.92, pan=0.48, amp=0.44)              # SPLAT right onto Clack's head!
    f.snap_clamp(10.85, pan=0.48, amp=0.34)                   # Clack furious!
    f.gulp(12.45, pan=0.48, amp=0.38)                         # Takes one tiny bite...
    f.sparkle_ting(13.80, pan=0.48, amp=0.26)                 # IT'S DELICIOUS!!
    f.blink_tick(16.65, pan=-0.15, amp=0.14)
    f.tiny_bubble(17.45, pitch=500.0, pan=-0.15, amp=0.24)

    def frame_fn(t, d_s):
        img = ce.get_comic_stage("neighborhood")
        d = ImageDraw.Draw(img)
        ov = Image.new("RGBA", (ce.W, ce.H), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        ce.draw_stage_water(d, t, splash_x=162.0, splash_age=t - 3.68)
        ce.draw_neighborhood(d, od, t, tea_light=True, cafe_lit=True)

        # Clack standing outside Shell Café counter
        clack_x, clack_y = 256.0, ce.WORLD_H - 96.0
        clack_angry = 9.95 <= t < 12.45
        clack_happy = t >= 13.75
        claw_open = 0.85 if (clack_angry or (1.05 <= t <= 1.45) or clack_happy) else 0.22
        ce.draw_comic_crab(d, clack_x, clack_y, t, awake=True, angry=clack_angry, claw_open=claw_open)

        # Bubba calmly sitting outside Café waiting for food (round bouncy belly!)
        bub_x, bub_y = 148.0, ce.WORLD_H - 136.0
        bub_sx, bub_sy = 1.0, 1.0
        if 6.35 <= t <= 6.85:
            u = (t - 6.35) / 0.50
            bub_sx = 1.0 + 0.25 * math.sin(u * math.pi)
            bub_sy = 1.0 - 0.22 * math.sin(u * math.pi)
        elif 7.75 <= t <= 8.25:
            u = (t - 7.75) / 0.50
            bub_sx = 1.0 + 0.28 * math.sin(u * math.pi)
            bub_sy = 1.0 - 0.24 * math.sin(u * math.pi)
        ce.draw_comic_fish(d, bub_x, bub_y, facing=1.0, swim_phase=t * 3.5, scale_x=bub_sx, scale_y=bub_sy, style="bubba", mouth="grin", look_y=-0.5 if t < 10.0 else 0.1)

        # Glowing Kelp-Patty physics!
        patty_show = True
        px_u, py_u = 186.0, ce.WORLD_H - 172.0
        if t < 3.10:
            py_u += math.sin(t * 6.0) * 4.0
        elif t < 3.68:
            u = (t - 3.10) / 0.58
            px_u = 186.0 - u * 24.0
            py_u = (ce.WORLD_H - 172.0) * (1.0 - u) + (ce.WATER_Y + 12.0) * u
        elif t < 8.60:
            px_u, py_u = 162.0, ce.WATER_Y + 12.0
        elif t < 9.92:
            u = ce.ease_in_out((t - 8.60) / 1.32)
            px_u = 162.0 + u * 94.0
            py_u = (ce.WATER_Y + 12.0) + (u ** 1.4) * (clack_y - 18.0 - (ce.WATER_Y + 12.0))
        elif t < 12.45:
            px_u, py_u = clack_x, clack_y - 16.0
        else:
            patty_show = False
        if patty_show:
            ce.draw_kelp_patty(od, px_u, py_u)

        # Chef Pip! (Wearing SpongeBob fry-cook chef hat!)
        pip_x, pip_y = 192.0, ce.WORLD_H - 155.0
        pip_dir, pip_brow, pip_mouth, pip_look_x, pip_blink = -1.0, "none", "grin", 0.4, 0.0
        if 3.7 <= t < 5.6:
            pip_brow, pip_mouth = "worried", "o_shock"
        elif 5.6 <= t < 8.65:
            # Bouncing off Bubba's round belly twice to reach the ceiling patty!
            if t < 6.45:
                u = (t - 5.6) / 0.85
                pip_x = 192.0 * (1.0 - u) + 148.0 * u
                pip_y = (ce.WORLD_H - 155.0) * (1.0 - u) + (bub_y - 26.0) * u
            elif t < 7.85:
                u = (t - 6.45) / 1.40
                pip_x = 148.0
                pip_y = (bub_y - 26.0) - math.sin(u * math.pi) * 140.0
            else:
                u = (t - 7.85) / 0.80
                pip_x = 148.0 + u * 14.0
                pip_y = (bub_y - 26.0) - math.sin(u * math.pi * 0.55) * (bub_y - 26.0 - (ce.WATER_Y + 26.0))
            pip_mouth = "open"
        elif t < 13.7:
            u = ce.clamp01((t - 8.65) / 1.4)
            pip_x = 162.0 - u * 44.0
            pip_y = (ce.WATER_Y + 26.0) * (1.0 - u) + (ce.WORLD_H - 220.0) * u
            pip_dir = 1.0
            pip_brow = "worried" if t < 12.5 else "none"
            pip_mouth = "o_shock" if t < 12.5 else "flat"
        else:
            pip_x, pip_y = 118.0, ce.WORLD_H - 220.0 + math.sin(t * 2.0) * 5.0
            pip_dir = 1.0
            pip_look_x = 0.0
            pip_mouth = "grin" if t < 15.5 else "flat"
            if 16.62 <= t <= 16.78:
                pip_blink = 1.0

        ce.draw_comic_fish(d, pip_x, pip_y, facing=pip_dir, swim_phase=t * 6.0, style="pip", brow=pip_brow, mouth=pip_mouth, look_x=pip_look_x, blink=pip_blink)
        ce.draw_chef_hat(d, pip_x, pip_y, facing=pip_dir, scale=1.0)

        ce.draw_emote(od, pip_x, pip_y - 38, "?", ce.pop_scale(t, 4.20, 5.4), t)
        ce.draw_emote(od, clack_x, clack_y - 42, "anger", ce.pop_scale(t, 10.0, 12.3), t)
        ce.draw_emote(od, clack_x, clack_y - 42, "spark", ce.pop_scale(t, 13.75, 16.4), t)
        return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")

    return dur, f, frame_fn, {"ep03_belly_bounce": 7.15, "ep03_clack_yum": 14.30}


# ---------------------------------------------------------------------------
# EPISODE 04 — Jellyfish Trampoline (SpongeBob Jellyfish Fields Pinball!)
# ---------------------------------------------------------------------------
def build_ep04():
    dur = 18.0
    f = ce.FoleyTimeline(dur, seed=7404)
    f.pop_alert(1.65, pitch=700.0, pan=-0.25, amp=0.26)
    f.boing_spring(3.45, base_f=220.0, pan=0.0, amp=0.38)      # Pip happy bounce!
    f.sparkle_ting(4.20, pan=0.0, amp=0.22)
    f.boing_spring(6.75, base_f=150.0, pan=0.0, amp=0.46)      # Bubba cannonball bounce!
    f.rocket_zoom(6.85, dur=0.55, amp=0.34)                    # Pip catapulted!
    f.plop(7.42, pan=-0.2, amp=0.32)                           # Hits surface!
    f.glass_bonk_boing(8.35, pan=0.68, amp=0.46)               # Pinball wall BONK!
    f.boing_spring(9.45, base_f=240.0, pan=0.0, amp=0.40)      # Lands back on Zap!
    f.zap_buzz(9.75, dur=0.45, pan=0.0, amp=0.36)              # Cute cartoon static BZZZT!
    f.dizzy_twinkles(10.50, dur=1.8, pan=0.0, amp=0.12)
    f.blink_tick(15.40, pan=0.0, amp=0.14)
    f.tiny_bubble(16.25, pitch=510.0, pan=0.0, amp=0.24)

    def frame_fn(t, d_s):
        img = ce.get_comic_stage("neighborhood")
        d = ImageDraw.Draw(img)
        ov = Image.new("RGBA", (ce.W, ce.H), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        ce.draw_stage_water(d, t, splash_x=120.0, splash_age=t - 7.42)
        ce.draw_neighborhood(d, od, t)

        # Zap the Neon-Pink Moon Jellyfish floating center stage!
        zap_x = 160.0 + (max(0.0, (t - 11.8) * 32.0))
        zap_y = 315.0 + math.sin(t * 2.2) * 10.0
        z_sq = 1.0
        for bt in (3.45, 6.75, 9.45):
            if bt <= t <= bt + 0.45:
                z_sq = 1.0 - 0.34 * math.sin(((t - bt) / 0.45) * math.pi)
        zap_flash = 9.75 <= t <= 10.25
        ce.draw_comic_jelly(d, od, zap_x, zap_y, t, squash=z_sq, zap_glow=zap_flash)

        # Bubba joins in and accidentally launches Pip!
        bub_x, bub_y = 238.0, 265.0
        bub_dir, bub_mouth = -1.0, "grin"
        if 5.2 <= t < 6.75:
            u = ce.ease_in_out((t - 5.2) / 1.55)
            bub_x = 238.0 * (1.0 - u) + 174.0 * u
            bub_y = 265.0 - math.sin(u * math.pi) * 60.0 + u * 20.0
        elif t >= 6.75:
            u = ce.clamp01((t - 6.75) / 1.8)
            bub_x = 174.0 + u * 68.0
            bub_y = 285.0 - math.sin(u * math.pi) * 58.0 + math.sin(t * 2.4) * 6.0
        ce.draw_comic_fish(d, bub_x, bub_y, facing=bub_dir, swim_phase=t * 4.5, style="bubba", mouth=bub_mouth)

        # Pip pinball journey!
        pip_x, pip_y = 84.0, 270.0
        pip_dir, pip_brow, pip_mouth, pip_look_x, pip_blink, pip_bent = 1.0, "none", "grin", 0.45, 0.0, False
        if t < 3.45:
            u = ce.ease_in_out(t / 3.45)
            pip_x = 84.0 + u * 66.0
            pip_y = 270.0 + u * 22.0
        elif t < 6.75:
            u = (t - 3.45) / 3.30
            pip_x = 150.0
            pip_y = 292.0 - abs(math.sin(u * math.pi * 2.0)) * 90.0
        elif t < 7.42:
            # Catapulted straight up to the water surface!
            u = (t - 6.75) / 0.67
            pip_x = 150.0 - u * 30.0
            pip_y = 292.0 * (1.0 - u) + (ce.WATER_Y + 14.0) * u
            pip_mouth, pip_brow = "o_shock", "worried"
        elif t < 8.35:
            # Ricochets off surface into right glass wall!
            u = (t - 7.42) / 0.93
            pip_x = 120.0 + u * (ce.WORLD_W - 144.0)
            pip_y = (ce.WATER_Y + 14.0) + u * 150.0
            pip_mouth = "o_shock"
        elif t < 9.45:
            # Bounces back onto Zap's glowing dome!
            u = (t - 8.35) / 1.10
            pip_x = (ce.WORLD_W - 24.0) * (1.0 - u) + 160.0 * u
            pip_y = (ce.WATER_Y + 164.0) + u * (290.0 - (ce.WATER_Y + 164.0))
            pip_dir = -1.0
            pip_brow = "dizzy"
        elif t < 10.35:
            # BZZZT!! Static cartoon buzz vibration!
            pip_x = 160.0 + math.sin(t * 95.0) * 6.0
            pip_y = 286.0 + math.cos(t * 85.0) * 6.0
            pip_brow, pip_mouth, pip_bent = "dizzy", "o_shock", True
            # Comic electric zigzag lines around Pip!
            for k in range(6):
                ang = k * (math.pi / 3.0) + t * 14.0
                x0, y0 = ce.px(pip_x + math.cos(ang) * 20), ce.px(pip_y + math.sin(ang) * 20)
                x1, y1 = ce.px(pip_x + math.cos(ang) * 38), ce.px(pip_y + math.sin(ang) * 38)
                od.line([(x0, y0), (x1, y1)], fill=(255, 242, 112, 245), width=5)
        else:
            pip_x = 152.0
            pip_y = 286.0 + math.sin(t * 1.6) * 4.0
            pip_dir, pip_look_x, pip_brow, pip_mouth, pip_bent = 1.0, 0.0, "squint", "flat", True
            if 15.38 <= t <= 15.54:
                pip_blink = 1.0

        ce.draw_comic_fish(d, pip_x, pip_y, facing=pip_dir, swim_phase=t * 6.0, style="pip", brow=pip_brow, mouth=pip_mouth, look_x=pip_look_x, blink=pip_blink, dizzy_t=t, bent_fin=pip_bent)
        ce.draw_bonk_shockwave(od, ce.WORLD_W - 6.0, ce.WATER_Y + 164.0, t - 8.35)
        if 10.25 <= t <= 13.0:
            ce.draw_emote(od, pip_x, pip_y - 30.0, "stars_orbit", ce.pop_scale(t, 10.25, 13.0), t)
        return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")

    return dur, f, frame_fn, {"ep04_zap_buzz": 9.95, "ep04_aftermath": 15.0}


# ---------------------------------------------------------------------------
# EPISODE 05 — The Midnight Snore (Mr. Bean Bedtime @ Teacup vs Bubba's Rock)
# ---------------------------------------------------------------------------
def build_ep05():
    dur = 19.0
    f = ce.FoleyTimeline(dur, seed=7505)
    f.blink_tick(1.40, pan=-0.45, amp=0.20)                   # Teacup lamp clicks OFF!
    f.snore_blub(2.70, dur=0.95, pan=0.0, amp=0.34)           # Giant Bubba snore 1!
    f.snore_blub(4.45, dur=0.95, pan=0.0, amp=0.38)           # Giant Bubba snore 2!
    f.pop_alert(5.55, pitch=700.0, pan=-0.45, amp=0.28)       # Pip snaps awake!
    f.tiptoe(6.80, pitch=340.0, pan=-0.20, amp=0.22)
    f.gulp(8.15, pan=0.0, amp=0.32)                           # Plugs rock with pebble!
    f.rev_up(9.20, dur=1.25, pan=0.0, amp=0.28)               # Pressure builds inside rock!!
    f.bubble_pop_big(10.50, pan=0.0, amp=0.52)                # CHAMPAGNE CORK LAUNCH!
    f.snap_clamp(11.65, pan=0.48, amp=0.36)                   # Wakes grumpy Clack!
    f.blink_tick(13.60, pan=-0.45, amp=0.20)                  # Pip back to sleep...
    f.snore_blub(14.80, dur=1.10, pan=-0.42, amp=0.42)        # PIP SNORES EVEN LOUDER!!
    f.snore_blub(16.55, dur=1.10, pan=-0.42, amp=0.44)
    f.pop_alert(15.65, pitch=420.0, pan=0.0, amp=0.28)        # Bubba peeks out "?"!

    def frame_fn(t, d_s):
        img = ce.get_comic_stage("neighborhood_night")
        d = ImageDraw.Draw(img)
        ov = Image.new("RGBA", (ce.W, ce.H), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        ce.draw_stage_water(d, t)
        vol2.draw_sky_moon_and_stars(od, 246.0, 28.0, 12.0, t, sky_bg=(7, 14, 28))
        vol2.draw_magic_fireflies(od, t, rgb=(255, 224, 138), count=10, allow_sky=True, seed=505)

        tea_light = (t < 1.40) or (5.55 <= t < 13.60)
        snoring_bubba = (2.70 <= t <= 3.70) or (4.45 <= t <= 5.45)
        pressure_build = 9.20 <= t < 10.50
        snoring_pip = (14.80 <= t <= 15.95) or (16.55 <= t <= 17.75)

        tea_shake = math.sin(t * 58.0) * 3.8 if (snoring_bubba or snoring_pip) else 0.0
        rock_shake = math.sin(t * 68.0) * (4.5 if pressure_build else 2.8) if (snoring_bubba or pressure_build or snoring_pip) else 0.0
        plug_on = 8.15 <= t < 10.50

        ce.draw_neighborhood(d, od, t, tea_light=tea_light, cafe_lit=(t >= 11.6), tea_shake=tea_shake, rock_shake=rock_shake, plug_pebble=plug_on)

        # Sonic bubble-snore rings blasting out of Bubba's rock (or Pip's Teacup at the end!)
        for st, sx, sy, col in [(2.70, 156, ce.WORLD_H - 72, (255, 206, 118)), (4.45, 156, ce.WORLD_H - 72, (255, 206, 118)), (14.80, 74, ce.WORLD_H - 96, (108, 236, 255)), (16.55, 74, ce.WORLD_H - 96, (108, 236, 255))]:
            if st <= t <= st + 1.25:
                u = (t - st) / 1.25
                rr = ce.px(12.0 + u * 88.0)
                od.ellipse((ce.px(sx) - rr, ce.px(sy) - rr, ce.px(sx) + rr, ce.px(sy) + rr), outline=(*col, int(235 * (1.0 - u))), width=5)

        # Launching cork pebble flying straight up & bonking Clack's Café!
        if 10.50 <= t <= 11.75:
            u = (t - 10.50) / 1.25
            px_p = 156.0 + u * 102.0
            py_p = (ce.WORLD_H - 74.0) - math.sin(u * math.pi) * 240.0
            od.ellipse((ce.px(px_p - 7), ce.px(py_p - 7), ce.px(px_p + 7), ce.px(py_p + 7)), fill=(92, 118, 138, 255), outline=(188, 224, 245, 255), width=3)

        # Pip stomping out to plug Bubba's rock (6.2..13.0s)
        if 6.1 <= t <= 13.1:
            if t < 8.15:
                u = ce.ease_in_out((t - 6.1) / 2.05)
                px_u = 64.0 + u * 86.0
                py_u = (ce.WORLD_H - 95.0) - math.sin(u * math.pi) * 35.0
                pdir, pbrow = 1.0, "angry"
            elif t < 10.50:
                px_u, py_u, pdir, pbrow = 122.0, ce.WORLD_H - 122.0, 1.0, "smug"
            else:
                u = ce.ease_in_out((t - 10.50) / 2.50)
                px_u = 122.0 * (1.0 - u) + 64.0 * u
                py_u = (ce.WORLD_H - 122.0) * (1.0 - u) + (ce.WORLD_H - 95.0) * u
                pdir, pbrow = -1.0, "worried"
            ce.draw_comic_fish(d, px_u, py_u, facing=pdir, swim_phase=t * 7.0, style="pip", brow=pbrow, mouth="flat")
            ce.draw_emote(od, px_u, py_u - 32, "anger", ce.pop_scale(t, 6.2, 8.0), t)

        # Clack storms onto Café roof when cork bonks his sign!
        if t >= 11.55:
            ce.draw_comic_crab(d, 258.0, ce.WORLD_H - 92.0, t, awake=True, angry=True, claw_open=0.9)
            ce.draw_emote(od, 244.0, ce.WORLD_H - 126.0, "anger", ce.pop_scale(t, 11.6, 14.2), t)

        # Bewildered Bubba peeks out above his rock when PIP starts snoring even louder!
        if t >= 15.20:
            u = ce.ease_in_out((t - 15.20) / 0.85)
            ce.draw_comic_fish(d, 156.0, (ce.WORLD_H - 85.0) - u * 48.0, facing=-1.0, swim_phase=t * 2.5, style="bubba", brow="worried", mouth="o_shock")
            ce.draw_emote(od, 156.0, ce.WORLD_H - 166.0, "?", ce.pop_scale(t, 15.65, 18.2), t)

        return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")

    return dur, f, frame_fn, {"ep05_cork_pop": 10.75, "ep05_pip_snore": 16.85}


# ---------------------------------------------------------------------------
# EPISODE 06 — The Shiny Coin (Mr. Krabs / Chaplin Supersonic Coin Chase!)
# ---------------------------------------------------------------------------
def build_ep06():
    dur = 18.0
    f = ce.FoleyTimeline(dur, seed=7606)
    f.coin_clink(0.95, pan=0.45, amp=0.34)
    f.pop_alert(1.35, pitch=860.0, pan=0.48, amp=0.30)       # Clack spots coin!
    f.boing_spring(3.15, base_f=220.0, pan=-0.10, amp=0.32)  # Pip kicks coin!
    f.coin_clink(4.40, pan=-0.35, amp=0.30)
    f.rocket_zoom(4.60, dur=0.75, amp=0.32)                  # Supersonic Clack chase!
    f.glass_bonk_boing(6.85, pan=-0.65, amp=0.44)            # Clack dives & bonks left glass!
    f.coin_clink(8.90, pan=-0.42, amp=0.32)                  # Coin lands on Teacup chimney!
    f.tiptoe(11.20, pitch=380.0, pan=-0.20, amp=0.22)        # Pip gently brings coin back
    f.coin_clink(13.25, pan=0.30, amp=0.30)
    f.sparkle_ting(13.85, pan=0.40, amp=0.28)                # Clack hugs coin blissfully!
    f.snap_clamp(15.65, pan=0.45, amp=0.34)                  # Snaps Café door shut!

    def frame_fn(t, d_s):
        img = ce.get_comic_stage("neighborhood")
        d = ImageDraw.Draw(img)
        ov = Image.new("RGBA", (ce.W, ce.H), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        ce.draw_stage_water(d, t)
        ce.draw_neighborhood(d, od, t)

        # Coin trajectory across the entire neighborhood!
        coin_show = t < 15.65
        if t < 3.15:
            u = ce.clamp01(t / 3.15)
            cx_u, cy_u = 250.0 - u * 110.0, ce.WORLD_H - 52.0 - abs(math.sin(u * math.pi * 3.0)) * 24.0
        elif t < 8.90:
            # Wild bouncing pinball coin across the tank!
            u = (t - 3.15) / 5.75
            cx_u = 140.0 - math.sin(u * math.pi * 1.5) * 95.0 - u * 62.0
            cx_u = max(46.0, min(275.0, cx_u))
            cy_u = 240.0 + math.sin(u * math.pi * 4.0) * 90.0
        elif t < 10.6:
            cx_u, cy_u = 76.0, ce.WORLD_H - 98.0  # Perched on Pip's Teacup chimney!
        elif t < 13.25:
            u = ce.ease_in_out((t - 10.6) / 2.65)
            cx_u = 76.0 * (1.0 - u) + 216.0 * u
            cy_u = (ce.WORLD_H - 98.0) * (1.0 - u) + (ce.WORLD_H - 110.0) * u
        else:
            cx_u, cy_u = 228.0 + max(0.0, (t - 14.5) * 26.0), ce.WORLD_H - 92.0
        if coin_show:
            ce.draw_shiny_coin(od, cx_u, cy_u, spin=t * 9.0)

        # Bubba innocently watching the chaos
        ce.draw_comic_fish(d, 162.0, 210.0 + math.sin(t * 1.8) * 6.0, facing=-1.0 if cx_u < 162 else 1.0, swim_phase=t * 3.5, style="bubba", mouth="o_shock" if 4.5 <= t <= 9.0 else "grin")

        # Pip playfully kicks coin then generously returns it!
        if t < 9.5:
            pip_x = 128.0 - max(0.0, (t - 3.5) * 12.0)
            pip_y = ce.WORLD_H - 125.0 + math.sin(t * 3.0) * 8.0
            pip_dir = 1.0
        elif t < 13.25:
            u = ce.ease_in_out((t - 9.5) / 3.75)
            pip_x = 68.0 + u * 124.0
            pip_y = (ce.WORLD_H - 115.0) - math.sin(u * math.pi) * 28.0
            pip_dir = 1.0
        else:
            pip_x, pip_y, pip_dir = 164.0, ce.WORLD_H - 145.0, 1.0
        ce.draw_comic_fish(d, pip_x, pip_y, facing=pip_dir, swim_phase=t * 5.5, style="pip", mouth="grin", look_x=0.0 if t > 15.5 else 0.5)

        # Supersonic greedy Clack chasing the coin!
        if t < 4.5:
            clack_x, clack_y, scut = 256.0, ce.WORLD_H - 52.0, 0.0
        elif t < 6.85:
            u = (t - 4.5) / 2.35
            clack_x, clack_y, scut = 256.0 - u * 234.0, ce.WORLD_H - 52.0, t * 34.0
        elif t < 13.25:
            u = ce.ease_in_out((t - 6.85) / 5.0)
            clack_x, clack_y, scut = 22.0 + u * 204.0, ce.WORLD_H - 52.0, t * 14.0
        else:
            clack_x = 226.0 + max(0.0, (t - 14.5) * 26.0)
            clack_y, scut = ce.WORLD_H - 52.0, t * 18.0 if t > 14.5 else 0.0
        if t < 16.0:
            ce.draw_comic_crab(d, clack_x, clack_y, t, awake=True, angry=(4.0 <= t < 13.2), claw_open=0.9 if t < 13.2 else 0.1, scuttle_phase=scut)
        ce.draw_emote(od, clack_x, clack_y - 34, "spark", ce.pop_scale(t, 1.35, 3.0) + ce.pop_scale(t, 13.7, 15.5), t)
        ce.draw_bonk_shockwave(od, 6.0, ce.WORLD_H - 52.0, t - 6.85)
        return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")

    return dur, f, frame_fn, {"ep06_clack_chase": 5.80, "ep06_coin_hug": 14.15}


# ---------------------------------------------------------------------------
# EPISODE 07 — The Window Cleaner (Mr. Bean vs Swipe the Deadpan Janitor Fish!)
# ---------------------------------------------------------------------------
def build_ep07():
    dur = 18.0
    f = ce.FoleyTimeline(dur, seed=7707)
    f.plop(0.95, pan=0.0, amp=0.30)                           # Smudge lands on glass!
    f.pop_alert(1.60, pitch=660.0, pan=-0.25, amp=0.26)
    f.puff(3.45, pan=0.0, amp=0.26)                           # Pip smears it BIGGER!
    f.gulp(6.15, pan=0.10, amp=0.30)                          # Bubba licks glass!
    f.squeak_wipe(9.65, pan=0.0, amp=0.30)                    # Swipe cleans spotless!
    f.squeak_wipe(10.65, pan=0.0, amp=0.30)
    f.sparkle_ting(11.35, pan=0.0, amp=0.28)                  # Sparkle clean!
    f.blink_tick(12.85, pan=0.0, amp=0.14)                    # Swipe unimpressed glare!
    f.plop(15.65, pan=-0.10, amp=0.32)                        # Pip & Bubba press noses back!
    f.plop(15.85, pan=0.10, amp=0.32)

    def frame_fn(t, d_s):
        img = ce.get_comic_stage("neighborhood")
        d = ImageDraw.Draw(img)
        ov = Image.new("RGBA", (ce.W, ce.H), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        ce.draw_stage_water(d, t)
        ce.draw_neighborhood(d, od, t)

        # Smudge on front glass (grows bigger from Pip & Bubba, wiped spotless by Swipe!)
        smudge_a = 1.0
        smudge_r = 16.0
        if t < 0.95:
            smudge_a = 0.0
        elif t < 3.45:
            smudge_r = 16.0
        elif t < 6.15:
            smudge_r = 32.0  # Pip smeared it twice as big!
        elif t < 10.65:
            smudge_r = 46.0  # Bubba left a huge silly smudge!
            if t >= 9.65:
                smudge_a = max(0.0, 1.0 - (t - 9.65) / 1.0)
        else:
            smudge_a = 0.0
        if smudge_a > 0.02:
            sx, sy = ce.px(160.0), ce.px(250.0)
            rr = ce.px(smudge_r)
            od.ellipse((sx - rr, sy - rr * 0.72, sx + rr, sy + rr * 0.72), fill=(52, 74, 86, int(180 * smudge_a)), outline=(112, 152, 174, int(190 * smudge_a)), width=3)

        # Pip & Bubba making it worse then pressing noses back onto clean glass!
        pip_x, pip_y, pip_dir = 84.0, 250.0, 1.0
        bub_x, bub_y, bub_dir = 236.0, 256.0, -1.0
        pip_mouth, bub_mouth = "flat", "grin"
        if 2.6 <= t < 4.5:
            pip_x = 84.0 + math.sin(((t - 2.6) / 1.9) * math.pi) * 68.0
            pip_mouth = "open"
        elif 5.2 <= t < 7.2:
            bub_x = 236.0 - math.sin(((t - 5.2) / 2.0) * math.pi) * 66.0
            bub_mouth = "open"
        elif t >= 15.1:
            u = ce.ease_in_out((t - 15.1) / 0.65)
            pip_x = 84.0 + u * 52.0
            bub_x = 236.0 - u * 50.0
            pip_mouth, bub_mouth = "o_shock", "o_shock"
        ce.draw_comic_fish(d, pip_x, pip_y, facing=pip_dir, swim_phase=t * 5.0, style="pip", mouth=pip_mouth, look_x=0.0 if t >= 15.6 else 0.5)
        ce.draw_comic_fish(d, bub_x, bub_y, facing=bub_dir, swim_phase=t * 3.5, style="bubba", mouth=bub_mouth, look_x=0.0 if t >= 15.6 else 0.5)

        # Deadpan SWIPE the Janitor Fish glides up center glass, cleans effortlessly, stares!
        if 8.2 <= t <= 14.8:
            if t < 11.4:
                u = ce.ease_in_out((t - 8.2) / 3.2)
                sy_u = 430.0 - u * 210.0
                stare = False
            elif t < 13.4:
                sy_u = 220.0
                stare = True  # Unimpressed Squidward stare straight at viewer!
            else:
                u = (t - 13.4) / 1.4
                sy_u = 220.0 - u * 160.0
                stare = False
            ce.draw_comic_janitor(d, 160.0, sy_u, angle_deg=-90.0, phase=t * 8.0, stare_viewer=stare)

        ce.draw_emote(od, 160.0, 222.0, "spark", ce.pop_scale(t, 11.3, 12.6), t)
        # Cute smudge rings left behind when Pip & Bubba press their noses back onto the clean glass!
        if t >= 15.70:
            for nx in (146.0, 174.0):
                od.ellipse((ce.px(nx - 8), ce.px(244), ce.px(nx + 8), ce.px(260)), outline=(176, 232, 248, 210), width=3)
        return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")

    return dur, f, frame_fn, {"ep07_swipe_glare": 12.65, "ep07_nose_press": 16.40}


# ---------------------------------------------------------------------------
# EPISODE 08 — Bubble Balloon (SpongeBob Bubblestand @ Pip's Teacup Yard!)
# ---------------------------------------------------------------------------
def build_ep08():
    dur = 19.0
    f = ce.FoleyTimeline(dur, seed=7808)
    f.tiny_bubble(2.10, pitch=560.0, pan=-0.25, amp=0.24)     # Tiny sad bubble
    f.pop_alert(4.65, pitch=380.0, pan=-0.20, amp=0.28)       # Goofy square bubble!
    f.rev_up(6.60, dur=1.20, pan=-0.25, amp=0.24)             # Pip inhales huge!
    f.puff(7.85, pan=-0.10, amp=0.38)                         # MASSIVE bubble swallows Bubba!
    f.water_whistle_drop(8.20, dur=2.6, f_start=320.0, f_end=760.0, pan=0.10, amp=0.14)  # Rising balloon!
    f.rocket_zoom(11.30, dur=0.55, amp=0.30)                  # Pip leaps to rescue!
    f.bubble_pop_big(11.95, pan=0.15, amp=0.52)               # MEGA POP!
    f.water_whistle_drop(12.10, dur=1.6, f_start=700.0, f_end=240.0, pan=0.38, amp=0.14)
    f.glass_bonk_boing(13.75, pan=0.45, amp=0.40)             # Bubba lands on Café roof!
    f.snap_clamp(14.40, pan=0.48, amp=0.36)
    f.snap_clamp(14.58, pan=0.48, amp=0.36)

    def frame_fn(t, d_s):
        img = ce.get_comic_stage("neighborhood")
        d = ImageDraw.Draw(img)
        ov = Image.new("RGBA", (ce.W, ce.H), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        ce.draw_stage_water(d, t)
        ce.draw_neighborhood(d, od, t)

        # Bubble 1 (tiny pea) & Bubble 2 (goofy square!)
        if 2.1 <= t <= 3.9:
            u = (t - 2.1) / 1.8
            ce.draw_giant_bubble(od, 118.0 + u * 25.0, 355.0 - u * 90.0, 5.5, t * 4.0)
        if 4.65 <= t <= 6.5:
            u = (t - 4.65) / 1.85
            ce.draw_giant_bubble(od, 126.0 + u * 35.0, 345.0 - u * 85.0, 14.0, t * 3.0, square=True)

        # Bubba gets trapped inside GIANT bubble balloon & floats up!
        bub_x, bub_y = 186.0, 350.0
        bub_mouth, bub_eye = "grin", 1.0
        if 7.85 <= t < 11.95:
            u = ce.ease_in_out((t - 7.85) / 4.10)
            bub_x = 186.0 + math.sin(u * 4.0) * 18.0
            bub_y = 350.0 - u * 195.0
            bub_mouth, bub_eye = "o_shock", 1.35
            ce.draw_giant_bubble(od, bub_x, bub_y, 38.0 * min(1.0, (t - 7.85) / 0.55), t * 6.0)
        elif t >= 11.95:
            u = ce.clamp01((t - 11.95) / 1.80)
            bub_x = 186.0 + u * 68.0
            bub_y = 155.0 + (u ** 1.35) * (ce.WORLD_H - 115.0 - 155.0)
            bub_mouth = "grin"
        ce.draw_comic_fish(d, bub_x, bub_y, facing=-1.0, swim_phase=t * 4.0, style="bubba", mouth=bub_mouth, eye_scale=bub_eye)

        # Pip blowing bubbles outside his Teacup House!
        pip_x, pip_y, pip_sx, pip_sy = 84.0, 355.0, 1.0, 1.0
        pip_mouth, pip_brow = "neutral", "none"
        if 6.60 <= t < 7.85:
            u = (t - 6.60) / 1.25
            pip_sx, pip_sy = 1.0 + u * 0.35, 1.0 + u * 0.42  # Puffs up huge!
            pip_mouth = "flat"
        elif 11.20 <= t < 12.20:
            u = (t - 11.20) / 1.0
            pip_x = 84.0 + math.sin(u * math.pi) * 90.0
            pip_y = 355.0 - math.sin(u * math.pi) * 195.0
            pip_mouth = "open"
        elif t >= 14.2:
            pip_brow, pip_mouth = "worried", "o_shock"
        ce.draw_comic_fish(d, pip_x, pip_y, facing=1.0, swim_phase=t * 5.0, scale_x=pip_sx, scale_y=pip_sy, style="pip", mouth=pip_mouth, brow=pip_brow)

        if t >= 13.75:
            ce.draw_comic_crab(d, 258.0, ce.WORLD_H - 52.0, t, awake=True, angry=True, claw_open=0.9)
            ce.draw_emote(od, 240.0, ce.WORLD_H - 84.0, "anger", ce.pop_scale(t, 13.8, 17.5), t)
        ce.draw_bonk_shockwave(od, bub_x, bub_y, t - 11.95)
        return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")

    return dur, f, frame_fn, {"ep08_balloon_rise": 10.60, "ep08_cafe_landing": 14.65}


# ---------------------------------------------------------------------------
# EPISODE 09 — The Turtle Bus (Running Late Mr. Bean Bus Chase!)
# ---------------------------------------------------------------------------
def build_ep09():
    dur = 18.0
    f = ce.FoleyTimeline(dur, seed=7909)
    f.sparkle_ting(3.15, pan=-0.10, amp=0.22)                 # Bubba hops calmly on!
    f.pop_alert(4.65, pitch=740.0, pan=-0.45, amp=0.30)       # Pip realizes he's LATE!
    f.rev_up(5.10, dur=0.80, pan=-0.42, amp=0.26)
    f.rocket_zoom(5.90, dur=0.75, amp=0.32)                   # Mad dash for the bus!
    f.boing_spring(8.15, base_f=195.0, pan=0.0, amp=0.40)     # Trips on pebble!
    f.glass_bonk_boing(10.10, pan=0.18, amp=0.36)             # Lands upside-down on Shelly's tail!
    f.blink_tick(13.60, pan=0.25, amp=0.14)
    f.tiny_bubble(14.50, pitch=510.0, pan=0.30, amp=0.24)

    def frame_fn(t, d_s):
        img = ce.get_comic_stage("neighborhood")
        d = ImageDraw.Draw(img)
        ov = Image.new("RGBA", (ce.W, ce.H), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        ce.draw_stage_water(d, t)
        ce.draw_neighborhood(d, od, t)

        # Shelly the Sea Turtle cruising steadily across the street like a city bus!
        tx = -36.0 + (t / dur) * (ce.WORLD_W + 96.0)
        ty = 268.0 + math.sin(t * 1.4) * 6.0
        ce.draw_comic_turtle(d, tx, ty, facing=1.0, phase=t * 2.5)

        # Bubba calmly hops right onto Shelly's shell at t=2.8s!
        if t < 2.8:
            bub_x, bub_y = 148.0, ce.WORLD_H - 125.0
        elif t < 4.2:
            u = ce.ease_in_out((t - 2.8) / 1.4)
            bub_x = 148.0 * (1.0 - u) + tx * u
            bub_y = (ce.WORLD_H - 125.0) * (1.0 - u) + (ty - 32.0) * u
        else:
            bub_x, bub_y = tx + 4.0, ty - 34.0
        ce.draw_comic_fish(d, bub_x, bub_y, facing=1.0, swim_phase=t * 2.5, style="bubba", mouth="grin")

        # Late Pip racing out of his Teacup House to catch Shelly!
        pip_pitch, pip_brow, pip_mouth, pip_bent = 0.0, "none", "o_shock", False
        if t < 4.65:
            pip_x, pip_y = 58.0, ce.WORLD_H - 102.0
            pip_mouth = "flat"
        elif t < 8.15:
            u = (t - 4.65) / 3.50
            pip_x = 58.0 + u * (tx - 58.0 - 52.0)
            pip_y = (ce.WORLD_H - 102.0) * (1.0 - u) + (ty + 18.0) * u
            pip_brow, pip_mouth = "angry", "open"
        elif t < 10.10:
            # Wild tumbling somersault leap onto Shelly's tail!
            u = (t - 8.15) / 1.95
            pip_x = (tx - 65.0) + u * 20.0
            pip_y = (ty + 18.0) - math.sin(u * math.pi) * 85.0
            pip_pitch = u * math.pi * 3.0
            pip_brow = "dizzy"
        else:
            # Clinging upside-down to Shelly's tail riding off-screen!
            pip_x, pip_y = tx - 52.0, ty + 2.0
            pip_pitch = math.pi
            pip_brow, pip_mouth, pip_bent = "squint", "flat", True
        ce.draw_comic_fish(d, pip_x, pip_y, facing=1.0, pitch=pip_pitch, swim_phase=t * 9.0, style="pip", brow=pip_brow, mouth=pip_mouth, dizzy_t=t, bent_fin=pip_bent)
        ce.draw_emote(od, pip_x, pip_y - 34, "!", ce.pop_scale(t, 4.65, 5.65), t)
        return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")

    return dur, f, frame_fn, {"ep09_late_dash": 6.60, "ep09_tail_ride": 12.60}


# ---------------------------------------------------------------------------
# EPISODE 10 — Housewarming Party (Full Neighborhood Cast Finale!)
# ---------------------------------------------------------------------------
def build_ep10():
    dur = 20.0
    f = ce.FoleyTimeline(dur, seed=7100)
    f.tiptoe(1.80, pitch=380.0, pan=-0.25, amp=0.22)
    f.blink_tick(4.10, pan=-0.30, amp=0.26)                   # Plugs fairy lights in!
    f.zap_buzz(4.35, dur=0.65, pan=0.0, amp=0.34)             # Flickering spark!
    f.zap_buzz(5.35, dur=0.45, pan=0.45, amp=0.32)            # Spark hits Café sign!
    f.snap_clamp(6.35, pan=0.48, amp=0.38)                    # Grumpy Clack storms out!
    f.snap_clamp(6.55, pan=0.48, amp=0.38)
    f.sparkle_ting(8.20, pan=-0.25, amp=0.28)                 # ALL LIGHTS BLOOM WARMLY!
    f.sparkle_ting(8.55, pan=0.0, amp=0.28)
    f.sparkle_ting(8.90, pan=0.35, amp=0.28)
    for bt in (11.2, 12.6, 14.0, 15.8):
        f.tiny_bubble(bt, pitch=440.0 + (bt % 3) * 90.0, pan=math.sin(bt) * 0.4, amp=0.22)
    f.blink_tick(17.65, pan=0.0, amp=0.14)                    # Pip proud wink!

    def frame_fn(t, d_s):
        img = ce.get_comic_stage("neighborhood_night")
        d = ImageDraw.Draw(img)
        ov = Image.new("RGBA", (ce.W, ce.H), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        ce.draw_stage_water(d, t)
        vol2.draw_sky_moon_and_stars(od, 160.0, 26.0, 13.0, t, sky_bg=(7, 14, 28))

        lights_bloom = t >= 8.20
        flicker = (4.20 <= t <= 6.20) and (int(t * 16) % 2 == 0)
        lit_val = 1.0 if lights_bloom else (0.75 if flicker else 0.0)
        ce.draw_neighborhood(d, od, t, tea_light=(lights_bloom or flicker), cafe_lit=(lights_bloom or flicker))

        # Fairy lights strung proudly across Teacup -> Bubba's Rock -> Shell Café!
        wire_pts = [(58.0, ce.WORLD_H - 92.0), (156.0, ce.WORLD_H - 82.0), (258.0, ce.WORLD_H - 96.0)]
        ce.draw_fairy_lights(od, wire_pts, lit=lit_val, flicker_t=t)

        if lights_bloom:
            vol2.draw_magic_fireflies(od, t, rgb=(255, 224, 138), count=18, allow_sky=True, seed=1010)
            vol2.draw_magic_fireflies(od, t, rgb=(162, 240, 255), count=8, allow_sky=False, seed=1020)

        # Full Neighborhood Cast arrives for the glowing finale!
        # Shelly the Turtle cruising slowly overhead
        if t >= 9.0:
            sx = -40.0 + ((t - 9.0) / 11.0) * (ce.WORLD_W + 85.0)
            ce.draw_comic_turtle(d, sx, 168.0 + math.sin(t * 1.4) * 5.0, facing=1.0, phase=t * 2.2)
        # Zap the Moon Jellyfish bobbing joyfully on right
        if t >= 8.5:
            ce.draw_comic_jelly(d, od, 268.0, 256.0 + math.sin(t * 2.4) * 10.0, t)
        # Swipe the Janitor Fish watching calmly from left glass!
        if t >= 9.2:
            ce.draw_comic_janitor(d, 16.0, 265.0 + math.sin(t * 1.5) * 8.0, angle_deg=-90.0, phase=t * 4.0, stare_viewer=True)

        # Clack storms out angry (6.2..8.2), then melts into a proud happy smile!
        clack_angry = 6.20 <= t < 8.20
        ce.draw_comic_crab(d, 256.0, ce.WORLD_H - 52.0, t, awake=(t >= 6.1), angry=clack_angry, claw_open=0.85 if clack_angry else 0.35)
        ce.draw_emote(od, 244.0, ce.WORLD_H - 84.0, "anger", ce.pop_scale(t, 6.25, 8.10), t)
        ce.draw_emote(od, 256.0, ce.WORLD_H - 88.0, "spark", ce.pop_scale(t, 8.60, 11.50), t)

        # Bubba bobbing happily center-right!
        ce.draw_comic_fish(d, 198.0, 315.0 + math.sin(t * 2.2) * 8.0, facing=-1.0, swim_phase=t * 4.5, style="bubba", mouth="grin", look_x=0.0 if t > 14.0 else 0.45)

        # Pip center-left, giving a proud warm Mr. Bean wink at the viewer to close Season 1!
        pip_x, pip_y = 114.0, 318.0 + math.sin(t * 2.6) * 7.0
        pip_blink = 1.0 if (17.60 <= t <= 17.85) else 0.0
        ce.draw_comic_fish(d, pip_x, pip_y, facing=1.0, swim_phase=t * 5.2, style="pip", mouth="grin" if lights_bloom else "worried", brow="smug" if lights_bloom else "worried", look_x=0.0 if t > 14.0 else 0.45, blink=pip_blink)
        ce.draw_emote(od, pip_x, pip_y - 34, "spark", ce.pop_scale(t, 8.25, 11.20), t)

        return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")

    return dur, f, frame_fn, {"ep10_spark_fail": 6.60, "ep10_party_finale": 14.80}


BUILDERS = {
    2: build_ep02,
    3: build_ep03,
    4: build_ep04,
    5: build_ep05,
    6: build_ep06,
    7: build_ep07,
    8: build_ep08,
    9: build_ep09,
    10: build_ep10,
}


def render_episode(ep_num: int):
    dur, foley, frame_fn, preview_beats = BUILDERS[ep_num]()
    filename = f"Tank Mates - Episode {ep_num:02d}.mp4"
    mp4_path, size = ce.encode_comic_episode(
        OUT_DIR, filename, f"EP {ep_num:02d}", dur, frame_fn, foley, preview_beats
    )
    return ep_num, mp4_path.name, size


def main():
    eps = [int(a) for a in sys.argv[1:]] if len(sys.argv) > 1 else list(range(2, 11))
    print(f"Rendering Tank Mates Pilot Episodes {eps} (Pure Silent Physical Comedy — Zero Speech Bubbles, Zero Music)...")
    with concurrent.futures.ProcessPoolExecutor(max_workers=5) as ex:
        futs = [ex.submit(render_episode, ep) for ep in eps]
        for fut in concurrent.futures.as_completed(futs):
            ep_num, name, size = fut.result()
            print(f"  [OK] Ep {ep_num:02d} ({EPISODE_TITLES[ep_num]}): {name} ({size / 1024:.0f} KB)")
    print("All requested Tank Mates episodes rendered cleanly.")


if __name__ == "__main__":
    main()
