package com.denberg28.pixelbone

import android.graphics.Canvas
import android.graphics.Color
import android.graphics.LinearGradient
import android.graphics.Paint
import android.graphics.Path
import android.graphics.RadialGradient
import android.graphics.RectF
import android.graphics.Shader
import android.graphics.Typeface
import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.atan2
import kotlin.math.cos
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sin
import kotlin.math.sqrt

// ---------------------------------------------------------------------------
// UI — Pure #000000 OLED High-DPI Vector Campfire & Anatomical Skeleton Hero
// Zero per-frame allocations in render().
// ---------------------------------------------------------------------------
class CampfireCanvasRenderer {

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

    private val pathA = Path()
    private val pathB = Path()
    private val rectF = RectF()

    private var cachedSkyW = -1
    private var cachedSkyH = -1
    private var cachedSkyBiome: CampBiomeId? = null
    private var skyShader: LinearGradient? = null

    private var cachedFireShaderX = -1f
    private var cachedFireShaderY = -1f
    private var cachedFireShaderR = -1f
    private var cachedFireColor = 0
    private var fireGlowShader: RadialGradient? = null

    // Preallocated constant geometry tables (zero per-frame allocations in render())
    private val firewoodStackX = floatArrayOf(-5.5f, 0f, 5.5f, -2.8f, 2.8f)
    private val firewoodStackY = floatArrayOf(0f, 0f, 0f, -4.4f, -4.4f)
    private val constAX = floatArrayOf(0.16f, 0.27f, 0.37f, 0.46f, 0.36f)
    private val constAY = floatArrayOf(0.20f, 0.23f, 0.21f, 0.26f, 0.30f)
    private val constBX = floatArrayOf(0.56f, 0.67f, 0.77f, 0.84f)
    private val constBY = floatArrayOf(0.29f, 0.32f, 0.28f, 0.34f)

    private var scale = 1f
    private var originX = 0f
    private var originY = 0f

    fun pxX(xU: Float): Float = originX + xU * scale
    fun pxY(yU: Float): Float = originY + yU * scale
    fun pxS(vU: Float): Float = vU * scale

    fun screenToWorldX(sx: Float): Float = (sx - originX) / scale.coerceAtLeast(0.01f)
    fun screenToWorldY(sy: Float): Float = (sy - originY) / scale.coerceAtLeast(0.01f)

    fun render(
        canvas: Canvas,
        widthPx: Int,
        heightPx: Int,
        engine: CampfireEngine,
        wallpaperMode: Boolean = false,
        wallpaperPowerSave: Boolean = false,
    ) {
        if (widthPx <= 0 || heightPx <= 0) return

        val baseScale = min(widthPx, heightPx) / 320f
        scale = baseScale
        val targetW = widthPx / scale
        val targetH = heightPx / scale
        if (abs(engine.worldW - targetW) > 1.5f || abs(engine.worldH - targetH) > 1.5f) {
            engine.setWorldSize(targetW, targetH)
        }
        originX = 0f
        originY = 0f

        val biome = CampfireCatalog.biome(engine.activeBiome)
        val style = CampfireCatalog.skeleton(engine.activeStyle)

        // 1. Pure #000000 OLED midnight sky, seamless crescent moon & stars
        drawSkyBackdrop(canvas, widthPx, heightPx, biome, wallpaperMode)
        drawStarsAndMoon(canvas, engine, biome)
        drawShootingStar(canvas, engine)

        // 2. Layered forest silhouettes & cleanly framed distant landmarks (never blocking Marrow!)
        drawForestSilhouette(canvas, engine, biome)

        // 3. Mossy ground, shy glowing forest eyes, and swaying grass tufts
        drawGroundAndGrass(canvas, engine, biome)
        drawForestEyes(canvas, engine)

        // 4. Warm breathing campfire light pool across ground, log, sword, and Marrow
        drawFireGroundGlow(canvas, engine, biome, wallpaperPowerSave)

        // 5. Fallen sitting log, leaning trail lantern staff, traveler's bedroll, and PIERCED SWORD!
        drawSittingLogAndGear(canvas, engine, style, biome)
        drawPiercedSword(canvas, engine, biome)

        // 6. Calm curling smoke wisps behind the flames
        drawSmokeWisps(canvas, engine, biome)

        // 7. MARROW — Armored Living Adventurer Skeleton (gloves, boots, smooth zero-snap transitions!)
        drawSkeletonHero(canvas, engine, style, biome)
        drawTossedLog(canvas, engine, biome)

        // 8. Calm hypnotic multi-ribbon bonfire + rising embers
        drawBonfire(canvas, engine, biome)
        drawEmbers(canvas, engine, biome)

        // 8b. Visiting silver woodland wolf companion (curling by fire, cat-stretching, sitting watch!)
        drawWolfCompanion(canvas, engine, biome)

        // 9. Living woodland guests (Owl & Ember Moth), harp sparks & falling leaves
        drawWoodlandGuests(canvas, engine, biome)
        drawHarpSparks(canvas, engine)
        drawFallingLeaves(canvas, engine, biome)

        // 10. Random nocturnal fireflies & interactive touch sparkles
        drawFireflies(canvas, engine, biome, wallpaperPowerSave)
        drawTouchSparks(canvas, engine, biome)

        // 11. Auto-fading camp banner pill (hidden in Live Wallpaper)
        if (!wallpaperMode && engine.bannerTimer > 0.02f) {
            drawBiomeBanner(canvas, widthPx, engine, biome)
        }
    }

    private fun drawSkyBackdrop(canvas: Canvas, w: Int, h: Int, biome: CampBiomeDef, wallpaperMode: Boolean) {
        canvas.drawColor(Color.BLACK)
        val topH = (h * 0.44f).toInt().coerceAtLeast(1)
        if (cachedSkyW != w || cachedSkyH != topH || cachedSkyBiome != biome.id) {
            val topCol = if (wallpaperMode) dimColor(biome.skyTop, 0.72f) else biome.skyTop
            skyShader = LinearGradient(0f, 0f, 0f, topH.toFloat(), topCol, Color.BLACK, Shader.TileMode.CLAMP)
            cachedSkyW = w
            cachedSkyH = topH
            cachedSkyBiome = biome.id
        }
        fillPaint.shader = skyShader
        fillPaint.alpha = 255
        canvas.drawRect(0f, 0f, w.toFloat(), topH.toFloat(), fillPaint)
        fillPaint.shader = null
    }

    private fun drawStarsAndMoon(canvas: Canvas, engine: CampfireEngine, biome: CampBiomeDef) {
        val t = engine.simTime
        for (st in engine.stars) {
            val tw = 0.42f + 0.58f * sin(t * st.speed + st.phase)
            val a = (50 + 180 * tw).toInt().coerceIn(28, 235)
            fillPaint.color = withAlpha(biome.moonColor, a)
            canvas.drawCircle(
                pxX(st.xFrac * engine.worldW),
                pxY(st.yFrac * engine.worldH),
                pxS(st.size * 0.62f),
                fillPaint,
            )
        }

        // Delicate luminous constellation lines gently bloom overhead whenever Marrow turns to stargaze!
        if (engine.backViewBlend > 0.04f) {
            val cPulse = 0.65f + 0.35f * sin(t * 0.85f)
            val lineA = (62f * engine.backViewBlend * cPulse).toInt().coerceIn(0, 90)
            val starA = (210f * engine.backViewBlend * cPulse).toInt().coerceIn(0, 235)
            strokePaint.color = withAlpha(biome.moonColor, lineA)
            strokePaint.strokeWidth = pxS(0.75f)
            for (i in 0 until constAX.size - 1) {
                canvas.drawLine(
                    pxX(constAX[i] * engine.worldW), pxY(constAY[i] * engine.worldH),
                    pxX(constAX[i + 1] * engine.worldW), pxY(constAY[i + 1] * engine.worldH),
                    strokePaint,
                )
            }
            for (i in 0 until constBX.size - 1) {
                canvas.drawLine(
                    pxX(constBX[i] * engine.worldW), pxY(constBY[i] * engine.worldH),
                    pxX(constBX[i + 1] * engine.worldW), pxY(constBY[i + 1] * engine.worldH),
                    strokePaint,
                )
            }
            fillPaint.color = withAlpha(biome.moonColor, starA)
            for (i in constAX.indices) {
                canvas.drawCircle(pxX(constAX[i] * engine.worldW), pxY(constAY[i] * engine.worldH), pxS(1.35f), fillPaint)
            }
            for (i in constBX.indices) {
                canvas.drawCircle(pxX(constBX[i] * engine.worldW), pxY(constBY[i] * engine.worldH), pxS(1.35f), fillPaint)
            }
        }

        // Seamless pure-vector crescent moon (zero dark shadow cutout circle artifact!)
        val mx = pxX(engine.worldW * 0.78f)
        val my = pxY(engine.worldH * 0.15f)
        val mr = pxS(13.5f)

        fillPaint.color = withAlpha(biome.moonColor, 16)
        canvas.drawCircle(mx, my, mr * 2.55f, fillPaint)
        fillPaint.color = withAlpha(biome.moonColor, 34)
        canvas.drawCircle(mx, my, mr * 1.55f, fillPaint)

        // True geometric crescent path via outer arc + inner curved bite
        pathA.reset()
        rectF.set(mx - mr, my - mr, mx + mr, my + mr)
        pathA.arcTo(rectF, 52f, 256f, true)
        val cCtrlX = mx - mr * 0.42f
        val botX = mx + mr * cos(Math.toRadians(52.0)).toFloat()
        val botY = my + mr * sin(Math.toRadians(52.0)).toFloat()
        pathA.quadTo(cCtrlX, my, botX, botY)
        pathA.close()
        fillPaint.color = biome.moonColor
        canvas.drawPath(pathA, fillPaint)
    }

    private fun drawShootingStar(canvas: Canvas, engine: CampfireEngine) {
        val ss = engine.shootingStar
        if (!ss.active) return
        val u = (ss.age / ss.maxAge).coerceIn(0f, 1f)
        val fade = sin(u * PI.toFloat())
        val a = (240 * fade).toInt().coerceIn(0, 255)
        val x1 = pxX(ss.x)
        val y1 = pxY(ss.y)
        val x0 = pxX(ss.x - ss.vx * 0.16f)
        val y0 = pxY(ss.y - ss.vy * 0.16f)
        strokePaint.color = withAlpha(0xFFFFF4D2.toInt(), a)
        strokePaint.strokeWidth = pxS(1.7f)
        canvas.drawLine(x0, y0, x1, y1, strokePaint)
        fillPaint.color = withAlpha(Color.WHITE, a)
        canvas.drawCircle(x1, y1, pxS(1.9f), fillPaint)
    }

    private fun drawForestSilhouette(canvas: Canvas, engine: CampfireEngine, biome: CampBiomeDef) {
        val w = engine.worldW
        val gy = engine.groundBaseY
        val sway = sin(engine.simTime * 0.80f) * 2.0f + engine.windStrength * 3.0f

        when (engine.activeBiome) {
            CampBiomeId.BIRCH_LANTERN -> {
                val trunks = floatArrayOf(0.06f, 0.14f, 0.22f, 0.80f, 0.88f, 0.95f)
                for (i in trunks.indices) {
                    val bx = w * trunks[i]
                    val hU = 136f + (i % 3) * 32f
                    val topY = gy - hU
                    val lean = (if (i < 3) 1f else -1f) * (3.5f + (i % 2) * 3.0f) + sway * 0.65f
                    val halfBase = 3.0f - (i % 3) * 0.45f
                    val halfTop = halfBase * 0.48f
                    val midY = gy - hU * 0.52f
                    val midX = bx + lean * 0.42f
                    val topX = bx + lean

                    // Open-void tapered curved birch trunk
                    pathA.reset()
                    pathA.moveTo(pxX(bx - halfBase), pxY(gy + 8f))
                    pathA.quadTo(pxX(midX - halfBase * 0.78f), pxY(midY), pxX(topX - halfTop), pxY(topY))
                    pathA.lineTo(pxX(topX + halfTop), pxY(topY))
                    pathA.quadTo(pxX(midX + halfBase * 0.78f), pxY(midY), pxX(bx + halfBase), pxY(gy + 8f))
                    pathA.close()
                    fillPaint.color = dimColor(if (i % 2 == 0) biome.treeNear else biome.treeFar, 0.48f)
                    canvas.drawPath(pathA, fillPaint)

                    // Luminous silver-birch edge contour lines
                    strokePaint.color = withAlpha(biome.treeHighlight, if (i % 2 == 0) 145 else 92)
                    strokePaint.strokeWidth = pxS(if (i % 2 == 0) 1.35f else 1.05f)
                    pathB.reset()
                    pathB.moveTo(pxX(bx - halfBase), pxY(gy + 6f))
                    pathB.quadTo(pxX(midX - halfBase * 0.78f), pxY(midY), pxX(topX - halfTop), pxY(topY))
                    canvas.drawPath(pathB, strokePaint)
                    pathB.reset()
                    pathB.moveTo(pxX(bx + halfBase), pxY(gy + 6f))
                    pathB.quadTo(pxX(midX + halfBase * 0.78f), pxY(midY), pxX(topX + halfTop), pxY(topY))
                    canvas.drawPath(pathB, strokePaint)

                    // Delicate birch bark lenticel dashes
                    strokePaint.color = withAlpha(biome.treeHighlight, 88)
                    strokePaint.strokeWidth = pxS(1.0f)
                    for (d in 1..4) {
                        val df = d * 0.18f
                        val dy = gy - hU * df
                        val dx = bx + lean * df
                        val dw = halfBase * (1f - df * 0.45f) * 0.65f
                        canvas.drawLine(pxX(dx - dw), pxY(dy), pxX(dx + dw * 0.6f), pxY(dy - 0.6f), strokePaint)
                    }

                    // Graceful curved upper birch branch wisps
                    val side = if (i < 3) 1f else -1f
                    val brY = topY + hU * 0.24f
                    val brX = bx + lean * 0.76f
                    strokePaint.color = withAlpha(biome.treeHighlight, if (i % 2 == 0) 118 else 76)
                    strokePaint.strokeWidth = pxS(1.1f)
                    pathA.reset()
                    pathA.moveTo(pxX(brX), pxY(brY))
                    pathA.quadTo(
                        pxX(brX + side * 12f), pxY(brY - 12f),
                        pxX(brX + side * 22f + sway * 0.7f), pxY(brY - 18f),
                    )
                    canvas.drawPath(pathA, strokePaint)
                }
            }
            CampBiomeId.SHRINE_WOODS -> {
                // Distant Torii Gate framed cleanly in the LEFT woodland clearing (never behind Marrow!)
                drawPineTree(canvas, w * 0.05f, gy + 6f, 134f, 34f, sway * 0.8f, biome.treeFar, null)
                drawPineTree(canvas, w * 0.84f, gy + 6f, 116f, 30f, sway, biome.treeNear, biome.treeHighlight)
                drawPineTree(canvas, w * 0.94f, gy + 6f, 142f, 36f, sway * 0.8f, biome.treeFar, null)

                val tx = if (w > engine.worldH) w * 0.20f else w * 0.18f
                val ty = CampfireCatalog.groundSurfaceY(tx, w, gy, engine.activeBiome) + 2f
                strokePaint.color = biome.treeNear
                strokePaint.strokeWidth = pxS(4.6f)
                canvas.drawLine(pxX(tx - 20f), pxY(ty), pxX(tx - 20f), pxY(ty - 62f), strokePaint)
                canvas.drawLine(pxX(tx + 20f), pxY(ty), pxX(tx + 20f), pxY(ty - 62f), strokePaint)
                strokePaint.color = biome.treeHighlight
                strokePaint.strokeWidth = pxS(4.2f)
                canvas.drawLine(pxX(tx - 32f), pxY(ty - 64f), pxX(tx + 32f), pxY(ty - 64f), strokePaint)
                strokePaint.strokeWidth = pxS(2.6f)
                canvas.drawLine(pxX(tx - 25f), pxY(ty - 50f), pxX(tx + 25f), pxY(ty - 50f), strokePaint)
            }
            CampBiomeId.RUINED_TOWER -> {
                drawPineTree(canvas, w * 0.07f, gy + 6f, 132f, 34f, sway, biome.treeNear, biome.treeHighlight)
                drawPineTree(canvas, w * 0.16f, gy + 6f, 96f, 25f, sway * 0.8f, biome.treeFar, null)
                val rx = w * 0.86f
                fillPaint.color = biome.treeNear
                rectF.set(pxX(rx - 20f), pxY(gy - 108f), pxX(rx + 20f), pxY(gy + 6f))
                canvas.drawRect(rectF, fillPaint)
                strokePaint.color = biome.treeHighlight
                strokePaint.strokeWidth = pxS(1.8f)
                canvas.drawLine(pxX(rx - 20f), pxY(gy - 108f), pxX(rx - 20f), pxY(gy + 2f), strokePaint)
                canvas.drawLine(pxX(rx - 20f), pxY(gy - 108f), pxX(rx + 5f), pxY(gy - 108f), strokePaint)
                canvas.drawLine(pxX(rx + 5f), pxY(gy - 108f), pxX(rx + 20f), pxY(gy - 84f), strokePaint)
                fillPaint.color = Color.BLACK
                rectF.set(pxX(rx - 6f), pxY(gy - 76f), pxX(rx + 6f), pxY(gy - 52f))
                canvas.drawRoundRect(rectF, pxS(5f), pxS(5f), fillPaint)
            }
            else -> {
                // Rich layered conifer treeline framing the clearing
                drawPineTree(canvas, w * 0.04f, gy + 6f, 146f, 36f, sway * 0.7f, biome.treeFar, null)
                drawPineTree(canvas, w * 0.13f, gy + 6f, 114f, 30f, sway, biome.treeNear, biome.treeHighlight)
                drawPineTree(canvas, w * 0.21f, gy + 6f, 82f, 22f, sway * 0.85f, biome.treeFar, null)
                drawPineTree(canvas, w * 0.80f, gy + 6f, 86f, 23f, sway * 0.85f, biome.treeFar, null)
                drawPineTree(canvas, w * 0.88f, gy + 6f, 122f, 32f, sway * 0.9f, biome.treeNear, biome.treeHighlight)
                drawPineTree(canvas, w * 0.96f, gy + 6f, 152f, 38f, sway * 0.7f, biome.treeFar, null)
            }
        }
    }

    /** Pixel-Pond-style open-void conifer outlined in graceful curved flowing bough arcs. */
    private fun drawPineTree(
        canvas: Canvas,
        xU: Float,
        baseYU: Float,
        heightU: Float,
        halfW: Float,
        swayU: Float,
        fillCol: Int,
        hiCol: Int?,
    ) {
        val edgeCol = hiCol ?: dimColor(fillCol, 1.55f)
        // Subtle dark-void trunk + crisp vertical line
        strokePaint.color = dimColor(edgeCol, 0.55f)
        strokePaint.strokeWidth = pxS(2.0f)
        canvas.drawLine(pxX(xU), pxY(baseYU), pxX(xU + swayU * 0.2f), pxY(baseYU - heightU * 0.24f), strokePaint)

        for (tier in 0..2) {
            val tFrac = tier / 3f
            val yBot = baseYU - heightU * (0.14f + tFrac * 0.26f)
            val yTop = yBot - heightU * (0.42f - tFrac * 0.04f)
            val tw = halfW * (1f - tFrac * 0.24f)
            val sw = swayU * (0.35f + tFrac * 0.35f)

            // Deep dark-void interior so pine gently masks distant stars while staying pure OLED-clean
            pathA.reset()
            pathA.moveTo(pxX(xU + sw), pxY(yTop))
            pathA.quadTo(pxX(xU - tw * 0.42f), pxY(lerp(yTop, yBot, 0.58f)), pxX(xU - tw), pxY(yBot))
            pathA.quadTo(pxX(xU), pxY(yBot - 3.5f), pxX(xU + tw), pxY(yBot))
            pathA.quadTo(pxX(xU + tw * 0.42f), pxY(lerp(yTop, yBot, 0.58f)), pxX(xU + sw), pxY(yTop))
            pathA.close()
            fillPaint.color = dimColor(fillCol, 0.45f)
            canvas.drawPath(pathA, fillPaint)

            // Flowing calligraphic bough contour strokes (no heavy flat triangles!)
            strokePaint.color = withAlpha(edgeCol, if (hiCol != null) 145 else 90)
            strokePaint.strokeWidth = pxS(if (hiCol != null) 1.35f else 1.05f)
            canvas.drawPath(pathA, strokePaint)
        }
    }

    private fun drawGroundAndGrass(canvas: Canvas, engine: CampfireEngine, biome: CampBiomeDef) {
        val w = engine.worldW
        val h = engine.worldH
        pathA.reset()
        pathA.moveTo(0f, pxY(h))
        val steps = 32
        for (i in 0..steps) {
            val xu = w * (i.toFloat() / steps)
            val yu = CampfireCatalog.groundSurfaceY(xu, w, engine.groundBaseY, engine.activeBiome)
            pathA.lineTo(pxX(xu), pxY(yu))
        }
        pathA.lineTo(pxX(w), pxY(h))
        pathA.close()
        fillPaint.color = biome.groundFill
        canvas.drawPath(pathA, fillPaint)

        pathB.reset()
        for (i in 0..steps) {
            val xu = w * (i.toFloat() / steps)
            val yu = CampfireCatalog.groundSurfaceY(xu, w, engine.groundBaseY, engine.activeBiome)
            if (i == 0) pathB.moveTo(pxX(xu), pxY(yu)) else pathB.lineTo(pxX(xu), pxY(yu))
        }
        strokePaint.color = biome.groundEdge
        strokePaint.strokeWidth = pxS(1.6f)
        canvas.drawPath(pathB, strokePaint)

        if (biome.isLakeMirror) {
            val lakeY = engine.groundBaseY + 26f
            for (ri in 0..4) {
                val ry = lakeY + ri * 7f
                val rw = (22f - ri * 3.2f) * (0.9f + 0.1f * sin(engine.simTime * 2.6f + ri))
                strokePaint.color = withAlpha(biome.fireInner, 84 - ri * 14)
                strokePaint.strokeWidth = pxS(1.35f)
                canvas.drawLine(pxX(engine.fireX - rw), pxY(ry), pxX(engine.fireX + rw), pxY(ry), strokePaint)
            }
        }

        // Swaying curved calligraphic grass blades
        val grassFracs = floatArrayOf(0.05f, 0.11f, 0.22f, 0.30f, 0.74f, 0.83f, 0.92f)
        for (i in grassFracs.indices) {
            val gx = w * grassFracs[i]
            val gy = CampfireCatalog.groundSurfaceY(gx, w, engine.groundBaseY, engine.activeBiome) + 2f
            val gh = 10f + (i % 3) * 4.2f
            val sway = sin(engine.simTime * 1.3f + i * 1.3f) * 2.4f + engine.windStrength * 3.2f
            strokePaint.color = biome.grassColor
            strokePaint.strokeWidth = pxS(1.35f)
            pathA.reset()
            pathA.moveTo(pxX(gx), pxY(gy))
            pathA.quadTo(pxX(gx + sway * 0.3f), pxY(gy - gh * 0.55f), pxX(gx + sway), pxY(gy - gh))
            canvas.drawPath(pathA, strokePaint)
            pathB.reset()
            pathB.moveTo(pxX(gx + 3.2f), pxY(gy))
            pathB.quadTo(pxX(gx + 4.2f + sway * 0.3f), pxY(gy - gh * 0.40f), pxX(gx + 4.8f + sway * 0.8f), pxY(gy - gh * 0.70f))
            canvas.drawPath(pathB, strokePaint)
        }
    }

    private fun drawForestEyes(canvas: Canvas, engine: CampfireEngine) {
        val fe = engine.forestEyes
        if (!fe.active || fe.blinkTimer <= 0f) return
        val u = (fe.age / fe.maxAge).coerceIn(0f, 1f)
        val env = when {
            u < 0.20f -> u / 0.20f
            u > 0.80f -> (1f - u) / 0.20f
            else -> 1f
        }
        val ex = engine.worldW * fe.xFrac
        val ey = CampfireCatalog.groundSurfaceY(ex, engine.worldW, engine.groundBaseY, engine.activeBiome) + fe.yOffset
        val a = (200 * env).toInt().coerceIn(0, 255)
        fillPaint.color = withAlpha(0xFFFFD878.toInt(), a)
        canvas.drawCircle(pxX(ex - 2.6f), pxY(ey), pxS(1.35f), fillPaint)
        canvas.drawCircle(pxX(ex + 2.6f), pxY(ey), pxS(1.35f), fillPaint)
    }

