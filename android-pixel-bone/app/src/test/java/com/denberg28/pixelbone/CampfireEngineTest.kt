package com.denberg28.pixelbone

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import kotlin.math.abs

class CampfireEngineTest {

    @Test
    fun catalogHasSixBiomesAndSixSkeletonStyles() {
        assertEquals(6, CampfireCatalog.biomeList.size)
        assertEquals(6, CampfireCatalog.skeletonList.size)
        for (b in CampBiomeId.entries) {
            val y = CampfireCatalog.groundSurfaceY(160f, 320f, 450f, b)
            assertTrue(y.isFinite() && y in 420f..480f)
        }
    }

    @Test
    fun biomeCycleWrapsAndRandomizeMixPicksDistinctBiomeAndStyle() {
        val engine = CampfireEngine(seed = 42L)
        assertEquals(CampBiomeId.WHISPERING_PINES, engine.activeBiome)
        assertEquals(CampBiomeId.MISTY_LAKE, engine.cycleBiome(-1))
        assertEquals(CampBiomeId.WHISPERING_PINES, engine.cycleBiome(1))

        repeat(15) {
            val prevBiome = engine.activeBiome
            val prevStyle = engine.activeStyle
            val (nextBiome, nextStyle) = engine.randomizeMix()
            assertNotEquals(prevBiome, nextBiome)
            assertNotEquals(prevStyle, nextStyle)
        }
    }

    @Test
    fun tappingBonfireHeroAndSkyTriggersExpectedReactions() {
        val engine = CampfireEngine(seed = 99L)
        val resFire = engine.handleTapAt(engine.fireX, engine.fireY - 12f)
        assertEquals(CampfireEngine.TapResult.BONFIRE_STOKED, resFire)
        assertTrue(engine.fireIntensity > 1.2f)
        assertTrue(engine.activeEmberCount() > 0)

        val resHero = engine.handleTapAt(engine.heroX, engine.heroY - 26f)
        assertEquals(CampfireEngine.TapResult.HERO_REACTED, resHero)
        assertEquals(SkeletonPose.WAVE_HELLO, engine.heroPose)

        val resHero2 = engine.handleTapAt(engine.heroX, engine.heroY - 26f)
        assertEquals(CampfireEngine.TapResult.HERO_REACTED, resHero2)
        assertEquals(SkeletonPose.SIP_MUG, engine.heroPose)

        // Advance simulation during mug-sip and verify comical rib-drips spawn & remain finite
        repeat(120) { engine.update(1f / 60f) }
        assertTrue(engine.ribDrips.any { it.active || it.age > 0f })

        val resSky = engine.handleTapAt(engine.worldW * 0.5f, engine.worldH * 0.18f)
        assertEquals(CampfireEngine.TapResult.FOREST_SPARK, resSky)
        assertTrue(engine.shootingStar.active)
    }

    @Test
    fun enduranceFirefliesEmbersAndOrientationResizesStayCleanAndBounded() {
        val engine = CampfireEngine(seed = 1234L)
        engine.setWorldSize(320f, 640f)
        repeat(600) { step ->
            if (step == 200) engine.setWorldSize(640f, 320f)
            if (step == 400) engine.setWorldSize(320f, 640f)
            engine.update(1f / 30f)
        }
        assertTrue(engine.activeFireflyCount() in 1..CampfireEngine.MAX_FIREFLIES)
        assertTrue(engine.activeEmberCount() in 1..CampfireEngine.MAX_EMBERS)
        for (ff in engine.fireflies) {
            if (ff.active) {
                assertTrue(ff.x.isFinite() && ff.y.isFinite())
                assertTrue(ff.x in 0f..engine.worldW)
                assertTrue(ff.y in 0f..engine.worldH)
            }
        }
        // Non-finite input guard
        engine.setWorldSize(Float.NaN, Float.POSITIVE_INFINITY)
        engine.update(Float.NaN)
        assertTrue(engine.worldW.isFinite() && engine.fireIntensity.isFinite())
    }

    @Test
    fun bonfireSoundEngineSynthesizesCleanAudibleStereoPcm() {
        val synth = BonfireSynthCore(seed = 777)
        synth.bonfireEnabled = true
        synth.chordsEnabled = true
        synth.triggerStokeCrackle()

        val pcm = ShortArray(2048 * 2)
        var peak = 0
        repeat(6) {
            synth.renderInterleaved(pcm, 2048)
            for (s in pcm) {
                val a = abs(s.toInt())
                if (a > peak) peak = a
            }
        }
        assertTrue("Bonfire + forest synth should produce clean audible PCM (peak=$peak)", peak in 400..32767)
    }
}
