package com.denberg28.digitalaquarium

// Simulation — Soul-safe collection of stories, awakening words, inspirations, motivations, messages & minimalist doodle arts
enum class BottleCategory(val label: String) {
    STORY("SHORT STORY"),
    AWAKENING("AWAKENING"),
    INSPIRATION("INSPIRATION"),
    MOTIVATION("MOTIVATION"),
    MESSAGE("SOUL MESSAGE"),
    DOODLE_ART("DOODLE ART"),
}

enum class BottleArtKind {
    NONE,
    CRESCENT_MOON_SEA,
    ORIGAMI_BOAT,
    LOTUS_BLOOM,
    MOUNTAIN_SUNRISE,
    LANTERN_DRIFT,
    WHALE_STARLIGHT,
    ZEN_CAIRN,
    COMPASS_ROSE,
}

data class BottleNote(
    val id: Int,
    val category: BottleCategory,
    val title: String,
    val body: String,
    val signature: String,
    val artKind: BottleArtKind = BottleArtKind.NONE,
)

object BottleMessageCatalog {

    val entries: List<BottleNote> = listOf(
        // --- SHORT STORIES ---
        BottleNote(
            id = 1,
            category = BottleCategory.STORY,
            title = "The Lantern Keeper's Quiet Duty",
            body = "Every dusk, an old keeper lit a single glass lantern by the pier even when no ships were due. When asked why, he smiled: 'You never know who is drifting in the dark, simply needing proof that a warm shore exists.'",
            signature = "— From a quiet pier",
        ),
        BottleNote(
            id = 2,
            category = BottleCategory.STORY,
            title = "The Paper Boat",
            body = "A child folded a tiny boat from a page of unfinished homework and set it on a rain puddle. It did not sail to another continent—it only crossed the street. Yet to the child, it proved that even fragile things can float when you let them go.",
            signature = "— After the rain",
        ),
        BottleNote(
            id = 3,
            category = BottleCategory.STORY,
            title = "The Patient Koi",
            body = "A young koi kept swimming against a waterfall until its fins ached. An older koi floated beside it in the calm eddy and whispered, 'Rest in the quiet pool first; the river will still be here when your strength returns.'",
            signature = "— By the mossy stones",
        ),
        BottleNote(
            id = 4,
            category = BottleCategory.STORY,
            title = "The Watchmaker Who Listened",
            body = "A watchmaker spent forty years repairing broken clocks. On the day he retired, he stopped every pendulum in his shop and sat in silence for an hour. 'For the first time,' he said, 'I can hear time breathing instead of rushing.'",
            signature = "— A pause between ticks",
        ),
        BottleNote(
            id = 5,
            category = BottleCategory.STORY,
            title = "The Cloud That Rested",
            body = "One small cloud grew tired of racing the wind across the sky, so it lowered itself gently onto a mountain ridge and became morning mist. By afternoon it rose again—lighter, unhurried, and ready to travel.",
            signature = "— Carried by the breeze",
        ),
        BottleNote(
            id = 6,
            category = BottleCategory.STORY,
            title = "Two Stones in the Stream",
            body = "A jagged stone complained that the river never stopped passing over it. Years later, travelers paused to admire the smoothest, brightest pebble on the riverbed. What felt like endless friction had been gentle sculpting all along.",
            signature = "— Shaped by calm water",
        ),

        // --- AWAKENING WORDS ---
        BottleNote(
            id = 7,
            category = BottleCategory.AWAKENING,
            title = "Beneath the Ripples",
            body = "Notice how the surface of the water moves with every passing wind, yet a few feet below, everything is still. Your thoughts are the ripples; your awareness is the quiet depth holding them.",
            signature = "— Breathe slowly",
        ),
        BottleNote(
            id = 8,
            category = BottleCategory.AWAKENING,
            title = "Drop Your Shoulders",
            body = "Unclench your jaw. Let your shoulders fall an inch. Take one unhurried breath in, and a longer breath out. Nothing needs to be solved inside this single quiet second.",
            signature = "— Here, now",
        ),
        BottleNote(
            id = 9,
            category = BottleCategory.AWAKENING,
            title = "You Are Not Behind",
            body = "The tide does not apologize for coming in slowly, and the moon does not rush to become full. Your life is not a race against someone else's clock—it is an unfolding at its own honest rhythm.",
            signature = "— In your own season",
        ),
        BottleNote(
            id = 10,
            category = BottleCategory.AWAKENING,
            title = "The Quiet Observer",
            body = "You do not have to believe every worried thought that knocks on the door. Thank it for trying to protect you, let it float past like a leaf on a stream, and return to the warmth of the present moment.",
            signature = "— Awake and gentle",
        ),
        BottleNote(
            id = 11,
            category = BottleCategory.AWAKENING,
            title = "Enoughness",
            body = "Before you finish a single task today, before you earn another ounce of approval—your quiet presence in this world already has weight, dignity, and meaning.",
            signature = "— Remember this softly",
        ),

        // --- INSPIRATIONS ---
        BottleNote(
            id = 12,
            category = BottleCategory.INSPIRATION,
            title = "Quiet Seasons",
            body = "Nothing in nature blooms all twelve months of the year. Even the brightest garden spends half its life resting underground, gathering strength in silence. Give yourself the grace of quiet seasons.",
            signature = "— Growing unseen",
        ),
        BottleNote(
            id = 13,
            category = BottleCategory.INSPIRATION,
            title = "Light Travels Far",
            body = "A single small kindness—a patient word, an honest listen, a gentle smile—travels farther than you will ever witness. You have already been someone else's lighthouse without even knowing it.",
            signature = "— Across calm waters",
        ),
        BottleNote(
            id = 14,
            category = BottleCategory.INSPIRATION,
            title = "The Art of Small Wonders",
            body = "Joy rarely announces itself with trumpets. It hides in warm morning light on a wall, the smell of rain on stone, a quiet song at midnight, and the gentle glide of living things.",
            signature = "— Look closely",
        ),
        BottleNote(
            id = 15,
            category = BottleCategory.INSPIRATION,
            title = "Open Horizon",
            body = "Every sunrise writes a brand-new page across the water without erasing who you are. You are allowed to keep learning, soften old edges, and begin again as many times as it takes.",
            signature = "— Dawn over the sea",
        ),
        BottleNote(
            id = 16,
            category = BottleCategory.INSPIRATION,
            title = "Like Bamboo",
            body = "Strong things do not always stand rigid. Bamboo bends gracefully with the fiercest gale, lets the storm pass through its leaves, and rises intact into the quiet morning.",
            signature = "— Rooted and supple",
        ),

        // --- MOTIVATIONS ---
        BottleNote(
            id = 17,
            category = BottleCategory.MOTIVATION,
            title = "One Small Stroke",
            body = "You do not have to cross the entire ocean today. Just take the next honest, manageable step right in front of you. Quiet consistency carries you farther than frantic bursts ever could.",
            signature = "— Keep gliding",
        ),
        BottleNote(
            id = 18,
            category = BottleCategory.MOTIVATION,
            title = "Rest Is Part of the Journey",
            body = "Pausing to catch your breath is not quitting—it is how a sailor trims the sails before the next stretch of sea. Honor your energy so your spirit stays clear.",
            signature = "— Steady course",
        ),
        BottleNote(
            id = 19,
            category = BottleCategory.MOTIVATION,
            title = "Proof in Your Wake",
            body = "Look back at the waves you once thought were too tall to survive—you are still here, still breathing, still capable of wonder. Trust the quiet resilience already living inside you.",
            signature = "— Stronger than the tide",
        ),
        BottleNote(
            id = 20,
            category = BottleCategory.MOTIVATION,
            title = "Begin Where You Stand",
            body = "Imperfect beginnings still count. A rough sketch, a first paragraph, a five-minute walk—every meaningful thing in the world started as someone showing up before they felt completely ready.",
            signature = "— Start gently",
        ),
        BottleNote(
            id = 21,
            category = BottleCategory.MOTIVATION,
            title = "Guard Your Peace",
            body = "Not every noise deserves your energy, and not every urgency belongs to you. Protect a small pocket of stillness each day; clarity grows effortlessly in calm water.",
            signature = "— Clear depths",
        ),

        // --- SOUL MESSAGES ---
        BottleNote(
            id = 22,
            category = BottleCategory.MESSAGE,
            title = "To Whoever Finds This Bottle",
            body = "I hope today treats you gently. If your mind has been carrying heavy things, let this small note be permission to set them down for a few minutes and simply watch the water glow.",
            signature = "— A friend across the tide",
        ),
        BottleNote(
            id = 23,
            category = BottleCategory.MESSAGE,
            title = "A Midnight Reminder",
            body = "Drink a glass of water, rest your eyes, and speak to yourself with the same patience you would offer someone you deeply care about. You deserve your own kindness too.",
            signature = "— Drifted to your shore",
        ),
        BottleNote(
            id = 24,
            category = BottleCategory.MESSAGE,
            title = "Safe Harbor",
            body = "Wherever this bottle finds you—tired, hopeful, searching, or simply resting—may a quiet sense of peace settle over your heart tonight. Good tides are still ahead of you.",
            signature = "— Sealed with warmth",
        ),
        BottleNote(
            id = 25,
            category = BottleCategory.MESSAGE,
            title = "Unspoken Gratitude",
            body = "Someone out there still remembers a small moment you probably forgot—a time your honesty, humor, or quiet steadiness made their day lighter. Your presence matters more than you know.",
            signature = "— Echoed across water",
        ),
        BottleNote(
            id = 26,
            category = BottleCategory.MESSAGE,
            title = "Slow Evening Wish",
            body = "May your worries grow quiet like ripples fading at dusk, may your sleep be deep and restorative, and may tomorrow meet you with a lighter step.",
            signature = "— Goodnight, traveler",
        ),

        // --- DOODLE ARTS & MINIMALIST VECTOR ART ---
        BottleNote(
            id = 27,
            category = BottleCategory.DOODLE_ART,
            title = "Moonlight on Still Water",
            body = "Even a slender crescent moon turns the darkest ocean into a path of silver.",
            signature = "— Drawn by starlight",
            artKind = BottleArtKind.CRESCENT_MOON_SEA,
        ),
        BottleNote(
            id = 28,
            category = BottleCategory.DOODLE_ART,
            title = "Little Paper Voyager",
            body = "Folded lightly, carried gently—may your journey find kind winds.",
            signature = "— Sketch in a bottle",
            artKind = BottleArtKind.ORIGAMI_BOAT,
        ),
        BottleNote(
            id = 29,
            category = BottleCategory.DOODLE_ART,
            title = "Stillness in Bloom",
            body = "Rooted in the dark pond floor, opening unhurried toward the light.",
            signature = "— Quiet ink study",
            artKind = BottleArtKind.LOTUS_BLOOM,
        ),
        BottleNote(
            id = 30,
            category = BottleCategory.DOODLE_ART,
            title = "First Light Over Quiet Peaks",
            body = "No matter how long the night feels, the dawn always keeps its promise.",
            signature = "— Horizon sketch",
            artKind = BottleArtKind.MOUNTAIN_SUNRISE,
        ),
        BottleNote(
            id = 31,
            category = BottleCategory.DOODLE_ART,
            title = "Drifting Wish Lantern",
            body = "Release one quiet hope into the evening sky and watch it glow.",
            signature = "— Warm paper & light",
            artKind = BottleArtKind.LANTERN_DRIFT,
        ),
        BottleNote(
            id = 32,
            category = BottleCategory.DOODLE_ART,
            title = "Gentle Giant Beneath Stars",
            body = "Move slowly, breathe deeply, and trust the vastness around you.",
            signature = "— Deep-sea doodle",
            artKind = BottleArtKind.WHALE_STARLIGHT,
        ),
        BottleNote(
            id = 33,
            category = BottleCategory.DOODLE_ART,
            title = "Balanced Stones",
            body = "Harmony is not perfection—it is finding your quiet center right here.",
            signature = "— Riverbank study",
            artKind = BottleArtKind.ZEN_CAIRN,
        ),
        BottleNote(
            id = 34,
            category = BottleCategory.DOODLE_ART,
            title = "The Calm Compass",
            body = "You are not lost; you are simply arriving at a gentler chapter.",
            signature = "— Starward sketch",
            artKind = BottleArtKind.COMPASS_ROSE,
        ),
    )

    // Non-repeating shuffled deck so every opened bottle feels fresh and varied
    class Deck(seed: Int = 0xB0771E) {
        private var rng: Int = if (seed == 0) 0xB0771E else seed
        private val order = IntArray(entries.size) { it }
        private var cursor: Int = entries.size

        fun nextNote(): BottleNote {
            if (cursor >= order.size) {
                reshuffle()
            }
            val note = entries[order[cursor]]
            cursor++
            return note
        }

        private fun reshuffle() {
            val lastShown = if (order.isNotEmpty()) order[order.lastIndex] else -1
            for (i in order.lastIndex downTo 1) {
                val j = nextInt(i + 1)
                val tmp = order[i]
                order[i] = order[j]
                order[j] = tmp
            }
            if (order.size > 1 && order[0] == lastShown) {
                val tmp = order[0]
                order[0] = order[1]
                order[1] = tmp
            }
            cursor = 0
        }

        private fun nextInt(bound: Int): Int {
            var x = rng
            x = x xor (x shl 13)
            x = x xor (x ushr 17)
            x = x xor (x shl 5)
            rng = x
            val u = x.toLong() and 0xFFFFFFFFL
            return (u % bound.toLong()).toInt()
        }
    }
}