    private fun drawFireGroundGlow(canvas: Canvas, engine: CampfireEngine, biome: CampBiomeDef, powerSave: Boolean) {
        val fx = pxX(engine.fireX)
        val fy = pxY(engine.fireY - 10f)
        val radius = pxS(96f * engine.fireIntensity * engine.fireFlicker)
        if (abs(cachedFireShaderX - fx) > 2f || abs(cachedFireShaderY - fy) > 2f ||
            abs(cachedFireShaderR - radius) > 3f || cachedFireColor != biome.fireOuter
        ) {
            fireGlowShader = RadialGradient(
                fx, fy, radius.coerceAtLeast(10f),
                intArrayOf(
                    withAlpha(biome.fireInner, if (powerSave) 44 else 68),
                    withAlpha(biome.fireOuter, if (powerSave) 16 else 28),
                    Color.TRANSPARENT,
                ),
                floatArrayOf(0f, 0.42f, 1f),
                Shader.TileMode.CLAMP,
            )
            cachedFireShaderX = fx
            cachedFireShaderY = fy
            cachedFireShaderR = radius
            cachedFireColor = biome.fireOuter
        }
        fillPaint.shader = fireGlowShader
        canvas.drawCircle(fx, fy, radius, fillPaint)
        fillPaint.shader = null
    }

    /** Pixel-Pond-style open-void flowing line-art walking staff, trail lantern, backpack, log & stacked firewood. */
    private fun drawSittingLogAndGear(
        canvas: Canvas,
        engine: CampfireEngine,
        style: SkeletonStyleDef,
        biome: CampBiomeDef,
    ) {
        val lx = engine.heroX
        val ly = engine.heroY + 2f

        // 1. Curved explorer's staff + delicate line-art swaying trail lantern
        val sx0 = lx - 28f
        val sy0 = ly + 11f
        val sx1 = lx - 38f
        val sy1 = ly - 64f
        strokePaint.color = 0xFF9C7250.toInt()
        strokePaint.strokeWidth = pxS(2.0f)
        pathA.reset()
        pathA.moveTo(pxX(sx0), pxY(sy0))
        pathA.quadTo(pxX(lx - 34f), pxY(ly - 27f), pxX(sx1), pxY(sy1))
        canvas.drawPath(pathA, strokePaint)

        val lanSwing = sin(engine.simTime * 1.4f) * 2.2f + engine.windStrength * 2.4f
        val lxHook = sx1 + 10.5f
        strokePaint.strokeWidth = pxS(1.45f)
        pathA.reset()
        pathA.moveTo(pxX(sx1), pxY(sy1 + 2f))
        pathA.quadTo(pxX(sx1 + 5.5f), pxY(sy1 - 1.5f), pxX(lxHook), pxY(sy1 + 2.5f))
        canvas.drawPath(pathA, strokePaint)
        val lanX = lxHook + lanSwing
        val lanY = sy1 + 14.5f
        canvas.drawLine(pxX(lxHook), pxY(sy1 + 2.5f), pxX(lanX), pxY(lanY - 5.2f), strokePaint)

        val lanPulse = 0.88f + 0.12f * sin(engine.simTime * 3.6f)
        fillPaint.color = withAlpha(0xFFFFCA68.toInt(), (38 * lanPulse).toInt())
        canvas.drawCircle(pxX(lanX), pxY(lanY), pxS(16f), fillPaint)
        // Open glass lantern cage + inner glowing flame drop
        fillPaint.color = 0xCC06080C.toInt()
        rectF.set(pxX(lanX - 3.6f), pxY(lanY - 5.0f), pxX(lanX + 3.6f), pxY(lanY + 5.0f))
        canvas.drawRoundRect(rectF, pxS(2.2f), pxS(2.2f), fillPaint)
        strokePaint.color = 0xFFD4A46A.toInt()
        strokePaint.strokeWidth = pxS(1.35f)
        canvas.drawRoundRect(rectF, pxS(2.2f), pxS(2.2f), strokePaint)
        fillPaint.color = 0xFFFFEAAD.toInt()
        canvas.drawCircle(pxX(lanX), pxY(lanY + 0.5f), pxS(1.9f * lanPulse), fillPaint)

        // 2. Open-void line-art backpack & rolled bedroll behind log
        fillPaint.color = 0xE605070B.toInt()
        rectF.set(pxX(lx - 37f), pxY(ly - 2f), pxX(lx - 22f), pxY(ly + 12f))
        canvas.drawRoundRect(rectF, pxS(4f), pxS(4f), fillPaint)
        strokePaint.color = 0xFF9C7454.toInt()
        strokePaint.strokeWidth = pxS(1.45f)
        canvas.drawRoundRect(rectF, pxS(4f), pxS(4f), strokePaint)
        rectF.set(pxX(lx - 36f), pxY(ly - 7f), pxX(lx - 23f), pxY(ly - 1f))
        canvas.drawRoundRect(rectF, pxS(3f), pxS(3f), fillPaint)
        strokePaint.color = style.scarfAccent
        strokePaint.strokeWidth = pxS(1.35f)
        canvas.drawRoundRect(rectF, pxS(3f), pxS(3f), strokePaint)

        // 3. Fallen sitting log in open-void flowing line art with wood-grain & firelit rim!
        rectF.set(pxX(lx - 24f), pxY(ly - 5f), pxX(lx + 24f), pxY(ly + 12f))
        fillPaint.color = 0xE806080B.toInt()
        canvas.drawRoundRect(rectF, pxS(7.5f), pxS(7.5f), fillPaint)
        strokePaint.color = 0xFF9A6C4A.toInt()
        strokePaint.strokeWidth = pxS(1.75f)
        canvas.drawRoundRect(rectF, pxS(7.5f), pxS(7.5f), strokePaint)
        // Flowing wood-grain contour curves
        strokePaint.color = 0xFF664630.toInt()
        strokePaint.strokeWidth = pxS(1.1f)
        pathA.reset()
        pathA.moveTo(pxX(lx - 9f), pxY(ly + 1.5f))
        pathA.quadTo(pxX(lx + 2f), pxY(ly - 0.5f), pxX(lx + 14f), pxY(ly + 2.0f))
        canvas.drawPath(pathA, strokePaint)
        pathB.reset()
        pathB.moveTo(pxX(lx - 4f), pxY(ly + 7.2f))
        pathB.quadTo(pxX(lx + 7f), pxY(ly + 5.6f), pxX(lx + 17f), pxY(ly + 7.5f))
        canvas.drawPath(pathB, strokePaint)
        // Warm flickering firelight rim along right fire-facing log edge
        strokePaint.color = withAlpha(biome.fireInner, (155 * engine.fireFlicker).toInt().coerceIn(60, 215))
        strokePaint.strokeWidth = pxS(1.55f)
        canvas.drawArc(rectF, -65f, 115f, false, strokePaint)
        // Concentric spiral cut-wood rings on left end
        fillPaint.color = 0xFF06080B.toInt()
        canvas.drawCircle(pxX(lx - 20f), pxY(ly + 3.5f), pxS(6.8f), fillPaint)
        strokePaint.color = 0xFFB8845C.toInt()
        strokePaint.strokeWidth = pxS(1.35f)
        canvas.drawCircle(pxX(lx - 20f), pxY(ly + 3.5f), pxS(6.8f), strokePaint)
        strokePaint.strokeWidth = pxS(1.05f)
        canvas.drawCircle(pxX(lx - 20f), pxY(ly + 3.5f), pxS(3.2f), strokePaint)

        // 4. Stacked firewood logs rendered as crisp luminous rings beside pack (source for ADD_WOOD!)
        val stackX = lx - 28f
        val stackY = ly + 12f
        for (i in firewoodStackX.indices) {
            val wx = stackX + firewoodStackX[i]
            val wy = stackY + firewoodStackY[i]
            fillPaint.color = 0xFF07090D.toInt()
            canvas.drawCircle(pxX(wx), pxY(wy), pxS(2.7f), fillPaint)
            strokePaint.color = 0xFFBD8A5E.toInt()
            strokePaint.strokeWidth = pxS(1.15f)
            canvas.drawCircle(pxX(wx), pxY(wy), pxS(2.7f), strokePaint)
            fillPaint.color = 0xFF8C5D3B.toInt()
            canvas.drawCircle(pxX(wx), pxY(wy), pxS(0.95f), fillPaint)
        }
    }

    // -----------------------------------------------------------------------
    // ICONIC DARK SOULS BONFIRE SWORD IN PIXEL POND FLOWING LINE ART!
    // -----------------------------------------------------------------------
    private fun drawPiercedSword(canvas: Canvas, engine: CampfireEngine, biome: CampBiomeDef) {
        val sx = engine.swordX
        val sy = engine.swordY
        val glint = 0.55f + 0.45f * sin(engine.simTime * 2.8f)

        canvas.save()
        canvas.rotate(12f, pxX(sx), pxY(sy))

        // Curved ground mound contour where the blade pierces the earth
        fillPaint.color = biome.groundFill
        rectF.set(pxX(sx - 8.5f), pxY(sy - 3f), pxX(sx + 8.5f), pxY(sy + 4f))
        canvas.drawOval(rectF, fillPaint)
        strokePaint.color = biome.groundEdge
        strokePaint.strokeWidth = pxS(1.4f)
        canvas.drawArc(rectF, 180f, 180f, false, strokePaint)

        // Open-void tapered steel blade outlined in crisp luminous silver & firelit bevel!
        pathA.reset()
        pathA.moveTo(pxX(sx - 1.8f), pxY(sy))
        pathA.lineTo(pxX(sx - 3.3f), pxY(sy - 35f))
        pathA.lineTo(pxX(sx + 3.3f), pxY(sy - 35f))
        pathA.lineTo(pxX(sx + 1.8f), pxY(sy))
        pathA.close()
        fillPaint.color = 0xE605080D.toInt()
        canvas.drawPath(pathA, fillPaint)
        strokePaint.color = 0xFFD4E4F2.toInt()
        strokePaint.strokeWidth = pxS(1.55f)
        canvas.drawPath(pathA, strokePaint)

        // Warm dynamic firelight edge glint along fire-facing (left) blade bevel
        strokePaint.color = withAlpha(biome.fireInner, (195 * glint * engine.fireFlicker).toInt().coerceIn(75, 240))
        strokePaint.strokeWidth = pxS(1.65f)
        canvas.drawLine(pxX(sx - 3.1f), pxY(sy - 34f), pxX(sx - 1.8f), pxY(sy - 2f), strokePaint)
        // Central luminous fuller line
        strokePaint.color = 0xFF7EA2C0.toInt()
        strokePaint.strokeWidth = pxS(1.0f)
        canvas.drawLine(pxX(sx), pxY(sy - 33f), pxX(sx), pxY(sy - 6f), strokePaint)

        // Graceful Dark Souls S-curved / coiled double crossguard contours
        strokePaint.color = 0xFFE2B872.toInt()
        strokePaint.strokeWidth = pxS(2.0f)
        pathB.reset()
        pathB.moveTo(pxX(sx - 12.5f), pxY(sy - 32.5f))
        pathB.quadTo(pxX(sx), pxY(sy - 37.5f), pxX(sx + 12.5f), pxY(sy - 32.5f))
        canvas.drawPath(pathB, strokePaint)
        strokePaint.color = withAlpha(biome.fireInner, (160 * glint).toInt())
        strokePaint.strokeWidth = pxS(1.1f)
        pathB.reset()
        pathB.moveTo(pxX(sx - 9.5f), pxY(sy - 35.5f))
        pathB.quadTo(pxX(sx), pxY(sy - 39.2f), pxX(sx + 9.5f), pxY(sy - 35.5f))
        canvas.drawPath(pathB, strokePaint)

        // Open-line wrapped grip + glowing hollow pommel ring!
        strokePaint.color = 0xFFB8885C.toInt()
        strokePaint.strokeWidth = pxS(2.1f)
        canvas.drawLine(pxX(sx), pxY(sy - 37f), pxX(sx), pxY(sy - 48.5f), strokePaint)
        fillPaint.color = 0xFF06080C.toInt()
        canvas.drawCircle(pxX(sx), pxY(sy - 51.2f), pxS(3.1f), fillPaint)
        strokePaint.color = 0xFFF0CB84.toInt()
        strokePaint.strokeWidth = pxS(1.55f)
        canvas.drawCircle(pxX(sx), pxY(sy - 51.2f), pxS(3.1f), strokePaint)
        fillPaint.color = withAlpha(biome.fireCore, (215 * glint).toInt())
        canvas.drawCircle(pxX(sx), pxY(sy - 51.2f), pxS(1.1f), fillPaint)

        canvas.restore()
    }

    // -----------------------------------------------------------------------
    // MARROW — Dark Souls Knight in Pure Pixel Pond Flowing Calligraphic Line Art!
    // Open #000000 OLED negative space framed by graceful luminous steel contours,
    // multi-strand wave-animated cape & scarf, fluted helm, articulated gauntlets & boots!
    // -----------------------------------------------------------------------
    private fun drawSkeletonHero(
        canvas: Canvas,
        engine: CampfireEngine,
        style: SkeletonStyleDef,
        biome: CampBiomeDef,
    ) {
        val t = engine.simTime
        val sb = engine.seatBlend
        val hop = engine.seatHopArc
        val breath = sin(t * 1.35f) * 0.75f

        val hipX = engine.heroX + engine.hipOffX
        val hipY = engine.heroY + engine.hipOffY

        // Continuous 3D rotational Side <-> Back <-> Side transition across backViewBlend (0f..1f)!
        // Seam at bv = 0.50 matches shoulders (cx ± 7.4u), log-brace hands (cx ± 9.2u), sweeping cape & rotating helm ridge!
        val bv = engine.backViewBlend
        if (bv >= 0.50f) {
            val turnV = ((bv - 0.50f) / 0.50f).coerceIn(0f, 1f)
            drawBackViewStargazingKnight(canvas, engine, hipX, hipY, style, biome, t, turnV)
            return
        }

        val turnU = (bv / 0.50f).coerceIn(0f, 1f)
        val uSmooth = turnU * turnU * (3f - 2f * turnU)

        val shoulderX = hipX + engine.torsoLean
        val shoulderY = hipY - 22.0f + breath

        val lElX = engine.heroX + engine.lElbowX
        val lElY = engine.heroY + engine.lElbowY
        val lHx = engine.heroX + engine.lHandX
        val lHy = engine.heroY + engine.lHandY

        val rElX = engine.heroX + engine.rElbowX
        val rElY = engine.heroY + engine.rElbowY
        val rHx = engine.heroX + engine.rHandX
        val rHy = engine.heroY + engine.rHandY

        // Shoulders gradually open from 3/4 profile (-1.8 / +4.0) to exact midpoint seam (-7.4 / +7.4)!
        val farShX = lerp(shoulderX + 4.0f, hipX + 7.4f, uSmooth)
        val nearShX = lerp(shoulderX - 1.8f, hipX - 7.4f, uSmooth)

        // 1. Multi-Strand Flowing Calligraphic Dark Souls Cape (Pixel Pond traveling wave behind back!)
        val w1 = sin(engine.scarfPhase * 0.78f) * 2.2f + engine.windStrength * 3.6f
        val w2 = sin(engine.scarfPhase * 0.78f - 1.35f) * 3.4f + engine.windStrength * 5.2f
        for (strand in 0..2) {
            val sOff = strand * 2.6f
            val baseX = lerp(shoulderX - 5.2f + strand * 1.2f, nearShX + 1.0f + strand * 1.6f, uSmooth)
            val baseY = shoulderY + 2.0f + strand * 1.0f
            val midX = lerp(hipX - 13.0f + sOff * 0.55f, hipX - 8.5f + strand * 2.2f, uSmooth) - w1 * (0.88f - strand * 0.14f) * (1f - uSmooth * 0.5f)
            val midY = hipY - 5.5f + strand * 1.8f
            val tipX = lerp(hipX - 19.5f + sOff * 1.35f, hipX - 9.8f + strand * 2.8f, uSmooth) - w2 * (1.0f - strand * 0.16f) * (1f - uSmooth * 0.5f)
            val tipY = lerp(hipY + 9.2f - sb * 3.6f - strand * 1.2f, hipY + 13.6f, uSmooth) + sin(engine.scarfPhase - strand * 1.1f) * 1.4f

            pathA.reset()
            pathA.moveTo(pxX(baseX), pxY(baseY))
            pathA.quadTo(pxX(midX), pxY(midY), pxX(tipX), pxY(tipY))
            strokePaint.color = when (strand) {
                0 -> style.scarfAccent
                1 -> style.scarfColor
                else -> dimColor(style.scarfColor, 0.72f)
            }
            strokePaint.strokeWidth = pxS(1.5f - strand * 0.22f)
            canvas.drawPath(pathA, strokePaint)
        }

        // 2. Far/Back Arm (Left Arm — glides cleanly outward toward right log-brace as Marrow turns!)
        drawFlowingArmAndGauntlet(
            canvas,
            farShX, shoulderY + 2.0f,
            lElX, lElY,
            lHx, lHy,
            style, biome, engine.fireFlicker,
            isFront = false,
            openFingers = engine.heroPose == SkeletonPose.WARM_HANDS,
        )

        // 3. Proportional Flowing Line-Art Armored Legs (smoothly swing & tuck inward behind log when turning to back!)
        if (uSmooth < 0.94f) {
            val legSquash = (1f - uSmooth * 0.88f).coerceIn(0.12f, 1f)
            val swingAmt = (1f - sb).coerceIn(0f, 1f) * (1f - (hop / 8f).coerceIn(0f, 1f)) * legSquash
            val swingA = sin(engine.legSwingPhase) * 2.3f * swingAmt
            val swingB = sin(engine.legSwingPhase + 2.1f) * 2.3f * swingAmt
            val hopTuck = hop * 0.40f + uSmooth * 3.2f

            val kneeBx = hipX + (lerp(8.8f, 14.8f, sb) + hop * 0.14f) * legSquash
            val kneeBy = lerp(hipY + 3.8f, hipY + 1.8f, sb) - hopTuck * 0.65f
            val footBx = hipX + (lerp((kneeBx - hipX) + 1.6f + swingB, 27.5f, sb) - hop * 0.08f) * legSquash
            val footBy = lerp(kneeBy + 12.2f, hipY + 4.4f, sb) - hopTuck * 0.50f
            drawFlowingLegAndBoot(
                canvas,
                hipX + 2.2f * legSquash, hipY + 0.6f,
                kneeBx, kneeBy,
                footBx, footBy,
                style, biome, engine.fireFlicker,
                isFront = false,
                toeUp = sb > 0.55f && hop < 2f && uSmooth < 0.2f,
            )

            val kneeAx = hipX + (lerp(6.0f, 11.2f, sb) + hop * 0.20f) * legSquash
            val kneeAy = lerp(hipY + 4.4f, hipY - 7.4f, sb) - hopTuck
            val footAx = hipX + (lerp((kneeAx - hipX) + 1.0f + swingA, 18.5f, sb) - hop * 0.06f) * legSquash
            val footAy = lerp(kneeAy + 12.2f, hipY + 4.2f, sb) - hopTuck * 0.60f
            drawFlowingLegAndBoot(
                canvas,
                hipX - 1.2f * legSquash, hipY + 0.6f,
                kneeAx, kneeAy,
                footAx, footAy,
                style, biome, engine.fireFlicker,
                isFront = true,
                toeUp = false,
            )
        }

        // 4. True 3/4 Side-Profile Open-Void Dark Souls Cuirass, Glowing Ribs, Ember-Heart & Far Pauldron Peek!
        drawFlowingTorsoAndArmor(canvas, shoulderX, shoulderY, hipX, hipY, style, biome, engine.fireFlicker, t)

        // 4b. Sweeping Back-Cape Curtain: as Marrow turns (uSmooth: 0.05 -> 1.0), his flowing cape naturally wraps across his torso!
        if (uSmooth > 0.05f) {
            val fireRim = withAlpha(biome.fireInner, (195 * engine.fireFlicker).toInt().coerceIn(80, 240))
            val sweep = ((uSmooth - 0.05f) / 0.95f).coerceIn(0f, 1f)
            val capeLTop = nearShX + 0.8f
            val capeRTop = lerp(shoulderX - 3.6f, farShX - 0.6f, sweep)
            val capeLBot = lerp(hipX - 9.5f, hipX - 9.8f, sweep) - w2 * 0.35f
            val capeRBot = lerp(hipX - 4.0f, hipX + 8.6f, sweep) - w2 * 0.25f
            val capeBotY = hipY + lerp(9.5f, 13.8f, sweep)

            pathA.reset()
            pathA.moveTo(pxX(capeLTop), pxY(shoulderY + 2.4f))
            pathA.quadTo(pxX(lerp(capeLTop, capeLBot, 0.55f) - w1 * 0.25f), pxY(lerp(shoulderY, hipY, 0.58f)), pxX(capeLBot), pxY(capeBotY))
            pathA.quadTo(pxX((capeLBot + capeRBot) * 0.5f), pxY(capeBotY + 2.2f), pxX(capeRBot), pxY(capeBotY - 0.4f))
            pathA.quadTo(pxX(lerp(capeRTop, capeRBot, 0.55f)), pxY(lerp(shoulderY, hipY, 0.58f)), pxX(capeRTop), pxY(shoulderY + 2.4f))
            pathA.close()
            fillPaint.color = withAlpha(0xFF05070B.toInt(), (242f * sweep).toInt().coerceIn(40, 242))
            canvas.drawPath(pathA, fillPaint)

            // Flowing folds sweeping smoothly into exact alignment with back-view cape!
            for (si in 0..4) {
                val frac = si / 4f
                val bx0 = lerp(capeLTop, capeRTop, frac)
                val ex0 = lerp(capeLBot, capeRBot, frac)
                val mx0 = lerp(bx0, ex0, 0.55f) - w1 * 0.28f
                pathB.reset()
                pathB.moveTo(pxX(bx0), pxY(shoulderY + 2.6f))
                pathB.quadTo(pxX(mx0), pxY(lerp(shoulderY, hipY, 0.58f)), pxX(ex0), pxY(capeBotY - abs(frac - 0.5f) * 1.4f))
                val cAlpha = (255f * sweep).toInt().coerceIn(0, 255)
                strokePaint.color = withAlpha(
                    when (si) {
                        4 -> fireRim
                        0 -> style.scarfAccent
                        1, 3 -> style.scarfColor
                        else -> dimColor(style.scarfAccent, 0.72f)
                    },
                    cAlpha,
                )
                strokePaint.strokeWidth = pxS(if (si == 0 || si == 4) 1.35f else 1.05f)
                canvas.drawPath(pathB, strokePaint)
            }
        }

        // 5. Dual-Strand Flowing Calligraphic Knight Scarf rippling back-left from collar
        val scBaseX = lerp(shoulderX + 0.2f, hipX, uSmooth)
        val scBaseY = shoulderY + 0.4f
        val scMidX = scBaseX - 12.0f - engine.windStrength * 4.8f
        val scMidY = scBaseY + 4.0f + sin(engine.scarfPhase) * 2.2f
        val scTipX = scMidX - 12.5f - engine.windStrength * 6.5f
        val scTipY = scMidY + 2.6f + sin(engine.scarfPhase - 1.35f) * 3.4f
        strokePaint.color = style.scarfColor
        strokePaint.strokeWidth = pxS(1.95f)
        pathA.reset()
        pathA.moveTo(pxX(scBaseX - lerp(5.2f, 7.2f, uSmooth)), pxY(scBaseY - 0.2f))
        pathA.quadTo(pxX(scBaseX + 0.8f * (1f - uSmooth)), pxY(scBaseY + 2.5f), pxX(scBaseX + lerp(5.8f, 7.2f, uSmooth)), pxY(scBaseY + 0.4f))
        canvas.drawPath(pathA, strokePaint)
        pathA.reset()
        pathA.moveTo(pxX(scBaseX - lerp(4.2f, 5.8f, uSmooth)), pxY(scBaseY + 0.6f))
        pathA.quadTo(pxX(scMidX), pxY(scMidY), pxX(scTipX), pxY(scTipY))
        strokePaint.color = style.scarfAccent
        strokePaint.strokeWidth = pxS(1.55f)
        canvas.drawPath(pathA, strokePaint)
        pathB.reset()
        pathB.moveTo(pxX(scBaseX - 3.0f), pxY(scBaseY + 2.2f))
        pathB.quadTo(pxX(scMidX + 1.6f), pxY(scMidY + 2.4f), pxX(scTipX + 3.5f), pxY(scTipY + 3.0f))
        strokePaint.color = style.scarfColor
        strokePaint.strokeWidth = pxS(1.15f)
        canvas.drawPath(pathB, strokePaint)

        // 6. Open-Line Luminous Activity Props (Beer, Book, Harp, Firewood) + Rib Drips
        if (uSmooth < 0.35f) {
            drawActivityPropsAndDrips(canvas, engine, lHx, lHy, rHx, rHy, t)
        }

        // 7. Near/Front Arm (Right Arm — glides smoothly leftward toward left log-brace as Marrow pivots!)
        drawFlowingArmAndGauntlet(
            canvas,
            nearShX, shoulderY + 2.6f,
            rElX, rElY,
            rHx, rHy,
            style, biome, engine.fireFlicker,
            isFront = true,
            openFingers = engine.heroPose == SkeletonPose.WARM_HANDS || engine.heroPose == SkeletonPose.WAVE_HELLO,
        )
        // ONE bold sculpted fluted Dark Souls near-pauldron gliding smoothly to the left shoulder!
        drawFlowingNearPauldron(canvas, nearShX, shoulderY + 1.8f, style, biome, engine.fireFlicker)
        // Far pauldron smoothly emerges cleanly on right shoulder as Marrow pivots!
        if (uSmooth > 0.25f) {
            drawFlowingNearPauldron(canvas, farShX, shoulderY + 1.6f, style, biome, engine.fireFlicker)
        }

        // 8. True 3/4 Side-Profile Helmet Rotating Smoothly Into Rear-3/4 Toward Back-View!
        val helmX = lerp(shoulderX + 1.2f, hipX, uSmooth)
        val helmY = shoulderY - lerp(10.8f, 10.2f, uSmooth)
        val tiltDeg = engine.headTiltDeg * (1f - uSmooth * 0.85f)
        canvas.save()
        canvas.rotate(tiltDeg, pxX(helmX - 0.8f * (1f - uSmooth)), pxY(helmY + 9.0f))
        drawFlowingDarkSoulsHelmet(canvas, engine, helmX, helmY, style, biome, t)

        // Smoothly sweep the fluted back-nape shell across the helmet as Marrow turns away (uSmooth: 0.22 -> 1.0)!
        if (uSmooth > 0.22f) {
            val hSweep = ((uSmooth - 0.22f) / 0.78f).coerceIn(0f, 1f)
            val fireRim = withAlpha(biome.fireInner, (195 * engine.fireFlicker).toInt().coerceIn(80, 240))
            val rightEdge = lerp(helmX - 1.0f, helmX + 7.6f, hSweep)
            val ridgeX = lerp(helmX - 3.6f, helmX + 4.0f, hSweep)
            pathA.reset()
            pathA.moveTo(pxX(helmX - 5.4f), pxY(helmY + 7.8f))
            pathA.quadTo(pxX(helmX - 8.4f), pxY(helmY + 2.2f), pxX(helmX - 7.6f), pxY(helmY - 4.2f))
            pathA.quadTo(pxX(lerp(helmX - 2f, helmX + 0.8f, hSweep)), pxY(helmY - 10.4f), pxX(rightEdge), pxY(helmY - 4.2f))
            pathA.quadTo(pxX(rightEdge + 0.8f), pxY(helmY + 2.2f), pxX(rightEdge - 2.0f), pxY(helmY + 7.8f))
            pathA.quadTo(pxX(helmX), pxY(helmY + 9.0f), pxX(helmX - 5.4f), pxY(helmY + 7.8f))
            pathA.close()
            fillPaint.color = withAlpha(0xFF04060A.toInt(), (244f * hSweep).toInt().coerceIn(50, 244))
            canvas.drawPath(pathA, fillPaint)
            strokePaint.color = withAlpha(style.armorEdge, (255f * hSweep).toInt().coerceIn(0, 255))
            strokePaint.strokeWidth = pxS(1.45f)
            canvas.drawPath(pathA, strokePaint)
            // Sweeping fluted crest ridge gliding smoothly to helmX + 4.0f (EXACT match to back-view turnV = 0!)
            strokePaint.color = withAlpha(style.bonePrimary, (245f * hSweep).toInt().coerceIn(0, 245))
            strokePaint.strokeWidth = pxS(1.30f)
            pathB.reset()
            pathB.moveTo(pxX(ridgeX), pxY(helmY - 8.4f))
            pathB.quadTo(pxX(ridgeX + 0.5f), pxY(helmY - 0.5f), pxX(ridgeX - 0.8f), pxY(helmY + 8.0f))
            canvas.drawPath(pathB, strokePaint)
            // Warm firelight edge hugging right rim
            strokePaint.color = withAlpha(fireRim, (220f * hSweep).toInt().coerceIn(0, 220))
            strokePaint.strokeWidth = pxS(1.45f)
            pathB.reset()
            pathB.moveTo(pxX(rightEdge), pxY(helmY - 4.2f))
            pathB.quadTo(pxX(rightEdge + 0.8f), pxY(helmY + 2.2f), pxX(rightEdge - 2.0f), pxY(helmY + 7.8f))
            canvas.drawPath(pathB, strokePaint)
        }
        canvas.restore()

        // Sleepy floating tiny Z motes during DOZE_NOD
        if (engine.heroPose == SkeletonPose.DOZE_NOD && engine.activityStage == ActivityStage.PERFORMING && engine.poseElapsed in 0.8f..4.2f && uSmooth < 0.1f) {
            val zU = ((t * 0.55f) % 1f)
            val zx = helmX + 8f + zU * 9f
            val zy = helmY - 12f - zU * 19f
            val za = (sin(zU * PI.toFloat()) * 195f).toInt().coerceIn(0, 220)
            textPaint.color = withAlpha(0xFFC8E4FF.toInt(), za)
            textPaint.textSize = pxS(6.8f + zU * 2.8f)
            canvas.drawText("z", pxX(zx), pxY(zy), textPaint)
        }
    }

