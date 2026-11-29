package com.denberg28.digitalaquarium

import android.content.Context
import android.content.SharedPreferences

// Storage — Sanitized local persistence synced between MainActivity Settings and Live WallpaperService
enum class OrientationMode(val id: Int) {
    AUTO(0),
    PORTRAIT(1),
    LANDSCAPE(2);

    companion object {
        fun fromId(raw: Int): OrientationMode = entries.getOrElse(raw) { AUTO }
    }
}

data class AquariumSettings(
    val biome: TankBiomeId = TankBiomeId.IWAGUMI_NATURE,
    val fish1: SpeciesId = SpeciesId.NEON_DRIFT,
    val fish2: SpeciesId = SpeciesId.EMBER_TETRA,
    val customPair: Boolean = false,
    val keepScreenOn: Boolean = true,
    val orientationMode: OrientationMode = OrientationMode.AUTO,
    val calmPiano: Boolean = true,
    val oceanWaves: Boolean = true,
)

object AquariumPrefs {
    const val PREFS_NAME = "digital_aquarium_prefs"
    private const val KEY_BIOME = "active_biome_id"
    private const val KEY_FISH_1 = "fish_1_species_id"
    private const val KEY_FISH_2 = "fish_2_species_id"
    private const val KEY_CUSTOM_PAIR = "custom_pair"
    private const val KEY_KEEP_SCREEN_ON = "keep_screen_on"
    private const val KEY_ORIENTATION_MODE = "orientation_mode"
    private const val KEY_CALM_PIANO = "calm_piano"
    private const val KEY_OCEAN_WAVES = "ocean_waves"
    private const val LEGACY_KEY_BRIGHTNESS = "brightness_norm"
    private const val LEGACY_KEY_CRISP_GLOW = "crisp_glow"

    fun prefs(context: Context): SharedPreferences =
        context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)

    fun load(context: Context): AquariumSettings {
        val sp = prefs(context)
        val rawBiome = sp.getInt(KEY_BIOME, TankBiomeId.IWAGUMI_NATURE.id)
        val biome = TankBiomeId.entries.getOrElse(rawBiome) { TankBiomeId.IWAGUMI_NATURE }
        val theme = AquariumCatalog.getTank(biome)
        val customPair = sp.getBoolean(KEY_CUSTOM_PAIR, false)
        val fish1 = if (customPair) {
            SpeciesId.fromId(sp.getInt(KEY_FISH_1, theme.speciesA.id))
        } else {
            theme.speciesA
        }
        val fish2 = if (customPair) {
            SpeciesId.fromId(sp.getInt(KEY_FISH_2, theme.speciesB.id))
        } else {
            theme.speciesB
        }
        val orientation = OrientationMode.fromId(sp.getInt(KEY_ORIENTATION_MODE, OrientationMode.AUTO.id))
        return AquariumSettings(
            biome = biome,
            fish1 = fish1,
            fish2 = fish2,
            customPair = customPair,
            keepScreenOn = sp.getBoolean(KEY_KEEP_SCREEN_ON, true),
            orientationMode = orientation,
            calmPiano = sp.getBoolean(KEY_CALM_PIANO, true),
            oceanWaves = sp.getBoolean(KEY_OCEAN_WAVES, true),
        )
    }

    fun save(context: Context, settings: AquariumSettings) {
        prefs(context).edit()
            .putInt(KEY_BIOME, settings.biome.id)
            .putInt(KEY_FISH_1, settings.fish1.id)
            .putInt(KEY_FISH_2, settings.fish2.id)
            .putBoolean(KEY_CUSTOM_PAIR, settings.customPair)
            .putBoolean(KEY_KEEP_SCREEN_ON, settings.keepScreenOn)
            .putInt(KEY_ORIENTATION_MODE, settings.orientationMode.id)
            .putBoolean(KEY_CALM_PIANO, settings.calmPiano)
            .putBoolean(KEY_OCEAN_WAVES, settings.oceanWaves)
            .remove(LEGACY_KEY_BRIGHTNESS)
            .remove(LEGACY_KEY_CRISP_GLOW)
            .apply()
    }
}
