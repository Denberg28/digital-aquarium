package com.denberg28.pixelbone

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import kotlin.math.abs

class CampfireEngineTest {

    @Test
    fun catalogHasSixBiomesAndSixArmoredSkeletonStyles() {
        assertEquals(6, CampfireCatalog.biomeList.size)
        assertEquals(6, CampfireCatalog.skeletonList.size)
        for (b in CampBiomeId.entries) {
            val y = CampfireCatalog.groundSurfaceY(160f, 320f, 450f, b)
            assertTrue(y.isFinite() && y in 420f..480f)
        }
        for (s in CampfireCatalog.skeletonList) {
            assertNotEquals(0, s.armorPlate)
            assertNotEquals(0, s.armorEdge)
            assertNotEquals(0, s.armorTrim)
            assertNotEquals(0, s.leatherDark)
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
    fun smoothPropTransitionsLogHopArcFirewoodTossAndGazingWorkNaturally() {
        val engine = CampfireEngine(seed = 99L)
        var harpPlucks = 0
        var beerSips = 0
        var woodAdds = 0
        engine.onHarpPluck = { harpPlucks++ }
        engine.onBeerSip = { beerSips++ }
        engine.onWoodAdded = { woodAdds++ }

        // 1. Firewood toss (ADD_WOOD): equips log -> holds -> launches tossedLog -> lands & stokes fire!
        engine.requestActivity(SkeletonPose.ADD_WOOD, duration = 4.5f, targetSeat = SeatPosition.ON_LOG)
        assertEquals(SkeletonPose.ADD_WOOD, engine.heroPose)
        assertEquals(ActivityStage.EQUIPPING, engine.activityStage)
        var sawHoldingWood = false
        var sawFlyingLog = false
        repeat(240) {
            engine.update(1f / 60f)
            if (engine.holdingFirewood) sawHoldingWood = true
            if (engine.tossedLog.active) sawFlyingLog = true
        }
        assertTrue("Marrow should hold split firewood before tossing", sawHoldingWood)
        assertTrue("ADD_WOOD should launch spinning tossedLog toward bonfire", sawFlyingLog)
        assertTrue("Landing tossedLog should invoke onWoodAdded callback (count=$woodAdds)", woodAdds >= 1)

        // 2. Smooth 3-phase transition from DRINK_BEER -> PLAY_HARP (STOWING -> RESTING -> EQUIPPING -> PERFORMING)
        engine.requestActivity(SkeletonPose.DRINK_BEER, duration = 8.0f, targetSeat = SeatPosition.ON_LOG)
        repeat(180) { engine.update(1f / 60f) } // equips and takes a sip
        assertEquals(SkeletonPose.DRINK_BEER, engine.heroPose)
        assertEquals(ActivityStage.PERFORMING, engine.activityStage)
        assertTrue("Beer sip callback should trigger once equipped", beerSips >= 1)
        assertTrue("Beer drips should fall through Marrow's ribs", engine.ribDrips.any { it.active || it.age > 0f })

        // Request PLAY_HARP + seat shift to BELOW_LOG -> must stow beer first & hop clear of log!
        engine.requestActivity(SkeletonPose.PLAY_HARP, duration = 10.0f, targetSeat = SeatPosition.BELOW_LOG)
        assertEquals(ActivityStage.STOWING, engine.activityStage)
        assertEquals(SkeletonPose.PLAY_HARP, engine.pendingPose)
        assertTrue("Seat hop transition should activate", engine.seatTransitioning)

        var sawResting = false
        var sawEquippingHarp = false
        var maxHopArc = 0f
        repeat(300) {
            engine.update(1f / 60f)
            if (engine.activityStage == ActivityStage.RESTING) sawResting = true
            if (engine.heroPose == SkeletonPose.PLAY_HARP && engine.activityStage == ActivityStage.EQUIPPING) {
                sawEquippingHarp = true
            }
            if (engine.seatHopArc > maxHopArc) maxHopArc = engine.seatHopArc
        }
        assertTrue("Should pause briefly in RESTING between stowing beer and grabbing harp", sawResting)
        assertTrue("Should reach to equip harp smoothly", sawEquippingHarp)
        assertEquals(SkeletonPose.PLAY_HARP, engine.heroPose)
        assertEquals(ActivityStage.PERFORMING, engine.activityStage)
        assertTrue("Seat hop arc should lift Marrow clear of the log (maxHopArc=$maxHopArc)", maxHopArc > 8f)
        assertTrue("seatBlend should finish smoothly at BELOW_LOG (${engine.seatBlend})", engine.seatBlend > 0.98f)
        assertEquals(0f, engine.seatHopArc, 0.01f)
        assertTrue("Harp plucks should trigger while performing PLAY_HARP (count=$harpPlucks)", harpPlucks >= 2)
        assertTrue(engine.harpSparks.any { it.active || it.age > 0f })

        // 3. Living gazes (Moon & Surroundings) smoothly tilt head & shift eye look
        engine.requestActivity(SkeletonPose.GAZE_MOON, duration = 6.0f)
        repeat(240) { engine.update(1f / 60f) }
        assertEquals(SkeletonPose.GAZE_MOON, engine.heroPose)
        assertTrue("Gazing at moon should look upward (${engine.eyeLookY})", engine.eyeLookY < -0.35f)
        assertTrue("Gazing at moon should tilt skull back (${engine.headTiltDeg})", engine.headTiltDeg < -10f)

        engine.requestActivity(SkeletonPose.GAZE_SURROUNDINGS, duration = 8.0f)
        repeat(90) { engine.update(1f / 60f) }
        assertEquals(SkeletonPose.GAZE_SURROUNDINGS, engine.heroPose)
        assertTrue("Initial surroundings scan looks toward dark pines (${engine.eyeLookX})", engine.eyeLookX < -0.2f)
    }

    @Test
    fun tappingBonfireSwordHeroAndSkyRespondsCleanly() {
        val engine = CampfireEngine(seed = 101L)

        val resFire = engine.handleTapAt(engine.fireX, engine.fireY - 12f)
        assertEquals(CampfireEngine.TapResult.BONFIRE_STOKED, resFire)
        assertTrue(engine.fireIntensity > 1.2f)
        assertTrue(engine.activeEmberCount() > 0)

        val resSword = engine.handleTapAt(engine.swordX, engine.swordY - 22f)
        assertEquals(CampfireEngine.TapResult.SWORD_GLINT, resSword)

        val effHeroX = engine.heroX + engine.hipOffX
        val effHeroY = engine.heroY + engine.hipOffY
        val resHero = engine.handleTapAt(effHeroX, effHeroY - 22f)
        assertEquals(CampfireEngine.TapResult.HERO_REACTED, resHero)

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
    fun bonfireHarpAndWoodTossSoundEngineSynthesizesCleanAudibleStereoPcm() {
        val synth = BonfireSynthCore(seed = 777)
        synth.bonfireEnabled = true
        synth.chordsEnabled = true
        synth.triggerStokeCrackle()
        synth.triggerHarpPluck(2)
        synth.triggerBeerClink()
        synth.triggerWoodToss()

        val pcm = ShortArray(2048 * 2)
        var peak = 0
        repeat(6) {
            synth.renderInterleaved(pcm, 2048)
            for (s in pcm) {
                val a = abs(s.toInt())
                if (a > peak) peak = a
            }
        }
        assertTrue("Bonfire + harp + wood-toss synth should produce clean audible PCM (peak=$peak)", peak in 400..32767)
    }
}
