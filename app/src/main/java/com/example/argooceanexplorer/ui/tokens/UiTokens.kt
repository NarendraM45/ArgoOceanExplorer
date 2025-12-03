package com.example.argooceanexplorer.ui.tokens

import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.geometry.Offset

object UiTokens {
    // Spacing (Tailwind-like)
    val p1: Dp = 4.dp
    val p2: Dp = 8.dp
    val p3: Dp = 12.dp
    val p4: Dp = 16.dp
    val p6: Dp = 24.dp
    val screenPadding: Dp = p4

    // Radii
    val roundedLG = 12.dp
    val roundedXL = 20.dp
    val rounded2XL = 24.dp

    // Colors (dark theme)
    val gradientCenter = Color(0xFF0B2030)
    val gradientEdge = Color(0xFF0A0B0D)
    // center offset and radius tuned for large screens (feel free to adjust)
    val gradientCenterOffset = Offset(0.35f, 0.12f)
    val gradientRadius = 680f

    val cardBackground = Color(0x1AFFFFFF) // semi-transparent frosted
    val inputBackground = Color(0x0FFFFFFF)

    val onSurfaceHigh = Color(0xFFE7EEF3)
    val onSurfaceMuted = Color(0x99C7D2DA)
}
