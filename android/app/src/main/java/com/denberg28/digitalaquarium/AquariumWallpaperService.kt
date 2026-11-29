package com.denberg28.digitalaquarium

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.content.SharedPreferences
import android.os.Build
import android.os.Handler
import android.os.Looper
import android.os.PowerManager
import android.os.SystemClock
import android.service.wallpaper.WallpaperService
import android.view.Choreographer
import android.view.MotionEvent
import android.view.Surface
import android.view.SurfaceHolder

// UI — Power-optimized hardware-accelerated Android Live Wallpaper
// Sleeps between frames via Handler -> VSync (24 FPS calm, 45 FPS touch boost, 15 FPS Battery Saver,
// 0 FPS when screen off/occluded) and hints LTPO OLED display refresh rate on API 30+.
class AquariumWallpaperService : WallpaperService() {

    override fun onCreateEngine(): Engine = AquariumLiveEngine()

    inner class AquariumLiveEngine : Engine(), Choreographer.FrameCallback,
        SharedPreferences.OnSharedPreferenceChangeListener {

        private val engine = AquariumEngine()
        private val renderer = AquariumCanvasRenderer().apply {
            wallpaperPowerSave = true
        }
        private val handler = Handler(Looper.getMainLooper())
        private val powerManager: PowerManager? by lazy {
            applicationContext.getSystemService(Context.POWER_SERVICE) as? PowerManager
        }

        private var visible: Boolean = false
        private var screenOn: Boolean = true
        private var powerSaveMode: Boolean = false
        private var running: Boolean = false
        private var frameScheduled: Boolean = false
        private var surfaceW: Int = 0
        private var surfaceH: Int = 0
        private var lastFrameNanos: Long = 0L
        private var boostUntilMs: Long = 0L
        private var appliedSurfaceFps: Float = 0f

        private val powerReceiver = object : BroadcastReceiver() {
            override fun onReceive(context: Context?, intent: Intent?) {
                when (intent?.action) {
                    Intent.ACTION_SCREEN_OFF -> {
                        screenOn = false
                        stopLoop()
                    }
                    Intent.ACTION_SCREEN_ON -> {
                        screenOn = true
                        if (visible) startLoop()
                    }
                    PowerManager.ACTION_POWER_SAVE_MODE_CHANGED -> {
                        powerSaveMode = powerManager?.isPowerSaveMode == true
                        applySurfaceFrameRateHint()
                    }
                }
            }
        }

        private val postVsyncRunnable = Runnable {
            frameScheduled = false
            if (running && visible && screenOn) {
                Choreographer.getInstance().postFrameCallback(this)
            }
        }

        override fun onCreate(surfaceHolder: SurfaceHolder?) {
            super.onCreate(surfaceHolder)
            setTouchEventsEnabled(true)
            screenOn = powerManager?.isInteractive != false
            powerSaveMode = powerManager?.isPowerSaveMode == true
            applyPreferences()
            AquariumPrefs.prefs(applicationContext).registerOnSharedPreferenceChangeListener(this)

            val filter = IntentFilter().apply {
                addAction(Intent.ACTION_SCREEN_OFF)
                addAction(Intent.ACTION_SCREEN_ON)
                addAction(PowerManager.ACTION_POWER_SAVE_MODE_CHANGED)
            }
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
                applicationContext.registerReceiver(powerReceiver, filter, Context.RECEIVER_NOT_EXPORTED)
            } else {
                applicationContext.registerReceiver(powerReceiver, filter)
            }
        }

        override fun onDestroy() {
            stopLoop()
            AquariumPrefs.prefs(applicationContext).unregisterOnSharedPreferenceChangeListener(this)
            try {
                applicationContext.unregisterReceiver(powerReceiver)
            } catch (_: Exception) {
                // Already unregistered
            }
            super.onDestroy()
        }

        override fun onSharedPreferenceChanged(sharedPreferences: SharedPreferences?, key: String?) {
            applyPreferences()
        }

        private fun applyPreferences() {
            val prefs = AquariumPrefs.load(applicationContext)
            engine.selectTank(prefs.biome, preserveCustomFish = prefs.customPair)
            if (prefs.customPair) {
                engine.setFishSpecies(0, prefs.fish1)
                engine.setFishSpecies(1, prefs.fish2)
            }
        }

        override fun onSurfaceChanged(holder: SurfaceHolder, format: Int, width: Int, height: Int) {
            super.onSurfaceChanged(holder, format, width, height)
            surfaceW = width
            surfaceH = height
            appliedSurfaceFps = 0f
            applySurfaceFrameRateHint()
            if (visible && screenOn) {
                drawFrame()
            }
        }

        override fun onVisibilityChanged(visible: Boolean) {
            this.visible = visible
            screenOn = powerManager?.isInteractive != false
            powerSaveMode = powerManager?.isPowerSaveMode == true
            if (visible && screenOn) {
                startLoop()
            } else {
                stopLoop()
            }
        }

