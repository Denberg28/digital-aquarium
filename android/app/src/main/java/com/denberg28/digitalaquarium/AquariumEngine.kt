package com.denberg28.digitalaquarium

import kotlin.math.abs
import kotlin.math.asin
import kotlin.math.atan2
import kotlin.math.cos
import kotlin.math.exp
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sin
import kotlin.math.tanh

// Simulation — Fish AI state machine
enum class FishState {
    CRUISE,
    PAUSE,
    SEEK_FOOD,
    STARTLED,
    SOCIAL_FOLLOW,
    SURFACE_KISS,
    CAROUSELING,
}

enum class SwimPace {
    SLOW,
    AVERAGE,
    FAST,
}

enum class BabyStage {
    NONE,
    HATCHLING,
    JUVENILE,
    DEPARTING,
}

enum class ShellKind {
    SCALLOP,
    SPIRAL,
    CLAM,
}

// Simulation — Occasional mid-water living aquarium guests
enum class VisitorKind {
    MINNOW,      // Small graceful schooling minnows (2-3)
    MOON_JELLY,  // Pulsing lavender jellyfish gliding in rhythmic bursts
    SEAHORSE,    // Upright curled-tail golden seahorse bobbing & pausing near flora
    MANTA_RAY,   // Serene wide-winged aqua manta ray sweeping overhead
    TURTLE,      // Calm emerald geometric sea turtle paddling smoothly across
}

// Simulation — Occasional floor & glass cleaners
enum class CrawlerKind {
    JANITOR_FISH, // Armored Pleco / algae-eater grazing substrate, nibbling pellets & climbing glass walls
    CRAB,         // Cute coral sideways-scuttling mini crab
    SHRIMP,       // Delicate golden glass cleaner shrimp
}

class FishEntity {
    var active: Boolean = false
    var species: SpeciesId = SpeciesId.NEON_DRIFT
    var state: FishState = FishState.CRUISE
    var pace: SwimPace = SwimPace.AVERAGE
    var x: Float = 240f
    var y: Float = 160f
    var vx: Float = 22f
    var vy: Float = 0f
    var targetX: Float = 320f
    var targetY: Float = 160f
    var facing: Int = 1
    var facingScale: Float = 1f     // Continuous -1..+1 velocity-coupled 3D horizontal turn foreshortening
    var turnBend: Float = 0f        // Natural spine C-curve through curved turn apexes
    var turnCooldown: Float = 0f    // Legacy dwell guard retained for API compatibility
    var glidePhase: Float = 0f      // Biological tail-beat burst-and-glide propulsion phase
    var flowPhase: Float = 0f       // Continuous harmonic figure-8 ribbon phase (Reel-style flowing motion)
    var flowRate: Float = 0.34f     // Smooth angular cruise velocity along harmonic flow ribbon
    var flowHarmonic: Float = 0.72f // Secondary vertical harmonic ratio for organic non-repeating S-curves
    var flowCenterX: Float = 240f
    var flowCenterY: Float = 160f
    var flowTargetCenterX: Float = 240f
    var flowTargetCenterY: Float = 160f
    var flowAmpX: Float = 110f
    var flowAmpY: Float = 42f
    var flowTargetAmpX: Float = 110f
    var flowTargetAmpY: Float = 42f
    var flowDriftTimer: Float = 9f
    var pitch: Float = 0f
    var hunger: Float = 0.55f
    var swimPhase: Float = 0f
    var stateTimer: Float = 2f
    var paceTimer: Float = 4f
    var paceMult: Float = 1f
    var bubbleTimer: Float = 5f
    var carouselAngle: Float = 0f
    var glowBoost: Float = 0f
    var speedFactor: Float = 1f
    var targetPellet: Int = -1
    var companionIdx: Int = -1
}

class BabyFishEntity {
    var active: Boolean = false
    var stage: BabyStage = BabyStage.NONE
    var colorIndex: Int = 0
    var x: Float = 240f
    var y: Float = 160f
    var vx: Float = 18f
    var vy: Float = 0f
    var targetX: Float = 260f
    var targetY: Float = 160f
    var facing: Int = 1
    var facingScale: Float = 1f
    var turnBend: Float = 0f
    var turnCooldown: Float = 0f
    var departDir: Int = 1
    var pitch: Float = 0f
    var ageSec: Float = 0f
    var scale: Float = 0.36f
    var swimPhase: Float = 0f
    var glowBoost: Float = 0f
}

// Simulation — Floating glass bottle carrying a random soul-safe letter or doodle art on the water surface
class BottleEntity {
    var active: Boolean = false
    var x: Float = -30f
    var y: Float = 24f
    var vx: Float = 9f
    var dir: Int = 1
    var tiltRad: Float = 0f
    var bobPhase: Float = 0f
    var glowPhase: Float = 0f
}

class ShellEntity {
    var active: Boolean = false
    var kind: ShellKind = ShellKind.SCALLOP
    var colorIndex: Int = 0
    var x: Float = 120f
    var y: Float = 298f
    var vx: Float = 0f
    var tilt: Float = 0f
    var life: Float = 1f
    var maxAge: Float = 65f
    var age: Float = 0f
    var size: Float = 7f
}

class VisitorEntity {
    var active: Boolean = false
    var kind: VisitorKind = VisitorKind.MINNOW
    var x: Float = 0f
    var y: Float = 120f
    var vx: Float = 32f
    var vy: Float = 0f
    var baseY: Float = 120f
    var phase: Float = 0f
    var bobAmp: Float = 6f
    var pauseTimer: Float = 0f
    var facing: Int = 1
}

class CrawlerEntity {
    var active: Boolean = false
    var kind: CrawlerKind = CrawlerKind.JANITOR_FISH
    var x: Float = 0f
    var y: Float = 294f
    var vx: Float = 18f
    var phase: Float = 0f
    var pauseTimer: Float = 0f
    var boostTimer: Float = 0f
    var dir: Int = 1
    var floorPitch: Float = 0f
    // Janitor fish glass-wall cleaning state (0 = floor, 1 = climbing up glass, 2 = descending glass)
    var wallMode: Int = 0
    var wallSide: Int = 1       // -1 left glass, +1 right glass
    var wallPeakY: Float = 120f
    var hasClimbedWall: Boolean = false
    var bubbleCooldown: Float = 1.4f
}

// Simulation — Verified 2D transform for Janitor Fish so nose leads motion and flat suction belly hugs floor/glass
data class JanitorTransform(
    val rotateDeg: Float,
    val scaleX: Float,
    val scaleY: Float,
)

class PelletEntity {
    var active: Boolean = false
    var onFloor: Boolean = false
    var x: Float = 0f
    var y: Float = 0f
    var vx: Float = 0f
    var vy: Float = 0f
    var driftPhase: Float = 0f
    var floorAge: Float = 0f
    var radius: Float = 3f
}

class BubbleEntity {
    var active: Boolean = false
    var x: Float = 0f
    var y: Float = 0f
    var vy: Float = -28f
    var wobblePhase: Float = 0f
    var radius: Float = 3f
}

class RippleEntity {
    var active: Boolean = false
    var isFeedSplash: Boolean = false
    var x: Float = 0f
    var y: Float = 0f
    var radius: Float = 4f
    var maxRadius: Float = 28f
    var age: Float = 0f
    var duration: Float = 0.65f
}

class SeaweedEntity {
    var baseX: Float = 80f
    var height: Float = 64f
    var phaseOffset: Float = 0f
    var swaySpeed: Float = 1.1f
    var swayAmp: Float = 7f
    var segments: Int = 6
}

class MoteEntity {
    var x: Float = 100f
    var y: Float = 120f
    var speed: Float = 5f
    var phase: Float = 0f
    var bright: Boolean = true
}

// Simulation — Random nocturnal bioluminescent firefly drifting softly across sky and water
class FireflyEntity {
    var active: Boolean = false
    var warmGold: Boolean = true
    var x: Float = 240f
    var y: Float = 90f
    var vx: Float = 4f
    var vy: Float = -1.5f
    var age: Float = 0f
    var lifetime: Float = 10f
    var blinkPhase: Float = 0f
    var blinkSpeed: Float = 2f
    var radius: Float = 2.0f
}

// Simulation — Pure-Kotlin high-DPI adaptive aquarium engine (zero per-frame heap allocations)
class AquariumEngine(seed: Int = 0x51A92026) {

    companion object {
        const val MAX_FISH = 2
        const val MAX_PELLETS = 24
        const val MAX_BUBBLES = 32
        const val MAX_RIPPLES = 8
        const val MAX_SEAWEED = 5
        const val MAX_VISITORS = 3
        const val MAX_SHELLS = 5
        const val MAX_MOTES = 14
        const val MAX_FIREFLIES = 14

        const val FISH_PERSONAL_SPACE_U = 30f
        const val FISH_EAT_RADIUS_U = 19f
        const val FISH_SCARE_RADIUS_U = 88f
        const val PELLET_FLOOR_TTL_SEC = 5.5f
        const val TANK_BANNER_HOLD_SEC = 1.9f
        const val TANK_BANNER_FADE_SEC = 0.70f
    }

    var worldW: Float = 480f
        private set
    var worldH: Float = 320f
        private set
    var waterSurfaceY: Float = 22f
        private set
    var activeTank: TankBiomeId = TankBiomeId.IWAGUMI_NATURE
        private set
    var customPair: Boolean = false
        private set
    var elapsedSec: Float = 0f
        private set
    var totalFeeds: Int = 0
        private set
    var pelletsEaten: Int = 0
        private set

    var floorCurrent: Float = 0.14f
        private set
    private var floorCurrentTarget: Float = 0.24f
    private var currentTimer: Float = 18f
    private var tankBannerTimer: Float = 0f

    val fishes: Array<FishEntity> = Array(MAX_FISH) { FishEntity() }
    val baby: BabyFishEntity = BabyFishEntity()
    val shells: Array<ShellEntity> = Array(MAX_SHELLS) { ShellEntity() }
    val visitors: Array<VisitorEntity> = Array(MAX_VISITORS) { VisitorEntity() }
    val crawler: CrawlerEntity = CrawlerEntity()
    val pellets: Array<PelletEntity> = Array(MAX_PELLETS) { PelletEntity() }
    val bubbles: Array<BubbleEntity> = Array(MAX_BUBBLES) { BubbleEntity() }
    val ripples: Array<RippleEntity> = Array(MAX_RIPPLES) { RippleEntity() }
    val seaweeds: Array<SeaweedEntity> = Array(MAX_SEAWEED) { SeaweedEntity() }
    val motes: Array<MoteEntity> = Array(MAX_MOTES) { MoteEntity() }
    val fireflies: Array<FireflyEntity> = Array(MAX_FIREFLIES) { FireflyEntity() }
    val bottle: BottleEntity = BottleEntity()

