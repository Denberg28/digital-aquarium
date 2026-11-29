package com.denberg28.digitalaquarium

import android.content.Context
import android.content.res.ColorStateList
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.util.TypedValue
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.widget.FrameLayout
import android.widget.HorizontalScrollView
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.Switch
import android.widget.TextView
import kotlin.math.min
import kotlin.math.roundToInt

// UI — Minimal matte dark-slate Settings sheet (Quick Rotate/Random, horizontal Environment & Fish strips, Audio & Display)
class GearMenuSheet(
    context: Context,
    private val callbacks: Callbacks,
) : FrameLayout(context) {

    interface Callbacks {
        fun onSelectBiome(biome: TankBiomeId)
        fun onSelectFish(slot: Int, species: SpeciesId)
        fun onUseNativePair()
        fun onToggleOrientation()
        fun onRandomizeMix()
        fun onCalmPianoToggle(enabled: Boolean)
        fun onOceanWavesToggle(enabled: Boolean)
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
    private val scrollPanel: ScrollView
    private val panelContainer: LinearLayout
    private val biomeCards = mutableMapOf<TankBiomeId, LinearLayout>()
    private val fish1Chips = mutableMapOf<SpeciesId, LinearLayout>()
    private val fish2Chips = mutableMapOf<SpeciesId, LinearLayout>()
    private lateinit var biomeScroll: HorizontalScrollView
    private lateinit var fish1Scroll: HorizontalScrollView
    private lateinit var fish2Scroll: HorizontalScrollView
    private lateinit var orientationBtn: TextView
    private lateinit var resetPairBtn: TextView
    private lateinit var calmPianoSwitch: Switch
    private lateinit var oceanWavesSwitch: Switch
    private lateinit var keepScreenSwitch: Switch

    private var suppressCallback = false

    init {
        visibility = View.GONE
        alpha = 0f
        setBackgroundColor(Color.argb(150, 0, 0, 0))
        isClickable = true
        setOnClickListener { callbacks.onCloseRequested() }

        val screenW = resources.displayMetrics.widthPixels
        val panelWidth = computePanelWidth(screenW)
        scrollPanel = ScrollView(context).apply {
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
        scrollPanel.addView(
            panelContainer,
            ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT)
        )

        val lp = LayoutParams(panelWidth, LayoutParams.WRAP_CONTENT).apply {
            gravity = Gravity.CENTER
            val m = dp(14)
            setMargins(m, m, m, m)
        }
        addView(scrollPanel, lp)

        buildHeader()
        buildQuickControlsRow()
        buildEnvironmentSection()
        buildFishSection()
        buildDisplaySection()
    }

    override fun onSizeChanged(w: Int, h: Int, oldw: Int, oldh: Int) {
        super.onSizeChanged(w, h, oldw, oldh)
        if (w > 0 && w != oldw) {
            val lp = scrollPanel.layoutParams as? LayoutParams ?: return
            val desired = computePanelWidth(w)
            if (lp.width != desired) {
                lp.width = desired
                scrollPanel.layoutParams = lp
            }
        }
    }

    private fun computePanelWidth(containerW: Int): Int {
        val maxW = (348f * density).roundToInt()
        val availW = (containerW - dp(28)).coerceAtLeast(dp(240))
        return min(maxW, availW)
    }

    private var showing: Boolean = false

    fun showMenu(settings: AquariumSettings, isLandscape: Boolean) {
        showing = true
        isClickable = true
        refreshState(settings, isLandscape, scrollToSelected = true)
        visibility = View.VISIBLE
        animate().cancel()
        animate().alpha(1f).setDuration(170L).start()
    }

    fun hideMenu() {
        showing = false
        isClickable = false
        animate().cancel()
        animate().alpha(0f).setDuration(130L).withEndAction {
            if (!showing) visibility = View.GONE
        }.start()
    }

    fun isShowing(): Boolean = showing

    fun refreshState(settings: AquariumSettings, isLandscape: Boolean, scrollToSelected: Boolean = false) {
        val activeTheme = AquariumCatalog.getTank(settings.biome)

        orientationBtn.text = if (isLandscape) "↻ Portrait" else "↻ Landscape"

        for ((biome, card) in biomeCards) {
            val selected = (biome == settings.biome)
            card.background = makeRoundedBg(
                fillColor = if (selected) COL_CARD_BG_SELECTED else COL_CARD_BG,
                strokeColor = if (selected) COL_CARD_BORDER_SELECTED else COL_CARD_BORDER,
                radiusDp = 10f,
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

        if (scrollToSelected) {
            scrollChipIntoView(biomeScroll, biomeCards[settings.biome])
            scrollChipIntoView(fish1Scroll, fish1Chips[settings.fish1])
            scrollChipIntoView(fish2Scroll, fish2Chips[settings.fish2])
        }

        val isNative = (settings.fish1 == activeTheme.speciesA && settings.fish2 == activeTheme.speciesB)
        resetPairBtn.visibility = if (isNative) View.INVISIBLE else View.VISIBLE

        suppressCallback = true
        calmPianoSwitch.isChecked = settings.calmPiano
        oceanWavesSwitch.isChecked = settings.oceanWaves
        keepScreenSwitch.isChecked = settings.keepScreenOn
        suppressCallback = false
    }

    private fun scrollChipIntoView(scroll: HorizontalScrollView, chip: View?) {
        if (chip == null) return
        scroll.post {
            val targetX = (chip.left - dp(24)).coerceAtLeast(0)
            scroll.smoothScrollTo(targetX, 0)
        }
    }

    private fun buildHeader() {
        val row = LinearLayout(context).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setPadding(0, 0, 0, dp(8))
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

    private fun buildQuickControlsRow() {
        val row = LinearLayout(context).apply {
            orientation = LinearLayout.HORIZONTAL
            setPadding(0, dp(4), 0, dp(2))
        }

        orientationBtn = TextView(context).apply {
            text = "↻ Landscape"
            gravity = Gravity.CENTER
            setTextColor(COL_TEXT_PRIMARY)
            setTextSize(TypedValue.COMPLEX_UNIT_SP, 12.5f)
            typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD)
            setPadding(dp(10), dp(10), dp(10), dp(10))
            background = makeRoundedBg(COL_CARD_BG, COL_CARD_BORDER, 12f, 1f)
            setOnClickListener { callbacks.onToggleOrientation() }
        }

        val randomBtn = TextView(context).apply {
            text = "✦ Random"
            gravity = Gravity.CENTER
            setTextColor(COL_TEXT_PRIMARY)
            setTextSize(TypedValue.COMPLEX_UNIT_SP, 12.5f)
            typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD)
            setPadding(dp(10), dp(10), dp(10), dp(10))
            background = makeRoundedBg(COL_CARD_BG_SELECTED, 0xFF3E4554.toInt(), 12f, 1f)
            setOnClickListener { callbacks.onRandomizeMix() }
        }

        row.addView(
            orientationBtn,
            LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply {
                marginEnd = dp(6)
            }
        )
        row.addView(
            randomBtn,
            LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        )
        panelContainer.addView(
            row,
            LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT)
        )
    }

    private fun buildEnvironmentSection() {
        panelContainer.addView(makeSectionTitle("ENVIRONMENT"))

        biomeScroll = HorizontalScrollView(context).apply {
            isHorizontalScrollBarEnabled = false
            overScrollMode = View.OVER_SCROLL_NEVER
        }
        val strip = LinearLayout(context).apply {
            orientation = LinearLayout.HORIZONTAL
            setPadding(0, dp(2), 0, dp(4))
        }
        for (theme in AquariumCatalog.tankList) {
            val chip = LinearLayout(context).apply {
                orientation = LinearLayout.HORIZONTAL
                gravity = Gravity.CENTER_VERTICAL
                setPadding(dp(12), dp(9), dp(12), dp(9))
                isClickable = true
                setOnClickListener { callbacks.onSelectBiome(theme.id) }
            }
            chip.addView(View(context).apply {
                background = makeCircleBg(theme.surfaceLineColor)
            }, LinearLayout.LayoutParams(dp(8), dp(8)).apply { marginEnd = dp(7) })
            chip.addView(TextView(context).apply {
                text = theme.displayName
                setTextColor(COL_TEXT_PRIMARY)
                setTextSize(TypedValue.COMPLEX_UNIT_SP, 12f)
            })
            strip.addView(
                chip,
                LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                    marginEnd = dp(6)
                }
            )
            biomeCards[theme.id] = chip
        }
        biomeScroll.addView(strip)
        panelContainer.addView(biomeScroll)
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
        fish1Scroll = buildSpeciesStrip(0, fish1Chips)
        panelContainer.addView(fish1Scroll)

        panelContainer.addView(makeSubLabel("Fish 2"))
        fish2Scroll = buildSpeciesStrip(1, fish2Chips)
        panelContainer.addView(fish2Scroll)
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

        val switchThumbTint = ColorStateList(
            arrayOf(intArrayOf(android.R.attr.state_checked), intArrayOf()),
            intArrayOf(COL_TEXT_PRIMARY, 0xFF6B7380.toInt())
        )
        val switchTrackTint = ColorStateList(
            arrayOf(intArrayOf(android.R.attr.state_checked), intArrayOf()),
            intArrayOf(0xFF566070.toInt(), COL_TRACK_DIM)
        )

        calmPianoSwitch = Switch(context).apply {
            text = "Deep Sleep Rhodes"
            setTextColor(COL_TEXT_PRIMARY)
            setTextSize(TypedValue.COMPLEX_UNIT_SP, 12.5f)
            setPadding(0, dp(4), 0, dp(6))
            thumbTintList = switchThumbTint
            trackTintList = switchTrackTint
            setOnCheckedChangeListener { _, checked ->
                if (!suppressCallback) callbacks.onCalmPianoToggle(checked)
            }
        }
        panelContainer.addView(calmPianoSwitch)

        oceanWavesSwitch = Switch(context).apply {
            text = "Deep Sea Waves"
            setTextColor(COL_TEXT_PRIMARY)
            setTextSize(TypedValue.COMPLEX_UNIT_SP, 12.5f)
            setPadding(0, dp(4), 0, dp(6))
            thumbTintList = switchThumbTint
            trackTintList = switchTrackTint
            setOnCheckedChangeListener { _, checked ->
                if (!suppressCallback) callbacks.onOceanWavesToggle(checked)
            }
        }
        panelContainer.addView(oceanWavesSwitch)

        keepScreenSwitch = Switch(context).apply {
            text = "Keep Screen On"
            setTextColor(COL_TEXT_PRIMARY)
            setTextSize(TypedValue.COMPLEX_UNIT_SP, 12.5f)
            setPadding(0, dp(4), 0, dp(14))
            thumbTintList = switchThumbTint
            trackTintList = switchTrackTint
            setOnCheckedChangeListener { _, checked ->
                if (!suppressCallback) callbacks.onKeepScreenOnToggle(checked)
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
