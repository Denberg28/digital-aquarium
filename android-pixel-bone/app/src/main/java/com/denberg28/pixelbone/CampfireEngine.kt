package com.denberg28.pixelbone

import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.cos
import kotlin.math.exp
import kotlin.math.hypot
import kotlin.math.sin
import kotlin.random.Random

// ---------------------------------------------------------------------------
// Simulation — Living Resting Adventurer Skeleton & Natural Kinematics
// Continuous joint interpolation (zero pose snapping!), 3-phase prop equip/stow,
// natural log-hop <-> ground-lounge transitions, firewood tossing & gazing.
// ---------------------------------------------------------------------------
enum class SkeletonPose {
    GAZE_FIRE,
    GAZE_MOON,
    GAZE_SURROUNDINGS,
    STARGAZE_BACK,
    WARM_HANDS,
    DRINK_BEER,
    READ_BOOK,
    PLAY_HARP,
    ADD_WOOD,
    WAVE_HELLO,
    DOZE_NOD,
}

enum class SeatPosition {
    ON_LOG,
    BELOW_LOG,
}

enum class ActivityStage {
    STOWING,      // Smoothly sets current prop down beside pack before switching
    RESTING,      // Brief natural breath between activities (hands relax)
    EQUIPPING,    // Reaches gently toward pack / firewood stack to pick up next prop
    PERFORMING,   // Smoothly performing current living activity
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

class TossedLogEntity {
    var active: Boolean = false
    var startX: Float = 0f
    var startY: Float = 0f
    var x: Float = 0f
    var y: Float = 0f
    var rotDeg: Float = 0f
    var age: Float = 0f
    var dur: Float = 0.68f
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
    var vx: Float = 0f
    var vy: Float = 0f
    var cruiseSpeed: Float = 44f
    var targetX: Float = 0f
    var targetY: Float = 0f
    var state: Int = 0        // 0 = CRUISING sky, 1 = APPROACHING pine perch, 2 = PERCHED briefly, 3 = DEPARTING
    var timer: Float = 0f
    var stateDuration: Float = 12f
    var wingPhase: Float = 0f
    var isGliding: Boolean = false
    var glideBlend: Float = 0f
    var glideTimer: Float = 1.8f
    var bankDeg: Float = 0f
    var facingBlend: Float = 1f
    var wanderPhase: Float = 0f
    var waypointsRemaining: Int = 4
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

enum class WolfState {
    AWAY,           // Out wandering the deep forest (not in view)
    APPROACHING,    // Trotting smoothly into the firelit clearing
    STRETCHING,     // Deep cat-like play-bow stretch near the bonfire
    CURLING_DOWN,   // Smoothly tucking down into a cozy hearth ball
    CURLED_SLEEP,   // Snug curled sleeping nap with slow breathing & ear twitches
    WAKING_STRETCH, // Uncurling & rising into a luxurious big wake-up stretch
    SITTING_WATCH,  // Sitting proudly by the fire / beside Marrow gazing warmly
    DEPARTING,      // Rising, glancing back once, and trotting quietly into the woods
}

class WolfGuestEntity {
    var active: Boolean = false
    var state: WolfState = WolfState.AWAY
    var fromLeft: Boolean = false
    var x: Float = 360f
    var y: Float = 460f
    var targetX: Float = 240f
    var facing: Int = -1          // -1 = facing left (toward fire/Marrow), +1 = facing right
    var facingBlend: Float = -1f
    var walkPhase: Float = 0f
    var walkSpeed: Float = 0f
    var stateTimer: Float = 0f
    var stateDuration: Float = 10f
    var stretchBlend: Float = 0f  // 0..1 deep cat-like front-paw bow stretch
    var curlBlend: Float = 0f     // 0..1 snug coiled sleeping ball
    var sitBlend: Float = 0f      // 0..1 upright companion sit
    var breathPhase: Float = 0f
    var tailWagPhase: Float = 0f
    var earTwitch: Float = 0f
    var earTwitchTimer: Float = 4.0f
    var blinkTimer: Float = 2.8f
    var peekTimer: Float = 0f     // Brief warm amber eye peek while curled asleep
    var peekCooldown: Float = 11.0f
    var happyTimer: Float = 0f    // Joyful ear perk + tail wag when petted or greeting Marrow
    var visitWillCurl: Boolean = true
    var visitWillSitAfter: Boolean = true
}

class TouchSparkEntity {
    var active: Boolean = false
    var x: Float = 0f
    var y: Float = 0f
    var age: Float = 0f
    var maxAge: Float = 0.9f
    var warm: Boolean = true
}

class CampfireEngine(seed: Long = 0xB04E5C03L) {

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

    // Campfire clearing anchors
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

    // Calm hypnotic bonfire intensity & breathing flicker
    var fireIntensity: Float = 1.0f
        private set
    var fireFlicker: Float = 1.0f
        private set
    private var emberSpawnAccum: Float = 0f
    private var smokeSpawnAccum: Float = 0f

    // -----------------------------------------------------------------------
    // Natural 3-Phase Activity & Smooth Seat Kinematics (ZERO SNAPPING!)
    // -----------------------------------------------------------------------
    var heroPose: SkeletonPose = SkeletonPose.GAZE_FIRE
        private set
    var pendingPose: SkeletonPose? = null
        private set
    var activityStage: ActivityStage = ActivityStage.PERFORMING
        private set
    private var stageTimer: Float = 0f
    var stageProgress: Float = 0f
        private set
    var propBlend: Float = 0f   // 0f = stowed in pack, 1f = cleanly held & active!
        private set
    var backViewBlend: Float = 0f // 0f = 3/4 fire-facing profile, 1f = peaceful back-view stargazing!
        private set
    private var backViewRaw: Float = 0f

    var seatPosition: SeatPosition = SeatPosition.ON_LOG
        private set
    var seatBlend: Float = 0f     // 0f = perched ON log, 1f = lounging BELOW log
        private set
    var seatTransitioning: Boolean = false
        private set
    private var seatTransProgress: Float = 1f
    private var seatFromBlend: Float = 0f
    private var seatToBlend: Float = 0f
    var seatHopArc: Float = 0f    // Smooth grounded lift clearing the log edge naturally
        private set
    private var seatDwellCycles: Int = 4

    var poseTimer: Float = 16.0f
        private set
    var poseElapsed: Float = 0f
        private set

    // Continuously interpolated 2D skeletal joint coordinates (relative to heroX/heroY, proportional 3/4 profile)
    var hipOffX: Float = 1.5f
        private set
    var hipOffY: Float = -4.5f
        private set
    var torsoLean: Float = 0.8f
        private set
    var lElbowX: Float = 9.0f
        private set
    var lElbowY: Float = -15.5f
        private set
    var lHandX: Float = 13.0f
        private set
    var lHandY: Float = -6.5f
        private set
    var rElbowX: Float = -1.5f
        private set
    var rElbowY: Float = -15.0f
        private set
    var rHandX: Float = 7.5f
        private set
    var rHandY: Float = -2.5f
        private set

    var heroBlink: Float = 0f
        private set
    var eyeExpression: Float = 0f // -1f = sleepy cozy lid, 0f = serene attentive, +1f = warm happy crescent!
        private set
    private var blinkCooldown: Float = 2.6f
    private var blinkDuration: Float = 0f
    private var blinkTotalDur: Float = 0.24f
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

    // Activity sub-states
    var bookPageProgress: Float = 0f
        private set
    private var bookTurnTimer: Float = 2.4f
    var harpStrumPhase: Float = 0f
        private set
    private var harpPluckTimer: Float = 0.55f
    private var harpNoteIndex: Int = 0
    private var beerDripAccum: Float = 0f
    var beerLiftBlend: Float = 0f
        private set
    var holdingFirewood: Boolean = false
        private set
    private var woodTossedInPose: Boolean = false
    private var tapCycleIndex: Int = 0

    // Optional sound hooks
    var onHarpPluck: ((Int) -> Unit)? = null
    var onBeerSip: (() -> Unit)? = null
    var onWoodAdded: (() -> Unit)? = null

    // Bounded entity pools
    val fireflies = Array(MAX_FIREFLIES) { FireflyEntity() }
    val embers = Array(MAX_EMBERS) { EmberEntity() }
    val smokeWisps = Array(MAX_SMOKE) { SmokeWispEntity() }
    val stars = Array(MAX_STARS) { StarEntity() }
    val leaves = Array(MAX_LEAVES) { FallingLeafEntity() }
    val ribDrips = Array(MAX_RIB_DRIPS) { RibDripEntity() }
    val harpSparks = Array(MAX_HARP_SPARKS) { HarpSparkEntity() }
    val touchSparks = Array(MAX_TOUCH_SPARKS) { TouchSparkEntity() }
    val tossedLog = TossedLogEntity()
    val shootingStar = ShootingStarEntity()
    val owl = OwlGuestEntity()
    val forestEyes = ForestEyesEntity()
    val moth = EmberMothEntity()
    val wolf = WolfGuestEntity()

    private var fireflyWaveTimer: Float = 2.4f
    private var fireflyStrayTimer: Float = 4.2f
    private var shootingStarTimer: Float = 11.0f
    private var owlTimer: Float = 14.0f
    private var forestEyesTimer: Float = 16.0f
    private var mothTimer: Float = 8.0f
    private var wolfAwayTimer: Float = 9.5f

    init {
        initStars()
        setWorldSize(320f, 568f)
        reset()
    }