    private var rngState: Int = if (seed == 0) 0x51A92026 else seed
    private var ambientBubbleTimer: Float = 1.1f
    private var diffuserBubbleTimer: Float = 0.28f
    private var socialCooldownTimer: Float = 14f
    private var surfaceKissTimer: Float = 11f
    private var babyCooldownTimer: Float = 36f
    private var babyColorCursor: Int = 0
    // Lively natural cadence for occasional guests (jellyfish, seahorse, turtle, minnows, manta) & cleaners (janitor fish, crab, shrimp)
    private var visitorCooldownTimer: Float = 12f
    private var crawlerCooldownTimer: Float = 18f
    private var bottleCooldownTimer: Float = 8.5f
    private var fireflyWaveTimer: Float = 2.4f
    private var strayFireflyTimer: Float = 6.5f
    private var lastVisitorKindIdx: Int = -1
    private var lastCrawlerKindIdx: Int = -1
    private var shellRespawnTimer: Float = 14f

    init {
        reset(TankBiomeId.IWAGUMI_NATURE, null, null)
    }

    private fun nextRandU32(): Long {
        var x = rngState
        x = x xor (x shl 13)
        x = x xor (x ushr 17)
        x = x xor (x shl 5)
        rngState = x
        return x.toLong() and 0xFFFFFFFFL
    }

    private fun randFloat(lo: Float, hi: Float): Float {
        val u = nextRandU32().toDouble() / 4294967295.0
        return lo + (hi - lo) * u.toFloat()
    }

    private fun randInt(lo: Int, hi: Int): Int {
        if (hi <= lo) return lo
        val span = (hi - lo + 1).toLong()
        return lo + (nextRandU32() % span).toInt()
    }

    fun reseed(newSeed: Int) {
        rngState = if (newSeed == 0) 0x51A92026 else newSeed
    }

    fun floorY(xU: Float): Float = AquariumCatalog.floorSurfaceY(xU, worldW, worldH, activeTank)

    // Live multi-harmonic water surface wave shared by renderer and floating bottle buoyancy
    fun surfaceWaveY(xU: Float, t: Float = elapsedSec): Float =
        waterSurfaceY +
            sin(xU * 0.022f + t * 1.15f) * 1.45f +
            sin(xU * 0.048f - t * 0.82f) * 0.55f

    fun minSwimY(): Float = waterSurfaceY + 30f
    fun maxSwimY(): Float = (worldH - 58f).coerceAtLeast(minSwimY() + 40f)
    fun feedZoneMaxY(): Float = waterSurfaceY + (worldH - waterSurfaceY) * 0.40f

    fun setWorldSize(newW: Float, newH: Float, newSurfaceY: Float = 22f) {
        if (!newW.isFinite() || !newH.isFinite() || !newSurfaceY.isFinite()) return
        val w = newW.coerceAtLeast(240f)
        val h = newH.coerceAtLeast(240f)
        val sy = newSurfaceY.coerceIn(14f, h * 0.25f)
        if (abs(w - worldW) < 0.5f && abs(h - worldH) < 0.5f && abs(sy - waterSurfaceY) < 0.5f) {
            return
        }
        val sx = w / worldW
        val ry = h / worldH
        worldW = w
        worldH = h
        waterSurfaceY = sy

        val minY = minSwimY()
        val maxY = maxSwimY()
        val marginX = min(48f, worldW * 0.12f)
        for (i in 0 until MAX_FISH) {
            val f = fishes[i]
            if (!f.active) continue
            f.x = (f.x * sx).coerceIn(36f, worldW - 36f)
            f.y = (f.y * ry).coerceIn(minY, maxY)
            f.targetX = (f.targetX * sx).coerceIn(36f, worldW - 36f)
            f.targetY = (f.targetY * ry).coerceIn(minY, maxY)
            f.flowCenterX = (f.flowCenterX * sx).coerceIn(marginX + 24f, (worldW - marginX - 24f).coerceAtLeast(marginX + 24f))
            f.flowTargetCenterX = (f.flowTargetCenterX * sx).coerceIn(marginX + 24f, (worldW - marginX - 24f).coerceAtLeast(marginX + 24f))
            f.flowCenterY = (f.flowCenterY * ry).coerceIn(minY + 18f, (maxY - 18f).coerceAtLeast(minY + 18f))
            f.flowTargetCenterY = (f.flowTargetCenterY * ry).coerceIn(minY + 18f, (maxY - 18f).coerceAtLeast(minY + 18f))
            val maxAmpX = ((worldW - marginX * 2f) * 0.44f).coerceAtLeast(42f)
            val maxAmpY = ((maxY - minY) * 0.34f).coerceAtLeast(22f)
            f.flowAmpX = (f.flowAmpX * sx).coerceIn(38f, maxAmpX)
            f.flowTargetAmpX = (f.flowTargetAmpX * sx).coerceIn(38f, maxAmpX)
            f.flowAmpY = (f.flowAmpY * ry).coerceIn(20f, maxAmpY)
            f.flowTargetAmpY = (f.flowTargetAmpY * ry).coerceIn(20f, maxAmpY)
        }
        if (baby.active) {
            baby.x = (baby.x * sx).coerceIn(28f, worldW - 28f)
            baby.y = (baby.y * ry).coerceIn(minY, maxY)
        }
        for (s in shells) {
            if (!s.active) continue
            s.x = (s.x * sx).coerceIn(24f, worldW - 24f)
            s.y = floorY(s.x) + 4f
        }
        for (m in motes) {
            m.x = (m.x * sx).coerceIn(4f, worldW - 4f)
            m.y = (m.y * ry).coerceIn(waterSurfaceY + 12f, worldH - 36f)
        }
        for (ff in fireflies) {
            if (!ff.active) continue
            ff.x = (ff.x * sx).coerceIn(10f, worldW - 10f)
            ff.y = (ff.y * ry).coerceIn(6f, (worldH - 42f).coerceAtLeast(36f))
        }
        for (v in visitors) {
            if (!v.active) continue
            v.x = (v.x * sx).coerceIn(-40f, worldW + 40f)
            v.baseY = (v.baseY * ry).coerceIn(minY, maxY)
            v.y = (v.y * ry).coerceIn(minY, maxY)
        }
        if (crawler.active) {
            if (crawler.wallMode == 0) {
                crawler.x = (crawler.x * sx).coerceIn(0f, worldW)
                crawler.y = floorY(crawler.x) - 6f
            } else {
                crawler.x = if (crawler.wallSide < 0) 7.5f else worldW - 7.5f
                val maxWallY = (floorY(crawler.x) - 10f).coerceAtLeast(minY + 10f)
                crawler.y = (crawler.y * ry).coerceIn(minY + 6f, maxWallY)
                crawler.wallPeakY = (crawler.wallPeakY * ry).coerceIn(minY + 6f, maxWallY)
            }
        }
        if (bottle.active) {
            bottle.x = (bottle.x * sx).coerceIn(-24f, worldW + 24f)
            bottle.y = surfaceWaveY(bottle.x) + 1.5f
        }
        rebuildSeaweedAnchors()
    }

    fun reset(biome: TankBiomeId, fish1: SpeciesId?, fish2: SpeciesId?) {
        activeTank = biome
        val theme = AquariumCatalog.getTank(biome)
        val sp1 = fish1 ?: theme.speciesA
        val sp2 = fish2 ?: theme.speciesB
        customPair = (sp1 != theme.speciesA || sp2 != theme.speciesB)

        elapsedSec = 0f
        for (p in pellets) p.active = false
        for (b in bubbles) b.active = false
        for (r in ripples) r.active = false
        for (v in visitors) v.active = false
        for (ff in fireflies) ff.active = false
        crawler.active = false
        bottle.active = false
        baby.active = false
        baby.stage = BabyStage.NONE

        configureFish(0, sp1, worldW * 0.36f, lerp(minSwimY(), maxSwimY(), 0.42f), 1)
        configureFish(1, sp2, worldW * 0.64f, lerp(minSwimY(), maxSwimY(), 0.62f), -1)

        rebuildSeaweedAnchors()
        initMotes()
        initShells()
        visitorCooldownTimer = randFloat(10f, 18f)
        crawlerCooldownTimer = randFloat(15f, 24f)
        bottleCooldownTimer = randFloat(7.5f, 12.5f)
        fireflyWaveTimer = randFloat(1.8f, 3.6f)
        strayFireflyTimer = randFloat(4.5f, 9.5f)
        tankBannerTimer = TANK_BANNER_HOLD_SEC + TANK_BANNER_FADE_SEC
    }

    private fun configureFish(slot: Int, species: SpeciesId, x: Float, y: Float, facing: Int) {
        val f = fishes[slot]
        val def = AquariumCatalog.getSpecies(species)
        f.active = true
        f.species = species
        f.state = FishState.CRUISE
        f.pace = SwimPace.AVERAGE
        f.x = x
        f.y = y
        f.facing = facing
        f.facingScale = facing.toFloat()
        f.turnBend = 0f
        f.turnCooldown = 0.6f
        f.glidePhase = slot * 2.1f
        f.vx = def.cruiseSpeed * 0.7f * facing
        f.vy = 0f
        f.pitch = 0f
        f.hunger = if (slot == 0) 0.50f else 0.58f
        f.swimPhase = randFloat(0f, 6.28f)
        f.stateTimer = randFloat(6.5f, 12.5f)
        f.paceTimer = randFloat(4.5f, 9.5f)
        f.paceMult = 1f
        f.bubbleTimer = randFloat(3.5f, 9.0f)
        f.glowBoost = 0.35f
        f.speedFactor = randFloat(0.92f, 1.10f)
        f.targetPellet = -1
        f.companionIdx = -1
        initFlowOrbit(f, slot)
    }

    private fun rebuildSeaweedAnchors() {
        val theme = AquariumCatalog.getTank(activeTank)
        val heightScale = (worldH / 320f).coerceIn(0.85f, 1.8f)
        for (i in 0 until MAX_SEAWEED) {
            val sw = seaweeds[i]
            sw.baseX = theme.floraXFrac[i] * worldW
            sw.height = theme.floraHeightU[i] * heightScale
            sw.phaseOffset = i * 1.15f + randFloat(0f, 0.4f)
            sw.swaySpeed = 0.85f + (i % 3) * 0.22f
            sw.swayAmp = 6.0f + (i % 2) * 2.5f
            sw.segments = 6
        }
    }

    private fun initMotes() {
        val topY = waterSurfaceY + 14f
        val botY = (worldH - 42f).coerceAtLeast(topY + 40f)
        for (i in 0 until MAX_MOTES) {
            val m = motes[i]
            m.x = randFloat(8f, worldW - 8f)
            m.y = randFloat(topY, botY)
            m.speed = randFloat(3.5f, 9.5f)
            m.phase = randFloat(0f, 6.283f)
            m.bright = (i % 2 == 0)
        }
    }

