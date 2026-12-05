package com.denberg28.pixelbone

import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.cos
import kotlin.math.hypot
import kotlin.math.sin
import kotlin.random.Random

// ---------------------------------------------------------------------------
// Simulation — Bounded Zero-Allocation Entities for Pixel Bone Campfire
// ---------------------------------------------------------------------------
enum class SkeletonPose {
    RELAX_LOG,
    WARM_HANDS,
    SIP_MUG,
    WAVE_HELLO,
    DOZE_NOD,
}

class FireflyEntity {
    var active: Boolean = false
    var x: Float = 0f
    var y: Float = 0f
    var vx: Float = 0f
    var vy: Float = 0f
    var age: Float = 0f
    var maxAge: Float = 9f
    var pulsePhase: Float = 0f
    var pulseSpeed: Float = 2.1f
    var radius: Float = 2.6f
    var warmGold: Boolean = true
}

class EmberEntity {
    var active: Boolean = false
    var x: Float = 0f
    var y: Float = 0f
    var vx: Float = 0f
    var vy: Float = 0f
    var age: Float = 0f
    var maxAge: Float = 2.4f
    var size: Float = 2.0f
    var phase: Float = 0f
}

class StarEntity {
    var xFrac: Float = 0f
    var yFrac: Float = 0f
    var size: Float = 1.4f
    var phase: Float = 0f
    var speed: Float = 1.5f
}

class FallingLeafEntity {
    var active: Boolean = false
    var x: Float = 0f
    var y: Float = 0f
    var vx: Float = 0f
    var vy: Float = 0f
    var phase: Float = 0f
    var size: Float = 3.5f
}

class RibDripEntity {
    var active: Boolean = false
    var x: Float = 0f
    var y: Float = 0f
    var vy: Float = 0f
    var age: Float = 0f
}

class ShootingStarEntity {
    var active: Boolean = false
    var x: Float = 0f
    var y: Float = 0f
    var vx: Float = 0f
    var vy: Float = 0f
    var age: Float = 0f
    var maxAge: Float = 0.85f
}

class OwlGuestEntity {
    var active: Boolean = false
    var x: Float = 0f
    var y: Float = 0f
    var targetX: Float = 0f
    var targetY: Float = 0f
    var state: Int = 0   // 0=swoop_in, 1=perched, 2=fly_out
    var timer: Float = 0f
    var wingPhase: Float = 0f
    var blinkTimer: Float = 2.0f
    var facing: Int = 1
}

class EmberMothEntity {
    var active: Boolean = false
    var angle: Float = 0f
    var age: Float = 0f
    var maxAge: Float = 14f
    var orbitRx: Float = 32f
    var orbitRy: Float = 18f
    var wingPhase: Float = 0f
}

class TouchSparkEntity {
    var active: Boolean = false
    var x: Float = 0f
    var y: Float = 0f
    var age: Float = 0f
    var maxAge: Float = 0.9f
    var warm: Boolean = true
}

class CampfireEngine(seed: Long = 0xB04E5C01L) {

    companion object {
        const val MAX_FIREFLIES = 18
        const val MAX_EMBERS = 28
        const val MAX_STARS = 36
        const val MAX_LEAVES = 10
        const val MAX_RIB_DRIPS = 8
        const val MAX_TOUCH_SPARKS = 6
    }

    private val rng = Random(seed)

    var worldW: Float = 320f
        private set
    var worldH: Float = 568f
        private set
    var groundBaseY: Float = 450f
        private set

    // Anchor coordinates computed cleanly from world dimensions (portrait & landscape safe!)
    var fireX: Float = 184f
        private set
    var fireY: Float = 442f
        private set
    var heroX: Float = 114f
        private set
    var heroY: Float = 434f
        private set

    var activeBiome: CampBiomeId = CampBiomeId.WHISPERING_PINES
        private set
    var activeStyle: SkeletonStyleId = SkeletonStyleId.WANDERER
        private set

    var simTime: Float = 0f
        private set
    var bannerTimer: Float = 3.2f
        private set
    var windStrength: Float = 0.25f
        private set
    var windTarget: Float = 0.25f
    private var windTimer: Float = 6f

