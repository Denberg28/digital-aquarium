package com.denberg28.digitalaquarium

import kotlin.math.sin

// Environment — Six complete themed aquariums with refined, naturalistic dark-glass palettes
enum class TankBiomeId(val id: Int) {
    IWAGUMI_NATURE(0),
    ZEN_KOI_POND(1),
    CORAL_REEF_LAGOON(2),
    BAMBOO_SANCTUARY(3),
    ABYSSAL_TRENCH(4),
    AMAZON_BLACKWATER(5);

    companion object {
        fun fromId(raw: Int): TankBiomeId = entries.getOrElse(raw.mod(entries.size)) { IWAGUMI_NATURE }
    }
}

// Fauna — Six distinct Bold Kinetic-Bone breed morphologies
enum class FishBreedStyle {
    SLEEK_TETRA,
    ROYAL_KOI,
    REEF_CLOWN,
    VEIL_BETTA,
    DEEP_ANGLER,
    AMAZON_DISCUS,
}

// Fauna — All 14 Bold Kinetic-Bone fish species (mix-and-matchable in Settings)
enum class SpeciesId(val id: Int) {
    NEON_DRIFT(0),
    EMBER_TETRA(1),
    MOON_JELLY(2),
    JADE_LOACH(3),
    KOHAKU_KOI(4),
    YAMABUKI_KOI(5),
    REEF_CLOWN(6),
    REGAL_TANG(7),
    SAPPHIRE_BETTA(8),
    ROSE_BETTA(9),
    LANTERN_ANGLER(10),
    GHOST_DRAGONET(11),
    TURQUOISE_DISCUS(12),
    PIGEON_DISCUS(13);

    companion object {
        fun fromId(raw: Int): SpeciesId = entries.getOrElse(raw) { NEON_DRIFT }
    }
}

data class SpeciesDef(
    val id: SpeciesId,
    val slug: String,
    val displayName: String,
    val breedStyle: FishBreedStyle,
    val coreColor: Int,       // Refined naturalistic primary stroke (ARGB)
    val secondaryColor: Int,  // Harmonized accent / stripe / whisker / veil stroke
    val accentColor: Int,     // Soft pearl eye ring / lure highlight
    val bodyLengthU: Float,
    val bodyHeightU: Float,
    val ribCount: Int,
    val strokeRadiusU: Float,
    val cruiseSpeed: Float,
    val chaseSpeed: Float,
    val minDepthFrac: Float,
    val maxDepthFrac: Float,
)

data class TankThemeDef(
    val id: TankBiomeId,
    val slug: String,
    val displayName: String,
    val speciesA: SpeciesId,
    val speciesB: SpeciesId,
    val bgTopColor: Int,
    val surfaceLineColor: Int,
    val surfaceGlowColor: Int,
    val substrateColor: Int,
    val pebbleColor: Int,
    val floraCoreColor: Int,
    val moteColor: Int,
    val bubbleRimColor: Int,
    val accentAColor: Int,
    val accentBColor: Int,
    val floraXFrac: FloatArray,
    val floraHeightU: FloatArray,
    val ventXFrac: FloatArray,
    val landmarkXFrac: FloatArray,
    val landmarkYFrac: FloatArray,
)

data class BabyPalette(
    val name: String,
    val coreColor: Int,
    val accentColor: Int,
)

object AquariumCatalog {

    const val COLOR_BG_BOTTOM: Int = 0xFF000000.toInt()
    const val COLOR_PELLET_CORE: Int = 0xFFCFA862.toInt()       // Warm natural golden-ochre pellet
    const val COLOR_VISITOR_MINNOW: Int = 0xFF7BB3A3.toInt()    // Calm seafoam silver minnow
    const val COLOR_VISITOR_JELLY: Int = 0xFFA38EC0.toInt()     // Soft wisteria moon jelly
    const val COLOR_VISITOR_MANTA: Int = 0xFF6DA2B8.toInt()     // Muted ocean-slate manta ray
    const val COLOR_CRAWLER_CRAB: Int = 0xFFC27A7E.toInt()      // Natural terracotta reef crab
    const val COLOR_CRAWLER_SHRIMP: Int = 0xFFC9AE78.toInt()    // Warm sand glass shrimp
    const val COLOR_HUD_TRACK: Int = 0xFF12151A.toInt()         // Refined matte charcoal HUD track
    const val COLOR_HUD_BORDER: Int = 0xFF343B46.toInt()        // Subtle pewter outline
    const val COLOR_HUD_FILL: Int = 0xFFB8C4D0.toInt()          // Calm brushed-silver level bar