    private fun initShells() {
        val slots = floatArrayOf(0.24f, 0.40f, 0.58f, 0.74f)
        for (i in 0 until MAX_SHELLS) {
            val s = shells[i]
            if (i < slots.size) {
                s.active = true
                s.kind = ShellKind.entries[i % ShellKind.entries.size]
                s.colorIndex = i % AquariumCatalog.shellColors.size
                s.x = (slots[i] + randFloat(-0.03f, 0.03f)) * worldW
                s.y = floorY(s.x) + 4f
                s.vx = 0f
                s.tilt = randFloat(-0.18f, 0.18f)
                s.life = 1f
                s.age = randFloat(4f, 22f)
                s.maxAge = randFloat(68f, 118f)
                s.size = randFloat(6.2f, 8.8f)
            } else {
                s.active = false
            }
        }
    }

    fun selectTank(biome: TankBiomeId, preserveCustomFish: Boolean = false) {
        activeTank = biome
        val theme = AquariumCatalog.getTank(biome)
        if (!preserveCustomFish) {
            customPair = false
            applySpeciesToSlot(0, theme.speciesA)
            applySpeciesToSlot(1, theme.speciesB)
        }
        rebuildSeaweedAnchors()
        for (s in shells) {
            if (s.active) s.y = floorY(s.x) + 4f
        }
        if (crawler.active && crawler.wallMode == 0) {
            crawler.y = floorY(crawler.x) - 6f
        }
        for (p in pellets) {
            if (p.active && p.onFloor) p.y = floorY(p.x) - p.radius
        }
        for (ff in fireflies) ff.active = false
        fireflyWaveTimer = randFloat(1.5f, 3.0f)
        strayFireflyTimer = randFloat(4.5f, 9.0f)
        tankBannerTimer = TANK_BANNER_HOLD_SEC + TANK_BANNER_FADE_SEC
    }

    fun switchTankDelta(delta: Int, preserveCustomFish: Boolean = false) {
        val next = TankBiomeId.fromId(activeTank.id + delta)
        selectTank(next, preserveCustomFish)
    }

    fun setFishSpecies(slot: Int, species: SpeciesId) {
        if (slot !in 0 until MAX_FISH) return
        applySpeciesToSlot(slot, species)
        val theme = AquariumCatalog.getTank(activeTank)
        customPair = (fishes[0].species != theme.speciesA || fishes[1].species != theme.speciesB)
    }

    fun useNativePair() {
        val theme = AquariumCatalog.getTank(activeTank)
        customPair = false
        applySpeciesToSlot(0, theme.speciesA)
        applySpeciesToSlot(1, theme.speciesB)
    }

    // Simulation — Mix a fresh random environment (different from current) and two distinct random fish breeds
    fun randomizeMix() {
        val biomes = TankBiomeId.entries
        val currentBiomeIdx = activeTank.ordinal
        val biomeOffset = randInt(1, biomes.size - 1)
        val nextBiome = biomes[(currentBiomeIdx + biomeOffset) % biomes.size]

        val species = SpeciesId.entries
        val idx1 = randInt(0, species.size - 1)
        val offset2 = randInt(1, species.size - 1)
        val idx2 = (idx1 + offset2) % species.size
        val nextFish1 = species[idx1]
        val nextFish2 = species[idx2]

        selectTank(nextBiome, preserveCustomFish = true)
        applySpeciesToSlot(0, nextFish1)
        applySpeciesToSlot(1, nextFish2)
        val theme = AquariumCatalog.getTank(nextBiome)
        customPair = (nextFish1 != theme.speciesA || nextFish2 != theme.speciesB)
    }

    private fun applySpeciesToSlot(slot: Int, species: SpeciesId) {
        val f = fishes[slot]
        f.active = true
        f.species = species
        f.glowBoost = 0.70f
        f.state = FishState.CRUISE
        f.targetPellet = -1
        reanchorFlowToCurrentPosition(f, slot)
    }

    fun dropFoodAt(xU: Float) {
        if (!xU.isFinite()) return
        val clampedX = xU.coerceIn(28f, worldW - 28f)
        val count = randInt(3, 5)
        var spawned = 0
        for (i in 0 until MAX_PELLETS) {
            if (spawned >= count) break
            val p = pellets[i]
            if (p.active) continue
            p.active = true
            p.onFloor = false
            p.x = (clampedX + randFloat(-11f, 11f)).coerceIn(18f, worldW - 18f)
            p.y = waterSurfaceY + randFloat(2f, 8f)
            p.vx = randFloat(-5f, 5f)
            p.vy = randFloat(24f, 38f)
            p.driftPhase = randFloat(0f, 6.283f)
            p.floorAge = 0f
            p.radius = randFloat(2.4f, 3.6f)
            spawned++
        }
        spawnRipple(clampedX, waterSurfaceY + 1f, 30f, true)
        totalFeeds++
    }

    fun triggerRippleAt(xU: Float, yU: Float) {
        if (!xU.isFinite() || !yU.isFinite()) return
        val cx = xU.coerceIn(16f, worldW - 16f)
        val cy = yU.coerceIn(waterSurfaceY + 8f, worldH - 22f)
        spawnRipple(cx, cy, 34f, false)

        for (i in 0 until MAX_FISH) {
            val f = fishes[i]
            if (!f.active) continue
            val d = hypot(f.x - cx, f.y - cy)
            if (d < FISH_SCARE_RADIUS_U && f.state != FishState.SEEK_FOOD) {
                f.state = FishState.STARTLED
                f.stateTimer = randFloat(0.9f, 1.5f)
                val awayDir = if (f.x >= cx) 1f else -1f
                f.targetX = (f.x + awayDir * randFloat(70f, 120f)).coerceIn(48f, worldW - 48f)
                f.targetY = (f.y + (if (f.y < cy) -28f else 22f)).coerceIn(minSwimY(), maxSwimY())
            }
        }
        if (crawler.active && crawler.wallMode == 0 && hypot(crawler.x - cx, crawler.y - cy) < 92f) {
            crawler.boostTimer = 1.6f
            crawler.pauseTimer = 0f
            crawler.dir = if (crawler.x >= cx) 1 else -1
        }
        for (s in shells) {
            if (!s.active) continue
            if (hypot(s.x - cx, s.y - cy) < 70f) {
                s.vx += (if (s.x >= cx) 1f else -1f) * 8.5f
            }
        }
    }

    fun clearBanner() {
        tankBannerTimer = 0f
    }

    fun tankBannerAlpha(): Float {
        if (tankBannerTimer <= 0f) return 0f
        if (tankBannerTimer >= TANK_BANNER_FADE_SEC) return 1f
        return (tankBannerTimer / TANK_BANNER_FADE_SEC).coerceIn(0f, 1f)
    }

    // Programmatic triggers (used by unit tests & natural couple dynamics)
    fun triggerReunionCarousel() {
        val f0 = fishes[0]
        val f1 = fishes[1]
        if (!f0.active || !f1.active) return
        val dur = randFloat(4.5f, 6.5f)
        val ang = atan2(f1.y - f0.y, f1.x - f0.x)
        f0.state = FishState.CAROUSELING
        f0.companionIdx = 1
        f0.stateTimer = dur
        f0.carouselAngle = ang + Math.PI.toFloat()
        f0.glowBoost = 0.72f
        f1.state = FishState.CAROUSELING
        f1.companionIdx = 0
        f1.stateTimer = dur
        f1.carouselAngle = ang
        f1.glowBoost = 0.72f
    }

    fun triggerSurfaceKiss() {
        val idx = randInt(0, MAX_FISH - 1)
        val f = fishes[idx]
        if (!f.active) return
        f.state = FishState.SURFACE_KISS
        f.targetX = f.x.coerceIn(64f, worldW - 64f)
        f.targetY = waterSurfaceY + 7f
        f.stateTimer = 4.5f
    }

    fun tryOpenBottleAt(xU: Float, yU: Float): Boolean {
        if (!bottle.active || !xU.isFinite() || !yU.isFinite()) return false
        val d = hypot(xU - bottle.x, yU - bottle.y)
        if (d > 38f) return false
        spawnRipple(bottle.x, waterSurfaceY + 1f, 36f, true)
        spawnBubble(bottle.x - 4f, waterSurfaceY + 8f, 2.5f)
        spawnBubble(bottle.x + 3f, waterSurfaceY + 11f, 1.9f)
        spawnBubble(bottle.x, waterSurfaceY + 14f, 2.2f)
        bottle.active = false
        bottleCooldownTimer = randFloat(26f, 48f)
        return true
    }

    fun triggerBottleNow() = spawnBottle()

    fun triggerBabyNow() = spawnBabyFish()

    fun triggerVisitor(kind: VisitorKind) = spawnVisitor(kind)

    fun triggerCrawler(kind: CrawlerKind) = spawnCrawler(kind)

    fun triggerFireflies(count: Int = 0): Int {
        val target = if (count > 0) min(count, MAX_FIREFLIES) else randInt(5, MAX_FIREFLIES)
        var spawned = 0
        for (i in 0 until target) {
            if (spawnFirefly()) spawned++
        }
        return spawned
    }

    private fun spawnFirefly(): Boolean {
        for (ff in fireflies) {
            if (ff.active) continue
            ff.active = true
            ff.warmGold = randFloat(0f, 1f) < 0.72f
            ff.radius = randFloat(1.5f, 2.4f)
            ff.x = randFloat(18f, (worldW - 18f).coerceAtLeast(24f))
            ff.y = randFloat(8f, (worldH - 44f).coerceAtLeast(36f))
            var vx = randFloat(-7.5f, 7.5f)
            if (abs(vx) < 2.2f) vx = if (vx >= 0f) 2.5f else -2.5f
            ff.vx = vx
            ff.vy = randFloat(-3.2f, 2.2f)
            ff.age = 0f
            ff.lifetime = randFloat(6.5f, 14.0f)
            ff.blinkPhase = randFloat(0f, 6.283f)
            ff.blinkSpeed = randFloat(1.4f, 2.8f)
            return true
        }
        return false
    }

    fun update(dtRawSec: Float) {
        if (!dtRawSec.isFinite() || dtRawSec <= 0f) return
        val dt = dtRawSec.coerceIn(0.001f, 0.05f)
        elapsedSec += dt
        if (tankBannerTimer > 0f) tankBannerTimer = max(0f, tankBannerTimer - dt)

        updateFloorCurrent(dt)
        updateMotes(dt)
        updateFireflies(dt)
        updatePellets(dt)
        updateAmbientBubbles(dt)
        updateBubbles(dt)
        updateRipples(dt)
        updateBottle(dt)
        updateCoupleDynamics(dt)
        updateFishes(dt)
        updateBabyFish(dt)
        updateShells(dt)
        updateVisitors(dt)
        updateCrawler(dt)
    }

