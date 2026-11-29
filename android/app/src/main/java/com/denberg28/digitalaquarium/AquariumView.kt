package com.denberg28.digitalaquarium

import android.content.Context
import android.graphics.Canvas
import android.util.AttributeSet
import android.view.Choreographer
import android.view.MotionEvent
import android.view.View
import kotlin.math.abs
import kotlin.math.hypot

// Input & UI — Hardware-accelerated 60-120 Hz VSync view (tap top to feed, tap bottom to ripple, swipe L/R for biome)
class AquariumView @JvmOverloads constructor(
    context: Context,
    attrs: AttributeSet? = null,
) : View(context, attrs), Choreographer.FrameCallback {

    val engine: AquariumEngine = AquariumEngine()
    val renderer: AquariumCanvasRenderer = AquariumCanvasRenderer()

    var topInsetPx: Float = 0f
    var onBiomeSwiped: ((TankBiomeId) -> Unit)? = null
    var onUserInteraction: (() -> Unit)? = null

    private var running: Boolean = false
    private var lastFrameNanos: Long = 0L

    private enum class GestureMode { NONE, PENDING, SWIPE_LOCKED }

    private var gestureMode: GestureMode = GestureMode.NONE
    private var downX: Float = 0f
    private var downY: Float = 0f
    private var lastFeedMs: Long = 0L
    private var lastRippleMs: Long = 0L

    init {
        isClickable = true
        isFocusable = true
    }

    fun startLoop() {
        if (running) return
        running = true
        lastFrameNanos = 0L
        Choreographer.getInstance().postFrameCallback(this)
    }

    fun stopLoop() {
        running = false
        Choreographer.getInstance().removeFrameCallback(this)
    }

    override fun doFrame(frameTimeNanos: Long) {
        if (!running) return
        val dt = if (lastFrameNanos == 0L) {
            0.016f
        } else {
            ((frameTimeNanos - lastFrameNanos) / 1_000_000_000.0).toFloat().coerceIn(0.001f, 0.05f)
        }
        lastFrameNanos = frameTimeNanos
        engine.update(dt)
        invalidate()
        Choreographer.getInstance().postFrameCallback(this)
    }

    override fun onDraw(canvas: Canvas) {
        renderer.render(canvas, width, height, engine, topInsetPx)
    }

    override fun onTouchEvent(event: MotionEvent): Boolean {
        val unitScale = renderer.computeUnitScale(width, height)
        val density = resources.displayMetrics.density
        val swipeThreshPx = 48f * density
        val tapMaxMovePx = 22f * density

        when (event.actionMasked) {
            MotionEvent.ACTION_DOWN -> {
                downX = event.x
                downY = event.y
                gestureMode = GestureMode.PENDING
                onUserInteraction?.invoke()
                return true
            }
            MotionEvent.ACTION_MOVE -> {
                if (gestureMode == GestureMode.PENDING) {
                    val dx = event.x - downX
                    val dy = event.y - downY
                    if (abs(dx) >= swipeThreshPx && abs(dx) > abs(dy) * 1.2f) {
                        gestureMode = GestureMode.SWIPE_LOCKED
                        val delta = if (dx < 0f) 1 else -1
                        engine.switchTankDelta(delta, preserveCustomFish = engine.customPair)
                        onBiomeSwiped?.invoke(engine.activeTank)
                    }
                }
                return true
            }
            MotionEvent.ACTION_UP -> {
                if (gestureMode == GestureMode.PENDING) {
                    val move = hypot(event.x - downX, event.y - downY)
                    if (move <= tapMaxMovePx) {
                        handleTap(event.x / unitScale, event.y / unitScale)
                    }
                }
                gestureMode = GestureMode.NONE
                return true
            }
            MotionEvent.ACTION_CANCEL -> {
                gestureMode = GestureMode.NONE
                return true
            }
        }
        return super.onTouchEvent(event)
    }

    private fun handleTap(worldX: Float, worldY: Float) {
        val now = android.os.SystemClock.uptimeMillis()
        if (worldY <= engine.feedZoneMaxY()) {
            if (now - lastFeedMs >= 240L) {
                lastFeedMs = now
                engine.dropFoodAt(worldX)
            }
        } else {
            if (now - lastRippleMs >= 200L) {
                lastRippleMs = now
                engine.triggerRippleAt(worldX, worldY)
            }
        }
    }
}
