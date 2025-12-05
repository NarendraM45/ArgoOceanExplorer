// app/src/main/java/com/example/argooceanexplorer/ui/TestAnalyticsScreen.kt
package com.example.argooceanexplorer.ui

import androidx.compose.foundation.layout.*
import androidx.compose.material3.Button
import androidx.compose.material3.Text
import androidx.compose.material3.Surface
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.paging.PagingData
import kotlinx.coroutines.flow.Flow
import androidx.navigation.NavController

import kotlinx.coroutines.flow.flowOf
import kotlinx.coroutines.launch
import com.example.argooceanexplorer.data.model.ArgoRecord

import com.example.argooceanexplorer.data.repo.ArgoRepository
import com.example.argooceanexplorer.ui.components.GradientBackground

@Composable
fun TestAnalyticsScreen(navController: NavController?, repository: ArgoRepository) {
    // Automatically start fetching data when entering the screen
    val streamFlow = remember { repository.streamArgoPaged() }

    GradientBackground {
        Column(Modifier.fillMaxSize().padding(12.dp)) {
            Text(
                text = "Argo Float Data",
                style = androidx.compose.material3.MaterialTheme.typography.headlineSmall,
                color = androidx.compose.ui.graphics.Color.White,
                modifier = Modifier.padding(bottom = 8.dp)
            )
            
            ArgoListScreen(streamFlow)
        }
    }
}