    private fun updateFireflies(dt: Float) {
        val nocturnalWorld = activeTank == TankBiomeId.MIDNIGHT_PIER ||
            activeTank == TankBiomeId.TORII_SHRINE ||
            activeTank == TankBiomeId.SUNKEN_RUINS ||
            activeTank == TankBiomeId.COASTAL_CLIFFS ||
            activeTank == TankBiomeId.ZEN_KOI_POND ||
            activeTank == TankBiomeId.BAMBOO_SANCTUARY
        val cadenceMult = if (nocturnalWorld) 0.72f else 1.0f

        fireflyWaveTimer -= dt
        if (fireflyWaveTimer <= 0f) {
            fireflyWaveTimer = randFloat(16f, 34f) * cadenceMult
            triggerFireflies(randInt(5, MAX_FIREFLIES))
        }

        strayFireflyTimer -= dt
        if (strayFireflyTimer <= 0f) {
            strayFireflyTimer = randFloat(5.5f, 13.5f) * cadenceMult
            var activeCount = 0
            for (ff in fireflies) if (ff.active) activeCount++
            if (activeCount < 4) spawnFirefly()
        }

        val maxY = (worldH - 38f).coerceAtLeast(36f)
        for (ff in fireflies) {
            if (!ff.active) continue
            ff.age += dt
            if (ff.age >= ff.lifetime) {
                ff.active = false
                continue
            }
            ff.blinkPhase += dt * ff.blinkSpeed
            if (ff.blinkPhase > 6.2831855f) ff.blinkPhase -= 6.2831855f

            val swayX = sin(ff.blinkPhase * 0.75f + ff.age * 0.45f) * 3.4f
            val swayY = cos(ff.blinkPhase * 0.65f + ff.age * 0.55f) * 2.8f
            ff.x += (ff.vx + swayX + floorCurrent * 2.5f) * dt
            ff.y += (ff.vy + swayY) * dt

            if (ff.x < 10f) {
                ff.x = 10f
                ff.vx = abs(ff.vx)
            } else if (ff.x > worldW - 10f) {
                ff.x = worldW - 10f
                ff.vx = -abs(ff.vx)
            }
            if (ff.y < 6f) {
                ff.y = 6f
                ff.vy = abs(ff.vy)
            } else if (ff.y > maxY) {
                ff.y = maxY
                ff.vy = -abs(ff.vy)
            }
        }
    }

    private fun spawnBottle() {
        val fromLeft = randInt(0, 1) == 0
        bottle.active = true
        bottle.dir = if (fromLeft) 1 else -1
        bottle.x = if (fromLeft) -22f else worldW + 22f
        bottle.vx = randFloat(7.5f, 11.2f) * bottle.dir
        bottle.bobPhase = randFloat(0f, 6.283f)
        bottle.glowPhase = randFloat(0f, 6.283f)
        bottle.y = surfaceWaveY(bottle.x) + 1.5f
        bottle.tiltRad = -0.18f * bottle.dir
    }

    private fun updateBottle(dt: Float) {
        if (!bottle.active) {
            bottleCooldownTimer -= dt
            if (bottleCooldownTimer <= 0f) {
                spawnBottle()
            }
            return
        }
        bottle.bobPhase += dt * 1.85f
        bottle.glowPhase += dt * 1.4f
        val breezeDrift = floorCurrent * 2.2f
        bottle.x += (bottle.vx + breezeDrift) * dt
        val waveY = surfaceWaveY(bottle.x)
        bottle.y = waveY + 1.8f + sin(bottle.bobPhase) * 1.15f
        val slope = (surfaceWaveY(bottle.x + 7f) - surfaceWaveY(bottle.x - 7f)) / 14f
        val targetTilt = (atan2(slope, 1f) + sin(bottle.bobPhase * 0.85f) * 0.14f - 0.12f * bottle.dir)
            .coerceIn(-0.48f, 0.48f)
        bottle.tiltRad += (targetTilt - bottle.tiltRad) * min(1f, dt * 4.5f)

        if ((bottle.dir > 0 && bottle.x > worldW + 36f) || (bottle.dir < 0 && bottle.x < -36f)) {
            bottle.active = false
            bottleCooldownTimer = randFloat(28f, 54f)
        }
    }

    private fun updateFloorCurrent(dt: Float) {
        currentTimer -= dt
        if (currentTimer <= 0f) {
            currentTimer = randFloat(14f, 30f)
            val roll = randInt(0, 99)
            floorCurrentTarget = when {
                roll < 28 -> randFloat(-0.20f, 0.20f)
                roll < 64 -> randFloat(0.28f, 0.78f)
                else -> randFloat(-0.78f, -0.28f)
            }
        }
        floorCurrent += (floorCurrentTarget - floorCurrent) * min(1f, dt * 0.45f)
    }

    private fun updateMotes(dt: Float) {
        val topY = waterSurfaceY + 12f
        val botY = (worldH - 38f).coerceAtLeast(topY + 30f)
        for (m in motes) {
            m.phase += dt * 1.15f
            m.x += (floorCurrent * 10.5f + m.speed * 0.45f) * dt
            m.y += sin(m.phase) * 2.4f * dt
            if (m.x > worldW + 4f) {
                m.x = -4f
                m.y = randFloat(topY, botY)
            } else if (m.x < -4f) {
                m.x = worldW + 4f
                m.y = randFloat(topY, botY)
            }
            m.y = m.y.coerceIn(topY, botY)
        }
    }

    private fun updatePellets(dt: Float) {
        for (p in pellets) {
            if (!p.active) continue
            if (!p.onFloor) {
                p.driftPhase += dt * 2.4f
                p.x += (p.vx + sin(p.driftPhase) * 8f + floorCurrent * 7f) * dt
                p.vx *= max(0f, 1f - dt * 1.8f)
                p.y += p.vy * dt
                p.x = p.x.coerceIn(14f, worldW - 14f)
                val fy = floorY(p.x) - p.radius
                if (p.y >= fy) {
                    p.y = fy
                    p.onFloor = true
                    p.floorAge = 0f
                }
            } else {
                p.floorAge += dt
                if (p.floorAge >= PELLET_FLOOR_TTL_SEC) {
                    p.active = false
                }
            }
        }
    }

    private fun updateAmbientBubbles(dt: Float) {
        val theme = AquariumCatalog.getTank(activeTank)
        ambientBubbleTimer -= dt
        if (ambientBubbleTimer <= 0f) {
            ambientBubbleTimer = randFloat(0.95f, 2.5f)
            val vx = theme.ventXFrac[randInt(0, theme.ventXFrac.lastIndex)] * worldW
            spawnBubble(vx + randFloat(-6f, 6f), floorY(vx) - 6f, randFloat(2.1f, 4.0f))
        }
        diffuserBubbleTimer -= dt
        if (diffuserBubbleTimer <= 0f) {
            if (activeTank == TankBiomeId.IWAGUMI_NATURE) {
                diffuserBubbleTimer = randFloat(0.28f, 0.62f)
                val dx = 0.05f * worldW
                spawnBubble(dx + randFloat(-3f, 3f), floorY(dx) - 14f, randFloat(1.4f, 2.2f))
            } else if (activeTank == TankBiomeId.ABYSSAL_TRENCH) {
                diffuserBubbleTimer = randFloat(0.36f, 0.78f)
                val dx = (if (randInt(0, 1) == 0) 0.217f else 0.779f) * worldW
                spawnBubble(dx + randFloat(-4f, 4f), floorY(dx) - 26f, randFloat(1.8f, 3.0f))
            } else {
                diffuserBubbleTimer = 1.4f
            }
        }
    }

    private fun spawnBubble(x: Float, y: Float, radius: Float) {
        for (b in bubbles) {
            if (b.active) continue
            b.active = true
            b.x = x.coerceIn(10f, worldW - 10f)
            b.y = y
            b.vy = -randFloat(22f, 44f)
            b.wobblePhase = randFloat(0f, 6.283f)
            b.radius = radius
            return
        }
    }

    private fun updateBubbles(dt: Float) {
        for (b in bubbles) {
            if (!b.active) continue
            b.wobblePhase += dt * 3.1f
            b.x += (sin(b.wobblePhase) * 9.5f + floorCurrent * 4.5f) * dt
            b.y += b.vy * dt
            if (b.y <= waterSurfaceY + 2f) {
                b.active = false
            }
        }
    }

    private fun spawnRipple(x: Float, y: Float, maxR: Float, isFeed: Boolean) {
        for (r in ripples) {
            if (r.active) continue
            r.active = true
            r.isFeedSplash = isFeed
            r.x = x
            r.y = y
            r.radius = 4f
            r.maxRadius = maxR
            r.age = 0f
            r.duration = 0.68f
            return
        }
    }

    private fun updateRipples(dt: Float) {
        for (r in ripples) {
            if (!r.active) continue
            r.age += dt
            if (r.age >= r.duration) {
                r.active = false
            } else {
                val u = r.age / r.duration
                r.radius = 4f + (r.maxRadius - 4f) * (1f - (1f - u) * (1f - u))
            }
        }
    }

    private fun updateCoupleDynamics(dt: Float) {
        val f0 = fishes[0]
        val f1 = fishes[1]
        if (!f0.active || !f1.active) return

        socialCooldownTimer -= dt
        if (socialCooldownTimer <= 0f) {
            socialCooldownTimer = randFloat(18f, 36f)
            val bothFree = (f0.state == FishState.CRUISE || f0.state == FishState.PAUSE) &&
                (f1.state == FishState.CRUISE || f1.state == FishState.PAUSE)
            if (bothFree) {
                if (randInt(0, 99) < 55) {
                    triggerReunionCarousel()
                } else {
                    val follower = if (randInt(0, 1) == 0) 1 else 0
                    val leader = 1 - follower
                    fishes[follower].state = FishState.SOCIAL_FOLLOW
                    fishes[follower].companionIdx = leader
                    fishes[follower].stateTimer = randFloat(3.8f, 6.2f)
                    fishes[follower].glowBoost = 0.45f
                }
            }
        }

        surfaceKissTimer -= dt
        if (surfaceKissTimer <= 0f) {
            surfaceKissTimer = randFloat(16f, 34f)
            val idx = randInt(0, MAX_FISH - 1)
            val f = fishes[idx]
            if (f.state == FishState.CRUISE || f.state == FishState.PAUSE) {
                f.state = FishState.SURFACE_KISS
                f.targetX = (f.x + f.facing * randFloat(24f, 48f)).coerceIn(64f, worldW - 64f)
                f.targetY = waterSurfaceY + 7f
                f.stateTimer = 4.5f
            }
        }
    }

    // Simulation — Frame-rate independent exponential smoothing factor (identical silkiness at 30/60/90/120 FPS)
    private fun expSmooth(dt: Float, rate: Float): Float =
        (1f - exp((-dt * rate).toDouble()).toFloat()).coerceIn(0f, 1f)

