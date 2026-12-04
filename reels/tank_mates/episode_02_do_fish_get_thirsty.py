#!/usr/bin/env python3
"""
TANK MATES — Sample Episode 02: "Do Fish Get Thirsty?" (Innocent Speech-Bubble Comedy)
Output: reels/tank_mates/Tank Mates - Episode 02.mp4
Format: 1080x1920 (9:16), 30 FPS, H.264 + 44.1 kHz stereo AAC

Zero Background Music · Wholesome Peanuts / Calvin & Hobbes / Mr. Bean Innocent Humor
Combines crisp OLED comic-strip speech bubbles, character-pitched bubble-mumble pops,
and expressive physical eye-acting between Pip, Bubba, and Clack.
"""

import math
from pathlib import Path
from PIL import Image, ImageDraw

import comic_engine as ce

OUT_DIR = Path(__file__).resolve().parent
DUR = 19.0


def build_foley():
    f = ce.FoleyTimeline(DUR, seed=7202)

    # Beat 1: Pip -> "Hey Bubba..." / Bubba -> "Yeah?"
    f.speech_pop(0.72, speaker="pip", syllables=2, pan=-0.32, amp=0.22)
    f.speech_pop(2.15, speaker="bubba", syllables=1, pan=0.32, amp=0.24)

    # Beat 2: Pip -> "Do fish get thirsty?" + awkward double-blink silence!
    f.speech_pop(3.72, speaker="pip", syllables=3, pan=-0.30, amp=0.24)
    f.blink_tick(6.48, pan=-0.28, amp=0.13)
    f.blink_tick(6.50, pan=0.28, amp=0.13)
    f.tiny_bubble(6.88, pitch=410.0, pan=0.30, amp=0.18)  # Tiny thinking bubble!
    f.blink_tick(7.05, pan=-0.28, amp=0.13)
    f.blink_tick(7.07, pan=0.28, amp=0.13)

    # Beat 3: Bubba -> "Wait." -> WIDE-EYED "ARE WE FLYING?!"
    f.speech_pop(7.42, speaker="bubba", syllables=1, pan=0.30, amp=0.24)
    f.pop_alert(8.75, pitch=520.0, pan=0.30, amp=0.28)
    f.speech_pop(8.85, speaker="bubba", syllables=3, pan=0.30, amp=0.28)

    # Beat 4: Pip flaps up (surface boop!) -> points down at Clack -> "Then what is HE doing?!"
    f.plop(10.82, pan=-0.22, amp=0.24)
    f.speech_pop(11.25, speaker="pip", syllables=3, pan=-0.24, amp=0.24)

    # Beat 5: Clack snaps awake -> "Walking." / "Go to bed."
    f.speech_pop(13.80, speaker="clack", syllables=1, pan=0.45, amp=0.30)
    f.speech_pop(15.05, speaker="clack", syllables=2, pan=0.45, amp=0.30)

    # Beat 6: Synchronized 4th-wall blink + Bubba's innocent thought bubble "...still thirsty though."
    f.blink_tick(17.02, pan=-0.22, amp=0.14)
    f.blink_tick(17.04, pan=0.22, amp=0.14)
    f.tiny_bubble(17.32, pitch=350.0, pan=0.25, amp=0.20)
    f.tiny_bubble(18.28, pitch=490.0, pan=0.25, amp=0.22)

    return f