    const val STROKE_HERO_U: Float = 1.65f
    const val STROKE_MEDIUM_U: Float = 1.30f
    const val STROKE_FINE_U: Float = 0.95f

    // Fauna — Curated naturalistic museum-aquascape tones (crisp against pure black, never harsh neon)
    val speciesList: List<SpeciesDef> = listOf(
        SpeciesDef(
            SpeciesId.NEON_DRIFT, "neon_drift", "Aqua Drift", FishBreedStyle.SLEEK_TETRA,
            0xFF6BC2D2.toInt(), 0xFF3E6F7D.toInt(), 0xFFDCEAEF.toInt(),
            58f, 22f, 3, 1.65f, 30f, 82f, 0.14f, 0.72f
        ),
        SpeciesDef(
            SpeciesId.EMBER_TETRA, "ember_tetra", "Ember Tetra", FishBreedStyle.SLEEK_TETRA,
            0xFFCE8556.toInt(), 0xFF805034.toInt(), 0xFFF0E2D4.toInt(),
            44f, 17f, 3, 1.35f, 36f, 90f, 0.28f, 0.86f
        ),
        SpeciesDef(
            SpeciesId.MOON_JELLY, "moon_jelly", "Moon Jelly", FishBreedStyle.SLEEK_TETRA,
            0xFFA68DC2.toInt(), 0xFF6C5982.toInt(), 0xFFE5DFF0.toInt(),
            34f, 24f, 3, 1.30f, 19f, 48f, 0.10f, 0.65f
        ),
        SpeciesDef(
            SpeciesId.JADE_LOACH, "jade_loach", "Jade Loach", FishBreedStyle.SLEEK_TETRA,
            0xFF66AB8A.toInt(), 0xFF3D6B55.toInt(), 0xFFD9ECE2.toInt(),
            62f, 17f, 4, 1.45f, 34f, 86f, 0.56f, 0.92f
        ),
        SpeciesDef(
            SpeciesId.KOHAKU_KOI, "kohaku_koi", "Kohaku Koi", FishBreedStyle.ROYAL_KOI,
            0xFFC95E64.toInt(), 0xFFEDE7E1.toInt(), 0xFFF5F2EE.toInt(),
            64f, 23f, 4, 1.65f, 24f, 68f, 0.14f, 0.74f
        ),
        SpeciesDef(
            SpeciesId.YAMABUKI_KOI, "yamabuki_koi", "Yamabuki Ogon", FishBreedStyle.ROYAL_KOI,
            0xFFD1B064.toInt(), 0xFFF0E8D5.toInt(), 0xFFF6F1E4.toInt(),
            58f, 21f, 4, 1.50f, 26f, 72f, 0.22f, 0.82f
        ),
        SpeciesDef(
            SpeciesId.REEF_CLOWN, "reef_clown", "Ocellaris Clown", FishBreedStyle.REEF_CLOWN,
            0xFFCE7E4C.toInt(), 0xFFEAE5DE.toInt(), 0xFFF3EFEA.toInt(),
            46f, 24f, 3, 1.55f, 32f, 86f, 0.30f, 0.86f
        ),
        SpeciesDef(
            SpeciesId.REGAL_TANG, "regal_tang", "Regal Blue Tang", FishBreedStyle.REEF_CLOWN,
            0xFF6290C2.toInt(), 0xFFD4BC6E.toInt(), 0xFFDCE7F2.toInt(),
            52f, 23f, 3, 1.55f, 35f, 92f, 0.12f, 0.72f
        ),
        SpeciesDef(
            SpeciesId.SAPPHIRE_BETTA, "sapphire_betta", "Sapphire Betta", FishBreedStyle.VEIL_BETTA,
            0xFF619EC2.toInt(), 0xFF8192BC.toInt(), 0xFFDDEBF2.toInt(),
            52f, 21f, 3, 1.50f, 23f, 74f, 0.16f, 0.74f
        ),
        SpeciesDef(
            SpeciesId.ROSE_BETTA, "rose_betta", "Rose Petal Betta", FishBreedStyle.VEIL_BETTA,
            0xFFC47D98.toInt(), 0xFFD4A4B6.toInt(), 0xFFF0E2E8.toInt(),
            48f, 20f, 3, 1.45f, 25f, 78f, 0.28f, 0.84f
        ),
        SpeciesDef(
            SpeciesId.LANTERN_ANGLER, "lantern_angler", "Lantern Angler", FishBreedStyle.DEEP_ANGLER,
            0xFF5FAEA5.toInt(), 0xFF8EC4BE.toInt(), 0xFFD7EAE8.toInt(),
            56f, 22f, 3, 1.60f, 22f, 72f, 0.28f, 0.86f
        ),
        SpeciesDef(
            SpeciesId.GHOST_DRAGONET, "ghost_dragonet", "Ghost Dragonet", FishBreedStyle.DEEP_ANGLER,
            0xFF9884BA.toInt(), 0xFF7CAEC2.toInt(), 0xFFE6E0F0.toInt(),
            50f, 20f, 3, 1.45f, 26f, 76f, 0.14f, 0.76f
        ),
        SpeciesDef(
            SpeciesId.TURQUOISE_DISCUS, "turquoise_discus", "Turquoise Discus", FishBreedStyle.AMAZON_DISCUS,
            0xFF5FAFA8.toInt(), 0xFF7EA2C2.toInt(), 0xFFDBEBE9.toInt(),
            48f, 30f, 4, 1.55f, 21f, 66f, 0.18f, 0.74f
        ),
        SpeciesDef(
            SpeciesId.PIGEON_DISCUS, "pigeon_discus", "Pigeon Discus", FishBreedStyle.AMAZON_DISCUS,
            0xFFCB895A.toInt(), 0xFFD6BC82.toInt(), 0xFFF2E9DA.toInt(),
            45f, 28f, 4, 1.45f, 22f, 68f, 0.28f, 0.84f
        ),
    )

