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

// Audio — Pure-Kotlin Deep Sleep Rhodes generative ambient piano DSP (zero Android dependencies for JUnit testing)
class RhodesSynthCore(
    val sampleRate: Int = 24_000,
    seed: Int = 0x52484F44,
) {
    private companion object {
        const val LUT_SIZE = 1024
        const val LUT_MASK = LUT_SIZE - 1
        const val MAX_VOICES = 8
        const val TWO_PI = (2.0 * PI).toFloat()
    }

    private data class BiomeScale(
        val bassHz: FloatArray,
        val notesHz: FloatArray,
        val minWaitSec: Float,
        val maxWaitSec: Float,
    )

    private val scales: Map<TankBiomeId, BiomeScale> = mapOf(
        TankBiomeId.IWAGUMI_NATURE to BiomeScale(
            bassHz = floatArrayOf(130.81f, 146.83f, 164.81f, 196.00f),
            notesHz = floatArrayOf(261.63f, 293.66f, 329.63f, 392.00f, 440.00f, 493.88f, 587.33f, 659.25f),
            minWaitSec = 1.8f,
            maxWaitSec = 3.5f,
        ),
        TankBiomeId.ZEN_KOI_POND to BiomeScale(
            bassHz = floatArrayOf(146.83f, 164.81f, 196.00f, 220.00f),
            notesHz = floatArrayOf(293.66f, 329.63f, 392.00f, 440.00f, 493.88f, 587.33f, 659.25f),
            minWaitSec = 2.0f,
            maxWaitSec = 3.9f,
        ),
        TankBiomeId.CORAL_REEF_LAGOON to BiomeScale(
            bassHz = floatArrayOf(174.61f, 196.00f, 220.00f, 130.81f),
            notesHz = floatArrayOf(261.63f, 293.66f, 329.63f, 349.23f, 392.00f, 440.00f, 493.88f, 523.25f),
            minWaitSec = 1.6f,
            maxWaitSec = 3.2f,
        ),
        TankBiomeId.BAMBOO_SANCTUARY to BiomeScale(
            bassHz = floatArrayOf(196.00f, 146.83f, 164.81f, 123.47f),
            notesHz = floatArrayOf(246.94f, 293.66f, 329.63f, 392.00f, 440.00f, 493.88f, 587.33f),
            minWaitSec = 1.9f,
            maxWaitSec = 3.8f,
        ),
        TankBiomeId.ABYSSAL_TRENCH to BiomeScale(
            bassHz = floatArrayOf(110.00f, 130.81f, 146.83f, 98.00f),
            notesHz = floatArrayOf(220.00f, 261.63f, 293.66f, 329.63f, 349.23f, 440.00f, 523.25f),
            minWaitSec = 2.3f,
            maxWaitSec = 4.5f,
        ),
        TankBiomeId.AMAZON_BLACKWATER to BiomeScale(
            bassHz = floatArrayOf(110.00f, 130.81f, 164.81f, 146.83f),
            notesHz = floatArrayOf(220.00f, 246.94f, 261.63f, 329.63f, 392.00f, 440.00f, 493.88f, 523.25f),
            minWaitSec = 1.9f,
            maxWaitSec = 3.7f,
        ),
    )

    private val sinLut = FloatArray(LUT_SIZE) { i -> sin((i.toDouble() / LUT_SIZE) * 2.0 * PI).toFloat() }

    private class RhodesVoice {
        var active: Boolean = false
        var freq: Float = 261.63f
        var vel: Float = 0.2f
        var ageSec: Float = 0f
        var durSec: Float = 4.2f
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
        var durSec: Float = 3.6f,
        var pan: Float = 0f,
    )

    private val voices = Array(MAX_VOICES) { RhodesVoice() }
    private val pendingNotes = Array(8) { PendingNote() }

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

    // Whisper-soft pink-filtered underwater tide hush
    private var pinkB0 = 0f
    private var pinkB1 = 0f
    private var pinkB2 = 0f
    private var hushLp = 0f
    private var tideLfoPhase = 0f

    private var rngState: Int = if (seed == 0) 0x52484F44 else seed
    private var activeBiome: TankBiomeId = TankBiomeId.IWAGUMI_NATURE
    private var nextPhraseTimerSec: Float = 0.25f
    private var stepCount: Int = 0
    private var lastNoteIdx: Int = 2
    private var voiceSerial: Long = 0L

    private var masterGain: Float = 0f
    private var masterTarget: Float = 0.85f
    private var duckMultiplier: Float = 1f
    private var hushEnabled: Boolean = true

    private val invSr: Float = 1f / sampleRate.toFloat()
    private val dtBlockPerSample: Float = invSr

    @Synchronized
    fun setBiome(biome: TankBiomeId, bloomChord: Boolean = false) {
        val changed = (activeBiome != biome)
        activeBiome = biome
        val scale = currentScale()
        lastNoteIdx = lastNoteIdx.coerceIn(0, scale.notesHz.lastIndex)
        if (changed && bloomChord) {
            triggerVoice(scale.bassHz[0], vel = 0.17f, durSec = 4.8f, pan = -0.10f)
            scheduleDelayedNote(0.18f, scale.notesHz[2.coerceAtMost(scale.notesHz.lastIndex)], vel = 0.14f, durSec = 4.1f, pan = 0.12f)
            nextPhraseTimerSec = max(nextPhraseTimerSec, 1.8f)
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
    fun setHushEnabled(enabled: Boolean) {
        hushEnabled = enabled
    }

    @Synchronized
    fun triggerFeedChime() {
        val notes = currentScale().notesHz
        val hi1 = notes[max(0, notes.size - 2)] * 2f
        val hi2 = notes[notes.size - 1] * 2f
        triggerVoice(hi1, vel = 0.10f, durSec = 2.4f, pan = -0.22f)
        scheduleDelayedNote(0.18f, hi2, vel = 0.08f, durSec = 2.6f, pan = 0.22f)
    }

    @Synchronized
    fun triggerRippleNote() {
        val notes = currentScale().notesHz
        val idx = randInt(1, max(1, notes.size - 2))
        val pan = randFloat(-0.24f, 0.24f)
        triggerVoice(notes[idx], vel = 0.12f, durSec = 3.2f, pan = pan)
    }

    @Synchronized
    fun renderStereoPcm16(outInterleaved: ShortArray, frameCount: Int) {
        val frames = min(frameCount, outInterleaved.size / 2)
        val effectiveTarget = masterTarget * duckMultiplier
        val gainRampRate = if (effectiveTarget > masterGain) 4.2f * invSr else 6.0f * invSr
        val tideInc = 0.09f * invSr

        for (i in 0 until frames) {
            // 1. Phrase & delayed note scheduler
            nextPhraseTimerSec -= dtBlockPerSample
            if (nextPhraseTimerSec <= 0f) {
                triggerNextAmbientPhrase()
            }
            for (p in pendingNotes) {
                if (!p.active) continue
                p.delaySec -= dtBlockPerSample
                if (p.delaySec <= 0f) {
                    p.active = false
                    triggerVoice(p.freq, p.vel, p.durSec, p.pan)
                }
            }

            // 2. Smooth master gain envelope (click-free start/stop/duck)
            if (masterGain < effectiveTarget) {
                masterGain = min(effectiveTarget, masterGain + gainRampRate)
            } else if (masterGain > effectiveTarget) {
                masterGain = max(effectiveTarget, masterGain - gainRampRate)
            }

            // 3. Sum active Deep Sleep Rhodes voices
            var dryL = 0f
            var dryR = 0f
            for (v in voices) {
                if (!v.active) continue
                v.ageSec += dtBlockPerSample
                if (v.ageSec >= v.durSec) {
                    v.active = false
                    continue
                }

                // Soft Rhodes 55ms curved attack + silky exponential decay
                val attackEnv = if (v.ageSec < 0.055f) {
                    val u = v.ageSec / 0.055f
                    0.5f - 0.5f * cos(u * PI.toFloat())
                } else {
                    1f
                }
                val decayRatio = v.ageSec / v.durSec
                val decayEnv = exp(-3.8f * decayRatio) * (1f - decayRatio * decayRatio)
                val env = attackEnv * decayEnv * v.vel

                // Deep Sleep Rhodes warm partials: fundamental + gentle detuned 2nd + whisper 3rd
                val s1 = fastSinUnit(v.phase1)
                val s2 = fastSinUnit(v.phase2)
                val s3 = fastSinUnit(v.phase3)
                v.phase1 += v.inc1; if (v.phase1 >= 1f) v.phase1 -= 1f
                v.phase2 += v.inc2; if (v.phase2 >= 1f) v.phase2 -= 1f
                v.phase3 += v.inc3; if (v.phase3 >= 1f) v.phase3 -= 1f

                val raw = s1 + 0.22f * s2 + 0.055f * s3

                // Dynamic warm low-pass (760 Hz -> 300 Hz over decay)
                val cutHz = 760f - 460f * min(1f, decayRatio * 1.15f)
                val alpha = (TWO_PI * cutHz * invSr).coerceIn(0.02f, 0.35f)
                v.lpState += alpha * (raw - v.lpState)

                val sample = v.lpState * env
                dryL += sample * v.panL
                dryR += sample * v.panR
            }

            // 4. Warm damped room stereo reverb
            val revIn = (dryL + dryR) * 0.5f
            val c1 = comb1[comb1Idx]
            comb1Lp = c1 * 0.68f + comb1Lp * 0.32f
            comb1[comb1Idx] = revIn + comb1Lp * 0.78f
            if (++comb1Idx >= comb1.size) comb1Idx = 0

            val c2 = comb2[comb2Idx]
            comb2Lp = c2 * 0.66f + comb2Lp * 0.34f
            comb2[comb2Idx] = revIn + comb2Lp * 0.77f
            if (++comb2Idx >= comb2.size) comb2Idx = 0

            val c3 = comb3[comb3Idx]
            comb3Lp = c3 * 0.64f + comb3Lp * 0.36f
            comb3[comb3Idx] = revIn + comb3Lp * 0.79f
            if (++comb3Idx >= comb3.size) comb3Idx = 0

            val c4 = comb4[comb4Idx]
            comb4Lp = c4 * 0.65f + comb4Lp * 0.35f
            comb4[comb4Idx] = revIn + comb4Lp * 0.76f
            if (++comb4Idx >= comb4.size) comb4Idx = 0

            val sumL = (c1 + c3) * 0.34f
            val sumR = (c2 + c4) * 0.34f

            // Allpass diffusion for velvety non-metallic reverb tail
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

            // 5. Whisper-soft underwater tide hush
            var hush = 0f
            if (hushEnabled) {
                val white = randFloat(-1f, 1f)
                pinkB0 = 0.996f * pinkB0 + white * 0.032f
                pinkB1 = 0.982f * pinkB1 + white * 0.036f
                pinkB2 = 0.945f * pinkB2 + white * 0.050f
                val pink = (pinkB0 + pinkB1 + pinkB2) * 0.5f

                tideLfoPhase += tideInc
                if (tideLfoPhase >= 1f) tideLfoPhase -= 1f
                val tideHz = 230f + fastSinUnit(tideLfoPhase) * 85f
                val hushAlpha = (TWO_PI * tideHz * invSr).coerceIn(0.01f, 0.14f)
                hushLp += hushAlpha * (pink - hushLp)
                hush = hushLp * 0.036f
            }

            // 6. Soft-clip warm tape-like saturation & 16-bit PCM output
            val outL = tanh((dryL + wetL * 0.52f + hush) * masterGain * 1.15f)
            val outR = tanh((dryR + wetR * 0.52f + hush) * masterGain * 1.15f)

            outInterleaved[i * 2] = (outL * 31500f).toInt().coerceIn(-32767, 32767).toShort()
            outInterleaved[i * 2 + 1] = (outR * 31500f).toInt().coerceIn(-32767, 32767).toShort()
        }
    }

    private fun triggerNextAmbientPhrase() {
        val scale = currentScale()
        stepCount++

        val stepChoices = intArrayOf(-2, -1, -1, 1, 1, 2)
        val delta = stepChoices[randInt(0, stepChoices.lastIndex)]
        lastNoteIdx = (lastNoteIdx + delta).coerceIn(0, scale.notesHz.lastIndex)

        val freq = scale.notesHz[lastNoteIdx]
        val vel = randFloat(0.16f, 0.25f)
        val dur = randFloat(3.8f, 5.2f)
        val pan = randFloat(-0.26f, 0.26f)
        triggerVoice(freq, vel, dur, pan)

        // Warm left-hand Rhodes bass anchor every 3rd phrase
        if (stepCount % 3 == 1) {
            val bassHz = scale.bassHz[randInt(0, scale.bassHz.lastIndex)]
            scheduleDelayedNote(0.13f, bassHz, vel = 0.16f, durSec = 5.4f, pan = -0.08f)
        }

        // Occasional delicate 2-note grace bloom
        if (randFloat(0f, 1f) < 0.28f) {
            val graceIdx = min(scale.notesHz.lastIndex, lastNoteIdx + 1)
            val delay = randFloat(0.42f, 0.68f)
            scheduleDelayedNote(delay, scale.notesHz[graceIdx], vel = vel * 0.72f, durSec = 3.5f, pan = -pan * 0.8f)
        }

        nextPhraseTimerSec = randFloat(scale.minWaitSec, scale.maxWaitSec)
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
        chosen.durSec = durSec.coerceIn(0.6f, 8.0f)
        chosen.phase1 = 0f
        chosen.phase2 = 0f
        chosen.phase3 = 0f
        chosen.inc1 = freq * invSr
        // Subtle detuned 2nd/3rd harmonics give authentic warm Rhodes chorus shimmer
        chosen.inc2 = (freq * 2f + 0.65f) * invSr
        chosen.inc3 = (freq * 3f - 0.30f) * invSr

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

    private fun currentScale(): BiomeScale = scales[activeBiome] ?: scales.getValue(TankBiomeId.IWAGUMI_NATURE)

    private fun fastSinUnit(phaseUnit: Float): Float {
        val f = phaseUnit * LUT_SIZE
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

// Audio — Android AudioTrack + AudioFocus host for Deep Sleep Rhodes (App only; Live Wallpaper stays silent)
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
    @Volatile private var enabled: Boolean = true
    private var audioThread: Thread? = null
    private var focusRequest: AudioFocusRequest? = null

    private val focusListener = AudioManager.OnAudioFocusChangeListener { change ->
        when (change) {
            AudioManager.AUDIOFOCUS_GAIN -> {
                synth.setDuckMultiplier(1f)
                if (enabled) synth.setTargetGain(0.85f)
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
        synth.setBiome(biome, bloomChord = bloomChord && enabled && running)
    }

    fun setEnabled(isEnabled: Boolean) {
        enabled = isEnabled
        if (isEnabled) {
            start()
        } else {
            stop()
        }
    }

    fun playFeedChime() {
        if (enabled && running) synth.triggerFeedChime()
    }

    fun playRippleNote() {
        if (enabled && running) synth.triggerRippleNote()
    }

    @Synchronized
    fun start() {
        if (!enabled || running) return
        if (!requestAudioFocus()) return

        synth.setDuckMultiplier(1f)
        synth.setTargetGain(0.85f)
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
            // Brief smooth fade-out tail to eliminate stop clicks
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