    /**
     * Peaceful Back-View Stargazing Adventurer sitting on the timber log!
     * Smoothly completes the 3D turn from turnV = 0.0 (exact match to midpoint seam: shoulders ±7.4u,
     * hands ±9.2u, crest +4.0u) to turnV = 1.0 (full relaxed stargazing shoulders ±10.6u, cape ±14.5u,
     * centered fluted crest gazing softly up toward constellations!).
     */
    private fun drawBackViewStargazingKnight(
        canvas: Canvas,
        engine: CampfireEngine,
        cx: Float,
        hipY: Float,
        style: SkeletonStyleDef,
        biome: CampBiomeDef,
        t: Float,
        turnV: Float = 1f,
    ) {
        val v = turnV * turnV * (3f - 2f * turnV)
        val fireRim = withAlpha(biome.fireInner, (195 * engine.fireFlicker).toInt().coerceIn(80, 240))
        val dimEdge = dimColor(style.armorEdge, 0.62f)
        // Calm 10-second deep breath cycle
        val slowBreath = sin(t * 0.63f) * 0.95f * v + sin(t * 1.35f) * 0.75f * (1f - v)
        val gazeYaw = sin(t * 0.28f) * 2.4f * v
        val gazeLift = sin(t * 0.42f - 0.5f) * 0.9f * v

        val shY = hipY - 22.0f - slowBreath
        val shHalf = lerp(7.4f, 10.6f, v)
        val shL = cx - shHalf
        val shR = cx + shHalf
        val logRestY = hipY + 3.2f

        // 1. Both armored arms smoothly widening from log-brace (±9.2u) to relaxed stargazing rest (±17u)!
        val lElX = lerp(cx - 7.2f, shL - 4.8f, v); val lElY = shY + 10.8f
        val lHnX = lerp(cx - 9.2f, cx - 17.5f, v); val lHnY = logRestY
        drawFlowingArmorLimb(canvas, shL, shY + 2.2f, lElX, lElY, 2.2f, 1.85f, style.armorEdge, dimEdge, null, 1.3f)
        drawFlowingArmorLimb(canvas, lElX, lElY, lHnX, lHnY, 1.85f, 2.25f, style.armorEdge, dimEdge, null, 1.3f)
        rectF.set(pxX(lHnX - 2.6f), pxY(lHnY - 1.9f), pxX(lHnX + 2.6f), pxY(lHnY + 2.0f))
        fillPaint.color = 0xED04060A.toInt()
        canvas.drawRoundRect(rectF, pxS(1.5f), pxS(1.5f), fillPaint)
        strokePaint.color = style.armorEdge
        strokePaint.strokeWidth = pxS(1.2f)
        canvas.drawRoundRect(rectF, pxS(1.5f), pxS(1.5f), strokePaint)

        val rElX = lerp(cx + 7.2f, shR + 5.0f, v); val rElY = shY + 10.8f
        val rHnX = lerp(cx + 9.2f, cx + 16.5f, v); val rHnY = logRestY - 0.4f
        drawFlowingArmorLimb(canvas, shR, shY + 2.2f, rElX, rElY, 2.2f, 1.85f, fireRim, dimEdge, fireRim, 1.3f)
        drawFlowingArmorLimb(canvas, rElX, rElY, rHnX, rHnY, 1.85f, 2.25f, fireRim, dimEdge, fireRim, 1.3f)
        rectF.set(pxX(rHnX - 2.6f), pxY(rHnY - 1.9f), pxX(rHnX + 2.6f), pxY(rHnY + 2.0f))
        fillPaint.color = 0xED04060A.toInt()
        canvas.drawRoundRect(rectF, pxS(1.5f), pxS(1.5f), fillPaint)
        strokePaint.color = fireRim
        strokePaint.strokeWidth = pxS(1.2f)
        canvas.drawRoundRect(rectF, pxS(1.5f), pxS(1.5f), strokePaint)

        // 2. Backplate Silhouette + 5-Strand Flowing Calligraphic Knight Cape smoothly unfurling across the log!
        val w1 = sin(engine.scarfPhase * 0.72f) * 2.0f + engine.windStrength * 3.0f
        val w2 = sin(engine.scarfPhase * 0.72f - 1.25f) * 3.2f + engine.windStrength * 4.6f
        val capeBotY = hipY + 14.0f
        val capeBotL = cx - lerp(9.8f, 14.8f, v) - w2 * lerp(0.35f, 0.45f, v)
        val capeBotR = cx + lerp(8.6f, 14.2f, v) - w2 * lerp(0.25f, 0.35f, v)
        val capeMidL = cx - lerp(8.4f, 12.5f, v) - w1 * 0.35f
        val capeMidR = cx + lerp(7.8f, 12.2f, v) - w1 * 0.25f

        pathA.reset()
        pathA.moveTo(pxX(shL + 0.8f), pxY(shY + 2.5f))
        pathA.quadTo(pxX(capeMidL), pxY(lerp(shY, hipY, 0.6f)), pxX(capeBotL), pxY(capeBotY))
        pathA.quadTo(pxX((capeBotL + capeBotR) * 0.5f), pxY(capeBotY + 2.6f), pxX(capeBotR), pxY(capeBotY - 0.4f))
        pathA.quadTo(pxX(capeMidR), pxY(lerp(shY, hipY, 0.6f)), pxX(shR - 0.8f), pxY(shY + 2.5f))
        pathA.close()
        fillPaint.color = 0xF005070B.toInt()
        canvas.drawPath(pathA, fillPaint)

        // 5 graceful flowing calligraphic cape fold strands rippling in the midnight breeze
        for (si in 0..4) {
            val frac = si / 4f
            val bx0 = lerp(shL + 0.8f, shR - 0.8f, frac)
            val by0 = shY + 2.5f + abs(frac - 0.5f) * 1.4f
            val mx = lerp(capeMidL, capeMidR, frac) - w1 * (0.08f * si)
            val my = lerp(shY, hipY, 0.58f)
            val ex = lerp(capeBotL, capeBotR, frac)
            val ey = capeBotY + sin(engine.scarfPhase * 0.72f + si * 0.9f) * 1.1f - abs(frac - 0.5f) * 1.6f
            pathB.reset()
            pathB.moveTo(pxX(bx0), pxY(by0))
            pathB.quadTo(pxX(mx), pxY(my), pxX(ex), pxY(ey))
            strokePaint.color = when {
                si == 4 -> fireRim
                si == 0 -> style.scarfAccent
                si == 1 || si == 3 -> style.scarfColor
                else -> dimColor(style.scarfAccent, 0.72f)
            }
            strokePaint.strokeWidth = pxS(if (si == 0 || si == 4) 1.4f else 1.1f)
            canvas.drawPath(pathB, strokePaint)
        }
        // Bottom scalloped cape hem line
        pathB.reset()
        pathB.moveTo(pxX(capeBotL), pxY(capeBotY))
        pathB.quadTo(pxX((capeBotL + capeBotR) * 0.5f), pxY(capeBotY + 2.6f), pxX(capeBotR), pxY(capeBotY - 0.4f))
        strokePaint.color = dimColor(style.scarfAccent, 0.85f)
        strokePaint.strokeWidth = pxS(1.2f)
        canvas.drawPath(pathB, strokePaint)

        // 3. Twin Symmetrical Sculpted Fluted Pauldrons smoothly opening with shoulders!
        for (side in -1..1 step 2) {
            val pxP = cx + side * shHalf
            val pyP = shY + 1.5f
            rectF.set(pxX(pxP - 4.8f), pxY(pyP - 3.2f), pxX(pxP + 4.8f), pxY(pyP + 4.0f))
            fillPaint.color = 0xED04060A.toInt()
            canvas.drawRoundRect(rectF, pxS(3.6f), pxS(3.2f), fillPaint)
            strokePaint.color = style.armorEdge
            strokePaint.strokeWidth = pxS(1.4f)
            canvas.drawArc(rectF, 180f, 180f, false, strokePaint)
            if (side > 0) {
                strokePaint.color = fireRim
                strokePaint.strokeWidth = pxS(1.45f)
                canvas.drawArc(rectF, -45f, 95f, false, strokePaint)
            }
            strokePaint.color = style.armorTrim
            strokePaint.strokeWidth = pxS(1.1f)
            pathA.reset()
            pathA.moveTo(pxX(pxP - 4.2f), pxY(pyP + 1.6f))
            pathA.quadTo(pxX(pxP), pxY(pyP + 4.0f), pxX(pxP + 4.2f), pxY(pyP + 1.6f))
            canvas.drawPath(pathA, strokePaint)
        }

        // Dual-strand flowing scarf collar wrapping back of neck
        strokePaint.color = style.scarfColor
        strokePaint.strokeWidth = pxS(1.9f)
        pathA.reset()
        pathA.moveTo(pxX(cx - 7.4f), pxY(shY + 0.4f))
        pathA.quadTo(pxX(cx), pxY(shY + 3.2f), pxX(cx + 7.4f), pxY(shY + 0.4f))
        canvas.drawPath(pathA, strokePaint)
        val scMidX = cx - 13.5f - engine.windStrength * 4.6f
        val scMidY = shY + 4.8f + sin(engine.scarfPhase) * 2.0f
        val scTipX = scMidX - 11.5f - engine.windStrength * 6.0f
        val scTipY = scMidY + 3.0f + sin(engine.scarfPhase - 1.3f) * 3.0f
        pathA.reset()
        pathA.moveTo(pxX(cx - 5.8f), pxY(shY + 1.2f))
        pathA.quadTo(pxX(scMidX), pxY(scMidY), pxX(scTipX), pxY(scTipY))
        strokePaint.color = style.scarfAccent
        strokePaint.strokeWidth = pxS(1.45f)
        canvas.drawPath(pathA, strokePaint)

        // 4. Back View of Dark Souls Fluted Knight Helmet (crest ridge glides smoothly from +4.0u -> centered stargaze!)
        val hx = cx + gazeYaw * 0.35f
        val hy = shY - 10.2f - gazeLift
        val yawTurnOff = (1f - v) * 4.0f
        val crestX = hx + yawTurnOff + gazeYaw * 0.65f

        // Style-specific back crests behind dome (stag antlers / frost crown)
        when (style.id) {
            SkeletonStyleId.MOSS_DRUID -> {
                strokePaint.color = style.armorEdge
                strokePaint.strokeWidth = pxS(1.3f)
                pathA.reset()
                pathA.moveTo(pxX(hx - 4.6f), pxY(hy - 6.8f))
                pathA.quadTo(pxX(hx - 9.2f), pxY(hy - 11.4f), pxX(hx - 10.0f), pxY(hy - 16.5f))
                canvas.drawPath(pathA, strokePaint)
                pathB.reset()
                pathB.moveTo(pxX(hx + 4.6f), pxY(hy - 6.8f))
                pathB.quadTo(pxX(hx + 9.2f), pxY(hy - 11.4f), pxX(hx + 10.0f), pxY(hy - 16.5f))
                canvas.drawPath(pathB, strokePaint)
                strokePaint.color = style.hatAccent
                strokePaint.strokeWidth = pxS(1.1f)
                canvas.drawCircle(pxX(hx - 10.0f), pxY(hy - 16.5f), pxS(1.35f), strokePaint)
                canvas.drawCircle(pxX(hx + 10.0f), pxY(hy - 16.5f), pxS(1.35f), strokePaint)
            }
            SkeletonStyleId.FROST_NOMAD -> {
                pathA.reset()
                pathA.moveTo(pxX(hx - 6.6f), pxY(hy - 4.8f))
                pathA.lineTo(pxX(hx - 8.0f), pxY(hy - 12.2f))
                pathA.lineTo(pxX(hx - 3.0f), pxY(hy - 8.6f))
                pathA.lineTo(pxX(hx), pxY(hy - 15.2f))
                pathA.lineTo(pxX(hx + 3.0f), pxY(hy - 8.6f))
                pathA.lineTo(pxX(hx + 8.0f), pxY(hy - 12.2f))
                pathA.lineTo(pxX(hx + 6.6f), pxY(hy - 4.8f))
                strokePaint.color = style.armorEdge
                strokePaint.strokeWidth = pxS(1.3f)
                canvas.drawPath(pathA, strokePaint)
            }
            else -> Unit
        }

        // Open-void sculpted back dome + nape guard
        pathA.reset()
        pathA.moveTo(pxX(hx - 5.4f), pxY(hy + 7.8f))
        pathA.quadTo(pxX(hx - 8.4f), pxY(hy + 2.2f), pxX(hx - 7.6f), pxY(hy - 4.2f))
        pathA.quadTo(pxX(hx + gazeYaw * 0.2f + yawTurnOff * 0.2f), pxY(hy - 10.4f), pxX(hx + 7.6f), pxY(hy - 4.2f))
        pathA.quadTo(pxX(hx + 8.4f), pxY(hy + 2.2f), pxX(hx + 5.4f), pxY(hy + 7.8f))
        pathA.quadTo(pxX(hx), pxY(hy + 9.2f), pxX(hx - 5.4f), pxY(hy + 7.8f))
        pathA.close()
        fillPaint.color = 0xF204060A.toInt()
        canvas.drawPath(pathA, fillPaint)
        strokePaint.color = style.armorEdge
        strokePaint.strokeWidth = pxS(1.45f)
        canvas.drawPath(pathA, strokePaint)

        // Subtle visor-prow edge retreating cleanly around right cheek during initial 3/4 rear turn (v < 0.45)!
        if (v < 0.45f) {
            val prowPeek = (1f - v / 0.45f).coerceIn(0f, 1f)
            pathB.reset()
            pathB.moveTo(pxX(hx + 7.4f), pxY(hy - 3.6f))
            pathB.lineTo(pxX(hx + 7.4f + 2.8f * prowPeek), pxY(hy - 0.6f))
            pathB.lineTo(pxX(hx + 6.8f), pxY(hy + 4.4f))
            strokePaint.color = withAlpha(fireRim, (210f * prowPeek).toInt().coerceIn(0, 210))
            strokePaint.strokeWidth = pxS(1.3f)
            canvas.drawPath(pathB, strokePaint)
        }

        // Warm firelight reflection hugging right fire-facing cheek/nape curve
        pathB.reset()
        pathB.moveTo(pxX(hx + 7.6f), pxY(hy - 4.2f))
        pathB.quadTo(pxX(hx + 8.4f), pxY(hy + 2.2f), pxX(hx + 5.4f), pxY(hy + 7.8f))
        strokePaint.color = fireRim
        strokePaint.strokeWidth = pxS(1.6f)
        canvas.drawPath(pathB, strokePaint)

        // Central fluted crest ridge & twin subtle rib lines smoothly rotating around dome!
        strokePaint.color = style.bonePrimary
        strokePaint.strokeWidth = pxS(1.3f)
        pathB.reset()
        pathB.moveTo(pxX(crestX), pxY(hy - 8.4f))
        pathB.quadTo(pxX(crestX + gazeYaw * 0.12f), pxY(hy - 0.5f), pxX(hx + yawTurnOff * 0.75f + gazeYaw * 0.25f), pxY(hy + 8.4f))
        canvas.drawPath(pathB, strokePaint)
        strokePaint.color = dimEdge
        strokePaint.strokeWidth = pxS(0.95f)
        pathB.reset()
        pathB.moveTo(pxX(hx - 4.4f + yawTurnOff * 0.45f), pxY(hy - 5.2f))
        pathB.quadTo(pxX(hx - 4.8f + yawTurnOff * 0.45f + gazeYaw * 0.25f), pxY(hy + 1.0f), pxX(hx - 3.2f + yawTurnOff * 0.35f), pxY(hy + 7.4f))
        canvas.drawPath(pathB, strokePaint)
        if (v > 0.25f) {
            val rAlpha = (((v - 0.25f) / 0.75f) * 255f).toInt().coerceIn(0, 255)
            strokePaint.color = withAlpha(dimEdge, rAlpha)
            pathB.reset()
            pathB.moveTo(pxX(hx + 4.4f + yawTurnOff * 0.35f), pxY(hy - 5.2f))
            pathB.quadTo(pxX(hx + 4.8f + yawTurnOff * 0.35f + gazeYaw * 0.25f), pxY(hy + 1.0f), pxX(hx + 3.2f + yawTurnOff * 0.25f), pxY(hy + 7.4f))
            canvas.drawPath(pathB, strokePaint)
        }
        // Curved articulated neck-lame arc
        strokePaint.color = style.armorTrim
        strokePaint.strokeWidth = pxS(1.1f)
        pathB.reset()
        pathB.moveTo(pxX(hx - 6.6f), pxY(hy + 4.2f))
        pathB.quadTo(pxX(hx), pxY(hy + 6.4f), pxX(hx + 6.6f), pxY(hy + 4.2f))
        canvas.drawPath(pathB, strokePaint)

        // Style-specific over-helm back plumes / hats
        when (style.id) {
            SkeletonStyleId.EMBER_KNIGHT -> {
                for (si in 0..2) {
                    val pw1 = sin(t * 2.5f - si * 0.7f) * 1.8f + engine.windStrength * 2.8f
                    val pw2 = sin(t * 2.5f - 1.4f - si * 0.7f) * 3.0f + engine.windStrength * 4.2f
                    pathA.reset()
                    pathA.moveTo(pxX(crestX - 0.4f + si * 0.6f), pxY(hy - 7.8f + si * 0.6f))
                    pathA.quadTo(
                        pxX(crestX - 7.0f - pw1), pxY(hy - 9.2f + si * 1.8f),
                        pxX(crestX - 13.5f - pw2 + si * 1.2f), pxY(hy - 1.0f + si * 2.4f),
                    )
                    strokePaint.color = if (si == 0) style.scarfAccent else style.scarfColor
                    strokePaint.strokeWidth = pxS(1.35f - si * 0.20f)
                    canvas.drawPath(pathA, strokePaint)
                }
            }
            SkeletonStyleId.STAR_MAGE -> {
                pathA.reset()
                pathA.moveTo(pxX(hx - 12.2f), pxY(hy - 3.6f))
                pathA.quadTo(pxX(hx - 5.2f), pxY(hy - 9.8f), pxX(hx - 1.5f), pxY(hy - 21.5f))
                pathA.quadTo(pxX(hx + 5.2f), pxY(hy - 9.8f), pxX(hx + 12.2f), pxY(hy - 3.6f))
                pathA.quadTo(pxX(hx), pxY(hy - 6.0f), pxX(hx - 12.2f), pxY(hy - 3.6f))
                pathA.close()
                fillPaint.color = 0xE6060916.toInt()
                canvas.drawPath(pathA, fillPaint)
                strokePaint.color = style.scarfAccent
                strokePaint.strokeWidth = pxS(1.4f)
                canvas.drawPath(pathA, strokePaint)
            }
            SkeletonStyleId.CAMP_COOK -> {
                pathA.reset()
                pathA.moveTo(pxX(hx - 11.0f), pxY(hy - 3.4f))
                pathA.quadTo(pxX(hx), pxY(hy - 7.2f), pxX(hx + 11.0f), pxY(hy - 3.4f))
                pathA.quadTo(pxX(hx), pxY(hy - 2.0f), pxX(hx - 11.0f), pxY(hy - 3.4f))
                pathA.close()
                fillPaint.color = 0xE605070B.toInt()
                canvas.drawPath(pathA, fillPaint)
                strokePaint.color = style.armorTrim
                strokePaint.strokeWidth = pxS(1.3f)
                canvas.drawPath(pathA, strokePaint)
            }
            else -> Unit
        }
    }

