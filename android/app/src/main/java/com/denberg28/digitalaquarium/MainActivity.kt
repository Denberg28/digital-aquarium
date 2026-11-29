package com.denberg28.digitalaquarium

import android.app.Activity
import android.app.WallpaperManager
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.content.pm.ActivityInfo
import android.content.res.Configuration
import android.graphics.Canvas
import android.graphics.Paint
import android.os.Build
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.view.Gravity
import android.view.View
import android.view.WindowInsets
import android.view.WindowInsetsController
import android.view.WindowManager
import android.widget.FrameLayout
import android.widget.Toast
import kotlin.math.cos
import kotlin.math.roundToInt
import kotlin.math.sin

// UI — Immersive fullscreen OLED Activity hosting AquariumView, subtle matte Gear button & minimal Settings
class MainActivity : Activity(), GearMenuSheet.Callbacks, BottleLetterSheet.Callbacks {

    private lateinit var aquariumView: AquariumView
    private lateinit var gearButton: GearIconButton
    private lateinit var gearMenu: GearMenuSheet
    private lateinit var bottleSheet: BottleLetterSheet
    private lateinit var soundEngine: AquariumSoundEngine
    private val bottleDeck = BottleMessageCatalog.Deck((System.nanoTime() xor 0xB0771EL).toInt())
    private var settings: AquariumSettings = AquariumSettings()

    private val handler = Handler(Looper.getMainLooper())
    private val autoDimRunnable = Runnable {
        if (!gearMenu.isShowing() && !bottleSheet.isShowing()) {
            gearButton.animate().alpha(0.20f).setDuration(600L).start()
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        settings = AquariumPrefs.load(this)
        applyOrientation(settings.orientationMode)

        soundEngine = AquariumSoundEngine(this).apply {
            setBiome(settings.biome, bloomChord = false)
            setLayers(rhodes = settings.calmPiano, waves = settings.oceanWaves, startIfActive = false)
        }

        val root = FrameLayout(this).apply {
            setBackgroundColor(0xFF000000.toInt())
        }

        aquariumView = AquariumView(this).apply {
            engine.reseed((System.nanoTime() xor System.currentTimeMillis()).toInt())
            engine.reset(
                biome = settings.biome,
                fish1 = if (settings.customPair) settings.fish1 else null,
                fish2 = if (settings.customPair) settings.fish2 else null,
            )
            onBiomeSwiped = { biome ->
                val theme = AquariumCatalog.getTank(biome)
                settings = if (settings.customPair) {
                    settings.copy(biome = biome)
                } else {
                    settings.copy(biome = biome, fish1 = theme.speciesA, fish2 = theme.speciesB)
                }
                AquariumPrefs.save(this@MainActivity, settings)
                soundEngine.setBiome(biome, bloomChord = true)
                if (gearMenu.isShowing()) gearMenu.refreshState(settings, isCurrentlyLandscape())
            }
            onFeedDropped = {
                soundEngine.playFeedChime()
            }
            onRippleTriggered = {
                soundEngine.playRippleNote()
            }
            onBottleTapped = {
                soundEngine.playBottleChime()
                if (gearMenu.isShowing()) gearMenu.hideMenu()
                bottleSheet.showNote(bottleDeck.nextNote())
            }
            onUserInteraction = {
                wakeGearButton()
            }
        }
        root.addView(
            aquariumView,
            FrameLayout.LayoutParams(FrameLayout.LayoutParams.MATCH_PARENT, FrameLayout.LayoutParams.MATCH_PARENT)
        )

        val density = resources.displayMetrics.density
        val gearSize = (42f * density).roundToInt()
        val gearLp = FrameLayout.LayoutParams(gearSize, gearSize).apply {
            gravity = Gravity.TOP or Gravity.END
            topMargin = (18f * density).roundToInt()
            marginEnd = (16f * density).roundToInt()
        }
        gearButton = GearIconButton(this).apply {
            contentDescription = "Settings"
            setOnClickListener {
                wakeGearButton()
                if (bottleSheet.isShowing()) bottleSheet.hideLetter()
                if (gearMenu.isShowing()) {
                    gearMenu.hideMenu()
                    scheduleGearAutoDim()
                } else {
                    gearMenu.showMenu(settings, isCurrentlyLandscape())
                }
            }
        }
        root.addView(gearButton, gearLp)

        gearMenu = GearMenuSheet(this, this)
        root.addView(
            gearMenu,
            FrameLayout.LayoutParams(FrameLayout.LayoutParams.MATCH_PARENT, FrameLayout.LayoutParams.MATCH_PARENT)
        )

        bottleSheet = BottleLetterSheet(this, this)
        root.addView(
            bottleSheet,
            FrameLayout.LayoutParams(FrameLayout.LayoutParams.MATCH_PARENT, FrameLayout.LayoutParams.MATCH_PARENT)
        )

        root.setOnApplyWindowInsetsListener { _, insets ->
            val topInset = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
                val cutout = insets.displayCutout?.safeInsetTop ?: 0
                val sys = insets.getInsetsIgnoringVisibility(WindowInsets.Type.statusBars()).top
                maxOf(cutout, sys)
            } else {
                @Suppress("DEPRECATION")
                insets.systemWindowInsetTop
            }
            val rightInset = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
                insets.displayCutout?.safeInsetRight ?: 0
            } else {
                0
            }
            aquariumView.topInsetPx = topInset.toFloat()
            val lp = gearButton.layoutParams as FrameLayout.LayoutParams
            lp.topMargin = topInset + (14f * density).roundToInt()
            lp.marginEnd = rightInset + (14f * density).roundToInt()
            gearButton.layoutParams = lp
            insets
        }

