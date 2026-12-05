package com.denberg28.pixelbone

import kotlin.math.PI
import kotlin.math.sin

// ---------------------------------------------------------------------------
// Catalog — 6 Nocturnal Campfire Worlds & 6 Armored Skeleton Adventurer Styles
// ---------------------------------------------------------------------------
enum class CampBiomeId(val index: Int) {
    WHISPERING_PINES(0),
    BIRCH_LANTERN(1),
    AUTUMN_RIDGE(2),
    SHRINE_WOODS(3),
    RUINED_TOWER(4),
    MISTY_LAKE(5);

    companion object {
        fun fromIndex(idx: Int): CampBiomeId =
            entries.getOrElse(idx) { WHISPERING_PINES }
    }
}

enum class SkeletonStyleId(val index: Int) {
    WANDERER(0),
    EMBER_KNIGHT(1),
    MOSS_DRUID(2),
    STAR_MAGE(3),
    FROST_NOMAD(4),
    CAMP_COOK(5);

    companion object {
        fun fromIndex(idx: Int): SkeletonStyleId =
            entries.getOrElse(idx) { WANDERER }
    }
}

enum class OrientationMode(val index: Int) {
    LANDSCAPE(0),
    PORTRAIT(1);

    companion object {
        fun fromIndex(idx: Int): OrientationMode =
            entries.getOrElse(idx) { PORTRAIT }
    }
}

data class CampBiomeDef(
    val id: CampBiomeId,
    val name: String,
    val shortName: String,
    val skyTop: Int,
    val treeFar: Int,
    val treeNear: Int,
    val treeHighlight: Int,
    val groundFill: Int,
    val groundEdge: Int,
    val grassColor: Int,
    val fireOuter: Int,
    val fireInner: Int,
    val fireCore: Int,
    val fireflyPrimary: Int,
    val fireflySecondary: Int,
    val moonColor: Int,
    val hasFallingLeaves: Boolean = false,
    val leafColor: Int = 0xFFE67A42.toInt(),
    val isLakeMirror: Boolean = false,
)

data class SkeletonStyleDef(
    val id: SkeletonStyleId,
    val name: String,
    val shortName: String,
    val bonePrimary: Int,
    val boneHighlight: Int,
    val eyeGlow: Int,
    val scarfColor: Int,
    val scarfAccent: Int,
    val hatAccent: Int,
    val heartGlow: Int,
    val armorPlate: Int,
    val armorEdge: Int,
    val armorTrim: Int,
    val leatherDark: Int,
)

object CampfireCatalog {