    /**
     * Zero-allocation Pixel Pond flowing dual-contour armor limb!
     * Pure #000000 void interior masks back layers cleanly while twin graceful calligraphic
     * curves (+ warm firelight rim) define the sculpted armor without clunky flat fills!
     */
    private fun drawFlowingArmorLimb(
        canvas: Canvas,
        x0: Float, y0: Float,
        x1: Float, y1: Float,
        halfW0: Float, halfW1: Float,
        primaryCol: Int,
        secondaryCol: Int,
        fireRimCol: Int?,
        strokeU: Float = 1.45f,
    ) {
        val dx = x1 - x0
        val dy = y1 - y0
        val len = hypot(dx, dy)
        if (len < 0.5f) return
        val deg = (atan2(dy.toDouble(), dx.toDouble()) * 180.0 / PI).toFloat()

        canvas.save()
        canvas.translate(pxX(x0), pxY(y0))
        canvas.rotate(deg)

        val lPx = pxS(len)
        val w0 = pxS(halfW0)
        val w1 = pxS(halfW1)
        val midW = (w0 + w1) * 0.54f

        // Subtle pure-void interior silhouette so foreground limbs separate cleanly on OLED
        pathA.reset()
        pathA.moveTo(0f, -w0)
        pathA.quadTo(lPx * 0.5f, -midW, lPx, -w1)
        pathA.lineTo(lPx, w1)
        pathA.quadTo(lPx * 0.5f, midW, 0f, w0)
        pathA.close()
        fillPaint.color = 0xE604060A.toInt()
        canvas.drawPath(pathA, fillPaint)

        // Upper / fire-facing graceful calligraphic contour curve
        pathB.reset()
        pathB.moveTo(0f, -w0)
        pathB.quadTo(lPx * 0.5f, -midW, lPx, -w1)
        strokePaint.color = fireRimCol ?: primaryCol
        strokePaint.strokeWidth = pxS(strokeU)
        canvas.drawPath(pathB, strokePaint)

        // Lower parallel shadow contour curve
        pathB.reset()
        pathB.moveTo(0f, w0)
        pathB.quadTo(lPx * 0.5f, midW, lPx, w1)
        strokePaint.color = secondaryCol
        strokePaint.strokeWidth = pxS(strokeU * 0.88f)
        canvas.drawPath(pathB, strokePaint)

        canvas.restore()
    }

    /** True 3/4 side-profile open-void Dark Souls cuirass, glowing ribs, ember-heart & subtle far pauldron peek! */
    private fun drawFlowingTorsoAndArmor(
        canvas: Canvas,
        shX: Float, shY: Float,
        hipX: Float, hipY: Float,
        style: SkeletonStyleDef,
        biome: CampBiomeDef,
        fireFlicker: Float,
        t: Float,
    ) {
        val midX = lerp(shX, hipX, 0.50f)
        val midY = lerp(shY, hipY, 0.50f)
        val fireRim = withAlpha(biome.fireInner, (195 * fireFlicker).toInt().coerceIn(80, 240))

        // 0. Subtle foreshortened Far-Shoulder Pauldron peeking cleanly behind fire-facing upper chest!
        rectF.set(pxX(shX + 2.6f), pxY(shY - 1.2f), pxX(shX + 8.6f), pxY(shY + 4.8f))
        fillPaint.color = 0xE604060A.toInt()
        canvas.drawRoundRect(rectF, pxS(3.0f), pxS(2.8f), fillPaint)
        strokePaint.color = dimColor(style.armorEdge, 0.80f)
        strokePaint.strokeWidth = pxS(1.3f)
        canvas.drawArc(rectF, -70f, 155f, false, strokePaint)
        strokePaint.color = withAlpha(biome.fireInner, (150 * fireFlicker).toInt().coerceIn(55, 200))
        strokePaint.strokeWidth = pxS(1.25f)
        canvas.drawArc(rectF, -45f, 95f, false, strokePaint)

        // 1. Flowing Calligraphic Knight Tabard Lines hanging below waist (3/4 profile)
        strokePaint.color = style.scarfColor
        strokePaint.strokeWidth = pxS(1.25f)
        pathA.reset()
        pathA.moveTo(pxX(hipX - 4.4f), pxY(hipY - 0.4f))
        pathA.quadTo(pxX(hipX - 5.8f), pxY(hipY + 4.0f), pxX(hipX - 5.0f), pxY(hipY + 8.4f))
        canvas.drawPath(pathA, strokePaint)
        strokePaint.color = style.scarfAccent
        pathB.reset()
        pathB.moveTo(pxX(hipX + 4.8f), pxY(hipY - 0.4f))
        pathB.quadTo(pxX(hipX + 6.4f), pxY(hipY + 3.8f), pxX(hipX + 6.0f), pxY(hipY + 8.0f))
        canvas.drawPath(pathB, strokePaint)

        // 2. True 3/4 Side-Profile Sculpted Cuirass Silhouette (straighter back on left, curved convex chest facing fire!)
        pathA.reset()
        pathA.moveTo(pxX(shX - 5.6f), pxY(shY + 1.4f))
        pathA.quadTo(pxX(shX + 0.6f), pxY(shY - 1.2f), pxX(shX + 6.4f), pxY(shY + 1.8f))
        pathA.quadTo(pxX(midX + 7.8f), pxY(midY - 1.2f), pxX(hipX + 5.4f), pxY(hipY - 3.0f))
        pathA.lineTo(pxX(hipX - 4.8f), pxY(hipY - 3.0f))
        pathA.quadTo(pxX(midX - 6.2f), pxY(midY + 0.5f), pxX(shX - 5.6f), pxY(shY + 1.4f))
        pathA.close()
        fillPaint.color = 0xED04060A.toInt()
        canvas.drawPath(pathA, fillPaint)

        // Back/spine armor contour curve (left)
        pathB.reset()
        pathB.moveTo(pxX(shX - 5.6f), pxY(shY + 1.4f))
        pathB.quadTo(pxX(midX - 6.2f), pxY(midY + 0.5f), pxX(hipX - 4.8f), pxY(hipY - 3.0f))
        strokePaint.color = style.armorEdge
        strokePaint.strokeWidth = pxS(1.45f)
        canvas.drawPath(pathB, strokePaint)

        // Fire-facing convex breastplate curve catching warm bonfire glow (right)!
        pathB.reset()
        pathB.moveTo(pxX(shX + 6.4f), pxY(shY + 1.8f))
        pathB.quadTo(pxX(midX + 7.8f), pxY(midY - 1.2f), pxX(hipX + 5.4f), pxY(hipY - 3.0f))
        strokePaint.color = fireRim
        strokePaint.strokeWidth = pxS(1.6f)
        canvas.drawPath(pathB, strokePaint)

        // 3/4 Angled Gorget Collarbone Curve
        pathB.reset()
        pathB.moveTo(pxX(shX - 4.5f), pxY(shY + 1.8f))
        pathB.quadTo(pxX(shX + 1.2f), pxY(shY + 4.8f), pxX(shX + 6.0f), pxY(shY + 2.0f))
        strokePaint.color = style.armorEdge
        strokePaint.strokeWidth = pxS(1.25f)
        canvas.drawPath(pathB, strokePaint)

        // 3. Signature Pixel Pond Flowing Rib Arcs + Pulsing Ember-Heart (shifted gently forward in 3/4 view!)
        val heartPulse = 0.80f + 0.20f * sin(t * 2.4f)
        val heartX = lerp(hipX, shX, 0.56f) + 2.2f
        val heartY = lerp(hipY, shY, 0.56f)
        fillPaint.color = withAlpha(style.heartGlow, (52 * heartPulse).toInt())
        canvas.drawCircle(pxX(heartX), pxY(heartY), pxS(6.4f), fillPaint)
        strokePaint.color = style.bonePrimary
        strokePaint.strokeWidth = pxS(1.3f)
        for (ri in 0..2) {
            val rf = 0.24f + ri * 0.21f
            val rx = lerp(shX, hipX, rf) + 1.8f
            val ry = shY + 5.2f + ri * 3.8f
            val rwL = 4.6f - ri * 0.5f
            val rwR = 4.4f - ri * 0.5f
            pathB.reset()
            pathB.moveTo(pxX(rx - rwL), pxY(ry - 0.8f))
            pathB.quadTo(pxX(rx + 0.8f), pxY(ry + 1.9f), pxX(rx + rwR), pxY(ry - 0.6f))
            canvas.drawPath(pathB, strokePaint)
        }
        // Hollow glowing soul-ember heart core
        fillPaint.color = withAlpha(style.heartGlow, (235 * heartPulse).toInt())
        canvas.drawCircle(pxX(heartX), pxY(heartY), pxS(2.0f * heartPulse), fillPaint)
        fillPaint.color = Color.WHITE
        canvas.drawCircle(pxX(heartX), pxY(heartY), pxS(0.80f * heartPulse), fillPaint)

        // Flowing diagonal bandolier strap across 3/4 chest
        strokePaint.color = withAlpha(style.armorTrim, 170)
        strokePaint.strokeWidth = pxS(1.15f)
        canvas.drawLine(pxX(shX - 3.6f), pxY(shY + 2.8f), pxX(hipX + 4.8f), pxY(hipY - 3.6f), strokePaint)

        // 4. Crisp Open-Line Waist Belt + 3/4 Brass Buckle + Scalloped Hip Tasset Arcs
        strokePaint.color = style.armorEdge
        strokePaint.strokeWidth = pxS(1.2f)
        canvas.drawLine(pxX(hipX - 5.4f), pxY(hipY - 3.4f), pxX(hipX + 5.8f), pxY(hipY - 3.4f), strokePaint)
        canvas.drawLine(pxX(hipX - 5.2f), pxY(hipY - 0.6f), pxX(hipX + 5.6f), pxY(hipY - 0.6f), strokePaint)
        rectF.set(pxX(hipX + 1.2f), pxY(hipY - 4.0f), pxX(hipX + 4.6f), pxY(hipY - 0.1f))
        fillPaint.color = 0xFF04060A.toInt()
        canvas.drawRoundRect(rectF, pxS(1.0f), pxS(1.0f), fillPaint)
        strokePaint.color = style.armorTrim
        strokePaint.strokeWidth = pxS(1.25f)
        canvas.drawRoundRect(rectF, pxS(1.0f), pxS(1.0f), strokePaint)

        strokePaint.color = style.armorEdge
        strokePaint.strokeWidth = pxS(1.15f)
        pathA.reset()
        pathA.moveTo(pxX(hipX - 5.6f), pxY(hipY - 0.3f))
        pathA.quadTo(pxX(hipX - 6.0f), pxY(hipY + 3.8f), pxX(hipX - 1.8f), pxY(hipY + 4.4f))
        canvas.drawPath(pathA, strokePaint)
        strokePaint.color = fireRim
        pathB.reset()
        pathB.moveTo(pxX(hipX + 2.4f), pxY(hipY + 4.4f))
        pathB.quadTo(pxX(hipX + 6.4f), pxY(hipY + 3.8f), pxX(hipX + 6.0f), pxY(hipY - 0.3f))
        canvas.drawPath(pathB, strokePaint)
    }

    /** ONE sculpted layered fluted Dark Souls near-pauldron capping the viewer-side shoulder joint cleanly! */
    private fun drawFlowingNearPauldron(
        canvas: Canvas,
        px: Float,
        py: Float,
        style: SkeletonStyleDef,
        biome: CampBiomeDef,
        fireFlicker: Float,
    ) {
        val fireRim = withAlpha(biome.fireInner, (180 * fireFlicker).toInt().coerceIn(65, 225))
        // Open-void sculpted shoulder dome overlapping top of near arm cleanly
        rectF.set(pxX(px - 4.8f), pxY(py - 3.4f), pxX(px + 4.8f), pxY(py + 4.2f))
        fillPaint.color = 0xED04060A.toInt()
        canvas.drawRoundRect(rectF, pxS(4.2f), pxS(3.8f), fillPaint)
        // Upper fluted pauldron crown arc
        strokePaint.color = style.armorEdge
        strokePaint.strokeWidth = pxS(1.5f)
        canvas.drawArc(rectF, 155f, 175f, false, strokePaint)
        // Subtle warm firelight highlight on forward edge of near pauldron
        strokePaint.color = fireRim
        strokePaint.strokeWidth = pxS(1.45f)
        canvas.drawArc(rectF, -35f, 75f, false, strokePaint)
        // Layered lower scalloped pauldron lame curve
        strokePaint.color = style.armorTrim
        strokePaint.strokeWidth = pxS(1.15f)
        pathA.reset()
        pathA.moveTo(pxX(px - 4.4f), pxY(py + 2.2f))
        pathA.quadTo(pxX(px), pxY(py + 4.8f), pxX(px + 4.4f), pxY(py + 2.0f))
        canvas.drawPath(pathA, strokePaint)
        // Second upper fluted lame ridge
        strokePaint.color = dimColor(style.armorEdge, 0.85f)
        strokePaint.strokeWidth = pxS(1.05f)
        pathB.reset()
        pathB.moveTo(pxX(px - 3.6f), pxY(py - 0.4f))
        pathB.quadTo(pxX(px), pxY(py + 1.8f), pxX(px + 3.6f), pxY(py - 0.6f))
        canvas.drawPath(pathB, strokePaint)
    }

    /** Proportional Pixel Pond flowing line-art armored arm: rerebrace, elbow arc, flared vambrace & gauntlet! */
    private fun drawFlowingArmAndGauntlet(
        canvas: Canvas,
        sx: Float, sy: Float,
        ex: Float, ey: Float,
        hx: Float, hy: Float,
        style: SkeletonStyleDef,
        biome: CampBiomeDef,
        fireFlicker: Float,
        isFront: Boolean,
        openFingers: Boolean,
    ) {
        val dimF = if (isFront) 1f else 0.70f
        val edgeCol = dimColor(style.armorEdge, dimF)
        val dimEdge = dimColor(style.armorEdge, dimF * 0.60f)
        val trimCol = dimColor(style.armorTrim, dimF)
        val fireRim = if (isFront) withAlpha(biome.fireInner, (185 * fireFlicker).toInt().coerceIn(70, 235)) else null

        // 1. Upper arm (rerebrace dual flowing contours)
        drawFlowingArmorLimb(canvas, sx, sy, ex, ey, 2.2f, 1.8f, edgeCol, dimEdge, fireRim, 1.3f)

        // 2. Forearm flared steel vambrace (gracefully widens toward the gauntlet cuff!)
        val wristX = lerp(ex, hx, 0.82f)
        val wristY = lerp(ey, hy, 0.82f)
        drawFlowingArmorLimb(canvas, ex, ey, wristX, wristY, 1.9f, 2.6f, edgeCol, dimEdge, fireRim, 1.35f)

        // Flowing scalloped elbow-couter ring
        fillPaint.color = 0xE604060A.toInt()
        canvas.drawCircle(pxX(ex), pxY(ey), pxS(if (isFront) 2.25f else 1.95f), fillPaint)
        strokePaint.color = fireRim ?: edgeCol
        strokePaint.strokeWidth = pxS(1.25f)
        canvas.drawCircle(pxX(ex), pxY(ey), pxS(if (isFront) 2.25f else 1.95f), strokePaint)

        // Expressive Proportional Flowing Line-Art Gauntlet Hand (flared cuff + thumb + articulated fingers!)
        val fDeg = (atan2((hy - ey).toDouble(), (hx - ex).toDouble()) * 180.0 / PI).toFloat()
        canvas.save()
        canvas.translate(pxX(hx), pxY(hy))
        canvas.rotate(fDeg)

        rectF.set(pxS(-2.5f), pxS(-2.5f), pxS(3.0f), pxS(2.5f))
        fillPaint.color = 0xE604060A.toInt()
        canvas.drawRoundRect(rectF, pxS(1.6f), pxS(1.6f), fillPaint)

        // Flared gauntlet wrist cuff ring arc (brass trim)
        strokePaint.color = trimCol
        strokePaint.strokeWidth = pxS(1.25f)
        pathA.reset()
        pathA.moveTo(pxS(-2.6f), pxS(-3.0f))
        pathA.quadTo(pxS(-1.4f), 0f, pxS(-2.6f), pxS(3.0f))
        canvas.drawPath(pathA, strokePaint)

        // Open-line hand contour & knuckle ridge
        strokePaint.color = fireRim ?: edgeCol
        strokePaint.strokeWidth = pxS(1.3f)
        pathA.reset()
        pathA.moveTo(pxS(-1.9f), pxS(-2.2f))
        pathA.quadTo(pxS(0.6f), pxS(-2.6f), pxS(2.4f), pxS(-1.7f))
        canvas.drawPath(pathA, strokePaint)
        strokePaint.color = dimEdge
        pathB.reset()
        pathB.moveTo(pxS(-1.9f), pxS(2.2f))
        pathB.quadTo(pxS(0.6f), pxS(2.5f), pxS(2.2f), pxS(1.7f))
        canvas.drawPath(pathB, strokePaint)

        // Graceful curved articulated thumb stroke
        strokePaint.color = fireRim ?: edgeCol
        strokePaint.strokeWidth = pxS(1.2f)
        pathA.reset()
        pathA.moveTo(pxS(-0.1f), pxS(-2.0f))
        pathA.quadTo(pxS(1.3f), pxS(-4.2f), pxS(3.0f), pxS(-3.3f))
        canvas.drawPath(pathA, strokePaint)

        // 2 expressive flowing finger curves
        val fReach = if (openFingers) 5.0f else 3.7f
        val fSpread = if (openFingers) 1.25f else 0.55f
        strokePaint.color = edgeCol
        strokePaint.strokeWidth = pxS(1.15f)
        pathA.reset()
        pathA.moveTo(pxS(1.9f), pxS(-1.1f))
        pathA.quadTo(pxS(3.5f), pxS(-1.1f - fSpread * 0.5f), pxS(fReach), pxS(-0.6f - fSpread * 0.35f))
        canvas.drawPath(pathA, strokePaint)
        pathB.reset()
        pathB.moveTo(pxS(1.8f), pxS(1.1f))
        pathB.quadTo(pxS(3.3f), pxS(1.3f + fSpread * 0.4f), pxS(fReach - 0.5f), pxS(1.1f + fSpread * 0.3f))
        canvas.drawPath(pathB, strokePaint)

        canvas.restore()
    }

    /** Proportional Pixel Pond flowing line-art armored leg: cuisse, hollow diamond poleyn, greave & sabaton boot! */
    private fun drawFlowingLegAndBoot(
        canvas: Canvas,
        hipX: Float, hipY: Float,
        kx: Float, ky: Float,
        fx: Float, fy: Float,
        style: SkeletonStyleDef,
        biome: CampBiomeDef,
        fireFlicker: Float,
        isFront: Boolean,
        toeUp: Boolean,
    ) {
        val dimF = if (isFront) 1f else 0.70f
        val edgeCol = dimColor(style.armorEdge, dimF)
        val dimEdge = dimColor(style.armorEdge, dimF * 0.60f)
        val trimCol = dimColor(style.armorTrim, dimF)
        val fireRim = if (isFront) withAlpha(biome.fireInner, (185 * fireFlicker).toInt().coerceIn(70, 235)) else null

        // 1. Armored thigh cuisse (flowing dual contours)
        drawFlowingArmorLimb(canvas, hipX, hipY, kx, ky, 2.8f, 2.2f, edgeCol, dimEdge, fireRim, 1.35f)

        // 2. Shin greave & tall cuffed knight boot shaft (flowing dual contours)
        drawFlowingArmorLimb(canvas, kx, ky, fx, fy, 2.35f, 2.1f, edgeCol, dimEdge, fireRim, 1.35f)

        // Flowing scalloped folded leather boot cuff arc below knee
        val cuffX = lerp(kx, fx, 0.25f)
        val cuffY = lerp(ky, fy, 0.25f)
        strokePaint.color = trimCol
        strokePaint.strokeWidth = pxS(1.25f)
        pathA.reset()
        pathA.moveTo(pxX(cuffX - 3.0f), pxY(cuffY - 0.3f))
        pathA.quadTo(pxX(cuffX + 0.1f), pxY(cuffY + 1.6f), pxX(cuffX + 3.1f), pxY(cuffY - 0.3f))
        canvas.drawPath(pathA, strokePaint)

        // 3. Crisp Hollow Diamond Steel Knee Poleyn
        pathA.reset()
        pathA.moveTo(pxX(kx), pxY(ky - 3.1f))
        pathA.lineTo(pxX(kx + 3.3f), pxY(ky))
        pathA.lineTo(pxX(kx), pxY(ky + 3.1f))
        pathA.lineTo(pxX(kx - 2.7f), pxY(ky))
        pathA.close()
        fillPaint.color = 0xE604060A.toInt()
        canvas.drawPath(pathA, fillPaint)
        strokePaint.color = fireRim ?: edgeCol
        strokePaint.strokeWidth = pxS(1.25f)
        canvas.drawPath(pathA, strokePaint)

        // 4. Sculpted Proportional Open-Void Knight Sabaton Boot in Flowing Line Art!
        canvas.save()
        if (toeUp) {
            canvas.rotate(-34f, pxX(fx), pxY(fy))
        }
        pathA.reset()
        pathA.moveTo(pxX(fx - 2.8f), pxY(fy - 2.2f))
        pathA.lineTo(pxX(fx + 2.2f), pxY(fy - 1.9f))
        pathA.quadTo(pxX(fx + 7.2f), pxY(fy - 1.1f), pxX(fx + 8.5f), pxY(fy + 1.2f))
        pathA.lineTo(pxX(fx + 8.2f), pxY(fy + 3.2f))
        pathA.lineTo(pxX(fx - 3.0f), pxY(fy + 3.2f))
        pathA.close()
        fillPaint.color = 0xED04060A.toInt()
        canvas.drawPath(pathA, fillPaint)

        // Flowing upper instep + sabaton toe-cap curve catching warm firelight!
        strokePaint.color = fireRim ?: edgeCol
        strokePaint.strokeWidth = pxS(1.4f)
        pathB.reset()
        pathB.moveTo(pxX(fx + 1.9f), pxY(fy - 1.9f))
        pathB.quadTo(pxX(fx + 7.2f), pxY(fy - 1.1f), pxX(fx + 8.5f), pxY(fy + 1.4f))
        pathB.lineTo(pxX(fx + 8.2f), pxY(fy + 3.2f))
        canvas.drawPath(pathB, strokePaint)

        // Heel back & sturdy sole contour line
        strokePaint.color = edgeCol
        strokePaint.strokeWidth = pxS(1.3f)
        pathB.reset()
        pathB.moveTo(pxX(fx - 2.8f), pxY(fy - 2.0f))
        pathB.lineTo(pxX(fx - 3.0f), pxY(fy + 3.7f))
        pathB.lineTo(pxX(fx + 0.3f), pxY(fy + 3.7f))
        pathB.lineTo(pxX(fx + 1.1f), pxY(fy + 3.2f))
        pathB.lineTo(pxX(fx + 8.2f), pxY(fy + 3.2f))
        canvas.drawPath(pathB, strokePaint)

        // Delicate articulated sabaton toe-lame accent arc
        strokePaint.color = trimCol
        strokePaint.strokeWidth = pxS(0.95f)
        pathB.reset()
        pathB.moveTo(pxX(fx + 3.8f), pxY(fy - 1.4f))
        pathB.quadTo(pxX(fx + 5.0f), pxY(fy + 0.8f), pxX(fx + 4.1f), pxY(fy + 2.9f))
        canvas.drawPath(pathB, strokePaint)

        canvas.restore()
    }

