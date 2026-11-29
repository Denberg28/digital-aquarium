# Digital Aquarium — Vertical Reels (YouTube Shorts & Facebook Reels)

Ready-to-upload **9:16 vertical (`1080×1920`, 30 FPS, H.264 `yuv420p`, 44.1 kHz stereo AAC 192 kbps)** promotional & ambient video samples matching Digital Aquarium's pure `#000000` OLED aesthetic, smooth non-flipping fish physics, living guests, floating Message in a Bottle + Doodle Art, and original **Deep Sleep Rhodes + Stereo Deep Sea Ocean Waves** soundtrack.

## Samples Included

| # | Preview | File | Duration | Size | Biome & Concept |
|---|:---:|---|---:|---:|---|
| 1 | <img src="previews/reel_01_bottle_story.jpg" width="110" alt="Reel 1 preview"> | [`reel_01_bottle_story.mp4`](reel_01_bottle_story.mp4) | `22s` | `2.8 MB` | **Iwagumi Nature** — Floating bottle opens into *The Lantern Keeper's Duty* |
| 2 | <img src="previews/reel_02_bottle_doodle_art.jpg" width="110" alt="Reel 2 preview"> | [`reel_02_bottle_doodle_art.mp4`](reel_02_bottle_doodle_art.mp4) | `20s` | `2.5 MB` | **Abyssal Trench** — Moon Jellyfish + animated *Moonlight on Still Water* doodle art |
| 3 | <img src="previews/reel_03_deep_sleep_2am.jpg" width="110" alt="Reel 3 preview"> | [`reel_03_deep_sleep_2am.mp4`](reel_03_deep_sleep_2am.mp4) | `24s` | `3.3 MB` | **Zen Koi Pond** — Golden Seahorse + 2 AM 4-second breathing reset + food drop |
| 4 | <img src="previews/reel_04_living_guests_showcase.jpg" width="110" alt="Reel 4 preview"> | [`reel_04_living_guests_showcase.mp4`](reel_04_living_guests_showcase.mp4) | `20s` | `2.7 MB` | **Coral Reef Lagoon** — Sea Turtle, wall-climbing Janitor Fish, Moon Jelly & Seahorse |
| 5 | <img src="previews/reel_05_six_worlds_random.jpg" width="110" alt="Reel 5 preview"> | [`reel_05_six_worlds_random.mp4`](reel_05_six_worlds_random.mp4) | `18s` | `2.6 MB` | **All 6 Biomes** — 3s each with dark crossfades + `"Comment 1-6"` hook |

## Ready-to-Paste Captions & Hashtags

### 1. Floating Bottle Short Story (`reel_01_bottle_story.mp4`)
- **YouTube Shorts Title**: `A bottle floated into my midnight aquarium... 🏮✨ #shorts #sleepmusic`
- **Facebook Reels Caption**:
  > A bottle drifted across my midnight OLED aquarium tonight… and left this note behind. 🌊🏮
  > Turn the sound on for Deep Sleep Rhodes + gentle ocean waves. Save this for someone who needs a quiet shore tonight.
  > `#DigitalAquarium #MidnightThoughts #SleepMusic #OceanWaves #CalmVibes #ShortStory #OLEDAesthetic #RelaxingSounds`
- **Pinned Comment**: `What note would you put inside a bottle for a stranger tonight? 🌊`

### 2. Floating Bottle Doodle Art (`reel_02_bottle_doodle_art.mp4`)
- **YouTube Shorts Title**: `Wait for the moon sketch inside the floating bottle 🌙✨ #shorts #doodleart`
- **Facebook Reels Caption**:
  > Wait for the sketch inside the bottle… 🌙🌊
  > Even a slender crescent moon turns the darkest ocean into a path of silver. Rendered in pure OLED black with live Deep Sleep Rhodes & deep-sea waves.
  > `#DoodleArt #Moonlight #DigitalAquarium #RelaxingArt #SleepAesthetic #DeepSea #AmbientMusic #DarkMode`
- **Pinned Comment**: `Save this for a 2 AM reset. Which doodle should float in next? 🌙`

### 3. 2 AM Deep Sleep Reset (`reel_03_deep_sleep_2am.mp4`)
- **YouTube Shorts Title**: `POV: It's 2 AM and your mind won't slow down 🌊🎹 #shorts #insomnia`
- **Facebook Reels Caption**:
  > POV: It's 2 AM and your mind won't slow down.
  > Drop your shoulders. Inhale for 4 seconds… exhale everything heavy. 🐟🌊
  > Full dark-screen OLED aquarium + Deep Sleep Rhodes + deep-sea ocean waves (link in bio / pinned comment).
  > `#SleepAid #2AMThoughts #DeepSleep #OceanSounds #RhodesPiano #AnxietyRelief #KoiPond #OLED`
- **Pinned Comment**: `Need the full 8-hour black-screen sleep stream? Watch here 👇`

### 4. Surprise Living Guests (`reel_04_living_guests_showcase.mp4`)
- **YouTube Shorts Title**: `Wait until the glass-cleaning fish climbs the wall 🐢🫧 #shorts #aquarium`
- **Facebook Reels Caption**:
  > My minimalist OLED aquarium has surprise visitors… 🐢✨
  > First a sea turtle glides past, then a wall-climbing janitor fish cleans the glass, followed by a moon jellyfish & golden seahorse.
  > `#DigitalAquarium #MinimalistTech #LiveWallpaper #OLEDWallpaper #SeaTurtle #AquariumLovers #RelaxingVisuals #IndieDev`
- **Pinned Comment**: `Which surprise guest is your favorite — Sea Turtle, Janitor Fish, Moon Jelly, or Seahorse? 🐢`

### 5. 6 Calm Worlds Showcase (`reel_05_six_worlds_random.mp4`)
- **YouTube Shorts Title**: `6 calm OLED worlds to fall asleep to — pick 1 to 6 🌊✨ #shorts #ambient`
- **Facebook Reels Caption**:
  > 6 calm OLED worlds in your pocket:
  > 1. Iwagumi Nature · 2. Zen Koi Pond · 3. Coral Reef Lagoon · 4. Mystic Bamboo Stream · 5. Abyssal Trench · 6. Amazon Blackwater
  > Which world would you sleep to tonight? Comment 1–6! 👇🌊
  > `#DigitalAquarium #SleepVibes #AmbientVisuals #OLED #LiveWallpaper #OceanWaves #LofiSleep #Calm`
- **Pinned Comment**: `Drop your number (1–6) — the top-voted world becomes our next 8-hour live sleep stream! 🌊`

## Regenerating or Customizing Reels

Requirements: Python 3, `ffmpeg`, `pillow`, `numpy`, and `fonts-liberation`.

```bash
# Regenerate all 5 reels
python3 reels/generate_reels.py reels

# Or regenerate specific reels (e.g., 1 and 4 only)
python3 reels/generate_reels.py reels 1 4
```