    val biomeList: List<CampBiomeDef> = listOf(
        CampBiomeDef(
            id = CampBiomeId.WHISPERING_PINES,
            name = "Whispering Pines",
            shortName = "Pines",
            skyTop = 0xFF0A1422.toInt(),
            treeFar = 0xFF0E1D28.toInt(),
            treeNear = 0xFF152936.toInt(),
            treeHighlight = 0xFF427A8A.toInt(),
            groundFill = 0xFF081016.toInt(),
            groundEdge = 0xFF3A6674.toInt(),
            grassColor = 0xFF4AA88C.toInt(),
            fireOuter = 0xFFFF7A2F.toInt(),
            fireInner = 0xFFFFC24D.toInt(),
            fireCore = 0xFFFFF6D6.toInt(),
            fireflyPrimary = 0xFFFFE082.toInt(),
            fireflySecondary = 0xFFD0F0FF.toInt(),
            moonColor = 0xFFF5EBD2.toInt(),
        ),
        CampBiomeDef(
            id = CampBiomeId.BIRCH_LANTERN,
            name = "Lantern Birch Grove",
            shortName = "Birch",
            skyTop = 0xFF091820.toInt(),
            treeFar = 0xFF16242C.toInt(),
            treeNear = 0xFF283C44.toInt(),
            treeHighlight = 0xFFA2CAD4.toInt(),
            groundFill = 0xFF081214.toInt(),
            groundEdge = 0xFF4A8C86.toInt(),
            grassColor = 0xFF62C8A8.toInt(),
            fireOuter = 0xFFFF8838.toInt(),
            fireInner = 0xFFFFD066.toInt(),
            fireCore = 0xFFFFF8E2.toInt(),
            fireflyPrimary = 0xFFB8FFD0.toInt(),
            fireflySecondary = 0xFFFFE08A.toInt(),
            moonColor = 0xFFE8F4EE.toInt(),
        ),
        CampBiomeDef(
            id = CampBiomeId.AUTUMN_RIDGE,
            name = "Autumn Ridge",
            shortName = "Autumn",
            skyTop = 0xFF1A101E.toInt(),
            treeFar = 0xFF22161E.toInt(),
            treeNear = 0xFF341E22.toInt(),
            treeHighlight = 0xFFB86A54.toInt(),
            groundFill = 0xFF100A0C.toInt(),
            groundEdge = 0xFF8C4E3C.toInt(),
            grassColor = 0xFFD4824E.toInt(),
            fireOuter = 0xFFFF5E2E.toInt(),
            fireInner = 0xFFFFB84A.toInt(),
            fireCore = 0xFFFFF4CC.toInt(),
            fireflyPrimary = 0xFFFFD678.toInt(),
            fireflySecondary = 0xFFFF9E72.toInt(),
            moonColor = 0xFFFFE4B8.toInt(),
            hasFallingLeaves = true,
            leafColor = 0xFFE87846.toInt(),
        ),
        CampBiomeDef(
            id = CampBiomeId.SHRINE_WOODS,
            name = "Ancient Shrine Woods",
            shortName = "Shrine",
            skyTop = 0xFF120E1C.toInt(),
            treeFar = 0xFF1C1420.toInt(),
            treeNear = 0xFF2E1A22.toInt(),
            treeHighlight = 0xFFC86862.toInt(),
            groundFill = 0xFF0A0810.toInt(),
            groundEdge = 0xFF7A4448.toInt(),
            grassColor = 0xFF6AB49A.toInt(),
            fireOuter = 0xFFFF6636.toInt(),
            fireInner = 0xFFFFC456.toInt(),
            fireCore = 0xFFFFF5DC.toInt(),
            fireflyPrimary = 0xFFFFDE88.toInt(),
            fireflySecondary = 0xFFFFB2A8.toInt(),
            moonColor = 0xFFF8E6CE.toInt(),
            hasFallingLeaves = true,
            leafColor = 0xFFD9645A.toInt(),
        ),
        CampBiomeDef(
            id = CampBiomeId.RUINED_TOWER,
            name = "Ruined Watchtower",
            shortName = "Ruins",
            skyTop = 0xFF0A1024.toInt(),
            treeFar = 0xFF141C2E.toInt(),
            treeNear = 0xFF222E44.toInt(),
            treeHighlight = 0xFF7EA2D4.toInt(),
            groundFill = 0xFF080C16.toInt(),
            groundEdge = 0xFF5674A4.toInt(),
            grassColor = 0xFF68A6B8.toInt(),
            fireOuter = 0xFF42C8FF.toInt(),
            fireInner = 0xFFA2F2FF.toInt(),
            fireCore = 0xFFFFFFFF.toInt(),
            fireflyPrimary = 0xFFA6EAFF.toInt(),
            fireflySecondary = 0xFFFFE092.toInt(),
            moonColor = 0xFFDCEBFF.toInt(),
        ),
        CampBiomeDef(
            id = CampBiomeId.MISTY_LAKE,
            name = "Misty Lakeside Camp",
            shortName = "Lakeside",
            skyTop = 0xFF081422.toInt(),
            treeFar = 0xFF0F202E.toInt(),
            treeNear = 0xFF183040.toInt(),
            treeHighlight = 0xFF6CB2CA.toInt(),
            groundFill = 0xFF061018.toInt(),
            groundEdge = 0xFF4886A0.toInt(),
            grassColor = 0xFF56B8A8.toInt(),
            fireOuter = 0xFFFF8236.toInt(),
            fireInner = 0xFFFFC858.toInt(),
            fireCore = 0xFFFFF6DE.toInt(),
            fireflyPrimary = 0xFFFFE28A.toInt(),
            fireflySecondary = 0xFF9CE8FF.toInt(),
            moonColor = 0xFFF2ECE0.toInt(),
            isLakeMirror = true,
        ),
    )

