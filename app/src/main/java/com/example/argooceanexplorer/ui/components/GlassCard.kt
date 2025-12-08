package com.example.argooceanexplorer.ui.components

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxScope
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.shadow
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.unit.dp
import com.example.argooceanexplorer.ui.theme.GlassCardBg
import com.example.argooceanexplorer.ui.theme.GlassCardBorder
import com.example.argooceanexplorer.ui.theme.GlassCardHover

/**
 * GlassCard matching website glassmorphism style
 * Website: bg-white/[0.05] backdrop-blur-xl border border-white/10 rounded-2xl
 * With hover: hover:bg-white/[0.08] hover:shadow-[0_0_40px_rgba(255,255,255,0.08)]
 */
@Composable
fun GlassCard(
    modifier: Modifier = Modifier,
    elevation: Boolean = false,
    content: @Composable BoxScope.() -> Unit
) {
    Box(
        modifier = modifier
            .clip(RoundedCornerShape(16.dp)) // rounded-2xl = 16dp
            .background(GlassCardBg) // bg-white/[0.05]
            .then(
                if (elevation) {
                    Modifier.shadow(
                        elevation = 8.dp,
                        shape = RoundedCornerShape(16.dp),
                        spotColor = androidx.compose.ui.graphics.Color.White.copy(alpha = 0.08f)
                    )
                } else {
                    Modifier
                }
            )
            .border(
                BorderStroke(1.dp, GlassCardBorder), // border-white/10
                RoundedCornerShape(16.dp)
            ),
        content = content
    )
}