    // Environment — Calm, gallery-grade architectural dark-water biome palettes
    val tankList: List<TankThemeDef> = listOf(
        TankThemeDef(
            TankBiomeId.IWAGUMI_NATURE, "iwagumi", "Iwagumi Nature",
            SpeciesId.NEON_DRIFT, SpeciesId.EMBER_TETRA,
            0xFF04090F.toInt(), 0xFF6A9EB2.toInt(), 0xFF1D3845.toInt(),
            0xFF05080C.toInt(), 0xFF233745.toInt(), 0xFF4D8F6B.toInt(),
            0xFF486D7C.toInt(), 0xFF7EA6B5.toInt(), 0xFF395263.toInt(), 0xFF5A4535.toInt(),
            floatArrayOf(0.11f, 0.18f, 0.26f, 0.83f, 0.90f),
            floatArrayOf(82f, 66f, 56f, 62f, 78f),
            floatArrayOf(0.32f, 0.56f, 0.76f),
            floatArrayOf(0.33f, 0.20f, 0.79f, 0.53f),
            floatArrayOf(0.68f, 0.61f, 0.67f, 0.36f)
        ),
        TankThemeDef(
            TankBiomeId.ZEN_KOI_POND, "zen_koi", "Zen Koi Pond",
            SpeciesId.KOHAKU_KOI, SpeciesId.YAMABUKI_KOI,
            0xFF040A0B.toInt(), 0xFF6BA397.toInt(), 0xFF1D3B36.toInt(),
            0xFF050809.toInt(), 0xFF273F40.toInt(), 0xFF528C6C.toInt(),
            0xFF4C756D.toInt(), 0xFF82ABA3.toInt(), 0xFFC27A92.toInt(), 0xFF3E5B5D.toInt(),
            floatArrayOf(0.10f, 0.16f, 0.85f, 0.90f, 0.94f),
            floatArrayOf(78f, 62f, 58f, 74f, 64f),
            floatArrayOf(0.18f, 0.50f, 0.82f),
            floatArrayOf(0.26f, 0.72f, 0.50f, 0.37f),
            floatArrayOf(0.30f, 0.32f, 0.58f, 0.67f)
        ),
        TankThemeDef(
            TankBiomeId.CORAL_REEF_LAGOON, "coral_reef", "Coral Reef",
            SpeciesId.REEF_CLOWN, SpeciesId.REGAL_TANG,
            0xFF040912.toInt(), 0xFF6A9DB8.toInt(), 0xFF1D394C.toInt(),
            0xFF060910.toInt(), 0xFF284257.toInt(), 0xFFB87688.toInt(),
            0xFF4F7B91.toInt(), 0xFF84AABF.toInt(), 0xFFC27A82.toInt(), 0xFF9381B0.toInt(),
            floatArrayOf(0.18f, 0.23f, 0.28f, 0.76f, 0.82f),
            floatArrayOf(46f, 54f, 44f, 50f, 44f),
            floatArrayOf(0.25f, 0.51f, 0.79f),
            floatArrayOf(0.24f, 0.78f, 0.51f, 0.40f),
            floatArrayOf(0.66f, 0.66f, 0.42f, 0.53f)
        ),
        TankThemeDef(
            TankBiomeId.BAMBOO_SANCTUARY, "bamboo_sanctuary", "Bamboo Sanctuary",
            SpeciesId.SAPPHIRE_BETTA, SpeciesId.ROSE_BETTA,
            0xFF030A08.toInt(), 0xFF67A18B.toInt(), 0xFF1C3B30.toInt(),
            0xFF040807.toInt(), 0xFF233E35.toInt(), 0xFF538E70.toInt(),
            0xFF467060.toInt(), 0xFF80ABA0.toInt(), 0xFF437D61.toInt(), 0xFF37524A.toInt(),
            floatArrayOf(0.15f, 0.22f, 0.79f, 0.86f, 0.92f),
            floatArrayOf(64f, 52f, 56f, 68f, 54f),
            floatArrayOf(0.20f, 0.50f, 0.81f),
            floatArrayOf(0.24f, 0.76f, 0.50f, 0.37f),
            floatArrayOf(0.50f, 0.49f, 0.40f, 0.64f)
        ),
        TankThemeDef(
            TankBiomeId.ABYSSAL_TRENCH, "abyssal_trench", "Abyssal Trench",
            SpeciesId.LANTERN_ANGLER, SpeciesId.GHOST_DRAGONET,
            0xFF05040E.toInt(), 0xFF7D7EA8.toInt(), 0xFF262647.toInt(),
            0xFF05050A.toInt(), 0xFF2E2C4A.toInt(), 0xFF659FA8.toInt(),
            0xFF5A5B8C.toInt(), 0xFF85A5B5.toInt(), 0xFF5E9EB0.toInt(), 0xFF8B74AB.toInt(),
            floatArrayOf(0.14f, 0.20f, 0.81f, 0.86f, 0.91f),
            floatArrayOf(54f, 46f, 48f, 58f, 44f),
            floatArrayOf(0.22f, 0.50f, 0.78f),
            floatArrayOf(0.25f, 0.76f, 0.50f, 0.40f),
            floatArrayOf(0.67f, 0.65f, 0.55f, 0.39f)
        ),
        TankThemeDef(
            TankBiomeId.AMAZON_BLACKWATER, "amazon_blackwater", "Amazon Blackwater",
            SpeciesId.TURQUOISE_DISCUS, SpeciesId.PIGEON_DISCUS,
            0xFF0B0704.toInt(), 0xFFB08C5C.toInt(), 0xFF3E2D18.toInt(),
            0xFF070503.toInt(), 0xFF3D2E1E.toInt(), 0xFF528762.toInt(),
            0xFF7D6344.toInt(), 0xFFBFA984.toInt(), 0xFF6E5138.toInt(), 0xFF967252.toInt(),
            floatArrayOf(0.14f, 0.24f, 0.33f, 0.77f, 0.87f),
            floatArrayOf(78f, 64f, 52f, 68f, 76f),
            floatArrayOf(0.28f, 0.54f, 0.79f),
            floatArrayOf(0.29f, 0.49f, 0.72f, 0.61f),
            floatArrayOf(0.46f, 0.40f, 0.58f, 0.66f)
        ),
    )

