package com.denberg28.digitalaquarium

import android.graphics.Canvas
import android.graphics.LinearGradient
import android.graphics.Paint
import android.graphics.Path
import android.graphics.RectF
import android.graphics.Shader
import android.graphics.Typeface
import kotlin.math.abs
import kotlin.math.cos
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sin

// UI — Zero-allocation 60-120 FPS high-DPI OLED vector renderer for Android App & Live Wallpaper
class AquariumCanvasRenderer {

    var crispGlowEnabled: Boolean = false

    private val bgPaint = Paint(Paint.DITHER_FLAG).apply { style = Paint.Style.FILL }
    private val fillPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply { style = Paint.Style.FILL }
    private val strokePaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        style = Paint.Style.STROKE
        strokeCap = Paint.Cap.ROUND
        strokeJoin = Paint.Join.ROUND
    }
    private val glowPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        style = Paint.Style.STROKE
        strokeCap = Paint.Cap.ROUND
        strokeJoin = Paint.Join.ROUND
    }
    private val textPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        textAlign = Paint.Align.CENTER
        typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD)
    }

    private val seabedFillPath = Path()
    private val seabedEdgePath = Path()
    private val surfacePath = Path()
    private val tempPath = Path()
    private val tempRect = RectF()

    private var cachedW: Int = -1
    private var cachedH: Int = -1
    private var cachedBiome: TankBiomeId? = null
    private var cachedUnitScale: Float = 1f
    private var cachedWorldW: Float = 480f
    private var cachedWorldH: Float = 320f

    // Layout — Computes proportional high-DPI unit scale preserving exact fish proportions in portrait & landscape
    fun computeUnitScale(viewW: Int, viewH: Int): Float {
        val minDim = min(viewW, viewH).coerceAtLeast(240).toFloat()
        return minDim / 320f
    }

    fun render(canvas: Canvas, viewW: Int, viewH: Int, engine: AquariumEngine, topInsetPx: Float = 0f) {
        if (viewW <= 0 || viewH <= 0) return

        val unitScale = computeUnitScale(viewW, viewH)
        val worldW = viewW / unitScale
        val worldH = viewH / unitScale
        val surfaceY = max(22f, (topInsetPx / unitScale) + 18f)

        engine.setWorldSize(worldW, worldH, surfaceY)
        ensureStaticCache(viewW, viewH, unitScale, engine.activeTank, worldW, worldH)

        // 1) Pure OLED ink-black anchored depth backdrop
        canvas.drawRect(0f, 0f, viewW.toFloat(), viewH.toFloat(), bgPaint)

        // Draw entire scene in crisp native device pixels using world-to-pixel scale transform
        canvas.save()
        canvas.scale(unitScale, unitScale)

        val theme = AquariumCatalog.getTank(engine.activeTank)
        drawWaterSurface(canvas, engine, theme)
        drawBackgroundHardscape(canvas, engine, theme)
        drawSeabed(canvas, engine, theme)
        drawMotes(canvas, engine, theme)
        drawSeaweeds(canvas, engine, theme)
        drawForegroundHardscape(canvas, engine, theme)
        drawShells(canvas, engine)
        drawVisitors(canvas, engine)
        drawCrawler(canvas, engine)
        drawRipples(canvas, engine, theme)
        drawBubbles(canvas, engine, theme)
        drawPellets(canvas, engine)
        drawFishes(canvas, engine)
        drawBabyFish(canvas, engine)
        drawBrightnessBar(canvas, engine)
        drawTankBanner(canvas, engine, theme)

        canvas.restore()
    }

    private fun ensureStaticCache(
        viewW: Int,
        viewH: Int,
        unitScale: Float,
        biome: TankBiomeId,
        worldW: Float,
        worldH: Float,
    ) {
        if (cachedW == viewW && cachedH == viewH && cachedBiome == biome &&
            abs(cachedUnitScale - unitScale) < 0.001f
        ) {
            return
        }
        cachedW = viewW
        cachedH = viewH
        cachedBiome = biome
        cachedUnitScale = unitScale
        cachedWorldW = worldW
        cachedWorldH = worldH

        val theme = AquariumCatalog.getTank(biome)
        bgPaint.shader = LinearGradient(
            0f, 0f, 0f, viewH * 0.45f,
            theme.bgTopColor, AquariumCatalog.COLOR_BG_BOTTOM,
            Shader.TileMode.CLAMP
        )

        // Precompute crisp seabed spline path once per resize/biome switch (zero per-frame Path work)
        seabedFillPath.reset()
        seabedEdgePath.reset()
        val steps = 64
        for (i in 0..steps) {
            val x = (i.toFloat() / steps) * worldW
            val y = AquariumCatalog.floorSurfaceY(x, worldW, worldH, biome)
            if (i == 0) {
                seabedFillPath.moveTo(x, y)
                seabedEdgePath.moveTo(x, y)
            } else {
                seabedFillPath.lineTo(x, y)
                seabedEdgePath.lineTo(x, y)
            }
        }
        seabedFillPath.lineTo(worldW, worldH + 4f)
        seabedFillPath.lineTo(0f, worldH + 4f)
        seabedFillPath.close()
    }

    // UI — Crisp shimmering water surface wave with subtle traveling overhead glints
    private fun drawWaterSurface(canvas: Canvas, engine: AquariumEngine, theme: TankThemeDef) {
        val sy = engine.waterSurfaceY
        val t = engine.elapsedSec
        val w = engine.worldW
        val step = 12f

        surfacePath.reset()
        var x = 0f
        var first = true
        while (x <= w + step) {
            val clampedX = min(x, w)
            val y = sy + sin(clampedX * 0.025f + t * 1.4f) * 1.6f
            if (first) {
                surfacePath.moveTo(clampedX, y)
                first = false
            } else {
                surfacePath.lineTo(clampedX, y)
            }
            x += step
        }

        // Tight underside reflection line
        canvas.save()
        canvas.translate(0f, 1.4f)
        strokePaint.color = theme.surfaceGlowColor
        strokePaint.strokeWidth = 1.6f
        canvas.drawPath(surfacePath, strokePaint)
        canvas.restore()

        // Primary crisp luminous water line
        strokePaint.color = theme.surfaceLineColor
        strokePaint.strokeWidth = 1.35f
        canvas.drawPath(surfacePath, strokePaint)

        // Traveling crest glints
        strokePaint.color = AquariumCatalog.blendColor(theme.surfaceLineColor, 0xFFFFFFFF.toInt(), 0.62f)
        strokePaint.strokeWidth = 1.25f
        var gx = 16f
        while (gx < w - 16f) {
            val s = sin(gx * 0.025f + t * 1.4f)
            if (s > 0.80f) {
                val gy = sy + s * 1.6f
                canvas.drawLine(gx - 4f, gy, gx + 4f, gy, strokePaint)
            }
            gx += 16f
        }
    }

    // UI — Per-biome mid/upper background hardscape
    private fun drawBackgroundHardscape(canvas: Canvas, engine: AquariumEngine, theme: TankThemeDef) {
        val w = engine.worldW
        val h = engine.worldH
        val sy = engine.waterSurfaceY

        when (engine.activeTank) {
            TankBiomeId.IWAGUMI_NATURE -> {
                val woodCol = 0xFF5A4535.toInt()
                val hiCol = 0xFF7D634E.toInt()
                val bx = w * 0.11f
                val by = engine.floorY(bx)
                drawWoodBranch(canvas, bx, by, bx + 22f, by - 38f, 2.5f, woodCol, hiCol)
                drawWoodBranch(canvas, bx + 22f, by - 38f, bx + 46f, by - 66f, 2.2f, woodCol, hiCol)
                drawWoodBranch(canvas, bx + 46f, by - 66f, bx + 82f, by - 88f, 1.6f, woodCol, hiCol)
                drawWoodBranch(canvas, bx + 46f, by - 66f, bx + 30f, by - 94f, 1.6f, woodCol, hiCol)
                drawWoodBranch(canvas, bx + 32f, by - 52f, bx + 66f, by - 60f, 1.6f, woodCol, hiCol)
                drawWoodBranch(canvas, bx + 66f, by - 60f, bx + 92f, by - 70f, 1.4f, woodCol, hiCol)
            }
            TankBiomeId.ZEN_KOI_POND -> {
                val padFill = 0xFF0A1F18.toInt()
                val padEdge = 0xFF4F8769.toInt()
                val lotusCol = theme.accentAColor
                val lotusHi = 0xFFEAD4DC.toInt()
                drawLilyPad(canvas, w * 0.25f, sy + 2f, 26f, true, padFill, padEdge, lotusCol, lotusHi)
                drawLilyPad(canvas, w * 0.35f, sy + 2f, 16f, false, padFill, padEdge, lotusCol, lotusHi)
                drawLilyPad(canvas, w * 0.72f, sy + 2f, 24f, false, padFill, padEdge, lotusCol, lotusHi)
                drawLilyPad(canvas, w * 0.81f, sy + 2f, 15f, true, padFill, padEdge, lotusCol, lotusHi)
            }
            TankBiomeId.CORAL_REEF_LAGOON -> {
                val pinkCol = theme.accentAColor
                val lavCol = theme.accentBColor
                val lx1 = w * 0.14f
                val ly1 = engine.floorY(lx1)
                drawCrispLine(canvas, lx1, ly1, lx1 - 4f, ly1 - 62f, 2.6f, pinkCol)
                drawCrispLine(canvas, lx1 - 4f, ly1 - 62f, lx1 - 16f, ly1 - 90f, 1.8f, pinkCol)
                drawCrispLine(canvas, lx1 - 4f, ly1 - 62f, lx1 + 10f, ly1 - 94f, 1.8f, pinkCol)
                drawCrispLine(canvas, lx1 + 10f, ly1 - 94f, lx1 + 24f, ly1 - 108f, 1.5f, pinkCol)

                val lx2 = w * 0.28f
                val ly2 = engine.floorY(lx2)
                drawCrispLine(canvas, lx2, ly2, lx2 + 2f, ly2 - 50f, 2.5f, lavCol)
                drawCrispLine(canvas, lx2 + 2f, ly2 - 50f, lx2 - 12f, ly2 - 76f, 1.8f, lavCol)
                drawCrispLine(canvas, lx2 + 2f, ly2 - 50f, lx2 + 16f, ly2 - 72f, 1.8f, lavCol)

                val rx1 = w * 0.86f
                val ry1 = engine.floorY(rx1)
                drawCrispLine(canvas, rx1, ry1, rx1 + 4f, ry1 - 68f, 2.6f, pinkCol)
                drawCrispLine(canvas, rx1 + 4f, ry1 - 68f, rx1 - 12f, ry1 - 96f, 1.8f, pinkCol)
                drawCrispLine(canvas, rx1 + 4f, ry1 - 68f, rx1 + 20f, ry1 - 98f, 1.8f, pinkCol)

                val rx2 = w * 0.74f
                val ry2 = engine.floorY(rx2)
                drawCrispLine(canvas, rx2, ry2, rx2 - 4f, ry2 - 52f, 2.5f, lavCol)
                drawCrispLine(canvas, rx2 - 4f, ry2 - 52f, rx2 - 16f, ry2 - 76f, 1.8f, lavCol)
                drawCrispLine(canvas, rx2 - 4f, ry2 - 52f, rx2 + 10f, ry2 - 74f, 1.8f, lavCol)
            }
            TankBiomeId.BAMBOO_SANCTUARY -> {
                val stalkCol = 0xFF204535.toInt()
                val nodeCol = theme.accentAColor
                val leafCol = theme.floraCoreColor
                val fracs = floatArrayOf(0.085f, 0.165f, 0.835f, 0.915f)
                val tops = floatArrayOf(sy + 34f, sy + 58f, sy + 50f, sy + 30f)
                val nodeGap = if (h > 440f) 62f else 46f
                for (i in fracs.indices) {
                    val sx = w * fracs[i]
                    val topY = tops[i]
                    val botY = engine.floorY(sx)
                    drawCrispLine(canvas, sx, topY, sx, botY, 3.6f, stalkCol)
                    var ny = topY + 32f
                    var stepIdx = 0
                    while (ny < botY - 18f) {
                        drawCrispLine(canvas, sx - 3.5f, ny, sx + 3.5f, ny, 1.5f, nodeCol)
                        val dir = if ((i + stepIdx) % 2 == 0) 1f else -1f
                        drawCrispLine(canvas, sx, ny, sx + dir * 14f, ny - 8f, 1.25f, leafCol)
                        drawCrispLine(canvas, sx, ny, sx + dir * 10f, ny - 13f, 1.05f, nodeCol)
                        ny += nodeGap
                        stepIdx++
                    }
                }
            }
            TankBiomeId.ABYSSAL_TRENCH -> {
                val fillCol = 0xFF070712.toInt()
                val edgeCol = 0xFF343357.toInt()
                drawSpire(canvas, 0f, h - 22f, w * 0.08f, h - 134f, w * 0.15f, h - 24f, fillCol, edgeCol)
                drawSpire(canvas, w * 0.85f, h - 24f, w * 0.93f, h - 140f, w, h - 22f, fillCol, edgeCol)
            }
            TankBiomeId.AMAZON_BLACKWATER -> {
                val rootCol = theme.accentAColor
                val hiCol = theme.accentBColor
                val lx = w * 0.09f
                drawWoodBranch(canvas, lx, sy, lx + 20f, sy + 56f, 3.2f, rootCol, hiCol)
                drawWoodBranch(canvas, lx + 20f, sy + 56f, lx + 64f, sy + 112f, 2.4f, rootCol, hiCol)
                drawWoodBranch(canvas, lx + 64f, sy + 112f, lx + 108f, sy + 146f, 1.6f, rootCol, hiCol)
                drawWoodBranch(canvas, lx + 20f, sy + 56f, lx - 2f, sy + 124f, 1.6f, rootCol, hiCol)
                drawWoodBranch(canvas, lx + 48f, sy + 92f, lx + 92f, sy + 96f, 1.5f, rootCol, hiCol)

                val rx = w * 0.89f
                drawWoodBranch(canvas, rx, sy, rx - 24f, sy + 60f, 3.2f, rootCol, hiCol)
                drawWoodBranch(canvas, rx - 24f, sy + 60f, rx - 62f, sy + 116f, 2.4f, rootCol, hiCol)
                drawWoodBranch(canvas, rx - 62f, sy + 116f, rx - 86f, sy + 150f, 1.6f, rootCol, hiCol)
                drawWoodBranch(canvas, rx - 24f, sy + 60f, rx + 6f, sy + 126f, 1.6f, rootCol, hiCol)
            }
        }
    }

    private fun drawWoodBranch(
        canvas: Canvas,
        x0: Float, y0: Float, x1: Float, y1: Float,
        w: Float, woodCol: Int, hiCol: Int,
    ) {
        drawCrispLine(canvas, x0, y0, x1, y1, w, woodCol)
        drawCrispLine(canvas, x0, y0 - 1.1f, x1, y1 - 1.1f, 0.85f, hiCol)
    }

    private fun drawLilyPad(
        canvas: Canvas,
        px: Float, py: Float, rx: Float, withLotus: Boolean,
        fillCol: Int, edgeCol: Int, lotusCol: Int, lotusHi: Int,
    ) {
        tempRect.set(px - rx, py - 4.2f, px + rx, py + 4.2f)
        fillPaint.color = fillCol
        canvas.drawOval(tempRect, fillPaint)
        strokePaint.color = edgeCol
        strokePaint.strokeWidth = 1.25f
        canvas.drawOval(tempRect, strokePaint)
        if (withLotus) {
            drawCrispLine(canvas, px - 10f, py - 1f, px - 5f, py - 8.5f, 1.3f, lotusCol)
            drawCrispLine(canvas, px - 5f, py - 8.5f, px, py - 2f, 1.3f, lotusCol)
            drawCrispLine(canvas, px + 10f, py - 1f, px + 5f, py - 8.5f, 1.3f, lotusCol)
            drawCrispLine(canvas, px + 5f, py - 8.5f, px, py - 2f, 1.3f, lotusCol)
            drawCrispLine(canvas, px - 4f, py - 2f, px, py - 11.5f, 1.35f, lotusHi)
            drawCrispLine(canvas, px + 4f, py - 2f, px, py - 11.5f, 1.35f, lotusHi)
        }
    }

    private fun drawSpire(
        canvas: Canvas,
        x0: Float, y0: Float, x1: Float, y1: Float, x2: Float, y2: Float,
        fillCol: Int, edgeCol: Int,
    ) {
        tempPath.reset()
        tempPath.moveTo(x0, y0)
        tempPath.lineTo(x1, y1)
        tempPath.lineTo(x2, y2)
        tempPath.close()
        fillPaint.color = fillCol
        canvas.drawPath(tempPath, fillPaint)
        drawCrispLine(canvas, x0, y0, x1, y1, 1.3f, edgeCol)
        drawCrispLine(canvas, x1, y1, x2, y2, 1.3f, edgeCol)
    }

    private fun drawSeabed(canvas: Canvas, engine: AquariumEngine, theme: TankThemeDef) {
        fillPaint.color = theme.substrateColor
        canvas.drawPath(seabedFillPath, fillPaint)
        strokePaint.color = theme.pebbleColor
        strokePaint.strokeWidth = 1.2f
        canvas.drawPath(seabedEdgePath, strokePaint)

        // Subtle oval sand pebbles along center valley
        val pebbleFracs = floatArrayOf(0.46f, 0.57f, 0.68f)
        for (pf in pebbleFracs) {
            val px = pf * engine.worldW
            val py = engine.floorY(px) + 8f
            tempRect.set(px - 11f, py - 3f, px + 11f, py + 3f)
            canvas.drawOval(tempRect, strokePaint)
        }
    }

    private fun drawMotes(canvas: Canvas, engine: AquariumEngine, theme: TankThemeDef) {
        val brightCol = theme.moteColor
        val dimCol = AquariumCatalog.blendColor(AquariumCatalog.COLOR_BG_BOTTOM, theme.moteColor, 0.55f)
        for (m in engine.motes) {
            fillPaint.color = if (m.bright) brightCol else dimCol
            canvas.drawCircle(m.x, m.y, if (m.bright) 1.05f else 0.75f, fillPaint)
        }
    }

    private fun drawSeaweeds(canvas: Canvas, engine: AquariumEngine, theme: TankThemeDef) {
        val t = engine.elapsedSec
        val tideLean = engine.floorCurrent * 12f
        strokePaint.color = theme.floraCoreColor
        strokePaint.strokeWidth = AquariumCatalog.STROKE_MEDIUM_U * 1.85f

        for (sw in engine.seaweeds) {
            val baseY = engine.floorY(sw.baseX) + 2f
            tempPath.reset()
            tempPath.moveTo(sw.baseX, baseY)
            for (s in 1..sw.segments) {
                val frac = s.toFloat() / sw.segments
                val sway = sin(t * sw.swaySpeed + sw.phaseOffset + frac * 2.4f) * sw.swayAmp * frac +
                    tideLean * frac * frac
                tempPath.lineTo(sw.baseX + sway, baseY - sw.height * frac)
            }
            if (crispGlowEnabled) {
                glowPaint.color = AquariumCatalog.withAlpha(theme.floraCoreColor, 0.22f)
                glowPaint.strokeWidth = strokePaint.strokeWidth * 2.4f
                canvas.drawPath(tempPath, glowPaint)
            }
            canvas.drawPath(tempPath, strokePaint)
        }
    }

    // UI — Per-biome foreground hardscape (Seiryu stones, CO2 diffuser, boulders, anemones, slabs, vents, swords)
    private fun drawForegroundHardscape(canvas: Canvas, engine: AquariumEngine, theme: TankThemeDef) {
        val w = engine.worldW
        when (engine.activeTank) {
            TankBiomeId.IWAGUMI_NATURE -> {
                val fillCol = 0xFF0A1117.toInt()
                val edgeCol = 0xFF334B59.toInt()
                val ridgeCol = 0xFF4B697A.toInt()
                val s1x = w * 0.21f
                val s1y = engine.floorY(s1x) + 4f
                drawStone5(canvas, s1x - 24f, s1y, s1x - 14f, s1y - 20f, s1x + 8f, s1y - 29f,
                    s1x + 20f, s1y - 16f, s1x + 24f, s1y - 2f, s1x, s1y - 14f, s1x - 4f, s1y - 4f,
                    fillCol, edgeCol, ridgeCol)

                val s2x = w * 0.32f
                val s2y = engine.floorY(s2x) + 4f
                drawStone5(canvas, s2x - 35f, s2y, s2x - 23f, s2y - 28f, s2x + 13f, s2y - 48f,
                    s2x + 27f, s2y - 26f, s2x + 35f, s2y + 1f, s2x - 3f, s2y - 20f, s2x - 11f, s2y - 2f,
                    fillCol, edgeCol, ridgeCol)

                val s3x = w * 0.78f
                val s3y = engine.floorY(s3x) + 4f
                drawStone5(canvas, s3x - 30f, s3y, s3x - 20f, s3y - 20f, s3x - 4f, s3y - 31f,
                    s3x + 18f, s3y - 22f, s3x + 30f, s3y - 2f, s3x - 1f, s3y - 15f, s3x + 2f, s3y - 4f,
                    fillCol, edgeCol, ridgeCol)

                // Dwarf hairgrass tufts
                val grassCol = 0xFF458262.toInt()
                val tuftFracs = floatArrayOf(0.16f, 0.26f, 0.39f, 0.72f, 0.85f)
                for (tf in tuftFracs) {
                    val bx = tf * w
                    val by = engine.floorY(bx) + 1f
                    drawCrispLine(canvas, bx - 1f, by, bx - 7f, by - 11f, 1.15f, grassCol)
                    drawCrispLine(canvas, bx, by, bx - 3f, by - 15f, 1.15f, grassCol)
                    drawCrispLine(canvas, bx, by, bx + 2f, by - 14f, 1.15f, grassCol)
                    drawCrispLine(canvas, bx + 1f, by, bx + 7f, by - 10f, 1.15f, grassCol)
                }

                // Far-left corner glass CO2 diffuser cup
                val cx = w * 0.05f
                val fy = engine.floorY(cx)
                val glassCol = 0xFF4C7282.toInt()
                val discCol = 0xFFAAC6D1.toInt()
                drawCrispLine(canvas, cx - 8f, fy - 24f, cx - 8f, fy - 3f, 1.1f, glassCol)
                drawCrispLine(canvas, cx - 8f, fy - 3f, cx, fy - 3f, 1.1f, glassCol)
                drawCrispLine(canvas, cx, fy - 3f, cx, fy - 8f, 1.1f, glassCol)
                drawCrispLine(canvas, cx - 5f, fy - 14f, cx - 5f, fy - 8f, 1.1f, glassCol)
                drawCrispLine(canvas, cx + 5f, fy - 14f, cx + 5f, fy - 8f, 1.1f, glassCol)
                drawCrispLine(canvas, cx - 5f, fy - 8f, cx + 5f, fy - 8f, 1.1f, glassCol)
                drawCrispLine(canvas, cx - 4f, fy - 12f, cx + 4f, fy - 12f, 1.4f, discCol)
            }
            TankBiomeId.ZEN_KOI_POND -> {
                val rockFill = 0xFF0A1416.toInt()
                val rockEdge = theme.accentBColor
                val mossCol = theme.floraCoreColor
                val rocks = arrayOf(
                    floatArrayOf(0.13f, 34f, 14f),
                    floatArrayOf(0.23f, 24f, 10f),
                    floatArrayOf(0.78f, 26f, 11f),
                    floatArrayOf(0.88f, 32f, 14f),
                )
                for (r in rocks) {
                    val rx = r[0] * w
                    val ry = engine.floorY(rx) + 4f
                    val rw = r[1]
                    val rh = r[2]
                    tempRect.set(rx - rw, ry - rh, rx + rw, ry + rh)
                    fillPaint.color = rockFill
                    canvas.drawOval(tempRect, fillPaint)
                    strokePaint.color = rockEdge
                    strokePaint.strokeWidth = 1.3f
                    canvas.drawOval(tempRect, strokePaint)
                    drawCrispLine(canvas, rx - rw * 0.5f, ry - rh + 2f, rx + rw * 0.35f, ry - rh + 2f, 1.4f, mossCol)
                }
            }
            TankBiomeId.CORAL_REEF_LAGOON -> {
                val fillCol = 0xFF0B121C.toInt()
                val edgeCol = 0xFF3A5B73.toInt()
                val ridgeCol = 0xFF527994.toInt()
                val lx = w * 0.22f
                val ly = engine.floorY(lx) + 4f
                drawStone5(canvas, lx - 52f, ly, lx - 32f, ly - 24f, lx, ly - 32f,
                    lx + 36f, ly - 22f, lx + 52f, ly, lx, ly - 17f, lx - 8f, ly - 4f,
                    fillCol, edgeCol, ridgeCol)

                val rx = w * 0.79f
                val ry = engine.floorY(rx) + 4f
                drawStone5(canvas, rx - 52f, ry, rx - 34f, ry - 22f, rx + 2f, ry - 32f,
                    rx + 34f, ry - 24f, rx + 52f, ry, rx + 2f, ry - 17f, rx + 10f, ry - 4f,
                    fillCol, edgeCol, ridgeCol)

                val tipCol = 0xFF88B8A8.toInt()
                val stemCol = theme.accentAColor
                val anemFracs = floatArrayOf(0.22f, 0.31f, 0.72f, 0.80f)
                for (af in anemFracs) {
                    val bx = af * w
                    val by = engine.floorY(bx) - 2f
                    val sway = sin(engine.elapsedSec * 2.2f + bx * 0.1f) * 3.2f
                    var dx = -6f
                    while (dx <= 6f) {
                        drawCrispLine(canvas, bx + dx * 0.5f, by, bx + dx + sway, by - 12f, 1.3f, stemCol)
                        fillPaint.color = tipCol
                        canvas.drawCircle(bx + dx + sway, by - 13f, 1.3f, fillPaint)
                        dx += 4f
                    }
                }
            }
            TankBiomeId.BAMBOO_SANCTUARY -> {
                val fillCol = 0xFF051210.toInt()
                val edgeCol = theme.accentBColor
                val hiCol = theme.accentAColor
                val slabs = arrayOf(
                    floatArrayOf(0.12f, 68f, 12f, 6f),
                    floatArrayOf(0.15f, 44f, 10f, 16f),
                    floatArrayOf(0.74f, 72f, 12f, 6f),
                    floatArrayOf(0.77f, 42f, 10f, 16f),
                )
                for (s in slabs) {
                    val sx = s[0] * w
                    val sy = engine.floorY(sx) - s[3]
                    tempRect.set(sx, sy, sx + s[1], sy + s[2])
                    fillPaint.color = fillCol
                    canvas.drawRoundRect(tempRect, 3f, 3f, fillPaint)
                    strokePaint.color = edgeCol
                    strokePaint.strokeWidth = 1.25f
                    canvas.drawRoundRect(tempRect, 3f, 3f, strokePaint)
                    drawCrispLine(canvas, sx + 4f, sy, sx + s[1] - 4f, sy, 1.3f, hiCol)
                }
            }
            TankBiomeId.ABYSSAL_TRENCH -> {
                val fillCol = 0xFF070614.toInt()
                val edgeCol = 0xFF3D357A.toInt()
                drawHydroVent(canvas, w * 0.217f, engine.floorY(w * 0.217f) + 6f, fillCol, edgeCol, theme.accentAColor)
                drawHydroVent(canvas, w * 0.779f, engine.floorY(w * 0.779f) + 6f, fillCol, edgeCol, theme.accentBColor)
            }
            TankBiomeId.AMAZON_BLACKWATER -> {
                val woodCol = theme.accentAColor
                val hiCol = theme.accentBColor
                val leafCol = theme.floraCoreColor
                val x0 = w * 0.16f
                val x1 = w * 0.37f
                drawWoodBranch(canvas, x0, engine.floorY(x0) - 4f, x1, engine.floorY(x1), 4.4f, woodCol, hiCol)
                val swordFracs = floatArrayOf(0.20f, 0.32f, 0.78f)
                for (sf in swordFracs) {
                    val bx = sf * w
                    val by = engine.floorY(bx) + 1f
                    drawCrispLine(canvas, bx, by, bx - 12f, by - 16f, 1.5f, leafCol)
                    drawCrispLine(canvas, bx, by, bx - 4f, by - 22f, 1.5f, leafCol)
                    drawCrispLine(canvas, bx, by, bx + 5f, by - 20f, 1.5f, leafCol)
                    drawCrispLine(canvas, bx, by, bx + 13f, by - 14f, 1.5f, leafCol)
                }
            }
        }
    }

    private fun drawHydroVent(
        canvas: Canvas,
        cx: Float, by: Float,
        fillCol: Int, edgeCol: Int, rimCol: Int,
    ) {
        val ty = by - 30f
        tempPath.reset()
        tempPath.moveTo(cx - 22f, by)
        tempPath.lineTo(cx - 8f, ty)
        tempPath.lineTo(cx + 8f, ty)
        tempPath.lineTo(cx + 22f, by)
        tempPath.close()
        fillPaint.color = fillCol
        canvas.drawPath(tempPath, fillPaint)
        drawCrispLine(canvas, cx - 22f, by, cx - 8f, ty, 1.3f, edgeCol)
        drawCrispLine(canvas, cx + 22f, by, cx + 8f, ty, 1.3f, edgeCol)
        drawCrispLine(canvas, cx - 8f, ty, cx + 8f, ty, 2.1f, rimCol)
        drawCrispLine(canvas, cx - 5f, ty - 1.2f, cx + 5f, ty - 1.2f, 1.1f, 0xFFFFFFFF.toInt())
    }

    private fun drawStone5(
        canvas: Canvas,
        x0: Float, y0: Float, x1: Float, y1: Float, x2: Float, y2: Float,
        x3: Float, y3: Float, x4: Float, y4: Float,
        rx0: Float, ry0: Float, rx1: Float, ry1: Float,
        fillCol: Int, edgeCol: Int, ridgeCol: Int,
    ) {
        tempPath.reset()
        tempPath.moveTo(x0, y0)
        tempPath.lineTo(x1, y1)
        tempPath.lineTo(x2, y2)
        tempPath.lineTo(x3, y3)
        tempPath.lineTo(x4, y4)
        tempPath.close()
        fillPaint.color = fillCol
        canvas.drawPath(tempPath, fillPaint)

        drawCrispLine(canvas, x2, y2, rx0, ry0, 1.15f, ridgeCol)
        drawCrispLine(canvas, rx0, ry0, rx1, ry1, 1.15f, ridgeCol)
        drawCrispLine(canvas, x0, y0, x1, y1, 1.3f, edgeCol)
        drawCrispLine(canvas, x1, y1, x2, y2, 1.3f, edgeCol)
        drawCrispLine(canvas, x2, y2, x3, y3, 1.3f, edgeCol)
        drawCrispLine(canvas, x3, y3, x4, y4, 1.3f, edgeCol)
    }

    private fun drawShells(canvas: Canvas, engine: AquariumEngine) {
        for (s in engine.shells) {
            if (!s.active || s.life <= 0.05f) continue
            val baseRgb = AquariumCatalog.shellColors[s.colorIndex % AquariumCatalog.shellColors.size]
            val rimCol = AquariumCatalog.withAlpha(baseRgb, s.life * 0.95f)
            val ribCol = AquariumCatalog.withAlpha(baseRgb, s.life * 0.62f)
            val ct = cos(s.tilt)
            val st = sin(s.tilt)
            val r = s.size

            fun rx(lx: Float, ly: Float) = s.x + (lx * ct - ly * st)
            fun ry(lx: Float, ly: Float) = s.y + (lx * st + ly * ct)

            when (s.kind) {
                ShellKind.SCALLOP -> {
                    val hx = rx(0f, r * 0.45f)
                    val hy = ry(0f, r * 0.45f)
                    val p0x = rx(-r * 0.95f, -r * 0.20f)
                    val p0y = ry(-r * 0.95f, -r * 0.20f)
                    val p1x = rx(-r * 0.45f, -r * 0.72f)
                    val p1y = ry(-r * 0.45f, -r * 0.72f)
                    val p2x = rx(0f, -r * 0.85f)
                    val p2y = ry(0f, -r * 0.85f)
                    val p3x = rx(r * 0.45f, -r * 0.72f)
                    val p3y = ry(r * 0.45f, -r * 0.72f)
                    val p4x = rx(r * 0.95f, -r * 0.20f)
                    val p4y = ry(r * 0.95f, -r * 0.20f)
                    drawCrispLine(canvas, hx, hy, p1x, p1y, 1.0f, ribCol)
                    drawCrispLine(canvas, hx, hy, p2x, p2y, 1.0f, ribCol)
                    drawCrispLine(canvas, hx, hy, p3x, p3y, 1.0f, ribCol)
                    drawCrispLine(canvas, hx, hy, p0x, p0y, 1.25f, rimCol)
                    drawCrispLine(canvas, p0x, p0y, p1x, p1y, 1.25f, rimCol)
                    drawCrispLine(canvas, p1x, p1y, p2x, p2y, 1.25f, rimCol)
                    drawCrispLine(canvas, p2x, p2y, p3x, p3y, 1.25f, rimCol)
                    drawCrispLine(canvas, p3x, p3y, p4x, p4y, 1.25f, rimCol)
                    drawCrispLine(canvas, p4x, p4y, hx, hy, 1.25f, rimCol)
                }
                ShellKind.SPIRAL -> {
                    val a0x = rx(-r * 0.9f, r * 0.35f)
                    val a0y = ry(-r * 0.9f, r * 0.35f)
                    val a1x = rx(-r * 0.3f, -r * 0.65f)
                    val a1y = ry(-r * 0.3f, -r * 0.65f)
                    val a2x = rx(r * 0.65f, -r * 0.45f)
                    val a2y = ry(r * 0.65f, -r * 0.45f)
                    val a3x = rx(r * 0.85f, r * 0.35f)
                    val a3y = ry(r * 0.85f, r * 0.35f)
                    val a4x = rx(0f, r * 0.35f)
                    val a4y = ry(0f, r * 0.35f)
                    val a5x = rx(r * 0.18f, -r * 0.12f)
                    val a5y = ry(r * 0.18f, -r * 0.12f)
                    drawCrispLine(canvas, a0x, a0y, a1x, a1y, 1.25f, rimCol)
                    drawCrispLine(canvas, a1x, a1y, a2x, a2y, 1.25f, rimCol)
                    drawCrispLine(canvas, a2x, a2y, a3x, a3y, 1.25f, rimCol)
                    drawCrispLine(canvas, a3x, a3y, a4x, a4y, 1.25f, rimCol)
                    drawCrispLine(canvas, a4x, a4y, a5x, a5y, 1.0f, ribCol)
                    drawCrispLine(canvas, a0x, a0y, a3x, a3y, 1.0f, ribCol)
                }
                ShellKind.CLAM -> {
                    val c0x = rx(-r * 0.95f, r * 0.25f)
                    val c0y = ry(-r * 0.95f, r * 0.25f)
                    val c1x = rx(-r * 0.45f, -r * 0.60f)
                    val c1y = ry(-r * 0.45f, -r * 0.60f)
                    val c2x = rx(r * 0.45f, -r * 0.60f)
                    val c2y = ry(r * 0.45f, -r * 0.60f)
                    val c3x = rx(r * 0.95f, r * 0.25f)
                    val c3y = ry(r * 0.95f, r * 0.25f)
                    drawCrispLine(canvas, c0x, c0y, c1x, c1y, 1.25f, rimCol)
                    drawCrispLine(canvas, c1x, c1y, c2x, c2y, 1.25f, rimCol)
                    drawCrispLine(canvas, c2x, c2y, c3x, c3y, 1.25f, rimCol)
                    drawCrispLine(canvas, c0x, c0y, c3x, c3y, 1.0f, ribCol)
                }
            }
        }
    }

    private fun drawVisitors(canvas: Canvas, engine: AquariumEngine) {
        for (v in engine.visitors) {
            if (!v.active) continue
            when (v.kind) {
                VisitorKind.MINNOW -> {
                    drawStandardBoneFish(
                        canvas, v.x, v.y, v.facing, 0f, v.phase,
                        21f, 8.5f, 2, AquariumCatalog.STROKE_FINE_U,
                        FishBreedStyle.SLEEK_TETRA,
                        AquariumCatalog.COLOR_VISITOR_MINNOW,
                        AquariumCatalog.COLOR_VISITOR_MINNOW,
                        0xFFE6FFF8.toInt(), 0f
                    )
                }
                VisitorKind.MOON_JELLY -> {
                    val col = AquariumCatalog.COLOR_VISITOR_JELLY
                    val pulse = sin(v.phase) * 3f
                    val bw = 12f + pulse
                    drawCrispLine(canvas, v.x - bw, v.y, v.x - bw * 0.5f, v.y - 10f, 2.4f, col)
                    drawCrispLine(canvas, v.x - bw * 0.5f, v.y - 10f, v.x + bw * 0.5f, v.y - 10f, 2.4f, col)
                    drawCrispLine(canvas, v.x + bw * 0.5f, v.y - 10f, v.x + bw, v.y, 2.4f, col)
                    var tx = -6f
                    while (tx <= 6f) {
                        val s1 = sin(v.phase + tx * 0.4f) * 3.5f
                        val s2 = sin(v.phase - 1.2f + tx * 0.4f) * 5.0f
                        drawCrispLine(canvas, v.x + tx, v.y + 2f, v.x + tx - v.facing * 2f + s1, v.y + 12f, 1.6f, col)
                        drawCrispLine(canvas, v.x + tx - v.facing * 2f + s1, v.y + 12f, v.x + tx - v.facing * 5f + s2, v.y + 22f, 1.4f, col)
                        tx += 6f
                    }
                }
                VisitorKind.MANTA_RAY -> {
                    val col = AquariumCatalog.COLOR_VISITOR_MANTA
                    val dir = v.facing.toFloat()
                    val flap = sin(v.phase) * 7f
                    val tailSway = sin(v.phase - 1.5f) * 4f
                    drawCrispLine(canvas, v.x + dir * 22f, v.y, v.x + dir * 4f, v.y - 14f + flap, 2.4f, col)
                    drawCrispLine(canvas, v.x + dir * 4f, v.y - 14f + flap, v.x - dir * 12f, v.y - 2f, 2.4f, col)
                    drawCrispLine(canvas, v.x + dir * 22f, v.y, v.x + dir * 4f, v.y + 14f - flap * 0.5f, 2.4f, col)
                    drawCrispLine(canvas, v.x + dir * 4f, v.y + 14f - flap * 0.5f, v.x - dir * 12f, v.y + 2f, 2.4f, col)
                    drawCrispLine(canvas, v.x - dir * 12f, v.y, v.x - dir * 26f, v.y + tailSway * 0.5f, 1.7f, col)
                    drawCrispLine(canvas, v.x - dir * 26f, v.y + tailSway * 0.5f, v.x - dir * 38f, v.y + tailSway, 1.4f, col)
                }
            }
        }
    }

    private fun drawCrawler(canvas: Canvas, engine: AquariumEngine) {
        val cr = engine.crawler
        if (!cr.active) return
        val cx = cr.x
        val cy = cr.y
        if (cr.kind == CrawlerKind.CRAB) {
            val col = AquariumCatalog.COLOR_CRAWLER_CRAB
            val stepA = sin(cr.phase) * 2.5f
            val stepB = -stepA
            val pinch = sin(cr.phase * 0.7f) * 2.0f
            drawCrispLine(canvas, cx - 9f, cy - 2f, cx - 5f, cy - 7f, 2.3f, col)
            drawCrispLine(canvas, cx - 5f, cy - 7f, cx + 5f, cy - 7f, 2.3f, col)
            drawCrispLine(canvas, cx + 5f, cy - 7f, cx + 9f, cy - 2f, 2.3f, col)
            drawCrispLine(canvas, cx - 8f, cy - 4f, cx - 14f, cy - 10f + pinch, 1.6f, col)
            drawCrispLine(canvas, cx - 14f, cy - 10f + pinch, cx - 11f, cy - 13f + pinch, 1.6f, col)
            drawCrispLine(canvas, cx + 8f, cy - 4f, cx + 14f, cy - 10f - pinch, 1.6f, col)
            drawCrispLine(canvas, cx + 14f, cy - 10f - pinch, cx + 11f, cy - 13f - pinch, 1.6f, col)
            drawCrispLine(canvas, cx - 7f, cy - 1f, cx - 13f, cy + 4f + stepA, 1.5f, col)
            drawCrispLine(canvas, cx - 4f, cy - 1f, cx - 8f, cy + 5f + stepB, 1.5f, col)
            drawCrispLine(canvas, cx + 4f, cy - 1f, cx + 8f, cy + 5f + stepA, 1.5f, col)
            drawCrispLine(canvas, cx + 7f, cy - 1f, cx + 13f, cy + 4f + stepB, 1.5f, col)
            fillPaint.color = 0xFFFFFFFF.toInt()
            canvas.drawCircle(cx - 3f, cy - 9f, 1.2f, fillPaint)
            canvas.drawCircle(cx + 3f, cy - 9f, 1.2f, fillPaint)
        } else {
            val col = AquariumCatalog.COLOR_CRAWLER_SHRIMP
            val d = cr.dir.toFloat()
            val leg = sin(cr.phase) * 2.0f
            val ant = sin(cr.phase * 0.6f) * 3.0f
            drawCrispLine(canvas, cx + d * 10f, cy - 4f, cx + d * 2f, cy - 8f, 2.3f, col)
            drawCrispLine(canvas, cx + d * 2f, cy - 8f, cx - d * 7f, cy - 4f, 2.3f, col)
            drawCrispLine(canvas, cx - d * 7f, cy - 4f, cx - d * 13f, cy - 1f, 1.6f, col)
            drawCrispLine(canvas, cx + d * 10f, cy - 5f, cx + d * 3f, cy - 13f + ant, 1.3f, col)
            drawCrispLine(canvas, cx + d * 3f, cy - 13f + ant, cx - d * 6f, cy - 14f + ant, 1.2f, col)
            drawCrispLine(canvas, cx + d * 4f, cy - 3f, cx + d * 6f, cy + 4f + leg, 1.4f, col)
            drawCrispLine(canvas, cx, cy - 3f, cx + d * 1f, cy + 4f - leg, 1.4f, col)
            drawCrispLine(canvas, cx - d * 4f, cy - 2f, cx - d * 4f, cy + 4f + leg, 1.4f, col)
            fillPaint.color = 0xFFFFFFFF.toInt()
            canvas.drawCircle(cx + d * 9f, cy - 5f, 1.2f, fillPaint)
        }
    }

    private fun drawRipples(canvas: Canvas, engine: AquariumEngine, theme: TankThemeDef) {
        strokePaint.strokeWidth = 1.2f
        for (r in engine.ripples) {
            if (!r.active) continue
            val fade = (1f - r.age / r.duration).coerceIn(0f, 1f)
            val baseCol = if (r.isFeedSplash) AquariumCatalog.COLOR_PELLET_CORE else theme.surfaceLineColor
            strokePaint.color = AquariumCatalog.withAlpha(baseCol, fade * 0.92f)
            val ry = max(2.2f, r.radius * 0.35f)
            tempRect.set(r.x - r.radius, r.y - ry, r.x + r.radius, r.y + ry)
            canvas.drawOval(tempRect, strokePaint)
        }
    }

    private fun drawBubbles(canvas: Canvas, engine: AquariumEngine, theme: TankThemeDef) {
        strokePaint.color = theme.bubbleRimColor
        strokePaint.strokeWidth = 1.15f
        for (b in engine.bubbles) {
            if (!b.active) continue
            fillPaint.color = AquariumCatalog.COLOR_BG_BOTTOM
            canvas.drawCircle(b.x, b.y, b.radius, fillPaint)
            canvas.drawCircle(b.x, b.y, b.radius, strokePaint)
            fillPaint.color = 0xFFFFFFFF.toInt()
            canvas.drawCircle(b.x - b.radius * 0.35f, b.y - b.radius * 0.35f, 0.7f, fillPaint)
        }
    }

    private fun drawPellets(canvas: Canvas, engine: AquariumEngine) {
        for (p in engine.pellets) {
            if (!p.active) continue
            val alpha = if (p.onFloor) max(0.18f, 1f - p.floorAge / AquariumEngine.PELLET_FLOOR_TTL_SEC) else 1f
            fillPaint.color = AquariumCatalog.withAlpha(AquariumCatalog.COLOR_PELLET_CORE, alpha)
            canvas.drawCircle(p.x, p.y, p.radius, fillPaint)
            if (p.radius >= 2.6f) {
                fillPaint.color = AquariumCatalog.COLOR_BG_BOTTOM
                canvas.drawCircle(p.x, p.y, p.radius - 1.5f, fillPaint)
            }
        }
    }

    private fun drawFishes(canvas: Canvas, engine: AquariumEngine) {
        for (f in engine.fishes) {
            if (!f.active) continue
            val def = AquariumCatalog.getSpecies(f.species)
            if (f.species == SpeciesId.MOON_JELLY) {
                val pulse = sin(engine.elapsedSec * 3f + f.swimPhase) * 2.5f
                val col = def.coreColor
                drawCrispLine(canvas, f.x - 13f - pulse, f.y, f.x, f.y - 13f, 2.8f, col)
                drawCrispLine(canvas, f.x, f.y - 13f, f.x + 13f + pulse, f.y, 2.8f, col)
                var tx = -7f
                while (tx <= 7f) {
                    val sway = sin(f.swimPhase + tx * 0.5f) * 4.5f
                    drawCrispLine(canvas, f.x + tx, f.y + 2f, f.x + tx + sway, f.y + 18f, 1.8f, col)
                    tx += 7f
                }
                continue
            }
            drawStandardBoneFish(
                canvas, f.x, f.y, f.facing, f.pitch, f.swimPhase,
                def.bodyLengthU, def.bodyHeightU, def.ribCount, def.strokeRadiusU,
                def.breedStyle, def.coreColor, def.secondaryColor, def.accentColor, f.glowBoost
            )
        }
    }

    private fun drawBabyFish(canvas: Canvas, engine: AquariumEngine) {
        val baby = engine.baby
        if (!baby.active) return
        val parentDef = AquariumCatalog.getSpecies(engine.fishes[0].species)
        val bodyLen = 58f * baby.scale
        val bodyH = (if (parentDef.breedStyle == FishBreedStyle.AMAZON_DISCUS) 28f else 22f) * baby.scale
        val pal = AquariumCatalog.babyPalettes[baby.colorIndex % AquariumCatalog.babyPalettes.size]
        val ribs = if (baby.scale < 0.50f) 2 else 3
        val strokeR = max(AquariumCatalog.STROKE_FINE_U, min(AquariumCatalog.STROKE_MEDIUM_U, baby.scale * AquariumCatalog.STROKE_HERO_U))
        drawStandardBoneFish(
            canvas, baby.x, baby.y, baby.facing, baby.pitch, baby.swimPhase,
            bodyLen, bodyH, ribs, strokeR, parentDef.breedStyle,
            pal.coreColor, pal.accentColor, pal.accentColor, baby.glowBoost
        )
    }

    // UI — Unified Bold Kinetic-Bone Fish (`> o ((( >`) with all 6 authentic breed silhouettes
    private fun drawStandardBoneFish(
        canvas: Canvas,
        worldX: Float, worldY: Float, facing: Int, pitch: Float, swimPhase: Float,
        bodyLengthU: Float, bodyHeightU: Float, ribCount: Int, strokeR: Float,
        breed: FishBreedStyle, coreArgb: Int, secondaryArgb: Int, accentArgb: Int,
        glowBoost: Float,
    ) {
        val dir = facing.toFloat()
        val cp = cos(pitch)
        val sp = sin(pitch)
        val coreCol = if (glowBoost > 0.05f) AquariumCatalog.blendColor(coreArgb, 0xFFFFFFFF.toInt(), glowBoost * 0.62f) else coreArgb
        val secCol = if (glowBoost > 0.05f) AquariumCatalog.blendColor(secondaryArgb, 0xFFFFFFFF.toInt(), glowBoost * 0.50f) else secondaryArgb
        val strokeW = strokeR * 2.0f
        val fineW = AquariumCatalog.STROKE_FINE_U * 1.85f

        fun toX(lx: Float, ly: Float) = worldX + dir * (lx * cp - ly * sp)
        fun toY(lx: Float, ly: Float) = worldY + (lx * sp + ly * cp)

        fun boneStroke(x0: Float, y0: Float, x1: Float, y1: Float, width: Float, color: Int) {
            val ax = toX(x0, y0)
            val ay = toY(x0, y0)
            val bx = toX(x1, y1)
            val by = toY(x1, y1)
            if (crispGlowEnabled) {
                glowPaint.color = AquariumCatalog.withAlpha(color, 0.24f)
                glowPaint.strokeWidth = width * 2.5f
                canvas.drawLine(ax, ay, bx, by, glowPaint)
            }
            strokePaint.color = color
            strokePaint.strokeWidth = width
            canvas.drawLine(ax, ay, bx, by, strokePaint)
        }

        val halfLen = bodyLengthU * 0.5f
        val halfH = bodyHeightU * 0.5f
        val scale = bodyLengthU / 58f
        fun spineWave(u: Float) = sin(swimPhase - u * 3.1f) * (1.0f + u * 4.8f) * scale

        // 1) Crisp open nose chevron `>` at front
        val noseY = spineWave(0f)
        val noseX = halfLen
        val browX = halfLen * if (breed == FishBreedStyle.AMAZON_DISCUS) 0.54f else 0.60f
        val browH = halfH * if (breed == FishBreedStyle.REEF_CLOWN) 0.58f else 0.50f
        boneStroke(noseX, noseY, browX, noseY - browH, strokeW, coreCol)
        boneStroke(noseX, noseY, browX, noseY + browH, strokeW, coreCol)

        // Breed front features: Koi twin whisker barbels OR Abyssal glowing angler lure
        if (breed == FishBreedStyle.ROYAL_KOI) {
            val wWave = sin(swimPhase + 0.8f) * 2.0f * scale
            boneStroke(noseX, noseY + 1.5f * scale, noseX + 6.5f * scale, noseY + 5.0f * scale + wWave, fineW, secCol)
            boneStroke(noseX, noseY - 1.5f * scale, noseX + 5.5f * scale, noseY - 4.5f * scale - wWave, fineW, secCol)
        } else if (breed == FishBreedStyle.DEEP_ANGLER) {
            val lureBob = sin(swimPhase * 0.85f) * 2.5f * scale
            val stemMidX = noseX + 3.0f * scale
            val stemMidY = noseY - halfH * 0.92f
            val lureX = noseX + 11.5f * scale
            val lureY = noseY - halfH * 0.35f + lureBob
            boneStroke(browX, noseY - browH, stemMidX, stemMidY, fineW, secCol)
            boneStroke(stemMidX, stemMidY, lureX, lureY, fineW, secCol)
            fillPaint.color = accentArgb
            canvas.drawCircle(toX(lureX, lureY), toY(lureX, lureY), 2.8f * scale, fillPaint)
        }

        // 2) Generously spaced floating curved rib-bones `(((`
        val ribFrontX = halfLen * 0.12f
        val ribBackX = -halfLen * 0.44f
        for (r in 0 until ribCount) {
            val tRib = if (ribCount > 1) r.toFloat() / (ribCount - 1) else 0.5f
            val rx = ribFrontX + (ribBackX - ribFrontX) * tRib
            val u = 0.28f + tRib * 0.42f
            val wy = spineWave(u)
            val heightScale = when (breed) {
                FishBreedStyle.AMAZON_DISCUS -> 1.06f - abs(tRib - 0.42f) * 0.65f
                FishBreedStyle.REEF_CLOWN -> 1.02f - tRib * 0.24f
                else -> 0.96f - tRib * 0.34f
            }
            val rh = halfH * heightScale
            val curveDx = (if (breed == FishBreedStyle.AMAZON_DISCUS) 5.2f else 3.8f) * scale * heightScale
            val tiltDx = sin(swimPhase - u * 3.1f + 1.2f) * 1.2f * scale
            val ribCol = if (
                (breed == FishBreedStyle.ROYAL_KOI && r == 1) ||
                (breed == FishBreedStyle.REEF_CLOWN && r == 1) ||
                (breed == FishBreedStyle.AMAZON_DISCUS && (r and 1) == 1)
            ) secCol else coreCol
            boneStroke(rx - curveDx + tiltDx, wy - rh, rx, wy, strokeW, ribCol)
            boneStroke(rx, wy, rx - curveDx - tiltDx, wy + rh, strokeW, ribCol)
        }

        // 3) Sweeping breed-tailored tail geometry
        val collarX = -halfLen * 0.68f
        val collarY = spineWave(0.76f)
        val forkTipY = spineWave(1.0f)
        if (breed == FishBreedStyle.VEIL_BETTA) {
            val veilX = -halfLen * 1.28f
            val veilH = halfH * 1.15f
            val silkWave = sin(swimPhase - 3.6f) * 3.2f * scale
            boneStroke(collarX, collarY, veilX, forkTipY - veilH + silkWave, strokeW * 0.88f, coreCol)
            boneStroke(collarX, collarY, veilX - 3.0f * scale, forkTipY + silkWave * 0.6f, fineW, secCol)
            boneStroke(collarX, collarY, veilX, forkTipY + veilH - silkWave, strokeW * 0.88f, coreCol)
            boneStroke(halfLen * 0.05f, spineWave(0.32f) - halfH * 1.05f, -halfLen * 0.62f, collarY - halfH * 1.15f, fineW, secCol)
        } else {
            val forkTipX = -halfLen * if (breed == FishBreedStyle.ROYAL_KOI) 1.16f else 1.08f
            val forkH = halfH * if (breed == FishBreedStyle.AMAZON_DISCUS) 0.72f else 0.88f
            val tailCol = if (breed == FishBreedStyle.REEF_CLOWN) secCol else coreCol
            boneStroke(collarX, collarY, forkTipX, forkTipY - forkH, strokeW, tailCol)
            boneStroke(collarX, collarY, forkTipX, forkTipY + forkH, strokeW, tailCol)
        }

        // 4) Razor-crisp hollow ring eye `o`
        val ex = toX(halfLen * 0.36f, spineWave(0.16f))
        val ey = toY(halfLen * 0.36f, spineWave(0.16f))
        val eyeRad = when {
            bodyHeightU >= 19f -> 3.9f
            bodyHeightU >= 12f -> 2.9f
            else -> 2.0f
        }
        fillPaint.color = accentArgb
        canvas.drawCircle(ex, ey, eyeRad, fillPaint)
        if (eyeRad >= 2.6f) {
            fillPaint.color = AquariumCatalog.COLOR_BG_BOTTOM
            canvas.drawCircle(ex, ey, eyeRad - 1.8f, fillPaint)
        }
    }

    // UI — Minimal anti-bleed fade-away left-edge brightness bar & sun icon
    private fun drawBrightnessBar(canvas: Canvas, engine: AquariumEngine) {
        val alpha = engine.brightnessHudAlpha()
        if (alpha <= 0.01f) return

        val cx = 16f
        val top = max(engine.waterSurfaceY + 34f, engine.worldH * 0.22f)
        val bot = min(engine.worldH - 58f, engine.worldH * 0.76f)
        val barH = (bot - top).coerceAtLeast(80f)

        val trackCol = AquariumCatalog.withAlpha(AquariumCatalog.COLOR_HUD_TRACK, alpha)
        val borderCol = AquariumCatalog.withAlpha(AquariumCatalog.COLOR_HUD_BORDER, alpha)
        val fillCol = AquariumCatalog.withAlpha(AquariumCatalog.COLOR_HUD_FILL, alpha)
        val capCol = AquariumCatalog.withAlpha(0xFFE8FFFF.toInt(), alpha)

        // Sun glyph above bar
        val sunY = top - 13f
        strokePaint.color = fillCol
        strokePaint.strokeWidth = 1.25f
        canvas.drawCircle(cx, sunY, 3.2f, strokePaint)
        drawCrispLine(canvas, cx, sunY - 6.5f, cx, sunY - 5f, 1.15f, borderCol)
        drawCrispLine(canvas, cx, sunY + 5f, cx, sunY + 6.5f, 1.15f, borderCol)
        drawCrispLine(canvas, cx - 6.5f, sunY, cx - 5f, sunY, 1.15f, borderCol)
        drawCrispLine(canvas, cx + 5f, sunY, cx + 6.5f, sunY, 1.15f, borderCol)

        tempRect.set(cx - 4.5f, top, cx + 4.5f, top + barH)
        fillPaint.color = trackCol
        canvas.drawRoundRect(tempRect, 4.5f, 4.5f, fillPaint)
        strokePaint.color = borderCol
        strokePaint.strokeWidth = 1.0f
        canvas.drawRoundRect(tempRect, 4.5f, 4.5f, strokePaint)

        val innerH = barH - 4f
        val fillH = innerH * engine.brightnessNorm
        if (fillH > 1f) {
            val fillY = top + barH - 2f - fillH
            tempRect.set(cx - 2.3f, fillY, cx + 2.3f, top + barH - 2f)
            fillPaint.color = fillCol
            canvas.drawRoundRect(tempRect, 2.3f, 2.3f, fillPaint)
            drawCrispLine(canvas, cx - 1.5f, fillY, cx + 1.5f, fillY, 1.15f, capCol)
        }
    }

    // UI — Minimal anti-bleed fade-away top-center aquarium biome banner + 6 page dots
    private fun drawTankBanner(canvas: Canvas, engine: AquariumEngine, theme: TankThemeDef) {
        val alpha = engine.tankBannerAlpha()
        if (alpha <= 0.01f) return

        val cx = engine.worldW * 0.5f
        val top = engine.waterSurfaceY + 10f
        val pillW = 196f
        val pillH = 32f

        tempRect.set(cx - pillW * 0.5f, top, cx + pillW * 0.5f, top + pillH)
        fillPaint.color = AquariumCatalog.withAlpha(AquariumCatalog.COLOR_HUD_TRACK, alpha * 0.92f)
        canvas.drawRoundRect(tempRect, 9f, 9f, fillPaint)
        strokePaint.color = AquariumCatalog.withAlpha(theme.surfaceLineColor, alpha * 0.72f)
        strokePaint.strokeWidth = 1.05f
        canvas.drawRoundRect(tempRect, 9f, 9f, strokePaint)

        textPaint.color = AquariumCatalog.withAlpha(0xFFEAF8FF.toInt(), alpha)
        textPaint.textSize = 9.2f
        canvas.drawText(theme.displayName.uppercase(), cx, top + 14.5f, textPaint)

        val activeIdx = engine.activeTank.id
        val dotSpacing = 11f
        val startX = cx - (AquariumCatalog.tankList.size - 1) * dotSpacing * 0.5f
        val dotY = top + 24.5f
        for (i in AquariumCatalog.tankList.indices) {
            val dx = startX + i * dotSpacing
            if (i == activeIdx) {
                fillPaint.color = AquariumCatalog.withAlpha(theme.surfaceLineColor, alpha)
                canvas.drawCircle(dx, dotY, 2.1f, fillPaint)
            } else {
                fillPaint.color = AquariumCatalog.withAlpha(AquariumCatalog.COLOR_HUD_BORDER, alpha * 0.75f)
                canvas.drawCircle(dx, dotY, 1.15f, fillPaint)
            }
        }
    }

    private fun drawCrispLine(
        canvas: Canvas,
        x0: Float, y0: Float, x1: Float, y1: Float,
        width: Float, color: Int,
    ) {
        strokePaint.color = color
        strokePaint.strokeWidth = width
        canvas.drawLine(x0, y0, x1, y1, strokePaint)
    }
}
