package com.denberg28.digitalaquarium

import android.content.Context
import android.graphics.Canvas
import android.util.AttributeSet
import android.view.Choreographer
import android.view.MotionEvent
import android.view.View
import kotlin.math.abs
import kotlin.math.hypot
import kotlin.math.min

// Input & UI — Hardware-accelerated 60-120 Hz VSync view with tap-to-feed, ripple, biome swipe & left-edge brightness
class AquariumView @JvmOverloads constructor(
    context: Context,
    attrs: AttributeSet? = null,
) : View(context, attrs), Choreographer.FrameCallback {

    val engine: AquariumEngine = AquariumEngine()
    val renderer: AquariumCanvasRenderer = AquariumCanvasRenderer()

    var topInsetPx: Float = 0f
    var onBrightnessChanged: ((Float) -> Unit)? = null
    var onBiomeSwiped: ((TankBiomeId) -> Unit)? = null
    var onUserInteraction: (() -> Unit)? = null

    private var running: Boolean = false
    private var lastFrameNanos: Long = 0L

    private enum class GestureMode { NONE, PENDING, BRIGHTNESS_DRAG, SWIPE_LOCKED }

    private var gestureMode: GestureMode = GestureMode.NONE
    private var downX: Float = 0f
    private var downY: Float = 0f
    private var dragStartBrightness: Float = 0.72f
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
        val w = width.coerceAtLeast(1).toFloat()
        val h = height.coerceAtLeast(1).toFloat()
        val unitScale = renderer.computeUnitScale(width, height)
        val density = resources.displayMetrics.density
        val brightStripPx = (w * 0.15f).coerceIn(48f * density, 88f * density)
        val brightDragThreshPx = 10f * density
        val swipeThreshPx = 48f * density
        val tapMaxMovePx = 22f * density

        when (event.actionMasked) {
            MotionEvent.ACTION_DOWN -> {
                downX = event.x
                downY = event.y
                dragStartBrightness = engine.brightnessNorm
                gestureMode = GestureMode.PENDING
                onUserInteraction?.invoke()
                return true
            }
            MotionEvent.ACTION_MOVE -> {
                val dx = event.x - downX
                val dy = event.y - downY
                when (gestureMode) {
                    GestureMode.PENDING -> {
                        if (downX <= brightStripPx && abs(dy) >= brightDragThreshPx && abs(dy) > abs(dx)) {
                            gestureMode = GestureMode.BRIGHTNESS_DRAG
                            applyBrightnessDrag(dy, h)
                        } else if (abs(dx) >= swipeThreshPx && abs(dx) > abs(dy) * 1.2f) {
                            gestureMode = GestureMode.SWIPE_LOCKED
                            val delta = if (dx < 0f) 1 else -1
                            engine.switchTankDelta(delta, preserveCustomFish = engine.customPair)
                            onBiomeSwiped?.invoke(engine.activeTank)
                        }
                    }
                    GestureMode.BRIGHTNESS_DRAG -> {
                        applyBrightnessDrag(dy, h)
                    }
                    else -> Unit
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

    private fun applyBrightnessDrag(dyPx: Float, viewH: Float) {
        val span = min(viewH * 0.55f, 420f * resources.displayMetrics.density).coerceAtLeast(160f)
        val next = (dragStartBrightness - (dyPx / span)).coerceIn(0f, 1f)
        engine.setBrightnessNorm(next, showHud = true)
        onBrightnessChanged?.invoke(next)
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
