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
import android.view.SurfaceHolder
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit

// UI — Zero-delay, lockscreen-safe, low-power Android Live Wallpaper on a dedicated render thread.
// Trusts Android's authoritative onVisibilityChanged()/isVisible lifecycle (eliminating ACTION_SCREEN_OFF
// wake races that caused lockscreen pauses), handles onSurfaceRedrawNeeded(), uses bounded postDelayed()
// at steady 30 FPS (20 FPS Battery Saver) for zero suspend-clock stalls, and sleeps at 0 FPS when hidden.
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

        @Volatile private var powerSaveMode: Boolean = false
        @Volatile private var surfaceReady: Boolean = false
        @Volatile private var visibleFlag: Boolean = false
        @Volatile private var running: Boolean = false

        // Accessed exclusively on renderThread
        private var surfaceW: Int = 0
        private var surfaceH: Int = 0
        private var lastTickMs: Long = 0L

        private val powerSaveReceiver = object : BroadcastReceiver() {
            override fun onReceive(context: Context?, intent: Intent?) {
                if (intent?.action == PowerManager.ACTION_POWER_SAVE_MODE_CHANGED) {
                    powerSaveMode = powerManager?.isPowerSaveMode == true
                }
            }
        }

        private val frameTickRunnable = object : Runnable {
            override fun run() {
                if (!running || !visibleFlag || !surfaceReady) {
                    running = false
                    return
                }

                val frameStartMs = SystemClock.uptimeMillis()
                val intervalMs = targetIntervalMs()
                val dt = if (lastTickMs == 0L) {
                    intervalMs / 1000f
                } else {
                    ((frameStartMs - lastTickMs) / 1000f).coerceIn(0.008f, 0.05f)
                }
                lastTickMs = frameStartMs

                engine.update(dt)
                drawFrameOnRenderThread()

                if (!running || !visibleFlag || !surfaceReady) {
                    running = false
                    return
                }

                // Bounded relative delay prevents any clock-jump stall across Doze/Lockscreen wake
                val workMs = (SystemClock.uptimeMillis() - frameStartMs).coerceAtLeast(0L)
                val sleepMs = (intervalMs - workMs).coerceIn(4L, intervalMs)
                renderHandler.postDelayed(this, sleepMs)
            }
        }

        override fun onCreate(surfaceHolder: SurfaceHolder?) {
            super.onCreate(surfaceHolder)
            setTouchEventsEnabled(true)
            visibleFlag = isVisible
            powerSaveMode = powerManager?.isPowerSaveMode == true

            renderThread = HandlerThread("AquariumWallpaperRender", Process.THREAD_PRIORITY_DISPLAY)
            renderThread.start()
            renderHandler = Handler(renderThread.looper)

            renderHandler.post {
                applyPreferencesOnRenderThread()
                engine.clearBanner()
            }
            AquariumPrefs.prefs(applicationContext).registerOnSharedPreferenceChangeListener(this)

            val filter = IntentFilter(PowerManager.ACTION_POWER_SAVE_MODE_CHANGED)
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
                applicationContext.registerReceiver(powerSaveReceiver, filter, Context.RECEIVER_NOT_EXPORTED)
            } else {
                applicationContext.registerReceiver(powerSaveReceiver, filter)
            }
        }

        override fun onDestroy() {
            visibleFlag = false
            surfaceReady = false
            AquariumPrefs.prefs(applicationContext).unregisterOnSharedPreferenceChangeListener(this)
            try {
                applicationContext.unregisterReceiver(powerSaveReceiver)
            } catch (_: Exception) {
                // Already unregistered
            }
            val latch = CountDownLatch(1)
            renderHandler.postAtFrontOfQueue {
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
                engine.clearBanner()
                if (visibleFlag && surfaceReady) drawFrameOnRenderThread()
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
            val frame = holder.surfaceFrame
            val fw = frame?.width() ?: 0
            val fh = frame?.height() ?: 0
            renderHandler.postAtFrontOfQueue {
                if (fw > 0 && fh > 0) {
                    surfaceW = fw
                    surfaceH = fh
                }
                if (visibleFlag) {
                    ensureRunningOnRenderThread()
                }
            }
        }

        override fun onSurfaceChanged(holder: SurfaceHolder, format: Int, width: Int, height: Int) {
            super.onSurfaceChanged(holder, format, width, height)
            surfaceReady = true
            renderHandler.postAtFrontOfQueue {
                surfaceW = width
                surfaceH = height
                if (visibleFlag) {
                    ensureRunningOnRenderThread()
                } else {
                    drawFrameOnRenderThread()
                }
            }
        }

        override fun onSurfaceRedrawNeeded(holder: SurfaceHolder) {
            super.onSurfaceRedrawNeeded(holder)
            renderHandler.postAtFrontOfQueue {
                if (visibleFlag) {
                    ensureRunningOnRenderThread()
                } else {
                    drawFrameOnRenderThread()
                }
            }
        }

        override fun onVisibilityChanged(visible: Boolean) {
            super.onVisibilityChanged(visible)
            visibleFlag = visible
            powerSaveMode = powerManager?.isPowerSaveMode == true
            if (visible) {
                renderHandler.postAtFrontOfQueue { ensureRunningOnRenderThread() }
            } else {
                renderHandler.postAtFrontOfQueue { stopLoopOnRenderThread() }
            }
        }

        override fun onOffsetsChanged(
            xOffset: Float,
            yOffset: Float,
            xOffsetStep: Float,
            yOffsetStep: Float,
            xPixelOffset: Int,
            yPixelOffset: Int,
        ) {
            super.onOffsetsChanged(xOffset, yOffset, xOffsetStep, yOffsetStep, xPixelOffset, yPixelOffset)
            if (visibleFlag && surfaceReady && !running) {
                renderHandler.postAtFrontOfQueue { ensureRunningOnRenderThread() }
            }
        }

        override fun onSurfaceDestroyed(holder: SurfaceHolder) {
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
                renderHandler.post {
                    handleWallpaperTapOnRenderThread(tx, ty)
                    if (visibleFlag && !running) ensureRunningOnRenderThread()
                }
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
                renderHandler.post {
                    handleWallpaperTapOnRenderThread(tx, ty)
                    if (visibleFlag && !running) ensureRunningOnRenderThread()
                }
            } else if (action == "android.wallpaper.wakingup") {
                if (visibleFlag && surfaceReady) {
                    renderHandler.postAtFrontOfQueue { ensureRunningOnRenderThread() }
                }
            }
            return super.onCommand(action, x, y, z, extras, resultRequested)
        }

        private fun handleWallpaperTapOnRenderThread(px: Float, py: Float) {
            if (surfaceW <= 0 || surfaceH <= 0 || !px.isFinite() || !py.isFinite()) return
            val scale = renderer.computeUnitScale(surfaceW, surfaceH)
            val wx = px / scale
            val wy = py / scale
            if (engine.tryOpenBottleAt(wx, wy)) {
                return
            }
            if (wy <= engine.feedZoneMaxY()) {
                engine.dropFoodAt(wx)
            } else {
                engine.triggerRippleAt(wx, wy)
            }
        }

        // Exact 30 FPS (33 ms) divides cleanly into 60/90/120 Hz OLED panels; 20 FPS (50 ms) in Battery Saver
        private fun targetIntervalMs(): Long = if (powerSaveMode) 50L else 33L

        private fun ensureRunningOnRenderThread() {
            if (!visibleFlag || !surfaceReady) return
            if (running) {
                // Self-heal if frame callback was somehow cleared during keyguard transition
                renderHandler.removeCallbacks(frameTickRunnable)
                frameTickRunnable.run()
                return
            }
            running = true
            lastTickMs = 0L
            renderHandler.removeCallbacks(frameTickRunnable)
            frameTickRunnable.run()
        }

        private fun stopLoopOnRenderThread() {
            running = false
            renderHandler.removeCallbacks(frameTickRunnable)
        }

        private fun drawFrameOnRenderThread() {
            if (!surfaceReady) return
            val holder = surfaceHolder ?: return
            if (surfaceW <= 0 || surfaceH <= 0) {
                val frame = holder.surfaceFrame
                if (frame != null && frame.width() > 0 && frame.height() > 0) {
                    surfaceW = frame.width()
                    surfaceH = frame.height()
                } else {
                    return
                }
            }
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