    val skeletonList: List<SkeletonStyleDef> = listOf(
        SkeletonStyleDef(
            id = SkeletonStyleId.WANDERER,
            name = "Ashen Knight",
            shortName = "Ashen",
            bonePrimary = 0xFFEBF0F7.toInt(),
            boneHighlight = 0xFFFFFFFF.toInt(),
            eyeGlow = 0xFFFFC85C.toInt(),
            scarfColor = 0xFFB83E32.toInt(),
            scarfAccent = 0xFFFF8F66.toInt(),
            hatAccent = 0xFF64788E.toInt(),
            heartGlow = 0xFFFF883C.toInt(),
            armorPlate = 0xFF283442.toInt(),
            armorEdge = 0xFF9FB6CC.toInt(),
            armorTrim = 0xFFD9A85C.toInt(),
            leatherDark = 0xFF4A2E1E.toInt(),
        ),
        SkeletonStyleDef(
            id = SkeletonStyleId.EMBER_KNIGHT,
            name = "Cinder Paladin",
            shortName = "Cinder",
            bonePrimary = 0xFFE6ECF4.toInt(),
            boneHighlight = 0xFFFFFFFF.toInt(),
            eyeGlow = 0xFFFF9A3A.toInt(),
            scarfColor = 0xFFC87D2E.toInt(),
            scarfAccent = 0xFFFFD87A.toInt(),
            hatAccent = 0xFFB0C4D8.toInt(),
            heartGlow = 0xFFFF6E2E.toInt(),
            armorPlate = 0xFF34404E.toInt(),
            armorEdge = 0xFFCBD9E8.toInt(),
            armorTrim = 0xFFEDBC58.toInt(),
            leatherDark = 0xFF422A1D.toInt(),
        ),
        SkeletonStyleDef(
            id = SkeletonStyleId.MOSS_DRUID,
            name = "Bramble Warden",
            shortName = "Warden",
            bonePrimary = 0xFFE8F4EC.toInt(),
            boneHighlight = 0xFFF8FFF8.toInt(),
            eyeGlow = 0xFF72FFCA.toInt(),
            scarfColor = 0xFF2E7E5C.toInt(),
            scarfAccent = 0xFF8CEAB8.toInt(),
            hatAccent = 0xFF56D48A.toInt(),
            heartGlow = 0xFF4AEAA8.toInt(),
            armorPlate = 0xFF223830.toInt(),
            armorEdge = 0xFF84C6AA.toInt(),
            armorTrim = 0xFFC8A45E.toInt(),
            leatherDark = 0xFF3A2E1E.toInt(),
        ),
        SkeletonStyleDef(
            id = SkeletonStyleId.STAR_MAGE,
            name = "Astral Watcher",
            shortName = "Watcher",
            bonePrimary = 0xFFECEFFF.toInt(),
            boneHighlight = 0xFFFFFFFF.toInt(),
            eyeGlow = 0xFF6CE6FF.toInt(),
            scarfColor = 0xFF3E4BC0.toInt(),
            scarfAccent = 0xFFA4BAFF.toInt(),
            hatAccent = 0xFF3642A2.toInt(),
            heartGlow = 0xFF5CD2FF.toInt(),
            armorPlate = 0xFF202A48.toInt(),
            armorEdge = 0xFF94ACE8.toInt(),
            armorTrim = 0xFFE2C478.toInt(),
            leatherDark = 0xFF2B2542.toInt(),
        ),
        SkeletonStyleDef(
            id = SkeletonStyleId.FROST_NOMAD,
            name = "Boreal Knight",
            shortName = "Boreal",
            bonePrimary = 0xFFE0F4FF.toInt(),
            boneHighlight = 0xFFFFFFFF.toInt(),
            eyeGlow = 0xFF9CEBFF.toInt(),
            scarfColor = 0xFF3282AC.toInt(),
            scarfAccent = 0xFFB0E8FF.toInt(),
            hatAccent = 0xFF88D4F2.toInt(),
            heartGlow = 0xFF6ED8FF.toInt(),
            armorPlate = 0xFF263E52.toInt(),
            armorEdge = 0xFFB0DDF4.toInt(),
            armorTrim = 0xFFDCEEFB.toInt(),
            leatherDark = 0xFF2D3A46.toInt(),
        ),
        SkeletonStyleDef(
            id = SkeletonStyleId.CAMP_COOK,
            name = "Hearth Sentinel",
            shortName = "Hearth",
            bonePrimary = 0xFFF6F0E6.toInt(),
            boneHighlight = 0xFFFFFFFF.toInt(),
            eyeGlow = 0xFFFFD46A.toInt(),
            scarfColor = 0xFFB86632.toInt(),
            scarfAccent = 0xFFFFC884.toInt(),
            hatAccent = 0xFF705848.toInt(),
            heartGlow = 0xFFFFA64C.toInt(),
            armorPlate = 0xFF42342A.toInt(),
            armorEdge = 0xFFC8A68B.toInt(),
            armorTrim = 0xFFEAC074.toInt(),
            leatherDark = 0xFF563622.toInt(),
        ),
    )

    fun biome(id: CampBiomeId): CampBiomeDef = biomeList[id.index]
    fun skeleton(id: SkeletonStyleId): SkeletonStyleDef = skeletonList[id.index]

    /** Normalized ground horizon contour in world units. */
    fun groundSurfaceY(xU: Float, worldW: Float, groundBaseY: Float, biome: CampBiomeId): Float {
        val u = (xU / worldW.coerceAtLeast(1f)).coerceIn(0f, 1f)
        val wave = when (biome) {
            CampBiomeId.WHISPERING_PINES -> sin(u * PI.toFloat()) * -9f + sin(u * 2f * PI.toFloat()) * 3f
            CampBiomeId.BIRCH_LANTERN -> sin(u * PI.toFloat() + 0.4f) * -7f
            CampBiomeId.AUTUMN_RIDGE -> (u - 0.5f) * 14f - sin(u * PI.toFloat()) * 10f
            CampBiomeId.SHRINE_WOODS -> sin(u * PI.toFloat()) * -6f
            CampBiomeId.RUINED_TOWER -> sin(u * PI.toFloat() * 1.4f) * -8f
            CampBiomeId.MISTY_LAKE -> sin(u * PI.toFloat()) * -5f
        }
        return groundBaseY + wave
    }
}
