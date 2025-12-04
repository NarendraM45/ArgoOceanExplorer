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

@Composable
fun ArgoLandingScreen(navController: NavController?) {
    val gradient = Brush.linearGradient(
        colors = listOf(
            Color(0xFF071726),
            Color(0xFF020B16),
            Color(0xFF0A1220),
            Color(0xFF1B0A13)
        )
    )

    Box(
        modifier = Modifier
            .fillMaxSize()
            .background(gradient)
            .padding(horizontal = 16.dp)
    ) {
        Column(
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
            FeatureCard(title = "Data Analytics", desc = "Paging list & charts will appear in Phase 2.") {
                navController?.navigate(Routes.ANALYTICS)
            }
        }

        Text(
            text = "Demo build · Phase 2",
            color = Color.Gray,
            fontSize = 12.sp,
            modifier = Modifier
                .align(Alignment.BottomStart)
                .padding(16.dp)
        )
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