    // Interactive bonfire intensity (1.0 normal, up to 1.72 when stoked!)
    var fireIntensity: Float = 1.0f
        private set
    var fireFlicker: Float = 1.0f
        private set
    private var emberSpawnAccum: Float = 0f

    // Marrow Hero Skeleton animation state
    var heroPose: SkeletonPose = SkeletonPose.RELAX_LOG
        private set
    var poseTimer: Float = 7.5f
        private set
    var poseElapsed: Float = 0f
        private set
    var heroBlink: Float = 0f
        private set
    private var blinkCooldown: Float = 2.6f
    private var blinkDuration: Float = 0f
    var eyeLookX: Float = 0.4f
        private set
    var eyeLookY: Float = 0f
        private set
    var headTiltDeg: Float = 0f
        private set
    var legSwingPhase: Float = 0f
        private set
    var scarfPhase: Float = 0f
        private set
    private var mugDripAccum: Float = 0f

    // Bounded zero-allocation entity pools
    val fireflies = Array(MAX_FIREFLIES) { FireflyEntity() }
    val embers = Array(MAX_EMBERS) { EmberEntity() }
    val stars = Array(MAX_STARS) { StarEntity() }
    val leaves = Array(MAX_LEAVES) { FallingLeafEntity() }
    val ribDrips = Array(MAX_RIB_DRIPS) { RibDripEntity() }
    val touchSparks = Array(MAX_TOUCH_SPARKS) { TouchSparkEntity() }
    val shootingStar = ShootingStarEntity()
    val owl = OwlGuestEntity()
    val moth = EmberMothEntity()

    private var fireflyWaveTimer: Float = 2.0f
    private var fireflyStrayTimer: Float = 4.5f
    private var shootingStarTimer: Float = 11.0f
    private var owlTimer: Float = 14.0f
    private var mothTimer: Float = 9.0f

    init {
        initStars()
        setWorldSize(320f, 568f)
        reset()
    }

    private fun randFloat(minV: Float, maxV: Float): Float =
        minV + rng.nextFloat() * (maxV - minV)

    private fun initStars() {
        for (i in 0 until MAX_STARS) {
            stars[i].xFrac = rng.nextFloat()
            stars[i].yFrac = 0.04f + rng.nextFloat() * 0.44f
            stars[i].size = randFloat(0.9f, 2.3f)
            stars[i].phase = randFloat(0f, (2.0 * PI).toFloat())
            stars[i].speed = randFloat(0.9f, 2.6f)
        }
    }

    fun setWorldSize(widthU: Float, heightU: Float) {
        if (!widthU.isFinite() || !heightU.isFinite()) return
        val w = widthU.coerceIn(220f, 960f)
        val h = heightU.coerceIn(220f, 960f)
        val prevW = worldW
        val prevH = worldH
        worldW = w
        worldH = h

        val isLandscape = w > h
        groundBaseY = if (isLandscape) h * 0.77f else h * 0.76f
        val campSpan = if (isLandscape) 66f else 48f
        heroX = w * 0.5f - campSpan * 0.62f
        fireX = w * 0.5f + campSpan * 0.68f
        fireY = CampfireCatalog.groundSurfaceY(fireX, w, groundBaseY, activeBiome) - 4f
        heroY = CampfireCatalog.groundSurfaceY(heroX, w, groundBaseY, activeBiome) - 10f

        if (prevW > 1f && prevH > 1f) {
            val sx = w / prevW
            val sy = h / prevH
            for (ff in fireflies) {
                if (ff.active) {
                    ff.x = (ff.x * sx).coerceIn(12f, w - 12f)
                    ff.y = (ff.y * sy).coerceIn(24f, groundBaseY - 12f)
                }
            }
            for (e in embers) {
                if (e.active) {
                    e.x = (e.x * sx).coerceIn(10f, w - 10f)
                    e.y = (e.y * sy).coerceIn(12f, groundBaseY)
                }
            }
            if (owl.active) {
                owl.x = (owl.x * sx).coerceIn(-40f, w + 40f)
                owl.y = (owl.y * sy).coerceIn(32f, groundBaseY - 60f)
                owl.targetX = (owl.targetX * sx).coerceIn(32f, w - 32f)
                owl.targetY = (owl.targetY * sy).coerceIn(54f, groundBaseY - 90f)
            }
        }
    }

