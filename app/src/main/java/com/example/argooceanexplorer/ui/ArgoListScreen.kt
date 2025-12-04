package com.example.argooceanexplorer.ui

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.paging.LoadState
import androidx.paging.PagingData
import androidx.paging.compose.collectAsLazyPagingItems
import androidx.paging.compose.LazyPagingItems
import com.example.argooceanexplorer.data.model.ArgoRecord
import kotlinx.coroutines.flow.Flow

@Composable
fun ArgoListScreen(streamFlow: Flow<PagingData<ArgoRecord>>) {
    val pagingItems: LazyPagingItems<ArgoRecord> = streamFlow.collectAsLazyPagingItems()

    // Show loader / error based on refresh state
    when (val refresh = pagingItems.loadState.refresh) {
        is LoadState.Loading -> {
            Box(modifier = Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                CircularProgressIndicator()
            }
            return
        }
        is LoadState.Error -> {
            val msg = refresh.error.localizedMessage ?: "Unknown error"
            Box(modifier = Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                Column(horizontalAlignment = Alignment.CenterHorizontally) {
                    Text(text = "Error loading data", style = MaterialTheme.typography.titleMedium)
                    Spacer(modifier = Modifier.height(8.dp))
                    Text(text = msg, style = MaterialTheme.typography.bodyMedium)
                }
            }
            return
        }
        is LoadState.NotLoading -> {
            // proceed
        }
    }

    LazyColumn(
        modifier = Modifier
            .fillMaxSize()
            .padding(8.dp)
    ) {
        // Use indexed access to avoid the extension function that the compiler can't find.
        val count = pagingItems.itemCount
        if (count == 0 && pagingItems.loadState.append is LoadState.NotLoading) {
            // Show empty state
            item {
                Box(modifier = Modifier.fillMaxWidth().padding(24.dp), contentAlignment = Alignment.Center) {
                    Text("No ARGO records found", style = MaterialTheme.typography.bodyLarge)
                }
            }
        } else {
            items(count) { index ->
                val rec = pagingItems[index] // may be null for unloaded index; handle null
                if (rec != null) {
                    ArgoRow(rec)
                } else {
                    // show placeholder skeleton while this item loads
                    Box(modifier = Modifier
                        .fillMaxWidth()
                        .padding(vertical = 6.dp)
                        .height(72.dp),
                        contentAlignment = Alignment.CenterStart) {
                        Text("Loading…", style = MaterialTheme.typography.bodyMedium)
                    }
                }
            }
        }

        // Footer loader / error for append loads
        item {
            when (val appendState = pagingItems.loadState.append) {
                is LoadState.Loading -> {
                    Box(
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(12.dp), contentAlignment = Alignment.Center
                    ) {
                        CircularProgressIndicator(modifier = Modifier.size(20.dp))
                    }
                }
                is LoadState.Error -> {
                    val msg = appendState.error.localizedMessage ?: "Error loading more"
                    Text(text = msg, modifier = Modifier.padding(12.dp))
                }
                else -> { /* nothing */ }
            }
        }
    }
}

@Composable
fun ArgoRow(rec: ArgoRecord) {
    Card(
        modifier = Modifier
            .fillMaxWidth()
            .padding(vertical = 6.dp),
        elevation = CardDefaults.cardElevation(defaultElevation = 4.dp)
    ) {
        Column(modifier = Modifier.padding(12.dp)) {
            Text(text = "Time(us): ${rec.timeUs ?: "—"}")
            Spacer(modifier = Modifier.height(4.dp))
            Text(text = "Lat: ${rec.latitude ?: "—"}  Lon: ${rec.longitude ?: "—"}")
            Spacer(modifier = Modifier.height(4.dp))
            Text(text = "Temp: ${rec.temp ?: "—"}  Salinity: ${rec.psal ?: "—"}  Pres: ${rec.pres ?: "—"}")
        }
    }
}
