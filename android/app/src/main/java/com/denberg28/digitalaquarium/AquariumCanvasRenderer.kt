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
import kotlin.math.floor
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sin

// UI — Simplified, ultra-fast single-pass 60-120 FPS high-DPI OLED vector renderer (zero per-frame allocations)
class AquariumCanvasRenderer {

    private companion object {
        const val TWO_PI = 6.2831855f
        const val RAD_TO_LUT = 256f / TWO_PI
    }

    private val sinLut = FloatArray(256) { i -> sin(i * (TWO_PI / 256f)) }

    private val bgPaint = Paint(Paint.DITHER_FLAG).apply { style = Paint.Style.FILL }
    private val fillPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply { style = Paint.Style.FILL }
    private val strokePaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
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
    private val pebblesPath = Path()
    private val surfacePath = Path()
    private val tempPath = Path()
    private val tempRect = RectF()
    private val seaweedBaseY = FloatArray(AquariumEngine.MAX_SEAWEED)

    var wallpaperPowerSave: Boolean = false

    private var cachedW: Int = -1
    private var cachedH: Int = -1
    private var cachedBiome: TankBiomeId? = null
    private var cachedUnitScale: Float = 1f
    private var cachedWallpaperMode: Boolean = false
    private var cachedSurfaceY: Float = -1f

    private fun fastSin(rad: Float): Float {
        val idx = floor(rad * RAD_TO_LUT).toInt() and 255
        return sinLut[idx]
    }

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
        ensureStaticCache(viewW, viewH, unitScale, engine, worldW, worldH, surfaceY)

        canvas.drawRect(0f, 0f, viewW.toFloat(), viewH.toFloat(), bgPaint)

        canvas.save()
        canvas.scale(unitScale, unitScale)

        val theme = AquariumCatalog.getTank(engine.activeTank)
        drawWaterSurface(canvas, engine, theme)
        drawFloatingBottle(canvas, engine, theme)
        drawBackgroundHardscape(canvas, engine, theme)
        drawSeabed(canvas, theme)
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
        drawFireflies(canvas, engine)
        drawTankBanner(canvas, engine, theme)