    /**
     * Iconic Dark Souls Fluted Knight Helmet in True 3/4 Side-Profile Facing Right (+X) Toward Bonfire!
     * Pure Pixel Pond open-void calligraphic curves: rounded nape left, arched fluted crest,
     * pointed angular visor prow jutting forward-right into the firelight, sloped bevor chin-guard,
     * asymmetric 3/4 visor slit, and Pixel Pond luminous hollow-ring eyes (near full + far foreshortened)!
     */
    private fun drawFlowingDarkSoulsHelmet(
        canvas: Canvas,
        engine: CampfireEngine,
        hx: Float,
        hy: Float,
        style: SkeletonStyleDef,
        biome: CampBiomeDef,
        t: Float,
    ) {
        val fireRim = withAlpha(biome.fireInner, (205 * engine.fireFlicker).toInt().coerceIn(85, 245))

        // 1. Style-Specific Flowing Calligraphic Plumes / 3/4 Antlers / Swept Frost Crown (behind helm)
        when (style.id) {
            SkeletonStyleId.EMBER_KNIGHT -> {
                // 3 Flowing Wave-Animated Calligraphic Knight Plume Strands streaming back-left from crown!
                for (si in 0..2) {
                    val pWave1 = sin(t * 2.8f - si * 0.7f) * 1.8f + engine.windStrength * 3.0f
                    val pWave2 = sin(t * 2.8f - 1.4f - si * 0.7f) * 3.0f + engine.windStrength * 4.4f
                    pathA.reset()
                    pathA.moveTo(pxX(hx - 1.8f + si * 0.9f), pxY(hy - 9.2f + si * 0.6f))
                    pathA.quadTo(
                        pxX(hx - 10.5f - pWave1), pxY(hy - 14.2f + si * 1.8f),
                        pxX(hx - 17.5f - pWave2 + si * 1.5f), pxY(hy - 4.0f + si * 2.4f),
                    )
                    strokePaint.color = if (si == 0) style.scarfAccent else style.scarfColor
                    strokePaint.strokeWidth = pxS(1.45f - si * 0.22f)
                    canvas.drawPath(pathA, strokePaint)
                }
            }
            SkeletonStyleId.MOSS_DRUID -> {
                // Asymmetric 3/4 Curved Line-Art Stag Antlers with Glowing Emerald Tip Rings!
                strokePaint.color = dimColor(style.armorEdge, 0.78f)
                strokePaint.strokeWidth = pxS(1.25f)
                // Far antler peeking forward-up
                pathB.reset()
                pathB.moveTo(pxX(hx + 2.8f), pxY(hy - 7.8f))
                pathB.quadTo(pxX(hx + 6.8f), pxY(hy - 12.2f), pxX(hx + 7.4f), pxY(hy - 17.0f))
                canvas.drawPath(pathB, strokePaint)
                canvas.drawLine(pxX(hx + 5.6f), pxY(hy - 12.6f), pxX(hx + 3.0f), pxY(hy - 15.8f), strokePaint)
                // Near antler sweeping boldly back-up
                strokePaint.color = style.armorEdge
                strokePaint.strokeWidth = pxS(1.4f)
                pathA.reset()
                pathA.moveTo(pxX(hx - 2.6f), pxY(hy - 7.8f))
                pathA.quadTo(pxX(hx - 7.6f), pxY(hy - 12.0f), pxX(hx - 8.6f), pxY(hy - 17.4f))
                canvas.drawPath(pathA, strokePaint)
                canvas.drawLine(pxX(hx - 6.4f), pxY(hy - 12.4f), pxX(hx - 3.6f), pxY(hy - 16.0f), strokePaint)
                strokePaint.color = style.hatAccent
                strokePaint.strokeWidth = pxS(1.1f)
                canvas.drawCircle(pxX(hx - 8.6f), pxY(hy - 17.4f), pxS(1.45f), strokePaint)
                canvas.drawCircle(pxX(hx + 7.4f), pxY(hy - 17.0f), pxS(1.35f), strokePaint)
            }
            SkeletonStyleId.FROST_NOMAD -> {
                // Swept-Back 3/4 Luminous Spiked Boreal Frost-Crown!
                pathA.reset()
                pathA.moveTo(pxX(hx - 6.4f), pxY(hy - 5.0f))
                pathA.lineTo(pxX(hx - 8.8f), pxY(hy - 12.6f))
                pathA.lineTo(pxX(hx - 3.2f), pxY(hy - 9.0f))
                pathA.lineTo(pxX(hx - 0.8f), pxY(hy - 15.8f))
                pathA.lineTo(pxX(hx + 3.0f), pxY(hy - 9.4f))
                pathA.lineTo(pxX(hx + 7.2f), pxY(hy - 13.0f))
                pathA.lineTo(pxX(hx + 6.4f), pxY(hy - 6.0f))
                strokePaint.color = style.armorEdge
                strokePaint.strokeWidth = pxS(1.35f)
                canvas.drawPath(pathA, strokePaint)
            }
            else -> Unit
        }

        // 2. True 3/4 Side-Profile Dark Souls Armet / Close-Helm Silhouette (facing RIGHT +X!)
        // Rounded curved nape on left (-7.4u) -> high crown (-9.2u) -> pointed visor prow right (+9.6u) -> sloped bevor chin!
        pathA.reset()
        pathA.moveTo(pxX(hx - 4.8f), pxY(hy + 8.4f))                  // Nape / neck guard base
        pathA.quadTo(pxX(hx - 8.0f), pxY(hy + 2.2f), pxX(hx - 6.8f), pxY(hy - 5.2f))  // Rounded back of skull
        pathA.quadTo(pxX(hx - 4.6f), pxY(hy - 9.6f), pxX(hx + 0.6f), pxY(hy - 9.4f))  // Sweeping crown
        pathA.quadTo(pxX(hx + 6.2f), pxY(hy - 8.8f), pxX(hx + 7.4f), pxY(hy - 4.2f))  // Forehead brow
        pathA.lineTo(pxX(hx + 9.6f), pxY(hy - 0.2f))                  // Iconic Dark Souls pointed visor prow!
        pathA.lineTo(pxX(hx + 6.8f), pxY(hy + 6.4f))                  // Sloped armored bevor chin-guard
        pathA.lineTo(pxX(hx + 1.8f), pxY(hy + 9.0f))                  // Throat gorget join
        pathA.close()

        fillPaint.color = 0xF204060A.toInt()
        canvas.drawPath(pathA, fillPaint)
        strokePaint.color = style.armorEdge
        strokePaint.strokeWidth = pxS(1.5f)
        canvas.drawPath(pathA, strokePaint)

        // Sweeping 3/4 Fluted Crown Crest Ridge arcing over top toward brow
        strokePaint.color = style.bonePrimary
        strokePaint.strokeWidth = pxS(1.25f)
        pathB.reset()
        pathB.moveTo(pxX(hx - 4.4f), pxY(hy - 8.8f))
        pathB.quadTo(pxX(hx + 1.4f), pxY(hy - 10.6f), pxX(hx + 6.8f), pxY(hy - 5.4f))
        canvas.drawPath(pathB, strokePaint)

        // Warm Dynamic Firelight Rim Highlight along Forward Visor Prow & Sloped Bevor!
        strokePaint.color = fireRim
        strokePaint.strokeWidth = pxS(1.65f)
        pathB.reset()
        pathB.moveTo(pxX(hx + 6.2f), pxY(hy - 6.6f))
        pathB.lineTo(pxX(hx + 7.4f), pxY(hy - 4.2f))
        pathB.lineTo(pxX(hx + 9.6f), pxY(hy - 0.2f))
        pathB.lineTo(pxX(hx + 6.8f), pxY(hy + 6.4f))
        canvas.drawPath(pathB, strokePaint)

        // 3. Asymmetric 3/4 Dark Souls Visor Brow, Bevor Cheek-Guard & Breather Slits!
        // Upper angular visor brow sweeping from near temple forward to pointed prow
        strokePaint.color = style.armorTrim
        strokePaint.strokeWidth = pxS(1.3f)
        pathA.reset()
        pathA.moveTo(pxX(hx - 2.6f), pxY(hy - 3.4f))
        pathA.quadTo(pxX(hx + 3.4f), pxY(hy - 3.8f), pxX(hx + 8.6f), pxY(hy - 1.6f))
        canvas.drawPath(pathA, strokePaint)

        // Lower visor bevor rim + near cheek-hinge contour (angled in true 3/4 view!)
        strokePaint.color = dimColor(style.armorEdge, 0.82f)
        strokePaint.strokeWidth = pxS(1.15f)
        pathB.reset()
        pathB.moveTo(pxX(hx - 2.4f), pxY(hy + 2.4f))
        pathB.lineTo(pxX(hx + 8.6f), pxY(hy + 1.8f))
        canvas.drawPath(pathB, strokePaint)
        // Subtle vertical visor hinge / cheek-guard line on viewer side
        pathB.reset()
        pathB.moveTo(pxX(hx - 2.6f), pxY(hy - 3.4f))
        pathB.quadTo(pxX(hx - 3.4f), pxY(hy + 1.5f), pxX(hx - 1.8f), pxY(hy + 7.8f))
        canvas.drawPath(pathB, strokePaint)

        // Delicate knight breather ticks on near cheek-plate
        strokePaint.color = withAlpha(style.armorTrim, 175)
        strokePaint.strokeWidth = pxS(0.95f)
        canvas.drawLine(pxX(hx + 1.4f), pxY(hy + 4.4f), pxX(hx + 4.4f), pxY(hy + 4.2f), strokePaint)
        canvas.drawLine(pxX(hx + 1.2f), pxY(hy + 6.3f), pxX(hx + 3.8f), pxY(hy + 6.1f), strokePaint)

        // 4. Expressive Luminous Soul-Ember Eyes in True 3/4 Perspective (Continuous Blink + Mood Expressions!)
        val lxOff = engine.eyeLookX * 1.45f
        val lyOff = engine.eyeLookY * 1.05f
        val sockNear = hx + 1.9f
        val sockFar = hx + 6.1f
        val sockY = hy - 0.7f
        val eyeNearX = (sockNear + lxOff * 0.65f).coerceIn(hx - 0.8f, hx + 4.2f)
        val eyeFarX = (sockFar + lxOff * 0.45f).coerceIn(hx + 4.5f, hx + 7.6f)
        val eyeY = sockY + lyOff * 0.55f
        val openY = (1f - engine.heroBlink).coerceIn(0.06f, 1f)
        val expr = engine.eyeExpression
        val eyeRxNear = 1.90f
        val eyeRxFar = 1.25f

        // Soft soul-ember ambient glow softly breathing with eye openness
        val haloAlpha = (38f + 22f * openY).toInt().coerceIn(18, 66)
        fillPaint.color = withAlpha(style.eyeGlow, haloAlpha)
        canvas.drawCircle(pxX(eyeNearX), pxY(eyeY), pxS(3.45f), fillPaint)
        canvas.drawCircle(pxX(eyeFarX), pxY(eyeY), pxS(2.75f), fillPaint)

        when {
            openY <= 0.17f -> {
                // Soft curved closed-lid arc (gently upturned if content, relaxed curve if resting/blinking)
                val lidCurve = if (expr > 0.25f) -0.95f else 0.55f
                strokePaint.color = style.eyeGlow
                strokePaint.strokeWidth = pxS(1.45f)
                pathA.reset()
                pathA.moveTo(pxX(eyeNearX - eyeRxNear), pxY(eyeY + 0.1f))
                pathA.quadTo(pxX(eyeNearX), pxY(eyeY + lidCurve), pxX(eyeNearX + eyeRxNear), pxY(eyeY + 0.1f))
                canvas.drawPath(pathA, strokePaint)
                strokePaint.strokeWidth = pxS(1.25f)
                pathB.reset()
                pathB.moveTo(pxX(eyeFarX - eyeRxFar), pxY(eyeY + 0.1f))
                pathB.quadTo(pxX(eyeFarX), pxY(eyeY + lidCurve * 0.8f), pxX(eyeFarX + eyeRxFar), pxY(eyeY + 0.1f))
                canvas.drawPath(pathB, strokePaint)
            }
            expr > 0.42f -> {
                // Warm joyful upturned crescent smile eyes (harp, wave, cozy ale sip, warming hands!)
                val archH = (1.55f * openY).coerceAtLeast(0.65f)
                strokePaint.color = style.eyeGlow
                strokePaint.strokeWidth = pxS(1.65f)
                pathA.reset()
                pathA.moveTo(pxX(eyeNearX - eyeRxNear), pxY(eyeY + 0.45f))
                pathA.quadTo(pxX(eyeNearX), pxY(eyeY - archH), pxX(eyeNearX + eyeRxNear), pxY(eyeY + 0.45f))
                canvas.drawPath(pathA, strokePaint)
                strokePaint.strokeWidth = pxS(1.40f)
                pathB.reset()
                pathB.moveTo(pxX(eyeFarX - eyeRxFar), pxY(eyeY + 0.45f))
                pathB.quadTo(pxX(eyeFarX), pxY(eyeY - archH * 0.90f), pxX(eyeFarX + eyeRxFar), pxY(eyeY + 0.45f))
                canvas.drawPath(pathB, strokePaint)
                // Delicate starlight sparkle tucked at crescent peak
                fillPaint.color = withAlpha(Color.WHITE, (220f * openY).toInt().coerceIn(0, 255))
                canvas.drawCircle(pxX(eyeNearX - 0.35f), pxY(eyeY - archH * 0.48f), pxS(0.48f), fillPaint)
                canvas.drawCircle(pxX(eyeFarX - 0.20f), pxY(eyeY - archH * 0.42f), pxS(0.38f), fillPaint)
            }
            else -> {
                // Tapered Almond Luminous Soul-Ember Eyes with continuous blink squash & sleepy-lid droop!
                val sleepy = (-expr).coerceIn(0f, 1f)
                val ry = (1.68f * openY * (1f - sleepy * 0.35f)).coerceAtLeast(0.30f)
                val topLift = ry * (1.28f - sleepy * 0.45f)
                val botDrop = ry * 1.12f

                // Near eye: luminous tapered soul-ember almond + subtle inner ember fill
                pathA.reset()
                pathA.moveTo(pxX(eyeNearX - eyeRxNear), pxY(eyeY))
                pathA.quadTo(pxX(eyeNearX), pxY(eyeY - topLift), pxX(eyeNearX + eyeRxNear), pxY(eyeY))
                pathA.quadTo(pxX(eyeNearX), pxY(eyeY + botDrop), pxX(eyeNearX - eyeRxNear), pxY(eyeY))
                pathA.close()
                fillPaint.color = withAlpha(style.eyeGlow, (95f * openY).toInt().coerceIn(25, 110))
                canvas.drawPath(pathA, fillPaint)
                strokePaint.color = style.eyeGlow
                strokePaint.strokeWidth = pxS(1.30f)
                canvas.drawPath(pathA, strokePaint)

                // Far eye: foreshortened luminous almond matching true 3/4 depth!
                pathB.reset()
                pathB.moveTo(pxX(eyeFarX - eyeRxFar), pxY(eyeY))
                pathB.quadTo(pxX(eyeFarX), pxY(eyeY - topLift * 0.92f), pxX(eyeFarX + eyeRxFar), pxY(eyeY))
                pathB.quadTo(pxX(eyeFarX), pxY(eyeY + botDrop * 0.92f), pxX(eyeFarX - eyeRxFar), pxY(eyeY))
                pathB.close()
                canvas.drawPath(pathB, fillPaint)
                strokePaint.strokeWidth = pxS(1.18f)
                canvas.drawPath(pathB, strokePaint)

                // Crisp starlight glint dots that dim gently as lids close
                if (openY > 0.30f) {
                    val glintAlpha = (((openY - 0.30f) / 0.70f) * 245f).toInt().coerceIn(0, 245)
                    fillPaint.color = withAlpha(Color.WHITE, glintAlpha)
                    canvas.drawCircle(pxX(eyeNearX - 0.38f), pxY(eyeY - ry * 0.28f), pxS(0.54f), fillPaint)
                    canvas.drawCircle(pxX(eyeFarX - 0.22f), pxY(eyeY - ry * 0.25f), pxS(0.42f), fillPaint)
                }
            }
        }

        // 5. Over-Helm Style Silhouettes in True 3/4 Flowing Line Art (Astral Watcher / Hearth Sentinel)
        when (style.id) {
            SkeletonStyleId.STAR_MAGE -> {
                // Iconic Dark Souls Abyss-Watcher Flowing 3/4 Pointed Hat Silhouette!
                pathA.reset()
                pathA.moveTo(pxX(hx - 13.0f), pxY(hy - 4.0f))
                pathA.quadTo(pxX(hx - 5.8f), pxY(hy - 10.6f), pxX(hx - 3.0f), pxY(hy - 23.0f))
                pathA.quadTo(pxX(hx + 5.2f), pxY(hy - 11.2f), pxX(hx + 12.8f), pxY(hy - 4.4f))
                pathA.quadTo(pxX(hx + 0.5f), pxY(hy - 6.8f), pxX(hx - 13.0f), pxY(hy - 4.0f))
                pathA.close()
                fillPaint.color = 0xE6060916.toInt()
                canvas.drawPath(pathA, fillPaint)
                strokePaint.color = style.scarfAccent
                strokePaint.strokeWidth = pxS(1.45f)
                canvas.drawPath(pathA, strokePaint)
                strokePaint.color = style.armorTrim
                strokePaint.strokeWidth = pxS(1.1f)
                canvas.drawLine(pxX(hx - 8.0f), pxY(hy - 6.5f), pxX(hx + 8.4f), pxY(hy - 6.5f), strokePaint)
            }
            SkeletonStyleId.CAMP_COOK -> {
                // Sleek 3/4 Curved Medieval Kettle-Helm Brim Line Art!
                pathA.reset()
                pathA.moveTo(pxX(hx - 11.5f), pxY(hy - 3.6f))
                pathA.quadTo(pxX(hx + 0.6f), pxY(hy - 7.8f), pxX(hx + 12.2f), pxY(hy - 3.6f))
                pathA.quadTo(pxX(hx + 0.6f), pxY(hy - 2.2f), pxX(hx - 11.5f), pxY(hy - 3.6f))
                pathA.close()
                fillPaint.color = 0xE605070B.toInt()
                canvas.drawPath(pathA, fillPaint)
                strokePaint.color = style.armorTrim
                strokePaint.strokeWidth = pxS(1.35f)
                canvas.drawPath(pathA, strokePaint)
            }
            else -> Unit
        }
    }

