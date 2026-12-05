package com.denberg28.pixelbone

import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.cos
import kotlin.math.hypot
import kotlin.math.sin
import kotlin.random.Random

// ---------------------------------------------------------------------------
// Simulation — Living Campfire & Expressive Skeleton Adventurer (Pixel Bone)
// Strictly fixed-size static pools, zero per-frame allocations in update().
// ---------------------------------------------------------------------------
enum class SkeletonPose {
    RELAX,
    WARM_HANDS,
    DRINK_BEER,
    READ_BOOK,
    PLAY_HARP,
    WAVE_HELLO,
    DOZE_NOD,
    STARGAZE,
}

enum class SeatPosition {
    ON_LOG,
    BELOW_LOG,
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
    var pulseSpeed: Float = 1.9f
    var radius: Float = 2.4f
    var warmGold: Boolean = true
}

class EmberEntity {
    var active: Boolean = false
    var x: Float = 0f
    var y: Float = 0f
    var vx: Float = 0f
    var vy: Float = 0f
    var age: Float = 0f
    var maxAge: Float = 2.8f
    var size: Float = 1.9f
    var phase: Float = 0f
}

class SmokeWispEntity {
    var active: Boolean = false
    var x: Float = 0f
    var y: Float = 0f
    var vx: Float = 0f
    var vy: Float = 0f
    var age: Float = 0f
    var maxAge: Float = 4.2f
    var radius: Float = 6f
    var phase: Float = 0f
}

class StarEntity {
    var xFrac: Float = 0f
    var yFrac: Float = 0f
    var size: Float = 1.4f
    var phase: Float = 0f
    var speed: Float = 1.4f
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
    var isFoam: Boolean = false
}

class HarpSparkEntity {
    var active: Boolean = false
    var x: Float = 0f
    var y: Float = 0f
    var vx: Float = 0f
    var vy: Float = 0f
    var age: Float = 0f
    var maxAge: Float = 1.6f
    var phase: Float = 0f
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

class ForestEyesEntity {
    var active: Boolean = false
    var xFrac: Float = 0.14f
    var yOffset: Float = -14f
    var age: Float = 0f
    var maxAge: Float = 9f
    var blinkTimer: Float = 2.2f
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

class CampfireEngine(seed: Long = 0xB04E5C02L) {

    companion object {
        const val MAX_FIREFLIES = 18
        const val MAX_EMBERS = 28
        const val MAX_SMOKE = 10
        const val MAX_STARS = 40
        const val MAX_LEAVES = 10
        const val MAX_RIB_DRIPS = 10
        const val MAX_HARP_SPARKS = 8
        const val MAX_TOUCH_SPARKS = 6
    }

    private val rng = Random(seed)

    var worldW: Float = 320f
        private set
    var worldH: Float = 568f
        private set
    var groundBaseY: Float = 450f
        private set

    // Anchor scene layout coordinates (portrait & landscape responsive)
    var fireX: Float = 184f
        private set
    var fireY: Float = 442f
        private set
    var heroX: Float = 108f
        private set
    var heroY: Float = 434f
        private set
    var swordX: Float = 226f
        private set
    var swordY: Float = 446f
        private set

    var activeBiome: CampBiomeId = CampBiomeId.WHISPERING_PINES
        private set
    var activeStyle: SkeletonStyleId = SkeletonStyleId.WANDERER
        private set

    var simTime: Float = 0f
        private set
    var bannerTimer: Float = 3.2f
        private set
    var windStrength: Float = 0.22f
        private set
    private var windTarget: Float = 0.22f
    private var windTimer: Float = 6f

    // Calm, hypnotic bonfire intensity & slow breathing flicker
    var fireIntensity: Float = 1.0f
        private set
    var fireFlicker: Float = 1.0f
        private set
    private var emberSpawnAccum: Float = 0f
    private var smokeSpawnAccum: Float = 0f

    // Marrow Hero Skeleton state & smooth ON_LOG <-> BELOW_LOG transition
    var heroPose: SkeletonPose = SkeletonPose.WARM_HANDS
        private set
    var seatPosition: SeatPosition = SeatPosition.ON_LOG
        private set
    var seatBlend: Float = 0f   // 0f = perched ON log, 1f = lounging BELOW log leaning back!
        private set

