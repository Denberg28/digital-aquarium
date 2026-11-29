package com.denberg28.digitalaquarium

import android.app.Activity
import android.app.WallpaperManager
import android.content.ComponentName
import android.content.Context
import android.content.Intent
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
import kotlin.math.pow
import kotlin.math.roundToInt
import kotlin.math.sin

// UI — Immersive fullscreen OLED Activity hosting AquariumView, auto-dimming Gear button & GearMenuSheet
class MainActivity : Activity(), GearMenuSheet.Callbacks {

    private lateinit var aquariumView: AquariumView
    private lateinit var gearButton: GearIconButton
    private lateinit var gearMenu: GearMenuSheet
    private var settings: AquariumSettings = AquariumSettings()

    private val handler = Handler(Looper.getMainLooper())
    private val autoDimRunnable = Runnable {
        if (!gearMenu.isShowing()) {
            gearButton.animate().alpha(0.24f).setDuration(600L).start()
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        settings = AquariumPrefs.load(this)

        val root = FrameLayout(this).apply {
            setBackgroundColor(0xFF000000.toInt())
        }

        aquariumView = AquariumView(this).apply {
            renderer.crispGlowEnabled = settings.crispGlow
            engine.reset(
                biome = settings.biome,
                fish1 = if (settings.customPair) settings.fish1 else null,
                fish2 = if (settings.customPair) settings.fish2 else null,
            )
            engine.setBrightnessNorm(settings.brightnessNorm, showHud = false)
            onBrightnessChanged = { norm ->
                settings = settings.copy(brightnessNorm = norm)
                applyWindowBrightness(norm)
                AquariumPrefs.save(this@MainActivity, settings)
                if (gearMenu.isShowing()) gearMenu.refreshState(settings)
            }
            onBiomeSwiped = { biome ->
                val theme = AquariumCatalog.getTank(biome)
                settings = if (settings.customPair) {
                    settings.copy(biome = biome)
                } else {
                    settings.copy(biome = biome, fish1 = theme.speciesA, fish2 = theme.speciesB)
                }
                AquariumPrefs.save(this@MainActivity, settings)
                gearButton.accentColor = theme.surfaceLineColor
                if (gearMenu.isShowing()) gearMenu.refreshState(settings)
            }
            onUserInteraction = {
                wakeGearButton()
            }
        }
        root.addView(aquariumView, FrameLayout.LayoutParams(FrameLayout.LayoutParams.MATCH_PARENT, FrameLayout.LayoutParams.MATCH_PARENT))

        val density = resources.displayMetrics.density
        val gearSize = (44f * density).roundToInt()
        val gearLp = FrameLayout.LayoutParams(gearSize, gearSize).apply {
            gravity = Gravity.TOP or Gravity.END
            topMargin = (18f * density).roundToInt()
            marginEnd = (16f * density).roundToInt()
        }
        gearButton = GearIconButton(this).apply {
            accentColor = AquariumCatalog.getTank(settings.biome).surfaceLineColor
            contentDescription = "Aquarium Settings"
            setOnClickListener {
                wakeGearButton()
                if (gearMenu.isShowing()) {
                    gearMenu.hideMenu()
                    scheduleGearAutoDim()
                } else {
                    gearMenu.showMenu(settings)
                }
            }
        }
        root.addView(gearButton, gearLp)

        gearMenu = GearMenuSheet(this, this)
        root.addView(gearMenu, FrameLayout.LayoutParams(FrameLayout.LayoutParams.MATCH_PARENT, FrameLayout.LayoutParams.MATCH_PARENT))

        // Respect display cutout / status bar insets cleanly in both portrait & landscape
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
        applyWindowBrightness(settings.brightnessNorm)
        enterImmersiveMode()
        scheduleGearAutoDim()
    }

    override fun onResume() {
        super.onResume()
        enterImmersiveMode()
        aquariumView.startLoop()
    }

    override fun onPause() {
        super.onPause()
        aquariumView.stopLoop()
        handler.removeCallbacks(autoDimRunnable)
    }

    override fun onWindowFocusChanged(hasFocus: Boolean) {
        super.onWindowFocusChanged(hasFocus)
        if (hasFocus) enterImmersiveMode()
    }

    @Deprecated("Deprecated in Java")
    override fun onBackPressed() {
        if (gearMenu.isShowing()) {
            gearMenu.hideMenu()
            scheduleGearAutoDim()
        } else {
            @Suppress("DEPRECATION")
            super.onBackPressed()
        }
    }

    private fun wakeGearButton() {
        handler.removeCallbacks(autoDimRunnable)
        gearButton.animate().cancel()
        gearButton.animate().alpha(0.92f).setDuration(150L).start()
        scheduleGearAutoDim()
    }

    private fun scheduleGearAutoDim() {
        handler.removeCallbacks(autoDimRunnable)
        handler.postDelayed(autoDimRunnable, 3500L)
    }

    private fun enterImmersiveMode() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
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

    // UI — Perceptual gamma 1.8 brightness curve matching ESP32 anti-bleed calibration
    private fun applyWindowBrightness(norm: Float) {
        val u = norm.coerceIn(0f, 1f)
        val curved = 0.02f + u.toDouble().pow(1.8).toFloat() * 0.98f
        val lp = window.attributes
        lp.screenBrightness = curved
        window.attributes = lp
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
        gearButton.accentColor = theme.surfaceLineColor
        AquariumPrefs.save(this, settings)
        gearMenu.refreshState(settings)
    }

    override fun onSelectFish(slot: Int, species: SpeciesId) {
        aquariumView.engine.setFishSpecies(slot, species)
        val theme = AquariumCatalog.getTank(settings.biome)
        val nextF1 = if (slot == 0) species else settings.fish1
        val nextF2 = if (slot == 1) species else settings.fish2
        val isCustom = (nextF1 != theme.speciesA || nextF2 != theme.speciesB)
        settings = settings.copy(fish1 = nextF1, fish2 = nextF2, customPair = isCustom)
        AquariumPrefs.save(this, settings)
        gearMenu.refreshState(settings)
    }

    override fun onUseNativePair() {
        aquariumView.engine.useNativePair()
        val theme = AquariumCatalog.getTank(settings.biome)
        settings = settings.copy(fish1 = theme.speciesA, fish2 = theme.speciesB, customPair = false)
        AquariumPrefs.save(this, settings)
        gearMenu.refreshState(settings)
    }

    override fun onActionFeed() {
        aquariumView.engine.dropFoodAt(aquariumView.engine.worldW * 0.5f)
    }

    override fun onActionReunion() {
        aquariumView.engine.triggerReunionCarousel()
    }

    override fun onActionSurfaceKiss() {
        aquariumView.engine.triggerSurfaceKiss()
    }

    override fun onActionHatchChild() {
        aquariumView.engine.triggerBabyNow()
    }

    override fun onActionTideSurge() {
        aquariumView.engine.triggerTideSurge()
    }

    override fun onActionVisitor() {
        aquariumView.engine.triggerVisitorNow()
    }

    override fun onActionCrawler() {
        aquariumView.engine.triggerCrawlerNow()
    }

    override fun onBrightnessSlider(norm: Float) {
        aquariumView.engine.setBrightnessNorm(norm, showHud = true)
        applyWindowBrightness(norm)
        settings = settings.copy(brightnessNorm = norm)
        AquariumPrefs.save(this, settings)
    }

    override fun onKeepScreenOnToggle(enabled: Boolean) {
        settings = settings.copy(keepScreenOn = enabled)
        applyKeepScreenOn(enabled)
        AquariumPrefs.save(this, settings)
    }

    override fun onCrispGlowToggle(enabled: Boolean) {
        settings = settings.copy(crispGlow = enabled)
        aquariumView.renderer.crispGlowEnabled = enabled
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

// UI — Crisp resolution-independent vector gear button matching Bold Kinetic-Bone OLED aesthetic
private class GearIconButton(context: Context) : View(context) {

    var accentColor: Int = 0xFF26B8F0.toInt()
        set(value) {
            field = value
            invalidate()
        }

    private val bgPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        style = Paint.Style.FILL
        color = 0xB806111B.toInt()
    }
    private val borderPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        style = Paint.Style.STROKE
    }
    private val gearPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        style = Paint.Style.STROKE
        strokeCap = Paint.Cap.ROUND
        strokeJoin = Paint.Join.ROUND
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

        borderPaint.color = AquariumCatalog.withAlpha(accentColor, 0.72f)
        borderPaint.strokeWidth = 1.25f * density
        canvas.drawCircle(cx, cy, r, borderPaint)

        // Crisp 8-tooth geometric gear vector icon
        gearPaint.color = 0xFFE6F8FF.toInt()
        gearPaint.strokeWidth = 1.85f * density
        val innerR = r * 0.25f
        val midR = r * 0.48f
        val outerR = r * 0.64f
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