    // Simulation — Initialize Reel-inspired continuous harmonic figure-8 flow ribbon for a fish slot
    private fun initFlowOrbit(f: FishEntity, slot: Int) {
        val def = AquariumCatalog.getSpecies(f.species)
        val marginX = min(48f, worldW * 0.12f)
        val spMinY = lerp(minSwimY(), maxSwimY(), def.minDepthFrac)
        val spMaxY = lerp(minSwimY(), maxSwimY(), def.maxDepthFrac)
        val usableW = (worldW - marginX * 2f).coerceAtLeast(100f)
        val usableH = (spMaxY - spMinY).coerceAtLeast(44f)

        f.flowCenterX = worldW * (if (slot == 0) 0.49f else 0.51f)
        f.flowCenterY = lerp(spMinY, spMaxY, if (slot == 0) 0.42f else 0.58f)
        f.flowAmpX = (usableW * randFloat(0.36f, 0.44f)).coerceAtLeast(48f)
        f.flowAmpY = (usableH * randFloat(0.28f, 0.36f)).coerceAtLeast(22f)
        f.flowHarmonic = randFloat(0.68f, 0.80f)
        // Angular rate scaled so peak horizontal cruise speed aligns naturally with species cruiseSpeed
        f.flowRate = ((def.cruiseSpeed * 0.92f) / f.flowAmpX.coerceAtLeast(60f)).coerceIn(0.24f, 0.50f)
        f.flowPhase = if (slot == 0) randFloat(0.15f, 0.75f) else randFloat(3.05f, 3.75f)
        f.flowTargetCenterX = f.flowCenterX
        f.flowTargetCenterY = f.flowCenterY
        f.flowTargetAmpX = f.flowAmpX
        f.flowTargetAmpY = f.flowAmpY
        f.flowDriftTimer = randFloat(9f, 16f)

        // Align initial target & smooth velocity tangent so the very first frame glides effortlessly
        val ang = f.flowPhase
        f.targetX = (f.flowCenterX + sin(ang) * f.flowAmpX).coerceIn(marginX, worldW - marginX)
        f.targetY = (f.flowCenterY + sin(ang * 2f) * f.flowAmpY * 0.48f + cos(ang * f.flowHarmonic) * f.flowAmpY * 0.52f)
            .coerceIn(spMinY, spMaxY)
        val rvx = cos(ang) * f.flowAmpX * f.flowRate
        f.vx = rvx
        f.facing = if (rvx >= 0f) 1 else -1
        f.facingScale = tanh((rvx / 13.5f).toDouble()).toFloat()
    }

    // Simulation — Gently evolve harmonic ribbon center & sweep across landmarks so cruising stays organic & alive
    private fun pickNewFlowGoal(f: FishEntity, slot: Int) {
        val theme = AquariumCatalog.getTank(activeTank)
        val def = AquariumCatalog.getSpecies(f.species)
        val marginX = min(48f, worldW * 0.12f)
        val spMinY = lerp(minSwimY(), maxSwimY(), def.minDepthFrac)
        val spMaxY = lerp(minSwimY(), maxSwimY(), def.maxDepthFrac)
        val usableW = (worldW - marginX * 2f).coerceAtLeast(100f)
        val usableH = (spMaxY - spMinY).coerceAtLeast(44f)

        val targetAmpX = (usableW * randFloat(0.32f, 0.44f)).coerceAtLeast(46f)
        val targetAmpY = (usableH * randFloat(0.24f, 0.36f)).coerceAtLeast(20f)
        val minCx = (marginX + targetAmpX * 0.72f).coerceAtMost(worldW * 0.5f)
        val maxCx = (worldW - marginX - targetAmpX * 0.72f).coerceAtLeast(worldW * 0.5f)
        val minCy = (spMinY + targetAmpY * 0.65f).coerceAtMost((spMinY + spMaxY) * 0.5f)
        val maxCy = (spMaxY - targetAmpY * 0.65f).coerceAtLeast((spMinY + spMaxY) * 0.5f)

        if (randInt(0, 99) < 35) {
            val lmIdx = randInt(0, theme.landmarkXFrac.lastIndex)
            f.flowTargetCenterX = (theme.landmarkXFrac[lmIdx] * worldW).coerceIn(minCx, maxCx)
            val lmY = waterSurfaceY + theme.landmarkYFrac[lmIdx] * (worldH - waterSurfaceY - 36f)
            f.flowTargetCenterY = lmY.coerceIn(minCy, maxCy)
        } else {
            val slotBias = if (slot == 0) -0.04f else 0.04f
            f.flowTargetCenterX = (worldW * (0.50f + slotBias + randFloat(-0.08f, 0.08f))).coerceIn(minCx, maxCx)
            f.flowTargetCenterY = randFloat(minCy, maxCy)
        }
        f.flowTargetAmpX = targetAmpX
        f.flowTargetAmpY = targetAmpY
        f.flowHarmonic = randFloat(0.66f, 0.82f)
        f.flowDriftTimer = randFloat(10f, 18f)
    }

    // Simulation — Seamlessly re-anchor harmonic ribbon phase to the fish's current position & direction after interactive states
    private fun reanchorFlowToCurrentPosition(f: FishEntity, slot: Int) {
        val def = AquariumCatalog.getSpecies(f.species)
        val marginX = min(48f, worldW * 0.12f)
        val spMinY = lerp(minSwimY(), maxSwimY(), def.minDepthFrac)
        val spMaxY = lerp(minSwimY(), maxSwimY(), def.maxDepthFrac)
        val usableW = (worldW - marginX * 2f).coerceAtLeast(100f)
        val usableH = (spMaxY - spMinY).coerceAtLeast(44f)

        f.flowAmpX = f.flowAmpX.coerceIn(46f, (usableW * 0.44f).coerceAtLeast(46f))
        f.flowAmpY = f.flowAmpY.coerceIn(20f, (usableH * 0.36f).coerceAtLeast(20f))
        f.flowCenterX = f.flowCenterX.coerceIn(marginX + 24f, (worldW - marginX - 24f).coerceAtLeast(marginX + 24f))
        f.flowCenterY = f.y.coerceIn(spMinY + 14f, (spMaxY - 14f).coerceAtLeast(spMinY + 14f))

        val normX = ((f.x - f.flowCenterX) / f.flowAmpX.coerceAtLeast(20f)).coerceIn(-0.96f, 0.96f)
        val baseAngle = asin(normX.toDouble()).toFloat()
        // cos(baseAngle) >= 0 (moving right); mirror across PI when currently swimming left
        f.flowPhase = if (f.vx >= 0f || (abs(f.vx) < 1f && f.facing > 0)) {
            baseAngle
        } else {
            Math.PI.toFloat() - baseAngle
        }
        f.flowRate = ((def.cruiseSpeed * 0.92f) / f.flowAmpX.coerceAtLeast(60f)).coerceIn(0.24f, 0.50f)
        pickNewFlowGoal(f, slot)
    }