    var poseTimer: Float = 8.0f
        private set
    var poseElapsed: Float = 0f
        private set
    var heroBlink: Float = 0f
        private set
    private var blinkCooldown: Float = 2.6f
    private var blinkDuration: Float = 0f
    var eyeLookX: Float = 0.45f
        private set
    var eyeLookY: Float = 0f
        private set
    var headTiltDeg: Float = 0f
        private set
    var legSwingPhase: Float = 0f
        private set
    var scarfPhase: Float = 0f
        private set

    // Pose-specific animation phases
    var bookPageProgress: Float = 0f   // 0..1 page turn animation
        private set
    private var bookTurnTimer: Float = 2.2f
    var harpStrumPhase: Float = 0f
        private set
    private var harpPluckTimer: Float = 0.45f
    private var harpNoteIndex: Int = 0
    private var beerDripAccum: Float = 0f
    private var tapCycleIndex: Int = 0

    // Optional event hooks for sound engine (zero allocations)
    var onHarpPluck: ((Int) -> Unit)? = null
    var onBeerSip: (() -> Unit)? = null

    // Bounded entity pools
    val fireflies = Array(MAX_FIREFLIES) { FireflyEntity() }
    val embers = Array(MAX_EMBERS) { EmberEntity() }
    val smokeWisps = Array(MAX_SMOKE) { SmokeWispEntity() }
    val stars = Array(MAX_STARS) { StarEntity() }
    val leaves = Array(MAX_LEAVES) { FallingLeafEntity() }
    val ribDrips = Array(MAX_RIB_DRIPS) { RibDripEntity() }
    val harpSparks = Array(MAX_HARP_SPARKS) { HarpSparkEntity() }
    val touchSparks = Array(MAX_TOUCH_SPARKS) { TouchSparkEntity() }
    val shootingStar = ShootingStarEntity()
    val owl = OwlGuestEntity()
    val forestEyes = ForestEyesEntity()
    val moth = EmberMothEntity()

    private var fireflyWaveTimer: Float = 2.4f
    private var fireflyStrayTimer: Float = 4.2f
    private var shootingStarTimer: Float = 11.0f
    private var owlTimer: Float = 14.0f
    private var forestEyesTimer: Float = 18.0f
    private var mothTimer: Float = 8.0f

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
            stars[i].yFrac = 0.04f + rng.nextFloat() * 0.45f
            stars[i].size = randFloat(0.9f, 2.2f)
            stars[i].phase = randFloat(0f, (2.0 * PI).toFloat())
            stars[i].speed = randFloat(0.8f, 2.4f)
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
        groundBaseY = if (isLandscape) h * 0.78f else h * 0.76f
        val campSpan = if (isLandscape) 86f else 56f
        heroX = w * 0.5f - campSpan * 0.60f
        fireX = w * 0.5f + campSpan * 0.54f
        swordX = fireX + (if (isLandscape) 52f else 42f)
        refreshGroundAnchors()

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

    private fun refreshGroundAnchors() {
        fireY = CampfireCatalog.groundSurfaceY(fireX, worldW, groundBaseY, activeBiome) - 3f
        heroY = CampfireCatalog.groundSurfaceY(heroX, worldW, groundBaseY, activeBiome) - 9f
        swordY = CampfireCatalog.groundSurfaceY(swordX, worldW, groundBaseY, activeBiome) + 2f
    }

    fun reset() {
        simTime = 0f
        fireIntensity = 1.0f
        seatPosition = SeatPosition.ON_LOG
        seatBlend = 0f
        heroPose = SkeletonPose.WARM_HANDS
        poseTimer = randFloat(6.5f, 9.5f)
        poseElapsed = 0f
        bannerTimer = 3.2f
        for (ff in fireflies) ff.active = false
        for (e in embers) e.active = false
        for (sw in smokeWisps) sw.active = false
        for (l in leaves) l.active = false
        for (d in ribDrips) d.active = false
        for (hs in harpSparks) hs.active = false
        for (ts in touchSparks) ts.active = false
        shootingStar.active = false
        owl.active = false
        forestEyes.active = false
        moth.active = false

        repeat(7) { spawnEmber(initial = true) }
        repeat(4) { spawnSmokeWisp(initial = true) }
        repeat(6) { spawnFirefly() }
        fireflyWaveTimer = randFloat(5.0f, 10.5f)
        fireflyStrayTimer = randFloat(3.0f, 6.5f)
        shootingStarTimer = randFloat(8.0f, 16.0f)
        owlTimer = randFloat(10.0f, 18.0f)
        forestEyesTimer = randFloat(12.0f, 22.0f)
        mothTimer = randFloat(6.0f, 12.0f)
    }

