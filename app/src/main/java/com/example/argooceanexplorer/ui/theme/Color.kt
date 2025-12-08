package com.example.argooceanexplorer.ui.theme

import androidx.compose.ui.graphics.Color

// Website Color Palette (matching frontend/frontend/app/globals.css and components)
val OceanBlack = Color(0xFF000000)       // Pure black background like website
val OceanSurface = Color(0xFF0B0B0C)     // --card, --sidebar (slightly lighter black)
val OceanDark = Color(0xFF000000)
val OceanTextPrimary = Color(0xFFFFFFFF) // Pure white text
val OceanTextSecondary = Color(0xFFB3B3B3) // White/60 opacity

// Glassmorphism & Accents (matching website)
val GlassSurface = Color(0x800B0B0C)     // bg-[#0B0B0C]/70 with backdrop blur
val GlassBorder = Color(0x1AFFFFFF)       // border-white/10
val NeonCyan = Color(0xFF00AAFF)         // #00aaff from website
val SignalRed = Color(0xFFFF5252)
val SignalGreen = Color(0xFF69F0AE)

// Gradient Blob Colors (from website Home.tsx and other pages)
val BlobCyan = Color(0x3300AAFF)         // bg-[#00aaff]/20
val BlobPink = Color(0x33FF006E)         // bg-[#ff006e]/20
val BlobBlue = Color(0x333A86FF)         // bg-[#3a86ff]/20

// Additional website colors// 95% Opaque Dark Grey - Blocks the map but keeps the dark theme
val GlassCardBg = Color(0xF20B0B0C)     // bg-white/[0.05]     // bg-white/[0.05]
// Slightly stronger white border to define edges against the dark card background
val GlassCardBorder = Color(0x40FFFFFF)  // border-white/10
val GlassCardHover = Color(0x14FFFFFF)   // hover:bg-white/[0.08]

val Purple80 = Color(0xFFD0BCFF)
val PurpleGrey80 = Color(0xFFCCC2DC)
val Pink80 = Color(0xFFEFB8C8)

val Purple40 = Color(0xFF6650a4)
val PurpleGrey40 = Color(0xFF625b71)
val Pink40 = Color(0xFF7D5260)
