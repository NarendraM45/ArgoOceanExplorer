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
import com.example.argooceanexplorer.ui.components.EnhancedFilterPanel
import com.example.argooceanexplorer.ui.components.GradientBackground
import com.example.argooceanexplorer.ui.components.LocationScanPanel
import com.example.argooceanexplorer.ui.components.SummaryCards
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
    
    // Filter state
    var selectedStatus by remember { mutableStateOf("All Status") }
    var selectedType by remember { mutableStateOf("All Types") }
    var tempMin by remember { mutableStateOf("-5") }
    var tempMax by remember { mutableStateOf("30") }
    var salinityMin by remember { mutableStateOf("30") }
    var salinityMax by remember { mutableStateOf("40") }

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
                    
                    // Determine marker color based on status (matching website)
                    // Green for active, Orange for warning/nearby, Red for critical
                    val markerColor = when {
                        record.temp != null && record.temp!! > 25 -> android.graphics.Color.parseColor("#FF9800") // Orange - Warning
                        record.temp != null && record.temp!! < 5 -> android.graphics.Color.parseColor("#FF5252") // Red - Critical
                        else -> android.graphics.Color.parseColor("#4CAF50") // Green - Active
                    }
                    
                    val dotDrawable = createDotMarker(context, markerColor)
                    marker.icon = dotDrawable
                    marker.setAnchor(Marker.ANCHOR_CENTER, Marker.ANCHOR_CENTER)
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

    // Filter options
    val regionOptions = remember { listOf("All Regions", "Arabian Sea", "Bay of Bengal", "Indian Ocean", "Atlantic", "Southern", "Other") }
    val statusOptions = remember { listOf("All Status", "ACTIVE", "WARNING") }
    val typeOptions = remember { listOf("All Types", "Active Float", "BGC Float") }
    
    // Calculate summary stats
    val totalCount = markers.size
    val activeCount = markers.count { it.temp != null && it.temp!! in 5.0..25.0 }
    val visibleCount = markers.size // All visible for now

    GradientBackground {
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
                            
                            // Dark filter for ocean theme
                            //his.overlayManager.tilesOverlay.setColorFilter(ColorFilterGenerator.getDarkFilter())
                        }
                    }
                )

                // 2. Summary Cards at Top (matching website)
                SummaryCards(
                    total = totalCount,
                    active = activeCount,
                    visible = visibleCount,
                    modifier = Modifier
                        .align(Alignment.TopCenter)
                        .padding(top = 16.dp, start = 16.dp, end = 16.dp)
                        .fillMaxWidth(0.9f)
                )

                // 3. Enhanced Filter Panel on LEFT side (matching website)
                EnhancedFilterPanel(
                    selectedRegion = selectedRegion,
                    regionOptions = regionOptions,
                    onRegionSelect = { viewModel.onRegionSelected(it) },
                    selectedStatus = selectedStatus,
                    statusOptions = statusOptions,
                    onStatusSelect = { selectedStatus = it },
                    selectedType = selectedType,
                    typeOptions = typeOptions,
                    onTypeSelect = { selectedType = it },
                    tempMin = tempMin,
                    tempMax = tempMax,
                    onTempMinChange = { tempMin = it },
                    onTempMaxChange = { tempMax = it },
                    salinityMin = salinityMin,
                    salinityMax = salinityMax,
                    onSalinityMinChange = { salinityMin = it },
                    onSalinityMaxChange = { salinityMax = it },
                    onApply = {
                        // Apply filters - could trigger data reload
                        viewModel.onRegionSelected(selectedRegion)
                    },
                    onReset = {
                        selectedStatus = "All Status"
                        selectedType = "All Types"
                        tempMin = "-5"
                        tempMax = "30"
                        salinityMin = "30"
                        salinityMax = "40"
                        viewModel.onRegionSelected("Arabian Sea")
                    },
                    modifier = Modifier
                        .align(Alignment.CenterStart)
                        .padding(start = 16.dp)
                        .width(280.dp)
                        .fillMaxHeight(0.7f)
                )

                // 4. Location Scan Panel on RIGHT side (matching website)
                AnimatedVisibility(
                    visible = selectedRecord != null,
                    enter = slideInVertically(initialOffsetY = { 0 }) + fadeIn(),
                    exit = slideOutVertically(targetOffsetY = { 0 }) + fadeOut(),
                    modifier = Modifier
                        .align(Alignment.CenterEnd)
                        .padding(end = 16.dp)
                        .width(320.dp)
                        .fillMaxHeight(0.8f)
                ) {
                    LocationScanPanel(
                        record = selectedRecord,
                        onClose = { selectedRecord = null },
                        onAnalyze = { 
                            navController?.navigate(Routes.ANALYTICS)
                        }
                    )
                }

                // 5. Loading Indicator
                if (isLoading) {
                    CircularProgressIndicator(
                        color = NeonCyan,
                        modifier = Modifier.align(Alignment.Center)
                    )
                }
            }
        }
    }
}

object ColorFilterGenerator {
    fun getDarkFilter(): android.graphics.ColorMatrixColorFilter {
        // Custom "Ocean Mode" Matrix
        // We want to map:
        // Light map background -> Dark Blue
        // Land -> Dark Grey/Black
        
        val matrix = android.graphics.ColorMatrix()
        
        // This matrix attempts to invert luminance but shift hue towards blue
        // R = -1, G = -1, B = -1 gives basic dark mode.
        // To make it blue-ish, we boost the Blue channel in the inverted result.
        
        val oceanMatrix = floatArrayOf(
               -1.0f,  0.0f,  0.0f, 0.0f,  60f, // Red channel (Darkened)
                0.0f, -1.0f,  0.0f, 0.0f,  80f, // Green channel (Darkened)
                0.0f,  0.0f, -1.0f, 0.0f, 120f, // Blue channel (Less darkened, so it pops)
                0.0f,  0.0f,  0.0f, 1.0f,   0f
        )
        
        matrix.set(oceanMatrix)
        return android.graphics.ColorMatrixColorFilter(matrix)
    }
}

fun createDotMarker(context: android.content.Context, color: Int): android.graphics.drawable.Drawable {
    val size = 48 // px
    val bitmap = android.graphics.Bitmap.createBitmap(size, size, android.graphics.Bitmap.Config.ARGB_8888)
    val canvas = android.graphics.Canvas(bitmap)
    val paint = android.graphics.Paint().apply {
        this.color = color
        isAntiAlias = true
        style = android.graphics.Paint.Style.FILL
        
        // Add a glow effect
        setShadowLayer(10f, 0f, 0f, color)
    }
    
    // Draw outer glow/fill
    canvas.drawCircle(size/2f, size/2f, (size/2f) - 6, paint)
    
    // Draw white core
    paint.shader = null
    paint.clearShadowLayer()
    paint.color = android.graphics.Color.WHITE
    paint.style = android.graphics.Paint.Style.FILL
    canvas.drawCircle(size/2f, size/2f, 8f, paint)
    
    return android.graphics.drawable.BitmapDrawable(context.resources, bitmap)
}
