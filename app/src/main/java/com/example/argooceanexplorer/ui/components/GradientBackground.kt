package com.example.argooceanexplorer.ui.components

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.blur
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import com.example.argooceanexplorer.ui.theme.BlobBlue
import com.example.argooceanexplorer.ui.theme.BlobCyan
import com.example.argooceanexplorer.ui.theme.BlobPink
import com.example.argooceanexplorer.ui.theme.OceanBlack

/**
 * GradientBackground matching website design
 * Includes:
 * - Pure black background
 * - Gradient blobs (cyan, pink, blue) with blur effects
 * - Grain texture overlay (simulated with opacity)
 * 
 * Based on website: frontend/frontend/components/Home.tsx and other pages
 */
@Composable
fun GradientBackground(
    modifier: Modifier = Modifier,
    content: @Composable () -> Unit
) {
    Box(
        modifier = modifier
            .fillMaxSize()
            .background(OceanBlack)
    ) {
        // Grain texture overlay (simulated - website uses external URL)
        // In Android, we simulate with a subtle overlay
        Box(
            modifier = Modifier
                .fillMaxSize()
                .background(Color.White.copy(alpha = 0.009f))
        )
        
        // Top center blob - Cyan (#00aaff/20, blur 180px)
        // Website: absolute top-0 left-1/2 -translate-x-1/2 w-[900px] h-[900px] bg-[#00aaff]/20 blur-[180px]
        Box(
            modifier = Modifier
                .align(Alignment.TopCenter)
                .size(900.dp)
                .offset(y = (-450).dp)
                .background(
                    Brush.radialGradient(
                        colors = listOf(BlobCyan, Color.Transparent),
                        radius = 900f
                    )
                )
                .blur(180.dp)
        )
        
        // Bottom right blob - Pink (#ff006e/20, blur 200px)
        // Website: absolute bottom-[-200px] right-[-150px] w-[600px] h-[600px] bg-[#ff006e]/20 blur-[200px]
        Box(
            modifier = Modifier
                .align(Alignment.BottomEnd)
                .size(600.dp)
                .offset(x = 150.dp, y = 200.dp)
                .background(
                    Brush.radialGradient(
                        colors = listOf(BlobPink, Color.Transparent),
                        radius = 600f
                    )
                )
                .blur(200.dp)
        )
        
        // Top left blob - Blue (#3a86ff/20, blur 200px)
        // Website: absolute top-[200px] left-[-200px] w-[500px] h-[500px] bg-[#3a86ff]/20 blur-[200px]
        Box(
            modifier = Modifier
                .align(Alignment.TopStart)
                .size(500.dp)
                .offset(x = (-200).dp, y = 200.dp)
                .background(
                    Brush.radialGradient(
                        colors = listOf(BlobBlue, Color.Transparent),
                        radius = 500f
                    )
                )
                .blur(200.dp)
        )
        
        // Content layer
        Box(modifier = Modifier.fillMaxSize()) {
            content()
        }
    }
}