def render_frame(t: float, dur: float):
    img = ce.get_comic_stage("classic_pond")
    d = ImageDraw.Draw(img)
    ce.draw_stage_water(d, t, splash_x=110.0, splash_age=t - 10.82)

    ov = Image.new("RGBA", (ce.W, ce.H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)

    # =========================================================================
    # 1. CLACK THE CRAB (Just wants to sleep on his rock!)
    # =========================================================================
    crab_x, crab_y = 256.0, ce.WORLD_H - 80.0
    crab_awake = 13.72 <= t <= 16.45
    crab_angry = 13.75 <= t <= 16.35
    claw_open = 0.22
    if (13.75 <= t <= 14.08) or (15.02 <= t <= 15.42):
        claw_open = 0.92 if (int(t * 14) % 2 == 0) else 0.08

    ce.draw_comic_crab(d, crab_x, crab_y, t, awake=crab_awake, angry=crab_angry, claw_open=claw_open, scuttle_phase=0.0)
    if not crab_awake:
        ce.draw_emote(od, crab_x + 12.0, crab_y - 24.0, "zzz", 1.0, t)
    else:
        ce.draw_emote(od, crab_x - 18.0, crab_y - 34.0, "anger", ce.pop_scale(t, 13.75, 16.25), t)

    # =========================================================================
    # 2. PIP (Earnest, innocent overthinker on left)
    # =========================================================================
    pip_x, pip_y = 92.0, ce.WATER_Y + 210.0
    pip_dir = 1.0
    pip_pitch = 0.0
    pip_sx, pip_sy = 1.0, 1.0
    pip_look_x, pip_look_y = 0.45, 0.0
    pip_eye = 1.0
    pip_blink = 0.0
    pip_brow = "none"
    pip_mouth = "neutral"
    pip_swim = t * 4.5

    if t < 3.65:
        pip_y += math.sin(t * 1.9) * 6.0
        pip_mouth = "open" if (0.72 <= t <= 1.25) else "neutral"
    elif t < 6.25:
        # Super serious shower-thought face!
        pip_x = 104.0
        pip_y = ce.WATER_Y + 210.0 + math.sin(t * 1.5) * 4.0
        pip_brow = "worried"
        pip_mouth = "open" if (3.72 <= t <= 4.35) else "flat"
        pip_look_x = 0.55
    elif t < 8.75:
        # Deadpan silence stare & synchronized double-blink!
        pip_x, pip_y = 104.0, ce.WATER_Y + 210.0
        pip_mouth = "flat"
        pip_look_x = 0.35
        if (6.45 <= t <= 6.60) or (7.02 <= t <= 7.17):
            pip_blink = 1.0
    elif t < 10.25:
        # Gasps in shock at Bubba's "ARE WE FLYING?!" realization!
        pip_x, pip_y = 104.0, ce.WATER_Y + 204.0
        pip_eye = 1.35
        pip_mouth = "o_shock"
        pip_look_x = 0.55
    elif t < 11.20:
        # Tests "flying" by excitedly flapping up and gently booping the water surface!
        u = ce.clamp01((t - 10.25) / 0.95)
        arc = math.sin(u * math.pi)
        pip_x = 104.0 + u * 8.0
        pip_y = (ce.WATER_Y + 204.0) - arc * 168.0
        pip_pitch = -0.35 if u < 0.5 else 0.25
        pip_swim = t * 18.0
        pip_mouth = "open"
        pip_eye = 1.22
    elif t < 13.75:
        # Looks straight down at sleeping Clack on his rock!
        u = ce.ease_in_out((t - 11.20) / 0.65)
        pip_x = 112.0 + u * 16.0
        pip_y = (ce.WATER_Y + 204.0) + u * 56.0
        pip_pitch = 0.30
        pip_look_x, pip_look_y = 0.55, 0.70
        pip_brow = "worried"
        pip_mouth = "open" if (11.25 <= t <= 11.95) else "o_shock"
    elif t < 16.45:
        # Sheepishly floats back up a bit while Clack scolds them!
        u = ce.ease_in_out((t - 13.75) / 0.9)
        pip_x = 128.0 - u * 24.0
        pip_y = (ce.WATER_Y + 260.0) - u * 45.0
        pip_pitch = 0.14 * (1.0 - u)
        pip_look_x, pip_look_y = 0.45, 0.55
        pip_brow = "worried"
        pip_mouth = "flat"
    else:
        # Synchronized innocent 4th-wall stare at viewer!
        pip_x = 104.0
        pip_y = ce.WATER_Y + 215.0 + math.sin(t * 1.4) * 4.0
        pip_look_x, pip_look_y = 0.0, 0.0
        pip_mouth = "flat"
        if 16.98 <= t <= 17.15:
            pip_blink = 1.0

    # =========================================================================
    # 3. BUBBA (Big lovable literal thinker on right)
    # =========================================================================
    bub_x, bub_y = 228.0, ce.WATER_Y + 212.0
    bub_dir = -1.0
    bub_pitch = 0.0
    bub_sx, bub_sy = 1.0, 1.0
    bub_look_x, bub_look_y = 0.45, 0.0
    bub_eye = 1.0
    bub_blink = 0.0
    bub_brow = "none"
    bub_mouth = "neutral"
    bub_swim = t * 3.4

    if t < 3.65:
        bub_y += math.sin(t * 1.3 + 0.8) * 6.0
        bub_mouth = "open" if (2.15 <= t <= 2.55) else "grin"
        if 1.4 <= t <= 1.56:
            bub_blink = 1.0
    elif t < 6.25:
        bub_y += math.sin(t * 1.3 + 0.8) * 5.0
        bub_look_x = 0.55
    elif t < 7.40:
        # Brain processing... deadpan synchronized double-blink + single thinking bubble!
        bub_mouth = "flat"
        bub_look_x, bub_look_y = 0.15, -0.35
        if (6.45 <= t <= 6.60) or (7.02 <= t <= 7.17):
            bub_blink = 1.0
        if 6.85 <= t <= 7.65:
            bu = ce.clamp01((t - 6.85) / 0.80)
            bx = bub_x - 8.0 + math.sin(bu * 5.0) * 3.0
            by = bub_y - 26.0 - bu * 44.0
            br = ce.px(3.5)
            od.ellipse((ce.px(bx) - br, ce.px(by) - br, ce.px(bx) + br, ce.px(by) + br), outline=(255, 232, 162, int(225 * (1.0 - bu))), width=3)
    elif t < 8.75:
        # "Wait." squinting intensely!
        bub_brow = "squint"
        bub_mouth = "flat"
        bub_look_x = 0.0
    elif t < 11.20:
        # MIND BLOWN: "ARE WE FLYING?!" floats upward in sheer awe!
        u = ce.ease_in_out((t - 8.75) / 0.65)
        bub_y = (ce.WATER_Y + 212.0) - u * 44.0 + math.sin(t * 5.0) * 4.0
        bub_sx = 1.0 + 0.08 * math.sin(t * 9.0)
        bub_sy = 1.0 - 0.06 * math.sin(t * 9.0)
        bub_eye = 1.40
        bub_mouth = "o_shock"
        bub_look_x, bub_look_y = 0.0, -0.35
        bub_swim = t * 9.5
    elif t < 13.75:
        # Drifts gently down looking at Clack too!
        u = ce.ease_in_out((t - 11.20) / 0.9)
        bub_y = (ce.WATER_Y + 168.0) + u * 52.0
        bub_look_x, bub_look_y = 0.25, 0.68
        bub_mouth = "o_shock"
    elif t < 16.45:
        # Sheepishly blinks as Clack tells them to go to bed
        bub_y = ce.WATER_Y + 220.0 + math.sin(t * 1.4) * 4.0
        bub_look_x, bub_look_y = 0.20, 0.58
        bub_brow = "worried"
        bub_mouth = "flat"
    else:
        # Synchronized innocent 4th-wall stare + tiny "...still thirsty though." bubble!
        bub_y = ce.WATER_Y + 218.0 + math.sin(t * 1.4 + 0.6) * 4.0
        bub_look_x, bub_look_y = 0.0, 0.0
        bub_mouth = "flat"
        if 16.98 <= t <= 17.15:
            bub_blink = 1.0
        if t >= 18.25:
            bu = ce.clamp01((t - 18.25) / 0.72)
            bx = bub_x - 26.0 + math.sin(bu * 6.0) * 3.0
            by = bub_y - 2.0 - bu * 46.0
            br = ce.px(3.2)
            od.ellipse((ce.px(bx) - br, ce.px(by) - br, ce.px(bx) + br, ce.px(by) + br), outline=(255, 232, 162, int(235 * (1.0 - bu * 0.5))), width=3)

    ce.draw_comic_fish(
        d, pip_x, pip_y, facing=pip_dir, pitch=pip_pitch, swim_phase=pip_swim,
        scale_x=pip_sx, scale_y=pip_sy, style="pip",
        look_x=pip_look_x, look_y=pip_look_y, eye_scale=pip_eye,
        blink=pip_blink, brow=pip_brow, mouth=pip_mouth,
    )
    ce.draw_comic_fish(
        d, bub_x, bub_y, facing=bub_dir, pitch=bub_pitch, swim_phase=bub_swim,
        scale_x=bub_sx, scale_y=bub_sy, style="bubba",
        look_x=bub_look_x, look_y=bub_look_y, eye_scale=bub_eye,
        blink=bub_blink, brow=bub_brow, mouth=bub_mouth,
    )

    # =========================================================================
    # 4. CRISP COMIC-STRIP SPEECH & THOUGHT BUBBLES (Zero Narration!)
    # =========================================================================
    # Beat 1
    ce.draw_speech_bubble(od, pip_x + 10, pip_y, "Hey Bubba...", ce.pop_scale(t, 0.68, 2.35), speaker="pip", offset_x_u=14, offset_y_u=-34)
    ce.draw_speech_bubble(od, bub_x - 10, bub_y, "Yeah?", ce.pop_scale(t, 2.10, 3.55), speaker="bubba", offset_x_u=-8, offset_y_u=-44)

    # Beat 2
    ce.draw_speech_bubble(od, pip_x + 12, pip_y, "Do fish get thirsty?", ce.pop_scale(t, 3.68, 6.20), speaker="pip", offset_x_u=28, offset_y_u=-38)

    # Beat 3
    ce.draw_speech_bubble(od, bub_x - 8, bub_y, "Wait.", ce.pop_scale(t, 7.38, 8.70), speaker="bubba", offset_x_u=-10, offset_y_u=-44)
    ce.draw_emote(od, bub_x + 28, bub_y - 36, "!", ce.pop_scale(t, 8.75, 9.55), t)
    ce.draw_speech_bubble(od, bub_x - 10, bub_y, "ARE WE FLYING?!", ce.pop_scale(t, 8.80, 11.15), speaker="bubba", offset_x_u=-24, offset_y_u=-48)

    # Beat 4
    ce.draw_speech_bubble(od, pip_x + 4, pip_y, "Then what is HE doing?!", ce.pop_scale(t, 11.20, 13.70), speaker="pip", offset_x_u=-8, offset_y_u=-64)

    # Beat 5
    ce.draw_speech_bubble(od, crab_x, crab_y, "Walking.", ce.pop_scale(t, 13.78, 14.95), speaker="clack", offset_x_u=-28, offset_y_u=-44)
    ce.draw_speech_bubble(od, crab_x, crab_y, "Go to bed.", ce.pop_scale(t, 15.02, 16.52), speaker="clack", offset_x_u=-30, offset_y_u=-44)

    # Beat 6 (Innocent Thought Bubble!)
    ce.draw_speech_bubble(od, bub_x - 10, bub_y, "...still thirsty though.", ce.pop_scale(t, 17.28, 18.85), speaker="bubba", thought=True, offset_x_u=-26, offset_y_u=-48)

    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")


def main():
    print("Rendering Sample Episode 02 — 'Tank Mates - Episode 02: Do Fish Get Thirsty?' (Innocent Speech-Bubble Comedy)...")
    foley = build_foley()
    preview_beats = {
        "ep02_beat1_hey": 1.35,
        "ep02_beat2_thirsty": 4.90,
        "ep02_beat3_flying": 9.85,
        "ep02_beat4_clack_point": 12.40,
        "ep02_beat5_walking": 15.65,
        "ep02_beat6_thought": 18.10,
    }
    mp4_path, size = ce.encode_comic_episode(
        OUT_DIR,
        "Tank Mates - Episode 02.mp4",
        "EP 02",
        DUR,
        render_frame,
        foley,
        preview_beats,
    )
    print(f"  [OK] {mp4_path.name} ({size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
