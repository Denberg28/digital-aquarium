package com.denberg28.digitalaquarium

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.content.SharedPreferences
import android.os.Build
import android.os.Handler
import android.os.HandlerThread
import android.os.PowerManager
import android.os.Process
import android.os.SystemClock
import android.service.wallpaper.WallpaperService
import android.view.MotionEvent
import android.view.Surface
import android.view.SurfaceHolder
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit

// UI — Zero-delay, low-power Android Live Wallpaper running on a dedicated display-priority render thread.
// Eliminates home-screen / lock-screen wake lag by decoupling rendering from main-thread launcher IPC,
// uses exact 30 FPS (divides evenly into 60/90/120 Hz with zero pulldown judder) + 20 FPS Battery Saver,
// uses seamless-only LTPO frame-rate hints (API 31+), and halts instantly (0 FPS) when occluded or screen off.
class AquariumWallpaperService : WallpaperService() {

    override fun onCreateEngine(): Engine = AquariumLiveEngine()

    inner class AquariumLiveEngine : Engine(), SharedPreferences.OnSharedPreferenceChangeListener {

        private val engine = AquariumEngine()
        private val renderer = AquariumCanvasRenderer().apply {
            wallpaperPowerSave = true
        }
        private val powerManager: PowerManager? by lazy {
            applicationContext.getSystemService(Context.POWER_SERVICE) as? PowerManager
        }

        private lateinit var renderThread: HandlerThread
        private lateinit var renderHandler: Handler

        @Volatile private var visible: Boolean = false
        @Volatile private var powerSaveMode: Boolean = false
        @Volatile private var surfaceReady: Boolean = false

        // Accessed exclusively on renderThread
        private var running: Boolean = false
        private var surfaceW: Int = 0
        private var surfaceH: Int = 0
        private var lastTickMs: Long = 0L
        private var nextDeadlineMs: Long = 0L
        private var appliedHintFps: Float = 0f

        private val powerReceiver = object : BroadcastReceiver() {
            override fun onReceive(context: Context?, intent: Intent?) {
                when (intent?.action) {
                    Intent.ACTION_SCREEN_OFF -> {
                        visible = false
                        renderHandler.post { stopLoopOnRenderThread() }
                    }
                    PowerManager.ACTION_POWER_SAVE_MODE_CHANGED -> {
                        powerSaveMode = powerManager?.isPowerSaveMode == true
                        renderHandler.post { applySeamlessFrameRateHint() }
                    }
                }
            }
        }

        private val frameTickRunnable = object : Runnable {
            override fun run() {
                if (!running || !visible || !surfaceReady) {
                    running = false
                    return
                }

                val nowMs = SystemClock.uptimeMillis()
                val intervalMs = targetIntervalMs()
                val dt = if (lastTickMs == 0L) {
                    intervalMs / 1000f
                } else {
                    ((nowMs - lastTickMs) / 1000f).coerceIn(0.008f, 0.05f)
                }
                lastTickMs = nowMs

                engine.update(dt)
                drawFrameOnRenderThread()

                if (!running || !visible || !surfaceReady) return

                // Monotonic deadline pacing prevents frame drift while sleeping cleanly between frames
                nextDeadlineMs += intervalMs
                val afterMs = SystemClock.uptimeMillis()
                if (nextDeadlineMs <= afterMs) {
                    nextDeadlineMs = afterMs + intervalMs
                }
                renderHandler.postAtTime(this, nextDeadlineMs)
            }
        }

        override fun onCreate(surfaceHolder: SurfaceHolder?) {
            super.onCreate(surfaceHolder)
            setTouchEventsEnabled(true)
            powerSaveMode = powerManager?.isPowerSaveMode == true

            renderThread = HandlerThread("AquariumWallpaperRender", Process.THREAD_PRIORITY_DISPLAY)
            renderThread.start()
            renderHandler = Handler(renderThread.looper)

            renderHandler.post { applyPreferencesOnRenderThread() }
            AquariumPrefs.prefs(applicationContext).registerOnSharedPreferenceChangeListener(this)

            val filter = IntentFilter().apply {
                addAction(Intent.ACTION_SCREEN_OFF)
                addAction(PowerManager.ACTION_POWER_SAVE_MODE_CHANGED)
            }
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
                applicationContext.registerReceiver(powerReceiver, filter, Context.RECEIVER_NOT_EXPORTED)
            } else {
                applicationContext.registerReceiver(powerReceiver, filter)
            }
        }

        override fun onDestroy() {
            visible = false
            surfaceReady = false
            AquariumPrefs.prefs(applicationContext).unregisterOnSharedPreferenceChangeListener(this)
            try {
                applicationContext.unregisterReceiver(powerReceiver)
            } catch (_: Exception) {
                // Already unregistered
            }
            val latch = CountDownLatch(1)
            renderHandler.post {
                stopLoopOnRenderThread()
                latch.countDown()
            }
            try {
                latch.await(200L, TimeUnit.MILLISECONDS)
            } catch (_: InterruptedException) {
                // Ignore
            }
            renderThread.quitSafely()
            super.onDestroy()
        }

