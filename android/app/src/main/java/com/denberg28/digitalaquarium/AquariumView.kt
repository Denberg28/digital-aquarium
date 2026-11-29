package com.denberg28.digitalaquarium

import android.content.Context
import android.graphics.Canvas
import android.util.AttributeSet
import android.view.Choreographer
import android.view.MotionEvent
import android.view.View
import kotlin.math.abs
import kotlin.math.hypot

// Input & UI — Hardware-accelerated VSync view with sanitized single-pointer gesture classification
class AquariumView @JvmOverloads constructor(
    context: Context,
    attrs: AttributeSet? = null,
) : View(context, attrs), Choreographer.FrameCallback {

    val engine: AquariumEngine = AquariumEngine()
    val renderer: AquariumCanvasRenderer = AquariumCanvasRenderer()

    var topInsetPx: Float = 0f
    var onBiomeSwiped: ((TankBiomeId) -> Unit)? = null
    var onUserInteraction: (() -> Unit)? = null
    var onFeedDropped: (() -> Unit)? = null
    var onRippleTriggered: (() -> Unit)? = null
    var onBottleTapped: (() -> Unit)? = null

    private var running: Boolean = false
    private var lastFrameNanos: Long = 0L

    private enum class GestureMode { NONE, PENDING, SWIPE_LOCKED }

    private var gestureMode: GestureMode = GestureMode.NONE
    private var activePointerId: Int = MotionEvent.INVALID_POINTER_ID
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
        if (width <= 0 || height <= 0) return false
        val unitScale = renderer.computeUnitScale(width, height)
        val density = resources.displayMetrics.density
        val swipeThreshPx = 48f * density
        val tapMaxMovePx = 22f * density

        when (event.actionMasked) {
            MotionEvent.ACTION_DOWN -> {
                activePointerId = event.getPointerId(0)
                downX = event.x
                downY = event.y
                gestureMode = GestureMode.PENDING
                onUserInteraction?.invoke()
                return true
            }
            MotionEvent.ACTION_MOVE -> {
                if (gestureMode == GestureMode.PENDING && activePointerId != MotionEvent.INVALID_POINTER_ID) {
                    val idx = event.findPointerIndex(activePointerId)
                    if (idx >= 0) {
                        val dx = event.getX(idx) - downX
                        val dy = event.getY(idx) - downY
                        if (abs(dx) >= swipeThreshPx && abs(dx) > abs(dy) * 1.2f) {
                            gestureMode = GestureMode.SWIPE_LOCKED
                            val delta = if (dx < 0f) 1 else -1
                            engine.switchTankDelta(delta, preserveCustomFish = engine.customPair)
                            onBiomeSwiped?.invoke(engine.activeTank)
                        }
                    }
                }
                return true
            }
            MotionEvent.ACTION_UP -> {
                if (gestureMode == GestureMode.PENDING && activePointerId != MotionEvent.INVALID_POINTER_ID) {
                    val idx = event.findPointerIndex(activePointerId)
                    if (idx >= 0) {
                        val upX = event.getX(idx)
                        val upY = event.getY(idx)
                        if (hypot(upX - downX, upY - downY) <= tapMaxMovePx) {
                            handleTap(upX / unitScale, upY / unitScale)
                        }
                    }
                }
                gestureMode = GestureMode.NONE
                activePointerId = MotionEvent.INVALID_POINTER_ID
                return true
            }
            MotionEvent.ACTION_POINTER_UP -> {
                val liftedId = event.getPointerId(event.actionIndex)
                if (liftedId == activePointerId) {
                    gestureMode = GestureMode.NONE
                    activePointerId = MotionEvent.INVALID_POINTER_ID
                }
                return true
            }
            MotionEvent.ACTION_CANCEL -> {
                gestureMode = GestureMode.NONE
                activePointerId = MotionEvent.INVALID_POINTER_ID
                return true
            }
        }
        return super.onTouchEvent(event)
    }

    private fun handleTap(worldX: Float, worldY: Float) {
        if (engine.tryOpenBottleAt(worldX, worldY)) {
            onBottleTapped?.invoke()
            return
        }
        val now = android.os.SystemClock.uptimeMillis()
        if (worldY <= engine.feedZoneMaxY()) {
            if (now - lastFeedMs >= 240L) {
                lastFeedMs = now
                engine.dropFoodAt(worldX)
                onFeedDropped?.invoke()
            }
        } else {
            if (now - lastRippleMs >= 200L) {
                lastRippleMs = now
                engine.triggerRippleAt(worldX, worldY)
                onRippleTriggered?.invoke()
            }
        }
    }
}