    fun clearBanner() {
        bannerTimer = 0f
    }

    fun selectBiome(biome: CampBiomeId, showBanner: Boolean = true) {
        activeBiome = biome
        refreshGroundAnchors()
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
        refreshGroundAnchors()
        bannerTimer = 3.0f
        stokeFire()
        triggerFireflies(5)
        // Also roll a cozy pose & seat so randomize feels alive!
        seatPosition = if (rng.nextBoolean()) SeatPosition.ON_LOG else SeatPosition.BELOW_LOG
        pickNextRandomActivity()
        return nextBiome to nextStyle
    }

    fun stokeFire() {
        fireIntensity = (fireIntensity + 0.48f).coerceAtMost(1.68f)
        repeat(7) { spawnEmber(burst = true) }
        spawnTouchSpark(fireX, fireY - 14f, warm = true)
        if (heroPose == SkeletonPose.RELAX || heroPose == SkeletonPose.DOZE_NOD) {
            triggerHeroPose(SkeletonPose.WARM_HANDS, 5.2f)
        }
    }

    fun triggerHeroPose(pose: SkeletonPose, duration: Float, seat: SeatPosition? = null) {
        heroPose = pose
        poseTimer = duration
        poseElapsed = 0f
        beerDripAccum = 0f
        bookTurnTimer = 1.8f
        bookPageProgress = 0f
        harpPluckTimer = 0.35f
        if (seat != null) {
            seatPosition = seat
        }
        if (pose == SkeletonPose.DRINK_BEER) {
            onBeerSip?.invoke()
        }
    }

    fun triggerFireflies(count: Int = 4, atX: Float? = null, atY: Float? = null) {
        repeat(count) {
            spawnFirefly(atX = atX, atY = atY)
        }
    }

    fun triggerShootingStar() {
        if (shootingStar.active) return
        shootingStar.active = true
        val fromLeft = rng.nextBoolean()
        shootingStar.x = if (fromLeft) randFloat(worldW * 0.12f, worldW * 0.45f) else randFloat(worldW * 0.55f, worldW * 0.88f)
        shootingStar.y = randFloat(worldH * 0.06f, worldH * 0.24f)
        shootingStar.vx = if (fromLeft) randFloat(145f, 210f) else randFloat(-210f, -145f)
        shootingStar.vy = randFloat(50f, 95f)
        shootingStar.age = 0f
        shootingStar.maxAge = randFloat(0.65f, 0.95f)
    }

    enum class TapResult { NONE, BONFIRE_STOKED, HERO_REACTED, SWORD_GLINT, FOREST_SPARK }

    /** Interactive tap dispatch: bonfire, Marrow, pierced sword, or sky/forest! */
    fun handleTapAt(xU: Float, yU: Float): TapResult {
        if (!xU.isFinite() || !yU.isFinite()) return TapResult.NONE
        val dFire = hypot(xU - fireX, yU - (fireY - 16f))
        if (dFire < 42f) {
            stokeFire()
            return TapResult.BONFIRE_STOKED
        }
        val dSword = hypot(xU - swordX, yU - (swordY - 24f))
        if (dSword < 28f) {
            spawnTouchSpark(swordX + 4f, swordY - 30f, warm = true)
            triggerFireflies(3, atX = swordX, atY = swordY - 26f)
            return TapResult.SWORD_GLINT
        }
        val effectiveHeroY = heroY + seatBlend * 12f
        val dHero = hypot(xU - (heroX + seatBlend * 8f), yU - (effectiveHeroY - 26f))
        if (dHero < 46f) {
            // Cycle cleanly through all showcase animations + sitting on/below the log!
            val showcase = arrayOf(
                SkeletonPose.DRINK_BEER to SeatPosition.ON_LOG,
                SkeletonPose.READ_BOOK to SeatPosition.BELOW_LOG,
                SkeletonPose.PLAY_HARP to SeatPosition.ON_LOG,
                SkeletonPose.WARM_HANDS to SeatPosition.BELOW_LOG,
                SkeletonPose.WAVE_HELLO to SeatPosition.ON_LOG,
                SkeletonPose.STARGAZE to SeatPosition.BELOW_LOG,
            )
            val (nextPose, nextSeat) = showcase[tapCycleIndex % showcase.size]
            tapCycleIndex++
            triggerHeroPose(nextPose, if (nextPose == SkeletonPose.WAVE_HELLO) 3.4f else 9.0f, seat = nextSeat)
            spawnTouchSpark(heroX + seatBlend * 8f, effectiveHeroY - 46f, warm = true)
            return TapResult.HERO_REACTED
        }
        spawnTouchSpark(xU, yU, warm = false)
        triggerFireflies(3, atX = xU, atY = yU)
        if (yU < worldH * 0.44f) {
            triggerShootingStar()
        }
        return TapResult.FOREST_SPARK
    }