    /** Smoothly blended proportional open-line luminous activity props anchored to Marrow's gauntleted hands! */
    private fun drawActivityPropsAndDrips(
        canvas: Canvas,
        engine: CampfireEngine,
        lHx: Float, lHy: Float,
        rHx: Float, rHy: Float,
        t: Float,
    ) {
        for (dr in engine.ribDrips) {
            if (!dr.active) continue
            fillPaint.color = if (dr.isFoam) 0xE6FFF8EA.toInt() else 0xE6F2A638.toInt()
            canvas.drawCircle(pxX(dr.x), pxY(dr.y), pxS(if (dr.isFoam) 1.6f else 1.4f), fillPaint)
        }

        val pb = engine.propBlend
        if (pb <= 0.03f) return
        val propScale = 0.48f + 0.36f * pb
        val aMul = (pb * 255f).toInt().coerceIn(0, 255)

        // Smooth physical carry-in-hand blend: during STOWING/EQUIPPING props physically ride in Marrow's near gauntlet to/from his backpack!
        val carryInHand = when (engine.activityStage) {
            ActivityStage.STOWING -> (engine.stageProgress / 0.22f).coerceIn(0f, 1f)
            ActivityStage.EQUIPPING -> (1f - ((engine.stageProgress - 0.68f) / 0.32f).coerceIn(0f, 1f))
            else -> 0f
        }

        when (engine.heroPose) {
            SkeletonPose.DRINK_BEER -> {
                val mugX = rHx + 2.0f * (1f - carryInHand * 0.6f)
                val mugY = rHy - 1.2f
                val carryTilt = if (engine.activityStage == ActivityStage.STOWING) -14f * carryInHand else if (engine.activityStage == ActivityStage.EQUIPPING) 12f * carryInHand else 0f
                canvas.save()
                canvas.translate(pxX(mugX), pxY(mugY))
                canvas.scale(propScale, propScale)
                canvas.rotate(-engine.beerLiftBlend * 34f + carryTilt)

                // Open-void glass/amber luminous tankard (echoes Pixel Pond's floating bottle!)
                strokePaint.color = withAlpha(0xFFFFD48C.toInt(), aMul)
                strokePaint.strokeWidth = pxS(1.65f)
                rectF.set(pxS(2.8f), pxS(-3.2f), pxS(7.8f), pxS(3.5f))
                canvas.drawArc(rectF, -80f, 160f, false, strokePaint)
                rectF.set(pxS(-4.6f), pxS(-5.8f), pxS(4.6f), pxS(5.8f))
                fillPaint.color = withAlpha(0xFF06080B.toInt(), (aMul * 0.9f).toInt())
                canvas.drawRoundRect(rectF, pxS(1.8f), pxS(1.8f), fillPaint)
                // Translucent glowing amber ale level inside
                fillPaint.color = withAlpha(0xFFE0922C.toInt(), (aMul * 0.42f).toInt())
                rectF.set(pxS(-3.8f), pxS(-2.2f), pxS(3.8f), pxS(5.0f))
                canvas.drawRoundRect(rectF, pxS(1.2f), pxS(1.2f), fillPaint)
                rectF.set(pxS(-4.6f), pxS(-5.8f), pxS(4.6f), pxS(5.8f))
                strokePaint.color = withAlpha(0xFFFFE4AE.toInt(), aMul)
                strokePaint.strokeWidth = pxS(1.5f)
                canvas.drawRoundRect(rectF, pxS(1.8f), pxS(1.8f), strokePaint)
                // Crisp curved ivory foam crown arc
                strokePaint.color = withAlpha(0xFFFFFAF0.toInt(), aMul)
                strokePaint.strokeWidth = pxS(1.7f)
                pathA.reset()
                pathA.moveTo(pxS(-4.4f), pxS(-5.6f))
                pathA.quadTo(pxS(-1.8f), pxS(-9.0f), pxS(0.4f), pxS(-7.2f))
                pathA.quadTo(pxS(2.6f), pxS(-9.4f), pxS(4.4f), pxS(-5.6f))
                canvas.drawPath(pathA, strokePaint)

                canvas.restore()
            }
            SkeletonPose.READ_BOOK -> {
                // True 3/4 isometric open adventurer tome tilted up-left squarely toward Marrow's visor!
                // Far hand cradles the diagonal leather spine underneath; near hand lifts the right page over the spine to the left!
                val restX = lHx + 1.0f
                val restY = lHy - 4.2f
                val bookX = lerp(restX, rHx + 1.0f, carryInHand)
                val bookY = lerp(restY, rHy - 1.0f, carryInHand)
                val openAmt = (1f - carryInHand * 0.82f).coerceIn(0.18f, 1f)

                canvas.save()
                canvas.translate(pxX(bookX), pxY(bookY))
                if (carryInHand > 0.01f) canvas.rotate(carryInHand * 24f)
                canvas.scale(propScale, propScale)

                // Soft warm lantern-lit parchment aura when open
                fillPaint.color = withAlpha(0xFFFFDE96.toInt(), (44f * pb * openAmt).toInt())
                canvas.drawCircle(pxS(-0.5f), pxS(-1.5f), pxS(16f), fillPaint)

                // Diagonal spine hinge axis: bottom closer to Marrow's lap (-3.8, +4.4) -> top angled up-right (+3.8, -5.0)
                val spBotX = -3.8f; val spBotY = 4.4f
                val spTopX = 3.8f; val spTopY = -5.0f

                // Left/Far page (already read, opens UP-LEFT toward Marrow) & Right/Near page (being read, opens DOWN-RIGHT!)
                val lOffX = -7.2f * openAmt; val lOffY = -3.0f * openAmt
                val rOffX = 7.8f * openAmt; val rOffY = 1.8f * openAmt

                val lBotX = spBotX + lOffX; val lBotY = spBotY + lOffY
                val lTopX = spTopX + lOffX; val lTopY = spTopY + lOffY
                val rBotX = spBotX + rOffX; val rBotY = spBotY + rOffY
                val rTopX = spTopX + rOffX; val rTopY = spTopY + rOffY

                // 1. Chestnut Leather Outer Cover Silhouette (offset 1.5u underneath page block)
                pathA.reset()
                pathA.moveTo(pxS(lTopX - 0.8f), pxS(lTopY + 1.0f))
                pathA.lineTo(pxS(lBotX - 0.8f), pxS(lBotY + 1.6f))
                pathA.lineTo(pxS(spBotX), pxS(spBotY + 1.9f))
                pathA.lineTo(pxS(rBotX + 0.8f), pxS(rBotY + 1.7f))
                pathA.lineTo(pxS(rTopX + 0.8f), pxS(rTopY + 1.2f))
                pathA.lineTo(pxS(spTopX), pxS(spTopY + 1.2f))
                pathA.close()
                fillPaint.color = withAlpha(0xFF06080C.toInt(), (aMul * 0.95f).toInt())
                canvas.drawPath(pathA, fillPaint)
                strokePaint.color = withAlpha(0xFFC8865A.toInt(), aMul)
                strokePaint.strokeWidth = pxS(1.85f)
                canvas.drawPath(pathA, strokePaint)

                // 2. Open Left & Right Parchment Pages (subtle arch bow out of the spine trough)
                val lArchX = -0.8f * openAmt; val lArchY = -1.2f * openAmt
                val rArchX = -0.6f * openAmt; val rArchY = -1.1f * openAmt
                pathA.reset()
                pathA.moveTo(pxS(lTopX), pxS(lTopY))
                pathA.lineTo(pxS(lBotX), pxS(lBotY))
                pathA.quadTo(pxS((lBotX + spBotX) * 0.5f + lArchX), pxS((lBotY + spBotY) * 0.5f + lArchY), pxS(spBotX), pxS(spBotY))
                pathA.quadTo(pxS((spBotX + rBotX) * 0.5f + rArchX), pxS((spBotY + rBotY) * 0.5f + rArchY), pxS(rBotX), pxS(rBotY))
                pathA.lineTo(pxS(rTopX), pxS(rTopY))
                pathA.quadTo(pxS((rTopX + spTopX) * 0.5f + rArchX), pxS((rTopY + spTopY) * 0.5f + rArchY), pxS(spTopX), pxS(spTopY))
                pathA.quadTo(pxS((spTopX + lTopX) * 0.5f + lArchX), pxS((spTopY + lTopY) * 0.5f + lArchY), pxS(lTopX), pxS(lTopY))
                pathA.close()
                fillPaint.color = withAlpha(0xFF14100C.toInt(), (aMul * 0.90f).toInt())
                canvas.drawPath(pathA, fillPaint)

                // Layered thick parchment page block line along lower fore-edge
                strokePaint.color = withAlpha(0xFFDCC9A4.toInt(), (aMul * 0.72f).toInt())
                strokePaint.strokeWidth = pxS(1.10f)
                pathB.reset()
                pathB.moveTo(pxS(lBotX), pxS(lBotY + 0.9f))
                pathB.lineTo(pxS(spBotX), pxS(spBotY + 1.0f))
                pathB.lineTo(pxS(rBotX), pxS(rBotY + 0.9f))
                canvas.drawPath(pathB, strokePaint)

                // Crisp luminous open parchment page rims & center spine crease
                strokePaint.color = withAlpha(0xFFFFF4DC.toInt(), aMul)
                strokePaint.strokeWidth = pxS(1.45f)
                canvas.drawPath(pathA, strokePaint)
                strokePaint.color = withAlpha(0xFFD8BC8E.toInt(), (aMul * 0.85f).toInt())
                strokePaint.strokeWidth = pxS(1.05f)
                canvas.drawLine(pxS(spBotX), pxS(spBotY), pxS(spTopX), pxS(spTopY), strokePaint)

                // 3. Delicate shimmering ink text lines aligned with both open pages
                if (openAmt > 0.65f) {
                    val inkA = ((openAmt - 0.65f) / 0.35f * aMul * 0.52f).toInt().coerceIn(0, 150)
                    strokePaint.color = withAlpha(0xFFE8C894.toInt(), inkA)
                    strokePaint.strokeWidth = pxS(0.80f)
                    for (li in 0..2) {
                        val row = 0.24f + li * 0.26f
                        val sX = lerp(spTopX, spBotX, row)
                        val sY = lerp(spTopY, spBotY, row)
                        canvas.drawLine(pxS(sX + lOffX * 0.18f), pxS(sY + lOffY * 0.18f), pxS(sX + lOffX * 0.80f), pxS(sY + lOffY * 0.80f), strokePaint)
                        canvas.drawLine(pxS(sX + rOffX * 0.18f), pxS(sY + rOffY * 0.18f), pxS(sX + rOffX * 0.80f), pxS(sY + rOffY * 0.80f), strokePaint)
                    }
                }

                // 4. True 3D Hinged Turning Parchment Sheet (flips cleanly from Right/Near page OVER diagonal spine onto Left/Far page!)
                val pg = engine.bookPageProgress
                if (pg > 0.01f && pg < 0.72f && openAmt > 0.60f) {
                    val u = (pg / 0.72f).coerceIn(0f, 1f)
                    val p = u * u * (3f - 2f * u)
                    val ang = PI.toFloat() * p
                    val c = 0.5f + 0.5f * cos(ang)
                    val s = sin(ang)

                    val pOffX = lerp(lOffX, rOffX, c) - s * 4.8f
                    val pOffY = lerp(lOffY, rOffY, c) - s * 8.2f
                    // Subtle supple paper curl lagging slightly behind top & bottom edges
                    val bowX = pOffX * 0.50f - s * 1.3f
                    val bowY = pOffY * 0.50f - s * 2.0f

                    val pBotX = spBotX + pOffX
                    val pBotY = spBotY + pOffY
                    val pTopX = spTopX + pOffX
                    val pTopY = spTopY + pOffY

                    pathA.reset()
                    pathA.moveTo(pxS(spBotX), pxS(spBotY))
                    pathA.quadTo(pxS(spBotX + bowX), pxS(spBotY + bowY), pxS(pBotX), pxS(pBotY))
                    pathA.lineTo(pxS(pTopX), pxS(pTopY))
                    pathA.quadTo(pxS(spTopX + bowX), pxS(spTopY + bowY), pxS(spTopX), pxS(spTopY))
                    pathA.close()
                    fillPaint.color = withAlpha(0xFF1F1A14.toInt(), (aMul * 0.88f).toInt())
                    canvas.drawPath(pathA, fillPaint)
                    fillPaint.color = withAlpha(0xFFFFF3D4.toInt(), (aMul * 0.24f).toInt())
                    canvas.drawPath(pathA, fillPaint)

                    strokePaint.color = withAlpha(0xFFFFFAF0.toInt(), aMul)
                    strokePaint.strokeWidth = pxS(1.45f)
                    canvas.drawPath(pathA, strokePaint)

                    // Faint curved ink lines riding across the turning sheet!
                    strokePaint.color = withAlpha(0xFFE8C894.toInt(), (aMul * 0.45f).toInt())
                    strokePaint.strokeWidth = pxS(0.75f)
                    val mSpX = (spBotX + spTopX) * 0.5f
                    val mSpY = (spBotY + spTopY) * 0.5f
                    pathB.reset()
                    pathB.moveTo(pxS(mSpX + pOffX * 0.18f), pxS(mSpY + pOffY * 0.18f))
                    pathB.quadTo(pxS(mSpX + bowX), pxS(mSpY + bowY), pxS(mSpX + pOffX * 0.82f), pxS(mSpY + pOffY * 0.82f))
                    canvas.drawPath(pathB, strokePaint)
                }

                canvas.restore()
            }
            SkeletonPose.PLAY_HARP -> {
                val hx = lerp(lHx - 3.2f, rHx - 0.5f, carryInHand)
                val hy = lerp(lHy - 4.2f, rHy - 2.0f, carryInHand)
                canvas.save()
                canvas.translate(pxX(hx), pxY(hy))
                canvas.rotate(carryInHand * 24f)
                canvas.scale(propScale, propScale)

                strokePaint.color = withAlpha(0xFFF0C46E.toInt(), aMul)
                strokePaint.strokeWidth = pxS(2.1f)
                pathA.reset()
                pathA.moveTo(pxS(-3.5f), pxS(10.5f))
                pathA.lineTo(pxS(-5.8f), pxS(-12.5f))
                pathA.quadTo(pxS(3.5f), pxS(-16f), pxS(10.5f), pxS(-5.8f))
                pathA.lineTo(pxS(-3.5f), pxS(10.5f))
                canvas.drawPath(pathA, strokePaint)

                strokePaint.color = withAlpha(0xFFFFF5D4.toInt(), aMul)
                strokePaint.strokeWidth = pxS(1.05f)
                for (si in 0..3) {
                    val sx = -2.6f + si * 2.9f
                    val topY = -10.8f + si * 1.6f
                    val botY = 7.4f - si * 2.7f
                    val vib = if (engine.activityStage == ActivityStage.PERFORMING) sin(t * 28f + si * 1.5f) * 0.7f else 0f
                    canvas.drawLine(pxS(sx), pxS(topY), pxS(sx + vib), pxS(botY), strokePaint)
                }

                canvas.restore()
            }
            SkeletonPose.ADD_WOOD -> {
                if (engine.holdingFirewood || engine.activityStage == ActivityStage.EQUIPPING) {
                    val wx = lerp((lHx + rHx) * 0.5f, rHx, carryInHand)
                    val wy = lerp((lHy + rHy) * 0.5f, rHy, carryInHand)
                    canvas.save()
                    canvas.translate(pxX(wx), pxY(wy))
                    canvas.scale(propScale, propScale)
                    canvas.rotate(lerp(-14f, 16f, carryInHand))
                    rectF.set(pxS(-8.5f), pxS(-2.9f), pxS(8.5f), pxS(2.9f))
                    fillPaint.color = withAlpha(0xFF06080B.toInt(), aMul)
                    canvas.drawRoundRect(rectF, pxS(2.4f), pxS(2.4f), fillPaint)
                    strokePaint.color = withAlpha(0xFFBD8A5E.toInt(), aMul)
                    strokePaint.strokeWidth = pxS(1.45f)
                    canvas.drawRoundRect(rectF, pxS(2.4f), pxS(2.4f), strokePaint)
                    canvas.drawCircle(pxS(6.8f), 0f, pxS(2.2f), strokePaint)
                    canvas.restore()
                }
            }
            else -> Unit
        }
    }

    /** Spinning open-line split firewood log flying cleanly from Marrow's gauntlets into the bonfire! */
    private fun drawTossedLog(canvas: Canvas, engine: CampfireEngine, biome: CampBiomeDef) {
        val tl = engine.tossedLog
        if (!tl.active) return
        val cx = pxX(tl.x)
        val cy = pxY(tl.y)
        canvas.save()
        canvas.translate(cx, cy)
        canvas.rotate(tl.rotDeg)
        rectF.set(pxS(-8.2f), pxS(-2.8f), pxS(8.2f), pxS(2.8f))
        fillPaint.color = 0xE606080B.toInt()
        canvas.drawRoundRect(rectF, pxS(2.3f), pxS(2.3f), fillPaint)
        strokePaint.color = 0xFFC28E62.toInt()
        strokePaint.strokeWidth = pxS(1.45f)
        canvas.drawRoundRect(rectF, pxS(2.3f), pxS(2.3f), strokePaint)
        strokePaint.color = withAlpha(biome.fireInner, 195)
        strokePaint.strokeWidth = pxS(1.3f)
        canvas.drawLine(pxS(-6.0f), pxS(2.4f), pxS(6.0f), pxS(2.4f), strokePaint)
        strokePaint.color = 0xFFD8A878.toInt()
        strokePaint.strokeWidth = pxS(1.1f)
        canvas.drawCircle(pxS(6.5f), 0f, pxS(2.0f), strokePaint)
        canvas.restore()
    }

    // -----------------------------------------------------------------------
    // CALM, ORGANIC, HYPNOTIC BONFIRE (S-Curved Silk Flames + Coal Bed + Smoke)
    // -----------------------------------------------------------------------
    private fun drawSmokeWisps(canvas: Canvas, engine: CampfireEngine, biome: CampBiomeDef) {
        for (sw in engine.smokeWisps) {
            if (!sw.active) continue
            val u = (sw.age / sw.maxAge).coerceIn(0f, 1f)
            val env = sin(u * PI.toFloat())
            val a = (24 * env).toInt().coerceIn(0, 40)
            if (a <= 2) continue
            val r = pxS(sw.radius * (0.75f + u * 1.15f))
            fillPaint.color = withAlpha(biome.moonColor, a)
            canvas.drawCircle(pxX(sw.x), pxY(sw.y), r, fillPaint)
        }
    }

    /** Pixel-Pond-style hypnotic flowing calligraphic flame ribbons, open-line charred logs & hollow hearth stones. */
    private fun drawBonfire(canvas: Canvas, engine: CampfireEngine, biome: CampBiomeDef) {
        val fx = engine.fireX
        val fy = engine.fireY
        val t = engine.simTime
        val scaleF = engine.fireIntensity * engine.fireFlicker

        // 1. Soft breathing coal-bed aura beneath the crossed logs
        val coalPulse = 0.78f + 0.22f * sin(t * 3.1f)
        fillPaint.color = withAlpha(biome.fireOuter, (68 * coalPulse).toInt())
        rectF.set(pxX(fx - 16f), pxY(fy + 0.5f), pxX(fx + 16f), pxY(fy + 8.5f))
        canvas.drawOval(rectF, fillPaint)
        fillPaint.color = withAlpha(biome.fireInner, (110 * coalPulse).toInt())
        rectF.set(pxX(fx - 9f), pxY(fy + 2.5f), pxX(fx + 9f), pxY(fy + 6.5f))
        canvas.drawOval(rectF, fillPaint)

        // 2. Open-line crossed firewood logs with glowing ember-crack contours
        strokePaint.color = 0xFF7B5036.toInt()
        strokePaint.strokeWidth = pxS(2.1f)
        canvas.drawLine(pxX(fx - 18f), pxY(fy + 4.5f), pxX(fx + 13f), pxY(fy - 4.2f), strokePaint)
        canvas.drawLine(pxX(fx + 18f), pxY(fy + 4.5f), pxX(fx - 13f), pxY(fy - 4.2f), strokePaint)
        strokePaint.color = 0xFF9C6A48.toInt()
        strokePaint.strokeWidth = pxS(1.45f)
        canvas.drawLine(pxX(fx - 12f), pxY(fy + 5.8f), pxX(fx + 12f), pxY(fy + 3.2f), strokePaint)
        strokePaint.color = withAlpha(biome.fireOuter, (205 * coalPulse).toInt())
        strokePaint.strokeWidth = pxS(1.35f)
        canvas.drawLine(pxX(fx - 11f), pxY(fy + 1.6f), pxX(fx + 8f), pxY(fy - 2.4f), strokePaint)
        canvas.drawLine(pxX(fx + 10f), pxY(fy + 1.8f), pxX(fx - 7f), pxY(fy - 2.0f), strokePaint)

        // 3. Layered Pixel Pond Flowing S-Curved Luminous Flame-Contour Ribbons!
        val sw1 = sin(t * 3.1f) * 3.8f + engine.windStrength * 4.8f
        val sw2 = cos(t * 4.4f + 0.8f) * 2.8f + engine.windStrength * 3.2f
        val sw3 = sin(t * 5.2f + 2.1f) * 2.4f + engine.windStrength * 2.6f

        drawFlowingFlameRibbon(canvas, fx, fy - 0.5f, 13.8f * scaleF, 37f * scaleF, sw1, biome.fireOuter, 2.2f, 44)
        drawFlowingFlameRibbon(canvas, fx - 7.0f, fy + 0.5f, 7.6f * scaleF, 23f * scaleF, sw2 - 2.4f, biome.fireOuter, 1.75f, 34)
        drawFlowingFlameRibbon(canvas, fx + 7.0f, fy + 0.5f, 7.2f * scaleF, 21f * scaleF, sw3 + 2.6f, biome.fireOuter, 1.75f, 34)
        drawFlowingFlameRibbon(canvas, fx, fy - 1.0f, 8.8f * scaleF, 26f * scaleF, sw2 * 0.8f, biome.fireInner, 1.95f, 58)
        drawFlowingFlameRibbon(canvas, fx, fy - 1.5f, 4.4f * scaleF, 14.5f * scaleF, sw3 * 0.45f, biome.fireCore, 1.65f, 92)

        // Delicate rising calligraphic ember-whisp curl above center flame
        strokePaint.color = withAlpha(biome.fireInner, (165 * engine.fireFlicker).toInt().coerceIn(60, 220))
        strokePaint.strokeWidth = pxS(1.15f)
        pathA.reset()
        pathA.moveTo(pxX(fx + sw1 * 0.5f), pxY(fy - 24f * scaleF))
        pathA.quadTo(
            pxX(fx + sw1 * 1.15f - 4.5f), pxY(fy - 34f * scaleF),
            pxX(fx + sw1 * 1.35f + 2.5f), pxY(fy - 44f * scaleF),
        )
        canvas.drawPath(pathA, strokePaint)

        // 4. Open-Void Calligraphic Hearth Stones with Warm Firelit Upper Arcs
        val stoneData = arrayOf(
            floatArrayOf(-19f, 6.2f, 5.2f, 3.3f),
            floatArrayOf(-10f, 7.6f, 5.8f, 3.6f),
            floatArrayOf(0f, 8.2f, 6.2f, 3.8f),
            floatArrayOf(10.5f, 7.4f, 5.4f, 3.4f),
            floatArrayOf(19.5f, 6.0f, 4.8f, 3.2f),
        )
        for (st in stoneData) {
            val sx = fx + st[0]
            val sy = fy + st[1]
            val rx = st[2]
            val ry = st[3]
            rectF.set(pxX(sx - rx), pxY(sy - ry), pxX(sx + rx), pxY(sy + ry))
            fillPaint.color = 0xE605080D.toInt()
            canvas.drawOval(rectF, fillPaint)
            strokePaint.color = 0xFF566E80.toInt()
            strokePaint.strokeWidth = pxS(1.3f)
            canvas.drawOval(rectF, strokePaint)
            strokePaint.color = withAlpha(biome.fireInner, (150 * engine.fireFlicker).toInt().coerceIn(55, 210))
            strokePaint.strokeWidth = pxS(1.25f)
            canvas.drawArc(rectF, 210f, 120f, false, strokePaint)
        }
    }

    /** Pixel Pond luminous translucent glow + flowing S-curved calligraphic flame contour! */
    private fun drawFlowingFlameRibbon(
        canvas: Canvas,
        cxU: Float,
        baseYU: Float,
        halfWU: Float,
        heightU: Float,
        tipSwayU: Float,
        color: Int,
        strokeU: Float,
        innerGlowAlpha: Int,
    ) {
        val midY = baseYU - heightU * 0.46f
        val tipX = cxU + tipSwayU
        val tipY = baseYU - heightU

        pathA.reset()
        pathA.moveTo(pxX(cxU), pxY(baseYU + halfWU * 0.25f))
        pathA.cubicTo(
            pxX(cxU - halfWU * 1.15f), pxY(baseYU),
            pxX(cxU - halfWU * 0.85f - tipSwayU * 0.25f), pxY(midY),
            pxX(tipX), pxY(tipY),
        )
        pathA.cubicTo(
            pxX(cxU + halfWU * 0.85f + tipSwayU * 0.35f), pxY(midY),
            pxX(cxU + halfWU * 1.15f), pxY(baseYU),
            pxX(cxU), pxY(baseYU + halfWU * 0.25f),
        )
        pathA.close()

        fillPaint.color = withAlpha(color, innerGlowAlpha)
        canvas.drawPath(pathA, fillPaint)
        strokePaint.color = withAlpha(color, 238)
        strokePaint.strokeWidth = pxS(strokeU)
        canvas.drawPath(pathA, strokePaint)
    }

    private fun drawEmbers(canvas: Canvas, engine: CampfireEngine, biome: CampBiomeDef) {
        for (e in engine.embers) {
            if (!e.active) continue
            val u = (e.age / e.maxAge).coerceIn(0f, 1f)
            val a = ((1f - u) * 240f).toInt().coerceIn(0, 255)
            val col = if (u < 0.45f) biome.fireInner else biome.fireOuter
            fillPaint.color = withAlpha(col, a / 3)
            canvas.drawCircle(pxX(e.x), pxY(e.y), pxS(e.size * 2.0f), fillPaint)
            fillPaint.color = withAlpha(col, a)
            canvas.drawCircle(pxX(e.x), pxY(e.y), pxS(e.size * (1f - u * 0.4f)), fillPaint)
        }
    }

    private fun drawHarpSparks(canvas: Canvas, engine: CampfireEngine) {
        for (hs in engine.harpSparks) {
            if (!hs.active) continue
            val u = (hs.age / hs.maxAge).coerceIn(0f, 1f)
            val a = (sin(u * PI.toFloat()) * 235f).toInt().coerceIn(0, 255)
            val cx = pxX(hs.x)
            val cy = pxY(hs.y)
            val r = pxS(2.4f)
            fillPaint.color = withAlpha(0xFFFFE292.toInt(), a / 3)
            canvas.drawCircle(cx, cy, r * 2.4f, fillPaint)
            strokePaint.color = withAlpha(0xFFFFF4CC.toInt(), a)
            strokePaint.strokeWidth = pxS(1.3f)
            canvas.drawLine(cx - r, cy, cx + r, cy, strokePaint)
            canvas.drawLine(cx, cy - r, cx, cy + r, strokePaint)
        }
    }

    private fun drawFireflies(
        canvas: Canvas,
        engine: CampfireEngine,
        biome: CampBiomeDef,
        powerSave: Boolean,
    ) {
        for (ff in engine.fireflies) {
            if (!ff.active) continue
            val lifeU = (ff.age / ff.maxAge).coerceIn(0f, 1f)
            val env = when {
                lifeU < 0.16f -> lifeU / 0.16f
                lifeU > 0.80f -> (1f - lifeU) / 0.20f
                else -> 1f
            }
            val breath = 0.40f + 0.60f * (0.5f + 0.5f * sin(ff.pulsePhase))
            val alpha = (env * breath).coerceIn(0f, 1f)
            if (alpha < 0.04f) continue

            val rgb = if (ff.warmGold) biome.fireflyPrimary else biome.fireflySecondary
            val cx = pxX(ff.x)
            val cy = pxY(ff.y)
            val r = pxS(ff.radius)

            if (!powerSave) {
                fillPaint.color = withAlpha(rgb, (42 * alpha).toInt())
                canvas.drawCircle(cx, cy, r * 3.6f, fillPaint)
            }
            fillPaint.color = withAlpha(rgb, (102 * alpha).toInt())
            canvas.drawCircle(cx, cy, r * 1.85f, fillPaint)
            fillPaint.color = withAlpha(Color.WHITE, (245 * alpha).toInt())
            canvas.drawCircle(cx, cy, r * 0.70f, fillPaint)
        }
    }

