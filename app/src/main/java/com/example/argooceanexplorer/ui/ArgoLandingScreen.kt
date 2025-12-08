package com.example.argooceanexplorer.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Analytics
import androidx.compose.material.icons.filled.Chat
import androidx.compose.material.icons.filled.Map
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.navigation.NavController
import com.example.argooceanexplorer.ui.components.GlassCard
import com.example.argooceanexplorer.ui.theme.NeonCyan
import com.example.argooceanexplorer.ui.theme.OceanBlack
import com.example.argooceanexplorer.ui.theme.OceanTextPrimary
import com.example.argooceanexplorer.ui.theme.OceanTextSecondary

@Composable
fun ArgoLandingScreen(navController: NavController?) {
    Box(
        modifier = Modifier
            .fillMaxSize()
            .background(OceanBlack)
    ) {
        // Ambient Background Lighting
        Box(
            modifier = Modifier
                .size(400.dp)
                .offset(x = (-100).dp, y = (-100).dp)
                .background(
                    Brush.radialGradient(
                        colors = listOf(Color(0xFF3A86FF).copy(alpha = 0.15f), Color.Transparent)
                    )
                )
        )
        Box(
            modifier = Modifier
                .align(Alignment.BottomEnd)
                .size(500.dp)
                .offset(x = 100.dp, y = 100.dp)
                .background(
                    Brush.radialGradient(
                        colors = listOf(Color(0xFFFF006E).copy(alpha = 0.1f), Color.Transparent)
                    )
                )
        )

        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(24.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.Center
        ) {
            // Hero Section
            Text(
                text = "Argo Ocean\nExplorer",
                style = MaterialTheme.typography.displayMedium,
                color = OceanTextPrimary,
                textAlign = TextAlign.Center,
                fontWeight = FontWeight.Light,
                lineHeight = 52.sp
            )
            
            Spacer(modifier = Modifier.height(16.dp))
            
            Text(
                text = "Dive into Ocean Intelligence",
                style = MaterialTheme.typography.bodyLarge,
                color = OceanTextSecondary,
                letterSpacing = 1.sp
            )
            
            Spacer(modifier = Modifier.height(64.dp))
            
            // Navigation Cards
            Column(
                verticalArrangement = Arrangement.spacedBy(16.dp),
                modifier = Modifier.widthIn(max = 400.dp)
            ) {
                MenuCard(
                    title = "Interactive Maps",
                    desc = "Explore real-time ARGO positions.",
                    icon = Icons.Default.Map,
                    onClick = { navController?.navigate(Routes.MAPS) }
                )
                
                MenuCard(
                    title = "AI-Powered Chat",
                    desc = "Ask ocean questions with AI.",
                    icon = Icons.Default.Chat,
                    onClick = { navController?.navigate(Routes.CHAT) }
                )
                
                MenuCard(
                    title = "Data Analytics",
                    desc = "Visualize depth profiles.",
                    icon = Icons.Default.Analytics,
                    onClick = { navController?.navigate(Routes.ANALYTICS) }
                )
            }
        }
    }
}

@Composable
private fun MenuCard(
    title: String,
    desc: String,
    icon: androidx.compose.ui.graphics.vector.ImageVector,
    onClick: () -> Unit
) {
    GlassCard(
        modifier = Modifier
            .fillMaxWidth()
            .clickable(onClick = onClick)
    ) {
        Row(
            modifier = Modifier
                .padding(20.dp)
                .fillMaxWidth(),
            verticalAlignment = Alignment.CenterVertically
        ) {
            Icon(
                imageVector = icon,
                contentDescription = null,
                tint = NeonCyan,
                modifier = Modifier.size(28.dp)
            )
            Spacer(modifier = Modifier.width(16.dp))
            Column {
                Text(
                    text = title,
                    style = MaterialTheme.typography.titleMedium,
                    color = OceanTextPrimary,
                    fontWeight = FontWeight.SemiBold
                )
                Text(
                    text = desc,
                    style = MaterialTheme.typography.bodySmall,
                    color = OceanTextSecondary
                )
            }
        }
    }
}
