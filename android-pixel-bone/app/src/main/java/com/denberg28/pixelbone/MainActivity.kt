package com.denberg28.pixelbone

import android.app.Activity
import android.app.WallpaperManager
import android.content.ComponentName
import android.content.Intent
import android.content.pm.ActivityInfo
import android.content.res.Configuration
import android.graphics.Color
import android.graphics.drawable.GradientDrawable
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
import android.widget.TextView
import android.widget.Toast

// ---------------------------------------------------------------------------
// App — Fullscreen OLED Pixel Bone Activity
// ---------------------------------------------------------------------------
class MainActivity : Activity() {

    private lateinit var engine: CampfireEngine
    private lateinit var campfireView: CampfireView
    private lateinit var soundEngine: CampfireSoundEngine
    private lateinit var gearMenu: GearMenuSheet
    private lateinit var gearBtn: TextView

    private var settings = BoneSettings()
    private val mainHandler = Handler(Looper.getMainLooper())
    private val dimGearRunnable = Runnable {
        if (!gearMenu.isShowing) {
            gearBtn.animate().alpha(0.24f).setDuration(420L).start()
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        settings = BonePrefs.load(this)
        applyOrientation(settings.orientationMode)
        applyKeepScreenOn(settings.keepScreenOn)

        engine = CampfireEngine()
        engine.selectBiome(settings.activeBiome, showBanner = true)
        engine.selectStyle(settings.activeStyle)
        soundEngine = CampfireSoundEngine(this)
        engine.onHarpPluck = { noteIdx -> soundEngine.triggerHarpPluck(noteIdx) }
        engine.onBeerSip = { soundEngine.triggerBeerClink() }
        engine.onWoodAdded = { soundEngine.triggerWoodToss() }

        val root = FrameLayout(this).apply { setBackgroundColor(Color.BLACK) }

        campfireView = CampfireView(this, engine).apply {
            onBiomeSwiped = { biome ->
                settings = settings.copy(activeBiome = biome)
                BonePrefs.save(this@MainActivity, settings)
                gearMenu.sync(settings)
            }
            onBonfireStoked = {
                soundEngine.triggerStokeCrackle()
            }
            onUserInteraction = { wakeGearButton() }
        }
        root.addView(campfireView, FrameLayout.LayoutParams(FrameLayout.LayoutParams.MATCH_PARENT, FrameLayout.LayoutParams.MATCH_PARENT))

        val dp = resources.displayMetrics.density
        gearBtn = TextView(this).apply {
            text = "⚙"
            textSize = 18f
            gravity = Gravity.CENTER
            setTextColor(Color.rgb(245, 224, 178))
            background = GradientDrawable().apply {
                shape = GradientDrawable.OVAL
                setColor(Color.argb(175, 16, 20, 28))
                setStroke((dp * 1.1f).toInt(), Color.argb(120, 255, 204, 122))
            }
            setOnClickListener {
                if (gearMenu.isShowing) gearMenu.hide() else gearMenu.show(settings)
            }
        }
        val gearLp = FrameLayout.LayoutParams((dp * 42f).toInt(), (dp * 42f).toInt(), Gravity.TOP or Gravity.END).apply {
            topMargin = (dp * 24f).toInt()
            rightMargin = (dp * 18f).toInt()
        }
        root.addView(gearBtn, gearLp)

        gearMenu = GearMenuSheet(
            context = this,
            onBiomeSelected = { biome ->
                engine.selectBiome(biome, showBanner = true)
                settings = settings.copy(activeBiome = biome)
                BonePrefs.save(this, settings)
                gearMenu.sync(settings)
            },
            onStyleSelected = { style ->
                engine.selectStyle(style)
                settings = settings.copy(activeStyle = style)
                BonePrefs.save(this, settings)
                gearMenu.sync(settings)
            },
            onOrientationToggled = {
                val next = if (settings.orientationMode == OrientationMode.LANDSCAPE) {
                    OrientationMode.PORTRAIT
                } else {
                    OrientationMode.LANDSCAPE
                }
                settings = settings.copy(orientationMode = next)
                BonePrefs.save(this, settings)
                applyOrientation(next)
                gearMenu.sync(settings)
            },
            onRandomMix = {
                val (b, s) = engine.randomizeMix()
                soundEngine.triggerStokeCrackle()
                settings = settings.copy(activeBiome = b, activeStyle = s)
                BonePrefs.save(this, settings)
                gearMenu.sync(settings)
            },
            onBonfireAudioToggled = { enabled ->
                settings = settings.copy(bonfireAudioEnabled = enabled)
                BonePrefs.save(this, settings)
                soundEngine.updateSettings(settings.bonfireAudioEnabled, settings.campfireChordsEnabled)
                gearMenu.sync(settings)
            },
            onChordsAudioToggled = { enabled ->
                settings = settings.copy(campfireChordsEnabled = enabled)
                BonePrefs.save(this, settings)
                soundEngine.updateSettings(settings.bonfireAudioEnabled, settings.campfireChordsEnabled)
                gearMenu.sync(settings)
            },
            onKeepScreenOnToggled = { on ->
                settings = settings.copy(keepScreenOn = on)
                BonePrefs.save(this, settings)
                applyKeepScreenOn(on)
                gearMenu.sync(settings)
            },
            onSetWallpaper = {
                gearMenu.hide()
                openLiveWallpaperChooser()
            },
            onDismiss = { wakeGearButton() },
        )
        root.addView(gearMenu, FrameLayout.LayoutParams(FrameLayout.LayoutParams.MATCH_PARENT, FrameLayout.LayoutParams.MATCH_PARENT))

        setContentView(root)
        applyFullscreen()
        wakeGearButton()
    }

    override fun onResume() {
        super.onResume()
        applyFullscreen()
        settings = BonePrefs.load(this)
        engine.selectBiome(settings.activeBiome, showBanner = false)
        engine.selectStyle(settings.activeStyle)
        campfireView.startLoop()
        soundEngine.updateSettings(settings.bonfireAudioEnabled, settings.campfireChordsEnabled)
    }

    override fun onPause() {
        super.onPause()
        campfireView.stopLoop()
        soundEngine.stop()
    }

    override fun onDestroy() {
        mainHandler.removeCallbacksAndMessages(null)
        campfireView.stopLoop()
        soundEngine.stop()
        super.onDestroy()
    }

    override fun onConfigurationChanged(newConfig: Configuration) {
        super.onConfigurationChanged(newConfig)
        applyFullscreen()
        gearMenu.sync(settings)
    }

    private fun wakeGearButton() {
        mainHandler.removeCallbacks(dimGearRunnable)
        gearBtn.animate().cancel()
        gearBtn.alpha = 0.92f
        mainHandler.postDelayed(dimGearRunnable, 3500L)
    }

    private fun applyOrientation(mode: OrientationMode) {
        requestedOrientation = if (mode == OrientationMode.LANDSCAPE) {
            ActivityInfo.SCREEN_ORIENTATION_SENSOR_LANDSCAPE
        } else {
            ActivityInfo.SCREEN_ORIENTATION_SENSOR_PORTRAIT
        }
    }

    private fun applyKeepScreenOn(on: Boolean) {
        if (on) {
            window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        } else {
            window.clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        }
    }

    private fun applyFullscreen() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
            window.setDecorFitsSystemWindows(false)
            window.insetsController?.let { ctrl ->
                ctrl.hide(WindowInsets.Type.statusBars() or WindowInsets.Type.navigationBars())
                ctrl.systemBarsBehavior = WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE
            }
        } else {
            @Suppress("DEPRECATION")
            window.decorView.systemUiVisibility = (
                View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY or
                    View.SYSTEM_UI_FLAG_FULLSCREEN or
                    View.SYSTEM_UI_FLAG_HIDE_NAVIGATION or
                    View.SYSTEM_UI_FLAG_LAYOUT_STABLE or
                    View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN or
                    View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION
                )
        }
    }

    private fun openLiveWallpaperChooser() {
        try {
            val intent = Intent(WallpaperManager.ACTION_CHANGE_LIVE_WALLPAPER).apply {
                putExtra(
                    WallpaperManager.EXTRA_LIVE_WALLPAPER_COMPONENT,
                    ComponentName(this@MainActivity, BoneWallpaperService::class.java),
                )
            }
            startActivity(intent)
        } catch (_: Throwable) {
            try {
                startActivity(Intent(WallpaperManager.ACTION_LIVE_WALLPAPER_CHOOSER))
            } catch (_: Throwable) {
                Toast.makeText(this, "Live Wallpaper picker unavailable on this device", Toast.LENGTH_SHORT).show()
            }
        }
    }
}