    // Simulation — Reel-adapted living harmonic flow & velocity-coupled 3D turning (smooth, flowing, alive at any FPS)
    private fun updateFishes(dt: Float) {
        val minY = minSwimY()
        val maxY = maxSwimY()
        val marginX = min(48f, worldW * 0.12f)
        val wallLookAhead = 52f

        for (i in 0 until MAX_FISH) {
            val f = fishes[i]
            if (!f.active) continue
            val def = AquariumCatalog.getSpecies(f.species)
            val spMinY = lerp(minY, maxY, def.minDepthFrac)
            val spMaxY = lerp(minY, maxY, def.maxDepthFrac)

            f.hunger = min(1f, f.hunger + 0.008f * dt)
            f.glowBoost = max(0f, f.glowBoost - dt * 0.55f)
            if (f.turnCooldown > 0f) f.turnCooldown = max(0f, f.turnCooldown - dt)

            f.paceTimer -= dt
            if (f.paceTimer <= 0f) {
                val r = randInt(0, 99)
                f.pace = when {
                    r < 34 -> SwimPace.SLOW
                    r < 86 -> SwimPace.AVERAGE
                    else -> SwimPace.FAST
                }
                f.paceTimer = when (f.pace) {
                    SwimPace.SLOW -> randFloat(6.0f, 11.5f)
                    SwimPace.AVERAGE -> randFloat(5.5f, 10.5f)
                    SwimPace.FAST -> randFloat(2.2f, 4.0f)
                }
            }
            val targetPace = when (f.pace) {
                SwimPace.SLOW -> 0.72f
                SwimPace.AVERAGE -> 1.00f
                SwimPace.FAST -> 1.32f
            }
            f.paceMult += (targetPace - f.paceMult) * expSmooth(dt, 1.4f)

            // Biological burst-and-glide rhythm (subtle living propulsion wave)
            f.glidePhase += dt * (1.45f + f.paceMult * 0.45f)
            val glideMod = 0.90f + 0.10f * sin(f.glidePhase)

            f.bubbleTimer -= dt
            if (f.bubbleTimer <= 0f) {
                f.bubbleTimer = randFloat(4.2f, 10.5f)
                spawnBubble(f.x + f.facingScale * def.bodyLengthU * 0.45f, f.y - 2f, randFloat(1.6f, 2.9f))
            }

            if (f.hunger >= 0.10f && f.state != FishState.STARTLED) {
                var bestIdx = -1
                var bestDist = 260f
                for (pi in 0 until MAX_PELLETS) {
                    val p = pellets[pi]
                    if (!p.active) continue
                    val d = hypot(p.x - f.x, p.y - f.y)
                    if (d < bestDist) {
                        bestDist = d
                        bestIdx = pi
                    }
                }
                if (bestIdx >= 0) {
                    f.state = FishState.SEEK_FOOD
                    f.targetPellet = bestIdx
                }
            }

            var tvx = 0f
            var tvy = 0f
            var steerStrength = 2.5f
            var useDirectVelocity = false
            var desiredSpeed = def.cruiseSpeed * f.speedFactor * f.paceMult * glideMod

            when (f.state) {
                FishState.SEEK_FOOD -> {
                    val pi = f.targetPellet
                    if (pi !in 0 until MAX_PELLETS || !pellets[pi].active) {
                        f.state = FishState.CRUISE
                        f.targetPellet = -1
                        reanchorFlowToCurrentPosition(f, i)
                    } else {
                        val p = pellets[pi]
                        f.targetX = p.x
                        f.targetY = p.y
                        desiredSpeed = def.chaseSpeed * f.speedFactor
                        steerStrength = 4.2f
                        if (hypot(p.x - f.x, p.y - f.y) <= FISH_EAT_RADIUS_U) {
                            p.active = false
                            pelletsEaten++
                            f.hunger = max(0f, f.hunger - 0.24f)
                            f.glowBoost = 0.85f
                            f.targetPellet = -1
                            f.state = FishState.CRUISE
                            spawnBubble(f.x + f.facingScale * def.bodyLengthU * 0.45f, f.y - 3f, 2.4f)
                            reanchorFlowToCurrentPosition(f, i)
                        }
                    }
                }
                FishState.SURFACE_KISS -> {
                    desiredSpeed = def.cruiseSpeed * 1.05f
                    steerStrength = 2.6f
                    f.stateTimer -= dt
                    if (f.y <= waterSurfaceY + 11f || f.stateTimer <= 0f) {
                        spawnRipple(f.x + f.facing * 12f, waterSurfaceY + 1f, 26f, false)
                        spawnBubble(f.x + f.facing * 14f, waterSurfaceY + 7f, 2.8f)
                        spawnBubble(f.x + f.facing * 10f, waterSurfaceY + 10f, 1.9f)
                        f.glowBoost = 0.55f
                        f.state = FishState.CRUISE
                        reanchorFlowToCurrentPosition(f, i)
                    }
                }
                FishState.CAROUSELING -> {
                    val otherIdx = f.companionIdx
                    f.stateTimer -= dt
                    if (otherIdx !in 0 until MAX_FISH || !fishes[otherIdx].active || f.stateTimer <= 0f) {
                        f.state = FishState.CRUISE
                        f.companionIdx = -1
                        reanchorFlowToCurrentPosition(f, i)
                    } else {
                        val o = fishes[otherIdx]
                        val cx = ((f.x + o.x) * 0.5f).coerceIn(marginX + 36f, worldW - marginX - 36f)
                        val cy = ((f.y + o.y) * 0.5f).coerceIn(minY + 26f, maxY - 26f)
                        val omega = 0.92f
                        f.carouselAngle += dt * omega
                        val rx = cx + cos(f.carouselAngle) * 42f
                        val ry = cy + sin(f.carouselAngle) * 22f
                        val rvx = -sin(f.carouselAngle) * 42f * omega
                        val rvy = cos(f.carouselAngle) * 22f * omega
                        f.targetX = rx
                        f.targetY = ry
                        tvx = rvx + (rx - f.x) * 1.5f
                        tvy = rvy + (ry - f.y) * 1.5f
                        steerStrength = 3.0f
                        useDirectVelocity = true
                    }
                }
                FishState.SOCIAL_FOLLOW -> {
                    val otherIdx = f.companionIdx
                    f.stateTimer -= dt
                    if (otherIdx !in 0 until MAX_FISH || !fishes[otherIdx].active || f.stateTimer <= 0f) {
                        f.state = FishState.CRUISE
                        f.companionIdx = -1
                        reanchorFlowToCurrentPosition(f, i)
                    } else {
                        val o = fishes[otherIdx]
                        val fx = (o.x - o.facing * 42f).coerceIn(marginX, worldW - marginX)
                        val fy = (o.y + (if (i == 0) -16f else 16f)).coerceIn(minY, maxY)
                        f.targetX = fx
                        f.targetY = fy
                        tvx = o.vx * 0.82f + (fx - f.x) * 1.15f
                        tvy = o.vy * 0.82f + (fy - f.y) * 1.15f
                        steerStrength = 2.6f
                        useDirectVelocity = true
                    }
                }
                FishState.STARTLED -> {
                    desiredSpeed = def.chaseSpeed * 0.84f
                    steerStrength = 3.6f
                    f.stateTimer -= dt
                    if (f.stateTimer <= 0f || hypot(f.targetX - f.x, f.targetY - f.y) < 22f) {
                        f.state = FishState.CRUISE
                        reanchorFlowToCurrentPosition(f, i)
                    }
                }
                FishState.PAUSE -> {
                    // Dreamy weightless hover with subtle breathing float (never stiff or frozen)
                    tvx = f.facing * (def.cruiseSpeed * 0.14f)
                    tvy = sin(f.swimPhase * 0.45f) * 3.5f
                    steerStrength = 1.6f
                    useDirectVelocity = true
                    f.stateTimer -= dt
                    if (f.stateTimer <= 0f) {
                        f.state = FishState.CRUISE
                        reanchorFlowToCurrentPosition(f, i)
                        f.stateTimer = randFloat(8.0f, 15.0f)
                    }
                }
                FishState.CRUISE -> {
                    // Gently drift ribbon center & sweep across the tank so motion is endlessly varied
                    f.flowDriftTimer -= dt
                    if (f.flowDriftTimer <= 0f) {
                        pickNewFlowGoal(f, i)
                    }
                    val orbitSmooth = expSmooth(dt, 0.24f)
                    f.flowCenterX += (f.flowTargetCenterX - f.flowCenterX) * orbitSmooth
                    f.flowCenterY += (f.flowTargetCenterY - f.flowCenterY) * orbitSmooth
                    f.flowAmpX += (f.flowTargetAmpX - f.flowAmpX) * orbitSmooth
                    f.flowAmpY += (f.flowTargetAmpY - f.flowAmpY) * orbitSmooth

                    val targetRate = ((def.cruiseSpeed * 0.92f) / f.flowAmpX.coerceAtLeast(60f)).coerceIn(0.24f, 0.50f)
                    f.flowRate += (targetRate - f.flowRate) * expSmooth(dt, 0.5f)
                    val effRate = f.flowRate * f.speedFactor * f.paceMult * glideMod
                    f.flowPhase += dt * effRate

                    // Reel-inspired braided figure-8 curve + exact analytical tangent velocity
                    val ang = f.flowPhase
                    val hRatio = f.flowHarmonic
                    val rx = (f.flowCenterX + sin(ang) * f.flowAmpX).coerceIn(marginX, worldW - marginX)
                    val ry = (f.flowCenterY + sin(ang * 2f) * f.flowAmpY * 0.48f + cos(ang * hRatio) * f.flowAmpY * 0.52f)
                        .coerceIn(spMinY, spMaxY)
                    val rvx = cos(ang) * f.flowAmpX * effRate
                    val rvy = (cos(ang * 2f) * 2f * f.flowAmpY * 0.48f - sin(ang * hRatio) * hRatio * f.flowAmpY * 0.52f) * effRate

                    f.targetX = rx
                    f.targetY = ry
                    tvx = rvx + (rx - f.x) * 1.15f
                    tvy = rvy + (ry - f.y) * 1.15f
                    steerStrength = 2.6f
                    useDirectVelocity = true

                    // Occasional calm meditative hover near mid-tank
                    f.stateTimer -= dt
                    if (f.stateTimer <= 0f) {
                        if (randInt(0, 99) < 16 && abs(f.vx) > 8f) {
                            f.state = FishState.PAUSE
                            f.stateTimer = randFloat(1.8f, 3.2f)
                        } else {
                            f.stateTimer = randFloat(8.0f, 15.0f)
                        }
                    }
                }
            }

            if (!useDirectVelocity) {
                val turnSlow = 0.72f + 0.28f * abs(f.facingScale)
                val dx = f.targetX - f.x
                val dy = f.targetY - f.y
                val dist = hypot(dx, dy).coerceAtLeast(1f)
                tvx = (dx / dist) * desiredSpeed * turnSlow
                tvy = (dy / dist) * desiredSpeed * turnSlow
            }

            // Gentle look-ahead glass-wall cushion so fish curve away smoothly before reaching glass
            val distLeft = f.x - marginX
            val distRight = (worldW - marginX) - f.x
            if (distLeft < wallLookAhead && tvx < 0f) {
                val u = 1f - (distLeft / wallLookAhead).coerceIn(0f, 1f)
                tvx += (u * u) * def.cruiseSpeed * 1.35f
            } else if (distRight < wallLookAhead && tvx > 0f) {
                val u = 1f - (distRight / wallLookAhead).coerceIn(0f, 1f)
                tvx -= (u * u) * def.cruiseSpeed * 1.35f
            }

            // Gentle personal-space cushion (vertical bias preferred so fish glide past without crossing abruptly)
            val other = fishes[1 - i]
            if (other.active && f.state != FishState.SEEK_FOOD && f.state != FishState.CAROUSELING) {
                val sx = f.x - other.x
                val sy = f.y - other.y
                val sd = hypot(sx, sy)
                if (sd in 0.5f..FISH_PERSONAL_SPACE_U) {
                    val push = (FISH_PERSONAL_SPACE_U - sd) / FISH_PERSONAL_SPACE_U
                    tvx += (sx / sd) * push * 8f
                    tvy += (sy / sd) * push * 20f
                }
            }

            // Subtle ambient water-current drift
            tvx += floorCurrent * 3.8f

            val velAlpha = expSmooth(dt, steerStrength)
            f.vx += (tvx - f.vx) * velAlpha
            f.vy += (tvy - f.vy) * velAlpha
            f.x += f.vx * dt
            f.y += f.vy * dt

            if (f.x < marginX) {
                f.x = marginX
                if (f.vx < 0f) f.vx = 3.5f
            } else if (f.x > worldW - marginX) {
                f.x = worldW - marginX
                if (f.vx > 0f) f.vx = -3.5f
            }
            val upperLimit = if (f.state == FishState.SURFACE_KISS) waterSurfaceY + 6f else minY
            f.y = f.y.coerceIn(upperLimit, maxY)

            // Reel-exact velocity-coupled 3D turning: facingScale = tanh(vx / turnSoftness)
            // Foreshortens smoothly in exact physical lockstep with curved deceleration — zero snap-flipping!
            val turnSoftness = when (f.state) {
                FishState.SEEK_FOOD, FishState.STARTLED -> 10.5f
                else -> 13.5f
            }
            val targetFacingScale = if (f.state == FishState.PAUSE) {
                f.facing * 0.94f
            } else {
                tanh((f.vx / turnSoftness).toDouble()).toFloat()
            }
            val facingFollowRate = if (f.state == FishState.SEEK_FOOD || f.state == FishState.STARTLED) 8.2f else 6.0f
            val rawScaleDelta = (targetFacingScale - f.facingScale) * expSmooth(dt, facingFollowRate)
            val maxScaleDelta = 7.5f * dt
            f.facingScale = (f.facingScale + rawScaleDelta.coerceIn(-maxScaleDelta, maxScaleDelta)).coerceIn(-1f, 1f)
            if (f.facingScale > 0.35f) {
                f.facing = 1
            } else if (f.facingScale < -0.35f) {
                f.facing = -1
            }

            // Graceful spine C-curve through turn apexes (matching Reel's living body flex)
            val midTurnAmt = (1f - abs(f.facingScale)).coerceIn(0f, 1f)
            val bendSign = if (f.vx >= 0f) 1f else -1f
            val targetBend = if (f.state == FishState.PAUSE) 0f else midTurnAmt * bendSign * 6.5f
            f.turnBend += (targetBend - f.turnBend) * expSmooth(dt, 7.5f)

            val speed = hypot(f.vx, f.vy)
            val targetPitch = if (f.state == FishState.PAUSE) {
                0f
            } else {
                (f.vy / max(10f, speed)).coerceIn(-0.34f, 0.34f)
            }
            f.pitch += (targetPitch - f.pitch) * expSmooth(dt, 4.5f)
            f.swimPhase += dt * (4.2f + speed * 0.068f)
        }
    }

