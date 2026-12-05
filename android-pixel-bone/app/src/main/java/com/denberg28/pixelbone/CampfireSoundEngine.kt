package com.denberg28.pixelbone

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
import kotlin.math.sin
import kotlin.math.tanh

// ---------------------------------------------------------------------------
// Audio — Zero-Allocation Stereo Crackling Bonfire, Forest & Traveler's Harp
// Strictly pure procedural PCM (zero bundled MP3s, zero permissions).
// ---------------------------------------------------------------------------
class BonfireSynthCore(seed: Int = 0xB04E77) {

    companion object {
        const val SAMPLE_RATE = 24000
        private const val TWO_PI = (2.0 * PI).toFloat()
        // Gentle D-pentatonic / Dorian campfire traveler's harp scale
        private val HARP_SCALE_HZ = floatArrayOf(
            293.66f, 329.63f, 349.23f, 440.00f, 493.88f, 587.33f, 659.25f, 440.00f,
        )
    }

    private var rngState: Int = seed
    private var lpRumbleL = 0f
    private var lpRumbleR = 0f
    private var lpBreezeL = 0f
    private var lpBreezeR = 0f
    private var hpPrevL = 0f
    private var hpPrevR = 0f

    // Stochastic crackling wood ember voices (6 bounded slots)
    private val crackleEnv = FloatArray(6)
    private val crackleDecay = FloatArray(6)
    private val crackleFreq = FloatArray(6)
    private val cracklePhase = FloatArray(6)
    private val cracklePanL = FloatArray(6)
    private val cracklePanR = FloatArray(6)

    // Delicate plucked Traveler's Harp voices (4 bounded polyphonic slots!)
    private val harpEnv = FloatArray(4)
    private val harpFreq = FloatArray(4)
    private val harpPhase = FloatArray(4)
    private val harpAge = FloatArray(4)
    private var harpNextSlot = 0

    // Subtle wooden beer-tankard clink & firewood toss thud
    private var clinkEnv = 0f
    private var clinkPhase = 0f
    private var woodThudEnv = 0f
    private var woodThudPhase = 0f

    // Distant calm midnight cricket envelope
    private var cricketPhase = 0f
    private var cricketPulsePhase = 0f
    private var cricketCarrier = 0f
    private var sampleClock = 0L

    // Optional soft warm campfire chord hum (4-bar resting-heartbeat cycle, default OFF)
    private var chordPhase0 = 0f
    private var chordPhase1 = 0f
    private var chordPhase2 = 0f
    private var chordBarSample = 0
    private var chordBarIndex = 0
    private val chordRoots = floatArrayOf(146.83f, 110.00f, 130.81f, 98.00f)

    @Volatile var bonfireEnabled: Boolean = true
    @Volatile var chordsEnabled: Boolean = false
    @Volatile private var pendingStokeBurst: Int = 0
    @Volatile private var pendingHarpNote: Int = -1
    @Volatile private var pendingClink: Boolean = false
    @Volatile private var pendingWoodThud: Boolean = false

    private var bonfireGain = 0f
    private var chordsGain = 0f
    private var masterGain = 1f

    fun triggerStokeCrackle() {
        pendingStokeBurst = (pendingStokeBurst + 4).coerceAtMost(8)
    }

    fun triggerWoodToss() {
        pendingWoodThud = true
        pendingStokeBurst = (pendingStokeBurst + 5).coerceAtMost(8)
    }

    fun triggerHarpPluck(noteIndex: Int) {
        pendingHarpNote = ((noteIndex % HARP_SCALE_HZ.size) + HARP_SCALE_HZ.size) % HARP_SCALE_HZ.size
    }

    fun triggerBeerClink() {
        pendingClink = true
    }

    fun setMasterDuck(gain: Float) {
        masterGain = gain.coerceIn(0f, 1f)
    }

    private fun nextRand(): Float {
        var x = rngState
        x = x xor (x shl 13)
        x = x xor (x ushr 17)
        x = x xor (x shl 5)
        rngState = x
        return ((x and 0x7FFFFFFF).toFloat() / 0x3FFFFFFF.toFloat()) - 1f
    }

