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

@Composable
fun TestAnalyticsScreen(navController: NavController?) {
    val scope = rememberCoroutineScope()
    var streamFlow by remember { mutableStateOf<Flow<PagingData<ArgoRecord>>>(flowOf(PagingData.empty<ArgoRecord>())) }

    Surface(modifier = Modifier.fillMaxSize()) {
        Column(Modifier.fillMaxSize().padding(12.dp)) {
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(onClick = {
                    scope.launch {
                        // create 50 dummy records with types matching typical model (Long, Double, Int)
                        val sample = (1..50).map { i ->
                            ArgoRecord(
                                timeUs = i.toLong(),                      // Long?
                                latitude = 12.0 + i / 100.0,             // Double?
                                longitude = 77.0 + i / 100.0,            // Double?
                                temp = 5.0 + (i % 10),                   // Double?
                                psal = 35.0 + (i % 5),                   // Double?
                                pres = 1000.0 + i,                       // Double?
                                cycleNumber = 1,                         // Int
                                platformNumber = 1,                      // Int
                                timeQc = 0                               // Int
                            )
                        }
                        streamFlow = flowOf(PagingData.from(sample))
                    }
                }) { Text("Load sample 50 rows") }

                Button(onClick = { streamFlow = flowOf(PagingData.empty()) }) { Text("Clear") }
            }

            Spacer(Modifier.height(12.dp))

            ArgoListScreen(streamFlow)
        }
    }
}