    fun activeFireflyCount(): Int = fireflies.count { it.active }
    fun activeEmberCount(): Int = embers.count { it.active }
    fun activeSmokeCount(): Int = smokeWisps.count { it.active }

    private fun pickNextRandomActivity() {
        // 42% chance to shift comfortably between ON_LOG and lounging BELOW_LOG!
        if (rng.nextFloat() < 0.42f) {
            seatPosition = if (seatPosition == SeatPosition.ON_LOG) SeatPosition.BELOW_LOG else SeatPosition.ON_LOG
        }
        val pool = arrayOf(
            SkeletonPose.DRINK_BEER,
            SkeletonPose.READ_BOOK,
            SkeletonPose.PLAY_HARP,
            SkeletonPose.WARM_HANDS,
            SkeletonPose.STARGAZE,
            SkeletonPose.DOZE_NOD,
            SkeletonPose.RELAX,
        )
        var picked = pool[rng.nextInt(pool.size)]
        if (picked == heroPose) {
            picked = pool[(rng.nextInt(pool.size) + 1) % pool.size]
        }
        val dur = when (picked) {
            SkeletonPose.PLAY_HARP -> randFloat(8.5f, 13.0f)
            SkeletonPose.READ_BOOK -> randFloat(8.5f, 13.5f)
            SkeletonPose.DRINK_BEER -> randFloat(6.0f, 8.5f)
            SkeletonPose.WARM_HANDS -> randFloat(6.5f, 10.0f)
            SkeletonPose.STARGAZE -> randFloat(6.5f, 9.5f)
            SkeletonPose.DOZE_NOD -> randFloat(5.5f, 8.0f)
            else -> randFloat(6.0f, 9.5f)
        }
        triggerHeroPose(picked, dur)
    }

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
        slot.x = fireX + randFloat(-13f, 13f)
        slot.y = fireY - randFloat(4f, if (initial) 68f else 18f)
        slot.vx = randFloat(-10f, 10f) + windStrength * 10f
        slot.vy = -randFloat(if (burst) 28f else 14f, if (burst) 54f else 32f)
        slot.age = if (initial) randFloat(0f, 1.4f) else 0f
        slot.maxAge = randFloat(2.0f, 3.8f)
        slot.size = randFloat(1.2f, 2.5f)
        slot.phase = randFloat(0f, (2.0 * PI).toFloat())
    }

    private fun spawnSmokeWisp(initial: Boolean = false) {
        val slot = smokeWisps.firstOrNull { !it.active } ?: return
        slot.active = true
        slot.x = fireX + randFloat(-6f, 6f)
        slot.y = fireY - (if (initial) randFloat(28f, 95f) else randFloat(24f, 36f))
        slot.vx = windStrength * 9f + randFloat(-3f, 3f)
        slot.vy = -randFloat(11f, 17f)
        slot.age = if (initial) randFloat(0f, 2.2f) else 0f
        slot.maxAge = randFloat(3.4f, 5.2f)
        slot.radius = randFloat(5.5f, 9.5f)
        slot.phase = randFloat(0f, (2.0 * PI).toFloat())
    }

    private fun spawnFirefly(atX: Float? = null, atY: Float? = null) {
        val slot = fireflies.firstOrNull { !it.active } ?: return
        slot.active = true
        slot.x = atX ?: randFloat(20f, worldW - 20f)
        slot.y = atY ?: randFloat(worldH * 0.22f, groundBaseY - 18f)
        slot.vx = randFloat(-8f, 8f)
        slot.vy = randFloat(-5f, 4.5f)
        slot.age = 0f
        slot.maxAge = randFloat(7.0f, 14.0f)
        slot.pulsePhase = randFloat(0f, (2.0 * PI).toFloat())
        slot.pulseSpeed = randFloat(1.3f, 2.6f)
        slot.radius = randFloat(1.8f, 3.0f)
        slot.warmGold = rng.nextFloat() < 0.72f
    }