    private fun spawnCrackle(strong: Boolean) {
        var slot = -1
        for (i in crackleEnv.indices) {
            if (crackleEnv[i] < 0.004f) {
                slot = i
                break
            }
        }
        if (slot < 0) return
        val r0 = nextRand() * 0.5f + 0.5f
        crackleEnv[slot] = if (strong) 0.34f + r0 * 0.26f else 0.13f + r0 * 0.20f
        crackleDecay[slot] = if (strong) 0.992f else (0.978f + r0 * 0.012f)
        crackleFreq[slot] = 950f + r0 * 2300f
        cracklePhase[slot] = 0f
        val pan = nextRand() * 0.55f
        cracklePanL[slot] = 0.65f - pan * 0.45f
        cracklePanR[slot] = 0.65f + pan * 0.45f
    }

    fun renderInterleaved(out: ShortArray, frames: Int) {
        val sr = SAMPLE_RATE.toFloat()
        val gainRate = 1f / (sr * 0.18f)
        val barSamples = SAMPLE_RATE * 5

        // Consume pending interactive cues cleanly on audio thread
        val noteIdx = pendingHarpNote
        if (noteIdx >= 0) {
            pendingHarpNote = -1
            val s = harpNextSlot
            harpNextSlot = (harpNextSlot + 1) % harpEnv.size
            harpEnv[s] = 0.135f
            harpFreq[s] = HARP_SCALE_HZ[noteIdx]
            harpPhase[s] = 0f
            harpAge[s] = 0f
        }
        if (pendingClink) {
            pendingClink = false
            clinkEnv = 0.12f
            clinkPhase = 0f
        }
        if (pendingWoodThud) {
            pendingWoodThud = false
            woodThudEnv = 0.24f
            woodThudPhase = 0f
        }

        for (f in 0 until frames) {
            val targetBon = if (bonfireEnabled) 1f else 0f
            val targetChd = if (chordsEnabled) 1f else 0f
            bonfireGain += (targetBon - bonfireGain) * gainRate
            chordsGain += (targetChd - chordsGain) * gainRate

            val wnL = nextRand()
            val wnR = nextRand()

            // 1. Warm enveloping low campfire hearth rumble
            lpRumbleL += (wnL - lpRumbleL) * 0.026f
            lpRumbleR += (wnR - lpRumbleR) * 0.026f
            val flicker = 0.74f + 0.26f * sin(sampleClock * TWO_PI / (sr * 3.1f))

            // 2. Soft pine forest night breeze
            lpBreezeL += (wnL - lpBreezeL) * 0.11f
            lpBreezeR += (wnR - lpBreezeR) * 0.11f
            val hpL = lpBreezeL - hpPrevL
            val hpR = lpBreezeR - hpPrevR
            hpPrevL = lpBreezeL * 0.92f
            hpPrevR = lpBreezeR * 0.92f
            val breezeSwell = 0.45f + 0.55f * (0.5f + 0.5f * cos(sampleClock * TWO_PI / (sr * 11.5f)))

            // 3. Stochastic wood crackles & ember pops
            if (pendingStokeBurst > 0 && (sampleClock % 720L == 0L)) {
                spawnCrackle(strong = true)
                pendingStokeBurst--
            } else if (nextRand() > 0.9987f) {
                spawnCrackle(strong = false)
            }
            var crkL = 0f
            var crkR = 0f
            for (i in crackleEnv.indices) {
                val e = crackleEnv[i]
                if (e > 0.002f) {
                    cracklePhase[i] += TWO_PI * crackleFreq[i] / sr
                    val pop = (sin(cracklePhase[i]) * 0.55f + nextRand() * 0.45f) * e
                    crkL += pop * cracklePanL[i]
                    crkR += pop * cracklePanR[i]
                    crackleEnv[i] = e * crackleDecay[i]
                }
            }

            // 4. Subtle distant nocturnal forest cricket
            cricketPhase += TWO_PI * 0.34f / sr
            cricketPulsePhase += TWO_PI * 18.5f / sr
            cricketCarrier += TWO_PI * 4080f / sr
            if (cricketPhase > TWO_PI) cricketPhase -= TWO_PI
            if (cricketPulsePhase > TWO_PI) cricketPulsePhase -= TWO_PI
            if (cricketCarrier > TWO_PI) cricketCarrier -= TWO_PI
            val crGate = if (sin(cricketPhase) > 0.64f) (sin(cricketPulsePhase) * 0.5f + 0.5f) else 0f
            val cricket = sin(cricketCarrier) * crGate * 0.010f

            // 5. Delicate plucked Traveler's Harp string resonance
            var harpSig = 0f
            for (i in harpEnv.indices) {
                val e = harpEnv[i]
                if (e > 0.0008f) {
                    val age = harpAge[i]
                    val atk = (age / 0.018f).coerceIn(0f, 1f)
                    harpPhase[i] += TWO_PI * harpFreq[i] / sr
                    if (harpPhase[i] > TWO_PI) harpPhase[i] -= TWO_PI
                    val body = sin(harpPhase[i]) * 0.72f + sin(harpPhase[i] * 2f) * (0.24f * (1f - (age * 0.6f).coerceIn(0f, 0.9f)))
                    harpSig += body * e * atk
                    harpEnv[i] = e * 0.99982f
                    harpAge[i] = age + 1f / sr
                }
            }

            // 6. Tiny cozy mug clink + hollow firewood toss thud
            var clinkSig = 0f
            if (clinkEnv > 0.001f) {
                clinkPhase += TWO_PI * 1480f / sr
                clinkSig = (sin(clinkPhase) * 0.65f + sin(clinkPhase * 2.1f) * 0.35f) * clinkEnv
                clinkEnv *= 0.9978f
            }
            var thudSig = 0f
            if (woodThudEnv > 0.001f) {
                woodThudPhase += TWO_PI * (128f + woodThudEnv * 140f) / sr
                thudSig = (sin(woodThudPhase) * 0.75f + nextRand() * 0.25f) * woodThudEnv
                woodThudEnv *= 0.9968f
            }

            var l = (lpRumbleL * 0.70f * flicker + hpL * 0.14f * breezeSwell + crkL * 0.55f + cricket * 0.6f + harpSig * 0.78f + clinkSig * 0.7f + thudSig * 0.8f) * bonfireGain
            var r = (lpRumbleR * 0.70f * flicker + hpR * 0.14f * breezeSwell + crkR * 0.55f + cricket * 1.0f + harpSig * 0.68f + clinkSig * 0.6f + thudSig * 0.9f) * bonfireGain

            // 7. Optional soft campfire chord hum (when toggled ON in Settings)
            if (chordsGain > 0.002f) {
                chordBarSample++
                if (chordBarSample >= barSamples) {
                    chordBarSample = 0
                    chordBarIndex = (chordBarIndex + 1) % chordRoots.size
                }
                val u = chordBarSample.toFloat() / barSamples.toFloat()
                val env = sin(u * PI.toFloat())
                val root = chordRoots[chordBarIndex]
                chordPhase0 += TWO_PI * root / sr
                chordPhase1 += TWO_PI * (root * 1.498f) / sr
                chordPhase2 += TWO_PI * (root * 2.245f) / sr
                if (chordPhase0 > TWO_PI) chordPhase0 -= TWO_PI
                if (chordPhase1 > TWO_PI) chordPhase1 -= TWO_PI
                if (chordPhase2 > TWO_PI) chordPhase2 -= TWO_PI
                val pad = (sin(chordPhase0) * 0.50f + sin(chordPhase1) * 0.30f + sin(chordPhase2) * 0.18f) * env * 0.095f * chordsGain
                l += pad
                r += pad * 0.96f
            }

            val outL = tanh((l * masterGain * 1.15f).toDouble()).toFloat() * 0.88f
            val outR = tanh((r * masterGain * 1.15f).toDouble()).toFloat() * 0.88f
            out[f * 2] = (outL * 32767f).toInt().coerceIn(-32767, 32767).toShort()
            out[f * 2 + 1] = (outR * 32767f).toInt().coerceIn(-32767, 32767).toShort()
            sampleClock++
        }
    }
}

