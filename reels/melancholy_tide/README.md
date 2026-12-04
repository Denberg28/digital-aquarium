# Pixel Pond — The Melancholy Tide (`episode_01.mp4` – `episode_10.mp4`)

A contemplative 10-episode sequential vertical series (**`1080×1920`, 9:16, 30 FPS, H.264 `yuv420p` + 44.1 kHz stereo AAC**) set inside **Pixel Pond's** pure `#000000` OLED nocturnal world — drifting with warm golden and moonlit-silver **fireflies**, crescent-moon waters, and solitary unhurried life.

> **Reflection Thread**:
> *"Socrates says the unexamined life is not worth living. I'd say the unlived life is not worth examining. But of course, no life goes unlived if we are paying attention. I still find the fact of existence unbelievable, and my own existence more unbelievable yet. I remind myself of that when things aren't going so great. My guess is our imagination doesn't believe in death. I say that because writing seems to me one way our imagination defies our inevitable extinction. Whatever made me dive from the height of the slabs then, before I read my book, makes me want to write now."*

## Audio Design — Strictly Zero Background Music
- **Pure Stereo Ocean Waves Only**: Synthesized organically across three spatial coastal bands:
  - **Abyssal Rolling Swell** (`30–135 Hz`): Warm, slow, enveloping deep-sea tidal breath with asymmetrical stereo phase drift.
  - **Receding Shoreline Foam Wash** (`140–540 Hz`): Gentle cresting and exhaling shore tide.
  - **Coastal Night Mist & Water Droplets** (`550–1850 Hz` + soft acoustic pond ripples): Delicate ASMR water presence, plus optional gentle **midnight rain** on dark water in **Episode 06**.
- **Zero Melodic Instruments**: No piano, no chords, no synth pads — only ocean waves, rain, fireflies, and quiet contemplation.
- **Seamless Episode Transitions**: Every episode opens with a `0.95 s` OLED fade-in + matte `PIXEL POND • EP XX / 10` header pill and closes with a `1.15 s` fade-to-black + `1.60 s` ocean-breath fade-out.

## Complete 10-Episode Storyboard

| Ep | Preview | File | Dur | Biome & Soundscape | Episode Title & Reflection Line |
|---:|:---:|---|---:|---|---|
| **01** | <img src="previews/episode_01.jpg" width="90" alt="Ep 01"> | [`episode_01.mp4`](episode_01.mp4) | `18s` | Abyssal • *Deep Ocean Swell* | **The Examined Silence** — *"Socrates says the unexamined life is not worth living."* |
| **02** | <img src="previews/episode_02.jpg" width="90" alt="Ep 02"> | [`episode_02.mp4`](episode_02.mp4) | `18s` | Iwagumi • *Slow Tide & Droplets* | **The Unlived Life** — *"I'd say the unlived life is not worth examining."* |
| **03** | <img src="previews/episode_03.jpg" width="90" alt="Ep 03"> | [`episode_03.mp4`](episode_03.mp4) | `18s` | Bamboo • *Night Tide & Fireflies* | **Paying Attention** — *"But of course, no life goes unlived if we are paying attention."* |
| **04** | <img src="previews/episode_04.jpg" width="90" alt="Ep 04"> | [`episode_04.mp4`](episode_04.mp4) | `18s` | Abyssal • *Abyssal Swell & Moon Jelly* | **Fact of Existence** — *"I still find the fact of existence unbelievable..."* |
| **05** | <img src="previews/episode_05.jpg" width="90" alt="Ep 05"> | [`episode_05.mp4`](episode_05.mp4) | `20s` | Zen Koi • *Lantern Tide* | **More Unbelievable Yet** — *"...and my own existence more unbelievable yet."* |
| **06** | <img src="previews/episode_06.jpg" width="90" alt="Ep 06"> | [`episode_06.mp4`](episode_06.mp4) | `20s` | Amazon • *Ocean Waves + Midnight Rain* | **Heavy Nights** — *"I remind myself of that when things aren't going so great."* |
| **07** | <img src="previews/episode_07.jpg" width="90" alt="Ep 07"> | [`episode_07.mp4`](episode_07.mp4) | `18s` | Abyssal • *Deep Lantern Swell* | **Refusing the Dark** — *"My guess is our imagination doesn't believe in death."* |
| **08** | <img src="previews/episode_08.jpg" width="90" alt="Ep 08"> | [`episode_08.mp4`](episode_08.mp4) | `20s` | Iwagumi • *Bottle Tide + Quill Doodle* | **Defying Extinction** — *"I say that because writing seems to me one way our imagination defies our inevitable extinction."* |
| **09** | <img src="previews/episode_09.jpg" width="90" alt="Ep 09"> | [`episode_09.mp4`](episode_09.mp4) | `20s` | Coral • *Rolling Surge & Paper Boat* | **The Height of the Slabs** — *"Whatever made me dive from the height of the slabs then, before I read my book..."* |
| **10** | <img src="previews/episode_10.jpg" width="90" alt="Ep 10"> | [`episode_10.mp4`](episode_10.mp4) | `22s` | Zen Koi • *Dawn Tide Finale* | **Makes Me Want to Write Now (Finale)** — *"...makes me want to write now."* |

## Posting Strategy (YouTube Shorts & Facebook Reels)
- **Playlist / Series Name**: `Pixel Pond: The Melancholy Tide (10-Part Nocturne)`
- **Suggested Title Template**: `The Melancholy Tide • Ep XX/10 — <Episode Title> 🌊✨ #shorts #pixelpond`
- **Suggested Caption**:
  > No music. Just ocean waves, fireflies, and a quiet thought for midnight. 🌊✨
  > Watch all 10 parts in order in the *The Melancholy Tide* playlist.
- **Hashtag Set**: `#PixelPond #MelancholyTide #OceanWaves #Fireflies #NoMusic #Philosophy #MidnightThoughts #Writing #CalmSounds #OLEDAesthetic`

## Regenerating Episodes

```bash
# Regenerate all 10 episodes
python3 reels/melancholy_tide/generate_melancholy_tide.py reels/melancholy_tide

# Or regenerate specific episodes only (e.g., 6 and 8)
python3 reels/melancholy_tide/generate_melancholy_tide.py reels/melancholy_tide 6 8
```
