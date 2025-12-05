package com.example.argooceanexplorer.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.navigation.NavController

import com.example.argooceanexplorer.ui.components.GradientBackground

@Composable
fun ArgoLandingScreen(navController: NavController?) {
    GradientBackground {
        // CHANGE THIS to Box
        Box(modifier = Modifier.fillMaxSize()) {
            Column(
                // The main content goes inside a Column/Box within the root Box
                modifier = Modifier.fillMaxSize(),
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.Top
            ) {
                Spacer(modifier = Modifier.height(70.dp))

                Text(text = "🌊", fontSize = 46.sp)

                Text(
                    text = "Argo Ocean Explorer",
                    color = Color.White,
                    fontSize = 30.sp,
                    fontWeight = FontWeight.Bold,
                    modifier = Modifier.padding(top = 16.dp)
                )

                Text(
                    text = "Dive into Ocean Intelligence",
                    color = Color(0xFFB0BEC5),
                    fontSize = 16.sp,
                    modifier = Modifier.padding(top = 6.dp, bottom = 40.dp)
                )

                FeatureCard(title = "Interactive Maps", desc = "Explore mock data from the server.") {
                    navController?.navigate(Routes.MAPS)
                }
                Spacer(modifier = Modifier.height(16.dp))
                FeatureCard(title = "Data Analytics", desc = "Real data stream from Argo floats.") {
                    navController?.navigate(Routes.ANALYTICS)
                }
            }

            // This Text is a direct child of the Box, so 'align' works here.
            Text(
                text = "Demo build · Phase 2",
                color = Color.Gray,
                fontSize = 12.sp,
                modifier = Modifier
                    .align(Alignment.BottomStart) // 'align' is now valid
                    .padding(16.dp)
            )
        }
    }
}

@Composable
fun FeatureCard(title: String, desc: String, onClick: () -> Unit) {
    Surface(
        shape = RoundedCornerShape(20.dp),
        color = Color(0x22FFFFFF),
        tonalElevation = 2.dp,
        modifier = Modifier
            .fillMaxWidth()
            .padding(horizontal = 12.dp)
            .clickable { onClick() }
    ) {
        Column(modifier = Modifier.padding(20.dp)) {
            Text(text = title, fontSize = 18.sp, fontWeight = FontWeight.SemiBold, color = Color.White)
            Spacer(modifier = Modifier.height(8.dp))
            Text(text = desc, fontSize = 14.sp, color = Color(0xFFB0BEC5))
        }
    }
}