        setContentView(root)
        applyKeepScreenOn(settings.keepScreenOn)
        enterImmersiveMode()
        scheduleGearAutoDim()
    }

    override fun onResume() {
        super.onResume()
        enterImmersiveMode()
        aquariumView.startLoop()
        if (settings.calmPiano || settings.oceanWaves) soundEngine.start()
    }

    override fun onPause() {
        super.onPause()
        aquariumView.stopLoop()
        soundEngine.stop()
        handler.removeCallbacks(autoDimRunnable)
    }

    override fun onDestroy() {
        handler.removeCallbacksAndMessages(null)
        if (::soundEngine.isInitialized) {
            soundEngine.stop()
        }
        if (::aquariumView.isInitialized) {
            aquariumView.stopLoop()
        }
        super.onDestroy()
    }

    override fun onConfigurationChanged(newConfig: Configuration) {
        super.onConfigurationChanged(newConfig)
        enterImmersiveMode()
        if (::gearMenu.isInitialized) {
            gearMenu.refreshState(settings, newConfig.orientation == Configuration.ORIENTATION_LANDSCAPE)
        }
    }

    override fun onWindowFocusChanged(hasFocus: Boolean) {
        super.onWindowFocusChanged(hasFocus)
        if (hasFocus) enterImmersiveMode()
    }

    @Deprecated("Deprecated in Java")
    override fun onBackPressed() {
        if (bottleSheet.isShowing()) {
            bottleSheet.hideLetter()
            scheduleGearAutoDim()
        } else if (gearMenu.isShowing()) {
            gearMenu.hideMenu()
            scheduleGearAutoDim()
        } else {
            @Suppress("DEPRECATION")
            super.onBackPressed()
        }
    }

    // BottleLetterSheet.Callbacks
    override fun onAnotherBottleRequested() {
        soundEngine.playBottleChime()
        bottleSheet.showNote(bottleDeck.nextNote())
    }

    override fun onLetterClosed() {
        bottleSheet.hideLetter()
        scheduleGearAutoDim()
    }

    private fun isCurrentlyLandscape(): Boolean =
        resources.configuration.orientation == Configuration.ORIENTATION_LANDSCAPE

    private fun applyOrientation(mode: OrientationMode) {
        requestedOrientation = when (mode) {
            OrientationMode.PORTRAIT -> ActivityInfo.SCREEN_ORIENTATION_SENSOR_PORTRAIT
            OrientationMode.LANDSCAPE -> ActivityInfo.SCREEN_ORIENTATION_SENSOR_LANDSCAPE
            OrientationMode.AUTO -> ActivityInfo.SCREEN_ORIENTATION_UNSPECIFIED
        }
    }

    private fun wakeGearButton() {
        handler.removeCallbacks(autoDimRunnable)
        gearButton.animate().cancel()
        gearButton.animate().alpha(0.88f).setDuration(150L).start()
        scheduleGearAutoDim()
    }

    private fun scheduleGearAutoDim() {
        handler.removeCallbacks(autoDimRunnable)
        handler.postDelayed(autoDimRunnable, 3500L)
    }

    private fun enterImmersiveMode() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
            @Suppress("DEPRECATION")
            window.setDecorFitsSystemWindows(false)
            window.insetsController?.let { controller ->
                controller.hide(WindowInsets.Type.statusBars() or WindowInsets.Type.navigationBars())
                controller.systemBarsBehavior = WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE
            }
        } else {
            @Suppress("DEPRECATION")
            window.decorView.systemUiVisibility = (
                View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY or
                    View.SYSTEM_UI_FLAG_LAYOUT_STABLE or
                    View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION or
                    View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN or
                    View.SYSTEM_UI_FLAG_HIDE_NAVIGATION or
                    View.SYSTEM_UI_FLAG_FULLSCREEN
                )
        }
    }

    private fun applyKeepScreenOn(enabled: Boolean) {
        if (enabled) {
            window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        } else {
            window.clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        }
    }

    // GearMenuSheet.Callbacks
    override fun onSelectBiome(biome: TankBiomeId) {
        val theme = AquariumCatalog.getTank(biome)
        aquariumView.engine.selectTank(biome, preserveCustomFish = settings.customPair)
        settings = if (settings.customPair) {
            settings.copy(biome = biome)
        } else {
            settings.copy(biome = biome, fish1 = theme.speciesA, fish2 = theme.speciesB)
        }
        AquariumPrefs.save(this, settings)
        soundEngine.setBiome(biome, bloomChord = true)
        gearMenu.refreshState(settings, isCurrentlyLandscape())
    }

    override fun onSelectFish(slot: Int, species: SpeciesId) {
        aquariumView.engine.setFishSpecies(slot, species)
        val theme = AquariumCatalog.getTank(settings.biome)
        val nextF1 = if (slot == 0) species else settings.fish1
        val nextF2 = if (slot == 1) species else settings.fish2
        val isCustom = (nextF1 != theme.speciesA || nextF2 != theme.speciesB)
        settings = settings.copy(fish1 = nextF1, fish2 = nextF2, customPair = isCustom)
        AquariumPrefs.save(this, settings)
        gearMenu.refreshState(settings, isCurrentlyLandscape())
    }

    override fun onUseNativePair() {
        aquariumView.engine.useNativePair()
        val theme = AquariumCatalog.getTank(settings.biome)
        settings = settings.copy(fish1 = theme.speciesA, fish2 = theme.speciesB, customPair = false)
        AquariumPrefs.save(this, settings)
        gearMenu.refreshState(settings, isCurrentlyLandscape(), scrollToSelected = true)
    }

    override fun onToggleOrientation() {
        val nextMode = if (isCurrentlyLandscape()) OrientationMode.PORTRAIT else OrientationMode.LANDSCAPE
        settings = settings.copy(orientationMode = nextMode)
        AquariumPrefs.save(this, settings)
        applyOrientation(nextMode)
        gearMenu.refreshState(settings, isLandscape = (nextMode == OrientationMode.LANDSCAPE))
    }

    override fun onRandomizeMix() {
        aquariumView.engine.randomizeMix()
        settings = settings.copy(
            biome = aquariumView.engine.activeTank,
            fish1 = aquariumView.engine.fishes[0].species,
            fish2 = aquariumView.engine.fishes[1].species,
            customPair = aquariumView.engine.customPair,
        )
        AquariumPrefs.save(this, settings)
        soundEngine.setBiome(settings.biome, bloomChord = true)
        gearMenu.refreshState(settings, isCurrentlyLandscape(), scrollToSelected = true)
    }

    override fun onCalmPianoToggle(enabled: Boolean) {
        settings = settings.copy(calmPiano = enabled)
        soundEngine.setLayers(rhodes = enabled, waves = settings.oceanWaves)
        AquariumPrefs.save(this, settings)
    }

    override fun onOceanWavesToggle(enabled: Boolean) {
        settings = settings.copy(oceanWaves = enabled)
        soundEngine.setLayers(rhodes = settings.calmPiano, waves = enabled)
        AquariumPrefs.save(this, settings)
    }

    override fun onKeepScreenOnToggle(enabled: Boolean) {
        settings = settings.copy(keepScreenOn = enabled)
        applyKeepScreenOn(enabled)
        AquariumPrefs.save(this, settings)
    }

    override fun onSetLiveWallpaper() {
        try {
            val intent = Intent(WallpaperManager.ACTION_CHANGE_LIVE_WALLPAPER).apply {
                putExtra(
                    WallpaperManager.EXTRA_LIVE_WALLPAPER_COMPONENT,
                    ComponentName(this@MainActivity, AquariumWallpaperService::class.java)
                )
            }
            startActivity(intent)
        } catch (_: Exception) {
            try {
                startActivity(Intent(WallpaperManager.ACTION_LIVE_WALLPAPER_CHOOSER))
            } catch (_: Exception) {
                Toast.makeText(this, "Live wallpapers are not supported on this device.", Toast.LENGTH_SHORT).show()
            }
        }
    }

    override fun onCloseRequested() {
        gearMenu.hideMenu()
        scheduleGearAutoDim()
    }
}

