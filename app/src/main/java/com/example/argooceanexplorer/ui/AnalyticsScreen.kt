package com.example.argooceanexplorer.ui

import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.layout.*
import androidx.compose.material3.Text
import androidx.compose.material3.Surface
import androidx.compose.material3.MaterialTheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import android.util.Log
import androidx.compose.foundation.clickable

// Simple list of sample records to validate UI & click flow
@Composable
fun AnalyticsScreen() {
    val sample = (1..12).map { "Sample record #$it" }

    Surface(modifier = Modifier.fillMaxSize()) {
        LazyColumn(modifier = Modifier.padding(12.dp)) {
            items(sample) { s ->
                Column(modifier = Modifier
                    .fillMaxWidth()
                    .padding(vertical = 8.dp)) {
                    Text(text = s, style = MaterialTheme.typography.titleMedium)
                    Spacer(modifier = Modifier.height(4.dp))
                    Text(text = "Tap will log to Logcat", style = MaterialTheme.typography.bodySmall,
                        modifier = Modifier
                            .padding(top = 6.dp)
                            .clickable {
                                Log.d("AnalyticsScreen", "Tapped: $s")
                            })
                }
            }
        }
    }
}
