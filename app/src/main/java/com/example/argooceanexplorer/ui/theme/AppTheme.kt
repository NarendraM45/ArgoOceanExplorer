package com.example.argooceanexplorer.ui.theme

import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

private val DarkColorScheme = darkColorScheme(
    primary = NeonCyan,          // Active elements/Accents
    onPrimary = OceanBlack,
    primaryContainer = OceanSurface,
    onPrimaryContainer = OceanTextPrimary,
    secondary = OceanTextSecondary,
    onSecondary = OceanBlack,
    tertiary = SignalGreen,      // Success/Status
    background = OceanBlack,     // Main Dark BG
    onBackground = OceanTextPrimary,
    surface = OceanSurface,      // Cards/Sidebar
    onSurface = OceanTextPrimary,
    surfaceVariant = GlassSurface, // For Neumorphic overlays
    onSurfaceVariant = OceanTextPrimary,
    error = SignalRed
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
