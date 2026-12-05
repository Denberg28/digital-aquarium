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
import kotlin.math.cos
import kotlin.math.min
import kotlin.math.sin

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
    private val ribWidths = floatArrayOf(8.6f, 9.2f, 8.0f, 6.2f)
    private val toothSlits = floatArrayOf(-2.2f, 0.8f, 3.8f)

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
                    val topY = gy - (140f + (i % 3) * 34f)
                    strokePaint.color = if (i % 2 == 0) biome.treeNear else biome.treeFar
                    strokePaint.strokeWidth = pxS(7.2f - (i % 3) * 1.4f)
                    canvas.drawLine(pxX(bx), pxY(gy + 8f), pxX(bx + sway * 0.55f), pxY(topY), strokePaint)
                    strokePaint.color = withAlpha(biome.treeHighlight, 118)
                    strokePaint.strokeWidth = pxS(1.5f)
                    canvas.drawLine(pxX(bx + 2.3f), pxY(gy), pxX(bx + 2.3f + sway * 0.55f), pxY(topY + 14f), strokePaint)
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
        strokePaint.color = fillCol
        strokePaint.strokeWidth = pxS(4.8f)
        canvas.drawLine(pxX(xU), pxY(baseYU), pxX(xU), pxY(baseYU - heightU * 0.22f), strokePaint)

        fillPaint.color = fillCol
        for (tier in 0..2) {
            val tFrac = tier / 3f
            val yBot = baseYU - heightU * (0.14f + tFrac * 0.26f)
            val yTop = yBot - heightU * (0.42f - tFrac * 0.04f)
            val tw = halfW * (1f - tFrac * 0.24f)
            val sw = swayU * (0.35f + tFrac * 0.35f)

            pathA.reset()
            pathA.moveTo(pxX(xU + sw), pxY(yTop))
            pathA.lineTo(pxX(xU - tw), pxY(yBot))
            pathA.lineTo(pxX(xU + tw), pxY(yBot))
            pathA.close()
            canvas.drawPath(pathA, fillPaint)

            if (hiCol != null && tier == 2) {
                strokePaint.color = withAlpha(hiCol, 110)
                strokePaint.strokeWidth = pxS(1.3f)
                canvas.drawLine(pxX(xU + sw), pxY(yTop), pxX(xU + tw * 0.75f), pxY(yBot - 4f), strokePaint)
            }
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
        strokePaint.strokeWidth = pxS(1.8f)
        canvas.drawPath(pathB, strokePaint)

        if (biome.isLakeMirror) {
            val lakeY = engine.groundBaseY + 26f
            for (ri in 0..4) {
                val ry = lakeY + ri * 7f
                val rw = (22f - ri * 3.2f) * (0.9f + 0.1f * sin(engine.simTime * 2.6f + ri))
                strokePaint.color = withAlpha(biome.fireInner, 84 - ri * 14)
                strokePaint.strokeWidth = pxS(1.5f)
                canvas.drawLine(pxX(engine.fireX - rw), pxY(ry), pxX(engine.fireX + rw), pxY(ry), strokePaint)
            }
        }

        // Swaying meadow grass blades
        val grassFracs = floatArrayOf(0.05f, 0.11f, 0.22f, 0.30f, 0.74f, 0.83f, 0.92f)
        for (i in grassFracs.indices) {
            val gx = w * grassFracs[i]
            val gy = CampfireCatalog.groundSurfaceY(gx, w, engine.groundBaseY, engine.activeBiome) + 2f
            val gh = 10f + (i % 3) * 4.2f
            val sway = sin(engine.simTime * 1.3f + i * 1.3f) * 2.2f + engine.windStrength * 3.0f
            strokePaint.color = biome.grassColor
            strokePaint.strokeWidth = pxS(1.4f)
            canvas.drawLine(pxX(gx), pxY(gy), pxX(gx + sway), pxY(gy - gh), strokePaint)
            canvas.drawLine(pxX(gx + 3.2f), pxY(gy), pxX(gx + 3.2f + sway * 0.8f + 1.8f), pxY(gy - gh * 0.70f), strokePaint)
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
                    withAlpha(biome.fireInner, if (powerSave) 48 else 72),
                    withAlpha(biome.fireOuter, if (powerSave) 18 else 32),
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

    private fun drawSittingLogAndGear(
        canvas: Canvas,
        engine: CampfireEngine,
        style: SkeletonStyleDef,
        biome: CampBiomeDef,
    ) {
        val lx = engine.heroX
        val ly = engine.heroY + 2f

        // 1. Leaning wooden explorer's walking staff + warm swaying trail lantern
        val sx0 = lx - 28f
        val sy0 = ly + 11f
        val sx1 = lx - 38f
        val sy1 = ly - 58f
        strokePaint.color = 0xFF7B573C.toInt()
        strokePaint.strokeWidth = pxS(3.0f)
        canvas.drawLine(pxX(sx0), pxY(sy0), pxX(sx1), pxY(sy1), strokePaint)
        val lanSwing = sin(engine.simTime * 1.4f) * 2.0f + engine.windStrength * 2.2f
        val lxHook = sx1 + 10f
        strokePaint.strokeWidth = pxS(1.8f)
        canvas.drawLine(pxX(sx1), pxY(sy1 + 2f), pxX(lxHook), pxY(sy1 + 2f), strokePaint)
        val lanX = lxHook + lanSwing
        val lanY = sy1 + 14f
        canvas.drawLine(pxX(lxHook), pxY(sy1 + 2f), pxX(lanX), pxY(lanY - 5f), strokePaint)

        val lanPulse = 0.88f + 0.12f * sin(engine.simTime * 3.6f)
        fillPaint.color = withAlpha(0xFFFFCA68.toInt(), (44 * lanPulse).toInt())
        canvas.drawCircle(pxX(lanX), pxY(lanY), pxS(16f), fillPaint)
        fillPaint.color = 0xFFFFE49E.toInt()
        rectF.set(pxX(lanX - 3.4f), pxY(lanY - 4.8f), pxX(lanX + 3.4f), pxY(lanY + 4.8f))
        canvas.drawRoundRect(rectF, pxS(2f), pxS(2f), fillPaint)
        strokePaint.color = 0xFFAA7C4E.toInt()
        strokePaint.strokeWidth = pxS(1.3f)
        canvas.drawRoundRect(rectF, pxS(2f), pxS(2f), strokePaint)

        // 2. Cozy traveler's backpack & bedroll resting behind the log
        fillPaint.color = 0xFF261E18.toInt()
        rectF.set(pxX(lx - 37f), pxY(ly - 2f), pxX(lx - 22f), pxY(ly + 12f))
        canvas.drawRoundRect(rectF, pxS(4f), pxS(4f), fillPaint)
        strokePaint.color = 0xFF8C6648.toInt()
        strokePaint.strokeWidth = pxS(1.6f)
        canvas.drawRoundRect(rectF, pxS(4f), pxS(4f), strokePaint)
        // Rolled bedroll atop pack
        fillPaint.color = dimColor(style.scarfColor, 0.72f)
        rectF.set(pxX(lx - 36f), pxY(ly - 7f), pxX(lx - 23f), pxY(ly - 1f))
        canvas.drawRoundRect(rectF, pxS(3f), pxS(3f), fillPaint)

        // 3. Fallen mossy sitting log with warm firelit edge
        rectF.set(pxX(lx - 24f), pxY(ly - 5f), pxX(lx + 24f), pxY(ly + 12f))
        fillPaint.color = 0xFF261912.toInt()
        canvas.drawRoundRect(rectF, pxS(7.5f), pxS(7.5f), fillPaint)
        strokePaint.color = 0xFF724B34.toInt()
        strokePaint.strokeWidth = pxS(2.0f)
        canvas.drawRoundRect(rectF, pxS(7.5f), pxS(7.5f), strokePaint)
        // Subtle bark grain lines
        strokePaint.color = 0xFF4C3222.toInt()
        strokePaint.strokeWidth = pxS(1.1f)
        canvas.drawLine(pxX(lx - 8f), pxY(ly + 2f), pxX(lx + 12f), pxY(ly + 2f), strokePaint)
        canvas.drawLine(pxX(lx - 2f), pxY(ly + 7f), pxX(lx + 16f), pxY(ly + 7f), strokePaint)
        // Warm firelight highlight on right edge of log facing the bonfire!
        strokePaint.color = withAlpha(biome.fireInner, (110 * engine.fireFlicker).toInt())
        strokePaint.strokeWidth = pxS(1.5f)
        canvas.drawLine(pxX(lx + 10f), pxY(ly - 4.5f), pxX(lx + 22f), pxY(ly - 2.0f), strokePaint)
        // Cut wood rings on left end
        fillPaint.color = 0xFF3E291C.toInt()
        canvas.drawCircle(pxX(lx - 20f), pxY(ly + 3.5f), pxS(7.0f), fillPaint)
        strokePaint.color = 0xFF9C6D4B.toInt()
        strokePaint.strokeWidth = pxS(1.4f)
        canvas.drawCircle(pxX(lx - 20f), pxY(ly + 3.5f), pxS(7.0f), strokePaint)
        canvas.drawCircle(pxX(lx - 20f), pxY(ly + 3.5f), pxS(3.2f), strokePaint)

        // 4. Neat stacked camp firewood pile right beside the backpack & log (source for ADD_WOOD!)
        val stackX = lx - 28f
        val stackY = ly + 12f
        for (i in firewoodStackX.indices) {
            val wx = stackX + firewoodStackX[i]
            val wy = stackY + firewoodStackY[i]
            fillPaint.color = 0xFF4C301F.toInt()
            canvas.drawCircle(pxX(wx), pxY(wy), pxS(2.7f), fillPaint)
            fillPaint.color = 0xFFAD7D54.toInt()
            canvas.drawCircle(pxX(wx + 0.3f), pxY(wy - 0.2f), pxS(1.7f), fillPaint)
            strokePaint.color = 0xFF7B5236.toInt()
            strokePaint.strokeWidth = pxS(0.95f)
            canvas.drawCircle(pxX(wx), pxY(wy), pxS(2.7f), strokePaint)
        }
    }

    // -----------------------------------------------------------------------
    // ICONIC ADVENTURER'S SWORD PIERCING THE GROUND BESIDE THE BONFIRE!
    // -----------------------------------------------------------------------
    private fun drawPiercedSword(canvas: Canvas, engine: CampfireEngine, biome: CampBiomeDef) {
        val sx = engine.swordX
        val sy = engine.swordY
        val glint = 0.55f + 0.45f * sin(engine.simTime * 2.8f)

        canvas.save()
        // Heroic slight diagonal lean away from the flames
        canvas.rotate(12f, pxX(sx), pxY(sy))

        // Tiny mossy soil mound where the blade pierces the earth
        fillPaint.color = biome.groundFill
        rectF.set(pxX(sx - 8f), pxY(sy - 3f), pxX(sx + 8f), pxY(sy + 4f))
        canvas.drawOval(rectF, fillPaint)
        strokePaint.color = biome.groundEdge
        strokePaint.strokeWidth = pxS(1.4f)
        canvas.drawArc(rectF, 180f, 180f, false, strokePaint)

        // Tapered steel blade rising out of the ground
        pathA.reset()
        pathA.moveTo(pxX(sx - 2.0f), pxY(sy))
        pathA.lineTo(pxX(sx - 3.2f), pxY(sy - 34f))
        pathA.lineTo(pxX(sx + 3.2f), pxY(sy - 34f))
        pathA.lineTo(pxX(sx + 2.0f), pxY(sy))
        pathA.close()
        fillPaint.color = 0xFF2A3644.toInt()
        canvas.drawPath(pathA, fillPaint)
        strokePaint.color = 0xFFD4E2EE.toInt()
        strokePaint.strokeWidth = pxS(1.6f)
        canvas.drawPath(pathA, strokePaint)

        // Warm dynamic firelight edge glint along the fire-facing (left) blade bevel!
        strokePaint.color = withAlpha(biome.fireInner, (150 * glint * engine.fireFlicker).toInt().coerceIn(50, 220))
        strokePaint.strokeWidth = pxS(1.5f)
        canvas.drawLine(pxX(sx - 2.8f), pxY(sy - 32f), pxX(sx - 1.9f), pxY(sy - 3f), strokePaint)
        // Central fuller groove
        strokePaint.color = 0xFF6B849A.toInt()
        strokePaint.strokeWidth = pxS(1.0f)
        canvas.drawLine(pxX(sx), pxY(sy - 32f), pxX(sx), pxY(sy - 8f), strokePaint)

        // Sculpted curved adventurer's crossguard
        strokePaint.color = 0xFFC29B62.toInt()
        strokePaint.strokeWidth = pxS(3.2f)
        pathB.reset()
        pathB.moveTo(pxX(sx - 11.5f), pxY(sy - 33f))
        pathB.quadTo(pxX(sx), pxY(sy - 36.5f), pxX(sx + 11.5f), pxY(sy - 33f))
        canvas.drawPath(pathB, strokePaint)

        // Wrapped leather grip + gleaming pommel orb
        strokePaint.color = 0xFF7B4C34.toInt()
        strokePaint.strokeWidth = pxS(3.0f)
        canvas.drawLine(pxX(sx), pxY(sy - 36f), pxX(sx), pxY(sy - 48f), strokePaint)
        fillPaint.color = 0xFFE6BE7A.toInt()
        canvas.drawCircle(pxX(sx), pxY(sy - 50f), pxS(2.9f), fillPaint)
        fillPaint.color = withAlpha(biome.fireCore, (180 * glint).toInt())
        canvas.drawCircle(pxX(sx - 0.6f), pxY(sy - 50.6f), pxS(1.1f), fillPaint)

        canvas.restore()
    }

    // -----------------------------------------------------------------------
    // MARROW — Armored Living Adventurer Skeleton (Pauldrons, Open-Rib Cuirass,
    // Cuffed Gloves/Gauntlets, Rugged Boots, Smooth Log-Hop & Zero-Snap Props!)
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
        val breath = sin(t * 1.75f) * 0.9f

        val hipX = engine.heroX + engine.hipOffX
        val hipY = engine.heroY + engine.hipOffY
        val shoulderX = hipX + engine.torsoLean
        val shoulderY = hipY - 25f + breath

        val lElX = engine.heroX + engine.lElbowX
        val lElY = engine.heroY + engine.lElbowY
        val lHx = engine.heroX + engine.lHandX
        val lHy = engine.heroY + engine.lHandY

        val rElX = engine.heroX + engine.rElbowX
        val rElY = engine.heroY + engine.rElbowY
        val rHx = engine.heroX + engine.rHandX
        val rHy = engine.heroY + engine.rHandY

        // 1. Tattered Adventurer's Cloak hem gently fluttering behind Marrow's back
        val cloakSway = sin(engine.scarfPhase * 0.72f) * 2.2f + engine.windStrength * 3.8f
        pathA.reset()
        pathA.moveTo(pxX(shoulderX - 5.5f), pxY(shoulderY + 2f))
        pathA.quadTo(
            pxX(hipX - 14.5f - cloakSway * 0.5f), pxY(hipY - 7f),
            pxX(hipX - 17.5f - cloakSway), pxY(hipY + 9.5f - sb * 4f),
        )
        pathA.lineTo(pxX(hipX - 4.5f), pxY(hipY + 7.5f - sb * 3f))
        pathA.lineTo(pxX(hipX - 1.5f), pxY(hipY - 2f))
        pathA.close()
        fillPaint.color = dimColor(style.scarfColor, 0.44f)
        canvas.drawPath(pathA, fillPaint)
        strokePaint.color = dimColor(style.scarfAccent, 0.56f)
        strokePaint.strokeWidth = pxS(1.1f)
        canvas.drawPath(pathA, strokePaint)

        // 2. Back Arm (Left Arm) + Cuffed Armored Glove/Gauntlet (behind torso for natural depth)
        drawArmoredArmAndGlove(
            canvas,
            shoulderX - 3.6f, shoulderY + 2.2f,
            lElX, lElY,
            lHx, lHy,
            style, biome, engine.fireFlicker,
            isFront = false,
        )

        // 3. Articulated Legs + Steel Knee-Cops + Rugged Cuffed Adventurer Boots
        //    Cleanly lifts & tucks during seatHopArc so boots clear the log naturally!
        val swingAmt = (1f - sb).coerceIn(0f, 1f) * (1f - (hop / 12f).coerceIn(0f, 1f))
        val swingA = sin(engine.legSwingPhase) * 3.1f * swingAmt
        val swingB = sin(engine.legSwingPhase + 2.1f) * 3.1f * swingAmt
        val hopTuck = hop * 0.42f

        // Back leg: ON_LOG dangling -> BELOW_LOG relaxed leg stretched toward bonfire
        val kneeBx = lerp(hipX + 9.5f, hipX + 16.5f, sb) + hop * 0.16f
        val kneeBy = lerp(hipY + 4.5f, hipY + 2.5f, sb) - hopTuck * 0.7f
        val footBx = lerp(kneeBx + 1.5f + swingB, hipX + 30.5f, sb) - hop * 0.12f
        val footBy = lerp(kneeBy + 14.0f, hipY + 4.8f, sb) - hopTuck * 0.55f
        drawArmoredLegAndBoot(
            canvas,
            hipX + 1.5f, hipY + 0.5f,
            kneeBx, kneeBy,
            footBx, footBy,
            style, biome, engine.fireFlicker,
            isFront = false,
            toeUp = sb > 0.55f && hop < 2f,
        )

        // Front leg: ON_LOG dangling -> BELOW_LOG knee bent up comfortably
        val kneeAx = lerp(hipX + 6.0f, hipX + 12.0f, sb) + hop * 0.22f
        val kneeAy = lerp(hipY + 5.2f, hipY - 8.2f, sb) - hopTuck
        val footAx = lerp(kneeAx + 1.0f + swingA, hipX + 20.5f, sb) - hop * 0.08f
        val footAy = lerp(kneeAy + 14.0f, hipY + 4.6f, sb) - hopTuck * 0.65f
        drawArmoredLegAndBoot(
            canvas,
            hipX - 1.4f, hipY + 0.5f,
            kneeAx, kneeAy,
            footAx, footAy,
            style, biome, engine.fireFlicker,
            isFront = true,
            toeUp = false,
        )

        // 4. Anatomical Pelvis + Segmented Spine + Glowing Ember-Heart + 4 Tapered Ribs
        //    (Kept unmistakably visible inside Marrow's open-rib adventurer breastplate!)
        strokePaint.color = style.bonePrimary
        strokePaint.strokeWidth = pxS(2.0f)
        rectF.set(pxX(hipX - 5.8f), pxY(hipY - 2.6f), pxX(hipX + 5.8f), pxY(hipY + 2.6f))
        fillPaint.color = 0xFF0A0D14.toInt()
        canvas.drawRoundRect(rectF, pxS(2.8f), pxS(2.8f), fillPaint)
        canvas.drawRoundRect(rectF, pxS(2.8f), pxS(2.8f), strokePaint)

        // Segmented lumbar & thoracic vertebrae
        strokePaint.strokeWidth = pxS(2.2f)
        canvas.drawLine(pxX(hipX), pxY(hipY - 2f), pxX(shoulderX), pxY(shoulderY), strokePaint)
        for (vi in 1..4) {
            val vf = vi / 5f
            val vx = lerp(hipX, shoulderX, vf)
            val vy = lerp(hipY - 2f, shoulderY, vf)
            fillPaint.color = style.boneHighlight
            canvas.drawCircle(pxX(vx), pxY(vy), pxS(1.35f), fillPaint)
        }

        // Pulsing Warm Soul Ember-Heart inside Thoracic Cage
        val heartPulse = 0.80f + 0.20f * sin(t * 2.4f)
        val heartX = lerp(hipX, shoulderX, 0.62f) + 1.4f
        val heartY = lerp(hipY, shoulderY, 0.62f)
        fillPaint.color = withAlpha(style.heartGlow, (54 * heartPulse).toInt())
        canvas.drawCircle(pxX(heartX), pxY(heartY), pxS(8.4f), fillPaint)
        fillPaint.color = withAlpha(style.heartGlow, (212 * heartPulse).toInt())
        canvas.drawCircle(pxX(heartX), pxY(heartY), pxS(2.4f * heartPulse), fillPaint)

        // Collarbones + central sternum + 4 curved ribs
        strokePaint.color = style.bonePrimary
        strokePaint.strokeWidth = pxS(1.9f)
        canvas.drawLine(pxX(shoulderX - 8.2f), pxY(shoulderY + 1.2f), pxX(shoulderX + 8.2f), pxY(shoulderY + 1.2f), strokePaint)
        canvas.drawLine(pxX(shoulderX + 1.5f), pxY(shoulderY + 2f), pxX(shoulderX + 0.8f), pxY(shoulderY + 15.0f), strokePaint)
        for (ri in 0..3) {
            val rf = 0.16f + ri * 0.18f
            val rx = lerp(shoulderX, hipX, rf)
            val ry = shoulderY + 3.8f + ri * 4.0f
            val rw = ribWidths[ri]
            strokePaint.strokeWidth = pxS(1.90f - ri * 0.12f)
            rectF.set(pxX(rx - rw), pxY(ry - 1.7f), pxX(rx + rw), pxY(ry + 2.5f))
            canvas.drawArc(rectF, 12f, 156f, false, strokePaint)
        }

        // 5. Adventurer Armor Harness: Open-Rib Breastplate Collar, Side Cuirass Flanks,
        //    Diagonal Bandolier, Brass-Buckled Waist Belt, Hip Tassets & Layered Pauldrons!
        drawTorsoArmorAndPauldrons(canvas, shoulderX, shoulderY, hipX, hipY, style, biome, engine.fireFlicker)

        // 6. Flowing Adventurer's Scarf rippling softly behind shoulders
        val scBaseX = shoulderX - 0.5f
        val scBaseY = shoulderY + 0.2f
        val scMidX = scBaseX - 13f - engine.windStrength * 5f
        val scMidY = scBaseY + 4.5f + sin(engine.scarfPhase) * 2.4f
        val scTipX = scMidX - 13f - engine.windStrength * 7f
        val scTipY = scMidY + 3f + sin(engine.scarfPhase - 1.2f) * 3.8f
        strokePaint.color = style.scarfColor
        strokePaint.strokeWidth = pxS(4.0f)
        canvas.drawLine(pxX(scBaseX - 6.5f), pxY(scBaseY), pxX(scBaseX + 7.0f), pxY(scBaseY + 1f), strokePaint)
        pathA.reset()
        pathA.moveTo(pxX(scBaseX - 4f), pxY(scBaseY + 1f))
        pathA.quadTo(pxX(scMidX), pxY(scMidY), pxX(scTipX), pxY(scTipY))
        strokePaint.strokeWidth = pxS(3.6f)
        canvas.drawPath(pathA, strokePaint)
        strokePaint.color = style.scarfAccent
        strokePaint.strokeWidth = pxS(1.3f)
        canvas.drawPath(pathA, strokePaint)

        // 7. Smoothly Blended Living Activity Props (Beer, Book, Harp, Firewood) + Rib Drips
        drawActivityPropsAndDrips(canvas, engine, lHx, lHy, rHx, rHy, t)

        // 8. Front Arm (Right Arm) + Armored Gauntlet/Glove (over props so hand grips cleanly!)
        drawArmoredArmAndGlove(
            canvas,
            shoulderX + 3.4f, shoulderY + 2.2f,
            rElX, rElY,
            rHx, rHy,
            style, biome, engine.fireFlicker,
            isFront = true,
        )

        // 9. Sculpted Anatomical Skull (Cranium + Cheekbones + Nasal Cavity + Tooth Slits + Living Gaze)
        val skullX = shoulderX + 1.2f
        val skullY = shoulderY - 14.5f
        canvas.save()
        canvas.rotate(engine.headTiltDeg, pxX(skullX), pxY(skullY + 10f))

        // Neck cervical bone
        strokePaint.color = style.bonePrimary
        strokePaint.strokeWidth = pxS(2.4f)
        canvas.drawLine(pxX(skullX - 0.5f), pxY(skullY + 9f), pxX(shoulderX), pxY(shoulderY), strokePaint)

        // Sculpted Cranium Dome
        fillPaint.color = 0xFF0A0D14.toInt()
        rectF.set(pxX(skullX - 10.6f), pxY(skullY - 12.2f), pxX(skullX + 10.6f), pxY(skullY + 7.2f))
        canvas.drawRoundRect(rectF, pxS(10.2f), pxS(9.8f), fillPaint)
        strokePaint.color = style.bonePrimary
        strokePaint.strokeWidth = pxS(2.4f)
        canvas.drawRoundRect(rectF, pxS(10.2f), pxS(9.8f), strokePaint)

        // Warm firelight rim highlight along fire-facing right cranium contour
        strokePaint.color = withAlpha(biome.fireInner, (125 * engine.fireFlicker).toInt().coerceIn(40, 185))
        strokePaint.strokeWidth = pxS(1.35f)
        canvas.drawArc(rectF, -42f, 76f, false, strokePaint)

        // Sleek Lower Jaw + 3 Delicate Tooth Notches
        fillPaint.color = 0xFF0A0D14.toInt()
        rectF.set(pxX(skullX - 5.8f), pxY(skullY + 5.6f), pxX(skullX + 6.8f), pxY(skullY + 11.0f))
        canvas.drawRoundRect(rectF, pxS(2.8f), pxS(2.8f), fillPaint)
        strokePaint.color = style.bonePrimary
        strokePaint.strokeWidth = pxS(2.0f)
        canvas.drawRoundRect(rectF, pxS(2.8f), pxS(2.8f), strokePaint)
        strokePaint.strokeWidth = pxS(1.1f)
        for (tx in toothSlits) {
            canvas.drawLine(pxX(skullX + tx), pxY(skullY + 6.4f), pxX(skullX + tx), pxY(skullY + 10.2f), strokePaint)
        }

        // Tiny anatomical dark nasal cavity triangle between eyes
        fillPaint.color = 0xFF1A222E.toInt()
        pathA.reset()
        pathA.moveTo(pxX(skullX + 0.8f), pxY(skullY + 1.8f))
        pathA.lineTo(pxX(skullX - 0.8f), pxY(skullY + 4.4f))
        pathA.lineTo(pxX(skullX + 2.4f), pxY(skullY + 4.4f))
        pathA.close()
        canvas.drawPath(pathA, fillPaint)

        // Expressive Dark Eye Sockets + Glowing Soul-Ember Pupils
        val lxOff = engine.eyeLookX * 2.1f
        val lyOff = engine.eyeLookY * 1.8f
        val sockL = skullX - 3.6f
        val sockR = skullX + 4.8f
        val sockY = skullY - 1.5f

        fillPaint.color = 0xFF05070B.toInt()
        canvas.drawCircle(pxX(sockL), pxY(sockY), pxS(3.2f), fillPaint)
        canvas.drawCircle(pxX(sockR), pxY(sockY), pxS(3.2f), fillPaint)

        val eyeL = sockL + lxOff * 0.65f
        val eyeR = sockR + lxOff * 0.65f
        val eyeY = sockY + lyOff * 0.65f
        val eyeR_u = 2.1f

        if (engine.heroBlink >= 0.7f) {
            strokePaint.color = style.eyeGlow
            strokePaint.strokeWidth = pxS(1.8f)
            canvas.drawLine(pxX(sockL - 2.2f), pxY(sockY), pxX(sockL + 2.2f), pxY(sockY), strokePaint)
            canvas.drawLine(pxX(sockR - 2.2f), pxY(sockY), pxX(sockR + 2.2f), pxY(sockY), strokePaint)
        } else {
            fillPaint.color = withAlpha(style.eyeGlow, 52)
            canvas.drawCircle(pxX(eyeL), pxY(eyeY), pxS(eyeR_u * 2.1f), fillPaint)
            canvas.drawCircle(pxX(eyeR), pxY(eyeY), pxS(eyeR_u * 2.1f), fillPaint)
            fillPaint.color = style.eyeGlow
            canvas.drawCircle(pxX(eyeL), pxY(eyeY), pxS(eyeR_u), fillPaint)
            canvas.drawCircle(pxX(eyeR), pxY(eyeY), pxS(eyeR_u), fillPaint)
            fillPaint.color = Color.WHITE
            canvas.drawCircle(pxX(eyeL - 0.55f), pxY(eyeY - 0.6f), pxS(0.75f), fillPaint)
            canvas.drawCircle(pxX(eyeR - 0.55f), pxY(eyeY - 0.6f), pxS(0.75f), fillPaint)
        }

        drawHeroHeadgear(canvas, skullX, skullY, style, t)
        canvas.restore()

        // Sleepy floating tiny Z motes during DOZE_NOD
        if (engine.heroPose == SkeletonPose.DOZE_NOD && engine.activityStage == ActivityStage.PERFORMING && engine.poseElapsed in 0.8f..4.2f) {
            val zU = ((t * 0.55f) % 1f)
            val zx = skullX + 8f + zU * 10f
            val zy = skullY - 14f - zU * 22f
            val za = (sin(zU * PI.toFloat()) * 195f).toInt().coerceIn(0, 220)
            textPaint.color = withAlpha(0xFFC8E4FF.toInt(), za)
            textPaint.textSize = pxS(7.5f + zU * 3.5f)
            canvas.drawText("z", pxX(zx), pxY(zy), textPaint)
        }
    }

    /** Open-rib Adventurer Breastplate collar, side cuirass flanks, diagonal bandolier, waist belt & pauldrons. */
    private fun drawTorsoArmorAndPauldrons(
        canvas: Canvas,
        shX: Float, shY: Float,
        hipX: Float, hipY: Float,
        style: SkeletonStyleDef,
        biome: CampBiomeDef,
        fireFlicker: Float,
    ) {
        val midX = lerp(shX, hipX, 0.50f)
        val midY = lerp(shY, hipY, 0.50f)

        // 1. Curved Steel/Leather Side Cuirass Flanks framing Marrow's glowing ribs (center stays open!)
        strokePaint.color = style.armorPlate
        strokePaint.strokeWidth = pxS(3.2f)
        pathA.reset()
        pathA.moveTo(pxX(shX - 8.2f), pxY(shY + 3.2f))
        pathA.quadTo(pxX(midX - 10.6f), pxY(midY + 0.5f), pxX(hipX - 6.8f), pxY(hipY - 3.5f))
        canvas.drawPath(pathA, strokePaint)
        pathB.reset()
        pathB.moveTo(pxX(shX + 8.4f), pxY(shY + 3.2f))
        pathB.quadTo(pxX(midX + 10.8f), pxY(midY + 0.5f), pxX(hipX + 7.0f), pxY(hipY - 3.5f))
        canvas.drawPath(pathB, strokePaint)
        // Metallic bevel highlight on cuirass flanks
        strokePaint.color = style.armorEdge
        strokePaint.strokeWidth = pxS(1.2f)
        canvas.drawPath(pathA, strokePaint)
        strokePaint.color = withAlpha(biome.fireInner, (150 * fireFlicker).toInt().coerceIn(60, 215))
        canvas.drawPath(pathB, strokePaint)

        // 2. Sculpted Upper Gorget / Breastplate Collar Plate over clavicles
        pathA.reset()
        pathA.moveTo(pxX(shX - 9.2f), pxY(shY + 1.5f))
        pathA.quadTo(pxX(shX), pxY(shY + 6.8f), pxX(shX + 9.4f), pxY(shY + 1.5f))
        pathA.lineTo(pxX(shX + 8.0f), pxY(shY - 0.6f))
        pathA.quadTo(pxX(shX), pxY(shY + 2.4f), pxX(shX - 8.0f), pxY(shY - 0.6f))
        pathA.close()
        fillPaint.color = style.armorPlate
        canvas.drawPath(pathA, fillPaint)
        strokePaint.color = style.armorEdge
        strokePaint.strokeWidth = pxS(1.2f)
        canvas.drawPath(pathA, strokePaint)
        // Gleaming brass collar rivets
        fillPaint.color = style.armorTrim
        canvas.drawCircle(pxX(shX - 5.2f), pxY(shY + 2.5f), pxS(0.95f), fillPaint)
        canvas.drawCircle(pxX(shX + 5.4f), pxY(shY + 2.5f), pxS(0.95f), fillPaint)

        // 3. Diagonal Leather Adventurer Bandolier Strap + Brass Clasp
        strokePaint.color = style.leatherDark
        strokePaint.strokeWidth = pxS(2.1f)
        canvas.drawLine(pxX(shX - 7.5f), pxY(shY + 3.2f), pxX(hipX + 5.8f), pxY(hipY - 3.6f), strokePaint)
        fillPaint.color = style.armorTrim
        canvas.drawCircle(pxX(lerp(shX - 7.5f, hipX + 5.8f, 0.28f)), pxY(lerp(shY + 3.2f, hipY - 3.6f, 0.28f)), pxS(1.2f), fillPaint)

        // 4. Heavy Leather Adventurer Waist Belt + Brass Buckle + Armored Hip Tassets
        rectF.set(pxX(hipX - 7.4f), pxY(hipY - 4.2f), pxX(hipX + 7.6f), pxY(hipY - 0.4f))
        fillPaint.color = style.leatherDark
        canvas.drawRoundRect(rectF, pxS(1.4f), pxS(1.4f), fillPaint)
        strokePaint.color = style.armorEdge
        strokePaint.strokeWidth = pxS(0.95f)
        canvas.drawRoundRect(rectF, pxS(1.4f), pxS(1.4f), strokePaint)
        // Gleaming brass belt buckle
        rectF.set(pxX(hipX + 0.5f), pxY(hipY - 4.5f), pxX(hipX + 4.8f), pxY(hipY - 0.1f))
        fillPaint.color = style.armorTrim
        canvas.drawRoundRect(rectF, pxS(1.0f), pxS(1.0f), fillPaint)
        fillPaint.color = style.leatherDark
        canvas.drawCircle(pxX(hipX + 2.65f), pxY(hipY - 2.3f), pxS(0.85f), fillPaint)
        // Side hip armor tasset plates
        fillPaint.color = style.armorPlate
        rectF.set(pxX(hipX - 8.2f), pxY(hipY - 0.6f), pxX(hipX - 3.2f), pxY(hipY + 4.6f))
        canvas.drawRoundRect(rectF, pxS(1.8f), pxS(1.8f), fillPaint)
        strokePaint.color = style.armorEdge
        strokePaint.strokeWidth = pxS(1.0f)
        canvas.drawRoundRect(rectF, pxS(1.8f), pxS(1.8f), strokePaint)

        rectF.set(pxX(hipX + 3.6f), pxY(hipY - 0.6f), pxX(hipX + 8.6f), pxY(hipY + 4.6f))
        fillPaint.color = style.armorPlate
        canvas.drawRoundRect(rectF, pxS(1.8f), pxS(1.8f), fillPaint)
        strokePaint.color = withAlpha(biome.fireInner, (130 * fireFlicker).toInt().coerceIn(55, 195))
        canvas.drawRoundRect(rectF, pxS(1.8f), pxS(1.8f), strokePaint)

        // 5. Layered Curved Pauldrons (Shoulder Armor Plates!)
        // Back/Left Pauldron
        rectF.set(pxX(shX - 11.4f), pxY(shY - 2.2f), pxX(shX - 2.6f), pxY(shY + 6.0f))
        fillPaint.color = dimColor(style.armorPlate, 0.86f)
        canvas.drawRoundRect(rectF, pxS(4.2f), pxS(3.8f), fillPaint)
        strokePaint.color = dimColor(style.armorEdge, 0.85f)
        strokePaint.strokeWidth = pxS(1.3f)
        canvas.drawRoundRect(rectF, pxS(4.2f), pxS(3.8f), strokePaint)

        // Front/Right Pauldron (catches warm firelight rim!)
        rectF.set(pxX(shX + 2.4f), pxY(shY - 2.2f), pxX(shX + 11.6f), pxY(shY + 6.2f))
        fillPaint.color = style.armorPlate
        canvas.drawRoundRect(rectF, pxS(4.4f), pxS(3.8f), fillPaint)
        strokePaint.color = style.armorEdge
        strokePaint.strokeWidth = pxS(1.35f)
        canvas.drawRoundRect(rectF, pxS(4.4f), pxS(3.8f), strokePaint)
        // Firelit rim accent + brass trim band
        strokePaint.color = withAlpha(biome.fireInner, (165 * fireFlicker).toInt().coerceIn(65, 225))
        strokePaint.strokeWidth = pxS(1.25f)
        canvas.drawArc(rectF, -45f, 95f, false, strokePaint)
        strokePaint.color = style.armorTrim
        strokePaint.strokeWidth = pxS(1.1f)
        canvas.drawLine(pxX(shX + 3.4f), pxY(shY + 4.4f), pxX(shX + 10.6f), pxY(shY + 4.4f), strokePaint)
    }

    /** Armored arm: exposed humerus bone + steel elbow cop + leather/steel bracer + cuffed armored glove/gauntlet! */
    private fun drawArmoredArmAndGlove(
        canvas: Canvas,
        sx: Float, sy: Float,
        ex: Float, ey: Float,
        hx: Float, hy: Float,
        style: SkeletonStyleDef,
        biome: CampBiomeDef,
        fireFlicker: Float,
        isFront: Boolean,
    ) {
        val dimF = if (isFront) 1f else 0.78f
        val boneCol = dimColor(style.bonePrimary, dimF)
        val plateCol = dimColor(style.armorPlate, dimF)
        val edgeCol = dimColor(style.armorEdge, dimF)
        val leatherCol = dimColor(style.leatherDark, dimF)
        val trimCol = dimColor(style.armorTrim, dimF)

        // Upper arm (humerus bone visible between pauldron & elbow cop)
        strokePaint.color = boneCol
        strokePaint.strokeWidth = pxS(if (isFront) 2.2f else 1.95f)
        canvas.drawLine(pxX(sx), pxY(sy), pxX(ex), pxY(ey), strokePaint)

        // Forearm leather sleeve + armored bracer vambrace (mid-forearm to wrist)
        val wristX = lerp(ex, hx, 0.78f)
        val wristY = lerp(ey, hy, 0.78f)
        val cuffX = lerp(ex, hx, 0.34f)
        val cuffY = lerp(ey, hy, 0.34f)

        strokePaint.color = boneCol
        strokePaint.strokeWidth = pxS(if (isFront) 2.0f else 1.8f)
        canvas.drawLine(pxX(ex), pxY(ey), pxX(cuffX), pxY(cuffY), strokePaint)

        // Armored vambrace / gauntlet cuff
        strokePaint.color = leatherCol
        strokePaint.strokeWidth = pxS(if (isFront) 4.4f else 3.8f)
        canvas.drawLine(pxX(cuffX), pxY(cuffY), pxX(wristX), pxY(wristY), strokePaint)
        strokePaint.color = plateCol
        strokePaint.strokeWidth = pxS(if (isFront) 3.4f else 2.9f)
        canvas.drawLine(pxX(lerp(ex, hx, 0.44f)), pxY(lerp(ey, hy, 0.44f)), pxX(wristX), pxY(wristY), strokePaint)
        // Bracer trim cuff ring
        fillPaint.color = trimCol
        canvas.drawCircle(pxX(cuffX), pxY(cuffY), pxS(if (isFront) 2.1f else 1.8f), fillPaint)

        // Steel Elbow Cop guard
        fillPaint.color = plateCol
        canvas.drawCircle(pxX(ex), pxY(ey), pxS(if (isFront) 2.5f else 2.15f), fillPaint)
        strokePaint.color = if (isFront) withAlpha(biome.fireInner, (130 * fireFlicker).toInt().coerceIn(50, 195)) else edgeCol
        strokePaint.strokeWidth = pxS(1.0f)
        canvas.drawCircle(pxX(ex), pxY(ey), pxS(if (isFront) 2.5f else 2.15f), strokePaint)

        // Armored Adventurer Glove / Gauntlet Hand + Knuckle Plate!
        fillPaint.color = leatherCol
        canvas.drawCircle(pxX(hx), pxY(hy), pxS(if (isFront) 3.1f else 2.75f), fillPaint)
        strokePaint.color = edgeCol
        strokePaint.strokeWidth = pxS(1.15f)
        canvas.drawCircle(pxX(hx), pxY(hy), pxS(if (isFront) 3.1f else 2.75f), strokePaint)
        // Metallic knuckle-guard highlight
        fillPaint.color = if (isFront) trimCol else plateCol
        canvas.drawCircle(pxX(hx + 0.7f), pxY(hy - 0.5f), pxS(1.2f), fillPaint)
    }

    /** Armored leg: exposed femur bone + steel knee-cop + cuffed knee-high adventurer boot with sole & armored toe-cap! */
    private fun drawArmoredLegAndBoot(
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
        val dimF = if (isFront) 1f else 0.78f
        val boneCol = dimColor(style.bonePrimary, dimF)
        val plateCol = dimColor(style.armorPlate, dimF)
        val edgeCol = dimColor(style.armorEdge, dimF)
        val leatherCol = dimColor(style.leatherDark, dimF)
        val trimCol = dimColor(style.armorTrim, dimF)

        // Exposed femur bone (hip -> knee)
        strokePaint.color = boneCol
        strokePaint.strokeWidth = pxS(if (isFront) 2.4f else 2.1f)
        canvas.drawLine(pxX(hipX), pxY(hipY), pxX(kx), pxY(ky), strokePaint)

        // Upper shin bone + Rugged Knee-High Adventurer Boot shaft!
        val bootTopX = lerp(kx, fx, 0.24f)
        val bootTopY = lerp(ky, fy, 0.24f)
        strokePaint.color = boneCol
        strokePaint.strokeWidth = pxS(if (isFront) 2.1f else 1.9f)
        canvas.drawLine(pxX(kx), pxY(ky), pxX(bootTopX), pxY(bootTopY), strokePaint)

        // Boot shaft (thick cuffed leather)
        strokePaint.color = leatherCol
        strokePaint.strokeWidth = pxS(if (isFront) 5.2f else 4.6f)
        canvas.drawLine(pxX(bootTopX), pxY(bootTopY), pxX(fx), pxY(fy), strokePaint)
        // Shin greave plate highlight along front of boot
        strokePaint.color = plateCol
        strokePaint.strokeWidth = pxS(if (isFront) 2.4f else 2.0f)
        canvas.drawLine(
            pxX(bootTopX + 1.0f), pxY(bootTopY + 0.5f),
            pxX(fx + 0.8f), pxY(fy - 1.2f),
            strokePaint,
        )
        // Folded leather boot cuff + brass strap buckle
        fillPaint.color = dimColor(leatherCol, 1.18f)
        canvas.drawCircle(pxX(bootTopX), pxY(bootTopY), pxS(if (isFront) 3.1f else 2.75f), fillPaint)
        strokePaint.color = trimCol
        strokePaint.strokeWidth = pxS(1.1f)
        canvas.drawLine(pxX(bootTopX - 2.6f), pxY(bootTopY), pxX(bootTopX + 2.6f), pxY(bootTopY), strokePaint)

        // Steel Knee-Cop Armor Plate
        fillPaint.color = plateCol
        canvas.drawCircle(pxX(kx), pxY(ky), pxS(if (isFront) 2.9f else 2.5f), fillPaint)
        strokePaint.color = if (isFront) withAlpha(biome.fireInner, (145 * fireFlicker).toInt().coerceIn(55, 205)) else edgeCol
        strokePaint.strokeWidth = pxS(1.15f)
        canvas.drawCircle(pxX(kx), pxY(ky), pxS(if (isFront) 2.9f else 2.5f), strokePaint)

        // Sculpted Adventurer Boot Foot (heel + rounded armored toe-cap + sturdy dark sole!)
        canvas.save()
        if (toeUp) {
            canvas.rotate(-36f, pxX(fx), pxY(fy))
        }
        // Main leather boot foot
        rectF.set(pxX(fx - 2.8f), pxY(fy - 2.4f), pxX(fx + 8.6f), pxY(fy + 3.4f))
        fillPaint.color = leatherCol
        canvas.drawRoundRect(rectF, pxS(2.6f), pxS(2.6f), fillPaint)
        strokePaint.color = edgeCol
        strokePaint.strokeWidth = pxS(1.1f)
        canvas.drawRoundRect(rectF, pxS(2.6f), pxS(2.6f), strokePaint)
        // Steel armored toe-cap
        fillPaint.color = plateCol
        canvas.drawCircle(pxX(fx + 6.4f), pxY(fy + 0.6f), pxS(2.4f), fillPaint)
        strokePaint.color = if (isFront) withAlpha(biome.fireInner, (135 * fireFlicker).toInt().coerceIn(45, 195)) else edgeCol
        strokePaint.strokeWidth = pxS(1.0f)
        canvas.drawCircle(pxX(fx + 6.4f), pxY(fy + 0.6f), pxS(2.4f), strokePaint)
        // Heavy dark boot sole & heel
        strokePaint.color = 0xFF1A120E.toInt()
        strokePaint.strokeWidth = pxS(1.7f)
        canvas.drawLine(pxX(fx - 2.6f), pxY(fy + 3.4f), pxX(fx + 8.4f), pxY(fy + 3.4f), strokePaint)
        canvas.restore()
    }

    /** Smoothly blended activity props anchored to Marrow's continuously interpolated gloved hands (ZERO SNAPPING!). */
    private fun drawActivityPropsAndDrips(
        canvas: Canvas,
        engine: CampfireEngine,
        lHx: Float, lHy: Float,
        rHx: Float, rHy: Float,
        t: Float,
    ) {
        // Hilarious amber beer & white foam drops finish falling naturally through Marrow's ribs!
        for (dr in engine.ribDrips) {
            if (!dr.active) continue
            fillPaint.color = if (dr.isFoam) 0xE6FFF8EA.toInt() else 0xE6F2A638.toInt()
            canvas.drawCircle(pxX(dr.x), pxY(dr.y), pxS(if (dr.isFoam) 1.8f else 1.55f), fillPaint)
        }

        val pb = engine.propBlend
        if (pb <= 0.03f) return
        val propScale = 0.55f + 0.45f * pb
        val aMul = (pb * 255f).toInt().coerceIn(0, 255)

        when (engine.heroPose) {
            SkeletonPose.DRINK_BEER -> {
                val mugX = rHx + 1.8f
                val mugY = rHy - 1.2f
                canvas.save()
                canvas.translate(pxX(mugX), pxY(mugY))
                canvas.scale(propScale, propScale)
                canvas.rotate(-engine.beerLiftBlend * 34f)

                // Mug handle
                strokePaint.color = withAlpha(0xFFD9B47E.toInt(), aMul)
                strokePaint.strokeWidth = pxS(1.6f)
                rectF.set(pxS(2.5f), pxS(-3f), pxS(7.2f), pxS(3.2f))
                canvas.drawArc(rectF, -80f, 160f, false, strokePaint)
                // Amber beer tankard body
                rectF.set(pxS(-4.2f), pxS(-5.2f), pxS(4.2f), pxS(5.2f))
                fillPaint.color = withAlpha(0xFFD8882A.toInt(), aMul)
                canvas.drawRoundRect(rectF, pxS(1.6f), pxS(1.6f), fillPaint)
                strokePaint.color = withAlpha(0xFFFFE4AE.toInt(), aMul)
                strokePaint.strokeWidth = pxS(1.3f)
                canvas.drawRoundRect(rectF, pxS(1.6f), pxS(1.6f), strokePaint)
                // Fluffy ivory beer foam crown
                fillPaint.color = withAlpha(0xFFFFFAF0.toInt(), aMul)
                canvas.drawCircle(pxS(-2.2f), pxS(-5.6f), pxS(2.3f), fillPaint)
                canvas.drawCircle(pxS(0.4f), pxS(-6.4f), pxS(2.6f), fillPaint)
                canvas.drawCircle(pxS(2.6f), pxS(-5.4f), pxS(2.1f), fillPaint)

                canvas.restore()
            }
            SkeletonPose.READ_BOOK -> {
                val bookX = (lHx + rHx) * 0.5f + 0.5f
                val bookY = (lHy + rHy) * 0.5f - 2.0f
                canvas.save()
                canvas.translate(pxX(bookX), pxY(bookY))
                canvas.scale(propScale, propScale)

                // Soft warm reading light reflecting from open pages
                fillPaint.color = withAlpha(0xFFFFDE96.toInt(), (36 * pb).toInt())
                canvas.drawCircle(0f, pxS(-2f), pxS(14f), fillPaint)

                // Open leather cover & two curved ivory pages
                strokePaint.color = withAlpha(0xFF9C5A3C.toInt(), aMul)
                strokePaint.strokeWidth = pxS(2.4f)
                canvas.drawLine(pxS(-9f), pxS(-2f), 0f, pxS(3f), strokePaint)
                canvas.drawLine(0f, pxS(3f), pxS(9.5f), pxS(-2.5f), strokePaint)
                strokePaint.color = withAlpha(0xFFF8ECD4.toInt(), aMul)
                strokePaint.strokeWidth = pxS(1.9f)
                canvas.drawLine(pxS(-8f), pxS(-3.5f), 0f, pxS(1.5f), strokePaint)
                canvas.drawLine(0f, pxS(1.5f), pxS(8.5f), pxS(-4.0f), strokePaint)

                // Animated turning page flipping smoothly right -> left
                val pg = engine.bookPageProgress
                if (pg > 0.01f && pg < 0.99f) {
                    val ang = PI.toFloat() * pg
                    val pxTip = cos(ang) * 8.2f
                    val pyTip = -2f - sin(ang) * 7.5f
                    strokePaint.color = withAlpha(0xFFFFF8E8.toInt(), aMul)
                    strokePaint.strokeWidth = pxS(1.6f)
                    canvas.drawLine(0f, pxS(1.5f), pxS(pxTip), pxS(pyTip), strokePaint)
                }

                canvas.restore()
            }
            SkeletonPose.PLAY_HARP -> {
                val hx = lHx + 3.2f
                val hy = lHy - 5.0f
                canvas.save()
                canvas.translate(pxX(hx), pxY(hy))
                canvas.scale(propScale, propScale)

                // Golden wooden Celtic harp frame
                strokePaint.color = withAlpha(0xFFE6B662.toInt(), aMul)
                strokePaint.strokeWidth = pxS(2.2f)
                pathA.reset()
                pathA.moveTo(pxS(-3f), pxS(9f))
                pathA.lineTo(pxS(-5f), pxS(-11f))
                pathA.quadTo(pxS(3f), pxS(-14f), pxS(9f), pxS(-5f))
                pathA.lineTo(pxS(-3f), pxS(9f))
                canvas.drawPath(pathA, strokePaint)

                // 4 gleaming vibrating golden harp strings
                strokePaint.color = withAlpha(0xFFFFF2C6.toInt(), aMul)
                strokePaint.strokeWidth = pxS(1.0f)
                for (si in 0..3) {
                    val sx = -2.2f + si * 2.5f
                    val topY = -9.5f + si * 1.4f
                    val botY = 6.5f - si * 2.4f
                    val vib = if (engine.activityStage == ActivityStage.PERFORMING) sin(t * 28f + si * 1.5f) * 0.6f else 0f
                    canvas.drawLine(pxS(sx), pxS(topY), pxS(sx + vib), pxS(botY), strokePaint)
                }

                canvas.restore()
            }
            SkeletonPose.ADD_WOOD -> {
                if (engine.holdingFirewood || engine.activityStage == ActivityStage.EQUIPPING) {
                    val wx = (lHx + rHx) * 0.5f
                    val wy = (lHy + rHy) * 0.5f
                    canvas.save()
                    canvas.translate(pxX(wx), pxY(wy))
                    canvas.scale(propScale, propScale)
                    canvas.rotate(-14f)
                    rectF.set(pxS(-7.8f), pxS(-2.6f), pxS(7.8f), pxS(2.6f))
                    fillPaint.color = withAlpha(0xFF5A3722.toInt(), aMul)
                    canvas.drawRoundRect(rectF, pxS(2.2f), pxS(2.2f), fillPaint)
                    strokePaint.color = withAlpha(0xFF9C6A48.toInt(), aMul)
                    strokePaint.strokeWidth = pxS(1.2f)
                    canvas.drawRoundRect(rectF, pxS(2.2f), pxS(2.2f), strokePaint)
                    fillPaint.color = withAlpha(0xFFC49266.toInt(), aMul)
                    canvas.drawCircle(pxS(6.4f), 0f, pxS(2.0f), fillPaint)
                    canvas.restore()
                }
            }
            else -> Unit
        }
    }

    /** Spinning split firewood log flying cleanly from Marrow's gloved hands into the bonfire! */
    private fun drawTossedLog(canvas: Canvas, engine: CampfireEngine, biome: CampBiomeDef) {
        val tl = engine.tossedLog
        if (!tl.active) return
        val cx = pxX(tl.x)
        val cy = pxY(tl.y)
        canvas.save()
        canvas.translate(cx, cy)
        canvas.rotate(tl.rotDeg)
        rectF.set(pxS(-7.5f), pxS(-2.5f), pxS(7.5f), pxS(2.5f))
        fillPaint.color = 0xFF5A3722.toInt()
        canvas.drawRoundRect(rectF, pxS(2.1f), pxS(2.1f), fillPaint)
        strokePaint.color = 0xFFA2704D.toInt()
        strokePaint.strokeWidth = pxS(1.2f)
        canvas.drawRoundRect(rectF, pxS(2.1f), pxS(2.1f), strokePaint)
        // Warm firelight edge glow as log nears flames
        strokePaint.color = withAlpha(biome.fireInner, 165)
        strokePaint.strokeWidth = pxS(1.1f)
        canvas.drawLine(pxS(-5.5f), pxS(2.1f), pxS(5.5f), pxS(2.1f), strokePaint)
        fillPaint.color = 0xFFC8986C.toInt()
        canvas.drawCircle(pxS(6.1f), 0f, pxS(1.9f), fillPaint)
        canvas.restore()
    }

    private fun drawHeroHeadgear(
        canvas: Canvas,
        sx: Float,
        sy: Float,
        style: SkeletonStyleDef,
        t: Float,
    ) {
        when (style.id) {
            SkeletonStyleId.EMBER_KNIGHT -> {
                strokePaint.color = style.hatAccent
                strokePaint.strokeWidth = pxS(2.4f)
                rectF.set(pxX(sx - 11.6f), pxY(sy - 13.8f), pxX(sx + 11.6f), pxY(sy + 0.5f))
                canvas.drawArc(rectF, 190f, 160f, false, strokePaint)
                strokePaint.color = style.scarfColor
                strokePaint.strokeWidth = pxS(3.0f)
                canvas.drawLine(pxX(sx - 2f), pxY(sy - 13.8f), pxX(sx - 9f), pxY(sy - 20f + sin(t * 2.8f) * 1.3f), strokePaint)
            }
            SkeletonStyleId.MOSS_DRUID -> {
                strokePaint.color = style.hatAccent
                strokePaint.strokeWidth = pxS(2.0f)
                val sw = sin(t * 2.0f) * 1.8f
                canvas.drawLine(pxX(sx), pxY(sy - 12f), pxX(sx + sw), pxY(sy - 20f), strokePaint)
                fillPaint.color = style.hatAccent
                canvas.drawCircle(pxX(sx + sw + 2.5f), pxY(sy - 21f), pxS(2.8f), fillPaint)
                canvas.drawCircle(pxX(sx + sw - 2.4f), pxY(sy - 19f), pxS(2.0f), fillPaint)
            }
            SkeletonStyleId.STAR_MAGE -> {
                pathA.reset()
                pathA.moveTo(pxX(sx - 15.5f), pxY(sy - 8.5f))
                pathA.lineTo(pxX(sx - 2f), pxY(sy - 29f))
                pathA.lineTo(pxX(sx + 14.5f), pxY(sy - 8.5f))
                pathA.close()
                fillPaint.color = 0xFF141B36.toInt()
                canvas.drawPath(pathA, fillPaint)
                strokePaint.color = style.scarfAccent
                strokePaint.strokeWidth = pxS(2.0f)
                canvas.drawPath(pathA, strokePaint)
            }
            SkeletonStyleId.CAMP_COOK -> {
                rectF.set(pxX(sx - 11.2f), pxY(sy - 16.5f), pxX(sx + 11.2f), pxY(sy - 5.2f))
                fillPaint.color = style.hatAccent
                canvas.drawRoundRect(rectF, pxS(5.5f), pxS(5.5f), fillPaint)
                fillPaint.color = style.scarfAccent
                canvas.drawCircle(pxX(sx), pxY(sy - 18.2f), pxS(2.9f), fillPaint)
            }
            else -> Unit
        }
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

    private fun drawBonfire(canvas: Canvas, engine: CampfireEngine, biome: CampBiomeDef) {
        val fx = engine.fireX
        val fy = engine.fireY
        val t = engine.simTime
        val scaleF = engine.fireIntensity * engine.fireFlicker

        // 1. Pulsing bed of hot glowing coals beneath the logs
        val coalPulse = 0.78f + 0.22f * sin(t * 3.1f)
        fillPaint.color = withAlpha(biome.fireOuter, (135 * coalPulse).toInt())
        rectF.set(pxX(fx - 15f), pxY(fy + 1f), pxX(fx + 15f), pxY(fy + 8f))
        canvas.drawOval(rectF, fillPaint)
        fillPaint.color = withAlpha(biome.fireInner, (185 * coalPulse).toInt())
        rectF.set(pxX(fx - 8.5f), pxY(fy + 2.5f), pxX(fx + 8.5f), pxY(fy + 6.5f))
        canvas.drawOval(rectF, fillPaint)

        // 2. Detailed crossed split charred logs with glowing orange ember-cracks
        strokePaint.color = 0xFF3E2417.toInt()
        strokePaint.strokeWidth = pxS(4.8f)
        canvas.drawLine(pxX(fx - 18f), pxY(fy + 4.5f), pxX(fx + 13f), pxY(fy - 4.5f), strokePaint)
        canvas.drawLine(pxX(fx + 18f), pxY(fy + 4.5f), pxX(fx - 13f), pxY(fy - 4.5f), strokePaint)
        strokePaint.color = 0xFF563422.toInt()
        strokePaint.strokeWidth = pxS(3.2f)
        canvas.drawLine(pxX(fx - 11f), pxY(fy + 5.5f), pxX(fx + 12f), pxY(fy + 3.0f), strokePaint)
        // Glowing ember cracks on the undersides of logs
        strokePaint.color = withAlpha(biome.fireOuter, (175 * coalPulse).toInt())
        strokePaint.strokeWidth = pxS(1.4f)
        canvas.drawLine(pxX(fx - 10f), pxY(fy + 1.5f), pxX(fx + 7f), pxY(fy - 2.5f), strokePaint)
        canvas.drawLine(pxX(fx + 9f), pxY(fy + 1.8f), pxX(fx - 6f), pxY(fy - 2.0f), strokePaint)

        // 3. 5 Silky S-Curved Organic Flame Ribbons (calm, unhurried meditative dance!)
        val sw1 = sin(t * 3.2f) * 3.4f + engine.windStrength * 4.5f
        val sw2 = cos(t * 4.6f + 0.8f) * 2.5f + engine.windStrength * 3.0f
        val sw3 = sin(t * 5.4f + 2.1f) * 2.2f + engine.windStrength * 2.5f

        drawOrganicFlame(canvas, fx, fy - 0.5f, 13.5f * scaleF, 36f * scaleF, sw1, withAlpha(biome.fireOuter, 215))
        drawOrganicFlame(canvas, fx - 6.5f, fy + 0.5f, 7.5f * scaleF, 22f * scaleF, sw2 - 2.2f, withAlpha(biome.fireOuter, 195))
        drawOrganicFlame(canvas, fx + 6.5f, fy + 0.5f, 7.0f * scaleF, 20f * scaleF, sw3 + 2.4f, withAlpha(biome.fireOuter, 195))
        drawOrganicFlame(canvas, fx, fy - 1.0f, 8.8f * scaleF, 25f * scaleF, sw2 * 0.8f, withAlpha(biome.fireInner, 238))
        drawOrganicFlame(canvas, fx, fy - 1.5f, 4.4f * scaleF, 13.5f * scaleF, sw3 * 0.45f, biome.fireCore)

        // 4. Irregular Organic Hand-Shaped Hearth Stones (varied widths/heights + firelit top edges!)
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
            fillPaint.color = 0xFF1E262E.toInt()
            canvas.drawOval(rectF, fillPaint)
            strokePaint.color = 0xFF4C5E6C.toInt()
            strokePaint.strokeWidth = pxS(1.3f)
            canvas.drawOval(rectF, strokePaint)
            // Warm firelight reflection on the upper rim of each hearth stone!
            strokePaint.color = withAlpha(biome.fireInner, (115 * engine.fireFlicker).toInt())
            strokePaint.strokeWidth = pxS(1.1f)
            canvas.drawArc(rectF, 210f, 120f, false, strokePaint)
        }
    }

    /** Silky teardrop S-wave flame shape using smooth cubic Beziers (no stiff triangle!). */
    private fun drawOrganicFlame(
        canvas: Canvas,
        cxU: Float,
        baseYU: Float,
        halfWU: Float,
        heightU: Float,
        tipSwayU: Float,
        color: Int,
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
        fillPaint.color = color
        canvas.drawPath(pathA, fillPaint)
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
            // Tiny crisp 4-point musical star glint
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

    private fun drawWoodlandGuests(canvas: Canvas, engine: CampfireEngine, biome: CampBiomeDef) {
        val owl = engine.owl
        if (owl.active) {
            val ox = pxX(owl.x)
            val oy = pxY(owl.y)
            val wing = if (owl.state == 1) 0f else sin(owl.wingPhase) * pxS(11f)
            strokePaint.color = 0xFF8AA8BE.toInt()
            strokePaint.strokeWidth = pxS(2.0f)
            if (owl.state != 1) {
                canvas.drawLine(ox - pxS(4f), oy, ox - pxS(15f), oy - wing, strokePaint)
                canvas.drawLine(ox + pxS(4f), oy, ox + pxS(15f), oy - wing, strokePaint)
            }
            fillPaint.color = 0xFF18222C.toInt()
            rectF.set(ox - pxS(6.5f), oy - pxS(8f), ox + pxS(6.5f), oy + pxS(8f))
            canvas.drawRoundRect(rectF, pxS(6f), pxS(6f), fillPaint)
            canvas.drawRoundRect(rectF, pxS(6f), pxS(6f), strokePaint)
            if (owl.blinkTimer > 0f) {
                fillPaint.color = 0xFFFFCA66.toInt()
                canvas.drawCircle(ox - pxS(2.6f), oy - pxS(3f), pxS(1.7f), fillPaint)
                canvas.drawCircle(ox + pxS(2.6f), oy - pxS(3f), pxS(1.7f), fillPaint)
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
            fillPaint.color = withAlpha(biome.fireInner, (180 * env).toInt())
            canvas.drawCircle(cx - pxS(2.5f * flap), cy - pxS(1.2f), pxS(2.2f * flap), fillPaint)
            canvas.drawCircle(cx + pxS(2.5f * flap), cy - pxS(1.2f), pxS(2.2f * flap), fillPaint)
        }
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