    fun reset() {
        simTime = 0f
        fireIntensity = 1.0f
        heroPose = SkeletonPose.RELAX_LOG
        poseTimer = randFloat(5.5f, 9.5f)
        poseElapsed = 0f
        bannerTimer = 3.2f
        for (ff in fireflies) ff.active = false
        for (e in embers) e.active = false
        for (l in leaves) l.active = false
        for (d in ribDrips) d.active = false
        for (ts in touchSparks) ts.active = false
        shootingStar.active = false
        owl.active = false
        moth.active = false

        // Welcome initial embers & soft fireflies right on boot!
        repeat(8) { spawnEmber(initial = true) }
        repeat(6) { spawnFirefly(nearFire = false) }
        fireflyWaveTimer = randFloat(4.5f, 9.5f)
        fireflyStrayTimer = randFloat(3.0f, 6.5f)
        shootingStarTimer = randFloat(8.0f, 16.0f)
        owlTimer = randFloat(10.0f, 18.0f)
        mothTimer = randFloat(6.0f, 12.0f)
    }

    fun clearBanner() {
        bannerTimer = 0f
    }

    fun selectBiome(biome: CampBiomeId, showBanner: Boolean = true) {
        activeBiome = biome
        fireY = CampfireCatalog.groundSurfaceY(fireX, worldW, groundBaseY, activeBiome) - 4f
        heroY = CampfireCatalog.groundSurfaceY(heroX, worldW, groundBaseY, activeBiome) - 10f
        if (showBanner) bannerTimer = 3.0f
        triggerFireflies(4)
    }

    fun cycleBiome(delta: Int): CampBiomeId {
        val count = CampBiomeId.entries.size
        val nextIdx = ((activeBiome.index + delta) % count + count) % count
        val next = CampBiomeId.fromIndex(nextIdx)
        selectBiome(next, showBanner = true)
        return next
    }

    fun selectStyle(style: SkeletonStyleId) {
        activeStyle = style
        triggerHeroPose(SkeletonPose.WAVE_HELLO, 2.8f)
    }

    fun randomizeMix(): Pair<CampBiomeId, SkeletonStyleId> {
        val otherBiomes = CampBiomeId.entries.filter { it != activeBiome }
        val nextBiome = otherBiomes[rng.nextInt(otherBiomes.size)]
        val otherStyles = SkeletonStyleId.entries.filter { it != activeStyle }
        val nextStyle = otherStyles[rng.nextInt(otherStyles.size)]
        activeBiome = nextBiome
        activeStyle = nextStyle
        fireY = CampfireCatalog.groundSurfaceY(fireX, worldW, groundBaseY, activeBiome) - 4f
        heroY = CampfireCatalog.groundSurfaceY(heroX, worldW, groundBaseY, activeBiome) - 10f
        bannerTimer = 3.0f
        stokeFire()
        triggerFireflies(5)
        return nextBiome to nextStyle
    }

    fun stokeFire() {
        fireIntensity = (fireIntensity + 0.55f).coerceAtMost(1.75f)
        repeat(8) { spawnEmber(burst = true) }
        spawnTouchSpark(fireX, fireY - 14f, warm = true)
        if (heroPose == SkeletonPose.RELAX_LOG || heroPose == SkeletonPose.DOZE_NOD) {
            triggerHeroPose(SkeletonPose.WARM_HANDS, 4.6f)
        }
    }

    fun triggerHeroPose(pose: SkeletonPose, duration: Float) {
        heroPose = pose
        poseTimer = duration
        poseElapsed = 0f
        mugDripAccum = 0f
    }

    fun triggerFireflies(count: Int = 4, atX: Float? = null, atY: Float? = null) {
        repeat(count) {
            spawnFirefly(nearFire = false, atX = atX, atY = atY)
        }
    }

