package com.denberg28.pixelbone

import android.content.Context

// ---------------------------------------------------------------------------
// Storage — Synchronized Settings for Pixel Bone App & Live Wallpaper
// ---------------------------------------------------------------------------
data class BoneSettings(
    val activeBiome: CampBiomeId = CampBiomeId.WHISPERING_PINES,
    val activeStyle: SkeletonStyleId = SkeletonStyleId.WANDERER,
    val keepScreenOn: Boolean = true,
    val bonfireAudioEnabled: Boolean = true,
    val campfireChordsEnabled: Boolean = false,
    val orientationMode: OrientationMode = OrientationMode.PORTRAIT,
)

object BonePrefs {
    private const val PREFS_NAME = "pixel_bone_prefs"
    private const val KEY_BIOME = "active_biome"
    private const val KEY_STYLE = "active_style"
    private const val KEY_KEEP_ON = "keep_screen_on"
    private const val KEY_BONFIRE_AUDIO = "bonfire_audio"
    private const val KEY_CHORDS_AUDIO = "campfire_chords"
    private const val KEY_ORIENTATION = "orientation_mode"

    fun load(context: Context): BoneSettings {
        val sp = context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
        return BoneSettings(
            activeBiome = CampBiomeId.fromIndex(sp.getInt(KEY_BIOME, CampBiomeId.WHISPERING_PINES.index)),
            activeStyle = SkeletonStyleId.fromIndex(sp.getInt(KEY_STYLE, SkeletonStyleId.WANDERER.index)),
            keepScreenOn = sp.getBoolean(KEY_KEEP_ON, true),
            bonfireAudioEnabled = sp.getBoolean(KEY_BONFIRE_AUDIO, true),
            campfireChordsEnabled = sp.getBoolean(KEY_CHORDS_AUDIO, false),
            orientationMode = OrientationMode.fromIndex(sp.getInt(KEY_ORIENTATION, OrientationMode.PORTRAIT.index)),
        )
    }

    fun save(context: Context, settings: BoneSettings) {
        context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE).edit()
            .putInt(KEY_BIOME, settings.activeBiome.index)
            .putInt(KEY_STYLE, settings.activeStyle.index)
            .putBoolean(KEY_KEEP_ON, settings.keepScreenOn)
            .putBoolean(KEY_BONFIRE_AUDIO, settings.bonfireAudioEnabled)
            .putBoolean(KEY_CHORDS_AUDIO, settings.campfireChordsEnabled)
            .putInt(KEY_ORIENTATION, settings.orientationMode.index)
            .apply()
    }
}
