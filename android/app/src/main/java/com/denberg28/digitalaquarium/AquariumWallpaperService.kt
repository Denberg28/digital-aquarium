package com.denberg28.digitalaquarium

import android.content.SharedPreferences
import android.os.Build
import android.service.wallpaper.WallpaperService
import android.view.Choreographer
import android.view.MotionEvent
import android.view.SurfaceHolder

// UI — Hardware-accelerated Android Live Wallpaper sharing AquariumEngine, Renderer & Gear Menu preferences
class AquariumWallpaperService : WallpaperService() {

    override fun onCreateEngine(): Engine = AquariumLiveEngine()

    inner class AquariumLiveEngine : Engine(), Choreographer.FrameCallback,
        SharedPreferences.OnSharedPreferenceChangeListener {

        private val engine = AquariumEngine()
        private val renderer = AquariumCanvasRenderer()
        private var visible: Boolean = false
        private var running: Boolean = false
        private var surfaceW: Int = 0
        private var surfaceH: Int = 0
        private var lastFrameNanos: Long = 0L

        override fun onCreate(surfaceHolder: SurfaceHolder?) {
            super.onCreate(surfaceHolder)
            setTouchEventsEnabled(true)
            applyPreferences()
            AquariumPrefs.prefs(applicationContext).registerOnSharedPreferenceChangeListener(this)
        }

        override fun onDestroy() {
            stopLoop()
            AquariumPrefs.prefs(applicationContext).unregisterOnSharedPreferenceChangeListener(this)
            super.onDestroy()
        }

        override fun onSharedPreferenceChanged(sharedPreferences: SharedPreferences?, key: String?) {
            applyPreferences()
        }

        private fun applyPreferences() {
            val prefs = AquariumPrefs.load(applicationContext)
            renderer.crispGlowEnabled = prefs.crispGlow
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
        }

        override fun onVisibilityChanged(visible: Boolean) {
            this.visible = visible
            if (visible) {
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
        }

        private fun startLoop() {
            if (running || !visible) return
            running = true
            lastFrameNanos = 0L
            Choreographer.getInstance().postFrameCallback(this)
        }

        private fun stopLoop() {
            running = false
            Choreographer.getInstance().removeFrameCallback(this)
        }

        override fun doFrame(frameTimeNanos: Long) {
            if (!running || !visible) return
            val dt = if (lastFrameNanos == 0L) {
                0.016f
            } else {
                ((frameTimeNanos - lastFrameNanos) / 1_000_000_000.0).toFloat().coerceIn(0.001f, 0.05f)
            }
            lastFrameNanos = frameTimeNanos

            engine.update(dt)
            drawFrame()

            if (running && visible) {
                Choreographer.getInstance().postFrameCallback(this)
            }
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
                    // Surface may have been torn down mid-frame during orientation change
                }
            }
        }
    }
}