        canvas.restore()
    }

    private fun ensureStaticCache(
        viewW: Int,
        viewH: Int,
        unitScale: Float,
        engine: AquariumEngine,
        worldW: Float,
        worldH: Float,
        surfaceY: Float,
    ) {
        val biome = engine.activeTank
        if (cachedW == viewW && cachedH == viewH && cachedBiome == biome &&
            cachedWallpaperMode == wallpaperPowerSave && abs(cachedUnitScale - unitScale) < 0.001f &&
            abs(cachedSurfaceY - surfaceY) < 0.5f
        ) {
            return
        }
        cachedW = viewW
        cachedH = viewH
        cachedBiome = biome
        cachedUnitScale = unitScale
        cachedWallpaperMode = wallpaperPowerSave
        cachedSurfaceY = surfaceY

        val theme = AquariumCatalog.getTank(biome)
        // In Live Wallpaper mode, drop quickly to pure #000000 so >95% of OLED pixels stay powered off
        val gradEnd = if (wallpaperPowerSave) viewH * 0.24f else viewH * 0.45f
        bgPaint.shader = LinearGradient(
            0f, 0f, 0f, gradEnd,
            theme.bgTopColor, AquariumCatalog.COLOR_BG_BOTTOM,
            Shader.TileMode.CLAMP
        )

        seabedFillPath.reset()
        seabedEdgePath.reset()
        val steps = 48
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

        pebblesPath.reset()
        val pebbleFracs = floatArrayOf(0.46f, 0.57f, 0.68f)
        for (pf in pebbleFracs) {
            val px = pf * worldW
            val py = AquariumCatalog.floorSurfaceY(px, worldW, worldH, biome) + 8f
            tempRect.set(px - 11f, py - 3f, px + 11f, py + 3f)
            pebblesPath.addOval(tempRect, Path.Direction.CW)
        }

        for (i in 0 until AquariumEngine.MAX_SEAWEED) {
            seaweedBaseY[i] = AquariumCatalog.floorSurfaceY(engine.seaweeds[i].baseX, worldW, worldH, biome) + 2f
        }
    }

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
            val y = sy + fastSin(clampedX * 0.022f + t * 1.15f) * 1.45f + fastSin(clampedX * 0.048f - t * 0.82f) * 0.55f
            if (first) {
                surfacePath.moveTo(clampedX, y)
                first = false
            } else {
                surfacePath.lineTo(clampedX, y)
            }
            x += step
        }

        canvas.save()
        canvas.translate(0f, 1.4f)
        strokePaint.color = theme.surfaceGlowColor
        strokePaint.strokeWidth = 1.6f
        canvas.drawPath(surfacePath, strokePaint)
        canvas.restore()

        strokePaint.color = theme.surfaceLineColor
        strokePaint.strokeWidth = 1.35f
        canvas.drawPath(surfacePath, strokePaint)

        strokePaint.color = AquariumCatalog.blendColor(theme.surfaceLineColor, 0xFFFFFFFF.toInt(), 0.58f)
        strokePaint.strokeWidth = 1.25f
        var gx = 16f
        while (gx < w - 16f) {
            val s = fastSin(gx * 0.022f + t * 1.15f)
            if (s > 0.78f) {
                val gy = sy + s * 1.45f + fastSin(gx * 0.048f - t * 0.82f) * 0.55f
                canvas.drawLine(gx - 4f, gy, gx + 4f, gy, strokePaint)
            }
            gx += 16f
        }
    }

    // UI — Floating luminous glass bottle carrying a rolled parchment letter along the live water surface
    private fun drawFloatingBottle(canvas: Canvas, engine: AquariumEngine, theme: TankThemeDef) {
        val b = engine.bottle
        if (!b.active) return

        val pulse = 0.5f + 0.5f * fastSin(b.glowPhase)
        val glassCol = AquariumCatalog.blendColor(0xFF9EEAF8.toInt(), 0xFFFFFFFF.toInt(), 0.25f + pulse * 0.20f)
        val scrollCol = AquariumCatalog.blendColor(0xFFE8C884.toInt(), 0xFFFFF3D4.toInt(), 0.35f + pulse * 0.35f)
        val corkCol = 0xFFC8925A.toInt()
        val deg = b.tiltRad * (180f / Math.PI.toFloat())

        canvas.save()
        canvas.translate(b.x, b.y)
        canvas.rotate(deg)
        if (b.dir < 0) canvas.scale(-1f, 1f)

        // Subtle warm parchment scroll glowing inside the bottle body
        fillPaint.color = AquariumCatalog.withAlpha(scrollCol, 0.28f + pulse * 0.14f)
        tempRect.set(-10.5f, -4.6f, 4.5f, 4.6f)
        canvas.drawRoundRect(tempRect, 3.2f, 3.2f, fillPaint)

        strokePaint.color = scrollCol
        strokePaint.strokeWidth = 1.65f
        canvas.drawLine(-8.5f, -1.6f, 2.5f, -1.6f, strokePaint)
        canvas.drawLine(-7.5f, 1.4f, 1.5f, 1.4f, strokePaint)

        // Translucent glass bottle silhouette (rounded body + tapered neck)
        tempPath.reset()
        tempPath.moveTo(-11.5f, -4.8f)
        tempPath.lineTo(3.5f, -4.8f)
        tempPath.lineTo(7.2f, -2.5f)
        tempPath.lineTo(12.2f, -2.5f)
        tempPath.lineTo(12.2f, 2.5f)
        tempPath.lineTo(7.2f, 2.5f)
        tempPath.lineTo(3.5f, 4.8f)
        tempPath.lineTo(-11.5f, 4.8f)
        tempPath.quadTo(-14.2f, 0f, -11.5f, -4.8f)
        tempPath.close()

        strokePaint.color = glassCol
        strokePaint.strokeWidth = 1.55f
        canvas.drawPath(tempPath, strokePaint)

        // Warm cork stopper protruding from neck
        fillPaint.color = corkCol
        tempRect.set(11.8f, -2.1f, 15.2f, 2.1f)
        canvas.drawRoundRect(tempRect, 0.8f, 0.8f, fillPaint)

        // Crisp specular highlight along top glass edge
        strokePaint.color = 0xCCFFFFFF.toInt()
        strokePaint.strokeWidth = 0.9f
        canvas.drawLine(-9.5f, -3.2f, 2.0f, -3.2f, strokePaint)

        canvas.restore()

        // Delicate water meniscus glint right beneath the floating bottle
        strokePaint.color = AquariumCatalog.withAlpha(theme.surfaceLineColor, 0.65f)
        strokePaint.strokeWidth = 1.15f
        canvas.drawLine(b.x - 13f, b.y + 3.2f, b.x + 12f, b.y + 3.2f, strokePaint)
    }

    // UI — Exact v0.2.0-rc.2 vivid background hardscape across all 6 biomes
    private fun drawBackgroundHardscape(canvas: Canvas, engine: AquariumEngine, theme: TankThemeDef) {
        val w = engine.worldW
        val h = engine.worldH
        val sy = engine.waterSurfaceY

        when (engine.activeTank) {
            TankBiomeId.IWAGUMI_NATURE -> {
                val woodCol = 0xFF4A3525.toInt()
                val hiCol = 0xFF73543A.toInt()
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
                val padFill = 0xFF062418.toInt()
                val padEdge = 0xFF2BE87A.toInt()
                val lotusCol = theme.accentAColor
                val lotusHi = 0xFFFFD6E6.toInt()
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
                val stalkCol = 0xFF0D5E38.toInt()
                val nodeCol = theme.accentAColor
                val leafCol = theme.floraCoreColor
                val fracs = floatArrayOf(0.085f, 0.165f, 0.835f, 0.915f)
                val tops = floatArrayOf(sy + 32f, sy + 56f, sy + 48f, sy + 28f)
                val nodeGap = if (h > 440f) 58f else 44f
                for (i in fracs.indices) {
                    val sx = w * fracs[i]
                    val topY = tops[i]
                    val botY = engine.floorY(sx)
                    drawCrispLine(canvas, sx, topY, sx, botY, 3.6f, stalkCol)
                    var ny = topY + 30f
                    var stepIdx = 0
                    while (ny < botY - 16f) {
                        drawCrispLine(canvas, sx - 3.5f, ny, sx + 3.5f, ny, 1.55f, nodeCol)
                        val dir = if ((i + stepIdx) % 2 == 0) 1f else -1f
                        drawCrispLine(canvas, sx, ny, sx + dir * 15f, ny - 8.5f, 1.3f, leafCol)
                        drawCrispLine(canvas, sx, ny, sx + dir * 11f, ny - 13.5f, 1.1f, nodeCol)
                        ny += nodeGap
                        stepIdx++
                    }
                }
            }
            TankBiomeId.ABYSSAL_TRENCH -> {
                val fillCol = 0xFF060512.toInt()
                val edgeCol = 0xFF2F2966.toInt()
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
            TankBiomeId.MIDNIGHT_PIER -> {
                // Sunken wooden harbor pier pilings, cross-bracing, swaying hanging lantern & crescent moon
                val pilFill = 0xFF0B101E.toInt()
                val pilEdge = theme.accentAColor
                val pilHi = 0xFF7898C6.toInt()
                val lanternCol = theme.accentBColor
                val deckY = sy - 7f
                val pierRight = min(w * 0.34f, 152f)
                val p1 = pierRight * 0.20f
                val p2 = pierRight * 0.52f
                val p3 = pierRight * 0.84f
                for (px in floatArrayOf(p1, p2, p3)) {
                    val botY = engine.floorY(px) + 2f
                    tempRect.set(px - 4.2f, deckY, px + 4.2f, botY)
                    fillPaint.color = pilFill
                    canvas.drawRect(tempRect, fillPaint)
                    drawCrispLine(canvas, px - 4.2f, deckY, px - 4.2f, botY, 1.3f, pilHi)
                    drawCrispLine(canvas, px + 4.2f, deckY, px + 4.2f, botY, 1.1f, pilEdge)
                }
                tempRect.set(0f, deckY - 3.5f, pierRight + 10f, deckY + 1.5f)
                fillPaint.color = pilEdge
                canvas.drawRect(tempRect, fillPaint)
                drawCrispLine(canvas, 0f, deckY - 3.5f, pierRight + 10f, deckY - 3.5f, 1.35f, pilHi)
                drawCrispLine(canvas, p1, sy + 24f, p2, sy + 62f, 1.4f, pilEdge)
                drawCrispLine(canvas, p2, sy + 62f, p3, sy + 24f, 1.4f, pilEdge)

                // Gently swaying hanging pier lantern + warm shimmer reflection
                val sway = fastSin(engine.elapsedSec * 1.1f) * 1.6f
                val lx = pierRight + 6f + sway
                val ly = sy - 9f
                drawCrispLine(canvas, p3, deckY - 3.5f, p3, deckY - 14f, 1.4f, pilHi)
                drawCrispLine(canvas, p3, deckY - 14f, pierRight + 6f, deckY - 14f, 1.4f, pilHi)
                drawCrispLine(canvas, pierRight + 6f, deckY - 14f, lx, ly - 4f, 1.0f, pilHi)
                fillPaint.color = AquariumCatalog.withAlpha(lanternCol, 0.22f)
                canvas.drawCircle(lx, ly, 16f, fillPaint)
                fillPaint.color = AquariumCatalog.withAlpha(lanternCol, 0.42f)
                canvas.drawCircle(lx, ly, 8.5f, fillPaint)
                tempRect.set(lx - 3.6f, ly - 4.2f, lx + 3.6f, ly + 4.2f)
                fillPaint.color = lanternCol
                canvas.drawRoundRect(tempRect, 1.8f, 1.8f, fillPaint)
                for (rIdx in 0..4) {
                    val rw = 8.5f - rIdx * 1.3f
                    val ry = sy + 5.5f + rIdx * 5.2f
                    drawCrispLine(canvas, lx - rw, ry, lx + rw, ry, 1.15f, AquariumCatalog.withAlpha(lanternCol, 0.48f - rIdx * 0.08f))
                }
                drawCrescentMoon(canvas, w * 0.84f, max(9f, sy * 0.48f), 7.5f, 0xFFECE6D4.toInt(), theme.bgTopColor)
            }
            TankBiomeId.TORII_SHRINE -> {
                // Iconic floating crimson Torii shrine gate standing in mirror water + drifting paper lantern
                val gateFill = 0xFF4A1B20.toInt()
                val gateHi = theme.accentAColor
                val lanCol = theme.accentBColor
                val cx = w * 0.50f
                val span = min(w * 0.28f, 96f)
                val topY = max(4f, sy - 26f)
                for (tx in floatArrayOf(cx - span * 0.45f, cx + span * 0.45f)) {
                    tempRect.set(tx - 3.6f, topY + 2f, tx + 3.6f, sy + 1f)
                    fillPaint.color = gateFill
                    canvas.drawRect(tempRect, fillPaint)
                    strokePaint.color = gateHi
                    strokePaint.strokeWidth = 1.1f
                    canvas.drawRect(tempRect, strokePaint)
                    // Submerged mirror-water pillar shadow
                    tempRect.set(tx - 3.0f, sy + 2f, tx + 3.0f, sy + 36f)
                    fillPaint.color = 0x552A1115.toInt()
                    canvas.drawRect(tempRect, fillPaint)
                }
                tempRect.set(cx - span * 0.68f, topY, cx + span * 0.68f, topY + 4.2f)
                fillPaint.color = gateFill
                canvas.drawRect(tempRect, fillPaint)
                strokePaint.color = gateHi
                canvas.drawRect(tempRect, strokePaint)
                tempRect.set(cx - span * 0.56f, topY + 9.5f, cx + span * 0.56f, topY + 12.6f)
                fillPaint.color = gateHi
                canvas.drawRect(tempRect, fillPaint)

                // Warm floating paper lantern bobbing gently beneath Torii beams
                val lx = cx + fastSin(engine.elapsedSec * 0.45f) * (span * 0.16f)
                val ly = engine.surfaceWaveY(lx) - 3.8f
                fillPaint.color = AquariumCatalog.withAlpha(lanCol, 0.24f)
                canvas.drawCircle(lx, ly, 16f, fillPaint)
                fillPaint.color = AquariumCatalog.withAlpha(lanCol, 0.48f)
                canvas.drawCircle(lx, ly, 8f, fillPaint)
                tempRect.set(lx - 4.4f, ly - 4.8f, lx + 4.4f, ly + 3.8f)
                fillPaint.color = lanCol
                canvas.drawRoundRect(tempRect, 2.0f, 2.0f, fillPaint)
                for (rIdx in 0..4) {
                    val rw = 9.5f - rIdx * 1.4f
                    val ry = sy + 6f + rIdx * 5.2f
                    drawCrispLine(canvas, lx - rw, ry, lx + rw, ry, 1.2f, AquariumCatalog.withAlpha(lanCol, 0.46f - rIdx * 0.08f))
                }
                drawCrescentMoon(canvas, w * 0.84f, max(9f, sy * 0.48f), 7.5f, 0xFFF6E6C6.toInt(), theme.bgTopColor)
            }
            TankBiomeId.SUNKEN_RUINS -> {
                // Submerged ancient fluted temple columns & broken lintel architrave
                val colFill = 0xFF0A1B18.toInt()
                val colEdge = theme.accentAColor
                val colHi = theme.accentBColor
                val cols = arrayOf(
                    floatArrayOf(0.14f, 0.44f, 1f),
                    floatArrayOf(0.25f, 0.30f, 0f),
                    floatArrayOf(0.75f, 0.32f, 0f),
                    floatArrayOf(0.86f, 0.46f, 1f),
                )
                var firstTopY = 0f
                for ((idx, c) in cols.withIndex()) {
                    val cx = c[0] * w
                    val botY = engine.floorY(cx) + 2f
                    val topY = botY - (h - sy) * c[1]
                    if (idx == 0) firstTopY = topY
                    tempRect.set(cx - 8f, topY, cx + 8f, botY)
                    fillPaint.color = colFill
                    canvas.drawRect(tempRect, fillPaint)
                    strokePaint.color = colEdge
                    strokePaint.strokeWidth = 1.2f
                    canvas.drawRect(tempRect, strokePaint)
                    drawCrispLine(canvas, cx - 3f, topY + 4f, cx - 3f, botY - 4f, 0.9f, colHi)
                    drawCrispLine(canvas, cx + 3f, topY + 4f, cx + 3f, botY - 4f, 0.9f, colHi)
                    if (c[2] > 0.5f) {
                        tempRect.set(cx - 12f, topY - 5f, cx + 12f, topY + 1f)
                        fillPaint.color = colEdge
                        canvas.drawRect(tempRect, fillPaint)
                        drawCrispLine(canvas, cx - 12f, topY - 5f, cx + 12f, topY - 5f, 1.3f, colHi)
                    }
                }
                drawCrispLine(canvas, w * 0.11f, firstTopY - 6f, w * 0.28f, firstTopY - 6f, 2.0f, colHi)
                drawCrescentMoon(canvas, w * 0.82f, max(9f, sy * 0.48f), 7.2f, 0xFFE6F5EC.toInt(), theme.bgTopColor)
            }
            TankBiomeId.COASTAL_CLIFFS -> {
                // Terraced basalt coastal stone cliffs on left + lonely lighthouse beacon on right + constellation sky
                val cliffFill = 0xFF0B1222.toInt()
                val cliffEdge = theme.accentAColor
                val cliffHi = 0xFF7EA4D6.toInt()
                val lightCol = theme.accentBColor

                val cW = min(w * 0.22f, 92f)
                tempPath.reset()
                tempPath.moveTo(0f, sy + 1f)
                tempPath.lineTo(0f, max(2f, sy - 20f))
                tempPath.lineTo(cW * 0.56f, max(2f, sy - 20f))
                tempPath.lineTo(cW * 0.64f, max(6f, sy - 11f))
                tempPath.lineTo(cW * 0.94f, max(6f, sy - 11f))
                tempPath.lineTo(cW, sy + 1f)
                tempPath.lineTo(cW * 0.52f, h * 0.72f)
                tempPath.lineTo(0f, h * 0.82f)
                tempPath.close()
                fillPaint.color = cliffFill
                canvas.drawPath(tempPath, fillPaint)
                drawCrispLine(canvas, 0f, max(2f, sy - 20f), cW * 0.56f, max(2f, sy - 20f), 1.4f, cliffHi)
                drawCrispLine(canvas, cW * 0.64f, max(6f, sy - 11f), cW * 0.94f, max(6f, sy - 11f), 1.4f, cliffHi)
                drawCrispLine(canvas, cW, sy + 1f, cW * 0.52f, h * 0.72f, 1.2f, cliffEdge)

                // Lonely lighthouse silhouette on right cliff with slow breathing amber beam
                val lhX = w * 0.88f
                val pulse = 0.45f + 0.55f * (0.5f + 0.5f * fastSin(engine.elapsedSec * 0.85f))
                tempPath.reset()
                tempPath.moveTo(w * 0.78f, sy + 1f)
                tempPath.lineTo(lhX - 10f, sy - 8f)
                tempPath.lineTo(w, sy - 6f)
                tempPath.lineTo(w, sy + 1f)
                tempPath.close()
                fillPaint.color = cliffEdge
                canvas.drawPath(tempPath, fillPaint)
                val lhTop = max(3f, sy - 24f)
                tempRect.set(lhX - 3.2f, lhTop + 4f, lhX + 3.2f, sy - 7f)
                fillPaint.color = cliffHi
                canvas.drawRect(tempRect, fillPaint)
                tempRect.set(lhX - 2.6f, lhTop, lhX + 2.6f, lhTop + 4.5f)
                fillPaint.color = lightCol
                canvas.drawRect(tempRect, fillPaint)
                fillPaint.color = AquariumCatalog.withAlpha(lightCol, 0.25f * pulse)
                canvas.drawCircle(lhX, lhTop + 2f, 14f, fillPaint)
                tempPath.reset()
                tempPath.moveTo(lhX - 2f, lhTop + 1f)
                tempPath.lineTo(w * 0.24f, max(0f, lhTop - 10f))
                tempPath.lineTo(w * 0.24f, lhTop + 14f)
                tempPath.lineTo(lhX - 2f, lhTop + 4f)
                tempPath.close()
                fillPaint.color = AquariumCatalog.withAlpha(lightCol, 0.11f * pulse)
                canvas.drawPath(tempPath, fillPaint)

                // Subtle constellation stars connected by whisper lines across the midnight sky
                val sx = floatArrayOf(w * 0.30f, w * 0.39f, w * 0.48f, w * 0.58f, w * 0.67f)
                val syPts = floatArrayOf(sy * 0.42f, sy * 0.24f, sy * 0.50f, sy * 0.28f, sy * 0.46f)
                strokePaint.color = AquariumCatalog.withAlpha(cliffHi, 0.35f)
                strokePaint.strokeWidth = 0.75f
                for (i in 0 until sx.lastIndex) {
                    canvas.drawLine(sx[i], syPts[i], sx[i + 1], syPts[i + 1], strokePaint)
                }
                fillPaint.color = lightCol
                for (i in sx.indices) {
                    canvas.drawCircle(sx[i], syPts[i], 1.15f, fillPaint)
                }
            }
        }
    }

    private fun drawCrescentMoon(
        canvas: Canvas,
        cx: Float, cy: Float, r: Float,
        moonCol: Int, skyBg: Int,
    ) {
        fillPaint.color = AquariumCatalog.withAlpha(moonCol, 0.14f)
        canvas.drawCircle(cx, cy, r * 2.1f, fillPaint)
        fillPaint.color = moonCol
        canvas.drawCircle(cx, cy, r, fillPaint)
        fillPaint.color = skyBg
        canvas.drawCircle(cx + r * 0.40f, cy - r * 0.15f, r * 0.86f, fillPaint)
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

    private fun drawSeabed(canvas: Canvas, theme: TankThemeDef) {
        fillPaint.color = theme.substrateColor
        canvas.drawPath(seabedFillPath, fillPaint)
        strokePaint.color = theme.pebbleColor
        strokePaint.strokeWidth = 1.2f
        canvas.drawPath(seabedEdgePath, strokePaint)
        canvas.drawPath(pebblesPath, strokePaint)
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

        for (i in 0 until AquariumEngine.MAX_SEAWEED) {
            val sw = engine.seaweeds[i]
            val baseY = seaweedBaseY[i]
            tempPath.reset()
            tempPath.moveTo(sw.baseX, baseY)
            val segs = sw.segments
            for (s in 1..segs) {
                val frac = s.toFloat() / segs
                val sway = fastSin(t * sw.swaySpeed + sw.phaseOffset + frac * 2.4f) * sw.swayAmp * frac +
                    tideLean * frac * frac
                tempPath.lineTo(sw.baseX + sway, baseY - sw.height * frac)
            }
            canvas.drawPath(tempPath, strokePaint)
        }
    }

    private fun drawForegroundHardscape(canvas: Canvas, engine: AquariumEngine, theme: TankThemeDef) {
        val w = engine.worldW
        when (engine.activeTank) {
            TankBiomeId.IWAGUMI_NATURE -> {
                val fillCol = 0xFF050E16.toInt()
                val edgeCol = 0xFF1B465E.toInt()
                val ridgeCol = 0xFF2E6E8E.toInt()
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

                val grassCol = 0xFF14B864.toInt()
                val tuftFracs = floatArrayOf(0.16f, 0.26f, 0.39f, 0.72f, 0.85f)
                for (tf in tuftFracs) {
                    val bx = tf * w
                    val by = engine.floorY(bx) + 1f
                    drawCrispLine(canvas, bx - 1f, by, bx - 7f, by - 11f, 1.15f, grassCol)
                    drawCrispLine(canvas, bx, by, bx - 3f, by - 15f, 1.15f, grassCol)
                    drawCrispLine(canvas, bx, by, bx + 2f, by - 14f, 1.15f, grassCol)
                    drawCrispLine(canvas, bx + 1f, by, bx + 7f, by - 10f, 1.15f, grassCol)
                }

                val cx = w * 0.05f
                val fy = engine.floorY(cx)
                val glassCol = 0xFF2D7596.toInt()
                val discCol = 0xFF9EEBFF.toInt()
                drawCrispLine(canvas, cx - 8f, fy - 24f, cx - 8f, fy - 3f, 1.1f, glassCol)
                drawCrispLine(canvas, cx - 8f, fy - 3f, cx, fy - 3f, 1.1f, glassCol)
                drawCrispLine(canvas, cx, fy - 3f, cx, fy - 8f, 1.1f, glassCol)
                drawCrispLine(canvas, cx - 5f, fy - 14f, cx - 5f, fy - 8f, 1.1f, glassCol)
                drawCrispLine(canvas, cx + 5f, fy - 14f, cx + 5f, fy - 8f, 1.1f, glassCol)
                drawCrispLine(canvas, cx - 5f, fy - 8f, cx + 5f, fy - 8f, 1.1f, glassCol)
                drawCrispLine(canvas, cx - 4f, fy - 12f, cx + 4f, fy - 12f, 1.4f, discCol)
            }
            TankBiomeId.ZEN_KOI_POND -> {
                val rockFill = 0xFF061214.toInt()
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
                val fillCol = 0xFF07101C.toInt()
                val edgeCol = 0xFF285A82.toInt()
                val ridgeCol = 0xFF3B82B8.toInt()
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

                val tipCol = 0xFF5CFFC4.toInt()
                val stemCol = theme.accentAColor
                val anemFracs = floatArrayOf(0.22f, 0.31f, 0.72f, 0.80f)
                for (af in anemFracs) {
                    val bx = af * w
                    val by = engine.floorY(bx) - 2f
                    val sway = fastSin(engine.elapsedSec * 2.2f + bx * 0.1f) * 3.2f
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
            TankBiomeId.MIDNIGHT_PIER,
            TankBiomeId.TORII_SHRINE,
            TankBiomeId.SUNKEN_RUINS,
            TankBiomeId.COASTAL_CLIFFS -> {
                // Subtle low harbor stones / mossy plinth accents framing the seabed foreground
                val edgeCol = theme.pebbleColor
                val hiCol = theme.floraCoreColor
                val stones = floatArrayOf(0.18f, 0.82f)
                for (sf in stones) {
                    val sx = sf * w
                    val sy = engine.floorY(sx) + 2f
                    tempRect.set(sx - 20f, sy - 7f, sx + 20f, sy + 7f)
                    fillPaint.color = theme.substrateColor
                    canvas.drawOval(tempRect, fillPaint)
                    strokePaint.color = edgeCol
                    strokePaint.strokeWidth = 1.2f
                    canvas.drawOval(tempRect, strokePaint)
                    drawCrispLine(canvas, sx - 9f, sy - 6f, sx + 7f, sy - 6f, 1.15f, AquariumCatalog.withAlpha(hiCol, 0.72f))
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

    // UI — Occasional living mid-water guests (Minnows, Moon Jellyfish, Seahorse, Manta Ray, Sea Turtle)
    private fun drawVisitors(canvas: Canvas, engine: AquariumEngine) {
        for (v in engine.visitors) {
            if (!v.active) continue
            when (v.kind) {
                VisitorKind.MINNOW -> {
                    drawStandardBoneFish(
                        canvas, v.x, v.y, v.facing.toFloat(), 0f, v.phase, 0f,
                        21f, 8.5f, 2, AquariumCatalog.STROKE_FINE_U,
                        FishBreedStyle.SLEEK_TETRA,
                        AquariumCatalog.COLOR_VISITOR_MINNOW,
                        AquariumCatalog.COLOR_VISITOR_MINNOW,
                        0xFFE6FFF8.toInt(), 0f
                    )
                }
                VisitorKind.MOON_JELLY -> {
                    val col = AquariumCatalog.COLOR_VISITOR_JELLY
                    val pulse = fastSin(v.phase) * 3.2f
                    val bw = 13f + pulse
                    val bh = 11f - pulse * 0.4f
                    tempRect.set(v.x - bw, v.y - bh, v.x + bw, v.y + bh * 0.4f)
                    strokePaint.color = col
                    strokePaint.strokeWidth = 2.4f
                    canvas.drawArc(tempRect, 180f, 180f, false, strokePaint)
                    drawCrispLine(canvas, v.x - bw, v.y - 2f, v.x + bw, v.y - 2f, 1.3f, 0xFFF3E6FF.toInt())
                    var tx = -7f
                    while (tx <= 7f) {
                        val s1 = fastSin(v.phase + tx * 0.45f) * 3.8f
                        val s2 = fastSin(v.phase - 1.3f + tx * 0.45f) * 5.2f
                        drawCrispLine(canvas, v.x + tx, v.y + 1f, v.x + tx - v.facing * 2f + s1, v.y + 12f, 1.55f, col)
                        drawCrispLine(canvas, v.x + tx - v.facing * 2f + s1, v.y + 12f, v.x + tx - v.facing * 5f + s2, v.y + 24f, 1.25f, col)
                        tx += 7f
                    }
                }
                VisitorKind.SEAHORSE -> {
                    val col = AquariumCatalog.COLOR_VISITOR_SEAHORSE
                    val acc = 0xFFFFF5DB.toInt()
                    val d = v.facing.toFloat()
                    val cx = v.x
                    val cy = v.y
                    val finFlutter = fastSin(v.phase * 3.2f) * 3.2f
                    val curlSway = fastSin(v.phase * 0.8f) * 1.6f
                    // Crown, head & slender tubular snout
                    drawCrispLine(canvas, cx - d * 2f, cy - 14f, cx + d * 4f, cy - 11f, 2.2f, col)
                    drawCrispLine(canvas, cx + d * 4f, cy - 11f, cx + d * 11f, cy - 10f, 1.9f, col)
                    // Graceful upright S-curved belly & back spine
                    drawCrispLine(canvas, cx - d * 2f, cy - 14f, cx - d * 4f, cy - 5f, 2.3f, col)
                    drawCrispLine(canvas, cx - d * 4f, cy - 5f, cx + d * 3f, cy + 2f, 2.5f, col)
                    drawCrispLine(canvas, cx + d * 3f, cy + 2f, cx - d * 2f, cy + 10f, 2.1f, col)
                    // Curled prehensile tail spiral
                    drawCrispLine(canvas, cx - d * 2f, cy + 10f, cx + d * 2f + curlSway, cy + 16f, 1.8f, col)
                    drawCrispLine(canvas, cx + d * 2f + curlSway, cy + 16f, cx + d * 5f + curlSway, cy + 13f, 1.6f, col)
                    drawCrispLine(canvas, cx + d * 5f + curlSway, cy + 13f, cx + d * 3f + curlSway, cy + 10f, 1.4f, col)
                    // Delicate fluttering dorsal fin ray on back
                    drawCrispLine(canvas, cx - d * 4f, cy - 3f, cx - d * 9f, cy - 5f + finFlutter, 1.5f, acc)
                    drawCrispLine(canvas, cx - d * 3f, cy + 1f, cx - d * 8f, cy + 2f + finFlutter, 1.5f, acc)
                    // Crisp hollow ring eye
                    fillPaint.color = acc
                    canvas.drawCircle(cx + d * 2.2f, cy - 11f, 2.3f, fillPaint)
                    fillPaint.color = AquariumCatalog.COLOR_BG_BOTTOM
                    canvas.drawCircle(cx + d * 2.2f, cy - 11f, 1.0f, fillPaint)
                }
                VisitorKind.MANTA_RAY -> {
                    val col = AquariumCatalog.COLOR_VISITOR_MANTA
                    val dir = v.facing.toFloat()
                    val flap = fastSin(v.phase) * 7f
                    val tailSway = fastSin(v.phase - 1.5f) * 4f
                    drawCrispLine(canvas, v.x + dir * 22f, v.y, v.x + dir * 4f, v.y - 14f + flap, 2.4f, col)
                    drawCrispLine(canvas, v.x + dir * 4f, v.y - 14f + flap, v.x - dir * 12f, v.y - 2f, 2.4f, col)
                    drawCrispLine(canvas, v.x + dir * 22f, v.y, v.x + dir * 4f, v.y + 14f - flap * 0.5f, 2.4f, col)
                    drawCrispLine(canvas, v.x + dir * 4f, v.y + 14f - flap * 0.5f, v.x - dir * 12f, v.y + 2f, 2.4f, col)
                    drawCrispLine(canvas, v.x - dir * 12f, v.y, v.x - dir * 26f, v.y + tailSway * 0.5f, 1.7f, col)
                    drawCrispLine(canvas, v.x - dir * 26f, v.y + tailSway * 0.5f, v.x - dir * 38f, v.y + tailSway, 1.4f, col)
                }
                VisitorKind.TURTLE -> {
                    val col = AquariumCatalog.COLOR_VISITOR_TURTLE
                    val acc = 0xFFD9FFF0.toInt()
                    val d = v.facing.toFloat()
                    val cx = v.x
                    val cy = v.y
                    val stroke = fastSin(v.phase) * 7.5f
                    // Clean geometric hexagonal shell outline + inner rib
                    drawCrispLine(canvas, cx - d * 12f, cy, cx - d * 6f, cy - 8f, 2.4f, col)
                    drawCrispLine(canvas, cx - d * 6f, cy - 8f, cx + d * 7f, cy - 7f, 2.4f, col)
                    drawCrispLine(canvas, cx + d * 7f, cy - 7f, cx + d * 12f, cy, 2.4f, col)
                    drawCrispLine(canvas, cx - d * 12f, cy, cx + d * 12f, cy, 2.2f, col)
                    drawCrispLine(canvas, cx - d * 5f, cy - 4f, cx + d * 5f, cy - 4f, 1.3f, acc)
                    // Head extending forward + eye
                    drawCrispLine(canvas, cx + d * 12f, cy - 1f, cx + d * 19f, cy - 3f, 2.3f, col)
                    fillPaint.color = acc
                    canvas.drawCircle(cx + d * 17f, cy - 3.5f, 1.6f, fillPaint)
                    // Sweeping front flippers + trailing rear flipper
                    drawCrispLine(canvas, cx + d * 6f, cy + 1f, cx + d * 2f, cy + 11f + stroke, 2.2f, col)
                    drawCrispLine(canvas, cx + d * 6f, cy - 1f, cx + d * 9f, cy - 10f - stroke * 0.5f, 1.8f, col)
                    drawCrispLine(canvas, cx - d * 11f, cy + 1f, cx - d * 17f, cy + 4f - stroke * 0.3f, 1.8f, col)
                }
            }
        }
    }

    // UI — Occasional bottom & glass cleaners (Janitor Fish / Pleco, Mini Crab, Golden Shrimp)
    private fun drawCrawler(canvas: Canvas, engine: AquariumEngine) {
        val cr = engine.crawler
        if (!cr.active) return
        val cx = cr.x
        val cy = cr.y

        when (cr.kind) {
            CrawlerKind.JANITOR_FISH -> {
                val col = AquariumCatalog.COLOR_CRAWLER_JANITOR
                val finCol = AquariumCatalog.COLOR_CRAWLER_JANITOR_FIN
                val acc = 0xFFE6FFF9.toInt()
                val tailWag = fastSin(cr.phase) * 3.0f

                canvas.save()
                canvas.translate(cx, cy)
                val xform = computeJanitorTransform(cr.wallMode, cr.wallSide, cr.dir, cr.floorPitch)
                if (xform.rotateDeg != 0f) canvas.rotate(xform.rotateDeg)
                if (xform.scaleX != 1f || xform.scaleY != 1f) canvas.scale(xform.scaleX, xform.scaleY)

                // Flat suction belly along substrate/glass + arched armored dorsal ridge
                drawCrispLine(canvas, -14f, 2f, 16f, 2f, 2.4f, col)
                drawCrispLine(canvas, 16f, 2f, 9f, -6f, 2.6f, col)
                drawCrispLine(canvas, 9f, -6f, -4f, -7f, 2.5f, col)
                drawCrispLine(canvas, -4f, -7f, -15f, -1f, 2.2f, col)
                // Characteristic tall Pleco sail dorsal fin
                drawCrispLine(canvas, 4f, -6.5f, -3f, -15f, 2.0f, finCol)
                drawCrispLine(canvas, -3f, -15f, -8f, -6f, 1.8f, finCol)
                // Armored rib ticks
                drawCrispLine(canvas, 4f, -5f, 2f, 1f, 1.5f, finCol)
                drawCrispLine(canvas, -2f, -5f, -4f, 1f, 1.5f, finCol)
                // Sweeping forked tail wagging gently
                drawCrispLine(canvas, -14f, 0f, -23f, -6f + tailWag, 2.1f, col)
                drawCrispLine(canvas, -14f, 1f, -23f, 5f + tailWag, 2.1f, col)
                // Tiny sucker-mouth whiskers
                drawCrispLine(canvas, 16f, 2f, 20f, 4f, 1.3f, acc)
                fillPaint.color = acc
                canvas.drawCircle(11f, -2.5f, 2.1f, fillPaint)
                fillPaint.color = AquariumCatalog.COLOR_BG_BOTTOM
                canvas.drawCircle(11f, -2.5f, 0.9f, fillPaint)
                canvas.restore()
            }
            CrawlerKind.CRAB -> {
                val col = AquariumCatalog.COLOR_CRAWLER_CRAB
                val stepA = fastSin(cr.phase) * 2.5f
                val stepB = -stepA
                val pinch = fastSin(cr.phase * 0.7f) * 2.0f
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
            }
            CrawlerKind.SHRIMP -> {
                val col = AquariumCatalog.COLOR_CRAWLER_SHRIMP
                val d = cr.dir.toFloat()
                val leg = fastSin(cr.phase) * 2.0f
                val ant = fastSin(cr.phase * 0.6f) * 3.0f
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
                val pulse = fastSin(engine.elapsedSec * 3f + f.swimPhase) * 2.5f
                val col = def.coreColor
                drawCrispLine(canvas, f.x - 13f - pulse, f.y, f.x, f.y - 13f, 2.8f, col)
                drawCrispLine(canvas, f.x, f.y - 13f, f.x + 13f + pulse, f.y, 2.8f, col)
                var tx = -7f
                while (tx <= 7f) {
                    val sway = fastSin(f.swimPhase + tx * 0.5f) * 4.5f
                    drawCrispLine(canvas, f.x + tx, f.y + 2f, f.x + tx + sway, f.y + 18f, 1.8f, col)
                    tx += 7f
                }
                continue
            }
            drawStandardBoneFish(
                canvas, f.x, f.y, f.facingScale, f.pitch, f.swimPhase, f.turnBend,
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
        val bodyH = (if (parentDef.breedStyle == FishBreedStyle.AMAZON_DISCUS || parentDef.breedStyle == FishBreedStyle.ROYAL_ANGEL) 28f else 22f) * baby.scale
        val pal = AquariumCatalog.babyPalettes[baby.colorIndex % AquariumCatalog.babyPalettes.size]
        val ribs = if (baby.scale < 0.50f) 2 else 3
        val strokeR = max(AquariumCatalog.STROKE_FINE_U, min(AquariumCatalog.STROKE_MEDIUM_U, baby.scale * AquariumCatalog.STROKE_HERO_U))
        drawStandardBoneFish(
            canvas, baby.x, baby.y, baby.facingScale, baby.pitch, baby.swimPhase, baby.turnBend,
            bodyLen, bodyH, ribs, strokeR, parentDef.breedStyle,
            pal.coreColor, pal.accentColor, pal.accentColor, baby.glowBoost
        )
    }

    // UI — Random nocturnal bioluminescent fireflies drifting softly above and beneath the water
    private fun drawFireflies(canvas: Canvas, engine: AquariumEngine) {
        val haloScale = if (wallpaperPowerSave) 0.72f else 1.0f
        for (ff in engine.fireflies) {
            if (!ff.active) continue
            val env = when {
                ff.age < 1.4f -> ff.age / 1.4f
                ff.age > ff.lifetime - 1.8f -> max(0f, (ff.lifetime - ff.age) / 1.8f)
                else -> 1f
            }
            val s = 0.5f + 0.5f * fastSin(ff.blinkPhase)
            val glow = env * (0.28f + 0.72f * s * s)
            if (glow <= 0.03f) continue

            val baseRgb = if (ff.warmGold) AquariumCatalog.COLOR_FIREFLY_GOLD else AquariumCatalog.COLOR_FIREFLY_SILVER
            val r = ff.radius
            fillPaint.color = AquariumCatalog.withAlpha(baseRgb, glow * 0.14f * haloScale)
            canvas.drawCircle(ff.x, ff.y, r * 4.6f, fillPaint)
            fillPaint.color = AquariumCatalog.withAlpha(baseRgb, glow * 0.34f * haloScale)
            canvas.drawCircle(ff.x, ff.y, r * 2.3f, fillPaint)
            fillPaint.color = AquariumCatalog.withAlpha(baseRgb, glow * 0.88f)
            canvas.drawCircle(ff.x, ff.y, r * 1.05f, fillPaint)
            fillPaint.color = AquariumCatalog.withAlpha(0xFFFFFFFF.toInt(), glow * 0.92f)
            canvas.drawCircle(ff.x, ff.y, r * 0.48f, fillPaint)
        }
    }

    private fun drawStandardBoneFish(
        canvas: Canvas,
        worldX: Float, worldY: Float, facingScale: Float, pitch: Float, swimPhase: Float, turnBend: Float,
        bodyLengthU: Float, bodyHeightU: Float, ribCount: Int, strokeR: Float,
        breed: FishBreedStyle, coreArgb: Int, secondaryArgb: Int, accentArgb: Int,
        glowBoost: Float,
    ) {
        // Continuous horizontal perspective foreshortening (-1..+1) with subtle non-zero silhouette floor mid-turn
        val dir = if (abs(facingScale) < 0.14f) (if (facingScale >= 0f) 0.14f else -0.14f) else facingScale
        val cp = cos(pitch)
        val sp = sin(pitch)
        val coreCol = if (glowBoost > 0.05f) AquariumCatalog.blendColor(coreArgb, 0xFFFFFFFF.toInt(), glowBoost * 0.62f) else coreArgb
        val secCol = if (glowBoost > 0.05f) AquariumCatalog.blendColor(secondaryArgb, 0xFFFFFFFF.toInt(), glowBoost * 0.50f) else secondaryArgb
        val strokeW = strokeR * 2.0f
        val fineW = AquariumCatalog.STROKE_FINE_U * 1.85f

        fun toX(lx: Float, ly: Float) = worldX + dir * (lx * cp - ly * sp)
        fun toY(lx: Float, ly: Float) = worldY + (lx * sp + ly * cp)
        fun boneStroke(x0: Float, y0: Float, x1: Float, y1: Float, width: Float, color: Int) {
            strokePaint.color = color
            strokePaint.strokeWidth = width
            canvas.drawLine(toX(x0, y0), toY(x0, y0), toX(x1, y1), toY(x1, y1), strokePaint)
        }

        val halfLen = bodyLengthU * 0.5f
        val halfH = bodyHeightU * 0.5f
        val scale = bodyLengthU / 58f
        // Combine natural travelling tail undulation with smooth C-bend curvature while turning
        fun spineWave(u: Float): Float {
            val swim = fastSin(swimPhase - u * 3.1f) * (1.0f + u * 4.8f) * scale
            val cArc = (u * u) * turnBend * scale
            return swim + cArc
        }

        // Regal diamond silhouette: Royal Angelfish with sweeping dorsal & ventral crescent streamers
        if (breed == FishBreedStyle.ROYAL_ANGEL) {
            val sway = fastSin(swimPhase) * 3.4f * scale + turnBend * 0.35f * scale
            val sway2 = fastSin(swimPhase - 1.2f) * 5.2f * scale + turnBend * 0.65f * scale
            val nx = halfLen * 0.96f
            val tx = -halfLen * 0.86f
            val topY = -halfH * 0.95f
            val botY = halfH * 0.95f
            boneStroke(nx, 0f, halfLen * 0.08f, topY, strokeW, coreCol)
            boneStroke(halfLen * 0.08f, topY, tx, 0f, strokeW, coreCol)
            boneStroke(nx, 0f, halfLen * 0.08f, botY, strokeW, coreCol)
            boneStroke(halfLen * 0.08f, botY, tx, 0f, strokeW, coreCol)
            // Vertical zebra-gold body stripes
            boneStroke(halfLen * 0.26f, -halfH * 0.68f, halfLen * 0.26f, halfH * 0.68f, fineW, secCol)
            boneStroke(-halfLen * 0.14f, -halfH * 0.72f, -halfLen * 0.14f, halfH * 0.72f, fineW, accentArgb)
            boneStroke(-halfLen * 0.48f, -halfH * 0.44f, -halfLen * 0.48f, halfH * 0.44f, fineW, secCol)
            // Sweeping crescent dorsal & ventral streamers
            boneStroke(halfLen * 0.08f, topY, -halfLen * 0.68f, -halfH * 1.75f + sway * 0.5f, strokeW * 0.82f, secCol)
            boneStroke(-halfLen * 0.68f, -halfH * 1.75f + sway * 0.5f, -halfLen * 1.22f, -halfH * 1.98f + sway2, fineW, accentArgb)
            boneStroke(halfLen * 0.08f, botY, -halfLen * 0.68f, halfH * 1.75f - sway * 0.5f, strokeW * 0.82f, secCol)
            boneStroke(-halfLen * 0.68f, halfH * 1.75f - sway * 0.5f, -halfLen * 1.22f, halfH * 1.98f - sway2, fineW, accentArgb)
            // Flowing veil tail
            boneStroke(tx, 0f, -halfLen * 1.42f, -halfH * 0.52f + sway, fineW, coreCol)
            boneStroke(tx, 0f, -halfLen * 1.32f, sway * 0.6f, fineW * 0.85f, accentArgb)
            boneStroke(tx, 0f, -halfLen * 1.42f, halfH * 0.52f + sway, fineW, coreCol)
            val ex = toX(halfLen * 0.52f, -halfH * 0.16f)
            val ey = toY(halfLen * 0.52f, -halfH * 0.16f)
            val er = if (bodyHeightU >= 20f) 3.4f else 2.2f
            fillPaint.color = accentArgb
            canvas.drawCircle(ex, ey, er, fillPaint)
            if (er >= 2.6f) {
                fillPaint.color = AquariumCatalog.COLOR_BG_BOTTOM
                canvas.drawCircle(ex, ey, er - 1.6f, fillPaint)
            }
            return
        }

        val noseY = spineWave(0f)
        val noseX = halfLen
        val browX = halfLen * if (breed == FishBreedStyle.AMAZON_DISCUS) 0.54f else 0.60f
        val browH = halfH * if (breed == FishBreedStyle.REEF_CLOWN) 0.58f else 0.50f
        boneStroke(noseX, noseY, browX, noseY - browH, strokeW, coreCol)
        boneStroke(noseX, noseY, browX, noseY + browH, strokeW, coreCol)

        if (breed == FishBreedStyle.ROYAL_KOI) {
            val wWave = fastSin(swimPhase + 0.8f) * 2.0f * scale
            boneStroke(noseX, noseY + 1.5f * scale, noseX + 6.5f * scale, noseY + 5.0f * scale + wWave, fineW, secCol)
            boneStroke(noseX, noseY - 1.5f * scale, noseX + 5.5f * scale, noseY - 4.5f * scale - wWave, fineW, secCol)
        } else if (breed == FishBreedStyle.DEEP_ANGLER) {
            val lureBob = fastSin(swimPhase * 0.85f) * 2.5f * scale
            val stemMidX = noseX + 3.0f * scale
            val stemMidY = noseY - halfH * 0.92f
            val lureX = noseX + 11.5f * scale
            val lureY = noseY - halfH * 0.35f + lureBob
            boneStroke(browX, noseY - browH, stemMidX, stemMidY, fineW, secCol)
            boneStroke(stemMidX, stemMidY, lureX, lureY, fineW, secCol)
            fillPaint.color = accentArgb
            canvas.drawCircle(toX(lureX, lureY), toY(lureX, lureY), 2.8f * scale, fillPaint)
        } else if (breed == FishBreedStyle.SWORDTAIL) {
            val bannerSway = fastSin(swimPhase - 1.1f) * 2.0f * scale
            boneStroke(halfLen * 0.16f, spineWave(0.28f) - halfH * 0.88f, -halfLen * 0.34f, spineWave(0.54f) - halfH * 1.75f + bannerSway, fineW, secCol)
            boneStroke(-halfLen * 0.34f, spineWave(0.54f) - halfH * 1.75f + bannerSway, -halfLen * 0.62f, spineWave(0.70f) - halfH * 0.72f, fineW * 0.9f, accentArgb)
        }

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
            val tiltDx = fastSin(swimPhase - u * 3.1f + 1.2f) * 1.2f * scale
            val ribCol = if (
                (breed == FishBreedStyle.ROYAL_KOI && r == 1) ||
                (breed == FishBreedStyle.REEF_CLOWN && r == 1) ||
                (breed == FishBreedStyle.SWORDTAIL && r == 1) ||
                (breed == FishBreedStyle.AMAZON_DISCUS && (r and 1) == 1)
            ) secCol else coreCol
            boneStroke(rx - curveDx + tiltDx, wy - rh, rx, wy, strokeW, ribCol)
            boneStroke(rx, wy, rx - curveDx - tiltDx, wy + rh, strokeW, ribCol)
        }

        val collarX = -halfLen * 0.68f
        val collarY = spineWave(0.76f)
        val forkTipY = spineWave(1.0f)
        if (breed == FishBreedStyle.VEIL_BETTA) {
            val veilX = -halfLen * 1.28f
            val veilH = halfH * 1.15f
            val silkWave = fastSin(swimPhase - 3.6f) * 3.2f * scale
            boneStroke(collarX, collarY, veilX, forkTipY - veilH + silkWave, strokeW * 0.88f, coreCol)
            boneStroke(collarX, collarY, veilX - 3.0f * scale, forkTipY + silkWave * 0.6f, fineW, secCol)
            boneStroke(collarX, collarY, veilX, forkTipY + veilH - silkWave, strokeW * 0.88f, coreCol)
            boneStroke(halfLen * 0.05f, spineWave(0.32f) - halfH * 1.05f, -halfLen * 0.62f, collarY - halfH * 1.15f, fineW, secCol)
        } else if (breed == FishBreedStyle.SWORDTAIL) {
            val swordWave = fastSin(swimPhase - 3.8f) * 4.5f * scale
            val forkX = -halfLen * 1.12f
            val forkH = halfH * 0.85f
            boneStroke(collarX, collarY, forkX, forkTipY - forkH, strokeW, coreCol)
            boneStroke(collarX, collarY, forkX, forkTipY + forkH * 0.85f, strokeW, secCol)
            boneStroke(forkX, forkTipY + forkH * 0.85f, -halfLen * 1.82f, forkTipY + forkH + swordWave, fineW, accentArgb)
        } else {
            val forkTipX = -halfLen * if (breed == FishBreedStyle.ROYAL_KOI) 1.16f else 1.08f
            val forkH = halfH * if (breed == FishBreedStyle.AMAZON_DISCUS) 0.72f else 0.88f
            val tailCol = if (breed == FishBreedStyle.REEF_CLOWN) secCol else coreCol
            boneStroke(collarX, collarY, forkTipX, forkTipY - forkH, strokeW, tailCol)
            boneStroke(collarX, collarY, forkTipX, forkTipY + forkH, strokeW, tailCol)
        }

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
        val dotSpacing = 9.5f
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