    private fun randFloat(minV: Float, maxV: Float): Float =
        minV + rng.nextFloat() * (maxV - minV)

    private fun expSmooth(dt: Float, rate: Float): Float =
        (1.0 - exp((-dt * rate).toDouble())).toFloat().coerceIn(0f, 1f)

    private fun poseHasProp(p: SkeletonPose): Boolean =
        p == SkeletonPose.DRINK_BEER || p == SkeletonPose.READ_BOOK || p == SkeletonPose.PLAY_HARP || p == SkeletonPose.ADD_WOOD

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
        val campSpan = if (isLandscape) 88f else 56f
        heroX = w * 0.5f - campSpan * 0.62f
        fireX = w * 0.5f + campSpan * 0.52f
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
            if (wolf.active) {
                wolf.x = (wolf.x * sx).coerceIn(-44f, w + 44f)
                wolf.targetX = wolfSpotX(wolf.fromLeft)
                wolf.y = wolfGroundY(wolf.x)
            }
        }
    }

    private fun wolfSpotX(fromLeft: Boolean): Float = if (fromLeft) {
        (heroX - 42f).coerceIn(32f, (heroX - 28f).coerceAtLeast(32f))
    } else {
        (fireX + 52f).coerceIn(fireX + 34f, (worldW - 34f).coerceAtLeast(fireX + 34f))
    }

    private fun wolfGroundY(xU: Float): Float =
        CampfireCatalog.groundSurfaceY(xU.coerceIn(0f, worldW), worldW, groundBaseY, activeBiome) + 12f

    private fun refreshGroundAnchors() {
        fireY = CampfireCatalog.groundSurfaceY(fireX, worldW, groundBaseY, activeBiome) - 3f
        heroY = CampfireCatalog.groundSurfaceY(heroX, worldW, groundBaseY, activeBiome) - 9f
        swordY = CampfireCatalog.groundSurfaceY(swordX, worldW, groundBaseY, activeBiome) + 2f
        if (wolf.active) {
            wolf.y = wolfGroundY(wolf.x)
        }
    }

    fun reset() {
        simTime = 0f
        fireIntensity = 1.0f
        seatPosition = SeatPosition.ON_LOG
        seatBlend = 0f
        seatTransitioning = false
        seatTransProgress = 1f
        seatHopArc = 0f
        seatDwellCycles = rng.nextInt(3, 6)
        heroPose = SkeletonPose.GAZE_FIRE
        pendingPose = null
        activityStage = ActivityStage.PERFORMING
        stageProgress = 0f
        propBlend = 0f
        backViewBlend = 0f
        backViewRaw = 0f
        eyeExpression = 0f
        poseTimer = randFloat(15.0f, 22.0f)
        poseElapsed = 0f
        bannerTimer = 3.2f
        holdingFirewood = false
        woodTossedInPose = false
        tossedLog.active = false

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
        wolf.active = false
        wolf.state = WolfState.AWAY
        wolf.stretchBlend = 0f
        wolf.curlBlend = 0f
        wolf.sitBlend = 0f
        wolf.happyTimer = 0f

        repeat(7) { spawnEmber(initial = true) }
        repeat(4) { spawnSmokeWisp(initial = true) }
        repeat(6) { spawnFirefly() }
        fireflyWaveTimer = randFloat(5.0f, 10.5f)
        fireflyStrayTimer = randFloat(3.0f, 6.5f)
        shootingStarTimer = randFloat(8.0f, 16.0f)
        owlTimer = randFloat(4.5f, 9.0f)
        forestEyesTimer = randFloat(12.0f, 22.0f)
        mothTimer = randFloat(6.0f, 12.0f)
        wolfAwayTimer = randFloat(7.0f, 12.5f)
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
        requestActivity(SkeletonPose.WAVE_HELLO, 4.2f)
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
        pickNextRandomActivity()
        return nextBiome to nextStyle
    }

    fun stokeFire() {
        fireIntensity = (fireIntensity + 0.50f).coerceAtMost(1.72f)
        repeat(8) { spawnEmber(burst = true) }
        spawnTouchSpark(fireX, fireY - 14f, warm = true)
    }

    /** Smoothly queues a new activity: gracefully returns any active prop to pack first -> brief breath -> fetches next prop! */
    fun requestActivity(next: SkeletonPose, duration: Float? = null, targetSeat: SeatPosition? = null) {
        // Back-view stargazing always rests gracefully perched on the log!
        val effSeat = if (next == SkeletonPose.STARGAZE_BACK) SeatPosition.ON_LOG else targetSeat
        if (effSeat != null && effSeat != seatPosition) {
            beginSeatTransition(effSeat)
        }
        val dur = duration ?: defaultDurationFor(next)
        if (poseHasProp(heroPose) && propBlend > 0.08f && next != heroPose) {
            pendingPose = next
            poseTimer = dur
            activityStage = ActivityStage.STOWING
            stageTimer = 0f
            stageProgress = 0f
        } else {
            enterNewPose(next, dur)
        }
    }

    private fun enterNewPose(next: SkeletonPose, dur: Float) {
        heroPose = next
        pendingPose = null
        poseTimer = dur
        poseElapsed = 0f
        beerDripAccum = 0f
        beerLiftBlend = 0f
        bookTurnTimer = 3.2f
        bookPageProgress = 0f
        harpPluckTimer = 0.75f
        holdingFirewood = false
        woodTossedInPose = false
        if (poseHasProp(next)) {
            activityStage = ActivityStage.EQUIPPING
            stageTimer = 0f
            stageProgress = 0f
            propBlend = 0f
        } else {
            activityStage = ActivityStage.PERFORMING
            stageTimer = 0f
            stageProgress = 0f
            propBlend = 0f
        }
    }

    /** Unhurried, deeply peaceful resting durations — Marrow takes his time at peace by the hearth! */
    private fun defaultDurationFor(p: SkeletonPose): Float = when (p) {
        SkeletonPose.STARGAZE_BACK -> randFloat(20.0f, 30.0f)
        SkeletonPose.PLAY_HARP -> randFloat(22.0f, 32.0f)
        SkeletonPose.READ_BOOK -> randFloat(24.0f, 36.0f)
        SkeletonPose.DRINK_BEER -> randFloat(15.0f, 21.0f)
        SkeletonPose.ADD_WOOD -> 5.4f
        SkeletonPose.WARM_HANDS -> randFloat(16.0f, 24.0f)
        SkeletonPose.GAZE_MOON -> randFloat(15.0f, 22.0f)
        SkeletonPose.GAZE_SURROUNDINGS -> randFloat(16.0f, 24.0f)
        SkeletonPose.GAZE_FIRE -> randFloat(18.0f, 28.0f)
        SkeletonPose.DOZE_NOD -> randFloat(16.0f, 24.0f)
        SkeletonPose.WAVE_HELLO -> 4.2f
    }

    fun beginSeatTransition(target: SeatPosition) {
        if (target == seatPosition && !seatTransitioning) return
        seatPosition = target
        seatFromBlend = seatBlend
        seatToBlend = if (target == SeatPosition.BELOW_LOG) 1f else 0f
        seatTransProgress = 0f
        seatTransitioning = true
        seatDwellCycles = rng.nextInt(3, 6)
    }

