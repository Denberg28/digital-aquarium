package com.denberg28.digitalaquarium

import android.content.Context
import android.content.res.ColorStateList
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.text.TextUtils
import android.util.TypedValue
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.widget.FrameLayout
import android.widget.GridLayout
import android.widget.HorizontalScrollView
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.SeekBar
import android.widget.Switch
import android.widget.TextView
import kotlin.math.min
import kotlin.math.roundToInt

// UI — Minimal, professional dark-slate Settings sheet (Environment, Fish 1/2, Brightness, Keep Screen On, Live Wallpaper)
class GearMenuSheet(
    context: Context,
    private val callbacks: Callbacks,
) : FrameLayout(context) {

    interface Callbacks {
        fun onSelectBiome(biome: TankBiomeId)
        fun onSelectFish(slot: Int, species: SpeciesId)
        fun onUseNativePair()
        fun onBrightnessSlider(norm: Float)
        fun onKeepScreenOnToggle(enabled: Boolean)
        fun onSetLiveWallpaper()
        fun onCloseRequested()
    }

    private companion object {
        const val COL_PANEL_BG = 0xF5111317.toInt()
        const val COL_PANEL_BORDER = 0xFF282D36.toInt()
        const val COL_CARD_BG = 0xFF181B21.toInt()
        const val COL_CARD_BG_SELECTED = 0xFF232831.toInt()
        const val COL_CARD_BORDER = 0xFF292E38.toInt()
        const val COL_CARD_BORDER_SELECTED = 0xFFC5CDD8.toInt()
        const val COL_TEXT_PRIMARY = 0xFFECEFF4.toInt()
        const val COL_TEXT_MUTED = 0xFF8C94A3.toInt()
        const val COL_ACCENT_SILVER = 0xFFB8C2CE.toInt()
        const val COL_TRACK_DIM = 0xFF2E3440.toInt()
    }

    private val density = resources.displayMetrics.density
    private val panelContainer: LinearLayout
    private val biomeCards = mutableMapOf<TankBiomeId, LinearLayout>()
    private val fish1Chips = mutableMapOf<SpeciesId, LinearLayout>()
    private val fish2Chips = mutableMapOf<SpeciesId, LinearLayout>()
    private lateinit var resetPairBtn: TextView
    private lateinit var brightnessSeek: SeekBar
    private lateinit var brightnessValue: TextView
    private lateinit var keepScreenSwitch: Switch

    private var suppressSliderCallback = false

    init {
        visibility = View.GONE
        alpha = 0f
        setBackgroundColor(Color.argb(150, 0, 0, 0))
        isClickable = true
        setOnClickListener { callbacks.onCloseRequested() }

        val screenW = resources.displayMetrics.widthPixels
        val panelWidth = min((348f * density).roundToInt(), (screenW - dp(28)).coerceAtLeast(dp(260)))
        val scroll = ScrollView(context).apply {
            isVerticalScrollBarEnabled = false
            overScrollMode = View.OVER_SCROLL_NEVER
            background = makeRoundedBg(COL_PANEL_BG, COL_PANEL_BORDER, 20f, 1f)
            isClickable = true
        }

        panelContainer = LinearLayout(context).apply {
            orientation = LinearLayout.VERTICAL
            val pad = dp(18)
            setPadding(pad, pad, pad, pad)
        }
        scroll.addView(
            panelContainer,
            ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT)
        )

        val lp = LayoutParams(panelWidth, LayoutParams.WRAP_CONTENT).apply {
            gravity = Gravity.CENTER
            val m = dp(14)
            setMargins(m, m, m, m)
        }
        addView(scroll, lp)

        buildHeader()
        buildEnvironmentSection()
        buildFishSection()
        buildDisplaySection()
    }

    fun showMenu(settings: AquariumSettings) {
        refreshState(settings)
        visibility = View.VISIBLE
        animate().cancel()
        animate().alpha(1f).setDuration(170L).start()
    }

    fun hideMenu() {
        animate().cancel()
        animate().alpha(0f).setDuration(130L).withEndAction {
            visibility = View.GONE
        }.start()
    }

    fun isShowing(): Boolean = visibility == View.VISIBLE

    fun refreshState(settings: AquariumSettings) {
        val activeTheme = AquariumCatalog.getTank(settings.biome)

        for ((biome, card) in biomeCards) {
            val selected = (biome == settings.biome)
            card.background = makeRoundedBg(
                fillColor = if (selected) COL_CARD_BG_SELECTED else COL_CARD_BG,
                strokeColor = if (selected) COL_CARD_BORDER_SELECTED else COL_CARD_BORDER,
                radiusDp = 12f,
                strokeDp = if (selected) 1.3f else 1.0f
            )
        }

        for ((sp, chip) in fish1Chips) {
            val selected = (sp == settings.fish1)
            chip.background = makeRoundedBg(
                fillColor = if (selected) COL_CARD_BG_SELECTED else COL_CARD_BG,
                strokeColor = if (selected) COL_CARD_BORDER_SELECTED else COL_CARD_BORDER,
                radiusDp = 10f,
                strokeDp = if (selected) 1.3f else 1.0f
            )
        }

        for ((sp, chip) in fish2Chips) {
            val selected = (sp == settings.fish2)
            chip.background = makeRoundedBg(
                fillColor = if (selected) COL_CARD_BG_SELECTED else COL_CARD_BG,
                strokeColor = if (selected) COL_CARD_BORDER_SELECTED else COL_CARD_BORDER,
                radiusDp = 10f,
                strokeDp = if (selected) 1.3f else 1.0f
            )
        }

        val isNative = (settings.fish1 == activeTheme.speciesA && settings.fish2 == activeTheme.speciesB)
        resetPairBtn.visibility = if (isNative) View.INVISIBLE else View.VISIBLE

        suppressSliderCallback = true
        val pct = (settings.brightnessNorm * 100f).roundToInt().coerceIn(0, 100)
        brightnessSeek.progress = pct
        brightnessValue.text = "$pct%"
        keepScreenSwitch.isChecked = settings.keepScreenOn
        suppressSliderCallback = false
    }

    private fun buildHeader() {
        val row = LinearLayout(context).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setPadding(0, 0, 0, dp(4))
        }

        row.addView(TextView(context).apply {
            text = "Settings"
            setTextColor(COL_TEXT_PRIMARY)
            setTextSize(TypedValue.COMPLEX_UNIT_SP, 17f)
            typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD)
        }, LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f))

        val closeBtn = TextView(context).apply {
            text = "✕"
            gravity = Gravity.CENTER
            setTextColor(COL_TEXT_MUTED)
            setTextSize(TypedValue.COMPLEX_UNIT_SP, 13f)
            background = makeRoundedBg(COL_CARD_BG, COL_CARD_BORDER, 15f, 1f)
            setOnClickListener { callbacks.onCloseRequested() }
        }
        row.addView(closeBtn, LinearLayout.LayoutParams(dp(30), dp(30)))
        panelContainer.addView(row)
    }

    private fun buildEnvironmentSection() {
        panelContainer.addView(makeSectionTitle("ENVIRONMENT"))

        val grid = GridLayout(context).apply {
            columnCount = 2
            useDefaultMargins = false
        }
        for (theme in AquariumCatalog.tankList) {
            val card = LinearLayout(context).apply {
                orientation = LinearLayout.HORIZONTAL
                gravity = Gravity.CENTER_VERTICAL
                setPadding(dp(11), dp(11), dp(11), dp(11))
                isClickable = true
                setOnClickListener { callbacks.onSelectBiome(theme.id) }
            }
            card.addView(View(context).apply {
                background = makeCircleBg(theme.surfaceLineColor)
            }, LinearLayout.LayoutParams(dp(8), dp(8)).apply { marginEnd = dp(8) })
            card.addView(TextView(context).apply {
                text = theme.displayName
                setTextColor(COL_TEXT_PRIMARY)
                setTextSize(TypedValue.COMPLEX_UNIT_SP, 12.5f)
                typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.NORMAL)
                maxLines = 1
                ellipsize = TextUtils.TruncateAt.END
            })

            val glp = GridLayout.LayoutParams().apply {
                width = 0
                height = ViewGroup.LayoutParams.WRAP_CONTENT
                columnSpec = GridLayout.spec(GridLayout.UNDEFINED, 1f)
                setMargins(dp(3), dp(3), dp(3), dp(3))
            }
            grid.addView(card, glp)
            biomeCards[theme.id] = card
        }
        panelContainer.addView(
            grid,
            LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT)
        )
    }

    private fun buildFishSection() {
        val headerRow = LinearLayout(context).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setPadding(0, dp(16), 0, dp(4))
        }
        headerRow.addView(TextView(context).apply {
            text = "FISH"
            setTextColor(COL_TEXT_MUTED)
            setTextSize(TypedValue.COMPLEX_UNIT_SP, 11f)
            typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD)
            letterSpacing = 0.09f
        }, LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f))

        resetPairBtn = TextView(context).apply {
            text = "Reset"
            setTextColor(COL_ACCENT_SILVER)
            setTextSize(TypedValue.COMPLEX_UNIT_SP, 11.5f)
            setPadding(dp(8), dp(2), dp(2), dp(2))
            setOnClickListener { callbacks.onUseNativePair() }
        }
        headerRow.addView(resetPairBtn)
        panelContainer.addView(headerRow)

        panelContainer.addView(makeSubLabel("Fish 1"))
        panelContainer.addView(buildSpeciesStrip(0, fish1Chips))

        panelContainer.addView(makeSubLabel("Fish 2"))
        panelContainer.addView(buildSpeciesStrip(1, fish2Chips))
    }

    private fun buildSpeciesStrip(slot: Int, targetMap: MutableMap<SpeciesId, LinearLayout>): HorizontalScrollView {
        val hScroll = HorizontalScrollView(context).apply {
            isHorizontalScrollBarEnabled = false
            overScrollMode = View.OVER_SCROLL_NEVER
        }
        val strip = LinearLayout(context).apply {
            orientation = LinearLayout.HORIZONTAL
            setPadding(0, dp(2), 0, dp(6))
        }
        for (sp in AquariumCatalog.speciesList) {
            val chip = LinearLayout(context).apply {
                orientation = LinearLayout.HORIZONTAL
                gravity = Gravity.CENTER_VERTICAL
                setPadding(dp(11), dp(8), dp(11), dp(8))
                isClickable = true
                setOnClickListener { callbacks.onSelectFish(slot, sp.id) }
            }
            chip.addView(View(context).apply {
                background = makeCircleBg(sp.coreColor)
            }, LinearLayout.LayoutParams(dp(8), dp(8)).apply { marginEnd = dp(7) })
            chip.addView(TextView(context).apply {
                text = sp.displayName
                setTextColor(COL_TEXT_PRIMARY)
                setTextSize(TypedValue.COMPLEX_UNIT_SP, 12f)
            })
            strip.addView(
                chip,
                LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                    marginEnd = dp(6)
                }
            )
            targetMap[sp.id] = chip
        }
        hScroll.addView(strip)
        return hScroll
    }

    private fun buildDisplaySection() {
        panelContainer.addView(makeSectionTitle("DISPLAY"))

        val brightRow = LinearLayout(context).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setPadding(0, dp(2), 0, dp(2))
        }
        brightRow.addView(TextView(context).apply {
            text = "Brightness"
            setTextColor(COL_TEXT_PRIMARY)
            setTextSize(TypedValue.COMPLEX_UNIT_SP, 12.5f)
        }, LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f))

        brightnessValue = TextView(context).apply {
            text = "72%"
            setTextColor(COL_TEXT_MUTED)
            setTextSize(TypedValue.COMPLEX_UNIT_SP, 12f)
        }
        brightRow.addView(brightnessValue)
        panelContainer.addView(brightRow)

        brightnessSeek = SeekBar(context).apply {
            max = 100
            progress = 72
            progressTintList = ColorStateList.valueOf(COL_ACCENT_SILVER)
            thumbTintList = ColorStateList.valueOf(COL_TEXT_PRIMARY)
            progressBackgroundTintList = ColorStateList.valueOf(COL_TRACK_DIM)
            setOnSeekBarChangeListener(object : SeekBar.OnSeekBarChangeListener {
                override fun onProgressChanged(seekBar: SeekBar?, progress: Int, fromUser: Boolean) {
                    if (suppressSliderCallback) return
                    brightnessValue.text = "$progress%"
                    callbacks.onBrightnessSlider(progress / 100f)
                }
                override fun onStartTrackingTouch(seekBar: SeekBar?) = Unit
                override fun onStopTrackingTouch(seekBar: SeekBar?) = Unit
            })
        }
        panelContainer.addView(
            brightnessSeek,
            LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT)
        )

        val switchThumbTint = ColorStateList(
            arrayOf(intArrayOf(android.R.attr.state_checked), intArrayOf()),
            intArrayOf(COL_TEXT_PRIMARY, 0xFF6B7380.toInt())
        )
        val switchTrackTint = ColorStateList(
            arrayOf(intArrayOf(android.R.attr.state_checked), intArrayOf()),
            intArrayOf(0xFF566070.toInt(), COL_TRACK_DIM)
        )

        keepScreenSwitch = Switch(context).apply {
            text = "Keep Screen On"
            setTextColor(COL_TEXT_PRIMARY)
            setTextSize(TypedValue.COMPLEX_UNIT_SP, 12.5f)
            setPadding(0, dp(10), 0, dp(14))
            thumbTintList = switchThumbTint
            trackTintList = switchTrackTint
            setOnCheckedChangeListener { _, checked ->
                if (!suppressSliderCallback) callbacks.onKeepScreenOnToggle(checked)
            }
        }
        panelContainer.addView(keepScreenSwitch)

        val wallpaperBtn = TextView(context).apply {
            text = "Set as Live Wallpaper"
            gravity = Gravity.CENTER
            setTextColor(COL_TEXT_PRIMARY)
            setTextSize(TypedValue.COMPLEX_UNIT_SP, 13f)
            typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD)
            setPadding(dp(12), dp(12), dp(12), dp(12))
            background = makeRoundedBg(COL_CARD_BG_SELECTED, 0xFF3E4554.toInt(), 12f, 1f)
            setOnClickListener { callbacks.onSetLiveWallpaper() }
        }
        panelContainer.addView(
            wallpaperBtn,
            LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT)
        )
    }

    private fun makeSectionTitle(title: String): TextView = TextView(context).apply {
        text = title
        setTextColor(COL_TEXT_MUTED)
        setTextSize(TypedValue.COMPLEX_UNIT_SP, 11f)
        typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD)
        letterSpacing = 0.09f
        setPadding(0, dp(14), 0, dp(6))
    }

    private fun makeSubLabel(label: String): TextView = TextView(context).apply {
        text = label
        setTextColor(COL_TEXT_MUTED)
        setTextSize(TypedValue.COMPLEX_UNIT_SP, 11.5f)
        setPadding(0, dp(4), 0, dp(2))
    }

    private fun makeRoundedBg(fillColor: Int, strokeColor: Int, radiusDp: Float, strokeDp: Float): GradientDrawable =
        GradientDrawable().apply {
            shape = GradientDrawable.RECTANGLE
            cornerRadius = radiusDp * density
            setColor(fillColor)
            setStroke((strokeDp * density).roundToInt().coerceAtLeast(1), strokeColor)
        }

    private fun makeCircleBg(fillColor: Int): GradientDrawable =
        GradientDrawable().apply {
            shape = GradientDrawable.OVAL
            setColor(fillColor)
        }

    private fun dp(v: Int): Int = (v * density).roundToInt()
}
