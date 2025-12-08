package com.example.argooceanexplorer.ui

import android.preference.PreferenceManager
import androidx.compose.animation.*
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.Chat
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.filled.Remove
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
import com.example.argooceanexplorer.ui.components.GlassCard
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
    val errorMessage by viewModel.errorMessage.collectAsState()

    // Local UI State
    var selectedRecord by remember { mutableStateOf<ArgoRecord?>(null) }
    var mapView: MapView? by remember { mutableStateOf(null) }
    val snackbarHostState = remember { SnackbarHostState() }

    // --- State for minimizing the panel ---
    var isFilterPanelOpen by remember { mutableStateOf(true) }

    // Filter state
    var selectedStatus by remember { mutableStateOf("All Status") }
    var selectedType by remember { mutableStateOf("All Types") }
    var tempMin by remember { mutableStateOf("-5") }
    var tempMax by remember { mutableStateOf("30") }
    var salinityMin by remember { mutableStateOf("30") }
    var salinityMax by remember { mutableStateOf("40") }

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
                    val markerColor = when {
                        record.temp != null && record.temp!! > 25 -> android.graphics.Color.parseColor("#FF9800")
                        record.temp != null && record.temp!! < 5 -> android.graphics.Color.parseColor("#FF5252")
                        else -> android.graphics.Color.parseColor("#4CAF50")
                    }

                    // Now this will work because the function is defined outside the class
                    val dotDrawable = createDotMarker(context, markerColor)
                    marker.icon = dotDrawable
                    marker.setAnchor(Marker.ANCHOR_CENTER, Marker.ANCHOR_CENTER)
                    marker.title = "Float ${record.platformNumber}"
                    marker.setOnMarkerClickListener { _, _ ->
                        selectedRecord = record
                        true
                    }
                    map.overlays.add(marker)
                }
            }
            map.invalidate()
        }
    }

    val regionOptions = remember { listOf("All Regions", "Arabian Sea", "Bay of Bengal", "Indian Ocean", "Atlantic", "Southern", "Other") }
    val statusOptions = remember { listOf("All Status", "ACTIVE", "WARNING") }
    val typeOptions = remember { listOf("All Types", "Active Float", "BGC Float") }

    val totalCount = markers.size
    val activeCount = markers.count { it.temp != null && it.temp!! in 5.0..25.0 }
    val visibleCount = markers.size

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
            Box(modifier = Modifier.fillMaxSize().padding(padding)) {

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
                            // Dark filter removed to fix black screen issue
                        }
                    }
                )

                // 2. Summary Cards
                SummaryCards(
                    total = totalCount,
                    active = activeCount,
                    visible = visibleCount,
                    modifier = Modifier
                        .align(Alignment.TopCenter)
                        .padding(top = 16.dp, start = 16.dp, end = 16.dp)
                        .fillMaxWidth(0.9f)
                )

                // 3. Dynamic Filter Panel (Minimizable) - Left Side
                Column(
                    modifier = Modifier
                        .align(Alignment.CenterStart)
                        .padding(start = 16.dp, top = 80.dp) // Push down below summary cards
                        .width(280.dp)
                ) {
                    // --- Control Row: Filter Toggle & Refresh ---
                    Row(
                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                        modifier = Modifier.padding(bottom = 8.dp)
                    ) {
                        // Filters Toggle Button
                        Button(
                            onClick = { isFilterPanelOpen = !isFilterPanelOpen },
                            colors = ButtonDefaults.buttonColors(
                                containerColor = NeonCyan,
                                contentColor = OceanBlack
                            ),
                            shape = RoundedCornerShape(8.dp),
                            contentPadding = PaddingValues(horizontal = 12.dp, vertical = 8.dp),
                            modifier = Modifier.height(36.dp)
                        ) {
                            val icon = if (isFilterPanelOpen) Icons.Default.Remove else Icons.Default.Add
                            Icon(imageVector = icon, contentDescription = null, modifier = Modifier.size(16.dp))
                            Spacer(modifier = Modifier.width(4.dp))
                            Text(
                                text = "Filters",
                                style = MaterialTheme.typography.labelMedium,
                                fontWeight = androidx.compose.ui.text.font.FontWeight.Bold
                            )
                        }

                        // Refresh Button (Glass Style)
                        GlassCard(
                            modifier = Modifier
                                .height(36.dp)
                                .clickable { viewModel.loadData() } // Ensure loadData is public
                        ) {
                            Row(
                                verticalAlignment = Alignment.CenterVertically,
                                modifier = Modifier.padding(horizontal = 12.dp, vertical = 8.dp)
                            ) {
                                Icon(
                                    imageVector = Icons.Default.Refresh,
                                    contentDescription = "Refresh",
                                    tint = OceanTextPrimary,
                                    modifier = Modifier.size(16.dp)
                                )
                                Spacer(modifier = Modifier.width(4.dp))
                                Text(
                                    text = "Refresh",
                                    style = MaterialTheme.typography.labelMedium,
                                    color = OceanTextPrimary
                                )
                            }
                        }
                    }

                    // --- The Panel itself (Animated) ---
                    AnimatedVisibility(
                        visible = isFilterPanelOpen,
                        enter = slideInHorizontally(initialOffsetX = { -it }) + fadeIn(),
                        exit = slideOutHorizontally(targetOffsetX = { -it }) + fadeOut()
                    ) {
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
                            onApply = { viewModel.onRegionSelected(selectedRegion) },
                            onReset = {
                                selectedStatus = "All Status"
                                selectedType = "All Types"
                                tempMin = "-5"
                                tempMax = "30"
                                salinityMin = "30"
                                salinityMax = "40"
                                viewModel.onRegionSelected("Arabian Sea")
                            },
                            modifier = Modifier.fillMaxHeight(0.6f)
                        )
                    }
                }

                // 4. Location Scan Panel (Right Side)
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

                if (isLoading) {
                    CircularProgressIndicator(
                        color = NeonCyan,
                        modifier = Modifier.align(Alignment.Center)
                    )
                }
            }
        }
    }
} // <--- End of MapsScreen Function

// --- HELPER FUNCTIONS OUTSIDE THE COMPOSABLE ---

object ColorFilterGenerator {
    fun getDarkFilter(): android.graphics.ColorMatrixColorFilter {
        val matrix = android.graphics.ColorMatrix()
        val oceanMatrix = floatArrayOf(
            -1.0f,  0.0f,  0.0f, 0.0f,  60f,
            0.0f, -1.0f,  0.0f, 0.0f,  80f,
            0.0f,  0.0f, -1.0f, 0.0f, 120f,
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