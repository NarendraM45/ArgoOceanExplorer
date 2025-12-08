package com.example.argooceanexplorer.ui

import android.preference.PreferenceManager
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.ArrowDropDown
import androidx.compose.material.icons.filled.MyLocation
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.lifecycle.viewmodel.compose.viewModel
import androidx.navigation.NavController
import com.example.argooceanexplorer.data.repo.ArgoRepository
import com.example.argooceanexplorer.ui.theme.OceanBlack
import com.example.argooceanexplorer.ui.theme.OceanDark
import com.example.argooceanexplorer.ui.theme.OceanTextPrimary
import com.example.argooceanexplorer.ui.theme.OceanTextSecondary
import com.example.argooceanexplorer.viewmodel.MapsViewModel
import com.example.argooceanexplorer.viewmodel.MapsViewModelFactory
import kotlinx.coroutines.launch
import org.osmdroid.config.Configuration
import org.osmdroid.tileprovider.tilesource.TileSourceFactory
import org.osmdroid.util.GeoPoint
import org.osmdroid.views.MapView
import org.osmdroid.views.overlay.Marker

@Composable
fun MapsScreen(navController: NavController?, repository: ArgoRepository) {
    val viewModel: MapsViewModel = viewModel(
        factory = MapsViewModelFactory(repository)
    )

    val markers by viewModel.markers.collectAsState()
    val isLoading by viewModel.isLoading.collectAsState()
    val selectedRegion by viewModel.selectedRegion.collectAsState()
    val selectedMonth by viewModel.selectedMonth.collectAsState()
    
    val regions = viewModel.regions
    val months = viewModel.months

    val errorMessage by viewModel.errorMessage.collectAsState()
    val snackbarHostState = remember { SnackbarHostState() }
    val coroutineScope = rememberCoroutineScope()

    // Initialize OSMDroid Configuration
    val context = LocalContext.current
    LaunchedEffect(Unit) {
        Configuration.getInstance().load(context, PreferenceManager.getDefaultSharedPreferences(context))
        // Optional: Set user agent value to avoid server bans
        Configuration.getInstance().userAgentValue = context.packageName
    }

    LaunchedEffect(errorMessage) {
        errorMessage?.let {
            snackbarHostState.showSnackbar(it)
            viewModel.clearError()
        }
    }

    // Reference to MapView to update overlays
    var mapView: MapView? by remember { mutableStateOf(null) }

    // Update markers when list changes
    LaunchedEffect(markers) {
        mapView?.let { map ->
            map.overlays.clear()
            markers.forEach { record ->
                if (record.latitude != null && record.longitude != null) {
                    val marker = Marker(map)
                    val point = GeoPoint(record.latitude, record.longitude)
                    marker.position = point
                    marker.title = "Float ${record.platformNumber ?: "Unknown"}" // Assuming platformNumber exists or just generic title
                    marker.snippet = "Lat: ${record.latitude}, Lon: ${record.longitude}"
                    marker.setAnchor(Marker.ANCHOR_CENTER, Marker.ANCHOR_BOTTOM)
                    map.overlays.add(marker)
                }
            }
            map.invalidate() // Redraw
        }
    }

    Scaffold(
        snackbarHost = { SnackbarHost(snackbarHostState) }
    ) { padding ->
        Surface(modifier = Modifier.fillMaxSize().padding(padding)) {
            Box(modifier = Modifier.fillMaxSize()) {
                
                // OSMDroid MapView wrapped in AndroidView
                AndroidView(
                    modifier = Modifier.fillMaxSize(),
                    factory = { ctx ->
                        MapView(ctx).apply {
                            setTileSource(TileSourceFactory.MAPNIK)
                            setMultiTouchControls(true) 
                            controller.setZoom(5.0)
                            controller.setCenter(GeoPoint(10.0, 65.0)) // Initial center
                            mapView = this
                        }
                    },
                    update = { map ->
                         // Updates are handled via LaunchedEffect above to avoid constant re-adding overlays
                    }
                )
                
                // Filter Row (Top)
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .align(Alignment.TopCenter)
                        .padding(16.dp),
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                   FilterDropdown(
                        label = "Region",
                        options = regions,
                        selectedOption = selectedRegion,
                        onOptionSelected = { viewModel.onRegionSelected(it) },
                        modifier = Modifier.weight(1f)
                    )

                    FilterDropdown(
                        label = "Month",
                        options = months,
                        selectedOption = selectedMonth,
                        onOptionSelected = { viewModel.onMonthSelected(it) },
                        modifier = Modifier.weight(1f)
                    ) 
                }

                // Loading Indicator
                AnimatedVisibility(
                    visible = isLoading,
                    modifier = Modifier.align(Alignment.Center)
                ) {
                    CircularProgressIndicator(color = OceanTextPrimary)
                }

                // Recenter Button
                FloatingActionButton(
                    onClick = {
                        val firstRecord = markers.firstOrNull { it.latitude != null && it.longitude != null }
                        val target = if (firstRecord != null) {
                            GeoPoint(firstRecord.latitude!!, firstRecord.longitude!!)
                        } else {
                            GeoPoint(10.0, 65.0)
                        }
                        mapView?.controller?.animateTo(target)
                        mapView?.controller?.setZoom(6.0)
                    },
                    modifier = Modifier
                        .align(Alignment.BottomEnd)
                        .padding(16.dp),
                    containerColor = MaterialTheme.colorScheme.primary,
                    contentColor = MaterialTheme.colorScheme.onPrimary
                ) {
                    Icon(imageVector = Icons.Default.MyLocation, contentDescription = "Center")
                }
                
                // Debug UI: Marker Count
                Box(
                    modifier = Modifier
                        .align(Alignment.BottomStart)
                        .padding(16.dp)
                        .background(OceanBlack.copy(alpha = 0.7f), RoundedCornerShape(4.dp))
                        .padding(8.dp)
                ) {
                    Text(
                        text = "Markers: ${markers.size}",
                        color = OceanTextPrimary,
                        style = MaterialTheme.typography.bodySmall
                    )
                }
            }
        }
    }
}

@Composable
fun FilterDropdown(
    label: String,
    options: List<String>,
    selectedOption: String,
    onOptionSelected: (String) -> Unit,
    modifier: Modifier = Modifier
) {
    var expanded by remember { mutableStateOf(false) }

    Box(modifier = modifier) {
        Surface(
            shape = RoundedCornerShape(8.dp),
            color = OceanBlack.copy(alpha = 0.9f),
            modifier = Modifier
                .fillMaxWidth()
                .height(48.dp)
                .clickable { expanded = true },
            shadowElevation = 4.dp
        ) {
            Row(
                modifier = Modifier
                    .fillMaxSize()
                    .padding(horizontal = 12.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                Column {
                    Text(text = label, style = MaterialTheme.typography.labelSmall, color = OceanTextSecondary)
                    Text(
                        text = selectedOption,
                        style = MaterialTheme.typography.bodyMedium,
                        color = OceanTextPrimary,
                        maxLines = 1
                    )
                }
                Icon(
                    imageVector = Icons.Default.ArrowDropDown,
                    contentDescription = null,
                    tint = OceanTextSecondary
                )
            }
        }

        DropdownMenu(
            expanded = expanded,
            onDismissRequest = { expanded = false },
            modifier = Modifier.background(OceanDark)
        ) {
            options.forEach { option ->
                DropdownMenuItem(
                    text = { Text(text = option, color = OceanTextPrimary) },
                    onClick = {
                        onOptionSelected(option)
                        expanded = false
                    }
                )
            }
        }
    }
}
