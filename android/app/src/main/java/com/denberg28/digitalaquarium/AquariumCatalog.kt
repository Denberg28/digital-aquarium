package com.denberg28.digitalaquarium

import kotlin.math.sin

// Environment — Ten complete themed aquariums (6 classic + 4 Melancholy Tide nocturnal worlds)
enum class TankBiomeId(val id: Int) {
    IWAGUMI_NATURE(0),
    ZEN_KOI_POND(1),
    CORAL_REEF_LAGOON(2),
    BAMBOO_SANCTUARY(3),
    ABYSSAL_TRENCH(4),
    AMAZON_BLACKWATER(5),
    MIDNIGHT_PIER(6),
    TORII_SHRINE(7),
    SUNKEN_RUINS(8),
    COASTAL_CLIFFS(9);

    companion object {
        fun fromId(raw: Int): TankBiomeId = entries.getOrElse(raw.mod(entries.size)) { IWAGUMI_NATURE }
    }
}

// Fauna — Eight distinct Bold Kinetic-Bone breed morphologies
enum class FishBreedStyle {
    SLEEK_TETRA,
    ROYAL_KOI,
    REEF_CLOWN,
    VEIL_BETTA,
    DEEP_ANGLER,
    AMAZON_DISCUS,
    ROYAL_ANGEL,
    SWORDTAIL,
}

// Fauna — All 20 Bold Kinetic-Bone fish species (mix-and-matchable in Settings)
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
    PIGEON_DISCUS(13),
    ROYAL_EMBER_ANGEL(14),
    SILVER_MOON_ANGEL(15),
    SAPPHIRE_SWORDTAIL(16),
    SUNSET_SWORDTAIL(17),
    CELESTIAL_BETTA(18),
    OPAL_CLOWN(19);

    companion object {
        fun fromId(raw: Int): SpeciesId = entries.getOrElse(raw) { NEON_DRIFT }
    }
}

