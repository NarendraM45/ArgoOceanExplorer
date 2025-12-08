package com.example.argooceanexplorer.ui

import android.preference.PreferenceManager
import androidx.compose.animation.*
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Chat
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
import com.example.argooceanexplorer.data.model.ArgoRecord
import com.example.argooceanexplorer.data.repo.ArgoRepository
import com.example.argooceanexplorer.ui.components.FloatingFilterPanel
import com.example.argooceanexplorer.ui.components.LocationScanPanel
import com.example.argooceanexplorer.ui.theme.NeonCyan
import com.example.argooceanexplorer.ui.theme.OceanBlack
import com.example.argooceanexplorer.ui.theme.OceanTextPrimary
import com.example.argooceanexplorer.viewmodel.MapsViewModel
import com.example.argooceanexplorer.viewmodel.MapsViewModelFactory
import org.osmdroid.config.Configuration
import org.osmdroid.events.MapEventsReceiver
import org.osmdroid.tileprovider.tilesource.TileSourceFactory
import org.osmdroid.util.GeoPoint
import org.osmdroid.views.MapView
import org.osmdroid.views.overlay.MapEventsOverlay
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
    val errorMessage by viewModel.errorMessage.collectAsState()
    
    // Local UI State
    var selectedRecord by remember { mutableStateOf<ArgoRecord?>(null) }
    var mapView: MapView? by remember { mutableStateOf(null) }
    val snackbarHostState = remember { SnackbarHostState() }

    // Initialize OSMDroid
    val context = LocalContext.current
    LaunchedEffect(Unit) {
        Configuration.getInstance().load(context, PreferenceManager.getDefaultSharedPreferences(context))
        Configuration.getInstance().userAgentValue = context.packageName
    }

    LaunchedEffect(errorMessage) {
        errorMessage?.let {
            snackbarHostState.showSnackbar(it)
            viewModel.clearError()
        }
    }

    // Update markers on map
    LaunchedEffect(markers) {
        mapView?.let { map ->
            map.overlays.clear()
            
            // Add click listener to clear selection when map is clicked
            val eventsOverlay = MapEventsOverlay(object : MapEventsReceiver {
                override fun singleTapConfirmedHelper(p: GeoPoint?): Boolean {
                    selectedRecord = null
                    return true
                }
                override fun longPressHelper(p: GeoPoint?): Boolean = false
            })
            map.overlays.add(eventsOverlay)

            markers.forEach { record ->
                if (record.latitude != null && record.longitude != null) {
                    val marker = Marker(map)
                    marker.position = GeoPoint(record.latitude, record.longitude)
                    // Custom Icon could be set here
                    marker.setAnchor(Marker.ANCHOR_CENTER, Marker.ANCHOR_BOTTOM)
                    marker.title = "Float ${record.platformNumber}"
                    
                    marker.setOnMarkerClickListener { _, _ ->
                        selectedRecord = record
                        true // Consume event
                    }
                    map.overlays.add(marker)
                }
            }
            map.invalidate()
        }
    }

    Scaffold(
        snackbarHost = { SnackbarHost(snackbarHostState) },
        floatingActionButton = {
            FloatingActionButton(
                onClick = { navController?.navigate(Routes.CHAT) },
                containerColor = MaterialTheme.colorScheme.primary,
                contentColor = MaterialTheme.colorScheme.onPrimary,
                shape = CircleShape
            ) {
                Icon(Icons.Default.Chat, contentDescription = "Chat")
            }
        }
    ) { padding ->
        Box(
            modifier = Modifier
                .fillMaxSize()
                .padding(padding)
                .background(OceanBlack)
        ) {
            // 1. Full Screen Map
            AndroidView(
                modifier = Modifier.fillMaxSize(),
                factory = { ctx ->
                    MapView(ctx).apply {
                        setTileSource(TileSourceFactory.MAPNIK)
                        setMultiTouchControls(true)
                        controller.setZoom(5.0)
                        controller.setCenter(GeoPoint(10.0, 65.0))
                        mapView = this
                        
                        // Dark Mode Tiles (Simple inversion or tint could be applied here if custom tiles aren't available)
                        // For now we use standard tiles.
                    }
                }
            )

            // 2. Floating Filter Panel (Top)
            FloatingFilterPanel(
                selectedRegion = selectedRegion,
                regionOptions = viewModel.regions,
                onRegionSelect = { viewModel.onRegionSelected(it) },
                selectedMonth = selectedMonth,
                monthOptions = viewModel.months,
                onMonthSelect = { viewModel.onMonthSelected(it) },
                modifier = Modifier
                    .align(Alignment.TopCenter)
                    .padding(top = 16.dp)
            )

            // 3. Location Scan Panel (Bottom - Animated)
            AnimatedVisibility(
                visible = selectedRecord != null,
                enter = slideInVertically(initialOffsetY = { it }) + fadeIn(),
                exit = slideOutVertically(targetOffsetY = { it }) + fadeOut(),
                modifier = Modifier
                    .align(Alignment.BottomCenter)
                    .padding(bottom = 16.dp, start = 16.dp, end = 16.dp)
                    // Lift up slightly to avoid FAB overlap if needed, or put FAB above
            ) {
                LocationScanPanel(
                    record = selectedRecord,
                    onClose = { selectedRecord = null },
                    onAnalyze = { 
                        // TODO: Navigate to Analytics with float ID
                        navController?.navigate(Routes.ANALYTICS)
                    }
                )
            }

            // 4. Loading Indicator
            if (isLoading) {
                CircularProgressIndicator(
                    color = NeonCyan,
                    modifier = Modifier.align(Alignment.Center)
                )
            }
        }
    }
}
