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
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sin

// ---------------------------------------------------------------------------
// UI — Pure #000000 OLED High-DPI Vector Campfire & Skeleton Renderer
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

        // Map world units seamlessly to exact display aspect ratio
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

        // 1. Pure #000000 OLED midnight sky backdrop
        drawSkyBackdrop(canvas, widthPx, heightPx, biome, wallpaperMode)
        drawStarsAndMoon(canvas, engine, biome)
        drawShootingStar(canvas, engine)

        // 2. Biome forest trees & iconic nocturnal silhouettes
        drawForestSilhouette(canvas, engine, biome)

        // 3. Lake reflection (Misty Lakeside) OR mossy forest terrain
        drawGroundAndGrass(canvas, engine, biome)

        // 4. Warm flickering campfire light pool on ground & fallen log
        drawFireGroundGlow(canvas, engine, biome, wallpaperPowerSave)

        // 5. Fallen sitting log + Marrow's leaning trail staff & glowing lantern
        drawSittingLogAndStaff(canvas, engine, style)

        // 6. MARROW — Bold Kinetic-Bone Skeleton Adventurer Hero sitting on the log!
        drawSkeletonHero(canvas, engine, style, biome)

        // 7. Crackling multi-layer bonfire + rising embers
        drawBonfire(canvas, engine, biome)
        drawEmbers(canvas, engine, biome)

        // 8. Living woodland guests (Owl & Ember Moth) + falling leaves
        drawWoodlandGuests(canvas, engine, biome)
        drawFallingLeaves(canvas, engine, biome)

        // 9. Random nocturnal fireflies & interactive touch sparkles
        drawFireflies(canvas, engine, biome, wallpaperPowerSave)
        drawTouchSparks(canvas, engine, biome)

        // 10. Clean top camp banner pill (auto-fades after 3s; hidden in Live Wallpaper)
        if (!wallpaperMode && engine.bannerTimer > 0.02f) {
            drawBiomeBanner(canvas, widthPx, engine, biome)
        }
    }

    private fun drawSkyBackdrop(canvas: Canvas, w: Int, h: Int, biome: CampBiomeDef, wallpaperMode: Boolean) {
        canvas.drawColor(Color.BLACK)
        val topH = (h * 0.42f).toInt().coerceAtLeast(1)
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
            val tw = 0.45f + 0.55f * sin(t * st.speed + st.phase)
            val a = (55 + 175 * tw).toInt().coerceIn(30, 235)
            fillPaint.color = withAlpha(biome.moonColor, a)
            canvas.drawCircle(
                pxX(st.xFrac * engine.worldW),
                pxY(st.yFrac * engine.worldH),
                pxS(st.size * 0.65f),
                fillPaint,
            )
        }

        // Crescent moon cleanly perched in upper sky
        val mx = pxX(engine.worldW * 0.76f)
        val my = pxY(engine.worldH * 0.14f)
        val mr = pxS(14f)

        fillPaint.color = withAlpha(biome.moonColor, 20)
        canvas.drawCircle(mx, my, mr * 2.5f, fillPaint)
        fillPaint.color = withAlpha(biome.moonColor, 42)
        canvas.drawCircle(mx, my, mr * 1.55f, fillPaint)
        fillPaint.color = biome.moonColor
        canvas.drawCircle(mx, my, mr, fillPaint)
        // Shadow cutout to form crisp crescent
        fillPaint.color = dimColor(biome.skyTop, 0.65f)
        canvas.drawCircle(mx + mr * 0.42f, my - mr * 0.12f, mr * 0.88f, fillPaint)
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
        strokePaint.strokeWidth = pxS(1.8f)
        canvas.drawLine(x0, y0, x1, y1, strokePaint)
        fillPaint.color = withAlpha(Color.WHITE, a)
        canvas.drawCircle(x1, y1, pxS(2.0f), fillPaint)
    }

    private fun drawForestSilhouette(canvas: Canvas, engine: CampfireEngine, biome: CampBiomeDef) {
        val w = engine.worldW
        val gy = engine.groundBaseY
        val sway = sin(engine.simTime * 0.85f) * 2.2f + engine.windStrength * 3.5f

        when (engine.activeBiome) {
            CampBiomeId.BIRCH_LANTERN -> {
                // Slender glowing silver birch trunks framing left & right
                val trunks = floatArrayOf(0.08f, 0.18f, 0.80f, 0.91f)
                for (i in trunks.indices) {
                    val bx = w * trunks[i]
                    val topY = gy - (165f + (i % 2) * 48f)
                    strokePaint.color = if (i % 2 == 0) biome.treeNear else biome.treeFar
                    strokePaint.strokeWidth = pxS(7.5f - (i % 2) * 1.8f)
                    canvas.drawLine(pxX(bx), pxY(gy + 8f), pxX(bx + sway * 0.6f), pxY(topY), strokePaint)
                    // Crisp silver birch highlight edge
                    strokePaint.color = withAlpha(biome.treeHighlight, 130)
                    strokePaint.strokeWidth = pxS(1.6f)
                    canvas.drawLine(pxX(bx + 2.5f), pxY(gy), pxX(bx + 2.5f + sway * 0.6f), pxY(topY + 14f), strokePaint)
                }
            }
            CampBiomeId.SHRINE_WOODS -> {
                // Distant crimson shrine Torii gate behind the clearing + pine flanks
                drawPineTree(canvas, w * 0.11f, gy + 4f, 128f, 34f, sway, biome.treeNear, biome.treeHighlight)
                drawPineTree(canvas, w * 0.89f, gy + 4f, 136f, 36f, sway * 0.9f, biome.treeNear, biome.treeHighlight)
                val tx = w * 0.52f
                val ty = gy - 4f
                strokePaint.color = biome.treeNear
                strokePaint.strokeWidth = pxS(5.2f)
                canvas.drawLine(pxX(tx - 24f), pxY(ty), pxX(tx - 24f), pxY(ty - 64f), strokePaint)
                canvas.drawLine(pxX(tx + 24f), pxY(ty), pxX(tx + 24f), pxY(ty - 64f), strokePaint)
                strokePaint.color = biome.treeHighlight
                strokePaint.strokeWidth = pxS(4.6f)
                canvas.drawLine(pxX(tx - 38f), pxY(ty - 66f), pxX(tx + 38f), pxY(ty - 66f), strokePaint)
                strokePaint.strokeWidth = pxS(3.0f)
                canvas.drawLine(pxX(tx - 30f), pxY(ty - 52f), pxX(tx + 30f), pxY(ty - 52f), strokePaint)
            }
            CampBiomeId.RUINED_TOWER -> {
                // Broken stone watchtower silhouette & arch on right ridge + lone dark pine on left
                drawPineTree(canvas, w * 0.12f, gy + 4f, 132f, 34f, sway, biome.treeNear, biome.treeHighlight)
                val rx = w * 0.82f
                fillPaint.color = biome.treeNear
                rectF.set(pxX(rx - 22f), pxY(gy - 110f), pxX(rx + 22f), pxY(gy + 6f))
                canvas.drawRect(rectF, fillPaint)
                strokePaint.color = biome.treeHighlight
                strokePaint.strokeWidth = pxS(2.0f)
                canvas.drawLine(pxX(rx - 22f), pxY(gy - 110f), pxX(rx - 22f), pxY(gy + 2f), strokePaint)
                canvas.drawLine(pxX(rx - 22f), pxY(gy - 110f), pxX(rx + 6f), pxY(gy - 110f), strokePaint)
                canvas.drawLine(pxX(rx + 6f), pxY(gy - 110f), pxX(rx + 22f), pxY(gy - 86f), strokePaint)
                // Ruined window arch cutout
                fillPaint.color = Color.BLACK
                rectF.set(pxX(rx - 7f), pxY(gy - 78f), pxX(rx + 7f), pxY(gy - 52f))
                canvas.drawRoundRect(rectF, pxS(6f), pxS(6f), fillPaint)
            }
            else -> {
                // Layered Whispering Pines / Autumn Ridge / Lakeside forest framing the clearing!
                drawPineTree(canvas, w * 0.06f, gy + 6f, 146f, 38f, sway * 0.8f, biome.treeFar, null)
                drawPineTree(canvas, w * 0.18f, gy + 6f, 118f, 32f, sway, biome.treeNear, biome.treeHighlight)
                drawPineTree(canvas, w * 0.84f, gy + 6f, 126f, 34f, sway * 0.9f, biome.treeNear, biome.treeHighlight)
                drawPineTree(canvas, w * 0.95f, gy + 6f, 152f, 40f, sway * 0.7f, biome.treeFar, null)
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
        // Trunk
        strokePaint.color = fillCol
        strokePaint.strokeWidth = pxS(5.0f)
        canvas.drawLine(pxX(xU), pxY(baseYU), pxX(xU), pxY(baseYU - heightU * 0.22f), strokePaint)

        // 3 layered geometric pine tiers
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
                strokePaint.color = withAlpha(hiCol, 120)
                strokePaint.strokeWidth = pxS(1.4f)
                canvas.drawLine(pxX(xU + sw), pxY(yTop), pxX(xU + tw * 0.78f), pxY(yBot - 4f), strokePaint)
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

        // Crisp contoured horizon stroke
        pathB.reset()
        for (i in 0..steps) {
            val xu = w * (i.toFloat() / steps)
            val yu = CampfireCatalog.groundSurfaceY(xu, w, engine.groundBaseY, engine.activeBiome)
            if (i == 0) pathB.moveTo(pxX(xu), pxY(yu)) else pathB.lineTo(pxX(xu), pxY(yu))
        }
        strokePaint.color = biome.groundEdge
        strokePaint.strokeWidth = pxS(2.0f)
        canvas.drawPath(pathB, strokePaint)

        // Subtle shimmering water mirror band on Misty Lakeside Camp
        if (biome.isLakeMirror) {
            val lakeY = engine.groundBaseY + 26f
            for (ri in 0..4) {
                val ry = lakeY + ri * 7f
                val rw = (22f - ri * 3.2f) * (0.9f + 0.1f * sin(engine.simTime * 3.2f + ri))
                strokePaint.color = withAlpha(biome.fireInner, 88 - ri * 14)
                strokePaint.strokeWidth = pxS(1.6f)
                canvas.drawLine(pxX(engine.fireX - rw), pxY(ry), pxX(engine.fireX + rw), pxY(ry), strokePaint)
            }
        }

        // Swaying minimalist midnight grass tufts
        val grassFracs = floatArrayOf(0.06f, 0.12f, 0.24f, 0.78f, 0.86f, 0.93f)
        for (i in grassFracs.indices) {
            val gx = w * grassFracs[i]
            val gy = CampfireCatalog.groundSurfaceY(gx, w, engine.groundBaseY, engine.activeBiome) + 2f
            val gh = 11f + (i % 3) * 4.5f
            val sway = sin(engine.simTime * 1.4f + i * 1.3f) * 2.4f + engine.windStrength * 3.2f
            strokePaint.color = biome.grassColor
            strokePaint.strokeWidth = pxS(1.5f)
            canvas.drawLine(pxX(gx), pxY(gy), pxX(gx + sway), pxY(gy - gh), strokePaint)
            canvas.drawLine(pxX(gx + 3.5f), pxY(gy), pxX(gx + 3.5f + sway * 0.8f + 2f), pxY(gy - gh * 0.72f), strokePaint)
        }
    }

    private fun drawFireGroundGlow(canvas: Canvas, engine: CampfireEngine, biome: CampBiomeDef, powerSave: Boolean) {
        val fx = pxX(engine.fireX)
        val fy = pxY(engine.fireY - 12f)
        val radius = pxS(86f * engine.fireIntensity * engine.fireFlicker)
        if (abs(cachedFireShaderX - fx) > 2f || abs(cachedFireShaderY - fy) > 2f ||
            abs(cachedFireShaderR - radius) > 3f || cachedFireColor != biome.fireOuter
        ) {
            fireGlowShader = RadialGradient(
                fx, fy, radius.coerceAtLeast(10f),
                intArrayOf(
                    withAlpha(biome.fireInner, if (powerSave) 52 else 78),
                    withAlpha(biome.fireOuter, if (powerSave) 22 else 36),
                    Color.TRANSPARENT,
                ),
                floatArrayOf(0f, 0.45f, 1f),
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

    private fun drawSittingLogAndStaff(canvas: Canvas, engine: CampfireEngine, style: SkeletonStyleDef) {
        val lx = engine.heroX
        val ly = engine.heroY + 2f

        // Leaning wooden explorer's walking staff + dangling glowing trail lantern behind Marrow!
        val sx0 = lx - 26f
        val sy0 = ly + 10f
        val sx1 = lx - 36f
        val sy1 = ly - 54f
        strokePaint.color = 0xFF7B573C.toInt()
        strokePaint.strokeWidth = pxS(3.2f)
        canvas.drawLine(pxX(sx0), pxY(sy0), pxX(sx1), pxY(sy1), strokePaint)
        // Little lantern hook & gently swaying trail lantern
        val lanSwing = sin(engine.simTime * 1.5f) * 2.2f + engine.windStrength * 2.5f
        val lxHook = sx1 + 10f
        strokePaint.strokeWidth = pxS(2.0f)
        canvas.drawLine(pxX(sx1), pxY(sy1 + 2f), pxX(lxHook), pxY(sy1 + 2f), strokePaint)
        val lanX = lxHook + lanSwing
        val lanY = sy1 + 14f
        canvas.drawLine(pxX(lxHook), pxY(sy1 + 2f), pxX(lanX), pxY(lanY - 5f), strokePaint)

        // Warm lantern glow
        val lanPulse = 0.88f + 0.12f * sin(engine.simTime * 4.2f)
        fillPaint.color = withAlpha(0xFFFFCA68.toInt(), (48 * lanPulse).toInt())
        canvas.drawCircle(pxX(lanX), pxY(lanY), pxS(16f), fillPaint)
        fillPaint.color = 0xFFFFE49E.toInt()
        rectF.set(pxX(lanX - 3.6f), pxY(lanY - 5f), pxX(lanX + 3.6f), pxY(lanY + 5f))
        canvas.drawRoundRect(rectF, pxS(2.2f), pxS(2.2f), fillPaint)
        strokePaint.color = 0xFFAA7C4E.toInt()
        strokePaint.strokeWidth = pxS(1.4f)
        canvas.drawRoundRect(rectF, pxS(2.2f), pxS(2.2f), strokePaint)

        // Fallen mossy sitting log (warm firelit top rim!)
        rectF.set(pxX(lx - 24f), pxY(ly - 5f), pxX(lx + 24f), pxY(ly + 11f))
        fillPaint.color = 0xFF281A12.toInt()
        canvas.drawRoundRect(rectF, pxS(7f), pxS(7f), fillPaint)
        strokePaint.color = 0xFF744C34.toInt()
        strokePaint.strokeWidth = pxS(2.2f)
        canvas.drawRoundRect(rectF, pxS(7f), pxS(7f), strokePaint)
        // Cut log end rings on left side
        fillPaint.color = 0xFF3E291C.toInt()
        canvas.drawCircle(pxX(lx - 20f), pxY(ly + 3f), pxS(6.8f), fillPaint)
        strokePaint.color = 0xFF9C6D4B.toInt()
        strokePaint.strokeWidth = pxS(1.5f)
        canvas.drawCircle(pxX(lx - 20f), pxY(ly + 3f), pxS(6.8f), strokePaint)
        canvas.drawCircle(pxX(lx - 20f), pxY(ly + 3f), pxS(3.2f), strokePaint)

        // Small glowing moss accent on log
        strokePaint.color = withAlpha(style.scarfAccent, 105)
        strokePaint.strokeWidth = pxS(1.4f)
        canvas.drawLine(pxX(lx - 10f), pxY(ly - 4.5f), pxX(lx + 15f), pxY(ly - 4.5f), strokePaint)
    }

    // -----------------------------------------------------------------------
    // MARROW — The Bold Kinetic-Bone Skeleton Adventurer Hero!
    // -----------------------------------------------------------------------
    private fun drawSkeletonHero(
        canvas: Canvas,
        engine: CampfireEngine,
        style: SkeletonStyleDef,
        biome: CampBiomeDef,
    ) {
        val t = engine.simTime
        val breath = sin(t * 1.9f) * 1.2f
        val seatX = engine.heroX + 2f
        val seatY = engine.heroY - 5f

        val leanX = when (engine.heroPose) {
            SkeletonPose.WARM_HANDS -> 4.5f
            SkeletonPose.DOZE_NOD -> 2.8f
            else -> 0.5f
        }

        val hipX = seatX
        val hipY = seatY
        val shoulderX = hipX + leanX
        val shoulderY = hipY - 24f + breath

        // 1. Dangling swinging skeleton legs seated naturally off the front of the log!
        val swingA = sin(engine.legSwingPhase) * 3.8f
        val swingB = sin(engine.legSwingPhase + 2.2f) * 3.8f
        strokePaint.color = style.bonePrimary
        strokePaint.strokeWidth = pxS(2.7f)
        // Back leg
        val kneeBx = hipX + 10f
        val kneeBy = hipY + 4f
        val footBx = kneeBx + 2f + swingB
        val footBy = kneeBy + 14f
        canvas.drawLine(pxX(hipX + 1f), pxY(hipY), pxX(kneeBx), pxY(kneeBy), strokePaint)
        canvas.drawLine(pxX(kneeBx), pxY(kneeBy), pxX(footBx), pxY(footBy), strokePaint)
        canvas.drawLine(pxX(footBx), pxY(footBy), pxX(footBx + 5.5f), pxY(footBy), strokePaint)
        // Front leg
        val kneeAx = hipX + 6f
        val kneeAy = hipY + 5f
        val footAx = kneeAx + 1f + swingA
        val footAy = kneeAy + 14f
        canvas.drawLine(pxX(hipX - 2f), pxY(hipY), pxX(kneeAx), pxY(kneeAy), strokePaint)
        canvas.drawLine(pxX(kneeAx), pxY(kneeAy), pxX(footAx), pxY(footAy), strokePaint)
        canvas.drawLine(pxX(footAx), pxY(footAy), pxX(footAx + 5.5f), pxY(footAy), strokePaint)

        // 2. Pelvis & vertical kinetic spine
        strokePaint.strokeWidth = pxS(3.0f)
        canvas.drawLine(pxX(hipX - 5f), pxY(hipY), pxX(hipX + 5f), pxY(hipY), strokePaint)
        canvas.drawLine(pxX(hipX), pxY(hipY), pxX(shoulderX), pxY(shoulderY), strokePaint)

        // 3. Pulsing warm Ember-Heart inside Marrow's ribcage!
        val heartPulse = 0.78f + 0.22f * sin(t * 2.6f)
        val heartX = (hipX + shoulderX) * 0.5f + 1.5f
        val heartY = shoulderY + 10f
        fillPaint.color = withAlpha(style.heartGlow, (52 * heartPulse).toInt())
        canvas.drawCircle(pxX(heartX), pxY(heartY), pxS(8.5f), fillPaint)
        fillPaint.color = withAlpha(style.heartGlow, (195 * heartPulse).toInt())
        canvas.drawCircle(pxX(heartX), pxY(heartY), pxS(2.6f * heartPulse), fillPaint)

        // 4. Signature 3-Rib Bold Kinetic-Bone Ribcage (matching Pixel Pond's bone language!)
        strokePaint.color = style.bonePrimary
        strokePaint.strokeWidth = pxS(2.5f)
        for (ri in 0..2) {
            val ry = shoulderY + 5.5f + ri * 5.2f
            val rw = 8.5f - ri * 1.1f
            val rx = shoulderX - (ri * leanX * 0.22f)
            rectF.set(pxX(rx - rw), pxY(ry - 2.2f), pxX(rx + rw), pxY(ry + 2.8f))
            canvas.drawArc(rectF, 15f, 150f, false, strokePaint)
        }

        // 5. Flowing Adventurer's Scarf rippling smoothly behind Marrow in the midnight breeze!
        val scBaseX = shoulderX - 1f
        val scBaseY = shoulderY + 1.5f
        val scMidX = scBaseX - 13f - engine.windStrength * 5f
        val scMidY = scBaseY + 5f + sin(engine.scarfPhase) * 2.8f
        val scTipX = scMidX - 13f - engine.windStrength * 7f
        val scTipY = scMidY + 3f + sin(engine.scarfPhase - 1.2f) * 4.2f
        strokePaint.color = style.scarfColor
        strokePaint.strokeWidth = pxS(4.6f)
        canvas.drawLine(pxX(scBaseX - 6f), pxY(scBaseY), pxX(scBaseX + 7f), pxY(scBaseY + 1f), strokePaint)
        pathA.reset()
        pathA.moveTo(pxX(scBaseX - 4f), pxY(scBaseY + 1f))
        pathA.quadTo(pxX(scMidX), pxY(scMidY), pxX(scTipX), pxY(scTipY))
        strokePaint.strokeWidth = pxS(4.2f)
        canvas.drawPath(pathA, strokePaint)
        strokePaint.color = style.scarfAccent
        strokePaint.strokeWidth = pxS(1.6f)
        canvas.drawPath(pathA, strokePaint)

        // 6. Articulated Skeletal Arms (pose-driven: Relax, Warm Hands, Sip Mug, Wave Hello!)
        strokePaint.color = style.bonePrimary
        strokePaint.strokeWidth = pxS(2.6f)
        when (engine.heroPose) {
            SkeletonPose.WARM_HANDS -> {
                val rub = sin(t * 7.5f) * 1.4f
                val elX = shoulderX + 10f
                val elY = shoulderY + 10f
                val hdX = shoulderX + 22f
                val hdY = shoulderY + 7f + rub
                canvas.drawLine(pxX(shoulderX + 2f), pxY(shoulderY + 2f), pxX(elX), pxY(elY), strokePaint)
                canvas.drawLine(pxX(elX), pxY(elY), pxX(hdX), pxY(hdY), strokePaint)
                canvas.drawLine(pxX(shoulderX - 1f), pxY(shoulderY + 3f), pxX(elX + 1f), pxY(elY + 3f), strokePaint)
                canvas.drawLine(pxX(elX + 1f), pxY(elY + 3f), pxX(hdX), pxY(hdY + 3f - rub), strokePaint)
            }
            SkeletonPose.WAVE_HELLO -> {
                val wave = sin(t * 11f) * 6f
                // Left hand resting on log
                canvas.drawLine(pxX(shoulderX - 3f), pxY(shoulderY + 2f), pxX(hipX - 10f), pxY(hipY + 1f), strokePaint)
                // Right bony arm raised & waving cheerfully!
                val elX = shoulderX + 12f
                val elY = shoulderY - 3f
                val hdX = elX + 5f + wave * 0.6f
                val hdY = elY - 14f
                canvas.drawLine(pxX(shoulderX + 3f), pxY(shoulderY + 2f), pxX(elX), pxY(elY), strokePaint)
                canvas.drawLine(pxX(elX), pxY(elY), pxX(hdX), pxY(hdY), strokePaint)
            }
            SkeletonPose.SIP_MUG -> {
                // Raises cozy camp mug to jaw while tiny golden drops hilariously drip through his ribs!
                val lift = sin(min(1f, engine.poseElapsed / 0.65f) * (PI.toFloat() * 0.5f))
                val elX = shoulderX + 11f
                val elY = shoulderY + 7f - lift * 6f
                val mugX = shoulderX + 13f - lift * 2f
                val mugY = shoulderY - 3f - lift * 5f
                canvas.drawLine(pxX(shoulderX + 2f), pxY(shoulderY + 2f), pxX(elX), pxY(elY), strokePaint)
                canvas.drawLine(pxX(elX), pxY(elY), pxX(mugX), pxY(mugY), strokePaint)
                // Little tin camp mug
                fillPaint.color = 0xFFD98A46.toInt()
                rectF.set(pxX(mugX - 3.5f), pxY(mugY - 4f), pxX(mugX + 3.5f), pxY(mugY + 4f))
                canvas.drawRoundRect(rectF, pxS(1.4f), pxS(1.4f), fillPaint)
                strokePaint.color = 0xFFFFE8C2.toInt()
                strokePaint.strokeWidth = pxS(1.3f)
                canvas.drawRoundRect(rectF, pxS(1.4f), pxS(1.4f), strokePaint)
                // Draw comical droplets dripping straight down through his ribcage!
                fillPaint.color = withAlpha(0xFFFFCA66.toInt(), 220)
                for (dr in engine.ribDrips) {
                    if (dr.active) {
                        canvas.drawCircle(pxX(dr.x), pxY(dr.y), pxS(1.7f), fillPaint)
                    }
                }
            }
            else -> {
                // Relaxed hands resting comfortably on knees / log
                canvas.drawLine(pxX(shoulderX - 3f), pxY(shoulderY + 2f), pxX(hipX - 11f), pxY(hipY + 1f), strokePaint)
                canvas.drawLine(pxX(shoulderX + 3f), pxY(shoulderY + 2f), pxX(hipX + 9f), pxY(hipY + 3f), strokePaint)
            }
        }

        // 7. Expressive Articulated Skull + Glowing Soul Eyes + Outfit Headgear!
        val skullX = shoulderX + 1.5f
        val skullY = shoulderY - 14.5f
        canvas.save()
        canvas.rotate(engine.headTiltDeg, pxX(skullX), pxY(skullY + 10f))

        // Crisp dark-filled ivory-outlined minimalist skull
        fillPaint.color = 0xFF0A0D14.toInt()
        rectF.set(pxX(skullX - 11.5f), pxY(skullY - 11f), pxX(skullX + 11.5f), pxY(skullY + 8.5f))
        canvas.drawRoundRect(rectF, pxS(10f), pxS(10f), fillPaint)
        strokePaint.color = style.bonePrimary
        strokePaint.strokeWidth = pxS(2.8f)
        canvas.drawRoundRect(rectF, pxS(10f), pxS(10f), strokePaint)

        // Subtle warm firelight rim on the fire-facing (right) cheek of the skull!
        strokePaint.color = withAlpha(biome.fireInner, (110 * engine.fireFlicker).toInt().coerceIn(40, 170))
        strokePaint.strokeWidth = pxS(1.5f)
        canvas.drawArc(rectF, -45f, 80f, false, strokePaint)

        // Jaw & tiny cute skeleton teeth line
        fillPaint.color = 0xFF0A0D14.toInt()
        rectF.set(pxX(skullX - 6.5f), pxY(skullY + 6.5f), pxX(skullX + 7.5f), pxY(skullY + 12f))
        canvas.drawRoundRect(rectF, pxS(3f), pxS(3f), fillPaint)
        strokePaint.color = style.bonePrimary
        strokePaint.strokeWidth = pxS(2.2f)
        canvas.drawRoundRect(rectF, pxS(3f), pxS(3f), strokePaint)

        // Expressive Glowing Soul-Eyes (track fireflies, blink naturally, smile when waving!)
        val lxOff = engine.eyeLookX * 2.2f
        val lyOff = engine.eyeLookY * 1.8f
        val eyeL = skullX - 3.6f + lxOff
        val eyeR = skullX + 4.8f + lxOff
        val eyeY = skullY - 0.5f + lyOff
        val eyeR_u = 2.6f

        if (engine.heroBlink >= 0.7f) {
            strokePaint.color = style.eyeGlow
            strokePaint.strokeWidth = pxS(2.0f)
            canvas.drawLine(pxX(eyeL - 2.4f), pxY(eyeY), pxX(eyeL + 2.4f), pxY(eyeY), strokePaint)
            canvas.drawLine(pxX(eyeR - 2.4f), pxY(eyeY), pxX(eyeR + 2.4f), pxY(eyeY), strokePaint)
        } else {
            // Soft eye glow aura + bright glowing soul pupils
            fillPaint.color = withAlpha(style.eyeGlow, 52)
            canvas.drawCircle(pxX(eyeL), pxY(eyeY), pxS(eyeR_u * 2.1f), fillPaint)
            canvas.drawCircle(pxX(eyeR), pxY(eyeY), pxS(eyeR_u * 2.1f), fillPaint)
            fillPaint.color = style.eyeGlow
            canvas.drawCircle(pxX(eyeL), pxY(eyeY), pxS(eyeR_u), fillPaint)
            canvas.drawCircle(pxX(eyeR), pxY(eyeY), pxS(eyeR_u), fillPaint)
            fillPaint.color = Color.WHITE
            canvas.drawCircle(pxX(eyeL - 0.6f), pxY(eyeY - 0.7f), pxS(0.85f), fillPaint)
            canvas.drawCircle(pxX(eyeR - 0.6f), pxY(eyeY - 0.7f), pxS(0.85f), fillPaint)
        }

        // Distinct Adventurer Headgear per selectable SkeletonStyleId!
        drawHeroHeadgear(canvas, skullX, skullY, style, t)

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
                // Minimalist battered knight brow-helm & crest plume
                strokePaint.color = style.hatAccent
                strokePaint.strokeWidth = pxS(2.6f)
                rectF.set(pxX(sx - 12.5f), pxY(sy - 13f), pxX(sx + 12.5f), pxY(sy + 1f))
                canvas.drawArc(rectF, 190f, 160f, false, strokePaint)
                strokePaint.color = style.scarfColor
                strokePaint.strokeWidth = pxS(3.2f)
                canvas.drawLine(pxX(sx - 2f), pxY(sy - 13f), pxX(sx - 9f), pxY(sy - 20f + sin(t * 3f) * 1.4f), strokePaint)
            }
            SkeletonStyleId.MOSS_DRUID -> {
                // Cute glowing tiny forest sprout leaf growing from skull crown!
                strokePaint.color = style.hatAccent
                strokePaint.strokeWidth = pxS(2.2f)
                val sw = sin(t * 2.2f) * 2.0f
                canvas.drawLine(pxX(sx), pxY(sy - 11f), pxX(sx + sw), pxY(sy - 19f), strokePaint)
                fillPaint.color = style.hatAccent
                canvas.drawCircle(pxX(sx + sw + 2.5f), pxY(sy - 20f), pxS(3.0f), fillPaint)
                canvas.drawCircle(pxX(sx + sw - 2.5f), pxY(sy - 18f), pxS(2.2f), fillPaint)
            }
            SkeletonStyleId.STAR_MAGE -> {
                // Classic minimalist midnight pointed wizard hat!
                pathA.reset()
                pathA.moveTo(pxX(sx - 16f), pxY(sy - 8f))
                pathA.lineTo(pxX(sx - 2f), pxY(sy - 29f))
                pathA.lineTo(pxX(sx + 15f), pxY(sy - 8f))
                pathA.close()
                fillPaint.color = 0xFF141B36.toInt()
                canvas.drawPath(pathA, fillPaint)
                strokePaint.color = style.scarfAccent
                strokePaint.strokeWidth = pxS(2.2f)
                canvas.drawPath(pathA, strokePaint)
            }
            SkeletonStyleId.CAMP_COOK -> {
                // Cozy knit explorer beanie with tiny pom-pom!
                rectF.set(pxX(sx - 12f), pxY(sy - 16f), pxX(sx + 12f), pxY(sy - 4f))
                fillPaint.color = style.hatAccent
                canvas.drawRoundRect(rectF, pxS(6f), pxS(6f), fillPaint)
                fillPaint.color = style.scarfAccent
                canvas.drawCircle(pxX(sx), pxY(sy - 18f), pxS(3.2f), fillPaint)
            }
            else -> Unit // Wanderer & Frost Nomad show Marrow's iconic clean skull silhouette!
        }
    }

    private fun drawBonfire(canvas: Canvas, engine: CampfireEngine, biome: CampBiomeDef) {
        val fx = engine.fireX
        val fy = engine.fireY
        val t = engine.simTime
        val scaleF = engine.fireIntensity * engine.fireFlicker

        // Stacked crossed campfire logs
        strokePaint.color = 0xFF4A2E1E.toInt()
        strokePaint.strokeWidth = pxS(5.2f)
        canvas.drawLine(pxX(fx - 17f), pxY(fy + 4f), pxX(fx + 14f), pxY(fy - 5f), strokePaint)
        canvas.drawLine(pxX(fx + 17f), pxY(fy + 4f), pxX(fx - 14f), pxY(fy - 5f), strokePaint)
        strokePaint.color = withAlpha(biome.fireOuter, 150)
        strokePaint.strokeWidth = pxS(1.8f)
        canvas.drawLine(pxX(fx - 11f), pxY(fy + 1f), pxX(fx + 10f), pxY(fy - 3f), strokePaint)

        // Stone fire-ring pebbles
        fillPaint.color = 0xFF222A32.toInt()
        strokePaint.color = 0xFF566876.toInt()
        strokePaint.strokeWidth = pxS(1.4f)
        for (ox in floatArrayOf(-18f, -8f, 3f, 14f, 22f)) {
            val py = fy + 6.5f + (if (ox == 3f) 1.5f else 0f)
            canvas.drawCircle(pxX(fx + ox), pxY(py), pxS(4.0f), fillPaint)
            canvas.drawCircle(pxX(fx + ox), pxY(py), pxS(4.0f), strokePaint)
        }

        // 3 Organic Dancing Flame Layers (Outer -> Inner -> Core)
        val sway1 = sin(t * 7.8f) * 3.8f + engine.windStrength * 5.0f
        val sway2 = cos(t * 10.4f + 0.9f) * 2.6f + engine.windStrength * 3.2f
        drawFlameTongue(canvas, fx, fy - 1f, 16f * scaleF, 42f * scaleF, sway1, biome.fireOuter)
        drawFlameTongue(canvas, fx - 5f, fy - 1f, 9f * scaleF, 27f * scaleF, sway2 - 2f, biome.fireOuter)
        drawFlameTongue(canvas, fx + 5f, fy - 1f, 9f * scaleF, 24f * scaleF, sway1 + 2.5f, biome.fireOuter)
        drawFlameTongue(canvas, fx, fy - 2f, 10.5f * scaleF, 29f * scaleF, sway2, biome.fireInner)
        drawFlameTongue(canvas, fx, fy - 2f, 5.2f * scaleF, 16f * scaleF, sway2 * 0.5f, biome.fireCore)
    }

    private fun drawFlameTongue(
        canvas: Canvas,
        cxU: Float,
        baseYU: Float,
        halfWU: Float,
        heightU: Float,
        tipSwayU: Float,
        color: Int,
    ) {
        pathA.reset()
        pathA.moveTo(pxX(cxU - halfWU), pxY(baseYU))
        pathA.quadTo(
            pxX(cxU - halfWU * 0.9f),
            pxY(baseYU - heightU * 0.55f),
            pxX(cxU + tipSwayU),
            pxY(baseYU - heightU),
        )
        pathA.quadTo(
            pxX(cxU + halfWU * 0.9f),
            pxY(baseYU - heightU * 0.55f),
            pxX(cxU + halfWU),
            pxY(baseYU),
        )
        pathA.close()
        fillPaint.color = color
        canvas.drawPath(pathA, fillPaint)
    }

    private fun drawEmbers(canvas: Canvas, engine: CampfireEngine, biome: CampBiomeDef) {
        for (e in engine.embers) {
            if (!e.active) continue
            val u = (e.age / e.maxAge).coerceIn(0f, 1f)
            val a = ((1f - u) * 245f).toInt().coerceIn(0, 255)
            val col = if (u < 0.45f) biome.fireInner else biome.fireOuter
            fillPaint.color = withAlpha(col, a / 3)
            canvas.drawCircle(pxX(e.x), pxY(e.y), pxS(e.size * 2.1f), fillPaint)
            fillPaint.color = withAlpha(col, a)
            canvas.drawCircle(pxX(e.x), pxY(e.y), pxS(e.size * (1f - u * 0.4f)), fillPaint)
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
                fillPaint.color = withAlpha(rgb, (44 * alpha).toInt())
                canvas.drawCircle(cx, cy, r * 3.8f, fillPaint)
            }
            fillPaint.color = withAlpha(rgb, (105 * alpha).toInt())
            canvas.drawCircle(cx, cy, r * 1.9f, fillPaint)
            fillPaint.color = withAlpha(Color.WHITE, (245 * alpha).toInt())
            canvas.drawCircle(cx, cy, r * 0.72f, fillPaint)
        }
    }

    private fun drawWoodlandGuests(canvas: Canvas, engine: CampfireEngine, biome: CampBiomeDef) {
        // 1. Night Owl guest
        val owl = engine.owl
        if (owl.active) {
            val ox = pxX(owl.x)
            val oy = pxY(owl.y)
            val wing = if (owl.state == 1) 0f else sin(owl.wingPhase) * pxS(11f)
            strokePaint.color = 0xFF8AA8BE.toInt()
            strokePaint.strokeWidth = pxS(2.2f)
            if (owl.state != 1) {
                canvas.drawLine(ox - pxS(4f), oy, ox - pxS(15f), oy - wing, strokePaint)
                canvas.drawLine(ox + pxS(4f), oy, ox + pxS(15f), oy - wing, strokePaint)
            }
            fillPaint.color = 0xFF18222C.toInt()
            rectF.set(ox - pxS(6.5f), oy - pxS(8f), ox + pxS(6.5f), oy + pxS(8f))
            canvas.drawRoundRect(rectF, pxS(6f), pxS(6f), fillPaint)
            canvas.drawRoundRect(rectF, pxS(6f), pxS(6f), strokePaint)
            // Big glowing amber owl eyes
            if (owl.blinkTimer > 0f) {
                fillPaint.color = 0xFFFFCA66.toInt()
                canvas.drawCircle(ox - pxS(2.6f), oy - pxS(3f), pxS(1.7f), fillPaint)
                canvas.drawCircle(ox + pxS(2.6f), oy - pxS(3f), pxS(1.7f), fillPaint)
            }
        }

        // 2. Orbiting Glowing Ember Moth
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
            strokePaint.strokeWidth = pxS(1.6f)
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

    private fun withAlpha(color: Int, alpha: Int): Int =
        (color and 0x00FFFFFF) or (alpha.coerceIn(0, 255) shl 24)

    private fun dimColor(color: Int, factor: Float): Int {
        val r = (Color.red(color) * factor).toInt().coerceIn(0, 255)
        val g = (Color.green(color) * factor).toInt().coerceIn(0, 255)
        val b = (Color.blue(color) * factor).toInt().coerceIn(0, 255)
        return Color.rgb(r, g, b)
    }
}