    /**
     * Pixel-Pond-style Luminous Flowing Line-Art Nocturnal Woodland Wolf Companion!
     * Pure #000000 open-void interior, silver-moonlit spine & flowing 3-strand tail plume,
     * warm firelight amber chest rim, big cat-like play-bow stretch, proud sit, and snug curled hearth sleep!
     */
    private fun drawWolfCompanion(canvas: Canvas, engine: CampfireEngine, biome: CampBiomeDef) {
        val w = engine.wolf
        if (!w.active || w.state == WolfState.AWAY) return

        val wx = pxX(w.x)
        val wy = pxY(w.y)
        val dirScale = if (abs(w.facingBlend) < 0.25f) {
            if (w.facing >= 0) 0.25f else -0.25f
        } else {
            w.facingBlend
        }

        val moonCol = biome.moonColor
        val furCol = 0xFFC2D6E8.toInt()
        val farFurCol = 0xFF6B85A0.toInt()
        val firePulse = (engine.fireFlicker * engine.fireIntensity).coerceIn(0.75f, 1.45f)
        val fireRimA = (165f * firePulse).toInt().coerceIn(120, 240)
        val fireRimCol = withAlpha(biome.fireInner, fireRimA)
        val eyeCol = 0xFFFFCA66.toInt()
        val voidFill = 0xEE04060A.toInt()

        canvas.save()
        canvas.translate(wx, wy)

        // Soft warm firelight ground shadow puddle beneath the wolf
        fillPaint.color = withAlpha(biome.fireInner, (18f * firePulse).toInt().coerceIn(10, 32))
        rectF.set(pxS(-17f), pxS(-3.2f), pxS(17f), pxS(3.2f))
        canvas.drawOval(rectF, fillPaint)
        fillPaint.color = 0x8A020305.toInt()
        rectF.set(pxS(-13.5f), pxS(-1.8f), pxS(13.5f), pxS(2.2f))
        canvas.drawOval(rectF, fillPaint)

        canvas.scale(dirScale, 1f)

        val breath = sin(w.breathPhase) * 0.72f
        val earFlick = sin(w.earTwitch * PI.toFloat()) * 1.45f
        val happy = w.happyTimer > 0f

        if (w.curlBlend > 0.52f) {
            // -----------------------------------------------------------------
            // SNUG CURLED SLEEPING WOLF BALL BY THE BONFIRE (like a cozy cat!)
            // -----------------------------------------------------------------
            val settle = ((w.curlBlend - 0.52f) / 0.48f).coerceIn(0f, 1f)
            val sSmooth = settle * settle * (3f - 2f * settle)
            canvas.scale(0.90f + 0.10f * sSmooth, 0.86f + 0.14f * sSmooth)

            val backH = -10.4f - breath * 0.85f

            // 1. Coiled open-void wolf body dome
            pathA.reset()
            pathA.moveTo(pxS(-11.8f), pxS(-1.0f))
            pathA.quadTo(pxS(-11.6f), pxS(backH - 0.8f), pxS(-1.8f), pxS(backH))
            pathA.quadTo(pxS(7.4f), pxS(backH + 0.8f), pxS(10.8f), pxS(-2.2f))
            pathA.quadTo(pxS(3.5f), pxS(2.2f), pxS(-5.5f), pxS(1.4f))
            pathA.quadTo(pxS(-10.5f), pxS(0.8f), pxS(-11.8f), pxS(-1.0f))
            pathA.close()
            fillPaint.color = voidFill
            canvas.drawPath(pathA, fillPaint)

            // Luminous silver-moonlit arched sleeping spine contour
            strokePaint.color = moonCol
            strokePaint.strokeWidth = pxS(1.65f)
            pathB.reset()
            pathB.moveTo(pxS(-11.8f), pxS(-1.0f))
            pathB.quadTo(pxS(-11.6f), pxS(backH - 0.8f), pxS(-1.8f), pxS(backH))
            pathB.quadTo(pxS(6.4f), pxS(backH + 0.6f), pxS(9.6f), pxS(-3.8f))
            canvas.drawPath(pathB, strokePaint)

            // Subtle inner folded haunch & shoulder breathing flow lines
            strokePaint.color = withAlpha(farFurCol, 175)
            strokePaint.strokeWidth = pxS(1.05f)
            pathB.reset()
            pathB.moveTo(pxS(-8.4f), pxS(-3.0f))
            pathB.quadTo(pxS(-4.2f), pxS(-7.2f - breath * 0.5f), pxS(0.6f), pxS(-4.2f))
            canvas.drawPath(pathB, strokePaint)

            // Warm firelit front-shoulder rim facing the flames
            strokePaint.color = fireRimCol
            strokePaint.strokeWidth = pxS(1.30f)
            pathB.reset()
            pathB.moveTo(pxS(4.2f), pxS(backH + 1.8f))
            pathB.quadTo(pxS(9.2f), pxS(-6.4f), pxS(10.6f), pxS(-2.2f))
            canvas.drawPath(pathB, strokePaint)

            // 2. Tucked Resting Wolf Head & Crossed Forepaw
            pathA.reset()
            pathA.moveTo(pxS(1.2f), pxS(-4.2f))
            pathA.quadTo(pxS(5.2f), pxS(-7.0f - breath * 0.25f), pxS(8.8f), pxS(-4.4f))
            pathA.lineTo(pxS(11.4f), pxS(-2.2f))
            pathA.quadTo(pxS(8.6f), pxS(-0.2f), pxS(3.2f), pxS(-0.6f))
            pathA.close()
            fillPaint.color = voidFill
            canvas.drawPath(pathA, fillPaint)
            strokePaint.color = furCol
            strokePaint.strokeWidth = pxS(1.40f)
            canvas.drawPath(pathA, strokePaint)

            // Pointed twin wolf ears with adorable organic ear twitch!
            strokePaint.color = moonCol
            strokePaint.strokeWidth = pxS(1.30f)
            // Back ear
            pathB.reset()
            pathB.moveTo(pxS(2.4f), pxS(-5.6f))
            pathB.lineTo(pxS(0.8f - earFlick * 0.45f), pxS(-9.4f + earFlick * 0.4f))
            pathB.lineTo(pxS(4.6f), pxS(-6.4f))
            canvas.drawPath(pathB, strokePaint)
            // Front ear
            pathB.reset()
            pathB.moveTo(pxS(4.8f), pxS(-6.2f))
            pathB.lineTo(pxS(3.8f + earFlick * 0.55f), pxS(-10.2f + earFlick * 0.3f))
            pathB.lineTo(pxS(7.0f), pxS(-5.5f))
            canvas.drawPath(pathB, strokePaint)

            // Nose dot + peaceful sleeping crescent eye (or warm golden amber peek!)
            fillPaint.color = moonCol
            canvas.drawCircle(pxS(11.2f), pxS(-2.2f), pxS(0.75f), fillPaint)

            if (w.peekTimer > 0f && !happy) {
                // Softly half-open glowing golden-amber eye checking on Marrow & the fire!
                fillPaint.color = withAlpha(eyeCol, 60)
                canvas.drawCircle(pxS(7.4f), pxS(-3.8f), pxS(2.1f), fillPaint)
                strokePaint.color = eyeCol
                strokePaint.strokeWidth = pxS(1.20f)
                pathB.reset()
                pathB.moveTo(pxS(6.1f), pxS(-3.8f))
                pathB.quadTo(pxS(7.4f), pxS(-4.9f), pxS(8.7f), pxS(-3.8f))
                pathB.quadTo(pxS(7.4f), pxS(-3.1f), pxS(6.1f), pxS(-3.8f))
                canvas.drawPath(pathB, strokePaint)
                fillPaint.color = Color.WHITE
                canvas.drawCircle(pxS(7.2f), pxS(-4.0f), pxS(0.42f), fillPaint)
            } else {
                // Peaceful closed crescent sleeping eye (upturned gently when petted!)
                val arcDip = if (happy) -1.0f else 0.75f
                strokePaint.color = eyeCol
                strokePaint.strokeWidth = pxS(1.25f)
                pathB.reset()
                pathB.moveTo(pxS(6.0f), pxS(-3.8f))
                pathB.quadTo(pxS(7.4f), pxS(-3.8f + arcDip), pxS(8.8f), pxS(-3.8f))
                canvas.drawPath(pathB, strokePaint)
            }

            // 3. Signature Pixel Pond 3-Strand Flowing Fluffy Tail Plume Curled Warmly Around Nose!
            val tailBreath = breath * 0.55f + (if (happy) sin(w.tailWagPhase) * 1.1f else 0f)
            pathA.reset()
            pathA.moveTo(pxS(-11.2f), pxS(-1.6f))
            pathA.quadTo(pxS(-5.5f), pxS(3.2f), pxS(2.2f), pxS(2.0f + tailBreath * 0.3f))
            pathA.quadTo(pxS(7.6f), pxS(1.2f), pxS(9.4f), pxS(-1.0f + tailBreath * 0.4f))
            pathA.quadTo(pxS(5.6f), pxS(-0.8f), pxS(0.8f), pxS(-0.6f))
            pathA.quadTo(pxS(-5.5f), pxS(-0.2f), pxS(-11.2f), pxS(-1.6f))
            pathA.close()
            fillPaint.color = voidFill
            canvas.drawPath(pathA, fillPaint)

            // Outer moonlit tail contour
            strokePaint.color = moonCol
            strokePaint.strokeWidth = pxS(1.55f)
            pathB.reset()
            pathB.moveTo(pxS(-11.2f), pxS(-1.6f))
            pathB.quadTo(pxS(-5.5f), pxS(3.2f), pxS(2.2f), pxS(2.0f + tailBreath * 0.3f))
            pathB.quadTo(pxS(7.6f), pxS(1.2f), pxS(9.4f), pxS(-1.0f + tailBreath * 0.4f))
            canvas.drawPath(pathB, strokePaint)

            // Flowing inner fur plume strand
            strokePaint.color = withAlpha(furCol, 195)
            strokePaint.strokeWidth = pxS(1.10f)
            pathB.reset()
            pathB.moveTo(pxS(-8.8f), pxS(-0.6f))
            pathB.quadTo(pxS(-2.5f), pxS(1.4f), pxS(7.2f), pxS(-0.2f + tailBreath * 0.35f))
            canvas.drawPath(pathB, strokePaint)

            // Warm firelit upper edge of curled tail tip
            strokePaint.color = fireRimCol
            strokePaint.strokeWidth = pxS(1.0f)
            pathB.reset()
            pathB.moveTo(pxS(0.6f), pxS(-0.6f))
            pathB.quadTo(pxS(5.2f), pxS(-0.9f), pxS(9.4f), pxS(-1.0f + tailBreath * 0.4f))
            canvas.drawPath(pathB, strokePaint)
        } else {
            // -----------------------------------------------------------------
            // STANDING / TROTTING / BIG CAT-STRETCH / PROUD COMPANION SIT WOLF
            // -----------------------------------------------------------------
            val crouch = (w.curlBlend / 0.52f).coerceIn(0f, 1f)
            val st = w.stretchBlend
            val si = w.sitBlend
            val wAmt = (w.walkSpeed / 24f).coerceIn(0f, 1f)
            val wp = w.walkPhase
            val bounce = abs(sin(wp)) * -1.0f * wAmt

            // Interpolate core wolf anatomical anchors smoothly across Walk / Cat-Stretch / Sit / Crouch!
            var rumpX = -8.5f - st * 1.2f + si * 1.6f
            var rumpY = -12.6f - st * 2.2f + si * 7.6f + crouch * 4.5f + bounce * 0.6f
            var chestX = 7.0f + st * 1.4f - si * 2.6f
            var chestY = -13.0f + st * 7.8f - si * 2.4f + crouch * 4.2f + bounce - breath * 0.45f
            val headX = chestX + 5.8f + st * 1.6f - si * 0.8f
            val headY = chestY - 4.8f + st * 2.4f - si * 1.2f + sin(w.breathPhase * 0.7f) * 0.4f

            // Mid-back spine control point: arches deeply CONCAVE during iconic cat-like bow stretch!
            val midBackX = (rumpX + chestX) * 0.5f - st * 0.8f
            val midBackY = (rumpY + chestY) * 0.5f + st * 3.8f + si * 0.6f

            // 4-beat diagonal trot paw strides:
            // sin(wp) moves FORWARD (+X) while cos(wp) > 0, and pushes BACKWARD (-X) on the ground while cos(wp) < 0!
            // Therefore lift MUST use +cos(wp) so each paw lifts smoothly while advancing forward & plants flat on stance!
            val sA = sin(wp)
            val sB = sin(wp + PI.toFloat())
            val liftA = cos(wp).coerceAtLeast(0f) * 3.6f * wAmt
            val liftB = cos(wp + PI.toFloat()).coerceAtLeast(0f) * 3.6f * wAmt
            val notPose = (1f - st) * (1f - si)

            // Diagonal trot pairing: Near Front (fl) + Far Hind (br) on A; Far Front (fr) + Near Hind (bl) on B!
            val frPawX = (chestX + 0.6f) + sB * 4.6f * wAmt + st * 9.0f + si * 0.2f
            val frPawY = -0.5f - liftB * notPose
            val flPawX = (chestX - 1.0f) + sA * 4.6f * wAmt + st * 11.2f + si * 1.8f
            val flPawY = 0f - liftA * notPose

            val brPawX = (rumpX + 1.2f) + sA * 4.4f * wAmt - st * 0.6f + si * 3.2f
            val brPawY = -0.5f - liftA * notPose
            val blPawX = (rumpX - 0.8f) + sB * 4.4f * wAmt - st * 1.8f + si * 5.6f
            val blPawY = 0f - liftB * notPose

            // 1. Far-Side Legs (drawn BEHIND torso in twilight slate for clean 3D depth)
            strokePaint.color = farFurCol
            strokePaint.strokeWidth = pxS(1.45f)
            // Far hind leg: Hip -> Stifle (forward) -> Hock (back) -> Paw (pointing forward +X!)
            pathA.reset()
            pathA.moveTo(pxS(rumpX + 1.2f), pxS(rumpY + 2.6f))
            if (si > 0.45f) {
                pathA.quadTo(pxS(rumpX + 3.6f), pxS(rumpY + 3.6f), pxS(brPawX), pxS(brPawY))
                pathA.lineTo(pxS(brPawX + 1.4f), pxS(brPawY))
            } else {
                val brStifleX = rumpX + 2.8f + sA * 1.4f * wAmt
                val brStifleY = lerp(rumpY + 2.6f, brPawY, 0.36f) - liftA * 0.25f * notPose
                val brHockX = rumpX - 1.2f + sA * 2.2f * wAmt - st * 0.4f
                val brHockY = lerp(rumpY + 2.6f, brPawY, 0.68f) - liftA * 0.40f * notPose
                pathA.lineTo(pxS(brStifleX), pxS(brStifleY))
                pathA.lineTo(pxS(brHockX), pxS(brHockY))
                pathA.lineTo(pxS(brPawX), pxS(brPawY))
                pathA.lineTo(pxS(brPawX + 1.6f), pxS(brPawY))
            }
            canvas.drawPath(pathA, strokePaint)

            // Far front leg: Shoulder -> Elbow (back) -> Wrist (forward flex on lift) -> Paw (pointing forward +X!)
            val frElbowX = lerp(chestX - 0.8f, (chestX + frPawX) * 0.5f - 1.8f, 0.40f + st * 0.5f) - liftB * 0.25f * notPose
            val frElbowY = lerp((chestY + frPawY) * 0.48f, -1.5f, st)
            val frWristX = lerp(frElbowX, frPawX, 0.62f) + liftB * 0.50f * notPose
            val frWristY = lerp(frElbowY, frPawY, 0.58f) - liftB * 0.35f * notPose
            pathA.reset()
            pathA.moveTo(pxS(chestX + 0.8f), pxS(chestY + 2.0f))
            pathA.lineTo(pxS(frElbowX), pxS(frElbowY))
            if (st > 0.30f) {
                pathA.lineTo(pxS(frPawX), pxS(frPawY))
            } else {
                pathA.quadTo(pxS(frWristX), pxS(frWristY), pxS(frPawX), pxS(frPawY))
            }
            pathA.lineTo(pxS(frPawX + 1.6f), pxS(frPawY))
            canvas.drawPath(pathA, strokePaint)

            // 2. Signature Pixel Pond 3-Strand Flowing Calligraphic Bushy Wolf Tail!
            val wagAmp = if (happy) 4.2f else (1.8f + si * 1.0f)
            val wag = sin(w.tailWagPhase) * wagAmp
            val tailBaseX = rumpX - 1.4f
            val tailBaseY = rumpY + 0.8f
            val tailTipX = tailBaseX - 11.2f + st * 2.6f + si * 0.8f
            val tailTipY = lerp(tailBaseY + 3.8f, tailBaseY - 9.8f, st) * (1f - si) + (tailBaseY + 3.6f) * si + wag * 0.55f
            val tailCtrlX = (tailBaseX + tailTipX) * 0.5f - 1.8f
            val tailCtrlY = lerp(tailBaseY + 3.0f, tailBaseY - 6.8f, st) * (1f - si) + (tailBaseY + 4.4f) * si + wag * 0.25f

            pathA.reset()
            pathA.moveTo(pxS(tailBaseX), pxS(tailBaseY - 0.8f))
            pathA.quadTo(pxS(tailCtrlX + 0.6f), pxS(tailCtrlY - 2.6f), pxS(tailTipX), pxS(tailTipY))
            pathA.quadTo(pxS(tailCtrlX - 0.6f), pxS(tailCtrlY + 2.6f), pxS(tailBaseX), pxS(tailBaseY + 1.8f))
            pathA.close()
            fillPaint.color = voidFill
            canvas.drawPath(pathA, fillPaint)

            strokePaint.color = moonCol
            strokePaint.strokeWidth = pxS(1.55f)
            pathB.reset()
            pathB.moveTo(pxS(tailBaseX), pxS(tailBaseY - 0.8f))
            pathB.quadTo(pxS(tailCtrlX + 0.6f), pxS(tailCtrlY - 2.6f), pxS(tailTipX), pxS(tailTipY))
            canvas.drawPath(pathB, strokePaint)

            strokePaint.color = furCol
            strokePaint.strokeWidth = pxS(1.15f)
            pathB.reset()
            pathB.moveTo(pxS(tailTipX), pxS(tailTipY))
            pathB.quadTo(pxS(tailCtrlX - 0.6f), pxS(tailCtrlY + 2.6f), pxS(tailBaseX), pxS(tailBaseY + 1.8f))
            canvas.drawPath(pathB, strokePaint)

            strokePaint.color = withAlpha(farFurCol, 185)
            strokePaint.strokeWidth = pxS(0.95f)
            pathB.reset()
            pathB.moveTo(pxS(tailBaseX - 0.8f), pxS(tailBaseY + 0.4f))
            pathB.quadTo(pxS(tailCtrlX), pxS(tailCtrlY), pxS(lerp(tailBaseX, tailTipX, 0.78f)), pxS(lerp(tailBaseY, tailTipY, 0.78f)))
            canvas.drawPath(pathB, strokePaint)

            // 3. Sculpted Flowing Open-Void Wolf Torso, Dorsal Spine & Firelit Chest Ruff!
            val bellyCtrlX = (rumpX + chestX) * 0.5f - 1.2f
            val bellyCtrlY = (rumpY + chestY) * 0.5f + 5.6f - st * 0.6f + si * 1.4f
            pathA.reset()
            pathA.moveTo(pxS(headX - 3.6f), pxS(headY - 1.2f))
            pathA.quadTo(pxS(chestX + 1.6f), pxS(chestY - 2.6f), pxS(midBackX), pxS(midBackY - 1.4f))
            pathA.quadTo(pxS(rumpX + 1.8f), pxS(rumpY - 2.4f), pxS(rumpX - 2.2f), pxS(rumpY + 1.4f))
            pathA.quadTo(pxS(rumpX - 0.8f), pxS(rumpY + 5.0f), pxS(bellyCtrlX), pxS(bellyCtrlY))
            pathA.quadTo(pxS(chestX + 2.8f), pxS(chestY + 5.2f), pxS(chestX + 4.4f), pxS(chestY + 0.6f))
            pathA.quadTo(pxS(headX - 0.4f), pxS(headY + 2.8f), pxS(headX - 3.6f), pxS(headY - 1.2f))
            pathA.close()
            fillPaint.color = voidFill
            canvas.drawPath(pathA, fillPaint)

            // Luminous silver-moonlit dorsal spine & shoulder sweep!
            strokePaint.color = moonCol
            strokePaint.strokeWidth = pxS(1.70f)
            pathB.reset()
            pathB.moveTo(pxS(headX - 3.4f), pxS(headY - 1.2f))
            pathB.quadTo(pxS(chestX + 1.6f), pxS(chestY - 2.6f), pxS(midBackX), pxS(midBackY - 1.4f))
            pathB.quadTo(pxS(rumpX + 1.8f), pxS(rumpY - 2.4f), pxS(rumpX - 2.0f), pxS(rumpY + 1.2f))
            canvas.drawPath(pathB, strokePaint)

            // Tapered wolf belly & warm firelit chest ruff!
            strokePaint.color = furCol
            strokePaint.strokeWidth = pxS(1.25f)
            pathB.reset()
            pathB.moveTo(pxS(rumpX - 1.2f), pxS(rumpY + 4.4f))
            pathB.quadTo(pxS(bellyCtrlX), pxS(bellyCtrlY), pxS(chestX + 2.2f), pxS(chestY + 4.6f))
            canvas.drawPath(pathB, strokePaint)

            // Firelit flowing 3-strand wolf chest mane / ruff catching the bonfire glow!
            strokePaint.color = fireRimCol
            strokePaint.strokeWidth = pxS(1.40f)
            pathB.reset()
            pathB.moveTo(pxS(headX - 0.8f), pxS(headY + 2.4f))
            pathB.quadTo(pxS(chestX + 4.8f), pxS(chestY + 0.8f), pxS(chestX + 2.4f), pxS(chestY + 5.2f))
            canvas.drawPath(pathB, strokePaint)
            strokePaint.strokeWidth = pxS(1.05f)
            pathB.reset()
            pathB.moveTo(pxS(chestX + 3.4f), pxS(chestY - 0.2f))
            pathB.quadTo(pxS(chestX + 1.8f), pxS(chestY + 2.6f), pxS(chestX - 0.4f), pxS(chestY + 4.4f))
            canvas.drawPath(pathB, strokePaint)

            // 4. Near-Side Sleek Canine Legs (Near Hind + Near Front) with Authentic Forward-Stepping Joints!
            strokePaint.color = furCol
            strokePaint.strokeWidth = pxS(1.60f)
            if (si > 0.45f) {
                // Sculpted folded sitting wolf haunch resting gracefully on the moss
                pathA.reset()
                pathA.moveTo(pxS(rumpX - 1.2f), pxS(rumpY + 1.2f))
                pathA.quadTo(pxS(rumpX + 4.6f), pxS(rumpY + 1.0f), pxS(blPawX - 1.8f), pxS(blPawY - 0.6f))
                pathA.lineTo(pxS(blPawX + 1.5f), pxS(blPawY))
                canvas.drawPath(pathA, strokePaint)
            } else {
                // Authentic canine hind leg: Hip -> Stifle (forward +X) -> Hock (back -X) -> Paw (forward +X)!
                val blStifleX = rumpX + 1.6f + sB * 1.5f * wAmt
                val blStifleY = lerp(rumpY + 2.2f, blPawY, 0.36f) - liftB * 0.28f * notPose
                val blHockX = rumpX - 2.6f + sB * 2.2f * wAmt - st * 0.5f
                val blHockY = lerp(rumpY + 2.2f, blPawY, 0.68f) - liftB * 0.45f * notPose
                pathA.reset()
                pathA.moveTo(pxS(rumpX - 1.0f), pxS(rumpY + 2.2f))
                pathA.lineTo(pxS(blStifleX), pxS(blStifleY))
                pathA.lineTo(pxS(blHockX), pxS(blHockY))
                pathA.lineTo(pxS(blPawX), pxS(blPawY))
                pathA.lineTo(pxS(blPawX + 1.9f), pxS(blPawY))
                canvas.drawPath(pathA, strokePaint)
            }

            // Near front leg: Shoulder -> Elbow (back -X) -> Wrist (forward flex on lift) -> Paw (forward +X)!
            val flElbowX = lerp(chestX - 1.6f, (chestX + flPawX) * 0.5f - 2.0f, 0.40f + st * 0.5f) - liftA * 0.28f * notPose
            val flElbowY = lerp((chestY + flPawY) * 0.48f, -1.2f, st)
            val flWristX = lerp(flElbowX, flPawX, 0.62f) + liftA * 0.55f * notPose
            val flWristY = lerp(flElbowY, flPawY, 0.58f) - liftA * 0.38f * notPose
            strokePaint.color = if (st > 0.25f) moonCol else furCol
            strokePaint.strokeWidth = pxS(1.65f)
            pathA.reset()
            pathA.moveTo(pxS(chestX - 0.6f), pxS(chestY + 1.8f))
            pathA.lineTo(pxS(flElbowX), pxS(flElbowY))
            if (st > 0.30f) {
                pathA.lineTo(pxS(flPawX), pxS(flPawY))
            } else {
                pathA.quadTo(pxS(flWristX), pxS(flWristY), pxS(flPawX), pxS(flPawY))
            }
            pathA.lineTo(pxS(flPawX + 2.0f), pxS(flPawY))
            canvas.drawPath(pathA, strokePaint)

            // 5. Sculpted Triangular Wolf Head, Tapered Snout, Pointed Ears & Expressive Golden Soul-Eye!
            val headTilt = st * 14f - si * 6f + (if (happy) -5f else 0f)
            canvas.save()
            canvas.translate(pxS(headX), pxS(headY))
            canvas.rotate(headTilt)

            // Open-void triangular wolf head silhouette
            pathA.reset()
            pathA.moveTo(pxS(-3.8f), pxS(-2.2f))
            pathA.quadTo(pxS(0.2f), pxS(-3.6f), pxS(3.2f), pxS(-1.4f))
            pathA.lineTo(pxS(7.4f), pxS(-0.2f)) // Long graceful wolf snout
            pathA.lineTo(pxS(6.6f), pxS(1.5f))
            pathA.quadTo(pxS(2.0f), pxS(2.8f), pxS(-2.6f), pxS(2.2f))
            pathA.close()
            fillPaint.color = voidFill
            canvas.drawPath(pathA, fillPaint)

            // Crown & muzzle moonlit top edge
            strokePaint.color = moonCol
            strokePaint.strokeWidth = pxS(1.50f)
            pathB.reset()
            pathB.moveTo(pxS(-3.8f), pxS(-2.2f))
            pathB.quadTo(pxS(0.2f), pxS(-3.6f), pxS(3.2f), pxS(-1.4f))
            pathB.lineTo(pxS(7.4f), pxS(-0.2f))
            canvas.drawPath(pathB, strokePaint)

            // Warm firelit jaw & cheek ruff underside
            strokePaint.color = fireRimCol
            strokePaint.strokeWidth = pxS(1.25f)
            pathB.reset()
            pathB.moveTo(pxS(7.4f), pxS(-0.2f))
            pathB.lineTo(pxS(6.6f), pxS(1.5f))
            pathB.quadTo(pxS(2.0f), pxS(2.8f), pxS(-2.6f), pxS(2.2f))
            canvas.drawPath(pathB, strokePaint)

            // Twin pointed wolf ears (fold back contentedly during cat-stretch, perk up when petted!)
            val earFold = st * 2.2f - (if (happy) 0.9f else 0f)
            strokePaint.color = farFurCol
            strokePaint.strokeWidth = pxS(1.20f)
            pathB.reset()
            pathB.moveTo(pxS(-0.8f), pxS(-2.8f))
            pathB.lineTo(pxS(-2.4f - earFold - earFlick * 0.4f), pxS(-7.2f + earFold * 0.6f))
            pathB.lineTo(pxS(1.4f), pxS(-2.6f))
            canvas.drawPath(pathB, strokePaint)

            strokePaint.color = moonCol
            strokePaint.strokeWidth = pxS(1.35f)
            pathB.reset()
            pathB.moveTo(pxS(-2.6f), pxS(-2.4f))
            pathB.lineTo(pxS(-4.4f - earFold + earFlick * 0.5f), pxS(-7.6f + earFold * 0.65f))
            pathB.lineTo(pxS(-0.2f), pxS(-2.8f))
            canvas.drawPath(pathB, strokePaint)

            // Luminous nose point
            fillPaint.color = moonCol
            canvas.drawCircle(pxS(7.3f), pxS(-0.2f), pxS(0.80f), fillPaint)

            // Expressive Glowing Golden-Amber Wolf Soul-Eye!
            val isBlinking = w.blinkTimer <= 0f
            if (st > 0.35f || happy) {
                // Blissful upturned happy crescent eye during deep cat-stretch or petting!
                strokePaint.color = eyeCol
                strokePaint.strokeWidth = pxS(1.35f)
                pathB.reset()
                pathB.moveTo(pxS(0.6f), pxS(-0.2f))
                pathB.quadTo(pxS(2.0f), pxS(-1.6f), pxS(3.4f), pxS(-0.2f))
                canvas.drawPath(pathB, strokePaint)
            } else if (isBlinking) {
                strokePaint.color = eyeCol
                strokePaint.strokeWidth = pxS(1.20f)
                canvas.drawLine(pxS(0.7f), pxS(-0.4f), pxS(3.3f), pxS(-0.4f), strokePaint)
            } else {
                fillPaint.color = withAlpha(eyeCol, 64)
                canvas.drawCircle(pxS(2.0f), pxS(-0.5f), pxS(2.3f), fillPaint)
                pathB.reset()
                pathB.moveTo(pxS(0.6f), pxS(-0.5f))
                pathB.quadTo(pxS(2.0f), pxS(-1.7f), pxS(3.4f), pxS(-0.5f))
                pathB.quadTo(pxS(2.0f), pxS(0.6f), pxS(0.6f), pxS(-0.5f))
                pathB.close()
                fillPaint.color = withAlpha(eyeCol, 110)
                canvas.drawPath(pathB, fillPaint)
                strokePaint.color = eyeCol
                strokePaint.strokeWidth = pxS(1.20f)
                canvas.drawPath(pathB, strokePaint)
                fillPaint.color = Color.WHITE
                canvas.drawCircle(pxS(1.8f), pxS(-0.75f), pxS(0.45f), fillPaint)
            }

            // Delicate cold-night breath wisp puff during deep cat-stretch sigh!
            if (st > 0.62f) {
                val pU = ((st - 0.62f) / 0.38f).coerceIn(0f, 1f)
                val pA = (sin(pU * PI.toFloat()) * 70f).toInt().coerceIn(0, 80)
                strokePaint.color = withAlpha(moonCol, pA)
                strokePaint.strokeWidth = pxS(0.95f)
                canvas.drawCircle(pxS(9.4f + pU * 3.8f), pxS(-0.6f - pU * 2.8f), pxS(1.2f + pU * 1.4f), strokePaint)
            }

            canvas.restore()
        }

        canvas.restore()
    }