        override fun onSharedPreferenceChanged(sharedPreferences: SharedPreferences?, key: String?) {
            renderHandler.post {
                applyPreferencesOnRenderThread()
                if (visible && surfaceReady) drawFrameOnRenderThread()
            }
        }

        private fun applyPreferencesOnRenderThread() {
            val prefs = AquariumPrefs.load(applicationContext)
            engine.selectTank(prefs.biome, preserveCustomFish = prefs.customPair)
            if (prefs.customPair) {
                engine.setFishSpecies(0, prefs.fish1)
                engine.setFishSpecies(1, prefs.fish2)
            }
        }

        override fun onSurfaceCreated(holder: SurfaceHolder) {
            super.onSurfaceCreated(holder)
            surfaceReady = true
        }

        override fun onSurfaceChanged(holder: SurfaceHolder, format: Int, width: Int, height: Int) {
            super.onSurfaceChanged(holder, format, width, height)
            surfaceReady = true
            renderHandler.post {
                surfaceW = width
                surfaceH = height
                appliedHintFps = 0f
                applySeamlessFrameRateHint()
                // Render first frame immediately so lockscreen/homescreen never displays a blank or stale frame
                drawFrameOnRenderThread()
                if (visible && !running) {
                    startLoopOnRenderThread()
                }
            }
        }

        override fun onVisibilityChanged(visible: Boolean) {
            this.visible = visible
            powerSaveMode = powerManager?.isPowerSaveMode == true
            if (visible) {
                // Wake immediately without waiting on ACTION_SCREEN_ON or main-thread launcher IPC
                renderHandler.postAtFrontOfQueue { startLoopOnRenderThread() }
            } else {
                renderHandler.postAtFrontOfQueue { stopLoopOnRenderThread() }
            }
        }

        override fun onSurfaceDestroyed(holder: SurfaceHolder) {
            visible = false
            surfaceReady = false
            val latch = CountDownLatch(1)
            renderHandler.postAtFrontOfQueue {
                stopLoopOnRenderThread()
                surfaceW = 0
                surfaceH = 0
                latch.countDown()
            }
            try {
                latch.await(250L, TimeUnit.MILLISECONDS)
            } catch (_: InterruptedException) {
                // Ignore
            }
            super.onSurfaceDestroyed(holder)
        }

        override fun onTouchEvent(event: MotionEvent) {
            if (event.actionMasked == MotionEvent.ACTION_UP) {
                val tx = event.x
                val ty = event.y
                renderHandler.post { handleWallpaperTapOnRenderThread(tx, ty) }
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
                val tx = x.toFloat()
                val ty = y.toFloat()
                renderHandler.post { handleWallpaperTapOnRenderThread(tx, ty) }
            }
            return super.onCommand(action, x, y, z, extras, resultRequested)
        }

        private fun handleWallpaperTapOnRenderThread(px: Float, py: Float) {
            if (surfaceW <= 0 || surfaceH <= 0) return
            val scale = renderer.computeUnitScale(surfaceW, surfaceH)
            val wx = px / scale
            val wy = py / scale
            if (wy <= engine.feedZoneMaxY()) {
                engine.dropFoodAt(wx)
            } else {
                engine.triggerRippleAt(wx, wy)
            }
        }

        // Exact 30 FPS divides cleanly into 60 Hz (2x), 90 Hz (3x), and 120 Hz (4x) — zero pulldown judder!
        private fun targetFps(): Float = if (powerSaveMode) 20f else 30f

        private fun targetIntervalMs(): Long = if (powerSaveMode) 50L else 33L

        // Power — Use seamless-only frame-rate hint (API 31+) so SurfaceFlinger NEVER freezes during unlock/touch
        private fun applySeamlessFrameRateHint() {
            if (Build.VERSION.SDK_INT < Build.VERSION_CODES.S) return
            val desired = targetFps()
            if (desired == appliedHintFps) return
            val surface = surfaceHolder?.surface ?: return
            if (!surface.isValid) return
            try {
                surface.setFrameRate(
                    desired,
                    Surface.FRAME_RATE_COMPATIBILITY_DEFAULT,
                    Surface.CHANGE_FRAME_RATE_ONLY_IF_SEAMLESS
                )
                appliedHintFps = desired
            } catch (_: Exception) {
                // Compositor rejected hint safely
            }
        }

        private fun startLoopOnRenderThread() {
            if (!visible || !surfaceReady) return
            if (running) return
            running = true
            lastTickMs = 0L
            nextDeadlineMs = SystemClock.uptimeMillis()
            applySeamlessFrameRateHint()
            renderHandler.removeCallbacks(frameTickRunnable)
            // Execute first frame immediately (0 ms wake lag on lockscreen & homescreen)
            frameTickRunnable.run()
        }

        private fun stopLoopOnRenderThread() {
            running = false
            renderHandler.removeCallbacks(frameTickRunnable)
        }

        private fun drawFrameOnRenderThread() {
            if (!surfaceReady || surfaceW <= 0 || surfaceH <= 0) return
            val holder = surfaceHolder ?: return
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
                    // Surface torn down mid-frame
                }
            }
        }
    }
}