    private fun spawnRibDrip(isFoam: Boolean) {
        val slot = ribDrips.firstOrNull { !it.active } ?: return
        val seatShiftX = seatBlend * 11f
        val seatShiftY = seatBlend * 14f
        slot.active = true
        slot.x = heroX + seatShiftX + randFloat(1f, 8f)
        slot.y = heroY + seatShiftY - 26f
        slot.vy = randFloat(14f, 24f)
        slot.age = 0f
        slot.isFoam = isFoam
    }

    private fun spawnHarpSpark() {
        val slot = harpSparks.firstOrNull { !it.active } ?: return
        val seatShiftX = seatBlend * 11f
        val seatShiftY = seatBlend * 14f
        slot.active = true
        slot.x = heroX + seatShiftX + randFloat(14f, 24f)
        slot.y = heroY + seatShiftY - randFloat(22f, 34f)
        slot.vx = randFloat(2f, 9f) + windStrength * 6f
        slot.vy = -randFloat(14f, 22f)
        slot.age = 0f
        slot.maxAge = randFloat(1.3f, 2.0f)
        slot.phase = randFloat(0f, (2.0 * PI).toFloat())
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
            windTarget = randFloat(-0.38f, 0.68f)
            windTimer = randFloat(6.0f, 12.0f)
        }
        windStrength += (windTarget - windStrength) * (dt * 0.45f).coerceAtMost(1f)

        // Calm, hypnotic bonfire breathing (slower & gentler than jittery flame!)
        fireIntensity += (1.0f - fireIntensity) * (dt * 0.50f).coerceAtMost(1f)
        fireFlicker = 0.92f +
            0.045f * sin(simTime * 4.4f) +
            0.030f * sin(simTime * 7.8f + 1.1f) +
            0.018f * cos(simTime * 11.2f)

        // Rising warm embers
        emberSpawnAccum += dt * (3.2f * fireIntensity)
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
            val swirl = sin(simTime * 2.5f + e.phase) * 11f
            e.x += (e.vx + swirl + windStrength * 14f) * dt
            e.y += e.vy * dt
            e.vy *= (1f - 0.12f * dt).coerceAtLeast(0.82f)
        }

        // Calm curling translucent campfire smoke wisps
        smokeSpawnAccum += dt * 1.35f
        while (smokeSpawnAccum >= 1f) {
            smokeSpawnAccum -= 1f
            spawnSmokeWisp()
        }
        for (sw in smokeWisps) {
            if (!sw.active) continue
            sw.age += dt
            if (sw.age >= sw.maxAge) {
                sw.active = false
                continue
            }
            sw.x += (sw.vx + sin(simTime * 1.4f + sw.phase) * 6.5f + windStrength * 8f) * dt
            sw.y += sw.vy * dt
        }

        // Random firefly waves & quiet stray sparks
        fireflyWaveTimer -= dt
        if (fireflyWaveTimer <= 0f) {
            repeat(rng.nextInt(2, 5)) { spawnFirefly() }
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
            val wanderX = sin(simTime * 0.80f + ff.pulsePhase) * 9.0f + windStrength * 4.5f
            val wanderY = cos(simTime * 1.00f + ff.pulsePhase * 0.7f) * 6.0f
            ff.x += (ff.vx + wanderX) * dt
            ff.y += (ff.vy + wanderY) * dt
            if (ff.x < 10f) { ff.x = 10f; ff.vx = abs(ff.vx) }
            if (ff.x > worldW - 10f) { ff.x = worldW - 10f; ff.vx = -abs(ff.vx) }
            if (ff.y < worldH * 0.16f) { ff.y = worldH * 0.16f; ff.vy = abs(ff.vy) }
            if (ff.y > groundBaseY - 12f) { ff.y = groundBaseY - 12f; ff.vy = -abs(ff.vy) }
        }

