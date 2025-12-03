package com.example.argooceanexplorer.ui.theme

import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

private val DarkColorScheme = darkColorScheme(
    primary = Color(0xFF0EA5A3),
    onPrimary = Color.White,
    secondary = Color(0xFF64748B),
    background = Color(0xFF071020),
    surface = Color(0x0F0F1720),
    onSurface = Color(0xFFE6EEF2)
)

@Composable
fun AppTheme(content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = DarkColorScheme,
        typography = Typography(),
        shapes = Shapes(),
        content = content
    )
}