data class SpeciesDef(
    val id: SpeciesId,
    val slug: String,
    val displayName: String,
    val breedStyle: FishBreedStyle,
    val coreColor: Int,       // ARGB 0xFFRRGGBB
    val secondaryColor: Int,  // ARGB secondary / stripe / whisker / veil accent
    val accentColor: Int,     // ARGB eye ring / lure highlight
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
    const val COLOR_PELLET_CORE: Int = 0xFFFFC832.toInt()
    const val COLOR_FIREFLY_GOLD: Int = 0xFFFFDA78.toInt()
    const val COLOR_FIREFLY_SILVER: Int = 0xFFAFE8FF.toInt()
    const val COLOR_VISITOR_MINNOW: Int = 0xFF6EFFD8.toInt()
    const val COLOR_VISITOR_JELLY: Int = 0xFFD28EFF.toInt()
    const val COLOR_VISITOR_MANTA: Int = 0xFF38D6FF.toInt()
    const val COLOR_VISITOR_SEAHORSE: Int = 0xFFFFC966.toInt()
    const val COLOR_VISITOR_TURTLE: Int = 0xFF3BF0A0.toInt()
    const val COLOR_CRAWLER_JANITOR: Int = 0xFF8CD6C8.toInt()
    const val COLOR_CRAWLER_JANITOR_FIN: Int = 0xFF4BA396.toInt()
    const val COLOR_CRAWLER_CRAB: Int = 0xFFFF6E7E.toInt()
    const val COLOR_CRAWLER_SHRIMP: Int = 0xFFFFD466.toInt()
    const val COLOR_HUD_TRACK: Int = 0xFF06131D.toInt()
    const val COLOR_HUD_BORDER: Int = 0xFF1F5673.toInt()

    const val STROKE_HERO_U: Float = 1.65f
    const val STROKE_MEDIUM_U: Float = 1.30f
    const val STROKE_FINE_U: Float = 0.95f

    val speciesList: List<SpeciesDef> = listOf(
        SpeciesDef(
            SpeciesId.NEON_DRIFT, "neon_drift", "Neon Drift", FishBreedStyle.SLEEK_TETRA,
            0xFF00F6FF.toInt(), 0xFF0A6A8C.toInt(), 0xFFE8FFFF.toInt(),
            58f, 22f, 3, 1.65f, 30f, 82f, 0.14f, 0.72f
        ),
        SpeciesDef(
            SpeciesId.EMBER_TETRA, "ember_tetra", "Ember Tetra", FishBreedStyle.SLEEK_TETRA,
            0xFFFF822E.toInt(), 0xFF994010.toInt(), 0xFFFFF0C2.toInt(),
            44f, 17f, 3, 1.35f, 36f, 90f, 0.28f, 0.86f
        ),
        SpeciesDef(
            SpeciesId.MOON_JELLY, "moon_jelly", "Moon Jelly", FishBreedStyle.SLEEK_TETRA,
            0xFFD28EFF.toInt(), 0xFF7442B8.toInt(), 0xFFF5E6FF.toInt(),
            34f, 24f, 3, 1.30f, 19f, 48f, 0.10f, 0.65f
        ),
        SpeciesDef(
            SpeciesId.JADE_LOACH, "jade_loach", "Jade Loach", FishBreedStyle.SLEEK_TETRA,
            0xFF3BFF9E.toInt(), 0xFF127A4C.toInt(), 0xFFDCFFEE.toInt(),
            62f, 17f, 4, 1.45f, 34f, 86f, 0.56f, 0.92f
        ),
        SpeciesDef(
            SpeciesId.KOHAKU_KOI, "kohaku_koi", "Kohaku Koi", FishBreedStyle.ROYAL_KOI,
            0xFFFF4757.toInt(), 0xFFFFF5F5.toInt(), 0xFFFFFFFF.toInt(),
            64f, 23f, 4, 1.65f, 24f, 68f, 0.14f, 0.74f
        ),
        SpeciesDef(
            SpeciesId.YAMABUKI_KOI, "yamabuki_koi", "Yamabuki Ogon", FishBreedStyle.ROYAL_KOI,
            0xFFFFD338.toInt(), 0xFFFFF7D1.toInt(), 0xFFFFFDF0.toInt(),
            58f, 21f, 4, 1.50f, 26f, 72f, 0.22f, 0.82f
        ),
        SpeciesDef(
            SpeciesId.REEF_CLOWN, "reef_clown", "Ocellaris Clown", FishBreedStyle.REEF_CLOWN,
            0xFFFF7B24.toInt(), 0xFFFFFFFF.toInt(), 0xFFFFF4E6.toInt(),
            46f, 24f, 3, 1.55f, 32f, 86f, 0.30f, 0.86f
        ),
        SpeciesDef(
            SpeciesId.REGAL_TANG, "regal_tang", "Regal Blue Tang", FishBreedStyle.REEF_CLOWN,
            0xFF2E8CFF.toInt(), 0xFFFFE638.toInt(), 0xFFD6EEFF.toInt(),
            52f, 23f, 3, 1.55f, 35f, 92f, 0.12f, 0.72f
        ),
        SpeciesDef(
            SpeciesId.SAPPHIRE_BETTA, "sapphire_betta", "Sapphire Betta", FishBreedStyle.VEIL_BETTA,
            0xFF22D3FF.toInt(), 0xFF6A8CFF.toInt(), 0xFFE6FAFF.toInt(),
            52f, 21f, 3, 1.50f, 23f, 74f, 0.16f, 0.74f
        ),
        SpeciesDef(
            SpeciesId.ROSE_BETTA, "rose_betta", "Rose Petal Betta", FishBreedStyle.VEIL_BETTA,
            0xFFFF5CA8.toInt(), 0xFFFF9ED2.toInt(), 0xFFFFEAF5.toInt(),
            48f, 20f, 3, 1.45f, 25f, 78f, 0.28f, 0.84f
        ),
        SpeciesDef(
            SpeciesId.LANTERN_ANGLER, "lantern_angler", "Lantern Angler", FishBreedStyle.DEEP_ANGLER,
            0xFF1CE8C8.toInt(), 0xFF64FFE8.toInt(), 0xFFB8FFF8.toInt(),
            56f, 22f, 3, 1.60f, 22f, 72f, 0.28f, 0.86f
        ),
        SpeciesDef(
            SpeciesId.GHOST_DRAGONET, "ghost_dragonet", "Ghost Dragonet", FishBreedStyle.DEEP_ANGLER,
            0xFFB87AFF.toInt(), 0xFF5CE6FF.toInt(), 0xFFF0E6FF.toInt(),
            50f, 20f, 3, 1.45f, 26f, 76f, 0.14f, 0.76f
        ),
        SpeciesDef(
            SpeciesId.TURQUOISE_DISCUS, "turquoise_discus", "Turquoise Discus", FishBreedStyle.AMAZON_DISCUS,
            0xFF1FF0D8.toInt(), 0xFF74B9FF.toInt(), 0xFFE6FFFC.toInt(),
            48f, 30f, 4, 1.55f, 21f, 66f, 0.18f, 0.74f
        ),
        SpeciesDef(
            SpeciesId.PIGEON_DISCUS, "pigeon_discus", "Pigeon Discus", FishBreedStyle.AMAZON_DISCUS,
            0xFFFF8C3B.toInt(), 0xFFFFD166.toInt(), 0xFFFFF3D6.toInt(),
            45f, 28f, 4, 1.45f, 22f, 68f, 0.28f, 0.84f
        ),
        SpeciesDef(
            SpeciesId.ROYAL_EMBER_ANGEL, "royal_ember_angel", "Ember Angelfish", FishBreedStyle.ROYAL_ANGEL,
            0xFFFF9C5E.toInt(), 0xFFFFD88A.toInt(), 0xFFFFF6E8.toInt(),
            46f, 32f, 3, 1.50f, 21f, 66f, 0.18f, 0.76f
        ),
        SpeciesDef(
            SpeciesId.SILVER_MOON_ANGEL, "silver_moon_angel", "Silver Angelfish", FishBreedStyle.ROYAL_ANGEL,
            0xFFB8DCFF.toInt(), 0xFFF6D292.toInt(), 0xFFFFFFFF.toInt(),
            44f, 30f, 3, 1.45f, 22f, 68f, 0.26f, 0.84f
        ),
        SpeciesDef(
            SpeciesId.SAPPHIRE_SWORDTAIL, "sapphire_swordtail", "Sapphire Swordtail", FishBreedStyle.SWORDTAIL,
            0xFF5CB8FF.toInt(), 0xFFA6F0FF.toInt(), 0xFFF4FAFF.toInt(),
            54f, 19f, 3, 1.50f, 31f, 84f, 0.16f, 0.74f
        ),
        SpeciesDef(
            SpeciesId.SUNSET_SWORDTAIL, "sunset_swordtail", "Sunset Swordtail", FishBreedStyle.SWORDTAIL,
            0xFFFF6E8A.toInt(), 0xFFFFD670.toInt(), 0xFFFFF5E8.toInt(),
            50f, 18f, 3, 1.45f, 33f, 86f, 0.28f, 0.84f
        ),
        SpeciesDef(
            SpeciesId.CELESTIAL_BETTA, "celestial_betta", "Celestial Betta", FishBreedStyle.VEIL_BETTA,
            0xFFA8CEFF.toInt(), 0xFFF6D292.toInt(), 0xFFFFFFFF.toInt(),
            54f, 21f, 3, 1.50f, 22f, 72f, 0.18f, 0.76f
        ),
        SpeciesDef(
            SpeciesId.OPAL_CLOWN, "opal_clown", "Opal Ghost Clown", FishBreedStyle.REEF_CLOWN,
            0xFFD8A8FF.toInt(), 0xFFFFF4E4.toInt(), 0xFFFFFFFF.toInt(),
            46f, 22f, 3, 1.50f, 29f, 82f, 0.28f, 0.84f
        ),
    )

    val tankList: List<TankThemeDef> = listOf(
        TankThemeDef(
            TankBiomeId.IWAGUMI_NATURE, "iwagumi", "Iwagumi Nature",
            SpeciesId.NEON_DRIFT, SpeciesId.EMBER_TETRA,
            0xFF020812.toInt(), 0xFF26B8F0.toInt(), 0xFF0B3852.toInt(),
            0xFF03070C.toInt(), 0xFF10283B.toInt(), 0xFF1BFF80.toInt(),
            0xFF286E8C.toInt(), 0xFF4CE4FF.toInt(), 0xFF1B465E.toInt(), 0xFF4A3525.toInt(),
            floatArrayOf(0.11f, 0.18f, 0.26f, 0.83f, 0.90f),
            floatArrayOf(82f, 66f, 56f, 62f, 78f),
            floatArrayOf(0.32f, 0.56f, 0.76f),
            floatArrayOf(0.33f, 0.20f, 0.79f, 0.53f),
            floatArrayOf(0.68f, 0.61f, 0.67f, 0.36f)
        ),
        TankThemeDef(
            TankBiomeId.ZEN_KOI_POND, "zen_koi", "Zen Koi Pond",
            SpeciesId.KOHAKU_KOI, SpeciesId.YAMABUKI_KOI,
            0xFF020A0D.toInt(), 0xFF44D6B8.toInt(), 0xFF0B403A.toInt(),
            0xFF04080A.toInt(), 0xFF18383A.toInt(), 0xFF2BE87A.toInt(),
            0xFF3D8A7A.toInt(), 0xFF7CF5E8.toInt(), 0xFFFF6B9E.toInt(), 0xFF2E595C.toInt(),
            floatArrayOf(0.10f, 0.16f, 0.85f, 0.90f, 0.94f),
            floatArrayOf(78f, 62f, 58f, 74f, 64f),
            floatArrayOf(0.18f, 0.50f, 0.82f),
            floatArrayOf(0.26f, 0.72f, 0.50f, 0.37f),
            floatArrayOf(0.30f, 0.32f, 0.58f, 0.67f)
        ),
        TankThemeDef(
            TankBiomeId.CORAL_REEF_LAGOON, "coral_reef", "Coral Reef",
            SpeciesId.REEF_CLOWN, SpeciesId.REGAL_TANG,
            0xFF020A18.toInt(), 0xFF38D6FF.toInt(), 0xFF0B446B.toInt(),
            0xFF050912.toInt(), 0xFF1A3E5C.toInt(), 0xFFFF6E9C.toInt(),
            0xFF3BA6C9.toInt(), 0xFF7AEBFF.toInt(), 0xFFFF6E7E.toInt(), 0xFFB87AFF.toInt(),
            floatArrayOf(0.18f, 0.23f, 0.28f, 0.76f, 0.82f),
            floatArrayOf(46f, 54f, 44f, 50f, 44f),
            floatArrayOf(0.25f, 0.51f, 0.79f),
            floatArrayOf(0.24f, 0.78f, 0.51f, 0.40f),
            floatArrayOf(0.66f, 0.66f, 0.42f, 0.53f)
        ),
        TankThemeDef(
            TankBiomeId.BAMBOO_SANCTUARY, "bamboo_sanctuary", "Bamboo Sanctuary",
            SpeciesId.SAPPHIRE_BETTA, SpeciesId.ROSE_BETTA,
            0xFF010A08.toInt(), 0xFF2CE8A8.toInt(), 0xFF0A4232.toInt(),
            0xFF030807.toInt(), 0xFF153B30.toInt(), 0xFF2EFF92.toInt(),
            0xFF2F8F6E.toInt(), 0xFF6EFFD8.toInt(), 0xFF18C872.toInt(), 0xFF2A4F48.toInt(),
            floatArrayOf(0.15f, 0.22f, 0.79f, 0.86f, 0.92f),
            floatArrayOf(64f, 52f, 56f, 68f, 54f),
            floatArrayOf(0.20f, 0.50f, 0.81f),
            floatArrayOf(0.24f, 0.76f, 0.50f, 0.37f),
            floatArrayOf(0.50f, 0.49f, 0.40f, 0.64f)
        ),
        TankThemeDef(
            TankBiomeId.ABYSSAL_TRENCH, "abyssal_trench", "Abyssal Trench",
            SpeciesId.LANTERN_ANGLER, SpeciesId.GHOST_DRAGONET,
            0xFF040212.toInt(), 0xFF7C66FF.toInt(), 0xFF1E1652.toInt(),
            0xFF04030A.toInt(), 0xFF26214D.toInt(), 0xFF48F5FF.toInt(),
            0xFF625CE6.toInt(), 0xFF8CF5FF.toInt(), 0xFF36D8FF.toInt(), 0xFFA85CFF.toInt(),
            floatArrayOf(0.14f, 0.20f, 0.81f, 0.86f, 0.91f),
            floatArrayOf(54f, 46f, 48f, 58f, 44f),
            floatArrayOf(0.22f, 0.50f, 0.78f),
            floatArrayOf(0.25f, 0.76f, 0.50f, 0.40f),
            floatArrayOf(0.67f, 0.65f, 0.55f, 0.39f)
        ),
        TankThemeDef(
            TankBiomeId.AMAZON_BLACKWATER, "amazon_blackwater", "Amazon Blackwater",
            SpeciesId.TURQUOISE_DISCUS, SpeciesId.PIGEON_DISCUS,
            0xFF0C0702.toInt(), 0xFFE6A23C.toInt(), 0xFF452A0B.toInt(),
            0xFF060402.toInt(), 0xFF382412.toInt(), 0xFF2AD668.toInt(),
            0xFF996B33.toInt(), 0xFFFFD98C.toInt(), 0xFF6E4826.toInt(), 0xFFA8723E.toInt(),
            floatArrayOf(0.14f, 0.24f, 0.33f, 0.77f, 0.87f),
            floatArrayOf(78f, 64f, 52f, 68f, 76f),
            floatArrayOf(0.28f, 0.54f, 0.79f),
            floatArrayOf(0.29f, 0.49f, 0.72f, 0.61f),
            floatArrayOf(0.46f, 0.40f, 0.58f, 0.66f)
        ),
        TankThemeDef(
            TankBiomeId.MIDNIGHT_PIER, "midnight_pier", "Midnight Pier",
            SpeciesId.ROYAL_EMBER_ANGEL, SpeciesId.SILVER_MOON_ANGEL,
            0xFF050916.toInt(), 0xFF84B8E8.toInt(), 0xFF1A2E4D.toInt(),
            0xFF04060D.toInt(), 0xFF263B59.toInt(), 0xFF489CB8.toInt(),
            0xFF5A84B0.toInt(), 0xFFA6D8FF.toInt(), 0xFF344666.toInt(), 0xFFFFCE78.toInt(),
            floatArrayOf(0.11f, 0.19f, 0.78f, 0.86f, 0.92f),
            floatArrayOf(60f, 48f, 52f, 66f, 50f),
            floatArrayOf(0.30f, 0.54f, 0.76f),
            floatArrayOf(0.28f, 0.54f, 0.72f, 0.44f),
            floatArrayOf(0.42f, 0.52f, 0.60f, 0.36f)
        ),
        TankThemeDef(
            TankBiomeId.TORII_SHRINE, "torii_shrine", "Torii Shrine",
            SpeciesId.CELESTIAL_BETTA, SpeciesId.YAMABUKI_KOI,
            0xFF100A10.toInt(), 0xFFE4B09A.toInt(), 0xFF45262B.toInt(),
            0xFF090609.toInt(), 0xFF4E3238.toInt(), 0xFF5EC08A.toInt(),
            0xFFA6787E.toInt(), 0xFFFFDCC8.toInt(), 0xFF9C343A.toInt(), 0xFFFFCE78.toInt(),
            floatArrayOf(0.10f, 0.16f, 0.83f, 0.89f, 0.94f),
            floatArrayOf(64f, 52f, 56f, 68f, 54f),
            floatArrayOf(0.24f, 0.50f, 0.76f),
            floatArrayOf(0.34f, 0.66f, 0.50f, 0.44f),
            floatArrayOf(0.36f, 0.38f, 0.56f, 0.68f)
        ),
        TankThemeDef(
            TankBiomeId.SUNKEN_RUINS, "sunken_ruins", "Sunken Ruins",
            SpeciesId.SAPPHIRE_SWORDTAIL, SpeciesId.SUNSET_SWORDTAIL,
            0xFF030E0D.toInt(), 0xFF7CE0C0.toInt(), 0xFF16443A.toInt(),
            0xFF030A09.toInt(), 0xFF24564A.toInt(), 0xFF56D896.toInt(),
            0xFF4C9884.toInt(), 0xFF9CF5DC.toInt(), 0xFF28544A.toInt(), 0xFF6EB49C.toInt(),
            floatArrayOf(0.09f, 0.27f, 0.73f, 0.86f, 0.93f),
            floatArrayOf(58f, 46f, 50f, 62f, 48f),
            floatArrayOf(0.23f, 0.50f, 0.77f),
            floatArrayOf(0.24f, 0.76f, 0.50f, 0.40f),
            floatArrayOf(0.56f, 0.54f, 0.42f, 0.66f)
        ),
        TankThemeDef(
            TankBiomeId.COASTAL_CLIFFS, "coastal_cliffs", "Coastal Cliffs",
            SpeciesId.TURQUOISE_DISCUS, SpeciesId.OPAL_CLOWN,
            0xFF060A18.toInt(), 0xFF7ECCF2.toInt(), 0xFF1A365A.toInt(),
            0xFF040710.toInt(), 0xFF2A4668.toInt(), 0xFF62A8D6.toInt(),
            0xFF6C96C2.toInt(), 0xFFBCE4FF.toInt(), 0xFF2C3E5E.toInt(), 0xFFFFE098.toInt(),
            floatArrayOf(0.26f, 0.34f, 0.70f, 0.80f, 0.90f),
            floatArrayOf(54f, 44f, 48f, 60f, 48f),
            floatArrayOf(0.32f, 0.52f, 0.74f),
            floatArrayOf(0.29f, 0.72f, 0.50f, 0.41f),
            floatArrayOf(0.45f, 0.48f, 0.62f, 0.38f)
        ),
    )

    val babyPalettes: List<BabyPalette> = listOf(
        BabyPalette("Pearl Mint", 0xFF5CFFC4.toInt(), 0xFFE6FFF6.toInt()),
        BabyPalette("Soft Lavender", 0xFFD694FF.toInt(), 0xFFF7EBFF.toInt()),
        BabyPalette("Rose Blush", 0xFFFF78C4.toInt(), 0xFFFFE6F4.toInt()),
        BabyPalette("Lemon Gold", 0xFFFFE85C.toInt(), 0xFFFFFAD9.toInt()),
        BabyPalette("Periwinkle Sky", 0xFF7EB4FF.toInt(), 0xFFEBF3FF.toInt()),
    )

    val shellColors: IntArray = intArrayOf(
        0xFF7EC8E3.toInt(),
        0xFF8CE0C4.toInt(),
        0xFFC4A4F0.toInt(),
        0xFFE6C28B.toInt(),
    )

    fun getSpecies(id: SpeciesId): SpeciesDef = speciesList[id.id.coerceIn(0, speciesList.lastIndex)]

    fun getTank(id: TankBiomeId): TankThemeDef = tankList[id.id.coerceIn(0, tankList.lastIndex)]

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
            TankBiomeId.MIDNIGHT_PIER -> {
                val dl = (nx - 92f) * 0.010f
                val pierBank = 8f / (1f + dl * dl)
                baseSubY + 2f - pierBank
            }
            TankBiomeId.TORII_SHRINE -> {
                val gentle = 6f * kotlin.math.cos((nx - 240f) * 0.012f)
                baseSubY + 2f + gentle * 0.5f
            }
            TankBiomeId.SUNKEN_RUINS -> {
                val dl = (nx - 108f) * 0.013f
                val dr = (nx - 372f) * 0.013f
                val plinth = 10f / (1f + dl * dl) + 10f / (1f + dr * dr)
                baseSubY + 3f - plinth
            }
            TankBiomeId.COASTAL_CLIFFS -> {
                val dl = (nx - 64f) * 0.011f
                val dr = (nx - 420f) * 0.014f
                val ledge = 15f / (1f + dl * dl) + 10f / (1f + dr * dr)
                baseSubY + 5f - ledge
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