        // Drifting autumn / shrine leaves
        val bDef = CampfireCatalog.biome(activeBiome)
        if (bDef.hasFallingLeaves && rng.nextFloat() < dt * 0.85f) {
            val slot = leaves.firstOrNull { !it.active }
            if (slot != null) {
                slot.active = true
                slot.x = randFloat(12f, worldW - 12f)
                slot.y = randFloat(worldH * 0.08f, worldH * 0.25f)
                slot.vx = windStrength * 16f + randFloat(-7f, 9f)
                slot.vy = randFloat(13f, 22f)
                slot.phase = randFloat(0f, 6.28f)
                slot.size = randFloat(2.6f, 4.2f)
            }
        }
        for (lf in leaves) {
            if (!lf.active) continue
            lf.phase += dt * 2.2f
            lf.x += (lf.vx + sin(lf.phase) * 14f + windStrength * 9f) * dt
            lf.y += lf.vy * dt
            if (lf.y > groundBaseY + 6f || lf.x < -16f || lf.x > worldW + 16f) {
                lf.active = false
            }
        }

        updateHero(dt)
        updateWoodlandGuests(dt)

        for (ts in touchSparks) {
            if (!ts.active) continue
            ts.age += dt
            if (ts.age >= ts.maxAge) ts.active = false
        }
    }

    private fun updateHero(dt: Float) {
        scarfPhase += dt * (2.4f + abs(windStrength) * 2.6f)
        legSwingPhase += dt * 1.65f
        poseElapsed += dt
        poseTimer -= dt

        // Smooth transition between sitting ON the log (0f) and lounging BELOW the log (1f)
        val targetSeat = if (seatPosition == SeatPosition.BELOW_LOG) 1f else 0f
        seatBlend += (targetSeat - seatBlend) * (dt * 2.4f).coerceAtMost(1f)

        if (poseTimer <= 0f) {
            pickNextRandomActivity()
        }

        // Pose-specific living animations!
        if (heroPose == SkeletonPose.DRINK_BEER && poseElapsed > 0.8f && poseElapsed < 5.0f) {
            // Rhythmic chug cycles: tilts tankard & amber beer + foam hilariously drip through his ribs!
            val sipCycle = (poseElapsed % 2.4f)
            if (sipCycle in 0.4f..1.45f) {
                beerDripAccum += dt * 3.1f
                while (beerDripAccum >= 1f) {
                    beerDripAccum -= 1f
                    spawnRibDrip(isFoam = rng.nextFloat() < 0.30f)
                }
            }
        }
        for (dr in ribDrips) {
            if (!dr.active) continue
            dr.age += dt
            dr.vy += 64f * dt
            dr.y += dr.vy * dt
            if (dr.y >= groundBaseY + 4f || dr.age > 1.8f) {
                dr.active = false
            }
        }

        if (heroPose == SkeletonPose.READ_BOOK) {
            bookTurnTimer -= dt
            if (bookTurnTimer <= 0f) {
                bookPageProgress = 0.01f
                bookTurnTimer = randFloat(2.8f, 4.5f)
            }
            if (bookPageProgress > 0f) {
                bookPageProgress += dt * 1.45f
                if (bookPageProgress >= 1f) bookPageProgress = 0f
            }
        } else {
            bookPageProgress = 0f
        }

        if (heroPose == SkeletonPose.PLAY_HARP) {
            harpStrumPhase += dt * 4.2f
            harpPluckTimer -= dt
            if (harpPluckTimer <= 0f) {
                spawnHarpSpark()
                onHarpPluck?.invoke(harpNoteIndex)
                harpNoteIndex = (harpNoteIndex + 1) % 8
                harpPluckTimer = randFloat(0.68f, 1.15f)
            }
        }
        for (hs in harpSparks) {
            if (!hs.active) continue
            hs.age += dt
            if (hs.age >= hs.maxAge) {
                hs.active = false
                continue
            }
            hs.x += (hs.vx + sin(simTime * 3.2f + hs.phase) * 5.5f) * dt
            hs.y += hs.vy * dt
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
        } else if (heroPose == SkeletonPose.DOZE_NOD && poseElapsed in 0.7f..4.0f) {
            heroBlink = 0.88f
        } else {
            heroBlink = 0f
        }

        // Expressive eye tracking & skull tilt per activity
        var targetLookX = 0.48f
        var targetLookY = 0.06f
        var targetTilt = sin(simTime * 0.6f) * 2.8f

        when (heroPose) {
            SkeletonPose.WAVE_HELLO -> {
                targetLookX = 0.0f
                targetLookY = -0.04f
                targetTilt = -9f
            }
            SkeletonPose.DRINK_BEER -> {
                val sipCycle = poseElapsed % 2.4f
                val drinking = sipCycle in 0.35f..1.45f
                targetLookX = 0.25f
                targetLookY = if (drinking) -0.25f else 0.10f
                targetTilt = if (drinking) -15f else -2f
            }
            SkeletonPose.READ_BOOK -> {
                targetLookX = 0.38f + sin(simTime * 1.4f) * 0.22f
                targetLookY = 0.42f
                targetTilt = 14f
            }
            SkeletonPose.PLAY_HARP -> {
                targetLookX = 0.40f
                targetLookY = 0.12f
                targetTilt = sin(simTime * 1.7f) * 6.5f - 2f
            }
            SkeletonPose.WARM_HANDS -> {
                targetLookX = 0.64f
                targetLookY = 0.18f
                targetTilt = 6f
            }
            SkeletonPose.STARGAZE -> {
                targetLookX = 0.30f
                targetLookY = -0.58f
                targetTilt = -18f
            }
            SkeletonPose.DOZE_NOD -> {
                targetTilt = if (poseElapsed < 4.0f) {
                    (poseElapsed / 4.0f).coerceIn(0f, 1f) * 20f
                } else {
                    -7f
                }
                targetLookX = 0.25f
                targetLookY = 0.38f
            }
            SkeletonPose.RELAX -> {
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
        val smooth = (dt * 6.0f).coerceAtMost(1f)
        eyeLookX += (targetLookX - eyeLookX) * smooth
        eyeLookY += (targetLookY - eyeLookY) * smooth
        headTiltDeg += (targetTilt - headTiltDeg) * smooth
    }

    private fun updateWoodlandGuests(dt: Float) {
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
            if (shootingStar.age >= shootingStar.maxAge) shootingStar.active = false
        }

        // Night Owl guest
        owlTimer -= dt
        if (!owl.active && owlTimer <= 0f) {
            owl.active = true
            val fromLeft = rng.nextBoolean()
            owl.facing = if (fromLeft) 1 else -1
            owl.x = if (fromLeft) -24f else worldW + 24f
            owl.y = worldH * 0.22f
            owl.targetX = if (fromLeft) worldW * 0.16f else worldW * 0.84f
            owl.targetY = worldH * 0.36f
            owl.state = 0
            owl.timer = 0f
            owl.blinkTimer = 1.6f
        }
        if (owl.active) {
            owl.timer += dt
            owl.wingPhase += dt * (if (owl.state == 1) 1.5f else 9.5f)
            when (owl.state) {
                0 -> {
                    owl.x += (owl.targetX - owl.x) * (dt * 1.8f).coerceAtMost(1f)
                    owl.y += (owl.targetY - owl.y) * (dt * 1.8f).coerceAtMost(1f)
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
                    owl.x += owl.facing * 54f * dt
                    owl.y -= 16f * dt
                    if (owl.x < -36f || owl.x > worldW + 36f) {
                        owl.active = false
                        owlTimer = randFloat(24.0f, 44.0f)
                    }
                }
            }
        }

        // Shy glowing forest eyes peeking from the dark pines
        forestEyesTimer -= dt
        if (!forestEyes.active && forestEyesTimer <= 0f) {
            forestEyes.active = true
            forestEyes.xFrac = if (rng.nextBoolean()) randFloat(0.06f, 0.14f) else randFloat(0.86f, 0.94f)
            forestEyes.yOffset = -randFloat(10f, 20f)
            forestEyes.age = 0f
            forestEyes.maxAge = randFloat(7.5f, 12.0f)
            forestEyes.blinkTimer = randFloat(1.8f, 3.4f)
        }
        if (forestEyes.active) {
            forestEyes.age += dt
            forestEyes.blinkTimer -= dt
            if (forestEyes.blinkTimer <= -0.18f) forestEyes.blinkTimer = randFloat(2.0f, 3.8f)
            if (forestEyes.age >= forestEyes.maxAge) {
                forestEyes.active = false
                forestEyesTimer = randFloat(20.0f, 36.0f)
            }
        }

        // Orbiting Glowing Ember Moth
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
            moth.angle += dt * 1.25f
            moth.wingPhase += dt * 22f
            if (moth.age >= moth.maxAge) {
                moth.active = false
                mothTimer = randFloat(14.0f, 26.0f)
            }
        }
    }
}
