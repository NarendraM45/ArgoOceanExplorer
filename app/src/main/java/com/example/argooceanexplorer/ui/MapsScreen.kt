package com.example.argooceanexplorer.ui

import androidx.compose.animation.*
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.Chat
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.filled.Remove
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.onGloballyPositioned
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.compose.ui.zIndex
import androidx.core.graphics.drawable.toDrawable
import androidx.core.graphics.toColorInt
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
import org.osmdroid.events.MapListener
import org.osmdroid.events.ScrollEvent
import org.osmdroid.events.ZoomEvent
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

    // --- FIX 1: Default the panel to FALSE (Closed) so the map starts clean ---
    var isFilterPanelOpen by rememberSaveable { mutableStateOf(false) }

    // Filter state
    var selectedStatus by rememberSaveable { mutableStateOf("All Status") }
    var selectedType by rememberSaveable { mutableStateOf("All Types") }
    var tempMin by rememberSaveable { mutableStateOf("-5") }
    var tempMax by rememberSaveable { mutableStateOf("30") }
    var salinityMin by rememberSaveable { mutableStateOf("30") }
    var salinityMax by rememberSaveable { mutableStateOf("40") }

    // Persist last camera state (center + zoom) across recompositions/process
    var lastCenterLat by rememberSaveable { mutableStateOf(10.0) }
    var lastCenterLon by rememberSaveable { mutableStateOf(65.0) }
    var lastZoom by rememberSaveable { mutableStateOf(5.0) }

    val context = LocalContext.current
    LaunchedEffect(Unit) {
        val appCtx = context.applicationContext
        val prefs = appCtx.getSharedPreferences("osmdroid", android.content.Context.MODE_PRIVATE)
        Configuration.getInstance().load(appCtx, prefs)
        Configuration.getInstance().userAgentValue = appCtx.packageName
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
                    val t = record.temp
                    val markerColor = when {
                        t != null && t > 25 -> "#FF9800".toColorInt()
                        t != null && t < 5 -> "#FF5252".toColorInt()
                        else -> "#4CAF50".toColorInt()
                    }

                    val dotDrawable = createDotMarker(context, markerColor)
                    marker.icon = dotDrawable
                    marker.setAnchor(Marker.ANCHOR_CENTER, Marker.ANCHOR_CENTER)
                    marker.title = "Float ${record.platformNumber}"

                    marker.setOnMarkerClickListener { _, _ ->
                        selectedRecord = record

                        // --- FIX 2: Auto-close Filter Panel when selecting a float ---
                        // This prevents the two panels from overlapping on small screens
                        isFilterPanelOpen = false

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
    val activeCount = markers.count { it.temp?.let { t -> t in 5.0..25.0 } == true }
    val visibleCount = markers.size

    GradientBackground {
        Scaffold(
            snackbarHost = { SnackbarHost(snackbarHostState) },
            floatingActionButton = {
                FloatingActionButton(
                    onClick = { navController?.navigate(Routes.CHAT) },
                    containerColor = MaterialTheme.colorScheme.primary,
                    contentColor = MaterialTheme.colorScheme.onPrimary,
                    shape = CircleShape,
                ) {
                    Icon(Icons.AutoMirrored.Filled.Chat, contentDescription = "Open chat")
                }
            }
        ) { padding ->
            BoxWithConstraints(
                modifier = Modifier
                    .fillMaxSize()
                    .padding(padding)
            ) {
                val density = LocalDensity.current
                val screenHeightPx = with(density) { maxHeight.toPx() }

                // Base spacing scaled by screen height for small devices
                val baseMarginDp = with(density) {
                    val scaled = if (screenHeightPx < 700f) 24f else 16f
                    scaled.dp
                }

                // Track measured height of summary cards to compute dynamic top inset
                var summaryHeightPx by remember { mutableStateOf(0f) }
                val topInsetDp = with(density) { (summaryHeightPx).toDp() + baseMarginDp }

                // 1. Full Screen Map
                AndroidView(
                    modifier = Modifier
                        .fillMaxSize()
                        .semantics { contentDescription = "Ocean map" },
                    factory = { ctx ->
                        MapView(ctx).apply {
                            setTileSource(TileSourceFactory.MAPNIK)
                            setMultiTouchControls(true)
                            // Restore last camera state
                            controller.setZoom(lastZoom)
                            controller.setCenter(GeoPoint(lastCenterLat, lastCenterLon))

                            setMapListener(object : MapListener {
                                override fun onScroll(event: ScrollEvent?): Boolean {
                                    event?.source?.mapCenter?.let {
                                        lastCenterLat = it.latitude
                                        lastCenterLon = it.longitude
                                    }
                                    return true
                                }
                                override fun onZoom(event: ZoomEvent?): Boolean {
                                    event?.zoomLevel?.let { lastZoom = it }
                                    return true
                                }
                            })
                            mapView = this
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
                        .zIndex(2f)
                        .onGloballyPositioned { layoutCoordinates ->
                            summaryHeightPx = layoutCoordinates.size.height.toFloat()
                        }
                )

                // 3. Dynamic Filter Panel (Minimizable) - Left Side
                Column(
                    modifier = Modifier
                        .align(Alignment.TopStart)
                        .padding(start = 16.dp, top = topInsetDp)
                        .width(300.dp)
                        .zIndex(1f)
                ) {
                    // --- Control Row: Filter Toggle & Refresh ---
                    Row(
                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                        modifier = Modifier.padding(bottom = 8.dp)
                    ) {
                        // Filters Toggle Button
                        Button(
                            onClick = {
                                isFilterPanelOpen = !isFilterPanelOpen

                                // --- FIX 3: Auto-close Location Panel if opening filters ---
                                // Ensures we don't have both panels fighting for space
                                if (isFilterPanelOpen) {
                                    selectedRecord = null
                                }
                            },
                            enabled = !isLoading,
                            colors = ButtonDefaults.buttonColors(
                                containerColor = NeonCyan,
                                contentColor = OceanBlack
                            ),
                            shape = RoundedCornerShape(8.dp),
                            contentPadding = PaddingValues(horizontal = 12.dp, vertical = 8.dp),
                            modifier = Modifier.height(36.dp)
                        ) {
                            val icon = if (isFilterPanelOpen) Icons.Default.Remove else Icons.Default.Add
                            Icon(imageVector = icon, contentDescription = if (isFilterPanelOpen) "Hide filters" else "Show filters", modifier = Modifier.size(16.dp))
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
                                .semantics { contentDescription = "Refresh data" }
                                .clickable(enabled = !isLoading) { viewModel.loadData() }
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
                                    text = if (isLoading) "Refreshing…" else "Refresh",
                                    style = MaterialTheme.typography.labelMedium,
                                    color = OceanTextPrimary
                                )
                            }
                        }
                    }

                    // --- The Panel itself (Animated) ---
                    AnimatedVisibility(
                        visible = isFilterPanelOpen,
                        enter = slideInHorizontally(initialOffsetX = { -it / 2 }) + fadeIn(),
                        exit = slideOutHorizontally(targetOffsetX = { -it / 2 }) + fadeOut()
                    ) {
                        Surface(
                            modifier = Modifier.fillMaxHeight(0.6f),
                            shape = RoundedCornerShape(16.dp),
                            color = Color(0x30FFFFFF),
                            border = BorderStroke(1.dp, Color(0x50FFFFFF)),
                            shadowElevation = 8.dp
                        ) {
                            Box(
                                modifier = Modifier
                                    .background(
                                        brush = Brush.verticalGradient(
                                            colors = listOf(Color(0x40FFFFFF), Color(0x20FFFFFF))
                                        )
                                    )
                            ) {
                                Column(modifier = Modifier.padding(16.dp)) {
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
                                            viewModel.onRegionSelected(selectedRegion)
                                            // Optional: Close panel after applying to see map better
                                            // isFilterPanelOpen = false
                                        },
                                        onReset = {
                                            selectedStatus = "All Status"
                                            selectedType = "All Types"
                                            tempMin = "-5"
                                            tempMax = "30"
                                            salinityMin = "30"
                                            salinityMax = "40"
                                            viewModel.onRegionSelected("All Regions")
                                        },
                                        modifier = Modifier.fillMaxWidth()
                                    )
                                }
                            }
                        }
                    }
                }

                // 4. Location Scan Panel (Right Side)
                AnimatedVisibility(
                    visible = selectedRecord != null,
                    enter = slideInVertically(initialOffsetY = { it / 4 }) + fadeIn(),
                    exit = slideOutVertically(targetOffsetY = { it / 4 }) + fadeOut(),
                    modifier = Modifier
                        .align(Alignment.TopEnd)
                        .padding(end = 16.dp, top = topInsetDp)
                        .width(340.dp)
                        .fillMaxHeight(0.8f)
                        .zIndex(1f)
                ) {
                    Surface(
                        modifier = Modifier.fillMaxSize(),
                        shape = RoundedCornerShape(16.dp),
                        color = Color(0x30FFFFFF),
                        border = BorderStroke(1.dp, Color(0x50FFFFFF)),
                        shadowElevation = 8.dp
                    ) {
                        Box(
                            modifier = Modifier
                                .background(
                                    brush = Brush.verticalGradient(
                                        colors = listOf(Color(0x40FFFFFF), Color(0x20FFFFFF))
                                    )
                                )
                        ) {
                            Column(modifier = Modifier.padding(16.dp)) {
                                LocationScanPanel(
                                    record = selectedRecord,
                                    onClose = { selectedRecord = null },
                                    onAnalyze = { navController?.navigate(Routes.ANALYTICS) }
                                )
                            }
                        }
                    }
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
}

// --- HELPER FUNCTIONS ---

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

    canvas.drawCircle(size/2f, size/2f, (size/2f) - 6, paint)

    paint.shader = null
    paint.clearShadowLayer()
    paint.color = android.graphics.Color.WHITE
    paint.style = android.graphics.Paint.Style.FILL
    canvas.drawCircle(size/2f, size/2f, 8f, paint)

    return bitmap.toDrawable(context.resources)
}