// UI — Minimal matte dark-slate vector gear button
private class GearIconButton(context: Context) : View(context) {

    private val bgPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        style = Paint.Style.FILL
        color = 0xB8111317.toInt()
    }
    private val borderPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        style = Paint.Style.STROKE
        color = 0xFF343A45.toInt()
    }
    private val gearPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        style = Paint.Style.STROKE
        strokeCap = Paint.Cap.ROUND
        strokeJoin = Paint.Join.ROUND
        color = 0xFFC5CDD8.toInt()
    }

    init {
        isClickable = true
        isFocusable = true
    }

    override fun onDraw(canvas: Canvas) {
        val cx = width * 0.5f
        val cy = height * 0.5f
        val r = minOf(width, height) * 0.45f
        val density = resources.displayMetrics.density

        canvas.drawCircle(cx, cy, r, bgPaint)
        borderPaint.strokeWidth = 1.1f * density
        canvas.drawCircle(cx, cy, r, borderPaint)

        gearPaint.strokeWidth = 1.7f * density
        val innerR = r * 0.24f
        val midR = r * 0.47f
        val outerR = r * 0.63f
        canvas.drawCircle(cx, cy, innerR, gearPaint)
        canvas.drawCircle(cx, cy, midR, gearPaint)

        for (i in 0 until 8) {
            val angle = i * (Math.PI / 4.0)
            val ca = cos(angle).toFloat()
            val sa = sin(angle).toFloat()
            canvas.drawLine(cx + ca * midR, cy + sa * midR, cx + ca * outerR, cy + sa * outerR, gearPaint)
        }
    }
}
