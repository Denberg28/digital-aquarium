# Pixel Pond — *TANK MATES* (Silent Physical Comedy Template)

**Zero Text Narration · Zero Background Music · 100% Universal Visual Slapstick**

Inspired by *Mr. Bean*, *Charlie Chaplin*, *The Three Stooges*, and *Pixar's Luxo Jr.*, **Tank Mates** is a repeatable 18–22 second silent comedy format built on pure movement, squash-and-stretch anticipation, expressive mobile-pupil eye-acting, zero-word beat icons (`!`, `?`, `✨`, `💢`, orbiting dizzy stars), and crisp physical cartoon foley.

### Recurring Cast (Instant 0.5-Second Silhouette Recognition)
- **PIP** *(Small Cyan Sleek Fish — Mr. Bean / Chaplin)*: Hyper-clever schemer with expressive shifting pupils and suspicious squint brows. Always overthinks the simplest goal — and always suffers the consequences.
- **BUBBA** *(Big Round Golden Discus — Curly / Gentle Giant)*: Slow blinks, massive appetite, effortlessly gets what Pip was scheming for without trying.
- **CLACK** *(Grumpy Red Bottom Crab — Moe / Landlord)*: Just wants peace on his rock. Snaps awake with angry V-brows (`CLACK-CLACK!`) whenever chaos lands on his head.

---

### The Repeatable 6-Beat Template Formula (`comic_engine.py`)
1. **Beat 1 — The Visual Hook (`0–2s`)**: A single glowing prop enters center stage → twin `!` shock pops.
2. **Beat 2 — Try 1: The Sneaky Scheme (`2–6s`)**: Mr. Bean tip-toe stealth → ruined effortlessly by accident (`?`).
3. **Beat 3 — Try 2: The "Clever" Trick (`6–9.5s`)**: Lightbulb sparkle (`✨`) → cheeky distraction gag.
4. **Beat 4 — Try 3: All-In Slapstick Disaster (`9.5–13.5s`)**: Squash wind-up (`rev_up`) → Mach-5 launch → Three Stooges **BONK** + dizzy spiral eyes & orbiting stars.
5. **Beat 5 — Effortless Deadpan Payoff (`13.5–17s`)**: Bubba casually wins without trying; a tiny leftover hits Clack the Crab.
6. **Beat 6 — 4th-Wall Mr. Bean Button (`17–20s`)**: Beat-up Pip stares straight into the camera, blinks twice (*blink... blink...*), and lets out one tiny defeated bubble (*...bloop.*).

---

### Sample Pilots Included
- [`Tank Mates - Episode 01.mp4`](Tank%20Mates%20-%20Episode%2001.mp4) — **The Last Pellet** (`20s`, `1080×1920`, 30 FPS — pure silent slapstick, zero text, zero music)
- [`Tank Mates - Episode 02.mp4`](Tank%20Mates%20-%20Episode%2002.mp4) — **Do Fish Get Thirsty?** (`19s`, `1080×1920`, 30 FPS — **Innocent Speech-Bubble Comedy**, Peanuts / Calvin & Hobbes / Mr. Bean style, character-pitched bubble pops, zero music)
- Reusable template engine: [`comic_engine.py`](comic_engine.py) (`draw_comic_fish`, `draw_comic_crab`, `draw_speech_bubble`, `draw_emote`, `FoleyTimeline`)
- Episode scripts: [`episode_01_the_last_pellet.py`](episode_01_the_last_pellet.py), [`episode_02_do_fish_get_thirsty.py`](episode_02_do_fish_get_thirsty.py)

```bash
python3 reels/tank_mates/episode_01_the_last_pellet.py
python3 reels/tank_mates/episode_02_do_fish_get_thirsty.py
```