    fun triggerShootingStar() {
        if (shootingStar.active) return
        shootingStar.active = true
        val fromLeft = rng.nextBoolean()
        shootingStar.x = if (fromLeft) randFloat(worldW * 0.12f, worldW * 0.45f) else randFloat(worldW * 0.55f, worldW * 0.88f)
        shootingStar.y = randFloat(worldH * 0.06f, worldH * 0.24f)
        shootingStar.vx = if (fromLeft) randFloat(150f, 220f) else randFloat(-220f, -150f)
        shootingStar.vy = randFloat(55f, 105f)
        shootingStar.age = 0f
        shootingStar.maxAge = randFloat(0.65f, 0.95f)
    }

    /** Interactive tap dispatch: returns true if bonfire was stoked (for sound crackle). */
    fun handleTapAt(xU: Float, yU: Float): TapResult {
        if (!xU.isFinite() || !yU.isFinite()) return TapResult.NONE
        val dFire = hypot(xU - fireX, yU - (fireY - 16f))
        if (dFire < 46f) {
            stokeFire()
            return TapResult.BONFIRE_STOKED
        }
        val dHero = hypot(xU - heroX, yU - (heroY - 28f))
        if (dHero < 42f) {
            val nextPose = when (heroPose) {
                SkeletonPose.WAVE_HELLO -> SkeletonPose.SIP_MUG
                SkeletonPose.SIP_MUG -> SkeletonPose.WARM_HANDS
                else -> SkeletonPose.WAVE_HELLO
            }
            triggerHeroPose(nextPose, if (nextPose == SkeletonPose.SIP_MUG) 4.4f else 3.2f)
            spawnTouchSpark(heroX, heroY - 46f, warm = true)
            return TapResult.HERO_REACTED
        }
        // Sky or forest tap: spawn gentle fireflies + shooting star if upper sky!
        spawnTouchSpark(xU, yU, warm = false)
        triggerFireflies(3, atX = xU, atY = yU)
        if (yU < worldH * 0.42f) {
            triggerShootingStar()
        }
        return TapResult.FOREST_SPARK
    }

    enum class TapResult { NONE, BONFIRE_STOKED, HERO_REACTED, FOREST_SPARK }

    fun activeFireflyCount(): Int = fireflies.count { it.active }
    fun activeEmberCount(): Int = embers.count { it.active }

    private fun spawnTouchSpark(x: Float, y: Float, warm: Boolean) {
        val slot = touchSparks.firstOrNull { !it.active } ?: touchSparks[0]
        slot.active = true
        slot.x = x
        slot.y = y
        slot.age = 0f
        slot.maxAge = 0.85f
        slot.warm = warm
    }

    private fun spawnEmber(initial: Boolean = false, burst: Boolean = false) {
        val slot = embers.firstOrNull { !it.active } ?: return
        slot.active = true
        slot.x = fireX + randFloat(-14f, 14f)
        slot.y = fireY - randFloat(4f, if (initial) 70f else 18f)
        slot.vx = randFloat(-14f, 14f) + windStrength * 12f
        slot.vy = -randFloat(if (burst) 34f else 18f, if (burst) 64f else 42f)
        slot.age = if (initial) randFloat(0f, 1.2f) else 0f
        slot.maxAge = randFloat(1.7f, 3.3f)
        slot.size = randFloat(1.4f, 2.8f)
        slot.phase = randFloat(0f, (2.0 * PI).toFloat())
    }

    private fun spawnFirefly(nearFire: Boolean = false, atX: Float? = null, atY: Float? = null) {
        val slot = fireflies.firstOrNull { !it.active } ?: return
        slot.active = true
        slot.x = atX ?: if (nearFire) {
            fireX + randFloat(-75f, 75f)
        } else {
            randFloat(20f, worldW - 20f)
        }
        slot.y = atY ?: randFloat(worldH * 0.24f, groundBaseY - 18f)
        slot.vx = randFloat(-9f, 9f)
        slot.vy = randFloat(-6f, 5f)
        slot.age = 0f
        slot.maxAge = randFloat(6.5f, 13.5f)
        slot.pulsePhase = randFloat(0f, (2.0 * PI).toFloat())
        slot.pulseSpeed = randFloat(1.4f, 2.9f)
        slot.radius = randFloat(1.9f, 3.2f)
        slot.warmGold = rng.nextFloat() < 0.70f
    }

