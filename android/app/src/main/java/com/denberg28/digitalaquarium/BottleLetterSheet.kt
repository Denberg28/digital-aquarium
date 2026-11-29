package com.denberg28.digitalaquarium

import android.content.Context
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.graphics.Path
import android.graphics.RectF
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.util.TypedValue
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.widget.FrameLayout
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import kotlin.math.min
import kotlin.math.roundToInt
import kotlin.math.sin

// UI — Serene matte dark-slate Letter-in-a-Bottle modal sheet with custom minimalist vector doodle art canvas
class BottleLetterSheet(
    context: Context,
    private val callbacks: Callbacks,
) : FrameLayout(context) {

    interface Callbacks {
        fun onAnotherBottleRequested()
        fun onLetterClosed()
    }

    private companion object {
        const val COL_PANEL_BG = 0xF5111317.toInt()
        const val COL_PANEL_BORDER = 0xFF2D333E.toInt()
        const val COL_PARCHMENT_ACCENT = 0xFFE6D5B2.toInt()
        const val COL_CARD_BG = 0xFF181B21.toInt()
        const val COL_CARD_BG_PRIMARY = 0xFF232831.toInt()
        const val COL_CARD_BORDER = 0xFF2B313C.toInt()
        const val COL_TEXT_PRIMARY = 0xFFF0F2F5.toInt()
        const val COL_TEXT_BODY = 0xFFD9DFE8.toInt()
        const val COL_TEXT_MUTED = 0xFF8C94A3.toInt()
    }

    private val density = resources.displayMetrics.density
    private val scrollPanel: ScrollView
    private val categoryLabel: TextView
    private val titleView: TextView
    private val artView: BottleArtCanvasView
    private val bodyView: TextView
    private val signatureView: TextView

    init {
        visibility = View.GONE
        alpha = 0f
        setBackgroundColor(Color.argb(165, 0, 0, 0))
        isClickable = true
        setOnClickListener { callbacks.onLetterClosed() }

        val screenW = resources.displayMetrics.widthPixels
        scrollPanel = ScrollView(context).apply {
            isVerticalScrollBarEnabled = false
            overScrollMode = View.OVER_SCROLL_NEVER
            background = makeRoundedBg(COL_PANEL_BG, COL_PANEL_BORDER, 20f, 1f)
            isClickable = true
        }

        val container = LinearLayout(context).apply {
            orientation = LinearLayout.VERTICAL
            val pad = dp(20)
            setPadding(pad, pad, pad, pad)
        }

        // Top row: parchment tag + close button
        val headerRow = LinearLayout(context).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setPadding(0, 0, 0, dp(10))
        }

        categoryLabel = TextView(context).apply {
            setTextColor(COL_PARCHMENT_ACCENT)
            setTextSize(TypedValue.COMPLEX_UNIT_SP, 10.5f)
            typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD)
            letterSpacing = 0.12f
        }
        headerRow.addView(categoryLabel, LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f))

        val closeBtn = TextView(context).apply {
            text = "✕"
            gravity = Gravity.CENTER
            setTextColor(COL_TEXT_MUTED)
            setTextSize(TypedValue.COMPLEX_UNIT_SP, 13f)
            background = makeRoundedBg(COL_CARD_BG, COL_CARD_BORDER, 15f, 1f)
            setOnClickListener { callbacks.onLetterClosed() }
        }
        headerRow.addView(closeBtn, LinearLayout.LayoutParams(dp(30), dp(30)))
        container.addView(headerRow)

        titleView = TextView(context).apply {
            setTextColor(COL_TEXT_PRIMARY)
            setTextSize(TypedValue.COMPLEX_UNIT_SP, 18f)
            typeface = Typeface.create(Typeface.SERIF, Typeface.BOLD)
            setPadding(0, dp(2), 0, dp(12))
        }
        container.addView(titleView)

        artView = BottleArtCanvasView(context).apply {
            visibility = View.GONE
            background = makeRoundedBg(0xFF0A0D12.toInt(), 0xFF232833.toInt(), 14f, 1f)
        }
        container.addView(
            artView,
            LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(156)).apply {
                bottomMargin = dp(14)
            }
        )

        bodyView = TextView(context).apply {
            setTextColor(COL_TEXT_BODY)
            setTextSize(TypedValue.COMPLEX_UNIT_SP, 14.5f)
            typeface = Typeface.create(Typeface.SERIF, Typeface.NORMAL)
            setLineSpacing(dp(4).toFloat(), 1.12f)
        }
        container.addView(bodyView)

        val divider = View(context).apply {
            setBackgroundColor(0xFF252A34.toInt())
        }
        container.addView(
            divider,
            LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(1)).apply {
                topMargin = dp(16)
                bottomMargin = dp(10)
            }
        )

        signatureView = TextView(context).apply {
            setTextColor(COL_PARCHMENT_ACCENT)
            setTextSize(TypedValue.COMPLEX_UNIT_SP, 12f)
            typeface = Typeface.create(Typeface.SERIF, Typeface.ITALIC)
            gravity = Gravity.END
            setPadding(0, 0, 0, dp(16))
        }
        container.addView(signatureView)

        // Minimal matte footer actions
        val btnRow = LinearLayout(context).apply {
            orientation = LinearLayout.HORIZONTAL
        }
        val anotherBtn = TextView(context).apply {
            text = "✦ Another Note"
            gravity = Gravity.CENTER
            setTextColor(COL_TEXT_PRIMARY)
            setTextSize(TypedValue.COMPLEX_UNIT_SP, 12.5f)
            typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD)
            setPadding(dp(10), dp(11), dp(10), dp(11))
            background = makeRoundedBg(COL_CARD_BG, COL_CARD_BORDER, 12f, 1f)
            setOnClickListener { callbacks.onAnotherBottleRequested() }
        }
        val releaseBtn = TextView(context).apply {
            text = "Release to Water"
            gravity = Gravity.CENTER
            setTextColor(COL_TEXT_PRIMARY)
            setTextSize(TypedValue.COMPLEX_UNIT_SP, 12.5f)
            typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD)
            setPadding(dp(10), dp(11), dp(10), dp(11))
            background = makeRoundedBg(COL_CARD_BG_PRIMARY, 0xFF3E4554.toInt(), 12f, 1f)
            setOnClickListener { callbacks.onLetterClosed() }
        }
        btnRow.addView(
            anotherBtn,
            LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply { marginEnd = dp(8) }
        )
        btnRow.addView(
            releaseBtn,
            LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        )
        container.addView(btnRow)

        scrollPanel.addView(
            container,
            ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT)
        )

        val lp = LayoutParams(computePanelWidth(screenW), LayoutParams.WRAP_CONTENT).apply {
            gravity = Gravity.CENTER
            val m = dp(16)
            setMargins(m, m, m, m)
        }
        addView(scrollPanel, lp)
    }

    override fun onSizeChanged(w: Int, h: Int, oldw: Int, oldh: Int) {
        super.onSizeChanged(w, h, oldw, oldh)
        if (w > 0 && w != oldw) {
            val lp = scrollPanel.layoutParams as? LayoutParams ?: return
            val desired = computePanelWidth(w)
            if (lp.width != desired) {
                lp.width = desired
                scrollPanel.layoutParams = lp
            }
        }
    }

    private fun computePanelWidth(containerW: Int): Int {
        val maxW = (364f * density).roundToInt()
        val availW = (containerW - dp(32)).coerceAtLeast(dp(250))
        return min(maxW, availW)
    }

    private var showing: Boolean = false

    fun showNote(note: BottleNote) {
        showing = true
        isClickable = true
        categoryLabel.text = "✦  ${note.category.label}"
        titleView.text = note.title
        bodyView.text = note.body
        signatureView.text = note.signature

        if (note.artKind != BottleArtKind.NONE) {
            artView.artKind = note.artKind
            artView.visibility = View.VISIBLE
            artView.invalidate()
        } else {
            artView.visibility = View.GONE
        }

        scrollPanel.scrollTo(0, 0)
        visibility = View.VISIBLE
        animate().cancel()
        animate().alpha(1f).setDuration(220L).start()
    }

    fun hideLetter() {
        showing = false
        isClickable = false
        animate().cancel()
        animate().alpha(0f).setDuration(150L).withEndAction {
            if (!showing) visibility = View.GONE
        }.start()
    }

    fun isShowing(): Boolean = showing

    private fun makeRoundedBg(fillColor: Int, strokeColor: Int, radiusDp: Float, strokeDp: Float): GradientDrawable =
        GradientDrawable().apply {
            shape = GradientDrawable.RECTANGLE
            cornerRadius = radiusDp * density
            setColor(fillColor)
            setStroke((strokeDp * density).roundToInt().coerceAtLeast(1), strokeColor)
        }

    private fun dp(v: Int): Int = (v * density).roundToInt()
}