    fun triggerFireflies(count: Int = 4, atX: Float? = null, atY: Float? = null) {
        repeat(count) { spawnFirefly(atX = atX, atY = atY) }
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

    enum class TapResult { NONE, BONFIRE_STOKED, HERO_REACTED, SWORD_GLINT, WOLF_PETTED, FOREST_SPARK }

    /** Interactive tap dispatch: bonfire, visiting wolf, pierced sword, Marrow, or sky! */
    fun handleTapAt(xU: Float, yU: Float): TapResult {
        if (!xU.isFinite() || !yU.isFinite()) return TapResult.NONE
        val dFire = hypot(xU - fireX, yU - (fireY - 16f))
        if (dFire < 42f) {
            stokeFire()
            if (heroPose == SkeletonPose.DOZE_NOD || heroPose == SkeletonPose.GAZE_MOON || heroPose == SkeletonPose.STARGAZE_BACK) {
                requestActivity(SkeletonPose.WARM_HANDS, 16.0f)
            }
            return TapResult.BONFIRE_STOKED
        }
        if (wolf.active && wolf.state != WolfState.AWAY && wolf.state != WolfState.DEPARTING) {
            val dWolf = hypot(xU - wolf.x, yU - (wolf.y - 9f))
            if (dWolf < 26f) {
                wolf.happyTimer = 3.6f
                wolf.earTwitch = 1f
                if (wolf.state == WolfState.CURLED_SLEEP) {
                    wolf.peekTimer = 2.6f
                } else if (wolf.state == WolfState.SITTING_WATCH) {
                    wolf.state = WolfState.STRETCHING
                    wolf.stateTimer = 0f
                    wolf.stateDuration = randFloat(3.8f, 4.6f)
                    wolf.visitWillCurl = true
                }
                spawnTouchSpark(wolf.x, wolf.y - 16f, warm = true)
                triggerFireflies(2, atX = wolf.x, atY = wolf.y - 14f)
                return TapResult.WOLF_PETTED
            }
        }
        val dSword = hypot(xU - swordX, yU - (swordY - 24f))
        if (dSword < 28f) {
            spawnTouchSpark(swordX + 4f, swordY - 30f, warm = true)
            triggerFireflies(3, atX = swordX, atY = swordY - 26f)
            return TapResult.SWORD_GLINT
        }
        val effHeroX = heroX + hipOffX
        val effHeroY = heroY + hipOffY
        val dHero = hypot(xU - effHeroX, yU - (effHeroY - 21f))
        if (dHero < 48f) {
            val showcase = arrayOf(
                SkeletonPose.STARGAZE_BACK to SeatPosition.ON_LOG,
                SkeletonPose.READ_BOOK to SeatPosition.BELOW_LOG,
                SkeletonPose.DRINK_BEER to SeatPosition.ON_LOG,
                SkeletonPose.ADD_WOOD to SeatPosition.ON_LOG,
                SkeletonPose.PLAY_HARP to SeatPosition.BELOW_LOG,
                SkeletonPose.GAZE_MOON to SeatPosition.ON_LOG,
                SkeletonPose.GAZE_SURROUNDINGS to SeatPosition.BELOW_LOG,
                SkeletonPose.WAVE_HELLO to SeatPosition.ON_LOG,
            )
            val (nextPose, nextSeat) = showcase[tapCycleIndex % showcase.size]
            tapCycleIndex++
            requestActivity(nextPose, targetSeat = nextSeat)
            spawnTouchSpark(effHeroX, effHeroY - 43f, warm = true)
            return TapResult.HERO_REACTED
        }
        spawnTouchSpark(xU, yU, warm = false)
        triggerFireflies(3, atX = xU, atY = yU)
        if (yU < worldH * 0.44f) triggerShootingStar()
        return TapResult.FOREST_SPARK
    }

    fun activeFireflyCount(): Int = fireflies.count { it.active }
    fun activeEmberCount(): Int = embers.count { it.active }
    fun activeSmokeCount(): Int = smokeWisps.count { it.active }

    /**
     * Evolved "Adventurer at Peace" rhythm:
     * - After ANY prop (beer/book/harp), returns it smoothly to his pack and settles into quiet hands-free peace!
     * - After ADD_WOOD, naturally warms gauntleted hands over the freshly stoked flames!
     * - Regularly turns peacefully on the log to stargaze (STARGAZE_BACK) as constellations bloom overhead!
     * - Stays comfortably in his current seat for 3..5 full cycles (~85-140s) before shifting seats.
     */
    private fun pickNextRandomActivity() {
        seatDwellCycles = (seatDwellCycles - 1).coerceAtLeast(0)

        // 1. After tossing firewood -> naturally warm hands over the newly stoked flames
        if (heroPose == SkeletonPose.ADD_WOOD) {
            requestActivity(SkeletonPose.WARM_HANDS, targetSeat = seatPosition)
            return
        }

        // 2. After any active prop -> ALWAYS return to a calm resting gaze/stargaze before fetching another prop!
        if (poseHasProp(heroPose)) {
            val restRoll = rng.nextInt(100)
            val quietPose = when {
                restRoll < 30 -> SkeletonPose.GAZE_FIRE
                restRoll < 50 -> SkeletonPose.WARM_HANDS
                restRoll < 68 && seatPosition == SeatPosition.ON_LOG -> SkeletonPose.STARGAZE_BACK
                restRoll < 82 -> SkeletonPose.GAZE_SURROUNDINGS
                restRoll < 92 -> SkeletonPose.GAZE_MOON
                else -> SkeletonPose.DOZE_NOD
            }
            requestActivity(quietPose, targetSeat = seatPosition)
            return
        }

        // 3. Coming from a quiet resting state -> occasionally shift seats cleanly (ONLY while hands-free!)
        if (seatDwellCycles <= 0) {
            val nextSeat = if (seatPosition == SeatPosition.ON_LOG) SeatPosition.BELOW_LOG else SeatPosition.ON_LOG
            val settlePose = if (nextSeat == SeatPosition.BELOW_LOG) SkeletonPose.GAZE_FIRE else SkeletonPose.WARM_HANDS
            requestActivity(settlePose, targetSeat = nextSeat)
            return
        }

        // 4. Coming from quiet rest -> unhurried choice between peaceful contemplation (incl. STARGAZE_BACK) or cozy camp activity
        val roll = rng.nextInt(100)
        val picked = when {
            roll < 15 -> SkeletonPose.STARGAZE_BACK
            roll < 26 -> SkeletonPose.ADD_WOOD
            roll < 38 -> SkeletonPose.DRINK_BEER
            roll < 52 -> SkeletonPose.READ_BOOK
            roll < 64 -> SkeletonPose.PLAY_HARP
            roll < 76 -> SkeletonPose.GAZE_MOON
            roll < 87 -> SkeletonPose.GAZE_SURROUNDINGS
            roll < 94 -> SkeletonPose.WARM_HANDS
            else -> SkeletonPose.DOZE_NOD
        }
        val finalPose = if (picked == heroPose) SkeletonPose.GAZE_FIRE else picked
        val finalSeat = if (finalPose == SkeletonPose.STARGAZE_BACK) SeatPosition.ON_LOG else seatPosition
        requestActivity(finalPose, targetSeat = finalSeat)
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
        slot.active = true
        slot.x = heroX + hipOffX + torsoLean * 0.45f + randFloat(0f, 5f)
        slot.y = heroY + hipOffY - 15.5f
        slot.vy = randFloat(14f, 24f)
        slot.age = 0f
        slot.isFoam = isFoam
    }

    private fun spawnHarpSpark() {
        val slot = harpSparks.firstOrNull { !it.active } ?: return
        slot.active = true
        slot.x = heroX + rHandX + randFloat(-3f, 5f)
        slot.y = heroY + rHandY - randFloat(4f, 12f)
        slot.vx = randFloat(2f, 8f) + windStrength * 5f
        slot.vy = -randFloat(14f, 22f)
        slot.age = 0f
        slot.maxAge = randFloat(1.3f, 2.0f)
        slot.phase = randFloat(0f, (2.0 * PI).toFloat())
    }

    fun update(dtRaw: Float) {
        if (!dtRaw.isFinite() || dtRaw <= 0f) return
        val dt = dtRaw.coerceAtMost(0.05f)
        simTime += dt

        if (bannerTimer > 0f) bannerTimer = (bannerTimer - dt).coerceAtLeast(0f)

        windTimer -= dt
        if (windTimer <= 0f) {
            windTarget = randFloat(-0.38f, 0.68f)
            windTimer = randFloat(6.0f, 12.0f)
        }
        windStrength += (windTarget - windStrength) * (dt * 0.45f).coerceAtMost(1f)

        fireIntensity += (1.0f - fireIntensity) * (dt * 0.48f).coerceAtMost(1f)
        fireFlicker = 0.92f +
            0.045f * sin(simTime * 4.4f) +
            0.030f * sin(simTime * 7.8f + 1.1f) +
            0.018f * cos(simTime * 11.2f)

        emberSpawnAccum += dt * (3.2f * fireIntensity)
        while (emberSpawnAccum >= 1f) {
            emberSpawnAccum -= 1f
            spawnEmber()
        }
        for (e in embers) {
            if (!e.active) continue
            e.age += dt
            if (e.age >= e.maxAge) { e.active = false; continue }
            val swirl = sin(simTime * 2.5f + e.phase) * 11f
            e.x += (e.vx + swirl + windStrength * 14f) * dt
            e.y += e.vy * dt
            e.vy *= (1f - 0.12f * dt).coerceAtLeast(0.82f)
        }

        smokeSpawnAccum += dt * 1.35f
        while (smokeSpawnAccum >= 1f) {
            smokeSpawnAccum -= 1f
            spawnSmokeWisp()
        }
        for (sw in smokeWisps) {
            if (!sw.active) continue
            sw.age += dt
            if (sw.age >= sw.maxAge) { sw.active = false; continue }
            sw.x += (sw.vx + sin(simTime * 1.4f + sw.phase) * 6.5f + windStrength * 8f) * dt
            sw.y += sw.vy * dt
        }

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
            if (ff.age >= ff.maxAge) { ff.active = false; continue }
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
            if (lf.y > groundBaseY + 6f || lf.x < -16f || lf.x > worldW + 16f) lf.active = false
        }

        updateHero(dt)
        updateTossedLog(dt)
        updateWoodlandGuests(dt)

        for (ts in touchSparks) {
            if (!ts.active) continue
            ts.age += dt
            if (ts.age >= ts.maxAge) ts.active = false
        }
    }

    private fun updateTossedLog(dt: Float) {
        if (!tossedLog.active) return
        tossedLog.age += dt
        val u = (tossedLog.age / tossedLog.dur).coerceIn(0f, 1f)
        tossedLog.x = tossedLog.startX + (fireX - tossedLog.startX) * u
        tossedLog.y = tossedLog.startY + (fireY - 2f - tossedLog.startY) * u - sin(u * PI.toFloat()) * 26f
        tossedLog.rotDeg = u * 165f
        if (u >= 1f) {
            tossedLog.active = false
            stokeFire()
            onWoodAdded?.invoke()
        }
    }

