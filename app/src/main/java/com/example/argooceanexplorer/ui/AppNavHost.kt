package com.example.argooceanexplorer.ui

import com.example.argooceanexplorer.data.repo.ArgoRepository
import androidx.compose.runtime.Composable
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.rememberNavController

object Routes {
    const val LANDING = "landing"
    const val MAPS = "maps"
    const val ANALYTICS = "analytics"
}


@Composable
fun AppNavHost(repository: ArgoRepository) {
    val navController = rememberNavController()

    NavHost(navController = navController, startDestination = Routes.LANDING) {
        composable(Routes.LANDING) {
            // ArgoLandingScreen must accept a NavController param (we'll patch that next)
            ArgoLandingScreen(navController)
        }
        composable(Routes.MAPS) {
            MapsScreen(navController)
        }
        composable(Routes.ANALYTICS) {
            TestAnalyticsScreen(navController, repository)
        }
    }
}