class CampfireSoundEngine(context: Context) {

    private val appContext = context.applicationContext
    private val audioManager = appContext.getSystemService(Context.AUDIO_SERVICE) as? AudioManager
    val core = BonfireSynthCore()

    @Volatile private var running = false
    private var thread: Thread? = null
    private var track: AudioTrack? = null
    private var focusRequest: AudioFocusRequest? = null

    private val focusListener = AudioManager.OnAudioFocusChangeListener { change ->
        when (change) {
            AudioManager.AUDIOFOCUS_LOSS, AudioManager.AUDIOFOCUS_LOSS_TRANSIENT -> core.setMasterDuck(0f)
            AudioManager.AUDIOFOCUS_LOSS_TRANSIENT_CAN_DUCK -> core.setMasterDuck(0.28f)
            AudioManager.AUDIOFOCUS_GAIN -> core.setMasterDuck(1f)
        }
    }

    fun updateSettings(bonfireOn: Boolean, chordsOn: Boolean) {
        core.bonfireEnabled = bonfireOn
        core.chordsEnabled = chordsOn
        if (bonfireOn || chordsOn) start() else stop()
    }

    fun triggerStokeCrackle() {
        if (core.bonfireEnabled) core.triggerStokeCrackle()
    }

    fun triggerWoodToss() {
        if (core.bonfireEnabled) core.triggerWoodToss()
    }