    private fun updateHero(dt: Float) {
        scarfPhase += dt * (2.4f + abs(windStrength) * 2.6f)
        legSwingPhase += dt * 1.65f
        stageTimer += dt

        // 1. Grounded 3-stage Log <-> Ground Seat Shift (lean forward -> smooth step -> settle, zero cartoon snap!)
        if (seatTransitioning) {
            seatTransProgress = (seatTransProgress + dt / 2.20f).coerceAtMost(1f)
            // First 18% gathers balance, middle 64% shifts weight smoothly, final 18% settles cleanly
            val moveU = ((seatTransProgress - 0.14f) / 0.72f).coerceIn(0f, 1f)
            val smoothU = moveU * moveU * (3f - 2f * moveU)
            seatBlend = seatFromBlend + (seatToBlend - seatFromBlend) * smoothU
            // Grounded natural hip lift just enough to step clear of the log edge!
            seatHopArc = sin(moveU * PI.toFloat()) * 6.8f
            if (seatTransProgress >= 1f) {
                seatTransitioning = false
                seatBlend = seatToBlend
                seatHopArc = 0f
            }
        } else {
            seatHopArc = 0f
        }

        // 2. Natural 3-Beat Physical Fetch & Return State Machine (STOWING -> RESTING -> EQUIPPING -> PERFORMING)
        val stowEquipDur = 1.35f
        when (activityStage) {
            ActivityStage.STOWING -> {
                val u = (stageTimer / stowEquipDur).coerceIn(0f, 1f)
                stageProgress = u
                // Keep holding the prop while carrying it back to the pack, then gently tuck it away!
                propBlend = when {
                    u < 0.52f -> 1f
                    u < 0.74f -> 1f - (u - 0.52f) / 0.22f
                    else -> 0f
                }
                beerLiftBlend *= (1f - dt * 5f).coerceAtLeast(0f)
                if (stageTimer >= stowEquipDur) {
                    propBlend = 0f
                    stageProgress = 0f
                    activityStage = ActivityStage.RESTING
                    stageTimer = 0f
                }
            }
            ActivityStage.RESTING -> {
                propBlend = 0f
                stageProgress = 0f
                if (stageTimer >= 0.72f && !seatTransitioning) {
                    val next = pendingPose ?: SkeletonPose.GAZE_FIRE
                    enterNewPose(next, poseTimer)
                }
            }
            ActivityStage.EQUIPPING -> {
                val u = (stageTimer / stowEquipDur).coerceIn(0f, 1f)
                stageProgress = u
                // Reach empty into backpack/firewood stack, grasp item cleanly at pack, then carry forward!
                propBlend = when {
                    u < 0.42f -> 0f
                    u < 0.62f -> (u - 0.42f) / 0.20f
                    else -> 1f
                }
                if (heroPose == SkeletonPose.ADD_WOOD && u >= 0.48f) {
                    holdingFirewood = true
                }
                if (stageTimer >= stowEquipDur) {
                    propBlend = 1f
                    stageProgress = 1f
                    activityStage = ActivityStage.PERFORMING
                    stageTimer = 0f
                    poseElapsed = 0f
                    if (heroPose == SkeletonPose.DRINK_BEER) onBeerSip?.invoke()
                    if (heroPose == SkeletonPose.ADD_WOOD) holdingFirewood = true
                }
            }
            ActivityStage.PERFORMING -> {
                stageProgress = 1f
                poseElapsed += dt
                poseTimer -= dt
                if (poseTimer <= 0f) {
                    pickNextRandomActivity()
                }
            }
        }

        // Smooth Hermite S-curve back-view stargazing pivot (1.35s graceful ease-in / pivot / ease-out!)
        val targetBack = if (
            heroPose == SkeletonPose.STARGAZE_BACK &&
            activityStage == ActivityStage.PERFORMING &&
            !seatTransitioning &&
            seatBlend < 0.15f
        ) 1f else 0f
        val turnRate = dt / 1.35f
        backViewRaw = when {
            backViewRaw < targetBack -> (backViewRaw + turnRate).coerceAtMost(targetBack)
            backViewRaw > targetBack -> (backViewRaw - turnRate).coerceAtLeast(targetBack)
            else -> targetBack
        }
        backViewBlend = backViewRaw * backViewRaw * (3f - 2f * backViewRaw)

        // 3. Activity-specific sub-animations (only while cleanly PERFORMING!)
        if (activityStage == ActivityStage.PERFORMING) {
            when (heroPose) {
                SkeletonPose.DRINK_BEER -> {
                    val cycle = poseElapsed % 3.8f
                    val targetLift = when {
                        cycle < 0.75f -> cycle / 0.75f
                        cycle < 2.05f -> 1f
                        cycle < 2.80f -> 1f - (cycle - 2.05f) / 0.75f
                        else -> 0f
                    }
                    beerLiftBlend += (targetLift - beerLiftBlend) * expSmooth(dt, 6.2f)
                    if (cycle in 0.75f..2.05f) {
                        beerDripAccum += dt * 2.5f
                        while (beerDripAccum >= 1f) {
                            beerDripAccum -= 1f
                            spawnRibDrip(isFoam = rng.nextFloat() < 0.30f)
                        }
                    }
                }
                SkeletonPose.READ_BOOK -> {
                    bookTurnTimer -= dt
                    if (bookTurnTimer <= 0f) {
                        bookPageProgress = 0.01f
                        bookTurnTimer = randFloat(3.8f, 6.2f)
                    }
                    if (bookPageProgress > 0f) {
                        bookPageProgress += dt * 0.92f
                        if (bookPageProgress >= 1f) bookPageProgress = 0f
                    }
                }
                SkeletonPose.PLAY_HARP -> {
                    harpStrumPhase += dt * 3.4f
                    harpPluckTimer -= dt
                    if (harpPluckTimer <= 0f) {
                        spawnHarpSpark()
                        onHarpPluck?.invoke(harpNoteIndex)
                        harpNoteIndex = (harpNoteIndex + 1) % 8
                        harpPluckTimer = randFloat(0.85f, 1.45f)
                    }
                }
                SkeletonPose.ADD_WOOD -> {
                    if (!woodTossedInPose && poseElapsed >= 1.25f) {
                        woodTossedInPose = true
                        holdingFirewood = false
                        propBlend = 0f
                        tossedLog.active = true
                        tossedLog.startX = heroX + rHandX
                        tossedLog.startY = heroY + rHandY
                        tossedLog.x = tossedLog.startX
                        tossedLog.y = tossedLog.startY
                        tossedLog.rotDeg = -18f
                        tossedLog.age = 0f
                        tossedLog.dur = 0.68f
                    }
                }
                else -> {
                    beerLiftBlend += (0f - beerLiftBlend) * expSmooth(dt, 6f)
                }
            }
        } else {
            beerLiftBlend += (0f - beerLiftBlend) * expSmooth(dt, 6f)
        }

        for (dr in ribDrips) {
            if (!dr.active) continue
            dr.age += dt
            dr.vy += 64f * dt
            dr.y += dr.vy * dt
            if (dr.y >= groundBaseY + 4f || dr.age > 1.8f) dr.active = false
        }
        for (hs in harpSparks) {
            if (!hs.active) continue
            hs.age += dt
            if (hs.age >= hs.maxAge) { hs.active = false; continue }
            hs.x += (hs.vx + sin(simTime * 3.2f + hs.phase) * 5.5f) * dt
            hs.y += hs.vy * dt
        }

        // 4. Proportional (~0.78x) True 3/4 Side-Profile Dark Souls Skeletal Joint Targets (ZERO SNAPPING!)
        // Facing RIGHT (+X): lArm = far/back shoulder (fire-side), rArm = near/front shoulder (viewer-side)!
        val targetHipX = 1.5f + seatBlend * 12.0f + sin(seatTransProgress * PI.toFloat()) * (if (seatTransitioning) 3.8f else 0f)
        val targetHipY = -4.5f + seatBlend * 12.5f - seatHopArc
        val reachLean = when (activityStage) {
            ActivityStage.STOWING -> {
                val u = stageProgress
                val backAmt = sin((u / 0.80f).coerceIn(0f, 1f) * PI.toFloat())
                -5.6f * backAmt
            }
            ActivityStage.EQUIPPING -> {
                val u = stageProgress
                val backAmt = sin((u / 0.78f).coerceIn(0f, 1f) * PI.toFloat())
                -5.6f * backAmt
            }
            else -> 0f
        }
        val poseLean = when {
            seatTransitioning -> 5.0f
            activityStage == ActivityStage.STOWING || activityStage == ActivityStage.EQUIPPING -> reachLean
            heroPose == SkeletonPose.STARGAZE_BACK -> 0f
            heroPose == SkeletonPose.WARM_HANDS -> 4.2f
            heroPose == SkeletonPose.ADD_WOOD && !woodTossedInPose -> 6.8f
            heroPose == SkeletonPose.READ_BOOK -> 3.0f
            heroPose == SkeletonPose.DOZE_NOD -> 2.8f
            heroPose == SkeletonPose.GAZE_MOON -> -2.8f
            else -> 0.8f
        }
        val targetLean = (-seatBlend * 4.0f + poseLean) * (1f - backViewBlend)

        val jSmooth = expSmooth(dt, 6.2f)
        hipOffX += (targetHipX - hipOffX) * jSmooth
        hipOffY += (targetHipY - hipOffY) * jSmooth
        torsoLean += (targetLean - torsoLean) * jSmooth

        val shX = hipOffX + torsoLean
        val shY = hipOffY - 22.0f + sin(simTime * 1.35f) * 0.75f
        val kneeFrontX = hipOffX + 6.0f + seatBlend * 5.2f
        val kneeFrontY = hipOffY + 4.4f - seatBlend * 11.8f

        // Default relaxed 3/4 profile resting arms: far arm (l) rests softly toward far knee, near arm (r) drapes from near shoulder!
        var tLEx = shX + 6.5f; var tLEy = shY + 10.5f
        var tLHx = kneeFrontX + 3.5f; var tLHy = kneeFrontY + 0.5f
        var tREx = shX - 3.6f; var tREy = shY + 10.5f
        var tRHx = kneeFrontX - 1.0f; var tRHy = kneeFrontY - 0.5f

        // Backpack / firewood stack anchor behind Marrow's hip for authentic physical fetch & return!
        val packX = -24.5f
        val packY = 3.5f

        when {
            seatTransitioning || backViewBlend > 0.04f -> {
                // Both armored gauntlets brace naturally along hips/log during seat shift or side <-> back turn!
                tLEx = shX + 7.2f; tLEy = shY + 10.6f
                tLHx = hipOffX + 9.2f; tLHy = hipOffY + 3.0f
                tREx = shX - 7.2f; tREy = shY + 10.6f
                tRHx = hipOffX - 9.2f; tRHy = hipOffY + 3.0f
            }
            activityStage == ActivityStage.STOWING -> {
                // 3-beat natural return: carry prop in curved arc down-back -> tuck into pack -> bring empty hand smoothly to lap!
                val u = stageProgress
                val frontX = shX + 12.5f; val frontY = shY + 8.5f
                if (u < 0.62f) {
                    val a = (u / 0.62f).coerceIn(0f, 1f)
                    val s = a * a * (3f - 2f * a)
                    val arcLift = sin(a * PI.toFloat()) * 4.5f
                    tRHx = frontX + (packX - frontX) * s
                    tRHy = frontY + (packY - frontY) * s - arcLift
                    tREx = (shX - 1.8f) * 0.45f + tRHx * 0.55f - 2.8f
                    tREy = (shY + 2.6f) * 0.42f + tRHy * 0.58f + 3.2f - arcLift * 0.5f
                    // Far hand assists briefly during first third, then relaxes onto knee
                    val lHelp = (1f - a * 1.4f).coerceIn(0f, 1f)
                    tLHx = (kneeFrontX + 3.5f) * (1f - lHelp) + (frontX - 2f) * lHelp
                    tLHy = (kneeFrontY + 0.5f) * (1f - lHelp) + (frontY + 1f) * lHelp
                    tLEx = shX + 6.5f + lHelp * 2.5f; tLEy = shY + 10.5f
                } else {
                    val b = ((u - 0.62f) / 0.38f).coerceIn(0f, 1f)
                    val s = b * b * (3f - 2f * b)
                    val arcLift = sin(b * PI.toFloat()) * 3.5f
                    tRHx = packX + ((kneeFrontX - 1.0f) - packX) * s
                    tRHy = packY + ((kneeFrontY - 0.5f) - packY) * s - arcLift
                    tREx = (shX - 1.8f) * 0.45f + tRHx * 0.55f - 3.2f
                    tREy = (shY + 2.6f) * 0.45f + tRHy * 0.55f + 2.8f
                }
            }
            activityStage == ActivityStage.EQUIPPING -> {
                // 3-beat natural fetch: empty arm arcs down-back to pack -> grasps item -> lifts held prop cleanly forward!
                val u = stageProgress
                val readyX = when (heroPose) {
                    SkeletonPose.DRINK_BEER -> shX + 13.8f
                    SkeletonPose.READ_BOOK -> shX + 11.6f
                    SkeletonPose.PLAY_HARP -> shX + 13.5f
                    else -> shX + 14.5f
                }
                val readyY = when (heroPose) {
                    SkeletonPose.DRINK_BEER -> shY + 3.6f
                    SkeletonPose.READ_BOOK -> shY + 12.2f
                    SkeletonPose.PLAY_HARP -> shY + 6.5f
                    else -> shY + 9.6f
                }
                if (u < 0.50f) {
                    val a = (u / 0.50f).coerceIn(0f, 1f)
                    val s = a * a * (3f - 2f * a)
                    val arcLift = sin(a * PI.toFloat()) * 3.5f
                    tRHx = (kneeFrontX - 1.0f) + (packX - (kneeFrontX - 1.0f)) * s
                    tRHy = (kneeFrontY - 0.5f) + (packY - (kneeFrontY - 0.5f)) * s - arcLift
                    tREx = (shX - 1.8f) * 0.45f + tRHx * 0.55f - 3.2f
                    tREy = (shY + 2.6f) * 0.45f + tRHy * 0.55f + 2.8f
                } else {
                    val b = ((u - 0.50f) / 0.50f).coerceIn(0f, 1f)
                    val s = b * b * (3f - 2f * b)
                    val arcLift = sin(b * PI.toFloat()) * 5.2f
                    tRHx = packX + (readyX - packX) * s
                    tRHy = packY + (readyY - packY) * s - arcLift
                    tREx = (shX - 1.8f) * 0.44f + tRHx * 0.56f - 2.4f
                    tREy = (shY + 2.6f) * 0.44f + tRHy * 0.56f + 3.6f - arcLift * 0.45f
                    // Far hand smoothly rises to meet two-handed props (book/harp/firewood) once brought forward!
                    if (heroPose == SkeletonPose.READ_BOOK || heroPose == SkeletonPose.PLAY_HARP || heroPose == SkeletonPose.ADD_WOOD) {
                        val meet = ((b - 0.30f) / 0.70f).coerceIn(0f, 1f)
                        tLHx = (kneeFrontX + 3.5f) * (1f - meet) + (readyX + 5.5f) * meet
                        tLHy = (kneeFrontY + 0.5f) * (1f - meet) + (readyY - 0.5f) * meet
                        tLEx = shX + 6.5f + meet * 2.5f; tLEy = shY + 10.5f
                    }
                }
            }
            activityStage == ActivityStage.RESTING -> {
                // Relaxed resting posture between props
            }
            heroPose == SkeletonPose.WARM_HANDS -> {
                val rub = sin(simTime * 4.8f) * 1.3f
                tLEx = shX + 10.8f; tLEy = shY + 9.2f
                tLHx = shX + 21.5f; tLHy = shY + 6.2f - rub
                tREx = shX + 7.2f; tREy = shY + 10.4f
                tRHx = shX + 19.2f; tRHy = shY + 7.4f + rub
            }
            heroPose == SkeletonPose.WAVE_HELLO -> {
                val wave = sin(simTime * 8.2f) * 5.2f
                tREx = shX + 7.5f; tREy = shY - 2.5f
                tRHx = shX + 13.5f + wave * 0.55f; tRHy = shY - 15.8f
            }
            heroPose == SkeletonPose.DRINK_BEER -> {
                tLEx = shX + 6.0f; tLEy = shY + 10.8f
                tLHx = kneeFrontX + 3.0f; tLHy = kneeFrontY + 0.5f
                tREx = shX + 5.8f; tREy = shY + 9.2f - beerLiftBlend * 6.0f
                tRHx = shX + 13.8f - beerLiftBlend * 2.2f; tRHy = shY + 3.6f - beerLiftBlend * 8.6f
            }
            heroPose == SkeletonPose.READ_BOOK -> {
                val bx = shX + 15.0f; val by = shY + 9.2f
                // Far hand steadily cradles the angled leather book spine underneath!
                tLEx = shX + 8.6f; tLEy = shY + 10.6f
                tLHx = bx - 1.0f; tLHy = by + 4.2f
                // Near hand rests on the near-right page corner, lifts & carries the curved sheet over the spine to the left page, then returns smoothly!
                val restRx = bx + 3.4f; val restRy = by + 5.2f
                if (bookPageProgress in 0.01f..0.99f) {
                    val pg = bookPageProgress
                    if (pg < 0.72f) {
                        val u = (pg / 0.72f).coerceIn(0f, 1f)
                        val p = u * u * (3f - 2f * u)
                        val ang = PI.toFloat() * p
                        val c = 0.5f + 0.5f * cos(ang)
                        val s = sin(ang)
                        val offX = lerp(-7.2f, 7.8f, c) - s * 4.8f
                        val offY = lerp(-3.0f, 1.8f, c) - s * 8.2f
                        tRHx = bx + (-3.2f + offX * 0.84f)
                        tRHy = by + (3.7f + offY * 0.84f)
                        tREx = shX + 5.6f + offX * 0.16f
                        tREy = shY + 11.2f - s * 2.8f
                    } else {
                        val r = ((pg - 0.72f) / 0.28f).coerceIn(0f, 1f)
                        val rs = r * r * (3f - 2f * r)
                        val endLx = bx - 9.2f; val endLy = by + 1.2f
                        tRHx = lerp(endLx, restRx, rs)
                        tRHy = lerp(endLy, restRy, rs) + sin(rs * PI.toFloat()) * 1.4f
                        tREx = lerp(shX + 4.4f, shX + 6.2f, rs)
                        tREy = shY + 11.4f
                    }
                } else {
                    tREx = shX + 6.2f; tREy = shY + 11.4f
                    tRHx = restRx; tRHy = restRy
                }
            }
            heroPose == SkeletonPose.PLAY_HARP -> {
                val hx = shX + 14.5f; val hy = shY + 6.0f
                val pluckY = sin(harpStrumPhase) * 4.4f
                tLEx = shX + 8.5f; tLEy = shY + 10.0f
                tLHx = hx + 3.2f; tLHy = hy + 4.2f
                tREx = shX + 5.2f; tREy = shY + 10.2f
                tRHx = hx - 0.8f; tRHy = hy + pluckY
            }
            heroPose == SkeletonPose.ADD_WOOD -> {
                if (!woodTossedInPose) {
                    val wind = (poseElapsed / 1.25f).coerceIn(0f, 1f)
                    tLEx = shX + 8.5f + wind * 5.2f; tLEy = shY + 10.0f - wind * 4.0f
                    tLHx = shX + 16.5f + wind * 8.2f; tLHy = shY + 9.2f - wind * 5.8f
                    tREx = shX + 5.8f + wind * 6.0f; tREy = shY + 10.2f - wind * 4.2f
                    tRHx = shX + 14.5f + wind * 9.0f; tRHy = shY + 9.6f - wind * 6.0f
                } else {
                    tLEx = shX + 10.5f; tLEy = shY + 9.4f
                    tLHx = shX + 21.0f; tLHy = shY + 6.4f
                    tREx = shX + 7.4f; tREy = shY + 10.0f
                    tRHx = shX + 19.2f; tRHy = shY + 7.2f
                }
            }
            else -> Unit
        }

        val armSmooth = expSmooth(dt, 7.6f)
        lElbowX += (tLEx - lElbowX) * armSmooth
        lElbowY += (tLEy - lElbowY) * armSmooth
        lHandX += (tLHx - lHandX) * armSmooth
        lHandY += (tLHy - lHandY) * armSmooth
        rElbowX += (tREx - rElbowX) * armSmooth
        rElbowY += (tREy - rElbowY) * armSmooth
        rHandX += (tRHx - rHandX) * armSmooth
        rHandY += (tRHy - rHandY) * armSmooth

        // 5. Smooth Continuous Organic Blinking & Expressive Soul-Ember Eye Moods!
        blinkCooldown -= dt
        if (blinkCooldown <= 0f) {
            blinkTotalDur = randFloat(0.20f, 0.28f)
            blinkDuration = blinkTotalDur
            // Occasional peaceful double-blink (18% chance)
            blinkCooldown = if (rng.nextFloat() < 0.18f) randFloat(0.36f, 0.52f) else randFloat(2.8f, 6.0f)
        }
        val activeBlink = if (blinkDuration > 0f) {
            blinkDuration = (blinkDuration - dt).coerceAtLeast(0f)
            val u = 1f - (blinkDuration / blinkTotalDur.coerceAtLeast(0.05f))
            sin(u * PI.toFloat()).coerceIn(0f, 1f)
        } else {
            0f
        }
        val dozeLid = if (heroPose == SkeletonPose.DOZE_NOD && activityStage == ActivityStage.PERFORMING && poseElapsed in 0.7f..4.6f) {
            0.78f
        } else {
            0f
        }
        heroBlink = if (activeBlink > dozeLid) activeBlink else dozeLid

        val wolfNearbyAwake = wolf.active && wolf.state != WolfState.AWAY && wolf.state != WolfState.CURLED_SLEEP && wolf.state != WolfState.DEPARTING
        val targetExpr = when {
            heroPose == SkeletonPose.DOZE_NOD -> -0.90f
            heroPose == SkeletonPose.PLAY_HARP || heroPose == SkeletonPose.WAVE_HELLO -> 0.92f
            heroPose == SkeletonPose.DRINK_BEER && beerLiftBlend > 0.35f -> 0.82f
            heroPose == SkeletonPose.WARM_HANDS -> 0.55f
            wolfNearbyAwake && (heroPose == SkeletonPose.GAZE_FIRE || heroPose == SkeletonPose.GAZE_SURROUNDINGS) -> 0.52f
            heroPose == SkeletonPose.GAZE_FIRE -> 0.22f
            else -> 0f
        }
        eyeExpression += (targetExpr - eyeExpression) * expSmooth(dt, 4.2f)

        var targetLookX = 0.48f
        var targetLookY = 0.08f
        var targetTilt = sin(simTime * 0.6f) * 2.5f

        when {
            activityStage == ActivityStage.STOWING || activityStage == ActivityStage.EQUIPPING -> {
                val glance = sin((stageProgress.coerceIn(0f, 1f)) * PI.toFloat())
                targetLookX = lerp(0.45f, -0.72f, glance)
                targetLookY = lerp(0.10f, 0.38f, glance)
                targetTilt = lerp(2f, 11f, glance)
            }
            heroPose == SkeletonPose.STARGAZE_BACK -> {
                targetLookX = sin(simTime * 0.28f) * 0.65f
                targetLookY = -0.68f
                targetTilt = -16f + sin(simTime * 0.35f) * 3.5f
            }
            heroPose == SkeletonPose.GAZE_MOON -> {
                // Gazes peacefully up at the crescent moon in the upper right sky!
                targetLookX = 0.55f
                targetLookY = -0.65f
                targetTilt = -20f
            }
            heroPose == SkeletonPose.GAZE_FIRE -> {
                targetLookX = 0.68f
                targetLookY = 0.25f + sin(simTime * 1.9f) * 0.12f
                targetTilt = 6f + sin(simTime * 1.1f) * 2.2f
            }
            heroPose == SkeletonPose.GAZE_SURROUNDINGS -> {
                // Slow curious scan: dark pines left -> owl/fireflies -> pierced sword right -> gentle glance at viewer!
                val scan = (poseElapsed % 8.0f)
                when {
                    scan < 2.2f -> { targetLookX = -0.78f; targetLookY = -0.10f; targetTilt = -8f }
                    scan < 4.4f -> { targetLookX = 0.80f; targetLookY = 0.05f; targetTilt = 5f }
                    scan < 6.2f -> { targetLookX = 0.0f; targetLookY = -0.05f; targetTilt = -4f }
                    else -> { targetLookX = 0.52f; targetLookY = -0.35f; targetTilt = -12f }
                }
            }
            heroPose == SkeletonPose.WAVE_HELLO -> {
                targetLookX = 0.0f; targetLookY = -0.04f; targetTilt = -9f
            }
            heroPose == SkeletonPose.DRINK_BEER -> {
                targetLookX = 0.25f
                targetLookY = -0.22f * beerLiftBlend + 0.08f * (1f - beerLiftBlend)
                targetTilt = -15f * beerLiftBlend - 1f
            }
            heroPose == SkeletonPose.READ_BOOK -> {
                // Subtle organic reading eye scan across lines of the open tome!
                val readScan = ((simTime * 0.55f) % 1f) * 0.50f - 0.15f
                targetLookX = 0.36f + readScan
                targetLookY = 0.44f + (if (bookPageProgress > 0.01f) -0.14f else 0f)
                targetTilt = 14f - (if (bookPageProgress > 0.01f) 3.5f else 0f)
            }
            heroPose == SkeletonPose.PLAY_HARP -> {
                targetLookX = 0.42f
                targetLookY = 0.10f
                targetTilt = sin(simTime * 1.6f) * 6.0f - 2f
            }
            heroPose == SkeletonPose.ADD_WOOD -> {
                targetLookX = 0.72f
                targetLookY = 0.20f
                targetTilt = if (!woodTossedInPose) 10f else -4f
            }
            heroPose == SkeletonPose.WARM_HANDS -> {
                targetLookX = 0.64f; targetLookY = 0.20f; targetTilt = 6f
            }
            heroPose == SkeletonPose.DOZE_NOD -> {
                targetTilt = if (poseElapsed < 4.4f) (poseElapsed / 4.4f).coerceIn(0f, 1f) * 20f else -7f
                targetLookX = 0.25f; targetLookY = 0.38f
            }
        }
        val eyeSmooth = expSmooth(dt, 5.5f)
        eyeLookX += (targetLookX - eyeLookX) * eyeSmooth
        eyeLookY += (targetLookY - eyeLookY) * eyeSmooth
        headTiltDeg += (targetTilt - headTiltDeg) * eyeSmooth
    }

