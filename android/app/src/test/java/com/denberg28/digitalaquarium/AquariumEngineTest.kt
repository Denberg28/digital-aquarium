package com.denberg28.digitalaquarium

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class AquariumEngineTest {

    @Test
    fun catalogHasAllSixBiomesAndFourteenSpecies() {
        assertEquals(6, AquariumCatalog.tankList.size)
        assertEquals(14, AquariumCatalog.speciesList.size)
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

        engine.setFishSpecies(0, SpeciesId.KOHAKU_KOI)
        engine.setFishSpecies(1, SpeciesId.ROSE_BETTA)
        assertTrue(engine.customPair)
        assertEquals(SpeciesId.KOHAKU_KOI, engine.fishes[0].species)
        assertEquals(SpeciesId.ROSE_BETTA, engine.fishes[1].species)

        engine.selectTank(TankBiomeId.ABYSSAL_TRENCH, preserveCustomFish = true)
        assertEquals(TankBiomeId.ABYSSAL_TRENCH, engine.activeTank)
        assertEquals(SpeciesId.KOHAKU_KOI, engine.fishes[0].species)
        assertEquals(SpeciesId.ROSE_BETTA, engine.fishes[1].species)

        engine.useNativePair()
        assertFalse(engine.customPair)
        assertEquals(SpeciesId.LANTERN_ANGLER, engine.fishes[0].species)
        assertEquals(SpeciesId.GHOST_DRAGONET, engine.fishes[1].species)
    }

    @Test
    fun biomeSwipeWrapsCleanlyAcrossAllSixTanks() {
        val engine = AquariumEngine(seed = 77)
        engine.switchTankDelta(-1)
        assertEquals(TankBiomeId.AMAZON_BLACKWATER, engine.activeTank)
        engine.switchTankDelta(1)
        assertEquals(TankBiomeId.IWAGUMI_NATURE, engine.activeTank)
        repeat(6) { engine.switchTankDelta(1) }
        assertEquals(TankBiomeId.IWAGUMI_NATURE, engine.activeTank)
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
}