    private fun spawnBabyFish() {
        val f0 = fishes[0]
        val f1 = fishes[1]
        val midX = if (f0.active && f1.active) (f0.x + f1.x) * 0.5f else worldW * 0.5f
        val midY = if (f0.active && f1.active) (f0.y + f1.y) * 0.5f else worldH * 0.5f
        baby.active = true
        baby.stage = BabyStage.HATCHLING
        baby.colorIndex = babyColorCursor % AquariumCatalog.babyPalettes.size
        babyColorCursor++
        baby.x = midX.coerceIn(48f, worldW - 48f)
        baby.y = midY.coerceIn(minSwimY() + 10f, maxSwimY() - 10f)
        baby.vx = 18f
        baby.vy = 0f
        baby.facing = 1
        baby.facingScale = 1f
        baby.turnBend = 0f
        baby.turnCooldown = 0.6f
        baby.departDir = if (randInt(0, 1) == 0) 1 else -1
        baby.ageSec = 0f
        baby.scale = 0.36f
        baby.glowBoost = 0.85f
        baby.swimPhase = 0f
        spawnBubble(baby.x, baby.y - 4f, 2.2f)
        spawnBubble(baby.x + 5f, baby.y - 2f, 1.6f)
    }

    private fun updateBabyFish(dt: Float) {
        if (!baby.active) {
            babyCooldownTimer -= dt
            if (babyCooldownTimer <= 0f) {
                spawnBabyFish()
                babyCooldownTimer = randFloat(48f, 96f)
            }
            return
        }

        baby.ageSec += dt
        baby.glowBoost = max(0f, baby.glowBoost - dt * 0.5f)
        if (baby.turnCooldown > 0f) baby.turnCooldown = max(0f, baby.turnCooldown - dt)
        val growFrac = (baby.ageSec / 76f).coerceIn(0f, 1f)
        baby.scale = 0.36f + growFrac * 0.42f

        when {
            baby.ageSec >= 76f -> baby.stage = BabyStage.DEPARTING
            baby.ageSec >= 24f -> baby.stage = BabyStage.JUVENILE
            else -> baby.stage = BabyStage.HATCHLING
        }

        val parent = fishes[0]
        var speed = 32f
        when (baby.stage) {
            BabyStage.HATCHLING -> {
                baby.targetX = (parent.x - parent.facing * 26f).coerceIn(36f, worldW - 36f)
                baby.targetY = (parent.y + 12f).coerceIn(minSwimY(), maxSwimY())
                speed = 30f
            }
            BabyStage.JUVENILE -> {
                var pelletIdx = -1
                var bestD = 180f
                for (pi in 0 until MAX_PELLETS) {
                    val p = pellets[pi]
                    if (!p.active) continue
                    val d = hypot(p.x - baby.x, p.y - baby.y)
                    if (d < bestD) {
                        bestD = d
                        pelletIdx = pi
                    }
                }
                if (pelletIdx >= 0) {
                    val p = pellets[pelletIdx]
                    baby.targetX = p.x
                    baby.targetY = p.y
                    speed = 56f
                    if (bestD <= 15f) {
                        p.active = false
                        pelletsEaten++
                        baby.ageSec += 7f
                        baby.glowBoost = 0.85f
                    }
                } else {
                    // Graceful figure-8 exploring loop as juvenile
                    val bAng = baby.ageSec * 0.42f
                    val marginX = min(44f, worldW * 0.14f)
                    val ampX = ((worldW - marginX * 2f) * 0.36f).coerceAtLeast(42f)
                    val ampY = ((maxSwimY() - minSwimY()) * 0.28f).coerceAtLeast(22f)
                    baby.targetX = (worldW * 0.5f + sin(bAng) * ampX).coerceIn(marginX, worldW - marginX)
                    baby.targetY = (lerp(minSwimY(), maxSwimY(), 0.52f) + sin(bAng * 2f) * ampY * 0.5f + cos(bAng * 0.7f) * ampY * 0.5f)
                        .coerceIn(minSwimY(), maxSwimY())
                    speed = 34f
                }
            }
            BabyStage.DEPARTING -> {
                baby.targetX = if (baby.departDir > 0) worldW + 70f else -70f
                baby.targetY = lerp(minSwimY(), maxSwimY(), 0.38f)
                speed = 44f
                if (baby.x > worldW + 48f || baby.x < -48f) {
                    baby.active = false
                    baby.stage = BabyStage.NONE
                    babyCooldownTimer = randFloat(48f, 96f)
                    return
                }
            }
            BabyStage.NONE -> return
        }

        val dx = baby.targetX - baby.x
        val dy = baby.targetY - baby.y
        val d = hypot(dx, dy).coerceAtLeast(1f)
        val bVelAlpha = expSmooth(dt, 2.8f)
        baby.vx += ((dx / d) * speed - baby.vx) * bVelAlpha
        baby.vy += ((dy / d) * speed - baby.vy) * bVelAlpha
        baby.x += baby.vx * dt
        baby.y = (baby.y + baby.vy * dt).coerceIn(minSwimY(), maxSwimY())

        val bTargetScale = tanh((baby.vx / 11.5f).toDouble()).toFloat()
        val bRawScaleDelta = (bTargetScale - baby.facingScale) * expSmooth(dt, 6.8f)
        val bMaxScaleDelta = 7.5f * dt
        baby.facingScale = (baby.facingScale + bRawScaleDelta.coerceIn(-bMaxScaleDelta, bMaxScaleDelta)).coerceIn(-1f, 1f)
        if (baby.facingScale > 0.35f) baby.facing = 1 else if (baby.facingScale < -0.35f) baby.facing = -1

        val bMidTurn = (1f - abs(baby.facingScale)).coerceIn(0f, 1f)
        val bTargetBend = bMidTurn * (if (baby.vx >= 0f) 1f else -1f) * 5.2f
        baby.turnBend += (bTargetBend - baby.turnBend) * expSmooth(dt, 7.5f)

        val sp = hypot(baby.vx, baby.vy)
        val bTargetPitch = (baby.vy / max(8f, sp)).coerceIn(-0.34f, 0.34f)
        baby.pitch += (bTargetPitch - baby.pitch) * expSmooth(dt, 4.5f)
        baby.swimPhase += dt * (4.8f + sp * 0.08f)
    }

    private fun updateShells(dt: Float) {
        var activeCount = 0
        for (s in shells) {
            if (!s.active) continue
            activeCount++
            s.age += dt
            val mag = abs(floorCurrent)
            if (mag > 0.34f) {
                val excess = mag - 0.34f
                val dir = if (floorCurrent >= 0f) 1f else -1f
                s.vx += dir * excess * 4.2f * dt
            }
            s.vx *= max(0f, 1f - dt * 2.4f)
            s.x += s.vx * dt
            s.y = floorY(s.x) + 4f
            s.tilt = (s.tilt + s.vx * 0.035f * dt).coerceIn(-0.55f, 0.55f)

            val fadeIn = min(1f, s.age / 2.2f)
            val fadeOut = if (s.age > s.maxAge - 4.5f) max(0f, (s.maxAge - s.age) / 4.5f) else 1f
            s.life = min(fadeIn, fadeOut)
            if (s.age >= s.maxAge || s.x < -16f || s.x > worldW + 16f) {
                s.active = false
            }
        }

        if (activeCount < 4) {
            shellRespawnTimer -= dt
            if (shellRespawnTimer <= 0f) {
                shellRespawnTimer = randFloat(10f, 24f)
                for (s in shells) {
                    if (s.active) continue
                    s.active = true
                    s.kind = ShellKind.entries[randInt(0, ShellKind.entries.lastIndex)]
                    s.colorIndex = randInt(0, AquariumCatalog.shellColors.lastIndex)
                    s.x = randFloat(worldW * 0.16f, worldW * 0.84f)
                    s.y = floorY(s.x) + 4f
                    s.vx = 0f
                    s.tilt = randFloat(-0.20f, 0.20f)
                    s.life = 0.05f
                    s.age = 0f
                    s.maxAge = randFloat(68f, 120f)
                    s.size = randFloat(6.2f, 8.8f)
                    break
                }
            }
        }
    }

    // Simulation — Occasional mid-water visitors (Moon Jellyfish, Seahorse, Sea Turtle, Minnows, Manta Ray)
    private fun spawnVisitor(kind: VisitorKind) {
        val dir = if (randInt(0, 1) == 0) 1 else -1
        val startX = if (dir > 0) -36f else worldW + 36f
        val count = if (kind == VisitorKind.MINNOW) 3 else 1
        val baseY = when (kind) {
            VisitorKind.SEAHORSE -> randFloat(lerp(minSwimY(), maxSwimY(), 0.42f), lerp(minSwimY(), maxSwimY(), 0.82f))
            VisitorKind.MANTA_RAY -> randFloat(minSwimY() + 12f, lerp(minSwimY(), maxSwimY(), 0.45f))
            else -> randFloat(minSwimY() + 14f, lerp(minSwimY(), maxSwimY(), 0.68f))
        }
        var spawned = 0
        for (v in visitors) {
            if (spawned >= count) break
            if (v.active) continue
            v.active = true
            v.kind = kind
            v.facing = dir
            v.x = startX - dir * spawned * 22f
            v.baseY = (baseY + (spawned - 1) * 14f).coerceIn(minSwimY(), maxSwimY() - 24f)
            v.y = v.baseY
            v.pauseTimer = 0f
            v.vx = dir * when (kind) {
                VisitorKind.MINNOW -> randFloat(36f, 46f)
                VisitorKind.MOON_JELLY -> randFloat(12f, 18f)
                VisitorKind.SEAHORSE -> randFloat(11f, 16f)
                VisitorKind.MANTA_RAY -> randFloat(24f, 32f)
                VisitorKind.TURTLE -> randFloat(18f, 25f)
            }
            v.bobAmp = when (kind) {
                VisitorKind.MINNOW -> 5f
                VisitorKind.MOON_JELLY -> 11f
                VisitorKind.SEAHORSE -> 13f
                VisitorKind.MANTA_RAY -> 7f
                VisitorKind.TURTLE -> 6f
            }
            v.phase = randFloat(0f, 6.283f)
            spawned++
        }
    }

