package com.denberg28.pixelbone

import android.content.Context
import android.graphics.Canvas
import android.os.SystemClock
import android.view.Choreographer
import android.view.MotionEvent
import android.view.View
import kotlin.math.abs

// ---------------------------------------------------------------------------
// Input & Rendering — VSync 60-120 FPS Interactive OLED Campfire Surface
// ---------------------------------------------------------------------------
class CampfireView(
    context: Context,
    val engine: CampfireEngine,
) : View(context), Choreographer.FrameCallback {

    val renderer = CampfireCanvasRenderer()

    var onBiomeSwiped: ((CampBiomeId) -> Unit)? = null
    var onBonfireStoked: (() -> Unit)? = null
    var onUserInteraction: (() -> Unit)? = null

    private var running = false
    private var lastFrameNs = 0L

    private var activePointerId = MotionEvent.INVALID_POINTER_ID
    private var downX = 0f
    private var downY = 0f
    private var downMs = 0L
    private var swiped = false

    init {
        isClickable = true
    }

    fun startLoop() {
        if (running) return
        running = true
        lastFrameNs = 0L
        Choreographer.getInstance().postFrameCallback(this)
    }

    fun stopLoop() {
        running = false
        Choreographer.getInstance().removeFrameCallback(this)
    }

    override fun doFrame(frameTimeNanos: Long) {
        if (!running) return
        val dt = if (lastFrameNs == 0L) {
            1f / 60f
        } else {
            ((frameTimeNanos - lastFrameNs) / 1_000_000_000f).coerceIn(0.001f, 0.05f)
        }
        lastFrameNs = frameTimeNanos
        engine.update(dt)
        invalidate()
        Choreographer.getInstance().postFrameCallback(this)
    }

    override fun onDraw(canvas: Canvas) {
        if (width <= 0 || height <= 0) return
        renderer.render(canvas, width, height, engine, wallpaperMode = false, wallpaperPowerSave = false)
    }

    override fun onTouchEvent(event: MotionEvent): Boolean {
        if (width <= 0 || height <= 0) return false
        val swipeThresholdPx = width * 0.14f

        when (event.actionMasked) {
            MotionEvent.ACTION_DOWN -> {
                activePointerId = event.getPointerId(0)
                downX = event.x
                downY = event.y
                downMs = SystemClock.uptimeMillis()
                swiped = false
                onUserInteraction?.invoke()
                return true
            }
            MotionEvent.ACTION_MOVE -> {
                val idx = event.findPointerIndex(activePointerId)
                if (idx < 0 || swiped) return true
                val dx = event.getX(idx) - downX
                val dy = event.getY(idx) - downY
                if (abs(dx) >= swipeThresholdPx && abs(dx) > abs(dy) * 1.4f) {
                    swiped = true
                    val next = engine.cycleBiome(if (dx < 0f) 1 else -1)
                    onBiomeSwiped?.invoke(next)
                }
                return true
            }
            MotionEvent.ACTION_UP -> {
                val idx = event.findPointerIndex(activePointerId)
                if (!swiped && idx >= 0 && (SystemClock.uptimeMillis() - downMs) < 500L) {
                    val wx = renderer.screenToWorldX(event.getX(idx))
                    val wy = renderer.screenToWorldY(event.getY(idx))
                    val res = engine.handleTapAt(wx, wy)
                    if (res == CampfireEngine.TapResult.BONFIRE_STOKED) {
                        onBonfireStoked?.invoke()
                    }
                }
                activePointerId = MotionEvent.INVALID_POINTER_ID
                return true
            }
            MotionEvent.ACTION_POINTER_UP -> {
                val liftedId = event.getPointerId(event.actionIndex)
                if (liftedId == activePointerId) {
                    activePointerId = MotionEvent.INVALID_POINTER_ID
                }
                return true
            }
            MotionEvent.ACTION_CANCEL -> {
                activePointerId = MotionEvent.INVALID_POINTER_ID
                return true
            }
        }
        return super.onTouchEvent(event)
    }
}