    private fun lerp(a: Float, b: Float, u: Float): Float = a + (b - a) * u

    private fun updateWoodlandGuests(dt: Float) {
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

        owlTimer -= dt
        if (!owl.active && owlTimer <= 0f) {
            spawnOwlFlight()
        }
        if (owl.active) {
            updateOwlFlight(dt)
        }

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

        updateWolfGuest(dt)
    }

    /** Spawns the woodland owl entering gracefully from the forest edge with serene nocturnal curved flight! */
    fun spawnOwlFlight() {
        val fromLeft = rng.nextBoolean()
        owl.active = true
        owl.facing = if (fromLeft) 1 else -1
        owl.facingBlend = owl.facing.toFloat()
        owl.x = if (fromLeft) -28f else worldW + 28f
        owl.y = randFloat(worldH * 0.14f, worldH * 0.34f)
        owl.cruiseSpeed = randFloat(28f, 38f)
        owl.vx = owl.facing * owl.cruiseSpeed * 0.85f
        owl.vy = randFloat(-4f, 4f)
        owl.state = 0 // CRUISING
        owl.timer = 0f
        owl.stateDuration = randFloat(14f, 22f)
        owl.wingPhase = randFloat(0f, (2.0 * PI).toFloat())
        owl.isGliding = false
        owl.glideBlend = 0f
        owl.glideTimer = randFloat(1.8f, 2.8f)
        owl.bankDeg = 0f
        owl.wanderPhase = randFloat(0f, (2.0 * PI).toFloat())
        owl.waypointsRemaining = rng.nextInt(4, 7)
        owl.blinkTimer = randFloat(1.6f, 3.0f)
        pickNextOwlSkyWaypoint(preferOppositeHalf = true)
    }

