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
        repeat(420) {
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
        assertTrue("Seat shift lift should clear the log naturally (maxHopArc=$maxHopArc)", maxHopArc > 6f)
        assertTrue("seatBlend should finish smoothly at BELOW_LOG (${engine.seatBlend})", engine.seatBlend > 0.98f)
        assertEquals(0f, engine.seatHopArc, 0.01f)
        assertTrue("Harp plucks should trigger while performing PLAY_HARP (count=$harpPlucks)", harpPlucks >= 2)
        assertTrue(engine.harpSparks.any { it.active || it.age > 0f })

        // 3. Living gazes (Moon & Surroundings) smoothly tilt head & shift eye look
        engine.requestActivity(SkeletonPose.GAZE_MOON, duration = 6.0f)
        repeat(260) { engine.update(1f / 60f) }
        assertEquals(SkeletonPose.GAZE_MOON, engine.heroPose)
        assertTrue("Gazing at moon should look upward (${engine.eyeLookY})", engine.eyeLookY < -0.35f)
        assertTrue("Gazing at moon should tilt skull back (${engine.headTiltDeg})", engine.headTiltDeg < -10f)

        engine.requestActivity(SkeletonPose.GAZE_SURROUNDINGS, duration = 8.0f)
        repeat(90) { engine.update(1f / 60f) }
        assertEquals(SkeletonPose.GAZE_SURROUNDINGS, engine.heroPose)
        assertTrue("Initial surroundings scan looks toward dark pines (${engine.eyeLookX})", engine.eyeLookX < -0.2f)
    }

    @Test
    fun calmRestingPacingReturnsToQuietRestAfterPropsAndCommitsToSeat() {
        val engine = CampfireEngine(seed = 2026L)
        engine.requestActivity(SkeletonPose.READ_BOOK, duration = 4.0f, targetSeat = SeatPosition.ON_LOG)
        // Finish equipping (0.95s) + performing (4.0s) + stowing/resting (~1.8s)
        repeat(480) { engine.update(1f / 60f) }
        // Must return to a calm hands-free resting pose (never snap straight into another prop or seat change!)
        assertTrue(
            "After READ_BOOK finishes, Marrow should return to quiet rest (got ${engine.heroPose})",
            engine.heroPose in setOf(
                SkeletonPose.GAZE_FIRE,
                SkeletonPose.WARM_HANDS,
                SkeletonPose.STARGAZE_BACK,
                SkeletonPose.GAZE_SURROUNDINGS,
                SkeletonPose.GAZE_MOON,
                SkeletonPose.DOZE_NOD,
            ),
        )
        assertEquals("Should remain committed to current seat after 1 activity", SeatPosition.ON_LOG, engine.seatPosition)
    }

    @Test
    fun backViewStargazingAndThreeBeatBackpackFetchReturnAndSmoothBlinkWorkCleanly() {
        val engine = CampfireEngine(seed = 707L)

        // 1. Back-view stargazing smoothly turns Marrow around on the log & pivots cleanly back
        engine.requestActivity(SkeletonPose.STARGAZE_BACK, duration = 12.0f)
        assertEquals(SeatPosition.ON_LOG, engine.seatPosition)
        repeat(150) { engine.update(1f / 60f) } // 2.5s
        assertTrue("STARGAZE_BACK should smoothly blend backViewBlend > 0.85 (got ${engine.backViewBlend})", engine.backViewBlend > 0.85f)

        // 2. 3-beat physical backpack fetch (EQUIPPING): reaches empty first (propBlend == 0), then carries forward (propBlend == 1)
        engine.requestActivity(SkeletonPose.READ_BOOK, duration = 10.0f, targetSeat = SeatPosition.ON_LOG)
        assertEquals(ActivityStage.EQUIPPING, engine.activityStage)
        var sawEmptyReach = false
        var sawCarriedIn = false
        repeat(90) { // 1.5s covers 1.35s EQUIPPING
            engine.update(1f / 60f)
            if (engine.activityStage == ActivityStage.EQUIPPING) {
                if (engine.stageProgress in 0.15f..0.38f && engine.propBlend < 0.05f) sawEmptyReach = true
                if (engine.stageProgress > 0.68f && engine.propBlend > 0.90f) sawCarriedIn = true
            }
        }
        assertTrue("EQUIPPING should reach empty back toward pack before grasping prop", sawEmptyReach)
        assertTrue("EQUIPPING should visibly carry grasped prop forward to hands", sawCarriedIn)
        assertTrue("backViewBlend should smoothly turn back to profile (< 0.15)", engine.backViewBlend < 0.15f)

        // 3. 3-beat physical backpack return (STOWING): carries prop back while holding (propBlend == 1), then tucks into pack (propBlend -> 0)
        engine.requestActivity(SkeletonPose.GAZE_FIRE, duration = 8.0f, targetSeat = SeatPosition.ON_LOG)
        assertEquals(ActivityStage.STOWING, engine.activityStage)
        var sawCarryBack = false
        var sawEmptyReturn = false
        repeat(90) {
            engine.update(1f / 60f)
            if (engine.activityStage == ActivityStage.STOWING) {
                if (engine.stageProgress in 0.15f..0.46f && engine.propBlend > 0.95f) sawCarryBack = true
                if (engine.stageProgress > 0.80f && engine.propBlend < 0.05f) sawEmptyReturn = true
            }
        }
        assertTrue("STOWING should keep holding prop while carrying it back to pack", sawCarryBack)
        assertTrue("STOWING should tuck prop into pack before returning empty hand", sawEmptyReturn)

        // 4. Continuous smooth sine-arch blink (intermediate values between 0.05 and 0.95 observed over several seconds)
        var sawPartialBlink = false
        repeat(420) {
            engine.update(1f / 60f)
            if (engine.heroBlink in 0.10f..0.90f) sawPartialBlink = true
        }
        assertTrue("Blink should animate smoothly through intermediate eyelid states", sawPartialBlink)
    }

    @Test
    fun owlCruisesSmoothlyAcrossMultipleWaypointsLikePixelPondFish() {
        val engine = CampfireEngine(seed = 31415L)
        engine.setWorldSize(320f, 640f)
        engine.spawnOwlFlight()
        assertTrue(engine.owl.active)

        var prevX = engine.owl.x
        var prevY = engine.owl.y
        var totalTravel = 0f
        var minX = Float.POSITIVE_INFINITY
        var maxX = Float.NEGATIVE_INFINITY
        var sawBank = false
        var sawGlide = false
        var maxGlideBlend = 0f

        repeat(600) { // 10 seconds of serene nocturnal flight
            engine.update(1f / 60f)
            if (engine.owl.active) {
                val dx = engine.owl.x - prevX
                val dy = engine.owl.y - prevY
                totalTravel += kotlin.math.hypot(dx, dy)
                prevX = engine.owl.x
                prevY = engine.owl.y
                if (engine.owl.x < minX) minX = engine.owl.x
                if (engine.owl.x > maxX) maxX = engine.owl.x
                if (abs(engine.owl.bankDeg) > 1.5f) sawBank = true
                if (engine.owl.isGliding) sawGlide = true
                if (engine.owl.glideBlend > maxGlideBlend) maxGlideBlend = engine.owl.glideBlend
            }
        }
        assertTrue("Owl should cruise smoothly across the sky instead of staying still (travel=$totalTravel)", totalTravel > 180f)
        assertTrue("Owl should sweep widely across sky width (span=${maxX - minX})", (maxX - minX) > 95f)
        assertTrue("Owl should bank organically into curved turns", sawBank)
        assertTrue("Owl should alternate between slow wingbeats and serene glides", sawGlide)
        assertTrue("Owl should smoothly blend into outstretched glide wings (maxGlideBlend=$maxGlideBlend)", maxGlideBlend > 0.35f)
    }

    @Test
    fun wolfCompanionVisitsRandomlyStretchesCurlsToSleepReactsToPetAndDepartsOutOfView() {
        val engine = CampfireEngine(seed = 2027L)
        engine.setWorldSize(320f, 640f)

        // 1. Starts away / out of view, then randomly visits the clearing on its own!
        assertEquals(WolfState.AWAY, engine.wolf.state)
        assertTrue(!engine.wolf.active)
        repeat(900) { // up to 15s (initial away cooldown is 7..12.5s)
            engine.update(1f / 60f)
            if (engine.wolf.active) return@repeat
        }
        assertTrue("Wolf should arrive spontaneously from the forest edge", engine.wolf.active)
        assertEquals(WolfState.APPROACHING, engine.wolf.state)

        // 2. Full visit lifecycle: approach -> stretch -> curl sleep -> waking stretch -> depart -> AWAY!
        var maxStretch = 0f
        var maxCurl = 0f
        var sawCurledSleep = false
        var sawDeparting = false
        var returnedAway = false
        var testedPet = false

        repeat(6000) { // up to 100s simulated time covering a full peaceful hearth nap & departure
            engine.update(1f / 60f)
            if (engine.wolf.stretchBlend > maxStretch) maxStretch = engine.wolf.stretchBlend
            if (engine.wolf.curlBlend > maxCurl) maxCurl = engine.wolf.curlBlend
            if (engine.wolf.state == WolfState.CURLED_SLEEP) {
                sawCurledSleep = true
                if (!testedPet) {
                    val tapRes = engine.handleTapAt(engine.wolf.x, engine.wolf.y - 8f)
                    assertEquals(CampfireEngine.TapResult.WOLF_PETTED, tapRes)
                    assertTrue("Petting wolf should trigger joyful reaction timer", engine.wolf.happyTimer > 2f)
                    testedPet = true
                }
            }
            if (engine.wolf.state == WolfState.DEPARTING) sawDeparting = true
            if (sawDeparting && engine.wolf.state == WolfState.AWAY && !engine.wolf.active) {
                returnedAway = true
                return@repeat
            }
        }
        assertTrue("Wolf should perform a deep cat-like play-bow stretch (maxStretch=$maxStretch)", maxStretch > 0.75f)
        assertTrue("Wolf should curl snugly asleep beside the bonfire (maxCurl=$maxCurl)", sawCurledSleep && maxCurl > 0.95f)
        assertTrue("Petting the visiting wolf should be detected cleanly", testedPet)
        assertTrue("Wolf should eventually depart quietly out of view into the woods", sawDeparting && returnedAway)

        // 3. Left-side visit beside Marrow's log positions cleanly without overlapping fire
        engine.spawnWolfVisit(fromLeft = true)
        assertTrue(engine.wolf.active && engine.wolf.fromLeft)
        assertTrue("Left-side visit target should rest beside Marrow's log", engine.wolf.targetX < engine.heroX)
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
        val resHero = engine.handleTapAt(effHeroX, effHeroY - 24f)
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