    val babyPalettes: List<BabyPalette> = listOf(
        BabyPalette("Seafoam", 0xFF7EBAA5.toInt(), 0xFFDCECE6.toInt()),
        BabyPalette("Wisteria", 0xFFA895C4.toInt(), 0xFFE6E0F0.toInt()),
        BabyPalette("Dusty Rose", 0xFFC78DA4.toInt(), 0xFFF0E2E7.toInt()),
        BabyPalette("Champagne", 0xFFCCB874.toInt(), 0xFFF2ECD9.toInt()),
        BabyPalette("Mist Blue", 0xFF84A6CC.toInt(), 0xFFE0EAF5.toInt()),
    )

    val shellColors: IntArray = intArrayOf(
        0xFF8AA8B5.toInt(),
        0xFF90B0A4.toInt(),
        0xFFA39BB5.toInt(),
        0xFFBEA98C.toInt(),
    )

    fun getSpecies(id: SpeciesId): SpeciesDef = speciesList[id.id.coerceIn(0, speciesList.lastIndex)]

    fun getTank(id: TankBiomeId): TankThemeDef = tankList[id.id.coerceIn(0, tankList.lastIndex)]

    // UI — Resolution-independent sloped seabed contour across any landscape or portrait aspect ratio
    fun floorSurfaceY(xU: Float, worldW: Float, worldH: Float, biome: TankBiomeId): Float {
        val baseSubY = worldH - 24f
        val nx = (xU / worldW.coerceAtLeast(1f)).coerceIn(0f, 1f) * 480f
        return when (biome) {
            TankBiomeId.ZEN_KOI_POND -> {
                val dl = (nx - 68f) * 0.014f
                val dr = (nx - 412f) * 0.014f
                val bank = 9f / (1f + dl * dl) + 9f / (1f + dr * dr)
                baseSubY + 4f - bank
            }
            TankBiomeId.CORAL_REEF_LAGOON -> {
                val dl = (nx - 102f) * 0.013f
                val dr = (nx - 382f) * 0.013f
                val shelf = 11f / (1f + dl * dl) + 10f / (1f + dr * dr)
                baseSubY + 3f - shelf
            }
            TankBiomeId.BAMBOO_SANCTUARY -> {
                val gentle = 4f * sin(nx * 0.013f)
                baseSubY - 1f - gentle * 0.5f
            }
            TankBiomeId.ABYSSAL_TRENCH -> {
                val dl = (nx - 76f) * 0.014f
                val dr = (nx - 404f) * 0.014f
                val ridge = 18f / (1f + dl * dl) + 16f / (1f + dr * dr)
                baseSubY + 6f - ridge
            }
            TankBiomeId.AMAZON_BLACKWATER -> {
                val dl = (nx - 86f) * 0.0095f
                val rootbank = 10f / (1f + dl * dl)
                baseSubY + 2f - rootbank
            }
            TankBiomeId.IWAGUMI_NATURE -> {
                val dLeft = (nx - 120f) * 0.0115f
                val dRight = (nx - 395f) * 0.0125f
                val leftMound = 8f / (1f + dLeft * dLeft)
                val rightMound = 6f / (1f + dRight * dRight)
                baseSubY + 3f - leftMound - rightMound
            }
        }
    }

    fun blendColor(from: Int, to: Int, t: Float): Int {
        val u = t.coerceIn(0f, 1f)
        val a0 = (from ushr 24) and 0xFF
        val r0 = (from ushr 16) and 0xFF
        val g0 = (from ushr 8) and 0xFF
        val b0 = from and 0xFF
        val a1 = (to ushr 24) and 0xFF
        val r1 = (to ushr 16) and 0xFF
        val g1 = (to ushr 8) and 0xFF
        val b1 = to and 0xFF
        val a = (a0 + (a1 - a0) * u).toInt()
        val r = (r0 + (r1 - r0) * u).toInt()
        val g = (g0 + (g1 - g0) * u).toInt()
        val b = (b0 + (b1 - b0) * u).toInt()
        return (a shl 24) or (r shl 16) or (g shl 8) or b
    }

    fun withAlpha(color: Int, alphaFrac: Float): Int {
        val a = (alphaFrac.coerceIn(0f, 1f) * 255f).toInt()
        return (a shl 24) or (color and 0x00FFFFFF)
    }
}
