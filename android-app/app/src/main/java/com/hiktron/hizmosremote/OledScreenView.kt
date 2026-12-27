package com.hiktron.hizmosremote

import android.content.Context
import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.graphics.Rect
import android.graphics.RectF
import android.util.AttributeSet
import android.view.View

class OledScreenView @JvmOverloads constructor(
    context: Context,
    attrs: AttributeSet? = null,
    defStyleAttr: Int = 0
) : View(context, attrs, defStyleAttr) {

    data class OledTheme(val pixelOn: Int, val pixelOff: Int, val accentTint: Int)

    private val themes = listOf(
        OledTheme(Color.parseColor("#FF8200"), Color.parseColor("#130A00"), Color.parseColor("#FF8200")),
        OledTheme(Color.parseColor("#F4F7FB"), Color.parseColor("#06080B"), Color.parseColor("#E6ECF5")),
        OledTheme(Color.parseColor("#39FF14"), Color.parseColor("#041205"), Color.parseColor("#39FF14")),
        OledTheme(Color.parseColor("#38D9FF"), Color.parseColor("#041016"), Color.parseColor("#38D9FF"))
    )

    private var themeIndex = 0
    private val pageBuffer = ByteArray(1024)
    private val pixels = IntArray(128 * 64)
    private val bitmap: Bitmap = Bitmap.createBitmap(128, 64, Bitmap.Config.ARGB_8888)

    private val bitmapPaint = Paint().apply {
        isFilterBitmap = false
        isAntiAlias = false
        isDither = false
    }
    private val bgPaint = Paint(Paint.ANTI_ALIAS_FLAG)
    private val flashPaint = Paint().apply { color = Color.WHITE; alpha = 0 }
    private val standbyPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        style = Paint.Style.STROKE
        strokeCap = Paint.Cap.ROUND
        strokeJoin = Paint.Join.ROUND
    }

    private val dstRect = Rect()
    private val bgRectF = RectF()

    var hasLiveFrame: Boolean = false
        private set

    var isScanning: Boolean = false
        set(value) {
            field = value
            if (value) {
                scanPhase = 0f
                postInvalidateOnAnimation()
            } else {
                invalidate()
            }
        }

    var flip180: Boolean = false
        set(value) {
            field = value
            invalidate()
        }

    private var scanPhase = 0f
    private var flashAlpha = 0

    init {
        redrawBitmap()
    }

    fun currentTheme(): OledTheme = themes[themeIndex]

    fun cycleTheme(): OledTheme {
        themeIndex = (themeIndex + 1) % themes.size
        redrawBitmap()
        invalidate()
        return themes[themeIndex]
    }

    fun updatePage(page: Int, data: ByteArray, offset: Int) {
        if (page !in 0..7 || data.size < offset + 128) return
        System.arraycopy(data, offset, pageBuffer, page * 128, 128)
        hasLiveFrame = true
        redrawPage(page)
        postInvalidate()
    }

    fun clearScreen() {
        pageBuffer.fill(0)
        hasLiveFrame = false
        redrawBitmap()
        postInvalidate()
    }

    fun triggerShutterFlash() {
        flashAlpha = 180
        postInvalidateOnAnimation()
    }

    fun captureUpscaledBitmap(scale: Int = 4): Bitmap {
        val out = Bitmap.createBitmap(128 * scale, 64 * scale, Bitmap.Config.ARGB_8888)
        val c = Canvas(out)
        val p = Paint().apply { isFilterBitmap = false }
        if (flip180) {
            c.rotate(180f, (128 * scale) / 2f, (64 * scale) / 2f)
        }
        c.drawBitmap(bitmap, null, Rect(0, 0, 128 * scale, 64 * scale), p)
        return out
    }

    private fun redrawBitmap() {
        for (page in 0..7) {
            redrawPage(page)
        }
    }

    private fun redrawPage(page: Int) {
        val theme = themes[themeIndex]
        val onColor = theme.pixelOn
        val offColor = theme.pixelOff
        val pageOffset = page * 128
        val baseY = page * 8

        for (x in 0 until 128) {
            val b = pageBuffer[pageOffset + x].toInt() and 0xFF
            for (bit in 0 until 8) {
                val y = baseY + bit
                pixels[y * 128 + x] = if ((b and (1 shl bit)) != 0) onColor else offColor
            }
        }
        bitmap.setPixels(pixels, 0, 128, 0, 0, 128, 64)
    }

    override fun onMeasure(widthMeasureSpec: Int, heightMeasureSpec: Int) {
        val width = MeasureSpec.getSize(widthMeasureSpec)
        val desiredHeight = width / 2 // Exact 128:64 = 2:1 aspect ratio
        val finalHeight = when (MeasureSpec.getMode(heightMeasureSpec)) {
            MeasureSpec.EXACTLY -> MeasureSpec.getSize(heightMeasureSpec)
            MeasureSpec.AT_MOST -> minOf(desiredHeight, MeasureSpec.getSize(heightMeasureSpec))
            else -> desiredHeight
        }
        val finalWidth = minOf(width, finalHeight * 2)
        setMeasuredDimension(finalWidth, finalWidth / 2)
    }

    override fun onDraw(canvas: Canvas) {
        super.onDraw(canvas)
        val w = width.toFloat()
        val h = height.toFloat()
        val theme = themes[themeIndex]

        bgPaint.color = theme.pixelOff
        bgRectF.set(0f, 0f, w, h)
        canvas.drawRoundRect(bgRectF, 12f, 12f, bgPaint)

        if (hasLiveFrame) {
            dstRect.set(0, 0, width, height)
            canvas.save()
            if (flip180) {
                canvas.rotate(180f, w / 2f, h / 2f)
            }
            canvas.drawBitmap(bitmap, null, dstRect, bitmapPaint)
            canvas.restore()
        } else {
            drawStandbyIcon(canvas, w, h, theme.pixelOn)
        }

        if (flashAlpha > 0) {
            flashPaint.alpha = flashAlpha
            canvas.drawRoundRect(bgRectF, 12f, 12f, flashPaint)
            flashAlpha = (flashAlpha - 24).coerceAtLeast(0)
            if (flashAlpha > 0) postInvalidateOnAnimation()
        }
    }

    private fun drawStandbyIcon(canvas: Canvas, w: Float, h: Float, accent: Int) {
        val cx = w / 2f
        val cy = h / 2f
        val unit = h * 0.20f

        // Subtle animated radar ring only while actively scanning
        if (isScanning) {
            scanPhase = (scanPhase + 0.025f) % 1f
            standbyPaint.color = accent
            standbyPaint.strokeWidth = 3f
            standbyPaint.alpha = ((1f - scanPhase) * 140).toInt()
            val radius = unit * (0.8f + scanPhase * 1.9f)
            canvas.drawCircle(cx, cy, radius, standbyPaint)
            postInvalidateOnAnimation()
        }

        // Minimal Bluetooth glyph (icon-only, zero text)
        standbyPaint.color = accent
        standbyPaint.alpha = if (isScanning) 220 else 95
        standbyPaint.strokeWidth = (h * 0.032f).coerceAtLeast(3f)

        val dx = unit * 0.65f
        val dy = unit * 0.55f
        val path = android.graphics.Path().apply {
            moveTo(cx - dx, cy - dy)
            lineTo(cx + dx, cy + dy)
            lineTo(cx, cy + unit * 1.1f)
            lineTo(cx, cy - unit * 1.1f)
            lineTo(cx + dx, cy - dy)
            lineTo(cx - dx, cy + dy)
        }
        canvas.drawPath(path, standbyPaint)
    }
}