    fun triggerHarpPluck(noteIdx: Int) {
        if (core.bonfireEnabled || core.chordsEnabled) core.triggerHarpPluck(noteIdx)
    }

    fun triggerBeerClink() {
        if (core.bonfireEnabled) core.triggerBeerClink()
    }

    fun start() {
        if (running || (!core.bonfireEnabled && !core.chordsEnabled)) return
        requestAudioFocus()
        running = true
        thread = Thread({
            Process.setThreadPriority(Process.THREAD_PRIORITY_AUDIO)
            val minBuf = AudioTrack.getMinBufferSize(
                BonfireSynthCore.SAMPLE_RATE,
                AudioFormat.CHANNEL_OUT_STEREO,
                AudioFormat.ENCODING_PCM_16BIT,
            ).coerceAtLeast(4096)

            val at = AudioTrack.Builder()
                .setAudioAttributes(
                    AudioAttributes.Builder()
                        .setUsage(AudioAttributes.USAGE_MEDIA)
                        .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
                        .build()
                )
                .setAudioFormat(
                    AudioFormat.Builder()
                        .setSampleRate(BonfireSynthCore.SAMPLE_RATE)
                        .setEncoding(AudioFormat.ENCODING_PCM_16BIT)
                        .setChannelMask(AudioFormat.CHANNEL_OUT_STEREO)
                        .build()
                )
                .setBufferSizeInBytes(minBuf * 2)
                .setTransferMode(AudioTrack.MODE_STREAM)
                .build()
            track = at

            val framesPerChunk = 512
            val buf = ShortArray(framesPerChunk * 2)
            try {
                at.play()
                while (running) {
                    core.renderInterleaved(buf, framesPerChunk)
                    at.write(buf, 0, buf.size)
                }
            } catch (_: Throwable) {
            } finally {
                try {
                    at.stop()
                    at.release()
                } catch (_: Throwable) {
                }
                track = null
            }
        }, "PixelBoneAudio").also { it.start() }
    }

    fun stop() {
        running = false
        thread?.let { t ->
            try { t.join(250) } catch (_: InterruptedException) {}
        }
        thread = null
        abandonAudioFocus()
    }

    private fun requestAudioFocus() {
        val am = audioManager ?: return
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val req = AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN)
                .setAudioAttributes(
                    AudioAttributes.Builder()
                        .setUsage(AudioAttributes.USAGE_MEDIA)
                        .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
                        .build()
                )
                .setOnAudioFocusChangeListener(focusListener)
                .build()
            focusRequest = req
            am.requestAudioFocus(req)
        } else {
            @Suppress("DEPRECATION")
            am.requestAudioFocus(focusListener, AudioManager.STREAM_MUSIC, AudioManager.AUDIOFOCUS_GAIN)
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
