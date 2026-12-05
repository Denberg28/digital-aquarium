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
    fun tappingBonfireSwordHeroAndSkyTriggersAllNewActivitiesAndBelowLogLounging() {
        val engine = CampfireEngine(seed = 99L)
        var harpPlucks = 0
        var beerSips = 0
        engine.onHarpPluck = { harpPlucks++ }
        engine.onBeerSip = { beerSips++ }

        val resFire = engine.handleTapAt(engine.fireX, engine.fireY - 12f)
        assertEquals(CampfireEngine.TapResult.BONFIRE_STOKED, resFire)
        assertTrue(engine.fireIntensity > 1.2f)
        assertTrue(engine.activeEmberCount() > 0)

        // Tap pierced sword beside fire
        val resSword = engine.handleTapAt(engine.swordX, engine.swordY - 22f)
        assertEquals(CampfireEngine.TapResult.SWORD_GLINT, resSword)

        // Tap 1 on Marrow -> DRINK_BEER (ON_LOG) + comical beer/foam rib drips
        assertEquals(CampfireEngine.TapResult.HERO_REACTED, engine.handleTapAt(engine.heroX, engine.heroY - 24f))
        assertEquals(SkeletonPose.DRINK_BEER, engine.heroPose)
        assertEquals(SeatPosition.ON_LOG, engine.seatPosition)
        assertTrue(beerSips >= 1)
        repeat(120) { engine.update(1f / 60f) }
        assertTrue(engine.ribDrips.any { it.active || it.age > 0f })

        // Tap 2 on Marrow -> READ_BOOK (BELOW_LOG) + smooth seatBlend transition + page turns
        assertEquals(CampfireEngine.TapResult.HERO_REACTED, engine.handleTapAt(engine.heroX, engine.heroY - 24f))
        assertEquals(SkeletonPose.READ_BOOK, engine.heroPose)
        assertEquals(SeatPosition.BELOW_LOG, engine.seatPosition)
        repeat(180) { engine.update(1f / 60f) }
        assertTrue("seatBlend should glide smoothly toward 1.0 when sitting below log (${engine.seatBlend})", engine.seatBlend > 0.85f)

        // Tap 3 on Marrow -> PLAY_HARP + musical harp sparks & pluck callbacks
        val effHeroX = engine.heroX + engine.seatBlend * 8f
        val effHeroY = engine.heroY + engine.seatBlend * 12f
        assertEquals(CampfireEngine.TapResult.HERO_REACTED, engine.handleTapAt(effHeroX, effHeroY - 24f))
        assertEquals(SkeletonPose.PLAY_HARP, engine.heroPose)
        repeat(150) { engine.update(1f / 60f) }
        assertTrue("Harp plucks should trigger during PLAY_HARP (count=$harpPlucks)", harpPlucks >= 2)
        assertTrue(engine.harpSparks.any { it.active || it.age > 0f })

        val resSky = engine.handleTapAt(engine.worldW * 0.5f, engine.worldH * 0.18f)
        assertEquals(CampfireEngine.TapResult.FOREST_SPARK, resSky)
        assertTrue(engine.shootingStar.active)
    }

    @Test
    fun enduranceFirefliesSmokeEmbersAndOrientationResizesStayCleanAndBounded() {
        val engine = CampfireEngine(seed = 1234L)
        engine.setWorldSize(320f, 640f)
        repeat(600) { step ->
            if (step == 200) engine.setWorldSize(640f, 320f)
            if (step == 400) engine.setWorldSize(320f, 640f)
            engine.update(1f / 30f)
        }
        assertTrue(engine.activeFireflyCount() in 1..CampfireEngine.MAX_FIREFLIES)
        assertTrue(engine.activeEmberCount() in 1..CampfireEngine.MAX_EMBERS)
        assertTrue(engine.activeSmokeCount() in 1..CampfireEngine.MAX_SMOKE)
        for (ff in engine.fireflies) {
            if (ff.active) {
                assertTrue(ff.x.isFinite() && ff.y.isFinite())
                assertTrue(ff.x in 0f..engine.worldW)
                assertTrue(ff.y in 0f..engine.worldH)
            }
        }
        engine.setWorldSize(Float.NaN, Float.POSITIVE_INFINITY)
        engine.update(Float.NaN)
        assertTrue(engine.worldW.isFinite() && engine.fireIntensity.isFinite())
    }

    @Test
    fun bonfireAndHarpSoundEngineSynthesizesCleanAudibleStereoPcm() {
        val synth = BonfireSynthCore(seed = 777)
        synth.bonfireEnabled = true
        synth.chordsEnabled = true
        synth.triggerStokeCrackle()
        synth.triggerHarpPluck(2)
        synth.triggerBeerClink()

        val pcm = ShortArray(2048 * 2)
        var peak = 0
        repeat(6) {
            synth.renderInterleaved(pcm, 2048)
            for (s in pcm) {
                val a = abs(s.toInt())
                if (a > peak) peak = a
            }
        }
        assertTrue("Bonfire + harp synth should produce clean audible PCM (peak=$peak)", peak in 400..32767)
    }
}