    private fun pickNextOwlSkyWaypoint(preferOppositeHalf: Boolean) {
        val leftHalf = if (preferOppositeHalf) owl.x > worldW * 0.5f else rng.nextBoolean()
        owl.targetX = if (leftHalf) {
            randFloat(worldW * 0.12f, worldW * 0.44f)
        } else {
            randFloat(worldW * 0.56f, worldW * 0.88f)
        }
        val maxY = (groundBaseY - 120f).coerceAtLeast(worldH * 0.28f)
        val minY = (worldH * 0.10f).coerceAtMost(maxY - 24f)
        owl.targetY = randFloat(minY, maxY)
    }

    private fun updateOwlFlight(dt: Float) {
        owl.timer += dt
        owl.wanderPhase += dt * 1.05f
        val targetGlide = if (owl.isGliding) 1f else 0f
        owl.glideBlend += (targetGlide - owl.glideBlend) * expSmooth(dt, 3.2f)

        when (owl.state) {
            0 -> {
                // CRUISING: Serene silent nocturnal owl arcs with slow deep wingbeats & outstretched thermal glides!
                val dx = owl.targetX - owl.x
                val dy = owl.targetY - owl.y
                val dist = hypot(dx, dy).coerceAtLeast(1f)
                val speed = owl.cruiseSpeed * (0.90f + 0.12f * sin(owl.wanderPhase * 0.65f))
                val desiredVx = (dx / dist) * speed
                // Subtle wingbeat-synchronized vertical lift bob during silent downstrokes!
                val wingLift = if (owl.isGliding) 0f else -cos(owl.wingPhase) * 6.5f
                val desiredVy = (dy / dist) * speed * 0.72f + sin(owl.wanderPhase) * 6.5f + wingLift

                val steer = expSmooth(dt, 1.35f)
                owl.vx += (desiredVx - owl.vx) * steer
                owl.vy += (desiredVy - owl.vy) * steer

                owl.x += owl.vx * dt
                owl.y += owl.vy * dt

                // Authentic owl rhythm: 2-3 slow silent wingbeats -> long serene outstretched glide!
                owl.glideTimer -= dt
                if (owl.glideTimer <= 0f) {
                    owl.isGliding = !owl.isGliding && owl.vy > -6f
                    owl.glideTimer = if (owl.isGliding) randFloat(2.4f, 4.4f) else randFloat(1.8f, 3.0f)
                }
                if (owl.vy < -10f) owl.isGliding = false

                owl.wingPhase += dt * (if (owl.isGliding) 1.0f else 4.6f)

                // Smooth facing hysteresis: prevents jitter during vertical swoops and drives an unhurried 3D banked turn!
                if (owl.vx > 5.5f) owl.facing = 1
                else if (owl.vx < -5.5f) owl.facing = -1
                val targetFacing = owl.facing.toFloat()
                owl.facingBlend += (targetFacing - owl.facingBlend) * expSmooth(dt, 1.75f)

                val turnRoll = (1f - abs(owl.facingBlend)) * 10f * (if (owl.facing >= 0) 1f else -1f)
                val targetBank = (owl.vy * 0.36f + (desiredVx - owl.vx) * 0.12f + turnRoll).coerceIn(-20f, 20f)
                owl.bankDeg += (targetBank - owl.bankDeg) * expSmooth(dt, 3.2f)

                if (dist < 22f) {
                    owl.waypointsRemaining--
                    if (owl.waypointsRemaining > 0) {
                        pickNextOwlSkyWaypoint(preferOppositeHalf = true)
                    } else if (rng.nextFloat() < 0.50f) {
                        // Gently swoop down to perch briefly on a real pine treetop!
                        val rightTree = owl.x > worldW * 0.5f
                        owl.targetX = if (rightTree) worldW * 0.88f else worldW * 0.13f
                        owl.targetY = groundBaseY - (if (rightTree) 114f else 108f)
                        owl.state = 1
                        owl.timer = 0f
                    } else {
                        // Glide cleanly out across the far forest edge
                        owl.state = 3
                        owl.timer = 0f
                        owl.facing = if (owl.vx >= 0f) 1 else -1
                    }
                }
            }
            1 -> {
                // APPROACHING PINE TREETOP PERCH: flares broad wings and settles softly!
                val dx = owl.targetX - owl.x
                val dy = owl.targetY - owl.y
                val dist = hypot(dx, dy).coerceAtLeast(1f)
                val approachSpeed = (dist * 1.25f).coerceIn(12f, 36f)
                val desiredVx = (dx / dist) * approachSpeed
                val desiredVy = (dy / dist) * approachSpeed
                val steer = expSmooth(dt, 2.4f)
                owl.vx += (desiredVx - owl.vx) * steer
                owl.vy += (desiredVy - owl.vy) * steer
                owl.x += owl.vx * dt
                owl.y += owl.vy * dt
                owl.isGliding = false
                owl.wingPhase += dt * 6.2f
                if (owl.vx > 4.0f) owl.facing = 1 else if (owl.vx < -4.0f) owl.facing = -1
                owl.facingBlend += (owl.facing.toFloat() - owl.facingBlend) * expSmooth(dt, 3.2f)
                owl.bankDeg += (0f - owl.bankDeg) * expSmooth(dt, 4.5f)
                if (dist < 4.5f || owl.timer > 5.5f) {
                    owl.state = 2
                    owl.timer = 0f
                    owl.stateDuration = randFloat(3.5f, 5.8f)
                    owl.vx = 0f
                    owl.vy = 0f
                    owl.bankDeg = 0f
                    owl.facing = if (owl.x < worldW * 0.5f) 1 else -1
                    owl.facingBlend = owl.facing.toFloat()
                }
            }
            2 -> {
                // PERCHED BRIEFLY ON PINE TREETOP: folds wings, blinks golden eyes, watches fireflies
                owl.blinkTimer -= dt
                if (owl.blinkTimer <= -0.18f) owl.blinkTimer = randFloat(1.8f, 3.4f)
                owl.wingPhase += dt * 1.0f
                if (owl.timer >= owl.stateDuration) {
                    owl.state = 3
                    owl.timer = 0f
                    owl.facing = if (owl.x < worldW * 0.5f) -1 else 1
                    owl.vx = owl.facing * 20f
                    owl.vy = -14f
                    owl.isGliding = false
                }
            }
            else -> {
                // DEPARTING: climbs with slow silent wingbeats back into the moonlit night forest!
                val desiredVx = owl.facing * (owl.cruiseSpeed * 1.08f)
                val desiredVy = -11f + sin(owl.wanderPhase) * 4.5f
                val steer = expSmooth(dt, 1.8f)
                owl.vx += (desiredVx - owl.vx) * steer
                owl.vy += (desiredVy - owl.vy) * steer
                owl.x += owl.vx * dt
                owl.y += owl.vy * dt
                owl.isGliding = owl.timer > 2.0f && sin(owl.wanderPhase) > 0.25f
                owl.wingPhase += dt * (if (owl.isGliding) 1.0f else 5.2f)
                owl.facingBlend += (owl.facing.toFloat() - owl.facingBlend) * expSmooth(dt, 4.5f)
                owl.bankDeg += ((owl.vy * 0.35f).coerceIn(-16f, 16f) - owl.bankDeg) * expSmooth(dt, 3.8f)
                if (owl.x < -46f || owl.x > worldW + 46f || owl.y < -38f) {
                    owl.active = false
                    owlTimer = randFloat(14.0f, 26.0f)
                }
            }
        }
    }

