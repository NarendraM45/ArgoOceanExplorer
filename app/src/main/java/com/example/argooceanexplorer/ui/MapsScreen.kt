package com.example.argooceanexplorer.ui

import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.MyLocation
import androidx.compose.material3.FloatingActionButton
import androidx.compose.material3.Icon
import com.google.android.gms.maps.CameraUpdateFactory

import androidx.compose.material3.Surface
import androidx.compose.runtime.Composable
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.navigation.NavController
import com.google.android.gms.maps.model.CameraPosition
import com.google.android.gms.maps.model.LatLng
import com.google.maps.android.compose.*

import kotlinx.coroutines.launch

@Composable
fun MapsScreen(navController: NavController?, markers: List<LatLng> = defaultSamplePoints) {
    Surface(modifier = Modifier.fillMaxSize()) {
        Box(modifier = Modifier.fillMaxSize()) {
            val initial = markers.firstOrNull() ?: LatLng(12.97, 77.59)
            val cameraPositionState = rememberCameraPositionState {
                position = CameraPosition.fromLatLngZoom(initial, 5f)
            }

            GoogleMap(
                modifier = Modifier.fillMaxSize(),
                cameraPositionState = cameraPositionState,
                uiSettings = MapUiSettings(zoomControlsEnabled = false, myLocationButtonEnabled = false),
                properties = MapProperties(isMyLocationEnabled = false)
            ) {
                markers.forEachIndexed { idx, ll ->
                    Marker(
                        state = MarkerState(position = ll),
                        title = "Point #${idx + 1}",
                        snippet = "Lat ${ll.latitude}, Lon ${ll.longitude}"
                    )
                }
            }

            val coroutineScope = rememberCoroutineScope()
            FloatingActionButton(
                onClick = {
                    val p = markers.firstOrNull() ?: return@FloatingActionButton
                    coroutineScope.launch {
                        val camUpdate = CameraUpdateFactory.newLatLngZoom(p, 7f)
                        // if your cameraPositionState.animate expects CameraUpdate:
                        cameraPositionState.animate(camUpdate)
                    }

                },
                modifier = Modifier
                    .padding(16.dp)
            ) {
                Icon(imageVector = Icons.Default.MyLocation, contentDescription = "Center")
            }
        }
    }
}

private val defaultSamplePoints = listOf(
    LatLng(12.971599, 77.594566),
    LatLng(13.082680, 80.270718),
    LatLng(19.076090, 72.877426)
)
