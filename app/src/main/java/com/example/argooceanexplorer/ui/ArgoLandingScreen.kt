package com.example.argooceanexplorer.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Analytics
import androidx.compose.material.icons.filled.Chat
import androidx.compose.material.icons.filled.Dashboard
import androidx.compose.material.icons.filled.Map
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.navigation.NavController
import com.example.argooceanexplorer.ui.components.GlassCard
import com.example.argooceanexplorer.ui.components.GradientBackground
import com.example.argooceanexplorer.ui.theme.NeonCyan
import com.example.argooceanexplorer.ui.theme.OceanTextPrimary
import com.example.argooceanexplorer.ui.theme.OceanTextSecondary

/**
 * ArgoLandingScreen matching website Home component
 * Website: frontend/frontend/components/Home.tsx
 */
@Composable
fun ArgoLandingScreen(navController: NavController?) {
    GradientBackground {
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(24.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.Center
        ) {
            // Hero Section - matching website
            // Website: text-7xl font-extralight tracking-tight
            Text(
                text = "Argo Ocean\nExplorer",
                style = MaterialTheme.typography.displayLarge,
                color = OceanTextPrimary,
                textAlign = TextAlign.Center,
                fontWeight = FontWeight.ExtraLight,
                lineHeight = 64.sp,
                letterSpacing = (-0.5).sp
            )
            
            Spacer(modifier = Modifier.height(16.dp))
            
            // Subtitle
            // Website: text-lg text-white/70 tracking-wide
            Text(
                text = "Dive into Ocean Intelligence",
                style = MaterialTheme.typography.titleLarge,
                color = OceanTextSecondary,
                letterSpacing = 1.sp
            )
            
            // Divider line
            // Website: w-24 h-[1px] bg-white/20 my-8
            Spacer(modifier = Modifier.height(32.dp))
            Box(
                modifier = Modifier
                    .width(96.dp)
                    .height(1.dp)
                    .background(OceanTextPrimary.copy(alpha = 0.2f))
            )
            Spacer(modifier = Modifier.height(32.dp))
            
            // Navigation Cards - matching website card style
            // Website: w-[280px] min-h-[180px] p-6 rounded-2xl bg-white/[0.05] backdrop-blur-xl border border-white/10
            Row(
                horizontalArrangement = Arrangement.spacedBy(16.dp),
                modifier = Modifier
                    .widthIn(max = 1200.dp) // Increased max width to fit 4 cards
                    .horizontalScroll(rememberScrollState()) // Enable scrolling for smaller screens
            ) {
                MenuCard(
                    title = "Interactive Maps",
                    desc = "Explore real-time ARGO float positions and ocean maps.",
                    icon = Icons.Default.Map,
                    onClick = { navController?.navigate(Routes.MAPS) }
                )
                
                MenuCard(
                    title = "AI-Powered Chat",
                    desc = "Ask ocean-related questions with intelligent responses.",
                    icon = Icons.Default.Chat,
                    onClick = { navController?.navigate(Routes.CHAT) }
                )
                
                MenuCard(
                    title = "Data Analytics",
                    desc = "Visualize ocean temperature, salinity, and depth profiles.",
                    icon = Icons.Default.Analytics,
                    onClick = { navController?.navigate(Routes.ANALYTICS) }
                )

                MenuCard(
                    title = "Dashboard",
                    desc = "Comprehensive view of all metrics and system status.",
                    icon = Icons.Default.Dashboard,
                    onClick = { navController?.navigate(Routes.DASHBOARD) }
                )
            }
        }
    }
}

/**
 * MenuCard matching website navigation card style
 * Website: group relative w-[280px] min-h-[180px] p-6 rounded-2xl bg-white/[0.05] backdrop-blur-xl border border-white/10
 */
@Composable
private fun MenuCard(
    title: String,
    desc: String,
    icon: androidx.compose.ui.graphics.vector.ImageVector,
    onClick: () -> Unit
) {
    GlassCard(
        modifier = Modifier
            .width(280.dp)
            .clickable(onClick = onClick),
        elevation = false
    ) {
        Column(
            modifier = Modifier
                .padding(24.dp)
                .fillMaxWidth(),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            // Icon - website: text-white/90 group-hover:text-white
            Icon(
                imageVector = icon,
                contentDescription = null,
                tint = OceanTextPrimary.copy(alpha = 0.9f),
                modifier = Modifier.size(24.dp)
            )
            
            // Title - website: text-base font-medium text-white/90
            Text(
                text = title,
                style = MaterialTheme.typography.bodyLarge,
                color = OceanTextPrimary.copy(alpha = 0.9f),
                fontWeight = FontWeight.Medium,
                textAlign = TextAlign.Center
            )
            
            // Description - website: text-xs text-white/60 leading-relaxed
            Text(
                text = desc,
                style = MaterialTheme.typography.bodySmall,
                color = OceanTextSecondary,
                textAlign = TextAlign.Center,
                lineHeight = 18.sp
            )
        }
    }
}