    /** Pixel-Pond-style Luminous Flowing Line-Art Gliding Woodland Owl (echoing Manta Ray & Veil Betta!). */
    private fun drawWoodlandGuests(canvas: Canvas, engine: CampfireEngine, biome: CampBiomeDef) {
        val owl = engine.owl
        if (owl.active) {
            val ox = pxX(owl.x)
            val oy = pxY(owl.y)
            val moonCol = biome.moonColor
            val wingCol = 0xFF9AC0DC.toInt()
            val secWingCol = 0xFF6B92B2.toInt()

            if (owl.state == 2) {
                // PERCHED BRIEFLY ON PINE TREETOP: pure open-void calligraphic owl outline & hollow ring eyes!
                fillPaint.color = 0xE604060A.toInt()
                rectF.set(ox - pxS(6.0f), oy - pxS(8.4f), ox + pxS(6.0f), oy + pxS(7.6f))
                canvas.drawRoundRect(rectF, pxS(5.6f), pxS(5.6f), fillPaint)
                strokePaint.color = wingCol
                strokePaint.strokeWidth = pxS(1.5f)
                canvas.drawRoundRect(rectF, pxS(5.6f), pxS(5.6f), strokePaint)
                // Graceful curved owl ear tufts
                strokePaint.color = moonCol
                strokePaint.strokeWidth = pxS(1.45f)
                canvas.drawLine(ox - pxS(3.8f), oy - pxS(7.6f), ox - pxS(6.0f), oy - pxS(11.4f), strokePaint)
                canvas.drawLine(ox + pxS(3.8f), oy - pxS(7.6f), ox + pxS(6.0f), oy - pxS(11.4f), strokePaint)
                // Flowing folded wing feather arcs
                strokePaint.color = secWingCol
                strokePaint.strokeWidth = pxS(1.25f)
                canvas.drawArc(
                    ox - pxS(4.8f), oy - pxS(2.2f), ox + pxS(4.8f), oy + pxS(6.2f),
                    15f, 150f, false, strokePaint,
                )
                if (owl.blinkTimer > 0f) {
                    // Pixel Pond luminous hollow golden ring eyes!
                    strokePaint.color = 0xFFFFCA66.toInt()
                    strokePaint.strokeWidth = pxS(1.35f)
                    canvas.drawCircle(ox - pxS(2.4f), oy - pxS(3.5f), pxS(1.65f), strokePaint)
                    canvas.drawCircle(ox + pxS(2.4f), oy - pxS(3.5f), pxS(1.65f), strokePaint)
                }
            } else {
                // UNIFIED CONTINUOUS 3D PARAMETRIC YAW GREAT HORNED OWL (ZERO POP Side <-> Front <-> Side!)
                val cosYaw = owl.facingBlend.coerceIn(-1f, 1f)
                val sinYaw = sqrt((1f - cosYaw * cosYaw).coerceAtLeast(0f))
                val g = owl.glideBlend
                val s = sin(owl.wingPhase)
                val sLag = sin(owl.wingPhase - 0.55f)
                val shimmer = sin(owl.wingPhase) * 1.3f

                val farSide = if (cosYaw >= 0f) -1f else 1f
                val nearSide = -farSide

                canvas.save()
                canvas.translate(ox, oy)
                canvas.rotate(owl.bankDeg)

                // 1. Far Wing (Z-sorted behind body!)
                drawOwlWing3D(canvas, farSide, cosYaw, sinYaw, g, s, sLag, shimmer, moonCol, wingCol, secWingCol)

                // 2. 3-Strand Fanned Flowing Owl Tail Feathers (projected continuously from side trail -> frontal peek!)
                strokePaint.color = secWingCol
                strokePaint.strokeWidth = pxS(1.18f)
                val tailRootX = -6.0f * cosYaw
                val tailRootY = lerp(1.2f, 3.4f, sinYaw)
                for (ti in -1..1) {
                    val tSpan = ti * 3.6f
                    val tLen = if (ti == 0) -14.8f else -13.6f
                    val tEndX = tLen * cosYaw + tSpan * sinYaw
                    val tEndY = lerp(1.4f + ti * 2.0f, 9.8f + (if (ti == 0) 0.8f else 0f), sinYaw)
                    canvas.drawLine(pxS(tailRootX + ti * 1.4f * sinYaw), pxS(tailRootY), pxS(tEndX), pxS(tEndY), strokePaint)
                }

                // 3. Continuously Morphing Open-Void Owl Body, Head, Twin Ear Tufts, Hooked Beak & Both Eyes!
                val bodyRx = hypot(6.8f * cosYaw, 4.6f * sinYaw)
                val bodyRy = lerp(3.4f, 4.4f, sinYaw)
                val bodyCy = lerp(0f, 1.0f, sinYaw)
                fillPaint.color = 0xEE04060A.toInt()
                rectF.set(pxS(-bodyRx), pxS(bodyCy - bodyRy), pxS(bodyRx), pxS(bodyCy + bodyRy))
                canvas.drawOval(rectF, fillPaint)
                strokePaint.color = wingCol
                strokePaint.strokeWidth = pxS(1.45f)
                canvas.drawOval(rectF, strokePaint)

                // Rounded owl head gliding smoothly along forward axis!
                val headX = 6.4f * cosYaw
                val headY = lerp(-1.0f, -3.3f, sinYaw)
                val headR = lerp(3.3f, 3.7f, sinYaw)
                canvas.drawCircle(pxS(headX), pxS(headY), pxS(headR), fillPaint)
                canvas.drawCircle(pxS(headX), pxS(headY), pxS(headR), strokePaint)

                // Twin curved moonlit great-horned owl ear tufts projected continuously in 3D!
                strokePaint.color = moonCol
                strokePaint.strokeWidth = pxS(1.22f)
                for (es in -1..1 step 2) {
                    val ef = es.toFloat()
                    val eBaseX = (5.4f + ef * 0.8f) * cosYaw + ef * 2.3f * sinYaw
                    val eBaseY = headY - 2.9f
                    val eMidX = (4.2f + ef * 0.9f) * cosYaw + ef * 3.9f * sinYaw
                    val eMidY = headY - 4.9f
                    val eTipX = (2.8f + ef * 1.1f) * cosYaw + ef * 5.2f * sinYaw
                    val eTipY = headY - 5.9f
                    pathA.reset()
                    pathA.moveTo(pxS(eBaseX), pxS(eBaseY))
                    pathA.quadTo(pxS(eMidX), pxS(eMidY), pxS(eTipX), pxS(eTipY))
                    canvas.drawPath(pathA, strokePaint)
                }

                // Crisp hooked golden owl beak gliding seamlessly from side profile -> frontal center!
                val bkBaseX = 9.2f * cosYaw
                val bkBaseY = lerp(-0.5f, -2.0f, sinYaw)
                val bkTipX = 11.2f * cosYaw
                val bkTipY = lerp(0.4f, -0.4f, sinYaw)
                strokePaint.color = 0xFFFFCA66.toInt()
                strokePaint.strokeWidth = pxS(1.18f)
                pathA.reset()
                pathA.moveTo(pxS(bkBaseX - 0.6f * sinYaw), pxS(bkBaseY))
                pathA.lineTo(pxS(bkTipX), pxS(bkTipY))
                pathA.lineTo(pxS(bkBaseX + 0.6f * sinYaw), pxS(bkBaseY + 1.3f * (1f - sinYaw)))
                canvas.drawPath(pathA, strokePaint)

                // BOTH Pixel Pond Luminous Hollow Golden Ring Eyes (far eye emerges organically during turns!)
                for (es in -1..1 step 2) {
                    val ef = es.toFloat()
                    val eyeVis = (sinYaw * 1.15f + ef * cosYaw * 0.85f + 0.15f).coerceIn(0f, 1f)
                    if (eyeVis > 0.08f) {
                        val ex = 7.4f * cosYaw + ef * 1.75f * sinYaw
                        val ey = lerp(-1.3f, -3.6f, sinYaw)
                        val eRx = 1.25f * (0.55f + 0.45f * eyeVis)
                        strokePaint.color = withAlpha(0xFFFFCA66.toInt(), (255f * eyeVis).toInt().coerceIn(0, 255))
                        strokePaint.strokeWidth = pxS(1.22f)
                        rectF.set(pxS(ex - eRx), pxS(ey - 1.25f), pxS(ex + eRx), pxS(ey + 1.25f))
                        canvas.drawOval(rectF, strokePaint)
                    }
                }

                // 4. Near Wing (Z-sorted cleanly in front of body!)
                drawOwlWing3D(canvas, nearSide, cosYaw, sinYaw, g, s, sLag, shimmer, moonCol, wingCol, secWingCol)

                canvas.restore()
            }
        }

        val moth = engine.moth
        if (moth.active) {
            val mx = engine.fireX + cos(moth.angle) * moth.orbitRx
            val my = (engine.fireY - 36f) + sin(moth.angle * 2f) * moth.orbitRy * 0.5f
            val u = (moth.age / moth.maxAge).coerceIn(0f, 1f)
            val env = min(min(u / 0.15f, (1f - u) / 0.15f), 1f)
            val flap = 0.35f + 0.65f * abs(sin(moth.wingPhase))
            val cx = pxX(mx)
            val cy = pxY(my)
            strokePaint.color = withAlpha(biome.fireInner, (210 * env).toInt())
            strokePaint.strokeWidth = pxS(1.25f)
            canvas.drawCircle(cx - pxS(2.5f * flap), cy - pxS(1.2f), pxS(2.0f * flap), strokePaint)
            canvas.drawCircle(cx + pxS(2.5f * flap), cy - pxS(1.2f), pxS(2.0f * flap), strokePaint)
        }
    }

    /** Zero-allocation continuous 3D yaw-projected broad M-arched owl wing with 3 slotted primary feathers! */
    private fun drawOwlWing3D(
        canvas: Canvas,
        side: Float,
        cosYaw: Float,
        sinYaw: Float,
        g: Float,
        s: Float,
        sLag: Float,
        shimmer: Float,
        moonCol: Int,
        wingCol: Int,
        secWingCol: Int,
    ) {
        val nearFactor = (0.5f + 0.5f * side * cosYaw).coerceIn(0f, 1f)
        val frontBoost = max(nearFactor, sinYaw)
        val glideSpread = side * cosYaw * g * 5.2f

        val rFwd0 = 2.2f; val rSpan0 = side * 3.0f; val rUp0 = -1.2f
        val rFwd1 = -4.2f; val rSpan1 = side * 2.8f; val rUp1 = 1.4f

        val wFwd = lerp(1.6f + s * 0.9f, 1.8f, g)
        val wSpan = side * lerp(11.6f, 12.6f, g)
        val wUp = lerp(-3.2f - s * 8.6f, -3.4f + shimmer * 0.5f, g) + glideSpread * 0.48f

        val tFwd = lerp(-8.4f - sLag * 2.1f, -9.4f, g)
        val tSpan = side * lerp(22.0f - abs(sLag) * 1.8f, 24.2f, g)
        val tUp = lerp(-1.8f - sLag * 13.8f, -3.6f + shimmer, g) + glideSpread

        val rx0 = rFwd0 * cosYaw + rSpan0 * sinYaw
        val ry0 = rUp0 + rSpan0 * cosYaw * 0.22f
        val rx1 = rFwd1 * cosYaw + rSpan1 * sinYaw
        val ry1 = rUp1 + rSpan1 * cosYaw * 0.22f

        val wx = wFwd * cosYaw + wSpan * sinYaw
        val wy = wUp + wSpan * cosYaw * 0.28f
        val tx = tFwd * cosYaw + tSpan * sinYaw
        val ty = tUp + tSpan * cosYaw * 0.28f

        val leadCtrl1X = (rx0 + wx) * 0.5f + 1.8f * cosYaw
        val leadCtrl1Y = lerp(ry0, wy, 0.58f) - 2.2f * sinYaw - 1.2f * abs(cosYaw)
        val leadCtrl2X = (wx + tx) * 0.52f + 1.4f * cosYaw
        val leadCtrl2Y = (wy + ty) * 0.50f - 1.5f
        val trailCtrlX = lerp(wx, rx1, 0.42f) - 2.8f * cosYaw
        val trailCtrlY = lerp(wy, ry1, 0.56f)

        pathA.reset()
        pathA.moveTo(pxS(rx0), pxS(ry0))
        pathA.quadTo(pxS(leadCtrl1X), pxS(leadCtrl1Y), pxS(wx), pxS(wy))
        pathA.quadTo(pxS(leadCtrl2X), pxS(leadCtrl2Y), pxS(tx), pxS(ty))
        pathA.quadTo(pxS(trailCtrlX), pxS(trailCtrlY), pxS(rx1), pxS(ry1))
        pathA.close()
        val fillAlpha = (182f + 42f * frontBoost).toInt().coerceIn(170, 226)
        fillPaint.color = withAlpha(0xFF04060A.toInt(), fillAlpha)
        canvas.drawPath(pathA, fillPaint)

        strokePaint.color = if (frontBoost > 0.45f) moonCol else wingCol
        strokePaint.strokeWidth = pxS(1.42f + 0.32f * frontBoost)
        pathB.reset()
        pathB.moveTo(pxS(rx0), pxS(ry0))
        pathB.quadTo(pxS(leadCtrl1X), pxS(leadCtrl1Y), pxS(wx), pxS(wy))
        pathB.quadTo(pxS(leadCtrl2X), pxS(leadCtrl2Y), pxS(tx), pxS(ty))
        canvas.drawPath(pathB, strokePaint)

        strokePaint.color = if (frontBoost > 0.45f) wingCol else secWingCol
        strokePaint.strokeWidth = pxS(1.08f + 0.16f * frontBoost)
        pathB.reset()
        pathB.moveTo(pxS(tx), pxS(ty))
        pathB.quadTo(pxS(trailCtrlX), pxS(trailCtrlY), pxS(rx1), pxS(ry1))
        canvas.drawPath(pathB, strokePaint)

        strokePaint.color = withAlpha(secWingCol, (140f + 55f * frontBoost).toInt().coerceIn(120, 200))
        strokePaint.strokeWidth = pxS(0.95f)
        pathB.reset()
        pathB.moveTo(pxS(lerp(rx0, rx1, 0.45f)), pxS(lerp(ry0, ry1, 0.45f)))
        pathB.quadTo(pxS(lerp(rx0, wx, 0.72f)), pxS(lerp(ry0, wy, 0.65f)), pxS(lerp(wx, tx, 0.56f)), pxS(lerp(wy, ty, 0.56f) + 1.2f))
        canvas.drawPath(pathB, strokePaint)

        val tipOutX = -3.8f * cosYaw + side * 3.5f * sinYaw
        val tipDirY = if (ty < 0f) -1f else 1f
        strokePaint.color = withAlpha(if (frontBoost > 0.45f) moonCol else wingCol, 210)
        strokePaint.strokeWidth = pxS(1.02f)
        canvas.drawLine(pxS(tx - tipOutX * 0.12f), pxS(ty), pxS(tx + tipOutX), pxS(ty + tipDirY * 1.1f - 1.2f * sinYaw), strokePaint)
        canvas.drawLine(pxS(tx - tipOutX * 0.22f), pxS(ty + 1.0f), pxS(tx + tipOutX * 0.86f), pxS(ty + 1.0f + tipDirY * 0.4f), strokePaint)
        canvas.drawLine(pxS(tx - tipOutX * 0.34f), pxS(ty + 2.0f), pxS(tx + tipOutX * 0.62f), pxS(ty + 2.6f), strokePaint)
    }

    private fun drawFallingLeaves(canvas: Canvas, engine: CampfireEngine, biome: CampBiomeDef) {
        fillPaint.color = withAlpha(biome.leafColor, 195)
        for (lf in engine.leaves) {
            if (!lf.active) continue
            val cx = pxX(lf.x)
            val cy = pxY(lf.y)
            val r = pxS(lf.size)
            canvas.save()
            canvas.rotate(sin(lf.phase) * 40f, cx, cy)
            rectF.set(cx - r, cy - r * 0.52f, cx + r, cy + r * 0.52f)
            canvas.drawOval(rectF, fillPaint)
            canvas.restore()
        }
    }

    private fun drawTouchSparks(canvas: Canvas, engine: CampfireEngine, biome: CampBiomeDef) {
        for (ts in engine.touchSparks) {
            if (!ts.active) continue
            val u = (ts.age / ts.maxAge).coerceIn(0f, 1f)
            val a = ((1f - u) * 210f).toInt().coerceIn(0, 255)
            val col = if (ts.warm) biome.fireInner else biome.fireflyPrimary
            strokePaint.color = withAlpha(col, a)
            strokePaint.strokeWidth = pxS(1.5f)
            canvas.drawCircle(pxX(ts.x), pxY(ts.y), pxS(5f + u * 26f), strokePaint)
        }
    }

    private fun drawBiomeBanner(canvas: Canvas, widthPx: Int, engine: CampfireEngine, biome: CampBiomeDef) {
        val alpha = (engine.bannerTimer / 0.7f).coerceIn(0f, 1f)
        val aBg = (205 * alpha).toInt()
        val aTx = (242 * alpha).toInt()
        val pillW = pxS(186f)
        val pillH = pxS(36f)
        val cx = widthPx * 0.5f
        val y0 = pxS(44f)

        rectF.set(cx - pillW * 0.5f, y0, cx + pillW * 0.5f, y0 + pillH)
        fillPaint.color = Color.argb(aBg, 14, 18, 24)
        canvas.drawRoundRect(rectF, pillH * 0.5f, pillH * 0.5f, fillPaint)
        strokePaint.color = withAlpha(biome.fireInner, (145 * alpha).toInt())
        strokePaint.strokeWidth = pxS(1.4f)
        canvas.drawRoundRect(rectF, pillH * 0.5f, pillH * 0.5f, strokePaint)

        textPaint.color = Color.argb(aTx, 244, 246, 250)
        textPaint.textSize = pxS(11.5f)
        canvas.drawText(biome.name, cx, y0 + pxS(16f), textPaint)

        val count = CampBiomeId.entries.size
        val dotSpacing = pxS(11f)
        val startX = cx - ((count - 1) * dotSpacing) * 0.5f
        val dotY = y0 + pxS(26.5f)
        for (i in 0 until count) {
            val active = i == engine.activeBiome.index
            fillPaint.color = if (active) withAlpha(biome.fireInner, aTx) else Color.argb((110 * alpha).toInt(), 180, 196, 210)
            canvas.drawCircle(startX + i * dotSpacing, dotY, pxS(if (active) 2.5f else 1.7f), fillPaint)
        }
    }

    private fun lerp(a: Float, b: Float, u: Float): Float = a + (b - a) * u

    private fun withAlpha(color: Int, alpha: Int): Int =
        (color and 0x00FFFFFF) or (alpha.coerceIn(0, 255) shl 24)

    private fun dimColor(color: Int, factor: Float): Int {
        val r = (Color.red(color) * factor).toInt().coerceIn(0, 255)
        val g = (Color.green(color) * factor).toInt().coerceIn(0, 255)
        val b = (Color.blue(color) * factor).toInt().coerceIn(0, 255)
        return Color.rgb(r, g, b)
    }
}