// UI — Minimalist luminous fine-line vector doodle art renderer for BottleArtKind cards
private class BottleArtCanvasView(context: Context) : View(context) {

    var artKind: BottleArtKind = BottleArtKind.NONE

    private val stroke = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        style = Paint.Style.STROKE
        strokeCap = Paint.Cap.ROUND
        strokeJoin = Paint.Join.ROUND
    }
    private val fill = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        style = Paint.Style.FILL
    }
    private val path = Path()
    private val rect = RectF()

    override fun onDraw(canvas: Canvas) {
        super.onDraw(canvas)
        val w = width.toFloat()
        val h = height.toFloat()
        if (w <= 0f || h <= 0f) return
        val u = min(w, h) / 140f
        val cx = w * 0.5f
        val cy = h * 0.5f

        val ivory = 0xFFF3E7C9.toInt()
        val gold = 0xFFEAC27A.toInt()
        val aqua = 0xFF7FD9E8.toInt()
        val sage = 0xFF8CD9B2.toInt()
        val soft = 0xFF6B7D96.toInt()

        when (artKind) {
            BottleArtKind.CRESCENT_MOON_SEA -> {
                // Luminous crescent moon
                val mx = cx - 22f * u
                val my = cy - 22f * u
                val r = 20f * u
                fill.color = ivory
                canvas.drawCircle(mx, my, r, fill)
                fill.color = 0xFF0A0D12.toInt()
                canvas.drawCircle(mx + 8.5f * u, my - 5f * u, r * 0.88f, fill)
                // Quiet stars
                drawStar(canvas, cx + 34f * u, cy - 30f * u, 4.5f * u, gold)
                drawStar(canvas, cx + 14f * u, cy - 42f * u, 2.8f * u, ivory)
                drawStar(canvas, cx - 54f * u, cy - 34f * u, 3.0f * u, aqua)
                // Rippling moon reflection on dark sea
                stroke.strokeWidth = 1.6f * u
                val widths = floatArrayOf(46f, 34f, 22f, 12f)
                for (i in widths.indices) {
                    val y = cy + (16f + i * 11f) * u
                    stroke.color = if (i % 2 == 0) aqua else ivory
                    canvas.drawLine(cx - widths[i] * u, y, cx + widths[i] * u, y, stroke)
                }
            }
            BottleArtKind.ORIGAMI_BOAT -> {
                // Minimalist folded paper boat on 3 gentle waves
                stroke.color = ivory
                stroke.strokeWidth = 2.0f * u
                path.reset()
                path.moveTo(cx - 42f * u, cy + 8f * u)
                path.lineTo(cx - 28f * u, cy + 26f * u)
                path.lineTo(cx + 28f * u, cy + 26f * u)
                path.lineTo(cx + 42f * u, cy + 8f * u)
                path.close()
                canvas.drawPath(path, stroke)
                // Center sail triangle + fold lines
                canvas.drawLine(cx - 18f * u, cy + 8f * u, cx, cy - 34f * u, stroke)
                canvas.drawLine(cx + 18f * u, cy + 8f * u, cx, cy - 34f * u, stroke)
                stroke.color = gold
                stroke.strokeWidth = 1.3f * u
                canvas.drawLine(cx, cy - 34f * u, cx, cy + 26f * u, stroke)
                // Star above + gentle waves below
                drawStar(canvas, cx + 38f * u, cy - 28f * u, 4f * u, gold)
                stroke.color = aqua
                stroke.strokeWidth = 1.6f * u
                drawWaveLine(canvas, cx - 64f * u, cx + 64f * u, cy + 36f * u, 3.5f * u)
                drawWaveLine(canvas, cx - 44f * u, cx + 44f * u, cy + 46f * u, 2.5f * u)
            }
            BottleArtKind.LOTUS_BLOOM -> {
                // Concentric water rings
                stroke.color = aqua
                stroke.strokeWidth = 1.4f * u
                rect.set(cx - 56f * u, cy + 20f * u, cx + 56f * u, cy + 40f * u)
                canvas.drawOval(rect, stroke)
                stroke.color = soft
                rect.set(cx - 34f * u, cy + 24f * u, cx + 34f * u, cy + 36f * u)
                canvas.drawOval(rect, stroke)
                // Balanced lotus petals
                stroke.strokeWidth = 2.0f * u
                stroke.color = ivory
                drawPetal(canvas, cx, cy + 24f * u, 0f, 44f * u, 16f * u)
                stroke.color = gold
                drawPetal(canvas, cx, cy + 24f * u, -28f, 40f * u, 14f * u)
                drawPetal(canvas, cx, cy + 24f * u, 28f, 40f * u, 14f * u)
                stroke.color = sage
                drawPetal(canvas, cx, cy + 24f * u, -54f, 34f * u, 12f * u)
                drawPetal(canvas, cx, cy + 24f * u, 54f, 34f * u, 12f * u)
            }
            BottleArtKind.MOUNTAIN_SUNRISE -> {
                // Warm rising dawn sun
                stroke.color = gold
                stroke.strokeWidth = 2.0f * u
                rect.set(cx - 18f * u, cy - 30f * u, cx + 18f * u, cy + 6f * u)
                canvas.drawArc(rect, 180f, 180f, false, stroke)
                // Twin minimalist peaks
                stroke.color = ivory
                stroke.strokeWidth = 2.0f * u
                path.reset()
                path.moveTo(cx - 72f * u, cy + 34f * u)
                path.lineTo(cx - 26f * u, cy - 18f * u)
                path.lineTo(cx + 8f * u, cy + 22f * u)
                path.lineTo(cx + 34f * u, cy - 8f * u)
                path.lineTo(cx + 72f * u, cy + 34f * u)
                canvas.drawPath(path, stroke)
                // Water horizon + two distant birds
                stroke.color = aqua
                stroke.strokeWidth = 1.5f * u
                canvas.drawLine(cx - 64f * u, cy + 42f * u, cx + 64f * u, cy + 42f * u, stroke)
                stroke.color = ivory
                stroke.strokeWidth = 1.4f * u
                drawBird(canvas, cx + 38f * u, cy - 34f * u, 7f * u)
                drawBird(canvas, cx + 52f * u, cy - 26f * u, 5f * u)
            }
            BottleArtKind.LANTERN_DRIFT -> {
                // Floating glowing sky lantern
                stroke.color = gold
                stroke.strokeWidth = 2.1f * u
                path.reset()
                path.moveTo(cx - 16f * u, cy + 16f * u)
                path.quadTo(cx - 26f * u, cy - 12f * u, cx - 14f * u, cy - 34f * u)
                path.lineTo(cx + 14f * u, cy - 34f * u)
                path.quadTo(cx + 26f * u, cy - 12f * u, cx + 16f * u, cy + 16f * u)
                path.close()
                canvas.drawPath(path, stroke)
                // Inner warm flame dot
                fill.color = ivory
                canvas.drawCircle(cx, cy + 4f * u, 4.2f * u, fill)
                stroke.color = ivory
                stroke.strokeWidth = 1.2f * u
                canvas.drawLine(cx, cy - 34f * u, cx, cy + 16f * u, stroke)
                // Gentle sparks & stars
                drawStar(canvas, cx - 38f * u, cy - 22f * u, 3.8f * u, aqua)
                drawStar(canvas, cx + 40f * u, cy - 12f * u, 3.2f * u, gold)
                fill.color = gold
                canvas.drawCircle(cx - 6f * u, cy + 28f * u, 1.8f * u, fill)
                canvas.drawCircle(cx + 8f * u, cy + 36f * u, 1.5f * u, fill)
                canvas.drawCircle(cx - 2f * u, cy + 44f * u, 1.2f * u, fill)
            }
            BottleArtKind.WHALE_STARLIGHT -> {
                // Minimalist continuous-line gentle whale
                stroke.color = aqua
                stroke.strokeWidth = 2.2f * u
                path.reset()
                path.moveTo(cx - 52f * u, cy + 16f * u)
                path.quadTo(cx - 22f * u, cy - 20f * u, cx + 22f * u, cy - 4f * u)
                path.quadTo(cx + 42f * u, cy + 4f * u, cx + 52f * u, cy - 10f * u)
                path.moveTo(cx + 52f * u, cy - 10f * u)
                path.lineTo(cx + 64f * u, cy - 20f * u)
                path.moveTo(cx + 52f * u, cy - 10f * u)
                path.lineTo(cx + 62f * u, cy + 4f * u)
                path.moveTo(cx - 52f * u, cy + 16f * u)
                path.quadTo(cx - 6f * u, cy + 30f * u, cx + 38f * u, cy + 6f * u)
                canvas.drawPath(path, stroke)
                fill.color = ivory
                canvas.drawCircle(cx - 32f * u, cy + 10f * u, 2.2f * u, fill)
                // Constellation arc overhead
                drawStar(canvas, cx - 34f * u, cy - 32f * u, 3.5f * u, gold)
                drawStar(canvas, cx - 4f * u, cy - 40f * u, 4.2f * u, ivory)
                drawStar(canvas, cx + 28f * u, cy - 34f * u, 3.2f * u, gold)
                stroke.color = soft
                stroke.strokeWidth = 1.0f * u
                canvas.drawLine(cx - 30f * u, cy - 33f * u, cx - 8f * u, cy - 39f * u, stroke)
                canvas.drawLine(cx, cy - 39f * u, cx + 24f * u, cy - 35f * u, stroke)
            }
            BottleArtKind.ZEN_CAIRN -> {
                // 4 balanced river stones + bamboo sprig
                val stones = arrayOf(
                    floatArrayOf(0f, 34f, 32f, 10f),
                    floatArrayOf(-2f, 16f, 24f, 9f),
                    floatArrayOf(2f, 0f, 17f, 8f),
                    floatArrayOf(0f, -15f, 11f, 7f),
                )
                stroke.strokeWidth = 2.0f * u
                for (i in stones.indices) {
                    val s = stones[i]
                    stroke.color = if (i % 2 == 0) ivory else aqua
                    rect.set(cx + (s[0] - s[2]) * u, cy + (s[1] - s[3]) * u, cx + (s[0] + s[2]) * u, cy + (s[1] + s[3]) * u)
                    canvas.drawOval(rect, stroke)
                }
                stroke.color = sage
                stroke.strokeWidth = 1.7f * u
                canvas.drawLine(cx + 46f * u, cy + 44f * u, cx + 42f * u, cy - 34f * u, stroke)
                canvas.drawLine(cx + 43f * u, cy - 10f * u, cx + 58f * u, cy - 20f * u, stroke)
                canvas.drawLine(cx + 43f * u, cy + 6f * u, cx + 30f * u, cy - 2f * u, stroke)
            }
            BottleArtKind.COMPASS_ROSE -> {
                val r = 40f * u
                stroke.color = soft
                stroke.strokeWidth = 1.3f * u
                canvas.drawCircle(cx, cy, r, stroke)
                canvas.drawCircle(cx, cy, r * 0.72f, stroke)
                // 4 main star points
                stroke.color = ivory
                stroke.strokeWidth = 2.0f * u
                drawStar(canvas, cx, cy, r * 0.96f, ivory)
                stroke.color = gold
                stroke.strokeWidth = 1.4f * u
                val d = r * 0.48f
                canvas.drawLine(cx - d, cy - d, cx + d, cy + d, stroke)
                canvas.drawLine(cx + d, cy - d, cx - d, cy + d, stroke)
                fill.color = aqua
                canvas.drawCircle(cx, cy, 4.2f * u, fill)
            }
            BottleArtKind.NONE -> Unit
        }
    }

    private fun drawStar(canvas: Canvas, x: Float, y: Float, r: Float, color: Int) {
        stroke.color = color
        stroke.strokeWidth = (r * 0.28f).coerceAtLeast(2.2f)
        canvas.drawLine(x - r, y, x + r, y, stroke)
        canvas.drawLine(x, y - r, x, y + r, stroke)
    }

    private fun drawWaveLine(canvas: Canvas, x0: Float, x1: Float, y: Float, amp: Float) {
        path.reset()
        val steps = 16
        for (i in 0..steps) {
            val t = i.toFloat() / steps
            val x = x0 + (x1 - x0) * t
            val wy = y + sin(t * 12.566f) * amp
            if (i == 0) path.moveTo(x, wy) else path.lineTo(x, wy)
        }
        canvas.drawPath(path, stroke)
    }

    private fun drawPetal(canvas: Canvas, ox: Float, oy: Float, angleDeg: Float, len: Float, w: Float) {
        canvas.save()
        canvas.translate(ox, oy)
        canvas.rotate(angleDeg)
        path.reset()
        path.moveTo(0f, 0f)
        path.quadTo(-w, -len * 0.55f, 0f, -len)
        path.quadTo(w, -len * 0.55f, 0f, 0f)
        canvas.drawPath(path, stroke)
        canvas.restore()
    }

    private fun drawBird(canvas: Canvas, x: Float, y: Float, span: Float) {
        path.reset()
        path.moveTo(x - span, y)
        path.quadTo(x - span * 0.45f, y - span * 0.55f, x, y)
        path.quadTo(x + span * 0.45f, y - span * 0.55f, x + span, y)
        canvas.drawPath(path, stroke)
    }
}
