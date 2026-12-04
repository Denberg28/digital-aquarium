package com.denberg28.digitalaquarium

import android.content.Context
import android.media.AudioAttributes
import android.media.AudioFocusRequest
import android.media.AudioFormat
import android.media.AudioManager
import android.media.AudioTrack
import android.os.Build
import android.os.Process
import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.exp
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sin
import kotlin.math.tanh

// Audio — Harmonious seamless Deep Sleep Rhodes + Stereo Deep Sea Ocean Wave DSP (pure Kotlin, JUnit-testable)
class RhodesSynthCore(
    val sampleRate: Int = 24_000,
    seed: Int = 0x52484F44,
) {
    private companion object {
        const val LUT_SIZE = 1024
        const val LUT_MASK = LUT_SIZE - 1
        const val MAX_VOICES = 10
        const val TWO_PI = (2.0 * PI).toFloat()
    }

    // One harmonious chord bar: rolled warm bass pair + consonant upper melody tones
    private data class ChordBar(
        val bassRootHz: Float,
        val bassColorHz: Float,
        val melodyHz: FloatArray,
    )

    private data class BiomeMusic(
        val beatSec: Float,           // ~0.94..1.04s (~58..64 BPM resting heartbeat pace)
        val bars: Array<ChordBar>,    // Seamless 4-bar harmonic cycle resolving cleanly back to bar 0
        val chimeHz: FloatArray,      // Upper-octave consonant tap chime tones
    )

    private val biomeMusic: Map<TankBiomeId, BiomeMusic> = mapOf(
        // Iwagumi Nature — Cmaj9 -> Am9 -> Fmaj9 -> G6/9 (airy sunlit stillness)
        TankBiomeId.IWAGUMI_NATURE to BiomeMusic(
            beatSec = 0.96f,
            bars = arrayOf(
                ChordBar(130.81f, 196.00f, floatArrayOf(261.63f, 293.66f, 329.63f, 392.00f, 493.88f, 587.33f)),
                ChordBar(110.00f, 164.81f, floatArrayOf(246.94f, 261.63f, 329.63f, 392.00f, 440.00f, 523.25f)),
                ChordBar(174.61f, 220.00f, floatArrayOf(261.63f, 329.63f, 349.23f, 392.00f, 440.00f, 523.25f)),
                ChordBar(196.00f, 146.83f, floatArrayOf(246.94f, 293.66f, 329.63f, 392.00f, 440.00f, 587.33f)),
            ),
            chimeHz = floatArrayOf(587.33f, 659.25f, 783.99f),
        ),
        // Zen Koi Pond — D5/9 -> Bm7 -> Gmaj9 -> A7sus4 (peaceful Japanese garden)
        TankBiomeId.ZEN_KOI_POND to BiomeMusic(
            beatSec = 1.00f,
            bars = arrayOf(
                ChordBar(146.83f, 220.00f, floatArrayOf(293.66f, 329.63f, 392.00f, 440.00f, 587.33f, 659.25f)),
                ChordBar(123.47f, 196.00f, floatArrayOf(246.94f, 293.66f, 329.63f, 440.00f, 493.88f, 587.33f)),
                ChordBar(196.00f, 146.83f, floatArrayOf(246.94f, 293.66f, 392.00f, 440.00f, 493.88f, 587.33f)),
                ChordBar(110.00f, 164.81f, floatArrayOf(293.66f, 329.63f, 392.00f, 440.00f, 493.88f, 659.25f)),
            ),
            chimeHz = floatArrayOf(587.33f, 659.25f, 880.00f),
        ),
        // Coral Reef Lagoon — Fmaj9 -> G6 -> Dm9 -> Cmaj9 (warm floating sunlight)
        TankBiomeId.CORAL_REEF_LAGOON to BiomeMusic(
            beatSec = 0.94f,
            bars = arrayOf(
                ChordBar(174.61f, 220.00f, floatArrayOf(261.63f, 329.63f, 349.23f, 392.00f, 440.00f, 523.25f)),
                ChordBar(196.00f, 246.94f, floatArrayOf(293.66f, 329.63f, 392.00f, 440.00f, 493.88f, 587.33f)),
                ChordBar(146.83f, 220.00f, floatArrayOf(261.63f, 293.66f, 329.63f, 349.23f, 440.00f, 523.25f)),
                ChordBar(130.81f, 196.00f, floatArrayOf(261.63f, 293.66f, 329.63f, 392.00f, 493.88f, 523.25f)),
            ),
            chimeHz = floatArrayOf(523.25f, 659.25f, 783.99f),
        ),
        // Bamboo Sanctuary — Gmaj9 -> Em9 -> Cmaj9 -> Dsus4 (rain-washed zen)
        TankBiomeId.BAMBOO_SANCTUARY to BiomeMusic(
            beatSec = 1.00f,
            bars = arrayOf(
                ChordBar(196.00f, 146.83f, floatArrayOf(246.94f, 293.66f, 329.63f, 392.00f, 440.00f, 587.33f)),
                ChordBar(164.81f, 123.47f, floatArrayOf(246.94f, 293.66f, 329.63f, 392.00f, 493.88f, 587.33f)),
                ChordBar(130.81f, 196.00f, floatArrayOf(246.94f, 293.66f, 329.63f, 392.00f, 440.00f, 523.25f)),
                ChordBar(146.83f, 220.00f, floatArrayOf(293.66f, 329.63f, 392.00f, 440.00f, 493.88f, 587.33f)),
            ),
            chimeHz = floatArrayOf(587.33f, 659.25f, 783.99f),
        ),
        // Abyssal Biolume Trench — Dm9 -> Cmaj7 -> Gm9 -> Am7 (deep luminous calm)
        TankBiomeId.ABYSSAL_TRENCH to BiomeMusic(
            beatSec = 1.04f,
            bars = arrayOf(
                ChordBar(146.83f, 220.00f, floatArrayOf(261.63f, 293.66f, 329.63f, 349.23f, 440.00f, 523.25f)),
                ChordBar(130.81f, 196.00f, floatArrayOf(246.94f, 261.63f, 329.63f, 392.00f, 493.88f, 523.25f)),
                ChordBar(196.00f, 146.83f, floatArrayOf(220.00f, 261.63f, 293.66f, 349.23f, 392.00f, 440.00f)),
                ChordBar(110.00f, 164.81f, floatArrayOf(220.00f, 261.63f, 329.63f, 392.00f, 440.00f, 523.25f)),
            ),
            chimeHz = floatArrayOf(523.25f, 587.33f, 659.25f),
        ),
        // Amazon Blackwater — Am9 -> Fmaj9 -> Dm9 -> Em9 (cozy amber evening)
        TankBiomeId.AMAZON_BLACKWATER to BiomeMusic(
            beatSec = 0.98f,
            bars = arrayOf(
                ChordBar(110.00f, 164.81f, floatArrayOf(220.00f, 246.94f, 261.63f, 329.63f, 392.00f, 493.88f)),
                ChordBar(174.61f, 220.00f, floatArrayOf(261.63f, 329.63f, 349.23f, 392.00f, 440.00f, 523.25f)),
                ChordBar(146.83f, 220.00f, floatArrayOf(261.63f, 293.66f, 329.63f, 349.23f, 440.00f, 523.25f)),
                ChordBar(164.81f, 123.47f, floatArrayOf(246.94f, 293.66f, 329.63f, 392.00f, 440.00f, 493.88f)),
            ),
            chimeHz = floatArrayOf(523.25f, 659.25f, 783.99f),
        ),
        // Midnight Pier — Em9 -> Cmaj9 -> Am9 -> Bsus4 (quiet lantern-lit harbor nocturne)
        TankBiomeId.MIDNIGHT_PIER to BiomeMusic(
            beatSec = 1.04f,
            bars = arrayOf(
                ChordBar(164.81f, 123.47f, floatArrayOf(246.94f, 293.66f, 329.63f, 369.99f, 493.88f, 587.33f)),
                ChordBar(130.81f, 196.00f, floatArrayOf(246.94f, 293.66f, 329.63f, 392.00f, 493.88f, 523.25f)),
                ChordBar(110.00f, 164.81f, floatArrayOf(246.94f, 261.63f, 329.63f, 392.00f, 440.00f, 493.88f)),
                ChordBar(123.47f, 185.00f, floatArrayOf(246.94f, 293.66f, 329.63f, 369.99f, 493.88f, 587.33f)),
            ),
            chimeHz = floatArrayOf(493.88f, 587.33f, 739.99f),
        ),
        // Torii Shrine — Bm9 -> Gmaj9 -> Dmaj9 -> Asus4 (serene crimson mirror-water meditation)
        TankBiomeId.TORII_SHRINE to BiomeMusic(
            beatSec = 1.02f,
            bars = arrayOf(
                ChordBar(123.47f, 185.00f, floatArrayOf(246.94f, 277.18f, 293.66f, 369.99f, 440.00f, 554.37f)),
                ChordBar(196.00f, 146.83f, floatArrayOf(246.94f, 293.66f, 369.99f, 440.00f, 493.88f, 587.33f)),
                ChordBar(146.83f, 220.00f, floatArrayOf(277.18f, 293.66f, 369.99f, 440.00f, 554.37f, 659.25f)),
                ChordBar(110.00f, 164.81f, floatArrayOf(246.94f, 293.66f, 329.63f, 440.00f, 493.88f, 587.33f)),
            ),
            chimeHz = floatArrayOf(554.37f, 659.25f, 880.00f),
        ),
        // Sunken Ruins — Dm9 -> Bbmaj9 -> Gm9 -> Asus4 (ancient emerald stillness)
        TankBiomeId.SUNKEN_RUINS to BiomeMusic(
            beatSec = 1.03f,
            bars = arrayOf(
                ChordBar(146.83f, 220.00f, floatArrayOf(261.63f, 293.66f, 329.63f, 349.23f, 440.00f, 523.25f)),
                ChordBar(116.54f, 174.61f, floatArrayOf(261.63f, 293.66f, 349.23f, 440.00f, 466.16f, 587.33f)),
                ChordBar(196.00f, 146.83f, floatArrayOf(233.08f, 293.66f, 349.23f, 392.00f, 440.00f, 523.25f)),
                ChordBar(110.00f, 164.81f, floatArrayOf(261.63f, 293.66f, 329.63f, 440.00f, 523.25f, 587.33f)),
            ),
            chimeHz = floatArrayOf(523.25f, 587.33f, 698.46f),
        ),
        // Coastal Cliffs — F#m9 -> Dmaj9 -> Bm9 -> C#m7 (wide starry ocean horizon)
        TankBiomeId.COASTAL_CLIFFS to BiomeMusic(
            beatSec = 1.05f,
            bars = arrayOf(
                ChordBar(185.00f, 138.59f, floatArrayOf(246.94f, 277.18f, 329.63f, 369.99f, 440.00f, 554.37f)),
                ChordBar(146.83f, 220.00f, floatArrayOf(277.18f, 293.66f, 329.63f, 369.99f, 440.00f, 554.37f)),
                ChordBar(123.47f, 185.00f, floatArrayOf(246.94f, 277.18f, 293.66f, 369.99f, 440.00f, 493.88f)),
                ChordBar(138.59f, 207.65f, floatArrayOf(246.94f, 277.18f, 329.63f, 415.30f, 493.88f, 554.37f)),
            ),
            chimeHz = floatArrayOf(554.37f, 659.25f, 739.99f),
        ),
    )

    // 4 gentle melodic phrasing contours (indices into each bar's 6 consonant melody tones)
    private val motifs: Array<IntArray> = arrayOf(
        intArrayOf(1, 3, 4), // Gentle rising wave
        intArrayOf(2, 4, 3), // Soft arch and settle
        intArrayOf(0, 2, 5), // Open floating shimmer
        intArrayOf(4, 2, 1), // Tender descending exhale
    )

    private val sinLut = FloatArray(LUT_SIZE) { i -> sin((i.toDouble() / LUT_SIZE) * 2.0 * PI).toFloat() }

    private class RhodesVoice {
        var active: Boolean = false
        var freq: Float = 261.63f
        var vel: Float = 0.2f
        var ageSec: Float = 0f
        var durSec: Float = 4.4f
        var phase1: Float = 0f
        var phase2: Float = 0f
        var phase3: Float = 0f
        var inc1: Float = 0f
        var inc2: Float = 0f
        var inc3: Float = 0f
        var lpState: Float = 0f
        var panL: Float = 0.707f
        var panR: Float = 0.707f
        var birthOrder: Long = 0L
    }

    private class PendingNote(
        var active: Boolean = false,
        var delaySec: Float = 0f,
        var freq: Float = 261.63f,
        var vel: Float = 0.14f,
        var durSec: Float = 3.8f,
        var pan: Float = 0f,
    )

    private val voices = Array(MAX_VOICES) { RhodesVoice() }
    private val pendingNotes = Array(12) { PendingNote() }

    // Warm damped stereo room reverb (4 mutually-prime comb lines + 2 stereo allpass diffusers)
    private val comb1 = FloatArray(1087)
    private val comb2 = FloatArray(1277)
    private val comb3 = FloatArray(1493)
    private val comb4 = FloatArray(1721)
    private var comb1Idx = 0
    private var comb2Idx = 0
    private var comb3Idx = 0
    private var comb4Idx = 0
    private var comb1Lp = 0f
    private var comb2Lp = 0f
    private var comb3Lp = 0f
    private var comb4Lp = 0f

    private val apL = FloatArray(241)
    private val apR = FloatArray(337)
    private var apLIdx = 0
    private var apRIdx = 0

    // Calming Deep Sea Ocean Wave DSP state (independent stereo pink/brown noise + slow rolling swell LFOs)
    private var pinkL0 = 0f
    private var pinkL1 = 0f
    private var pinkL2 = 0f
    private var pinkR0 = 0f
    private var pinkR1 = 0f
    private var pinkR2 = 0f
    private var subOceanL = 0f
    private var subOceanR = 0f
    private var washLpL = 0f
    private var washLpR = 0f
    private var waveSwellPhase = 0.18f   // ~11.5 s primary ocean wave breath
    private var tideModPhase = 0.10f     // ~29.0 s slow ocean tide depth envelope
    private var rhodesEnergy = 0f        // Softly cradles wave level when Rhodes chord blooms

    private var rngState: Int = if (seed == 0) 0x52484F44 else seed
    private var activeBiome: TankBiomeId = TankBiomeId.IWAGUMI_NATURE
    private var barIndex: Int = 0
    private var motifIndex: Int = 0
    private var nextBarTimerSec: Float = 0.28f
    private var voiceSerial: Long = 0L

    private var masterGain: Float = 0f
    private var masterTarget: Float = 0.86f
    private var duckMultiplier: Float = 1f
    private var rhodesTarget: Float = 1f
    private var rhodesGain: Float = 1f
    private var wavesTarget: Float = 1f
    private var wavesGain: Float = 1f

    private val invSr: Float = 1f / sampleRate.toFloat()

    @Synchronized
    fun setBiome(biome: TankBiomeId, bloomChord: Boolean = false) {
        val changed = (activeBiome != biome)
        activeBiome = biome
        if (changed) {
            barIndex = 0
            if (bloomChord && rhodesTarget > 0.01f) {
                // Schedule the new biome's opening chord on a gentle breath (seamless transition)
                nextBarTimerSec = min(nextBarTimerSec, 0.22f)
            }
        }
    }

    @Synchronized
    fun setTargetGain(gain: Float) {
        masterTarget = gain.coerceIn(0f, 1f)
    }

    @Synchronized
    fun setDuckMultiplier(mult: Float) {
        duckMultiplier = mult.coerceIn(0f, 1f)
    }

    @Synchronized
    fun setLayers(rhodesEnabled: Boolean, wavesEnabled: Boolean) {
        rhodesTarget = if (rhodesEnabled) 1f else 0f
        wavesTarget = if (wavesEnabled) 1f else 0f
    }

    @Synchronized
    fun triggerFeedChime() {
        if (rhodesTarget <= 0.01f) return
        val chimes = currentMusic().chimeHz
        triggerVoice(chimes[0], vel = 0.095f, durSec = 2.6f, pan = -0.22f)
        scheduleDelayedNote(0.19f, chimes[1], vel = 0.075f, durSec = 2.9f, pan = 0.22f)
    }

    @Synchronized
    fun triggerBottleChime() {
        if (rhodesTarget <= 0.01f) return
        val chimes = currentMusic().chimeHz
        triggerVoice(chimes[0] * 0.5f, vel = 0.13f, durSec = 3.6f, pan = -0.18f)
        scheduleDelayedNote(0.14f, chimes[0], vel = 0.11f, durSec = 3.4f, pan = 0.04f)
        scheduleDelayedNote(0.28f, chimes[min(2, chimes.lastIndex)], vel = 0.095f, durSec = 3.8f, pan = 0.22f)
    }

    @Synchronized
    fun triggerRippleNote() {
        if (rhodesTarget <= 0.01f) return
        val music = currentMusic()
        val bar = music.bars[barIndex % music.bars.size]
        val idx = randInt(1, max(1, bar.melodyHz.size - 2))
        val pan = randFloat(-0.24f, 0.24f)
        triggerVoice(bar.melodyHz[idx], vel = 0.115f, durSec = 3.4f, pan = pan)
    }

    @Synchronized
    fun renderStereoPcm16(outInterleaved: ShortArray, frameCount: Int) {
        val frames = min(frameCount, outInterleaved.size / 2)
        val effectiveTarget = masterTarget * duckMultiplier
        val masterRamp = if (effectiveTarget > masterGain) 3.8f * invSr else 5.5f * invSr
        val layerRamp = 2.6f * invSr
        val swellInc = (1f / 11.5f) * invSr
        val tideInc = (1f / 29.0f) * invSr
        val subAlpha = (TWO_PI * 105f * invSr).coerceIn(0.01f, 0.10f)

        for (i in 0 until frames) {
            // 1. Harmonious 4-bar chord & phrase scheduler (steady, unhurried, never rushed)
            if (rhodesTarget > 0.01f) {
                nextBarTimerSec -= invSr
                if (nextBarTimerSec <= 0f) {
                    scheduleNextHarmoniousBar()
                }
            }
            for (p in pendingNotes) {
                if (!p.active) continue
                p.delaySec -= invSr
                if (p.delaySec <= 0f) {
                    p.active = false
                    if (rhodesTarget > 0.01f) {
                        triggerVoice(p.freq, p.vel, p.durSec, p.pan)
                    }
                }
            }

            // 2. Smooth click-free envelopes for master & independent layers
            if (masterGain < effectiveTarget) {
                masterGain = min(effectiveTarget, masterGain + masterRamp)
            } else if (masterGain > effectiveTarget) {
                masterGain = max(effectiveTarget, masterGain - masterRamp)
            }
            if (rhodesGain < rhodesTarget) {
                rhodesGain = min(rhodesTarget, rhodesGain + layerRamp)
            } else if (rhodesGain > rhodesTarget) {
                rhodesGain = max(rhodesTarget, rhodesGain - layerRamp)
            }
            if (wavesGain < wavesTarget) {
                wavesGain = min(wavesTarget, wavesGain + layerRamp)
            } else if (wavesGain > wavesTarget) {
                wavesGain = max(wavesTarget, wavesGain - layerRamp)
            }

            // 3. Sum active Deep Sleep Rhodes voices
            var dryL = 0f
            var dryR = 0f
            if (rhodesGain > 0.0005f) {
                for (v in voices) {
                    if (!v.active) continue
                    v.ageSec += invSr
                    if (v.ageSec >= v.durSec) {
                        v.active = false
                        continue
                    }

                    // Soft Rhodes 58ms cosine-curved attack + silky exponential decay
                    val attackEnv = if (v.ageSec < 0.058f) {
                        val u = v.ageSec / 0.058f
                        0.5f - 0.5f * cos(u * PI.toFloat())
                    } else {
                        1f
                    }
                    val decayRatio = v.ageSec / v.durSec
                    val decayEnv = exp(-3.5f * decayRatio) * (1f - decayRatio * decayRatio)
                    val env = attackEnv * decayEnv * v.vel

                    // Deep Sleep Rhodes warm partials: fundamental + gentle detuned 2nd + whisper 3rd
                    val s1 = fastSinUnit(v.phase1)
                    val s2 = fastSinUnit(v.phase2)
                    val s3 = fastSinUnit(v.phase3)
                    v.phase1 += v.inc1; if (v.phase1 >= 1f) v.phase1 -= 1f
                    v.phase2 += v.inc2; if (v.phase2 >= 1f) v.phase2 -= 1f
                    v.phase3 += v.inc3; if (v.phase3 >= 1f) v.phase3 -= 1f

                    val raw = s1 + 0.22f * s2 + 0.05f * s3

                    // Dynamic warm low-pass (740 Hz -> 290 Hz over decay)
                    val cutHz = 740f - 450f * min(1f, decayRatio * 1.15f)
                    val alpha = (TWO_PI * cutHz * invSr).coerceIn(0.02f, 0.34f)
                    v.lpState += alpha * (raw - v.lpState)

                    val sample = v.lpState * env
                    dryL += sample * v.panL
                    dryR += sample * v.panR
                }
            }

            // 4. Warm damped room stereo reverb for Rhodes
            val revIn = (dryL + dryR) * 0.5f
            val c1 = comb1[comb1Idx]
            comb1Lp = c1 * 0.67f + comb1Lp * 0.33f
            comb1[comb1Idx] = revIn + comb1Lp * 0.79f
            if (++comb1Idx >= comb1.size) comb1Idx = 0

            val c2 = comb2[comb2Idx]
            comb2Lp = c2 * 0.65f + comb2Lp * 0.35f
            comb2[comb2Idx] = revIn + comb2Lp * 0.78f
            if (++comb2Idx >= comb2.size) comb2Idx = 0

            val c3 = comb3[comb3Idx]
            comb3Lp = c3 * 0.63f + comb3Lp * 0.37f
            comb3[comb3Idx] = revIn + comb3Lp * 0.80f
            if (++comb3Idx >= comb3.size) comb3Idx = 0

            val c4 = comb4[comb4Idx]
            comb4Lp = c4 * 0.64f + comb4Lp * 0.36f
            comb4[comb4Idx] = revIn + comb4Lp * 0.77f
            if (++comb4Idx >= comb4.size) comb4Idx = 0

            val sumL = (c1 + c3) * 0.35f
            val sumR = (c2 + c4) * 0.35f

            val apOutL = apL[apLIdx]
            val apInL = sumL + apOutL * 0.5f
            apL[apLIdx] = apInL
            val wetL = apOutL - apInL * 0.5f
            if (++apLIdx >= apL.size) apLIdx = 0

            val apOutR = apR[apRIdx]
            val apInR = sumR + apOutR * 0.5f
            apR[apRIdx] = apInR
            val wetR = apOutR - apInR * 0.5f
            if (++apRIdx >= apR.size) apRIdx = 0

            val rhodesL = (dryL + wetL * 0.54f) * rhodesGain
            val rhodesR = (dryR + wetR * 0.54f) * rhodesGain

            // Track gentle Rhodes loudness envelope so ocean swells breathe harmoniously around chords
            val instEnergy = max(kotlin.math.abs(rhodesL), kotlin.math.abs(rhodesR))
            rhodesEnergy += (instEnergy - rhodesEnergy) * (6f * invSr)

            // 5. Calming Stereo Deep Sea Ocean Wave (seamless infinite dual-band rolling swell)
            var oceanL = 0f
            var oceanR = 0f
            if (wavesGain > 0.0005f) {
                waveSwellPhase += swellInc
                if (waveSwellPhase >= 1f) waveSwellPhase -= 1f
                tideModPhase += tideInc
                if (tideModPhase >= 1f) tideModPhase -= 1f

                // Secondary tide varies each wave crest naturally (0.72 .. 1.00)
                val tideDepth = 0.86f + 0.14f * fastSinUnit(tideModPhase)

                // Stereo phase-offset rolling swells (left & right roll gently across ~1.6s)
                val rawSwellL = 0.5f - 0.5f * fastSinUnit(waveSwellPhase + 0.25f)
                val rawSwellR = 0.5f - 0.5f * fastSinUnit(waveSwellPhase + 0.39f)
                // Smooth asymmetrical crest shape (calm trough -> warm rolling crest -> long wash)
                val swellL = (rawSwellL * rawSwellL) * tideDepth
                val swellR = (rawSwellR * rawSwellR) * tideDepth

                // Independent stereo pink-filtered noise sources (zero harshness, lush stereo width)
                val wL = randFloat(-1f, 1f)
                pinkL0 = 0.996f * pinkL0 + wL * 0.032f
                pinkL1 = 0.982f * pinkL1 + wL * 0.036f
                pinkL2 = 0.945f * pinkL2 + wL * 0.050f
                val pinkL = (pinkL0 + pinkL1 + pinkL2) * 0.55f

                val wR = randFloat(-1f, 1f)
                pinkR0 = 0.996f * pinkR0 + wR * 0.032f
                pinkR1 = 0.982f * pinkR1 + wR * 0.036f
                pinkR2 = 0.945f * pinkR2 + wR * 0.050f
                val pinkR = (pinkR0 + pinkR1 + pinkR2) * 0.55f

                // Band 1: Deep underwater ocean rumble (45..110 Hz warm enveloping bed)
                subOceanL += subAlpha * (pinkL - subOceanL)
                subOceanR += subAlpha * (pinkR - subOceanR)

                // Band 2: Silky receding foam wash sweeping gently 160 Hz <-> 480 Hz with each wave
                val washCutL = 160f + swellL * 320f
                val washCutR = 160f + swellR * 320f
                val washAlphaL = (TWO_PI * washCutL * invSr).coerceIn(0.015f, 0.16f)
                val washAlphaR = (TWO_PI * washCutR * invSr).coerceIn(0.015f, 0.16f)
                washLpL += washAlphaL * (pinkL - washLpL)
                washLpR += washAlphaR * (pinkR - washLpR)

                // Softly cradle wave level (~16% ducking max) when Rhodes blooms so mix stays velvet-clear
                val harmonicCradle = 1f - min(0.16f, rhodesEnergy * 0.45f)
                val envL = (0.28f + 0.72f * swellL) * harmonicCradle * wavesGain
                val envR = (0.28f + 0.72f * swellR) * harmonicCradle * wavesGain

                oceanL = (subOceanL * 0.20f + washLpL * 0.115f) * envL
                oceanR = (subOceanR * 0.20f + washLpR * 0.115f) * envR
            }

            // 6. Warm tape-style soft clipping & 16-bit stereo PCM output
            val outL = tanh((rhodesL + oceanL) * masterGain * 1.12f)
            val outR = tanh((rhodesR + oceanR) * masterGain * 1.12f)

            outInterleaved[i * 2] = (outL * 31500f).toInt().coerceIn(-32767, 32767).toShort()
            outInterleaved[i * 2 + 1] = (outR * 31500f).toInt().coerceIn(-32767, 32767).toShort()
        }
    }

    // Schedules one full 4-beat harmonious bar: rolled bass chord + unhurried consonant melody
    private fun scheduleNextHarmoniousBar() {
        val music = currentMusic()
        val bar = music.bars[barIndex % music.bars.size]
        val beat = music.beatSec * randFloat(0.97f, 1.03f) // subtle organic human rubato

        // Beat 1: warm softly-rolled left-hand Rhodes chord (root + harmonic 5th/color)
        triggerVoice(bar.bassRootHz, vel = randFloat(0.155f, 0.185f), durSec = beat * 4.4f, pan = -0.10f)
        scheduleDelayedNote(
            delaySec = randFloat(0.10f, 0.14f),
            freq = bar.bassColorHz,
            vel = randFloat(0.115f, 0.145f),
            durSec = beat * 3.9f,
            pan = 0.08f,
        )

        // Pick a graceful melodic contour across beats 1.5, 2.5/3.0, and optional beat 3.75
        val motif = motifs[motifIndex % motifs.size]
        val mLen = bar.melodyHz.size
        val n0 = bar.melodyHz[motif[0].coerceIn(0, mLen - 1)]
        val n1 = bar.melodyHz[motif[1].coerceIn(0, mLen - 1)]
        val n2 = bar.melodyHz[motif[2].coerceIn(0, mLen - 1)]

        scheduleDelayedNote(
            delaySec = beat * randFloat(0.95f, 1.15f),
            freq = n0,
            vel = randFloat(0.14f, 0.185f),
            durSec = beat * 3.6f,
            pan = randFloat(-0.22f, -0.04f),
        )
        scheduleDelayedNote(
            delaySec = beat * randFloat(2.15f, 2.45f),
            freq = n1,
            vel = randFloat(0.125f, 0.17f),
            durSec = beat * 3.4f,
            pan = randFloat(0.05f, 0.24f),
        )
        // Gently leave breathing space on some bars, or bloom a delicate resolving note on beat 3.5
        if (barIndex % 2 == 1 || randFloat(0f, 1f) < 0.55f) {
            scheduleDelayedNote(
                delaySec = beat * randFloat(3.15f, 3.42f),
                freq = n2,
                vel = randFloat(0.105f, 0.145f),
                durSec = beat * 3.2f,
                pan = randFloat(-0.14f, 0.16f),
            )
        }

        // Advance smoothly through the 4-bar harmonic cycle
        barIndex = (barIndex + 1) % music.bars.size
        if (barIndex == 0) {
            motifIndex = (motifIndex + 1 + randInt(0, 1)) % motifs.size
        } else if (randFloat(0f, 1f) < 0.35f) {
            motifIndex = (motifIndex + 1) % motifs.size
        }

        // Seamless bar cadence: 4 full beats (~3.8..4.2s) — never rushed, never awkwardly empty
        nextBarTimerSec = beat * 4.0f
    }

    private fun triggerVoice(freq: Float, vel: Float, durSec: Float, pan: Float) {
        if (!freq.isFinite() || freq <= 20f) return
        var chosen = voices[0]
        var foundFree = false
        for (v in voices) {
            if (!v.active) {
                chosen = v
                foundFree = true
                break
            }
            if (v.birthOrder < chosen.birthOrder) {
                chosen = v
            }
        }
        if (!foundFree) {
            chosen.lpState *= 0.2f
        } else {
            chosen.lpState = 0f
        }
        chosen.active = true
        chosen.freq = freq
        chosen.vel = vel.coerceIn(0.01f, 0.45f)
        chosen.ageSec = 0f
        chosen.durSec = durSec.coerceIn(0.8f, 8.5f)
        chosen.phase1 = 0f
        chosen.phase2 = 0f
        chosen.phase3 = 0f
        chosen.inc1 = freq * invSr
        chosen.inc2 = (freq * 2f + 0.62f) * invSr
        chosen.inc3 = (freq * 3f - 0.28f) * invSr

        val clampedPan = pan.coerceIn(-0.8f, 0.8f)
        val angle = (clampedPan + 1f) * (PI.toFloat() * 0.25f)
        chosen.panL = cos(angle)
        chosen.panR = sin(angle)
        chosen.birthOrder = ++voiceSerial
    }

    private fun scheduleDelayedNote(delaySec: Float, freq: Float, vel: Float, durSec: Float, pan: Float) {
        for (p in pendingNotes) {
            if (!p.active) {
                p.active = true
                p.delaySec = delaySec
                p.freq = freq
                p.vel = vel
                p.durSec = durSec
                p.pan = pan
                return
            }
        }
    }

    private fun currentMusic(): BiomeMusic =
        biomeMusic[activeBiome] ?: biomeMusic.getValue(TankBiomeId.IWAGUMI_NATURE)

    private fun fastSinUnit(phaseUnit: Float): Float {
        val wrapped = phaseUnit - kotlin.math.floor(phaseUnit)
        val f = wrapped * LUT_SIZE
        val idx = f.toInt() and LUT_MASK
        val next = (idx + 1) and LUT_MASK
        val frac = f - idx
        return sinLut[idx] + (sinLut[next] - sinLut[idx]) * frac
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
}

// Audio — Android AudioTrack + AudioFocus host for Deep Sleep Rhodes & Deep Sea Ocean Waves (App only)
class AquariumSoundEngine(context: Context) {

    private companion object {
        const val SAMPLE_RATE = 24_000
        const val CHUNK_FRAMES = 512
    }

    private val appContext = context.applicationContext
    private val audioManager = appContext.getSystemService(Context.AUDIO_SERVICE) as? AudioManager
    private val synth = RhodesSynthCore(
        sampleRate = SAMPLE_RATE,
        seed = (System.nanoTime() xor 0x52484F44L).toInt(),
    )

    @Volatile private var running: Boolean = false
    @Volatile private var rhodesEnabled: Boolean = true
    @Volatile private var wavesEnabled: Boolean = true
    private var audioThread: Thread? = null
    private var focusRequest: AudioFocusRequest? = null

    private val anyAudioEnabled: Boolean
        get() = rhodesEnabled || wavesEnabled

    private val focusListener = AudioManager.OnAudioFocusChangeListener { change ->
        when (change) {
            AudioManager.AUDIOFOCUS_GAIN -> {
                synth.setDuckMultiplier(1f)
                if (anyAudioEnabled) synth.setTargetGain(0.86f)
            }
            AudioManager.AUDIOFOCUS_LOSS_TRANSIENT_CAN_DUCK -> {
                synth.setDuckMultiplier(0.25f)
            }
            AudioManager.AUDIOFOCUS_LOSS, AudioManager.AUDIOFOCUS_LOSS_TRANSIENT -> {
                synth.setTargetGain(0f)
            }
        }
    }

    fun setBiome(biome: TankBiomeId, bloomChord: Boolean = false) {
        synth.setBiome(biome, bloomChord = bloomChord && rhodesEnabled && running)
    }

    fun setLayers(rhodes: Boolean, waves: Boolean, startIfActive: Boolean = true) {
        rhodesEnabled = rhodes
        wavesEnabled = waves
        synth.setLayers(rhodesEnabled = rhodes, wavesEnabled = waves)
        if (anyAudioEnabled) {
            if (startIfActive) start()
        } else {
            stop()
        }
    }

    fun playFeedChime() {
        if (rhodesEnabled && running) synth.triggerFeedChime()
    }

    fun playBottleChime() {
        if (rhodesEnabled && running) synth.triggerBottleChime()
    }

    fun playRippleNote() {
        if (rhodesEnabled && running) synth.triggerRippleNote()
    }

    @Synchronized
    fun start() {
        if (!anyAudioEnabled || running) return
        if (!requestAudioFocus()) return

        synth.setLayers(rhodesEnabled = rhodesEnabled, wavesEnabled = wavesEnabled)
        synth.setDuckMultiplier(1f)
        synth.setTargetGain(0.86f)
        running = true

        val thread = Thread({
            Process.setThreadPriority(Process.THREAD_PRIORITY_AUDIO)
            runAudioLoop()
        }, "AquariumRhodesAudio")
        thread.isDaemon = true
        audioThread = thread
        thread.start()
    }

    @Synchronized
    fun stop() {
        if (!running) return
        synth.setTargetGain(0f)
        running = false
        val t = audioThread
        audioThread = null
        try {
            t?.join(250L)
        } catch (_: InterruptedException) {
            // Ignore
        }
        abandonAudioFocus()
    }

    private fun runAudioLoop() {
        val minBuf = AudioTrack.getMinBufferSize(
            SAMPLE_RATE,
            AudioFormat.CHANNEL_OUT_STEREO,
            AudioFormat.ENCODING_PCM_16BIT,
        )
        if (minBuf <= 0) {
            running = false
            return
        }
        val bufBytes = max(minBuf, CHUNK_FRAMES * 2 * 2 * 3)
        val track = try {
            AudioTrack.Builder()
                .setAudioAttributes(
                    AudioAttributes.Builder()
                        .setUsage(AudioAttributes.USAGE_MEDIA)
                        .setContentType(AudioAttributes.CONTENT_TYPE_MUSIC)
                        .build()
                )
                .setAudioFormat(
                    AudioFormat.Builder()
                        .setEncoding(AudioFormat.ENCODING_PCM_16BIT)
                        .setSampleRate(SAMPLE_RATE)
                        .setChannelMask(AudioFormat.CHANNEL_OUT_STEREO)
                        .build()
                )
                .setBufferSizeInBytes(bufBytes)
                .setTransferMode(AudioTrack.MODE_STREAM)
                .build()
        } catch (_: Exception) {
            running = false
            return
        }

        val pcm = ShortArray(CHUNK_FRAMES * 2)
        try {
            track.play()
            while (running) {
                synth.renderStereoPcm16(pcm, CHUNK_FRAMES)
                val written = track.write(pcm, 0, pcm.size)
                if (written < 0) break
            }
            // Smooth fade-out tail to prevent stop clicks
            synth.setTargetGain(0f)
            repeat(4) {
                synth.renderStereoPcm16(pcm, CHUNK_FRAMES)
                track.write(pcm, 0, pcm.size)
            }
        } catch (_: Exception) {
            // Audio device torn down safely
        } finally {
            try {
                track.pause()
                track.flush()
                track.stop()
            } catch (_: Exception) {
                // Ignore
            }
            try {
                track.release()
            } catch (_: Exception) {
                // Ignore
            }
        }
    }

    private fun requestAudioFocus(): Boolean {
        val am = audioManager ?: return true
        return if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val req = AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN)
                .setAudioAttributes(
                    AudioAttributes.Builder()
                        .setUsage(AudioAttributes.USAGE_MEDIA)
                        .setContentType(AudioAttributes.CONTENT_TYPE_MUSIC)
                        .build()
                )
                .setOnAudioFocusChangeListener(focusListener)
                .build()
            focusRequest = req
            am.requestAudioFocus(req) == AudioManager.AUDIOFOCUS_REQUEST_GRANTED
        } else {
            @Suppress("DEPRECATION")
            am.requestAudioFocus(
                focusListener,
                AudioManager.STREAM_MUSIC,
                AudioManager.AUDIOFOCUS_GAIN,
            ) == AudioManager.AUDIOFOCUS_REQUEST_GRANTED
        }
    }

    private fun abandonAudioFocus() {
        val am = audioManager ?: return
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            focusRequest?.let { am.abandonAudioFocusRequest(it) }
            focusRequest = null
        } else {
            @Suppress("DEPRECATION")
            am.abandonAudioFocus(focusListener)
        }
    }
}
