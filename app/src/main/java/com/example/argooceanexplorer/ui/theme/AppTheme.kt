package com.example.argooceanexplorer.ui.theme

import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

private val DarkColorScheme = darkColorScheme(
    primary = OceanTextPrimary,
    onPrimary = OceanBlack,
    secondary = OceanTextSecondary,
    background = OceanDark,
    surface = OceanBlack,
    onSurface = OceanTextPrimary,
    onBackground = OceanTextPrimary
)

@Composable
fun AppTheme(content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = DarkColorScheme,
        typography = Typography,
        shapes = Shapes(),
        content = content
    )
}
