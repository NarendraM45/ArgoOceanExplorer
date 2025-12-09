package com.example.argooceanexplorer.ui

import androidx.compose.foundation.layout.fillMaxSize
import com.example.argooceanexplorer.data.repo.ArgoRepository
import com.example.argooceanexplorer.data.repo.ChatRepository
import androidx.compose.runtime.Composable
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.rememberNavController

object Routes {
    const val LANDING = "landing"
    const val MAPS = "maps"
    const val ANALYTICS = "analytics"
    const val CHAT = "chat"
    const val DASHBOARD = "dashboard"
}

@Composable
fun AppNavHost(repository: ArgoRepository, chatRepository: ChatRepository) {
    val navController = rememberNavController()

    NavHost(navController = navController, startDestination = Routes.LANDING) {
        composable(Routes.LANDING) {
            ArgoLandingScreen(navController)
        }
        composable(Routes.MAPS) {
            MapsScreen(navController, repository)
        }
        composable(Routes.ANALYTICS) {
            TestAnalyticsScreen(navController, repository)
        }
        composable(Routes.CHAT) {
            ChatScreen(navController, chatRepository)
        }
        composable(Routes.DASHBOARD) {
            // Placeholder for future Dashboard integration
            androidx.compose.foundation.layout.Box(
                modifier = androidx.compose.ui.Modifier.fillMaxSize(),
                contentAlignment = androidx.compose.ui.Alignment.Center
            ) {
               androidx.compose.material3.Text("Dashboard Coming Soon", color = androidx.compose.ui.graphics.Color.White)
            }
        }
    }
}
