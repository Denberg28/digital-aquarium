package com.denberg28.pixelbone

import android.content.Context
import android.os.Bundle
import android.os.Handler
import android.os.HandlerThread
import android.os.PowerManager
import android.os.Process
import android.os.SystemClock
import android.service.wallpaper.WallpaperService
import android.view.MotionEvent
import android.view.SurfaceHolder

// ---------------------------------------------------------------------------
// Live Wallpaper — Lockscreen-Safe Dedicated HandlerThread Renderer (Silent)
// 30 FPS normal / 20 FPS Battery Saver / 0 FPS when hidden.
// ---------------------------------------------------------------------------
class BoneWallpaperService : WallpaperService() {

    override fun onCreateEngine(): Engine = BoneWallpaperEngine()

    inner class BoneWallpaperEngine : Engine() {

        private val sim = CampfireEngine(seed = 0xB04E0099L)
        private val renderer = CampfireCanvasRenderer()
        private val powerManager = getSystemService(Context.POWER_SERVICE) as? PowerManager

        private var renderThread: HandlerThread? = null
        private var renderHandler: Handler? = null

        @Volatile private var visibleFlag = false
        @Volatile private var running = false
        @Volatile private var surfaceW = 0
        @Volatile private var surfaceH = 0
        private var lastTickMs = 0L

        private val frameTask = object : Runnable {
            override fun run() {
                if (!running || !visibleFlag) return
                val powerSave = powerManager?.isPowerSaveMode == true
                val targetMs = if (powerSave) 50L else 33L
                val startMs = SystemClock.uptimeMillis()
                val dt = if (lastTickMs == 0L) targetMs / 1000f else ((startMs - lastTickMs) / 1000f).coerceIn(0.005f, 0.05f)
                lastTickMs = startMs

                sim.update(dt)
                drawSingleFrame(powerSave)

                val elapsed = SystemClock.uptimeMillis() - startMs
                val sleepMs = (targetMs - elapsed).coerceIn(4L, targetMs)
                if (running && visibleFlag) {
                    renderHandler?.postDelayed(this, sleepMs)
                }
            }
        }

        override fun onCreate(surfaceHolder: SurfaceHolder) {
            super.onCreate(surfaceHolder)
            setTouchEventsEnabled(true)
            val ht = HandlerThread("PixelBoneWallpaper", Process.THREAD_PRIORITY_DISPLAY)
            ht.start()
            renderThread = ht
            renderHandler = Handler(ht.looper)
            syncPrefs()
        }

        override fun onSurfaceChanged(holder: SurfaceHolder, format: Int, width: Int, height: Int) {
            super.onSurfaceChanged(holder, format, width, height)
            surfaceW = width
            surfaceH = height
            if (visibleFlag) ensureRunning()
        }

        override fun onSurfaceRedrawNeeded(holder: SurfaceHolder) {
            super.onSurfaceRedrawNeeded(holder)
            renderHandler?.post {
                drawSingleFrame(powerManager?.isPowerSaveMode == true)
            }
            if (visibleFlag) ensureRunning()
        }

        override fun onVisibilityChanged(visible: Boolean) {
            visibleFlag = visible
            if (visible) {
                syncPrefs()
                ensureRunning()
            } else {
                stopRunning()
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
            if (visibleFlag) ensureRunning()
        }

        override fun onCommand(
            action: String?,
            x: Int,
            y: Int,
            z: Int,
            extras: Bundle?,
            resultRequested: Boolean,
        ): Bundle? {
            if (action == "android.wallpaper.wakingup" && visibleFlag) {
                ensureRunning()
            }
            return null
        }

        override fun onTouchEvent(event: MotionEvent) {
            if (event.actionMasked == MotionEvent.ACTION_DOWN && visibleFlag) {
                val wx = renderer.screenToWorldX(event.x)
                val wy = renderer.screenToWorldY(event.y)
                renderHandler?.post { sim.handleTapAt(wx, wy) }
                ensureRunning()
            }
        }

        override fun onDestroy() {
            visibleFlag = false
            stopRunning()
            renderThread?.quitSafely()
            renderThread = null
            renderHandler = null
            super.onDestroy()
        }

        private fun syncPrefs() {
            val prefs = BonePrefs.load(this@BoneWallpaperService)
            renderHandler?.post {
                sim.selectBiome(prefs.activeBiome, showBanner = false)
                sim.selectStyle(prefs.activeStyle)
                sim.clearBanner()
            }
        }

        private fun ensureRunning() {
            if (running) return
            running = true
            lastTickMs = 0L
            renderHandler?.removeCallbacks(frameTask)
            renderHandler?.post(frameTask)
        }

        private fun stopRunning() {
            running = false
            renderHandler?.removeCallbacks(frameTask)
        }

        private fun drawSingleFrame(powerSave: Boolean) {
            val holder = surfaceHolder ?: return
            val frame = holder.surfaceFrame
            val w = if (surfaceW > 0) surfaceW else frame.width()
            val h = if (surfaceH > 0) surfaceH else frame.height()
            if (w <= 0 || h <= 0) return

            var canvas: android.graphics.Canvas? = null
            try {
                canvas = if (android.os.Build.VERSION.SDK_INT >= android.os.Build.VERSION_CODES.O) {
                    holder.lockHardwareCanvas()
                } else {
                    holder.lockCanvas()
                }
                if (canvas != null) {
                    renderer.render(canvas, w, h, sim, wallpaperMode = true, wallpaperPowerSave = powerSave)
                }
            } catch (_: Throwable) {
            } finally {
                if (canvas != null) {
                    try {
                        holder.unlockCanvasAndPost(canvas)
                    } catch (_: Throwable) {
                    }
                }
            }
        }
    }
}