    private fun updateVisitors(dt: Float) {
        var anyActive = false
        for (v in visitors) {
            if (!v.active) continue
            anyActive = true
            when (v.kind) {
                VisitorKind.MOON_JELLY -> {
                    v.phase += dt * 2.5f
                    // Rhythmic bell contraction propels the jellyfish forward & slightly up in organic pulses
                    val pulseDrive = 0.55f + 0.65f * max(0f, sin(v.phase))
                    v.x += v.vx * pulseDrive * dt
                    v.y = (v.baseY + sin(v.phase * 0.65f) * v.bobAmp).coerceIn(minSwimY(), maxSwimY() - 20f)
                }
                VisitorKind.SEAHORSE -> {
                    v.phase += dt * 4.2f
                    if (v.pauseTimer > 0f) {
                        v.pauseTimer = max(0f, v.pauseTimer - dt)
                        v.y = (v.baseY + sin(v.phase * 0.45f) * (v.bobAmp * 0.65f)).coerceIn(minSwimY(), maxSwimY() - 18f)
                    } else {
                        v.x += v.vx * dt
                        v.y = (v.baseY + sin(v.phase * 0.45f) * v.bobAmp).coerceIn(minSwimY(), maxSwimY() - 18f)
                        if (v.x > worldW * 0.18f && v.x < worldW * 0.82f && randInt(0, 1000) < 4) {
                            v.pauseTimer = randFloat(1.6f, 3.2f)
                        }
                    }
                }
                VisitorKind.TURTLE -> {
                    v.phase += dt * 2.3f
                    val strokeDrive = 0.72f + 0.45f * max(0f, sin(v.phase))
                    v.x += v.vx * strokeDrive * dt
                    v.y = (v.baseY + sin(v.phase * 0.5f) * v.bobAmp).coerceIn(minSwimY(), maxSwimY() - 18f)
                }
                VisitorKind.MANTA_RAY -> {
                    v.phase += dt * 2.8f
                    v.x += v.vx * dt
                    v.y = v.baseY + sin(v.phase * 0.55f) * v.bobAmp
                }
                VisitorKind.MINNOW -> {
                    v.phase += dt * 7.5f
                    v.x += v.vx * dt
                    v.y = v.baseY + sin(v.phase * 0.55f) * v.bobAmp
                }
            }
            if ((v.facing > 0 && v.x > worldW + 64f) || (v.facing < 0 && v.x < -64f)) {
                v.active = false
            }
        }
        if (!anyActive) {
            visitorCooldownTimer -= dt
            if (visitorCooldownTimer <= 0f) {
                visitorCooldownTimer = randFloat(22f, 46f)
                var nextIdx = randInt(0, VisitorKind.entries.lastIndex)
                if (nextIdx == lastVisitorKindIdx) {
                    nextIdx = (nextIdx + 1) % VisitorKind.entries.size
                }
                lastVisitorKindIdx = nextIdx
                spawnVisitor(VisitorKind.entries[nextIdx])
            }
        }
    }

    // Simulation — Occasional floor & glass-cleaning helpers (Janitor Fish / Pleco, Mini Crab, Glass Shrimp)
    private fun spawnCrawler(kind: CrawlerKind) {
        crawler.active = true
        crawler.kind = kind
        crawler.dir = if (randInt(0, 1) == 0) 1 else -1
        crawler.x = if (crawler.dir > 0) -28f else worldW + 28f
        crawler.y = floorY(crawler.x.coerceIn(0f, worldW)) - 4f
        crawler.vx = crawler.dir * when (kind) {
            CrawlerKind.JANITOR_FISH -> 19f
            CrawlerKind.CRAB -> 16f
            CrawlerKind.SHRIMP -> 22f
        }
        crawler.phase = 0f
        crawler.pauseTimer = 0f
        crawler.boostTimer = 0f
        crawler.floorPitch = 0f
        crawler.wallMode = 0
        crawler.wallSide = if (crawler.dir > 0) 1 else -1
        crawler.wallPeakY = lerp(minSwimY() + 18f, maxSwimY() - 20f, randFloat(0.25f, 0.65f))
        crawler.hasClimbedWall = false
        crawler.bubbleCooldown = 1.6f
    }

    private fun updateCrawler(dt: Float) {
        if (!crawler.active) {
            crawlerCooldownTimer -= dt
            if (crawlerCooldownTimer <= 0f) {
                crawlerCooldownTimer = randFloat(26f, 52f)
                val roll = randInt(0, 99)
                var nextIdx = when {
                    roll < 45 -> CrawlerKind.JANITOR_FISH.ordinal
                    roll < 73 -> CrawlerKind.CRAB.ordinal
                    else -> CrawlerKind.SHRIMP.ordinal
                }
                if (nextIdx == lastCrawlerKindIdx) {
                    nextIdx = (nextIdx + 1) % CrawlerKind.entries.size
                }
                lastCrawlerKindIdx = nextIdx
                spawnCrawler(CrawlerKind.entries[nextIdx])
            }
            return
        }

        if (crawler.boostTimer > 0f) crawler.boostTimer = max(0f, crawler.boostTimer - dt)

        // Janitor Fish vertical glass-wall cleaning pass (belly flush against glass, nose leading travel)
        if (crawler.kind == CrawlerKind.JANITOR_FISH && crawler.wallMode != 0) {
            crawler.phase += dt * 4.8f
            val wallX = if (crawler.wallSide > 0) worldW - 7.5f else 7.5f
            crawler.x = wallX
            crawler.bubbleCooldown -= dt
            if (crawler.bubbleCooldown <= 0f) {
                crawler.bubbleCooldown = randFloat(1.3f, 2.5f)
                val mouthY = crawler.y + if (crawler.wallMode == 1) -14f else 14f
                spawnBubble(wallX - crawler.wallSide * 5f, mouthY, randFloat(1.4f, 2.2f))
            }
            if (crawler.pauseTimer > 0f) {
                crawler.pauseTimer = max(0f, crawler.pauseTimer - dt)
                return
            }
            if (crawler.wallMode == 1) {
                crawler.y -= 17f * dt
                if (crawler.y <= crawler.wallPeakY) {
                    crawler.y = crawler.wallPeakY
                    crawler.pauseTimer = randFloat(1.8f, 3.2f)
                    crawler.wallMode = 2
                }
            } else {
                crawler.y += 19f * dt
                val floorTarget = floorY(wallX) - 4f
                if (crawler.y >= floorTarget) {
                    crawler.y = floorTarget
                    crawler.wallMode = 0
                    crawler.dir = -crawler.wallSide
                    crawler.floorPitch = 0f
                }
            }
            return
        }

        if (crawler.pauseTimer > 0f) {
            crawler.pauseTimer = max(0f, crawler.pauseTimer - dt)
            crawler.phase += dt * 2.4f
            if (crawler.kind == CrawlerKind.JANITOR_FISH) {
                crawler.bubbleCooldown -= dt
                if (crawler.bubbleCooldown <= 0f) {
                    crawler.bubbleCooldown = randFloat(1.2f, 2.2f)
                    spawnBubble(crawler.x + crawler.dir * 14f, crawler.y - 2f, randFloat(1.3f, 2.1f))
                }
            }
        } else {
            val baseSpd = when (crawler.kind) {
                CrawlerKind.JANITOR_FISH -> 19f
                CrawlerKind.CRAB -> 16f
                CrawlerKind.SHRIMP -> 22f
            }
            val mult = if (crawler.boostTimer > 0f) 2.2f else 1.0f
            crawler.x += crawler.dir * baseSpd * mult * dt
            val clampedX = crawler.x.coerceIn(0f, worldW)
            val floorOffset = if (crawler.kind == CrawlerKind.JANITOR_FISH) 4f else 6f
            crawler.y = floorY(clampedX) - floorOffset
            if (crawler.kind == CrawlerKind.JANITOR_FISH) {
                val yLeft = floorY((clampedX - 8f).coerceIn(0f, worldW))
                val yRight = floorY((clampedX + 8f).coerceIn(0f, worldW))
                val targetPitch = atan2(yRight - yLeft, 16f).coerceIn(-0.42f, 0.42f)
                crawler.floorPitch += (targetPitch - crawler.floorPitch) * min(1f, dt * 8f)
            }
            crawler.phase += dt * (6.2f * mult)

            if (randInt(0, 1000) < (if (crawler.kind == CrawlerKind.JANITOR_FISH) 7 else 4)) {
                crawler.pauseTimer = randFloat(1.4f, 3.0f)
            }

            // Trigger occasional glass-wall cleaning pass when Janitor Fish reaches the far glass wall
            if (crawler.kind == CrawlerKind.JANITOR_FISH && !crawler.hasClimbedWall) {
                if ((crawler.dir > 0 && crawler.x >= worldW - 8f) || (crawler.dir < 0 && crawler.x <= 8f)) {
                    if (randInt(0, 99) < 60) {
                        crawler.hasClimbedWall = true
                        crawler.wallSide = if (crawler.dir > 0) 1 else -1
                        crawler.wallMode = 1
                        crawler.x = if (crawler.wallSide > 0) worldW - 7.5f else 7.5f
                        crawler.pauseTimer = 0.6f
                        return
                    } else {
                        crawler.hasClimbedWall = true
                    }
                }
            }
        }

        // All floor cleaners scavenge fallen pellets
        for (p in pellets) {
            if (!p.active || !p.onFloor) continue
            if (hypot(p.x - crawler.x, p.y - crawler.y) <= 22f) {
                p.active = false
                pelletsEaten++
                crawler.pauseTimer = 0.65f
                if (crawler.kind == CrawlerKind.JANITOR_FISH) {
                    spawnBubble(crawler.x + crawler.dir * 14f, crawler.y - 2f, 1.9f)
                }
            }
        }

        if ((crawler.dir > 0 && crawler.x > worldW + 38f) || (crawler.dir < 0 && crawler.x < -38f)) {
            crawler.active = false
        }
    }

    private fun lerp(a: Float, b: Float, t: Float): Float = a + (b - a) * t
}

// Simulation — Pure orientation solver for Janitor Fish across floor slopes and left/right glass walls
// Canvas applies rotate(rotateDeg) then scale(scaleX, scaleY) (so local coords are scaled first, then rotated).
fun computeJanitorTransform(
    wallMode: Int,
    wallSide: Int,
    dir: Int,
    floorPitchRad: Float,
): JanitorTransform {
    return when (wallMode) {
        1 -> { // Climbing UP: nose (+X) -> UP (0,-1); belly (+Y) -> glass wall (wallSide, 0)
            JanitorTransform(
                rotateDeg = -90f,
                scaleX = 1f,
                scaleY = if (wallSide >= 0) 1f else -1f,
            )
        }
        2 -> { // Descending DOWN: nose (+X) -> DOWN (0,+1); belly (+Y) -> glass wall (wallSide, 0)
            JanitorTransform(
                rotateDeg = 90f,
                scaleX = 1f,
                scaleY = if (wallSide >= 0) -1f else 1f,
            )
        }
        else -> { // Floor grazing: nose leads travel dir along floor slope, belly faces downward into seabed
            val deg = (floorPitchRad * (180.0 / Math.PI)).toFloat()
            JanitorTransform(
                rotateDeg = deg,
                scaleX = if (dir >= 0) 1f else -1f,
                scaleY = 1f,
            )
        }
    }
}