        override fun onSurfaceDestroyed(holder: SurfaceHolder) {
            visible = false
            stopLoop()
            super.onSurfaceDestroyed(holder)
        }

        override fun onTouchEvent(event: MotionEvent) {
            if (event.actionMasked == MotionEvent.ACTION_UP) {
                handleWallpaperTap(event.x, event.y)
            }
            super.onTouchEvent(event)
        }

        override fun onCommand(
            action: String?,
            x: Int,
            y: Int,
            z: Int,
            extras: android.os.Bundle?,
            resultRequested: Boolean,
        ): android.os.Bundle? {
            if (action == android.app.WallpaperManager.COMMAND_TAP) {
                handleWallpaperTap(x.toFloat(), y.toFloat())
            }
            return super.onCommand(action, x, y, z, extras, resultRequested)
        }

        private fun handleWallpaperTap(px: Float, py: Float) {
            if (surfaceW <= 0 || surfaceH <= 0) return
            val scale = renderer.computeUnitScale(surfaceW, surfaceH)
            val wx = px / scale
            val wy = py / scale
            if (wy <= engine.feedZoneMaxY()) {
                engine.dropFoodAt(wx)
            } else {
                engine.triggerRippleAt(wx, wy)
            }
            // Brief smooth 45 FPS interaction boost for 3 seconds, then return to power-saving 24 FPS
            boostUntilMs = SystemClock.uptimeMillis() + 3000L
            applySurfaceFrameRateHint()
        }

        private fun targetFps(): Float {
            if (powerSaveMode) return 15f
            if (SystemClock.uptimeMillis() < boostUntilMs) return 45f
            if (isPreview) return 30f
            return 24f
        }

        // Power — Hint Android 11+ LTPO OLED displays to drop hardware refresh rate to match calm wallpaper cadence
        private fun applySurfaceFrameRateHint() {
            if (Build.VERSION.SDK_INT < Build.VERSION_CODES.R) return
            val desired = targetFps()
            if (desired == appliedSurfaceFps) return
            val surface = surfaceHolder?.surface ?: return
            if (!surface.isValid) return
            try {
                surface.setFrameRate(desired, Surface.FRAME_RATE_COMPATIBILITY_DEFAULT)
                appliedSurfaceFps = desired
            } catch (_: Exception) {
                // Device compositor may reject frame-rate hints during transition
            }
        }

        private fun startLoop() {
            if (running || !visible || !screenOn) return
            running = true
            lastFrameNanos = 0L
            applySurfaceFrameRateHint()
            scheduleNextFrame(0L)
        }

        private fun stopLoop() {
            running = false
            frameScheduled = false
            handler.removeCallbacks(postVsyncRunnable)
            Choreographer.getInstance().removeFrameCallback(this)
        }

        private fun scheduleNextFrame(delayMs: Long) {
            if (!running || !visible || !screenOn || frameScheduled) return
            frameScheduled = true
            if (delayMs <= 2L) {
                frameScheduled = false
                Choreographer.getInstance().postFrameCallback(this)
            } else {
                handler.postDelayed(postVsyncRunnable, delayMs)
            }
        }

        override fun doFrame(frameTimeNanos: Long) {
            if (!running || !visible || !screenOn) return

            val frameStartMs = SystemClock.uptimeMillis()
            val dt = if (lastFrameNanos == 0L) {
                1f / targetFps()
            } else {
                ((frameTimeNanos - lastFrameNanos) / 1_000_000_000.0).toFloat().coerceIn(0.008f, 0.08f)
            }
            lastFrameNanos = frameTimeNanos

            engine.update(dt)
            drawFrame()
            applySurfaceFrameRateHint()

            val fps = targetFps()
            val frameBudgetMs = (1000f / fps).toLong()
            val workMs = SystemClock.uptimeMillis() - frameStartMs
            // Subtract ~4 ms lead time so Handler wakes right before the target VSync edge
            val sleepMs = (frameBudgetMs - workMs - 4L).coerceAtLeast(0L)
            scheduleNextFrame(sleepMs)
        }

        private fun drawFrame() {
            val holder = surfaceHolder ?: return
            if (surfaceW <= 0 || surfaceH <= 0) return
            val canvas = try {
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                    holder.lockHardwareCanvas()
                } else {
                    holder.lockCanvas()
                }
            } catch (_: Exception) {
                null
            } ?: return

            try {
                renderer.render(canvas, surfaceW, surfaceH, engine, topInsetPx = 0f)
            } finally {
                try {
                    holder.unlockCanvasAndPost(canvas)
                } catch (_: Exception) {
                    // Surface may have been torn down mid-frame
                }
            }
        }
    }
}