    private fun spawnRibDrip() {
        val slot = ribDrips.firstOrNull { !it.active } ?: return
        slot.active = true
        slot.x = heroX + randFloat(1f, 7f)
        slot.y = heroY - 30f
        slot.vy = randFloat(16f, 26f)
        slot.age = 0f
    }

    fun update(dtRaw: Float) {
        if (!dtRaw.isFinite() || dtRaw <= 0f) return
        val dt = dtRaw.coerceAtMost(0.05f)
        simTime += dt

        if (bannerTimer > 0f) {
            bannerTimer = (bannerTimer - dt).coerceAtLeast(0f)
        }

        // Gentle shifting forest night breeze
        windTimer -= dt
        if (windTimer <= 0f) {
            windTarget = randFloat(-0.45f, 0.75f)
            windTimer = randFloat(5.5f, 11.5f)
        }
        windStrength += (windTarget - windStrength) * (dt * 0.55f).coerceAtMost(1f)

        // Bonfire intensity decay & organic multi-harmonic flicker
        fireIntensity += (1.0f - fireIntensity) * (dt * 0.62f).coerceAtMost(1f)
        fireFlicker = 0.88f +
            0.07f * sin(simTime * 11.3f) +
            0.05f * sin(simTime * 19.7f + 1.2f) +
            0.03f * cos(simTime * 29.1f)

        // Continuous rising campfire embers
        emberSpawnAccum += dt * (4.2f * fireIntensity)
        while (emberSpawnAccum >= 1f) {
            emberSpawnAccum -= 1f
            spawnEmber()
        }
        for (e in embers) {
            if (!e.active) continue
            e.age += dt
            if (e.age >= e.maxAge) {
                e.active = false
                continue
            }
            val swirl = sin(simTime * 3.4f + e.phase) * 14f
            e.x += (e.vx + swirl + windStrength * 16f) * dt
            e.y += e.vy * dt
            e.vy *= (1f - 0.14f * dt).coerceAtLeast(0.8f)
        }

        // Random organic firefly waves + quiet stray sparks
        fireflyWaveTimer -= dt
        if (fireflyWaveTimer <= 0f) {
            val waveCount = rng.nextInt(2, 5)
            repeat(waveCount) { spawnFirefly() }
            fireflyWaveTimer = randFloat(11.0f, 22.0f)
        }
        fireflyStrayTimer -= dt
        if (fireflyStrayTimer <= 0f) {
            spawnFirefly()
            fireflyStrayTimer = randFloat(4.5f, 9.5f)
        }
        for (ff in fireflies) {
            if (!ff.active) continue
            ff.age += dt
            if (ff.age >= ff.maxAge) {
                ff.active = false
                continue
            }
            ff.pulsePhase += dt * ff.pulseSpeed
            val wanderX = sin(simTime * 0.85f + ff.pulsePhase) * 9.5f + windStrength * 5.0f
            val wanderY = cos(simTime * 1.05f + ff.pulsePhase * 0.7f) * 6.5f
            ff.x += (ff.vx + wanderX) * dt
            ff.y += (ff.vy + wanderY) * dt
            if (ff.x < 10f) { ff.x = 10f; ff.vx = abs(ff.vx) }
            if (ff.x > worldW - 10f) { ff.x = worldW - 10f; ff.vx = -abs(ff.vx) }
            if (ff.y < worldH * 0.16f) { ff.y = worldH * 0.16f; ff.vy = abs(ff.vy) }
            if (ff.y > groundBaseY - 12f) { ff.y = groundBaseY - 12f; ff.vy = -abs(ff.vy) }
        }

        // Autumn / Shrine drifting leaves
        val bDef = CampfireCatalog.biome(activeBiome)
        if (bDef.hasFallingLeaves && rng.nextFloat() < dt * 0.9f) {
            val slot = leaves.firstOrNull { !it.active }
            if (slot != null) {
                slot.active = true
                slot.x = randFloat(12f, worldW - 12f)
                slot.y = randFloat(worldH * 0.08f, worldH * 0.25f)
                slot.vx = windStrength * 18f + randFloat(-8f, 10f)
                slot.vy = randFloat(14f, 24f)
                slot.phase = randFloat(0f, 6.28f)
                slot.size = randFloat(2.8f, 4.4f)
            }
        }
        for (lf in leaves) {
            if (!lf.active) continue
            lf.phase += dt * 2.4f
            lf.x += (lf.vx + sin(lf.phase) * 16f + windStrength * 10f) * dt
            lf.y += lf.vy * dt
            if (lf.y > groundBaseY + 6f || lf.x < -16f || lf.x > worldW + 16f) {
                lf.active = false
            }
        }

        // Update Marrow Skeleton Hero animations, natural poses & innocent mug-drip comedy!
        updateHero(dt)

        // Shooting star
        shootingStarTimer -= dt
        if (shootingStarTimer <= 0f) {
            triggerShootingStar()
            shootingStarTimer = randFloat(14.0f, 28.0f)
        }
        if (shootingStar.active) {
            shootingStar.age += dt
            shootingStar.x += shootingStar.vx * dt
            shootingStar.y += shootingStar.vy * dt
            if (shootingStar.age >= shootingStar.maxAge) {
                shootingStar.active = false
            }
        }

        // Occasional Night Owl guest
        owlTimer -= dt
        if (!owl.active && owlTimer <= 0f) {
            owl.active = true
            val fromLeft = rng.nextBoolean()
            owl.facing = if (fromLeft) 1 else -1
            owl.x = if (fromLeft) -24f else worldW + 24f
            owl.y = worldH * 0.22f
            owl.targetX = if (fromLeft) worldW * 0.24f else worldW * 0.78f
            owl.targetY = worldH * 0.34f
            owl.state = 0
            owl.timer = 0f
            owl.blinkTimer = 1.6f
        }
        if (owl.active) {
            owl.timer += dt
            owl.wingPhase += dt * (if (owl.state == 1) 1.5f else 9.5f)
            when (owl.state) {
                0 -> {
                    owl.x += (owl.targetX - owl.x) * (dt * 1.9f).coerceAtMost(1f)
                    owl.y += (owl.targetY - owl.y) * (dt * 1.9f).coerceAtMost(1f)
                    if (hypot(owl.targetX - owl.x, owl.targetY - owl.y) < 4f) {
                        owl.state = 1
                        owl.timer = 0f
                    }
                }
                1 -> {
                    owl.blinkTimer -= dt
                    if (owl.blinkTimer <= -0.18f) owl.blinkTimer = randFloat(2.2f, 4.0f)
                    if (owl.timer >= 8.5f) {
                        owl.state = 2
                        owl.timer = 0f
                        owl.facing = if (owl.x < worldW * 0.5f) -1 else 1
                    }
                }
                else -> {
                    owl.x += owl.facing * 56f * dt
                    owl.y -= 18f * dt
                    if (owl.x < -36f || owl.x > worldW + 36f) {
                        owl.active = false
                        owlTimer = randFloat(24.0f, 44.0f)
                    }
                }
            }
        }

        // Occasional Glowing Ember Moth orbiting firelight
        mothTimer -= dt
        if (!moth.active && mothTimer <= 0f) {
            moth.active = true
            moth.age = 0f
            moth.maxAge = randFloat(10f, 16f)
            moth.angle = randFloat(0f, 6.28f)
            moth.orbitRx = randFloat(26f, 44f)
            moth.orbitRy = randFloat(14f, 24f)
        }
        if (moth.active) {
            moth.age += dt
            moth.angle += dt * 1.35f
            moth.wingPhase += dt * 22f
            if (moth.age >= moth.maxAge) {
                moth.active = false
                mothTimer = randFloat(14.0f, 26.0f)
            }
        }

        // Touch sparkles
        for (ts in touchSparks) {
            if (!ts.active) continue
            ts.age += dt
            if (ts.age >= ts.maxAge) ts.active = false
        }
    }

