package com.denberg28.pixelbone

import android.content.Context
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.view.Gravity
import android.view.View
import android.widget.FrameLayout
import android.widget.HorizontalScrollView
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView

// ---------------------------------------------------------------------------
// UI — Minimal Matte Settings Sheet for Pixel Bone (6 Worlds + 6 Hero Outfits)
// ---------------------------------------------------------------------------
class GearMenuSheet(
    context: Context,
    private val onBiomeSelected: (CampBiomeId) -> Unit,
    private val onStyleSelected: (SkeletonStyleId) -> Unit,
    private val onOrientationToggled: () -> Unit,
    private val onRandomMix: () -> Unit,
    private val onBonfireAudioToggled: (Boolean) -> Unit,
    private val onChordsAudioToggled: (Boolean) -> Unit,
    private val onKeepScreenOnToggled: (Boolean) -> Unit,
    private val onSetWallpaper: () -> Unit,
    private val onDismiss: () -> Unit,
) : FrameLayout(context) {

    private val dp = context.resources.displayMetrics.density
    private fun dpI(v: Float): Int = (v * dp).toInt()

    private val panel: LinearLayout
    private val orientationBtn: TextView
    private val biomeChips = mutableMapOf<CampBiomeId, TextView>()
    private val styleChips = mutableMapOf<SkeletonStyleId, TextView>()
    private lateinit var bonfireToggle: TextView
    private lateinit var chordsToggle: TextView
    private lateinit var keepOnToggle: TextView

    var isShowing: Boolean = false
        private set

    init {
        visibility = View.GONE
        alpha = 0f
        setBackgroundColor(Color.argb(145, 0, 0, 0))
        setOnClickListener { hide() }

        val scroll = ScrollView(context).apply {
            isVerticalScrollBarEnabled = false
        }

        panel = LinearLayout(context).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dpI(18f), dpI(16f), dpI(18f), dpI(18f))
            background = GradientDrawable().apply {
                setColor(Color.argb(242, 14, 18, 24))
                cornerRadius = dp * 18f
                setStroke(dpI(1.2f), Color.argb(110, 255, 198, 118))
            }
            setOnClickListener { /* consume */ }
        }

        // Header
        val header = LinearLayout(context).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }
        header.addView(TextView(context).apply {
            text = "PIXEL BONE"
            textSize = 15f
            typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD)
            setTextColor(Color.rgb(245, 240, 228))
            letterSpacing = 0.08f
        }, LinearLayout.LayoutParams(0, LayoutParams.WRAP_CONTENT, 1f))
        header.addView(TextView(context).apply {
            text = "✕"
            textSize = 16f
            setTextColor(Color.rgb(184, 196, 210))
            setPadding(dpI(10f), dpI(4f), dpI(4f), dpI(4f))
            setOnClickListener { hide() }
        })
        panel.addView(header)

        // Quick Controls row (Orientation + Random Mix)
        val quickRow = LinearLayout(context).apply {
            orientation = LinearLayout.HORIZONTAL
            setPadding(0, dpI(12f), 0, dpI(6f))
        }
        orientationBtn = makeActionPill("↻ Landscape") { onOrientationToggled() }
        val randomBtn = makeActionPill("✦ Random") { onRandomMix() }
        quickRow.addView(orientationBtn, LinearLayout.LayoutParams(0, LayoutParams.WRAP_CONTENT, 1f).apply { rightMargin = dpI(8f) })
        quickRow.addView(randomBtn, LinearLayout.LayoutParams(0, LayoutParams.WRAP_CONTENT, 1f))
        panel.addView(quickRow)

        // Horizontal Environment Strip (6 Campfire Worlds)
        panel.addView(makeSectionLabel("CAMPFIRE WORLD"))
        val biomeScroll = HorizontalScrollView(context).apply { isHorizontalScrollBarEnabled = false }
        val biomeRow = LinearLayout(context).apply { orientation = LinearLayout.HORIZONTAL }
        for (b in CampfireCatalog.biomeList) {
            val chip = makeChip(b.shortName) { onBiomeSelected(b.id) }
            biomeChips[b.id] = chip
            biomeRow.addView(chip, LinearLayout.LayoutParams(LayoutParams.WRAP_CONTENT, LayoutParams.WRAP_CONTENT).apply { rightMargin = dpI(8f) })
        }
        biomeScroll.addView(biomeRow)
        panel.addView(biomeScroll, LinearLayout.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT).apply { bottomMargin = dpI(10f) })

        // Horizontal Skeleton Adventurer Strip (6 Hero Outfits)
        panel.addView(makeSectionLabel("HERO OUTFIT  (MARROW)"))
        val styleScroll = HorizontalScrollView(context).apply { isHorizontalScrollBarEnabled = false }
        val styleRow = LinearLayout(context).apply { orientation = LinearLayout.HORIZONTAL }
        for (s in CampfireCatalog.skeletonList) {
            val chip = makeChip(s.shortName) { onStyleSelected(s.id) }
            styleChips[s.id] = chip
            styleRow.addView(chip, LinearLayout.LayoutParams(LayoutParams.WRAP_CONTENT, LayoutParams.WRAP_CONTENT).apply { rightMargin = dpI(8f) })
        }
        styleScroll.addView(styleRow)
        panel.addView(styleScroll, LinearLayout.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT).apply { bottomMargin = dpI(12f) })

        // Toggles
        panel.addView(makeSectionLabel("SOUND & DISPLAY"))
        bonfireToggle = makeToggleRow("Crackling Bonfire & Forest") {
            val next = it.tag as? Boolean ?: false
            onBonfireAudioToggled(!next)
        }
        chordsToggle = makeToggleRow("Soft Campfire Hum") {
            val next = it.tag as? Boolean ?: false
            onChordsAudioToggled(!next)
        }
        keepOnToggle = makeToggleRow("Keep Screen On") {
            val next = it.tag as? Boolean ?: false
            onKeepScreenOnToggled(!next)
        }
        panel.addView(bonfireToggle)
        panel.addView(chordsToggle)
        panel.addView(keepOnToggle)

        // Set as Live Wallpaper button
        val wpBtn = makeActionPill("Set as Live Wallpaper", accent = true) { onSetWallpaper() }
        panel.addView(wpBtn, LinearLayout.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT).apply { topMargin = dpI(12f) })

        scroll.addView(panel)
        val lp = LayoutParams(dpI(332f), LayoutParams.WRAP_CONTENT, Gravity.CENTER)
        addView(scroll, lp)
    }

    override fun onSizeChanged(w: Int, h: Int, oldw: Int, oldh: Int) {
        super.onSizeChanged(w, h, oldw, oldh)
        if (w > 0 && childCount > 0) {
            val targetW = (w * 0.88f).toInt().coerceAtMost(dpI(380f))
            val child = getChildAt(0)
            val lp = child.layoutParams as LayoutParams
            lp.width = targetW
            child.layoutParams = lp
        }
    }

    fun sync(settings: BoneSettings) {
        orientationBtn.text = if (settings.orientationMode == OrientationMode.LANDSCAPE) "↻ Portrait" else "↻ Landscape"
        for ((id, tv) in biomeChips) styleChipState(tv, id == settings.activeBiome)
        for ((id, tv) in styleChips) styleChipState(tv, id == settings.activeStyle)
        setToggleState(bonfireToggle, "Crackling Bonfire & Forest", settings.bonfireAudioEnabled)
        setToggleState(chordsToggle, "Soft Campfire Hum", settings.campfireChordsEnabled)
        setToggleState(keepOnToggle, "Keep Screen On", settings.keepScreenOn)
    }

    fun show(settings: BoneSettings) {
        sync(settings)
        isShowing = true
        visibility = View.VISIBLE
        isClickable = true
        animate().cancel()
        animate().alpha(1f).setDuration(180L).start()
    }

    fun hide() {
        if (!isShowing) return
        isShowing = false
        isClickable = false
        animate().cancel()
        animate().alpha(0f).setDuration(150L).withEndAction {
            if (!isShowing) visibility = View.GONE
        }.start()
        onDismiss()
    }

    private fun makeSectionLabel(title: String): TextView = TextView(context).apply {
        text = title
        textSize = 10.5f
        letterSpacing = 0.12f
        typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD)
        setTextColor(Color.rgb(162, 178, 194))
        setPadding(0, dpI(6f), 0, dpI(6f))
    }

    private fun makeChip(label: String, onClick: () -> Unit): TextView = TextView(context).apply {
        text = label
        textSize = 12.5f
        typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD)
        setPadding(dpI(13f), dpI(7f), dpI(13f), dpI(7f))
        setOnClickListener { onClick() }
    }

    private fun styleChipState(tv: TextView, selected: Boolean) {
        tv.setTextColor(if (selected) Color.rgb(16, 18, 22) else Color.rgb(218, 228, 238))
        tv.background = GradientDrawable().apply {
            cornerRadius = dp * 14f
            if (selected) {
                setColor(Color.rgb(255, 204, 114))
            } else {
                setColor(Color.argb(180, 26, 34, 44))
                setStroke(dpI(1f), Color.argb(90, 148, 172, 196))
            }
        }
    }

    private fun makeActionPill(label: String, accent: Boolean = false, onClick: () -> Unit): TextView = TextView(context).apply {
        text = label
        textSize = 13f
        gravity = Gravity.CENTER
        typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD)
        setTextColor(if (accent) Color.rgb(16, 18, 22) else Color.rgb(236, 240, 246))
        setPadding(dpI(12f), dpI(9f), dpI(12f), dpI(9f))
        background = GradientDrawable().apply {
            cornerRadius = dp * 12f
            if (accent) {
                setColor(Color.rgb(255, 196, 102))
            } else {
                setColor(Color.argb(210, 30, 38, 50))
                setStroke(dpI(1f), Color.argb(115, 255, 202, 122))
            }
        }
        setOnClickListener { onClick() }
    }

    private fun makeToggleRow(label: String, onClick: (TextView) -> Unit): TextView = TextView(context).apply {
        text = label
        textSize = 13f
        setPadding(dpI(12f), dpI(9f), dpI(12f), dpI(9f))
        val lp = LinearLayout.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT)
        lp.bottomMargin = dpI(6f)
        layoutParams = lp
        setOnClickListener { onClick(this) }
    }

    private fun setToggleState(tv: TextView, label: String, on: Boolean) {
        tv.tag = on
        tv.text = if (on) "$label   •   ON" else "$label   •   OFF"
        tv.setTextColor(if (on) Color.rgb(255, 226, 162) else Color.rgb(164, 178, 192))
        tv.background = GradientDrawable().apply {
            cornerRadius = dp * 10f
            setColor(if (on) Color.argb(195, 38, 32, 24) else Color.argb(160, 22, 28, 36))
            setStroke(dpI(1f), if (on) Color.argb(130, 255, 198, 108) else Color.argb(65, 120, 140, 160))
        }
    }
}
