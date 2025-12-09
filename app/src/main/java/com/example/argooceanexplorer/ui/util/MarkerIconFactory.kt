package com.example.argooceanexplorer.ui.util

import android.content.Context
import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.graphics.drawable.Drawable
import androidx.core.graphics.drawable.toDrawable
import androidx.core.graphics.toColorInt

/**
 * Singleton factory to create and cache marker icons.
 * Prevents Out-Of-Memory errors by reusing the same 3 Drawable instances
 * for thousands of markers instead of creating new Bitmaps for each.
 */
object MarkerIconFactory {

    private var iconLow: Drawable? = null
    private var iconMid: Drawable? = null
    private var iconHigh: Drawable? = null

    // Colors
    private val COLOR_LOW = "#FF5252".toColorInt() // Red (< 5C)
    private val COLOR_MID = "#4CAF50".toColorInt() // Green (5-25C)
    private val COLOR_HIGH = "#FF9800".toColorInt() // Orange (> 25C)

    fun getIconForTemp(context: Context, temp: Double?): Drawable {
        if (iconLow == null) {
            // Lazy initialization of all icons
            iconLow = createDotDetails(context, COLOR_LOW)
            iconMid = createDotDetails(context, COLOR_MID)
            iconHigh = createDotDetails(context, COLOR_HIGH)
        }

        return when {
            temp != null && temp > 25.0 -> iconHigh!!
            temp != null && temp < 5.0 -> iconLow!!
            else -> iconMid!!
        }
    }

    private fun createDotDetails(context: Context, color: Int): Drawable {
        val size = 48 // px
        val bitmap = Bitmap.createBitmap(size, size, Bitmap.Config.ARGB_8888)
        val canvas = Canvas(bitmap)
        
        val paint = Paint().apply {
            this.color = color
            isAntiAlias = true
            style = Paint.Style.FILL
            setShadowLayer(10f, 0f, 0f, color)
        }

        // Draw colored circle
        canvas.drawCircle(size / 2f, size / 2f, (size / 2f) - 6, paint)

        // Draw white inner dot
        paint.shader = null
        paint.clearShadowLayer()
        paint.color = Color.WHITE
        paint.style = Paint.Style.FILL
        canvas.drawCircle(size / 2f, size / 2f, 8f, paint)

        return bitmap.toDrawable(context.resources)
    }
}