    private fun updateHero(dt: Float) {
        scarfPhase += dt * (2.8f + abs(windStrength) * 3.0f)
        legSwingPhase += dt * 1.85f
        poseElapsed += dt
        poseTimer -= dt

        if (poseTimer <= 0f) {
            heroPose = when (rng.nextInt(10)) {
                0, 1, 2 -> SkeletonPose.WARM_HANDS
                3, 4 -> SkeletonPose.SIP_MUG
                5 -> SkeletonPose.DOZE_NOD
                else -> SkeletonPose.RELAX_LOG
            }
            poseTimer = when (heroPose) {
                SkeletonPose.WARM_HANDS -> randFloat(4.5f, 7.5f)
                SkeletonPose.SIP_MUG -> randFloat(3.8f, 5.2f)
                SkeletonPose.DOZE_NOD -> randFloat(4.2f, 6.0f)
                else -> randFloat(6.0f, 11.0f)
            }
            poseElapsed = 0f
            mugDripAccum = 0f
        }

        // Comical innocent mug-sip droplets dripping right through Marrow's ribs!
        if (heroPose == SkeletonPose.SIP_MUG && poseElapsed > 0.7f && poseElapsed < 3.2f) {
            mugDripAccum += dt * 2.1f
            if (mugDripAccum >= 1f) {
                mugDripAccum -= 1f
                spawnRibDrip()
            }
        }
        for (dr in ribDrips) {
            if (!dr.active) continue
            dr.age += dt
            dr.vy += 68f * dt
            dr.y += dr.vy * dt
            if (dr.y >= groundBaseY + 2f || dr.age > 1.8f) {
                dr.active = false
            }
        }

        // Natural blinking + sleepy doze eyes
        blinkCooldown -= dt
        if (blinkCooldown <= 0f) {
            blinkDuration = 0.16f
            blinkCooldown = randFloat(2.4f, 5.4f)
        }
        if (blinkDuration > 0f) {
            blinkDuration = (blinkDuration - dt).coerceAtLeast(0f)
            heroBlink = 1f
        } else if (heroPose == SkeletonPose.DOZE_NOD && poseElapsed in 0.6f..3.2f) {
            heroBlink = 0.85f
        } else {
            heroBlink = 0f
        }

        // Expressive eye tracking (looks at nearest firefly, owl, fire, or viewer!)
        var targetLookX = 0.48f
        var targetLookY = 0.08f
        var targetTilt = sin(simTime * 0.65f) * 3.2f

        when (heroPose) {
            SkeletonPose.WAVE_HELLO -> {
                targetLookX = 0.0f
                targetLookY = -0.05f
                targetTilt = -9f
            }
            SkeletonPose.SIP_MUG -> {
                targetLookX = 0.15f
                targetLookY = -0.18f
                targetTilt = -11f
            }
            SkeletonPose.WARM_HANDS -> {
                targetLookX = 0.65f
                targetLookY = 0.20f
                targetTilt = 7f
            }
            SkeletonPose.DOZE_NOD -> {
                targetTilt = if (poseElapsed < 3.2f) {
                    (poseElapsed / 3.2f).coerceIn(0f, 1f) * 18f
                } else {
                    -6f  // Sudden cute awake snap!
                }
                targetLookX = 0.25f
                targetLookY = 0.35f
            }
            SkeletonPose.RELAX_LOG -> {
                // Glance curiously at the closest nearby firefly!
                var nearestDist = 92f
                for (ff in fireflies) {
                    if (!ff.active) continue
                    val d = hypot(ff.x - heroX, ff.y - (heroY - 46f))
                    if (d < nearestDist) {
                        nearestDist = d
                        targetLookX = ((ff.x - heroX) / 60f).coerceIn(-0.85f, 0.85f)
                        targetLookY = ((ff.y - (heroY - 46f)) / 60f).coerceIn(-0.65f, 0.55f)
                        targetTilt = targetLookX * 6f
                    }
                }
            }
        }
        val smooth = (dt * 6.5f).coerceAtMost(1f)
        eyeLookX += (targetLookX - eyeLookX) * smooth
        eyeLookY += (targetLookY - eyeLookY) * smooth
        headTiltDeg += (targetTilt - headTiltDeg) * smooth
    }
}
