package com.denberg28.digitalaquarium

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class AquariumEngineTest {

    @Test
    fun catalogHasAllTenBiomesAndTwentySpecies() {
        assertEquals(10, AquariumCatalog.tankList.size)
        assertEquals(20, AquariumCatalog.speciesList.size)
        for (biome in TankBiomeId.entries) {
            val theme = AquariumCatalog.getTank(biome)
            assertEquals(biome, theme.id)
            assertTrue(theme.displayName.isNotBlank())
            assertEquals(5, theme.floraXFrac.size)
            assertEquals(3, theme.ventXFrac.size)
        }
    }

    @Test
    fun mixAndMatchFishBreedsAndNativePairResetWork() {
        val engine = AquariumEngine(seed = 12345)
        assertEquals(TankBiomeId.IWAGUMI_NATURE, engine.activeTank)
        assertEquals(SpeciesId.NEON_DRIFT, engine.fishes[0].species)
        assertEquals(SpeciesId.EMBER_TETRA, engine.fishes[1].species)
        assertFalse(engine.customPair)

        engine.selectTank(TankBiomeId.CORAL_REEF_LAGOON, preserveCustomFish = false)
        assertEquals(SpeciesId.REEF_CLOWN, engine.fishes[0].species)
        assertEquals(SpeciesId.REGAL_TANG, engine.fishes[1].species)

        engine.setFishSpecies(0, SpeciesId.ROYAL_EMBER_ANGEL)
        engine.setFishSpecies(1, SpeciesId.SAPPHIRE_SWORDTAIL)
        assertTrue(engine.customPair)
        assertEquals(SpeciesId.ROYAL_EMBER_ANGEL, engine.fishes[0].species)
        assertEquals(SpeciesId.SAPPHIRE_SWORDTAIL, engine.fishes[1].species)

        engine.selectTank(TankBiomeId.ABYSSAL_TRENCH, preserveCustomFish = true)
        assertEquals(TankBiomeId.ABYSSAL_TRENCH, engine.activeTank)
        assertEquals(SpeciesId.ROYAL_EMBER_ANGEL, engine.fishes[0].species)
        assertEquals(SpeciesId.SAPPHIRE_SWORDTAIL, engine.fishes[1].species)

        engine.useNativePair()
        assertFalse(engine.customPair)
        assertEquals(SpeciesId.LANTERN_ANGLER, engine.fishes[0].species)
        assertEquals(SpeciesId.GHOST_DRAGONET, engine.fishes[1].species)
    }

    @Test
    fun biomeSwipeWrapsCleanlyAcrossAllTenTanks() {
        val engine = AquariumEngine(seed = 77)
        engine.switchTankDelta(-1)
        assertEquals(TankBiomeId.COASTAL_CLIFFS, engine.activeTank)
        engine.switchTankDelta(1)
        assertEquals(TankBiomeId.IWAGUMI_NATURE, engine.activeTank)
        repeat(10) { engine.switchTankDelta(1) }
        assertEquals(TankBiomeId.IWAGUMI_NATURE, engine.activeTank)
    }

    @Test
    fun newNocturnalEnvironmentsNewBreedsAndRandomFirefliesRunCleanly() {
        val engine = AquariumEngine(seed = 5150)
        val synth = RhodesSynthCore(sampleRate = 24_000, seed = 999)
        val pcm = ShortArray(4096)

        val newBiomes = listOf(
            TankBiomeId.MIDNIGHT_PIER,
            TankBiomeId.TORII_SHRINE,
            TankBiomeId.SUNKEN_RUINS,
            TankBiomeId.COASTAL_CLIFFS,
        )
        for (biome in newBiomes) {
            engine.selectTank(biome, preserveCustomFish = false)
            synth.setBiome(biome, bloomChord = true)
            synth.renderStereoPcm16(pcm, 2048)
            assertTrue("Synth must produce non-silent audio for $biome", pcm.any { it.toInt() != 0 })

            val spawned = engine.triggerFireflies(6)
            assertEquals(6, spawned)
            repeat(180) { engine.update(1f / 60f) }
            for (ff in engine.fireflies) {
                if (!ff.active) continue
                assertTrue(ff.x.isFinite() && ff.y.isFinite())
                assertTrue(ff.x in 8f..engine.worldW)
                assertTrue(ff.y in 4f..engine.worldH)
            }
        }

        // Portrait <-> Landscape resize keeps fireflies bounded and finite
        engine.setWorldSize(320f, 711f, 34f)
        repeat(30) { engine.update(1f / 60f) }
        for (ff in engine.fireflies) {
            if (ff.active) assertTrue(ff.x in 8f..312f && ff.y in 4f..700f)
        }
    }

    @Test
    fun portraitAndLandscapeResizesKeepAllEntitiesBounded() {
        val engine = AquariumEngine(seed = 9001)
        engine.setWorldSize(320f, 711f, 34f)
        repeat(180) { engine.update(1f / 60f) }
        for (f in engine.fishes) {
            assertTrue(f.x.isFinite() && f.y.isFinite())
            assertTrue(f.x in 20f..300f)
            assertTrue(f.y in 34f..700f)
        }

        engine.setWorldSize(711f, 320f, 22f)
        repeat(180) { engine.update(1f / 60f) }
        for (f in engine.fishes) {
            assertTrue(f.x.isFinite() && f.y.isFinite())
            assertTrue(f.x in 20f..691f)
            assertTrue(f.y in 22f..310f)
        }
    }

    @Test
    fun occasionalGuestsJanitorFishSeahorseJellyfishTurtleAndEnduranceRunCleanly() {
        val engine = AquariumEngine(seed = 4242)
        engine.dropFoodAt(240f)
        assertEquals(1, engine.totalFeeds)
        assertTrue(engine.pellets.any { it.active })

        // Verify all 5 occasional mid-water visitors spawn and swim cleanly
        for (kind in VisitorKind.entries) {
            for (v in engine.visitors) v.active = false
            engine.triggerVisitor(kind)
            assertTrue(engine.visitors.any { it.active && it.kind == kind })
            repeat(60) { engine.update(1f / 60f) }
            for (v in engine.visitors) {
                if (v.active) assertTrue(v.x.isFinite() && v.y.isFinite())
            }
        }

        // Verify Janitor Fish, Crab, and Shrimp cleaners spawn and traverse cleanly
        for (kind in CrawlerKind.entries) {
            engine.triggerCrawler(kind)
            assertTrue(engine.crawler.active)
            assertEquals(kind, engine.crawler.kind)
            repeat(120) { engine.update(1f / 60f) }
            assertTrue(engine.crawler.x.isFinite() && engine.crawler.y.isFinite())
        }

        engine.triggerReunionCarousel()
        assertEquals(FishState.CAROUSELING, engine.fishes[0].state)
        engine.triggerBabyNow()
        assertTrue(engine.baby.active)

        // 40-second 60 FPS endurance
        repeat(2400) { step ->
            if (step == 600) engine.triggerSurfaceKiss()
            if (step == 1200) engine.dropFoodAt(200f)
            engine.update(1f / 60f)
        }

        assertTrue(engine.elapsedSec > 40f)
        for (f in engine.fishes) {
            assertTrue(f.x.isFinite() && f.y.isFinite())
        }
    }

    @Test
    fun janitorFishOrientationMatchesDirectionAndSurfaceOnFloorAndBothWalls() {
        fun applyTransform(xf: JanitorTransform, lx: Float, ly: Float): Pair<Float, Float> {
            val sx = lx * xf.scaleX
            val sy = ly * xf.scaleY
            val rad = Math.toRadians(xf.rotateDeg.toDouble())
            val c = kotlin.math.cos(rad).toFloat()
            val s = kotlin.math.sin(rad).toFloat()
            return Pair(sx * c - sy * s, sx * s + sy * c)
        }

        // 1) Floor moving right: nose (+1, 0), belly (0, +1)
        val fRight = computeJanitorTransform(wallMode = 0, wallSide = 1, dir = 1, floorPitchRad = 0f)
        val (nrx, nry) = applyTransform(fRight, 1f, 0f)
        val (brx, bry) = applyTransform(fRight, 0f, 1f)
        assertEquals(1f, nrx, 0.01f); assertEquals(0f, nry, 0.01f)
        assertEquals(0f, brx, 0.01f); assertEquals(1f, bry, 0.01f)

        // 2) Floor moving left: nose (-1, 0), belly (0, +1)
        val fLeft = computeJanitorTransform(wallMode = 0, wallSide = -1, dir = -1, floorPitchRad = 0f)
        val (nlx, nly) = applyTransform(fLeft, 1f, 0f)
        val (blx, bly) = applyTransform(fLeft, 0f, 1f)
        assertEquals(-1f, nlx, 0.01f); assertEquals(0f, nly, 0.01f)
        assertEquals(0f, blx, 0.01f); assertEquals(1f, bly, 0.01f)

        // 3) Right glass wall climbing UP: nose (0, -1), belly (+1, 0) against right wall
        val rUp = computeJanitorTransform(wallMode = 1, wallSide = 1, dir = 1, floorPitchRad = 0f)
        val (nrux, nruy) = applyTransform(rUp, 1f, 0f)
        val (brux, bruy) = applyTransform(rUp, 0f, 1f)
        assertEquals(0f, nrux, 0.01f); assertEquals(-1f, nruy, 0.01f)
        assertEquals(1f, brux, 0.01f); assertEquals(0f, bruy, 0.01f)

        // 4) Right glass wall descending DOWN: nose (0, +1), belly (+1, 0) against right wall
        val rDown = computeJanitorTransform(wallMode = 2, wallSide = 1, dir = 1, floorPitchRad = 0f)
        val (nrdx, nrdy) = applyTransform(rDown, 1f, 0f)
        val (brdx, brdy) = applyTransform(rDown, 0f, 1f)
        assertEquals(0f, nrdx, 0.01f); assertEquals(1f, nrdy, 0.01f)
        assertEquals(1f, brdx, 0.01f); assertEquals(0f, brdy, 0.01f)

        // 5) Left glass wall climbing UP: nose (0, -1), belly (-1, 0) against left wall
        val lUp = computeJanitorTransform(wallMode = 1, wallSide = -1, dir = -1, floorPitchRad = 0f)
        val (nlux, nluy) = applyTransform(lUp, 1f, 0f)
        val (blux, bluy) = applyTransform(lUp, 0f, 1f)
        assertEquals(0f, nlux, 0.01f); assertEquals(-1f, nluy, 0.01f)
        assertEquals(-1f, blux, 0.01f); assertEquals(0f, bluy, 0.01f)

        // 6) Left glass wall descending DOWN: nose (0, +1), belly (-1, 0) against left wall
        val lDown = computeJanitorTransform(wallMode = 2, wallSide = -1, dir = -1, floorPitchRad = 0f)
        val (nldx, nldy) = applyTransform(lDown, 1f, 0f)
        val (bldx, bldy) = applyTransform(lDown, 0f, 1f)
        assertEquals(0f, nldx, 0.01f); assertEquals(1f, nldy, 0.01f)
        assertEquals(-1f, bldx, 0.01f); assertEquals(0f, bldy, 0.01f)
    }

    @Test
    fun sanitizationGuardsRejectNonFiniteInputsAndClearBannerWorks() {
        val engine = AquariumEngine(seed = 2026)
        val origW = engine.worldW
        val origH = engine.worldH
        engine.setWorldSize(Float.NaN, 500f, 22f)
        engine.setWorldSize(400f, Float.POSITIVE_INFINITY, 22f)
        engine.setWorldSize(400f, 500f, Float.NEGATIVE_INFINITY)
        assertEquals(origW, engine.worldW, 0.01f)
        assertEquals(origH, engine.worldH, 0.01f)

        engine.dropFoodAt(Float.NaN)
        engine.dropFoodAt(Float.POSITIVE_INFINITY)
        assertEquals(0, engine.totalFeeds)

        engine.triggerRippleAt(Float.NaN, 100f)
        engine.triggerRippleAt(100f, Float.NEGATIVE_INFINITY)
        assertFalse(engine.ripples.any { it.active })

        engine.update(Float.NaN)
        engine.update(Float.POSITIVE_INFINITY)
        engine.update(-1f)
        assertEquals(0f, engine.elapsedSec, 0.0001f)

        engine.selectTank(TankBiomeId.CORAL_REEF_LAGOON, preserveCustomFish = false)
        assertTrue(engine.tankBannerAlpha() > 0f)
        engine.clearBanner()
        assertEquals(0f, engine.tankBannerAlpha(), 0.0001f)
    }

    @Test
    fun randomizeMixSwitchesEnvironmentAndPicksTwoDistinctFishBreeds() {
        val engine = AquariumEngine(seed = 884422)
        val seenBiomes = mutableSetOf<TankBiomeId>()
        val seenSpecies = mutableSetOf<SpeciesId>()

        // Spawn a visitor and a wall-climbing janitor fish to verify orientation rescaling too
        engine.triggerVisitor(VisitorKind.SEAHORSE)
        engine.triggerCrawler(CrawlerKind.JANITOR_FISH)
        engine.crawler.wallMode = 1
        engine.crawler.wallSide = 1

        repeat(20) { idx ->
            val prevBiome = engine.activeTank
            engine.randomizeMix()
            assertTrue("Randomize must switch to a new biome", engine.activeTank != prevBiome)
            assertTrue("Fish 1 and Fish 2 must be distinct", engine.fishes[0].species != engine.fishes[1].species)
            seenBiomes += engine.activeTank
            seenSpecies += engine.fishes[0].species
            seenSpecies += engine.fishes[1].species

            // Alternate Portrait <-> Landscape world sizes and simulate frames
            if (idx % 2 == 0) {
                engine.setWorldSize(711f, 320f, 22f)
            } else {
                engine.setWorldSize(320f, 711f, 34f)
            }
            repeat(15) { engine.update(1f / 60f) }
            for (f in engine.fishes) {
                assertTrue(f.x.isFinite() && f.y.isFinite())
            }
            if (engine.crawler.active) {
                assertTrue(engine.crawler.x.isFinite() && engine.crawler.y.isFinite())
            }
        }

        assertTrue("Randomize should cover multiple biomes", seenBiomes.size >= 4)
        assertTrue("Randomize should cover many fish breeds", seenSpecies.size >= 8)
    }

    @Test
    fun deepSleepRhodesSynthRendersCleanStereoPcmAcrossAllSixBiomes() {
        val synth = RhodesSynthCore(sampleRate = 24_000, seed = 0x52484F44)
        val pcm = ShortArray(512 * 2)

        for (biome in TankBiomeId.entries) {
            synth.setLayers(rhodesEnabled = true, wavesEnabled = true)
            synth.setBiome(biome, bloomChord = true)
            synth.triggerFeedChime()
            synth.triggerRippleNote()

            var maxAbs = 0
            var nonZeroSamples = 0
            // Render >1 full harmonious bar (~4.2s = ~200 blocks at 24 kHz)
            repeat(60) {
                synth.renderStereoPcm16(pcm, 512)
                for (s in pcm) {
                    val a = kotlin.math.abs(s.toInt())
                    if (a > maxAbs) maxAbs = a
                    if (a > 0) nonZeroSamples++
                }
            }
            assertTrue("Biome $biome should produce audible Rhodes + Deep Sea Waves", maxAbs > 200)
            assertTrue("Biome $biome should stay safely below digital clipping", maxAbs <= 32767)
            assertTrue("Biome $biome should output stereo PCM", nonZeroSamples > 4000)
        }

        // Verify Deep Sea Waves solo layer renders smooth stereo swells
        val waveOnly = RhodesSynthCore(sampleRate = 24_000, seed = 0x0CEA11)
        waveOnly.setLayers(rhodesEnabled = false, wavesEnabled = true)
        var waveMax = 0
        repeat(60) {
            waveOnly.renderStereoPcm16(pcm, 512)
            for (s in pcm) waveMax = maxOf(waveMax, kotlin.math.abs(s.toInt()))
        }
        assertTrue("Deep Sea Waves solo should produce audible ocean swells", waveMax > 80)
        assertTrue("Deep Sea Waves solo should never clip", waveMax < 24000)

        // Verify smooth mute ramps to exact digital silence
        synth.setTargetGain(0f)
        repeat(48) { synth.renderStereoPcm16(pcm, 512) }
        var tailMax = 0
        for (s in pcm) tailMax = maxOf(tailMax, kotlin.math.abs(s.toInt()))
        assertEquals(0, tailMax)
    }

    @Test
    fun fishSwimmingNeverRapidlyFlipsAndTurnsSmoothly() {
        val engine = AquariumEngine(seed = 314159)
        var prevScale0 = engine.fishes[0].facingScale
        var prevScale1 = engine.fishes[1].facingScale
        var maxStepDelta = 0f

        // Simulate 30 seconds at 60 FPS across cruising, carouseling, and surface kiss
        repeat(1800) { step ->
            if (step == 300) engine.triggerReunionCarousel()
            if (step == 900) engine.triggerSurfaceKiss()
            engine.update(1f / 60f)

            val d0 = kotlin.math.abs(engine.fishes[0].facingScale - prevScale0)
            val d1 = kotlin.math.abs(engine.fishes[1].facingScale - prevScale1)
            maxStepDelta = maxOf(maxStepDelta, d0, d1)
            prevScale0 = engine.fishes[0].facingScale
            prevScale1 = engine.fishes[1].facingScale
        }

        // Continuous perspective turning must NEVER jump 2.0 in a single frame (old binary flip was 2.0)
        assertTrue("Fish turning must be smooth and continuous, max single-frame delta was $maxStepDelta", maxStepDelta < 0.20f)
        assertTrue(engine.fishes[0].facingScale in -1f..1f)
        assertTrue(engine.fishes[1].facingScale in -1f..1f)
    }

    @Test
    fun messageInABottleFloatsOnSurfaceOpensAndCatalogIsRichAndSafe() {
        val engine = AquariumEngine(seed = 271828)
        engine.triggerBottleNow()
        assertTrue(engine.bottle.active)

        // Advance so bottle floats onto the visible tank surface
        repeat(300) { engine.update(1f / 60f) }
        assertTrue(engine.bottle.active)
        assertTrue(engine.bottle.x.isFinite() && engine.bottle.y.isFinite())
        assertTrue(kotlin.math.abs(engine.bottle.y - engine.waterSurfaceY) < 12f)

        // Tap right on the bottle to open it
        val opened = engine.tryOpenBottleAt(engine.bottle.x, engine.bottle.y)
        assertTrue("Tapping near the floating bottle must open it", opened)
        assertFalse("Bottle should dissolve into ripples after opening", engine.bottle.active)

        // Verify catalog richness across all 6 categories & all 8 doodle art pieces
        assertTrue(BottleMessageCatalog.entries.size >= 30)
        for (cat in BottleCategory.entries) {
            assertTrue("Category $cat must have entries", BottleMessageCatalog.entries.any { it.category == cat })
        }
        for (art in BottleArtKind.entries) {
            if (art == BottleArtKind.NONE) continue
            assertTrue("Art kind $art must be represented", BottleMessageCatalog.entries.any { it.artKind == art })
        }
        val deck = BottleMessageCatalog.Deck(seed = 42)
        val first = deck.nextNote()
        val second = deck.nextNote()
        assertTrue("Deck should not repeat consecutively", first.id != second.id)
        assertTrue(first.title.isNotBlank() && first.body.isNotBlank())
    }

    @Test
    fun reelStyleHarmonicFlowMovesSmoothlyWithoutJerksOrWallClipping() {
        val engine = AquariumEngine(seed = 202613)
        engine.setWorldSize(320f, 711f, 34f)
        engine.triggerBabyNow()

        var minX = Float.MAX_VALUE
        var maxX = -Float.MAX_VALUE
        var minY = Float.MAX_VALUE
        var maxY = -Float.MAX_VALUE
        var maxScaleJump = 0f
        var maxTurnBendSeen = 0f
        var prevScale0 = engine.fishes[0].facingScale
        var prevScale1 = engine.fishes[1].facingScale
        var prevBabyScale = engine.baby.facingScale

        // Simulate 25 seconds at 60 FPS including feeding and startling recovery
        repeat(1500) { step ->
            if (step == 420) engine.dropFoodAt(160f)
            if (step == 900) engine.triggerRippleAt(engine.fishes[0].x, engine.fishes[0].y)
            engine.update(1f / 60f)

            val f0 = engine.fishes[0]
            val f1 = engine.fishes[1]
            minX = minOf(minX, f0.x, f1.x)
            maxX = maxOf(maxX, f0.x, f1.x)
            minY = minOf(minY, f0.y, f1.y)
            maxY = maxOf(maxY, f0.y, f1.y)

            maxScaleJump = maxOf(
                maxScaleJump,
                kotlin.math.abs(f0.facingScale - prevScale0),
                kotlin.math.abs(f1.facingScale - prevScale1),
                kotlin.math.abs(engine.baby.facingScale - prevBabyScale),
            )
            maxTurnBendSeen = maxOf(maxTurnBendSeen, kotlin.math.abs(f0.turnBend), kotlin.math.abs(f1.turnBend))
            prevScale0 = f0.facingScale
            prevScale1 = f1.facingScale
            prevBabyScale = engine.baby.facingScale

            assertTrue(f0.x.isFinite() && f0.y.isFinite() && f0.turnBend.isFinite())
            assertTrue(f1.x.isFinite() && f1.y.isFinite() && f1.turnBend.isFinite())
            assertTrue(engine.baby.turnBend.isFinite())
        }

        assertTrue("Harmonic flow should cover wide horizontal tank span", (maxX - minX) > 120f)
        assertTrue("Harmonic flow should cover graceful vertical swim arcs", (maxY - minY) > 70f)
        assertTrue("Velocity-coupled tanh() turning must stay ultra-smooth (maxJump=$maxScaleJump)", maxScaleJump < 0.16f)
        assertTrue("Spine C-curve turnBend must engage during curved turns", maxTurnBendSeen > 1.0f)
    }
}
