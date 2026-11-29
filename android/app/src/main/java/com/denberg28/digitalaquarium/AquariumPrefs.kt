package com.denberg28.digitalaquarium

import android.content.Context
import android.content.SharedPreferences

// Storage — Shared persistence synced between MainActivity Gear Menu and Live WallpaperService
data class AquariumSettings(
    val biome: TankBiomeId = TankBiomeId.IWAGUMI_NATURE,
    val fish1: SpeciesId = SpeciesId.NEON_DRIFT,
    val fish2: SpeciesId = SpeciesId.EMBER_TETRA,
    val customPair: Boolean = false,
    val brightnessNorm: Float = 0.72f,
    val keepScreenOn: Boolean = true,
    val crispGlow: Boolean = false,
)

object AquariumPrefs {
    const val PREFS_NAME = "digital_aquarium_prefs"
    private const val KEY_BIOME = "active_biome_id"
    private const val KEY_FISH_1 = "fish_1_species_id"
    private const val KEY_FISH_2 = "fish_2_species_id"
    private const val KEY_CUSTOM_PAIR = "custom_pair"
    private const val KEY_BRIGHTNESS = "brightness_norm"
    private const val KEY_KEEP_SCREEN_ON = "keep_screen_on"
    private const val KEY_CRISP_GLOW = "crisp_glow"

    fun prefs(context: Context): SharedPreferences =
        context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)

    fun load(context: Context): AquariumSettings {
        val sp = prefs(context)
        val biome = TankBiomeId.fromId(sp.getInt(KEY_BIOME, TankBiomeId.IWAGUMI_NATURE.id))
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
        return AquariumSettings(
            biome = biome,
            fish1 = fish1,
            fish2 = fish2,
            customPair = customPair,
            brightnessNorm = sp.getFloat(KEY_BRIGHTNESS, 0.72f).coerceIn(0f, 1f),
            keepScreenOn = sp.getBoolean(KEY_KEEP_SCREEN_ON, true),
            crispGlow = sp.getBoolean(KEY_CRISP_GLOW, false),
        )
    }

    fun save(context: Context, settings: AquariumSettings) {
        prefs(context).edit()
            .putInt(KEY_BIOME, settings.biome.id)
            .putInt(KEY_FISH_1, settings.fish1.id)
            .putInt(KEY_FISH_2, settings.fish2.id)
            .putBoolean(KEY_CUSTOM_PAIR, settings.customPair)
            .putFloat(KEY_BRIGHTNESS, settings.brightnessNorm.coerceIn(0f, 1f))
            .putBoolean(KEY_KEEP_SCREEN_ON, settings.keepScreenOn)
            .putBoolean(KEY_CRISP_GLOW, settings.crispGlow)
            .apply()
    }
}
