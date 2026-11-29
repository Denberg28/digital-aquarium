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

// UI — Sleek dark OLED Gear Menu drawer for choosing Aquarium Environments, Fish 1/2 Breeds, and Display controls
class GearMenuSheet(
    context: Context,
    private val callbacks: Callbacks,
) : FrameLayout(context) {

    interface Callbacks {
        fun onSelectBiome(biome: TankBiomeId)
        fun onSelectFish(slot: Int, species: SpeciesId)
        fun onUseNativePair()
        fun onActionFeed()
        fun onActionReunion()
        fun onActionSurfaceKiss()
        fun onActionHatchChild()
        fun onActionTideSurge()
        fun onActionVisitor()
        fun onActionCrawler()
        fun onBrightnessSlider(norm: Float)
        fun onKeepScreenOnToggle(enabled: Boolean)
        fun onCrispGlowToggle(enabled: Boolean)
        fun onSetLiveWallpaper()
        fun onCloseRequested()
    }

    private val density = resources.displayMetrics.density
    private val panelContainer: LinearLayout
    private val biomeCards = mutableMapOf<TankBiomeId, LinearLayout>()
    private val fish1Chips = mutableMapOf<SpeciesId, LinearLayout>()
    private val fish2Chips = mutableMapOf<SpeciesId, LinearLayout>()
    private lateinit var pairModeBadge: TextView
    private lateinit var nativePairBtn: TextView
    private lateinit var brightnessSeek: SeekBar
    private lateinit var brightnessLabel: TextView
    private lateinit var keepScreenSwitch: Switch
    private lateinit var crispGlowSwitch: Switch

    private var suppressSliderCallback = false

    init {
        visibility = View.GONE
        alpha = 0f
        setBackgroundColor(Color.argb(145, 0, 0, 0))
        isClickable = true
        setOnClickListener { callbacks.onCloseRequested() }

        val screenW = resources.displayMetrics.widthPixels
        val panelWidth = min((344f * density).roundToInt(), (screenW - dp(24)).coerceAtLeast(dp(260)))
        val scroll = ScrollView(context).apply {
            isVerticalScrollBarEnabled = false
            overScrollMode = View.OVER_SCROLL_NEVER
            background = makeRoundedBg(0xF2060D15.toInt(), 0xFF1A4660.toInt(), 18f, 1.2f)
            isClickable = true
        }

        panelContainer = LinearLayout(context).apply {
            orientation = LinearLayout.VERTICAL
            val pad = dp(16)
            setPadding(pad, pad, pad, pad)
        }
        scroll.addView(panelContainer, ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT))

        val lp = LayoutParams(panelWidth, LayoutParams.WRAP_CONTENT).apply {
            gravity = Gravity.END or Gravity.CENTER_VERTICAL
            val m = dp(14)
            setMargins(m, m, m, m)
        }
        addView(scroll, lp)

        buildHeader()
        buildBiomeSection()
        buildFishBreedSection()
        buildActionsSection()
        buildDisplaySection()
    }

    fun showMenu(settings: AquariumSettings) {
        refreshState(settings)
        visibility = View.VISIBLE
        animate().cancel()
        animate().alpha(1f).setDuration(180L).start()
    }

    fun hideMenu() {
        animate().cancel()
        animate().alpha(0f).setDuration(140L).withEndAction {
            visibility = View.GONE
        }.start()
    }

    fun isShowing(): Boolean = visibility == View.VISIBLE

    fun refreshState(settings: AquariumSettings) {
        val activeTheme = AquariumCatalog.getTank(settings.biome)

        for ((biome, card) in biomeCards) {
            val selected = (biome == settings.biome)
            val theme = AquariumCatalog.getTank(biome)
            card.background = makeRoundedBg(
                fillColor = if (selected) 0xFF0B2030.toInt() else 0xFF08121B.toInt(),
                strokeColor = if (selected) theme.surfaceLineColor else 0xFF173144.toInt(),
                radiusDp = 12f,
                strokeDp = if (selected) 1.6f else 1.0f
            )
        }

        for ((sp, chip) in fish1Chips) {
            val selected = (sp == settings.fish1)
            val def = AquariumCatalog.getSpecies(sp)
            chip.background = makeRoundedBg(
                fillColor = if (selected) 0xFF0E2636.toInt() else 0xFF08121B.toInt(),
                strokeColor = if (selected) def.coreColor else 0xFF183142.toInt(),
                radiusDp = 10f,
                strokeDp = if (selected) 1.5f else 1.0f
            )
        }

        for ((sp, chip) in fish2Chips) {
            val selected = (sp == settings.fish2)
            val def = AquariumCatalog.getSpecies(sp)
            chip.background = makeRoundedBg(
                fillColor = if (selected) 0xFF0E2636.toInt() else 0xFF08121B.toInt(),
                strokeColor = if (selected) def.coreColor else 0xFF183142.toInt(),
                radiusDp = 10f,
                strokeDp = if (selected) 1.5f else 1.0f
            )
        }

        val isNative = (settings.fish1 == activeTheme.speciesA && settings.fish2 == activeTheme.speciesB)
        pairModeBadge.text = if (isNative) "Native Pair" else "Custom Mix"
        pairModeBadge.setTextColor(if (isNative) 0xFF4CE4FF.toInt() else 0xFFFFC832.toInt())
        nativePairBtn.alpha = if (isNative) 0.45f else 1.0f
        nativePairBtn.isEnabled = !isNative

        suppressSliderCallback = true
        val pct = (settings.brightnessNorm * 100f).roundToInt().coerceIn(0, 100)
        brightnessSeek.progress = pct
        brightnessLabel.text = "Brightness  $pct%"
        keepScreenSwitch.isChecked = settings.keepScreenOn
        crispGlowSwitch.isChecked = settings.crispGlow
        suppressSliderCallback = false
    }

    private fun buildHeader() {
        val row = LinearLayout(context).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }

        val titleCol = LinearLayout(context).apply { orientation = LinearLayout.VERTICAL }
        titleCol.addView(TextView(context).apply {
            text = "DIGITAL AQUARIUM"
            setTextColor(0xFFEAF8FF.toInt())
            setTextSize(TypedValue.COMPLEX_UNIT_SP, 15f)
            typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD)
            letterSpacing = 0.08f
        })
        titleCol.addView(TextView(context).apply {
            text = "High-DPI OLED • 6 Biomes • 14 Breeds"
            setTextColor(0xFF6B9BB3.toInt())
            setTextSize(TypedValue.COMPLEX_UNIT_SP, 11f)
        })
        row.addView(titleCol, LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f))

        val closeBtn = TextView(context).apply {
            text = "✕"
            gravity = Gravity.CENTER
            setTextColor(0xFFA8D8EC.toInt())
            setTextSize(TypedValue.COMPLEX_UNIT_SP, 14f)
            background = makeRoundedBg(0xFF0C1C29.toInt(), 0xFF1F4B66.toInt(), 16f, 1f)
            setOnClickListener { callbacks.onCloseRequested() }
        }
        row.addView(closeBtn, LinearLayout.LayoutParams(dp(32), dp(32)))
        panelContainer.addView(row)
    }

    private fun buildBiomeSection() {
        panelContainer.addView(makeSectionTitle("AQUARIUM ENVIRONMENT"))

        val grid = GridLayout(context).apply {
            columnCount = 2
            useDefaultMargins = false
        }
        for (theme in AquariumCatalog.tankList) {
            val card = LinearLayout(context).apply {
                orientation = LinearLayout.VERTICAL
                setPadding(dp(10), dp(9), dp(10), dp(9))
                isClickable = true
                setOnClickListener { callbacks.onSelectBiome(theme.id) }
            }
            val topRow = LinearLayout(context).apply {
                orientation = LinearLayout.HORIZONTAL
                gravity = Gravity.CENTER_VERTICAL
            }
            val swatch = View(context).apply {
                background = makeCircleBg(theme.surfaceLineColor)
            }
            topRow.addView(swatch, LinearLayout.LayoutParams(dp(9), dp(9)).apply { marginEnd = dp(7) })
            topRow.addView(TextView(context).apply {
                text = theme.displayName
                setTextColor(0xFFE8F7FF.toInt())
                setTextSize(TypedValue.COMPLEX_UNIT_SP, 12f)
                typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD)
                maxLines = 1
                ellipsize = TextUtils.TruncateAt.END
            })
            card.addView(topRow)
            card.addView(TextView(context).apply {
                text = theme.subtitle
                setTextColor(0xFF7CA4B8.toInt())
                setTextSize(TypedValue.COMPLEX_UNIT_SP, 10f)
                maxLines = 1
                ellipsize = TextUtils.TruncateAt.END
                setPadding(0, dp(2), 0, 0)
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
        panelContainer.addView(grid, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT))
    }

    private fun buildFishBreedSection() {
        val headerRow = LinearLayout(context).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setPadding(0, dp(14), 0, dp(4))
        }
        headerRow.addView(TextView(context).apply {
            text = "FISH BREEDS (MIX & MATCH)"
            setTextColor(0xFF7EC8E3.toInt())
            setTextSize(TypedValue.COMPLEX_UNIT_SP, 11f)
            typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD)
            letterSpacing = 0.08f
        }, LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f))

        pairModeBadge = TextView(context).apply {
            text = "Native Pair"
            setTextSize(TypedValue.COMPLEX_UNIT_SP, 10.5f)
            typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD)
            setPadding(0, 0, dp(8), 0)
        }
        headerRow.addView(pairModeBadge)

        nativePairBtn = TextView(context).apply {
            text = "Reset Pair"
            setTextColor(0xFFD6F4FF.toInt())
            setTextSize(TypedValue.COMPLEX_UNIT_SP, 10.5f)
            setPadding(dp(8), dp(4), dp(8), dp(4))
            background = makeRoundedBg(0xFF0C2130.toInt(), 0xFF225B7A.toInt(), 8f, 1f)
            setOnClickListener { callbacks.onUseNativePair() }
        }
        headerRow.addView(nativePairBtn)
        panelContainer.addView(headerRow)

        panelContainer.addView(makeSubLabel("Fish 1 (Hero)"))
        panelContainer.addView(buildSpeciesStrip(0, fish1Chips))

        panelContainer.addView(makeSubLabel("Fish 2 (Companion)"))
        panelContainer.addView(buildSpeciesStrip(1, fish2Chips))
    }

    private fun buildSpeciesStrip(slot: Int, targetMap: MutableMap<SpeciesId, LinearLayout>): HorizontalScrollView {
        val hScroll = HorizontalScrollView(context).apply {
            isHorizontalScrollBarEnabled = false
            overScrollMode = View.OVER_SCROLL_NEVER
        }
        val strip = LinearLayout(context).apply {
            orientation = LinearLayout.HORIZONTAL
            setPadding(0, dp(2), 0, dp(4))
        }
        for (sp in AquariumCatalog.speciesList) {
            val chip = LinearLayout(context).apply {
                orientation = LinearLayout.VERTICAL
                setPadding(dp(10), dp(7), dp(10), dp(7))
                isClickable = true
                setOnClickListener { callbacks.onSelectFish(slot, sp.id) }
            }
            val topRow = LinearLayout(context).apply {
                orientation = LinearLayout.HORIZONTAL
                gravity = Gravity.CENTER_VERTICAL
            }
            topRow.addView(View(context).apply {
                background = makeCircleBg(sp.coreColor)
            }, LinearLayout.LayoutParams(dp(8), dp(8)).apply { marginEnd = dp(6) })
            topRow.addView(TextView(context).apply {
                text = sp.displayName
                setTextColor(0xFFEAF8FF.toInt())
                setTextSize(TypedValue.COMPLEX_UNIT_SP, 11.5f)
                typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD)
            })
            chip.addView(topRow)
            chip.addView(TextView(context).apply {
                text = sp.breedStyle.label
                setTextColor(0xFF7CA4B8.toInt())
                setTextSize(TypedValue.COMPLEX_UNIT_SP, 9.5f)
                setPadding(0, dp(1), 0, 0)
            })
            strip.addView(chip, LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                marginEnd = dp(6)
            })
            targetMap[sp.id] = chip
        }
        hScroll.addView(strip)
        return hScroll
    }

    private fun buildActionsSection() {
        panelContainer.addView(makeSectionTitle("LIVE AQUARIUM ACTIONS"))

        val actions = listOf(
            "Feed" to { callbacks.onActionFeed() },
            "Reunion" to { callbacks.onActionReunion() },
            "Surface Kiss" to { callbacks.onActionSurfaceKiss() },
            "Hatch Child" to { callbacks.onActionHatchChild() },
            "Tide Surge" to { callbacks.onActionTideSurge() },
            "Visitor" to { callbacks.onActionVisitor() },
            "Crawler" to { callbacks.onActionCrawler() },
        )

        val grid = GridLayout(context).apply { columnCount = 3 }
        for ((label, action) in actions) {
            val pill = TextView(context).apply {
                text = label
                gravity = Gravity.CENTER
                setTextColor(0xFFD6F5FF.toInt())
                setTextSize(TypedValue.COMPLEX_UNIT_SP, 11f)
                typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD)
                setPadding(dp(8), dp(8), dp(8), dp(8))
                background = makeRoundedBg(0xFF0A1A26.toInt(), 0xFF1F4E6B.toInt(), 10f, 1f)
                setOnClickListener { action() }
            }
            val glp = GridLayout.LayoutParams().apply {
                width = 0
                height = ViewGroup.LayoutParams.WRAP_CONTENT
                columnSpec = GridLayout.spec(GridLayout.UNDEFINED, 1f)
                setMargins(dp(3), dp(3), dp(3), dp(3))
            }
            grid.addView(pill, glp)
        }
        panelContainer.addView(grid, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT))
    }

    private fun buildDisplaySection() {
        panelContainer.addView(makeSectionTitle("OLED DISPLAY & WALLPAPER"))

        brightnessLabel = TextView(context).apply {
            text = "Brightness  72%"
            setTextColor(0xFFC8E9F8.toInt())
            setTextSize(TypedValue.COMPLEX_UNIT_SP, 11.5f)
            setPadding(0, dp(2), 0, dp(2))
        }
        panelContainer.addView(brightnessLabel)

        brightnessSeek = SeekBar(context).apply {
            max = 100
            progress = 72
            progressTintList = ColorStateList.valueOf(0xFF26D8FF.toInt())
            thumbTintList = ColorStateList.valueOf(0xFF8CF5FF.toInt())
            setOnSeekBarChangeListener(object : SeekBar.OnSeekBarChangeListener {
                override fun onProgressChanged(seekBar: SeekBar?, progress: Int, fromUser: Boolean) {
                    if (suppressSliderCallback) return
                    brightnessLabel.text = "Brightness  $progress%"
                    callbacks.onBrightnessSlider(progress / 100f)
                }
                override fun onStartTrackingTouch(seekBar: SeekBar?) = Unit
                override fun onStopTrackingTouch(seekBar: SeekBar?) = Unit
            })
        }
        panelContainer.addView(brightnessSeek, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT))

        val switchThumbTint = ColorStateList(
            arrayOf(intArrayOf(android.R.attr.state_checked), intArrayOf()),
            intArrayOf(0xFF26D8FF.toInt(), 0xFF6B8A9C.toInt())
        )
        val switchTrackTint = ColorStateList(
            arrayOf(intArrayOf(android.R.attr.state_checked), intArrayOf()),
            intArrayOf(0xFF104863.toInt(), 0xFF162733.toInt())
        )

        keepScreenSwitch = Switch(context).apply {
            text = "Keep Screen On"
            setTextColor(0xFFD6F2FF.toInt())
            setTextSize(TypedValue.COMPLEX_UNIT_SP, 12f)
            setPadding(0, dp(8), 0, dp(4))
            thumbTintList = switchThumbTint
            trackTintList = switchTrackTint
            setOnCheckedChangeListener { _, checked ->
                if (!suppressSliderCallback) callbacks.onKeepScreenOnToggle(checked)
            }
        }
        panelContainer.addView(keepScreenSwitch)

        crispGlowSwitch = Switch(context).apply {
            text = "Subtle Neon Aura (Off = Razor Zero-Fog)"
            setTextColor(0xFFD6F2FF.toInt())
            setTextSize(TypedValue.COMPLEX_UNIT_SP, 12f)
            setPadding(0, dp(4), 0, dp(10))
            thumbTintList = switchThumbTint
            trackTintList = switchTrackTint
            setOnCheckedChangeListener { _, checked ->
                if (!suppressSliderCallback) callbacks.onCrispGlowToggle(checked)
            }
        }
        panelContainer.addView(crispGlowSwitch)

        val wallpaperBtn = TextView(context).apply {
            text = "SET AS LIVE WALLPAPER"
            gravity = Gravity.CENTER
            setTextColor(0xFF00131C.toInt())
            setTextSize(TypedValue.COMPLEX_UNIT_SP, 12f)
            typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD)
            letterSpacing = 0.06f
            setPadding(dp(12), dp(11), dp(12), dp(11))
            background = makeRoundedBg(0xFF26D8FF.toInt(), 0xFF8CF5FF.toInt(), 12f, 1f)
            setOnClickListener { callbacks.onSetLiveWallpaper() }
        }
        panelContainer.addView(wallpaperBtn, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT))

        panelContainer.addView(TextView(context).apply {
            text = "Gestures: Tap top to feed • Tap bottom to ripple • Swipe L/R to switch tank • Left-edge vertical swipe for brightness"
            setTextColor(0xFF5D89A0.toInt())
            setTextSize(TypedValue.COMPLEX_UNIT_SP, 10f)
            setPadding(0, dp(10), 0, 0)
        })
    }

    private fun makeSectionTitle(title: String): TextView = TextView(context).apply {
        text = title
        setTextColor(0xFF7EC8E3.toInt())
        setTextSize(TypedValue.COMPLEX_UNIT_SP, 11f)
        typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD)
        letterSpacing = 0.08f
        setPadding(0, dp(14), 0, dp(6))
    }

    private fun makeSubLabel(label: String): TextView = TextView(context).apply {
        text = label
        setTextColor(0xFFA8CFE0.toInt())
        setTextSize(TypedValue.COMPLEX_UNIT_SP, 11f)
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