    /**
     * Spawns a gentle nocturnal visit from Marrow's silver woodland wolf companion!
     * 70% enters from the right woods to curl/stretch right beside the bonfire;
     * 30% pads quietly from the left woods to rest beside Marrow's log!
     */
    fun spawnWolfVisit(fromLeft: Boolean? = null) {
        val enterLeft = fromLeft ?: (rng.nextFloat() < 0.32f)
        wolf.active = true
        wolf.fromLeft = enterLeft
        wolf.state = WolfState.APPROACHING
        wolf.x = if (enterLeft) -38f else worldW + 38f
        wolf.targetX = wolfSpotX(enterLeft)
        wolf.y = wolfGroundY(wolf.x)
        wolf.facing = if (enterLeft) 1 else -1
        wolf.facingBlend = wolf.facing.toFloat()
        wolf.walkPhase = 0f
        wolf.walkSpeed = 0f
        wolf.stateTimer = 0f
        wolf.stateDuration = 10f
        wolf.stretchBlend = 0f
        wolf.curlBlend = 0f
        wolf.sitBlend = 0f
        wolf.breathPhase = randFloat(0f, (2.0 * PI).toFloat())
        wolf.tailWagPhase = randFloat(0f, (2.0 * PI).toFloat())
        wolf.earTwitch = 0f
        wolf.earTwitchTimer = randFloat(3.5f, 7.5f)
        wolf.blinkTimer = randFloat(2.2f, 4.4f)
        wolf.peekTimer = 0f
        wolf.peekCooldown = randFloat(9.0f, 16.0f)
        wolf.happyTimer = 0f
        wolf.visitWillCurl = rng.nextFloat() < 0.84f
        wolf.visitWillSitAfter = rng.nextFloat() < 0.68f
    }

    private fun updateWolfGuest(dt: Float) {
        if (!wolf.active || wolf.state == WolfState.AWAY) {
            wolfAwayTimer -= dt
            if (wolfAwayTimer <= 0f) {
                spawnWolfVisit()
            }
            return
        }

        wolf.stateTimer += dt
        wolf.breathPhase += dt * (if (wolf.state == WolfState.CURLED_SLEEP) 0.96f else 1.45f)
        wolf.tailWagPhase += dt * (if (wolf.happyTimer > 0f) 7.5f else 2.2f)
        if (wolf.happyTimer > 0f) wolf.happyTimer = (wolf.happyTimer - dt).coerceAtLeast(0f)

        // Subtle organic ear twitch & eyelid blinking
        wolf.earTwitchTimer -= dt
        if (wolf.earTwitchTimer <= 0f) {
            wolf.earTwitch = 1f
            wolf.earTwitchTimer = randFloat(4.2f, 9.5f)
        }
        wolf.earTwitch = (wolf.earTwitch - dt * 4.5f).coerceAtLeast(0f)

        wolf.blinkTimer -= dt
        if (wolf.blinkTimer <= -0.22f) {
            wolf.blinkTimer = randFloat(2.6f, 5.4f)
        }

        // Smooth facing turn interpolation
        wolf.facingBlend += (wolf.facing.toFloat() - wolf.facingBlend) * expSmooth(dt, 4.2f)

        when (wolf.state) {
            WolfState.APPROACHING -> {
                val dx = wolf.targetX - wolf.x
                val dist = abs(dx)
                val targetSpeed = (dist * 1.45f).coerceIn(7.5f, 25f)
                wolf.walkSpeed += (targetSpeed - wolf.walkSpeed) * expSmooth(dt, 4.5f)
                val dir = if (dx >= 0f) 1f else -1f
                wolf.facing = if (dx >= 0f) 1 else -1
                wolf.x += dir * wolf.walkSpeed * dt
                wolf.y = wolfGroundY(wolf.x)
                wolf.walkPhase += dt * (wolf.walkSpeed * 0.22f)

                wolf.stretchBlend += (0f - wolf.stretchBlend) * expSmooth(dt, 5f)
                wolf.curlBlend += (0f - wolf.curlBlend) * expSmooth(dt, 5f)
                wolf.sitBlend += (0f - wolf.sitBlend) * expSmooth(dt, 5f)

                if (dist <= 2.2f || wolf.stateTimer > 12f) {
                    wolf.x = wolf.targetX
                    wolf.y = wolfGroundY(wolf.x)
                    wolf.walkSpeed = 0f
                    wolf.facing = if (wolf.fromLeft) 1 else -1 // Face warmly toward Marrow & bonfire!
                    wolf.stateTimer = 0f
                    if (rng.nextFloat() < 0.68f) {
                        wolf.state = WolfState.STRETCHING
                        wolf.stateDuration = randFloat(3.8f, 4.8f)
                    } else {
                        wolf.state = WolfState.SITTING_WATCH
                        wolf.stateDuration = randFloat(11.0f, 18.0f)
                    }
                }
            }
            WolfState.STRETCHING -> {
                // Iconic cat-like front-paw play-bow stretch: smooth ease-in -> deep blissful hold -> smooth ease-out!
                wolf.walkSpeed += (0f - wolf.walkSpeed) * expSmooth(dt, 6f)
                wolf.curlBlend += (0f - wolf.curlBlend) * expSmooth(dt, 5f)
                wolf.sitBlend += (0f - wolf.sitBlend) * expSmooth(dt, 5f)
                val u = (wolf.stateTimer / wolf.stateDuration.coerceAtLeast(1f)).coerceIn(0f, 1f)
                val raw = when {
                    u < 0.28f -> (u / 0.28f)
                    u < 0.72f -> 1f
                    else -> ((1f - u) / 0.28f)
                }.coerceIn(0f, 1f)
                wolf.stretchBlend = raw * raw * (3f - 2f * raw)
                if (u >= 1f) {
                    wolf.stretchBlend = 0f
                    wolf.stateTimer = 0f
                    if (wolf.visitWillCurl) {
                        wolf.visitWillCurl = false
                        wolf.state = WolfState.CURLING_DOWN
                        wolf.stateDuration = 1.85f
                    } else if (wolf.visitWillSitAfter) {
                        wolf.visitWillSitAfter = false
                        wolf.state = WolfState.SITTING_WATCH
                        wolf.stateDuration = randFloat(11.0f, 17.0f)
                    } else {
                        wolf.state = WolfState.DEPARTING
                        wolf.stateDuration = 14f
                    }
                }
            }
            WolfState.CURLING_DOWN -> {
                val u = (wolf.stateTimer / wolf.stateDuration.coerceAtLeast(0.5f)).coerceIn(0f, 1f)
                wolf.curlBlend = u * u * (3f - 2f * u)
                wolf.stretchBlend += (0f - wolf.stretchBlend) * expSmooth(dt, 6f)
                wolf.sitBlend += (0f - wolf.sitBlend) * expSmooth(dt, 6f)
                if (u >= 1f) {
                    wolf.curlBlend = 1f
                    wolf.state = WolfState.CURLED_SLEEP
                    wolf.stateTimer = 0f
                    wolf.stateDuration = randFloat(22.0f, 40.0f)
                    wolf.peekTimer = 0f
                    wolf.peekCooldown = randFloat(8.0f, 15.0f)
                }
            }
            WolfState.CURLED_SLEEP -> {
                wolf.curlBlend = 1f
                wolf.stretchBlend = 0f
                wolf.sitBlend = 0f
                if (wolf.peekTimer > 0f) {
                    wolf.peekTimer = (wolf.peekTimer - dt).coerceAtLeast(0f)
                } else {
                    wolf.peekCooldown -= dt
                    if (wolf.peekCooldown <= 0f) {
                        wolf.peekTimer = randFloat(1.8f, 2.8f)
                        wolf.peekCooldown = randFloat(10.0f, 18.0f)
                    }
                }
                if (wolf.stateTimer >= wolf.stateDuration) {
                    wolf.state = WolfState.WAKING_STRETCH
                    wolf.stateTimer = 0f
                    wolf.stateDuration = randFloat(4.2f, 5.2f)
                }
            }
            WolfState.WAKING_STRETCH -> {
                // Smoothly uncurls onto paws (0..0.32), then arches into a luxurious wake-up cat-stretch (0.32..1.0)!
                val u = (wolf.stateTimer / wolf.stateDuration.coerceAtLeast(1f)).coerceIn(0f, 1f)
                if (u < 0.32f) {
                    val c = 1f - (u / 0.32f)
                    wolf.curlBlend = c * c * (3f - 2f * c)
                    wolf.stretchBlend = 0f
                } else {
                    wolf.curlBlend = 0f
                    val sU = ((u - 0.32f) / 0.68f).coerceIn(0f, 1f)
                    val raw = when {
                        sU < 0.28f -> sU / 0.28f
                        sU < 0.72f -> 1f
                        else -> (1f - sU) / 0.28f
                    }.coerceIn(0f, 1f)
                    wolf.stretchBlend = raw * raw * (3f - 2f * raw)
                }
                wolf.sitBlend += (0f - wolf.sitBlend) * expSmooth(dt, 6f)
                if (u >= 1f) {
                    wolf.curlBlend = 0f
                    wolf.stretchBlend = 0f
                    wolf.stateTimer = 0f
                    if (wolf.visitWillSitAfter) {
                        wolf.visitWillSitAfter = false
                        wolf.state = WolfState.SITTING_WATCH
                        wolf.stateDuration = randFloat(10.0f, 17.0f)
                    } else {
                        wolf.state = WolfState.DEPARTING
                        wolf.stateDuration = 14f
                    }
                }
            }
            WolfState.SITTING_WATCH -> {
                wolf.walkSpeed += (0f - wolf.walkSpeed) * expSmooth(dt, 6f)
                wolf.sitBlend += (1f - wolf.sitBlend) * expSmooth(dt, 3.2f)
                wolf.curlBlend += (0f - wolf.curlBlend) * expSmooth(dt, 5f)
                wolf.stretchBlend += (0f - wolf.stretchBlend) * expSmooth(dt, 5f)
                if (wolf.stateTimer >= wolf.stateDuration) {
                    wolf.stateTimer = 0f
                    if (wolf.visitWillCurl) {
                        wolf.visitWillCurl = false
                        wolf.state = WolfState.CURLING_DOWN
                        wolf.stateDuration = 1.85f
                    } else {
                        wolf.state = WolfState.DEPARTING
                        wolf.stateDuration = 14f
                    }
                }
            }
            WolfState.DEPARTING -> {
                wolf.sitBlend += (0f - wolf.sitBlend) * expSmooth(dt, 4.2f)
                wolf.curlBlend += (0f - wolf.curlBlend) * expSmooth(dt, 4.2f)
                wolf.stretchBlend += (0f - wolf.stretchBlend) * expSmooth(dt, 5.0f)
                if (wolf.stateTimer > 0.80f) {
                    val exitDir = if (wolf.fromLeft) -1 else 1
                    wolf.facing = exitDir
                    wolf.walkSpeed += (24.5f - wolf.walkSpeed) * expSmooth(dt, 3.2f)
                    wolf.x += exitDir * wolf.walkSpeed * dt
                    wolf.y = wolfGroundY(wolf.x)
                    wolf.walkPhase += dt * (wolf.walkSpeed * 0.22f)
                    if (wolf.x < -44f || wolf.x > worldW + 44f) {
                        wolf.active = false
                        wolf.state = WolfState.AWAY
                        wolf.walkSpeed = 0f
                        wolfAwayTimer = randFloat(28.0f, 62.0f)
                    }
                }
            }
            WolfState.AWAY -> Unit
        }
    }
}
