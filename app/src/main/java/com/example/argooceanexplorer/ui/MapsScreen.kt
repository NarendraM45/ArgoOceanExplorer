package com.example.argooceanexplorer.ui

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
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.viewmodel.compose.viewModel
import androidx.navigation.NavController
import com.example.argooceanexplorer.data.repo.ArgoRepository
import com.example.argooceanexplorer.ui.theme.OceanBlack
import com.example.argooceanexplorer.ui.theme.OceanDark
import com.example.argooceanexplorer.ui.theme.OceanTextPrimary
import com.example.argooceanexplorer.ui.theme.OceanTextSecondary
import com.example.argooceanexplorer.viewmodel.MapsViewModel
import com.example.argooceanexplorer.viewmodel.MapsViewModelFactory
import com.google.android.gms.maps.CameraUpdateFactory
import com.google.android.gms.maps.model.CameraPosition
import com.google.android.gms.maps.model.LatLng
import com.google.maps.android.compose.*
import kotlinx.coroutines.launch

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

    LaunchedEffect(errorMessage) {
        errorMessage?.let {
            snackbarHostState.showSnackbar(it)
            viewModel.clearError()
        }
    }

    Scaffold(
        snackbarHost = { SnackbarHost(snackbarHostState) }
    ) { padding ->
        Surface(modifier = Modifier.fillMaxSize().padding(padding)) {
            Box(modifier = Modifier.fillMaxSize()) {
                val initial = LatLng(10.0, 65.0) // General overview
                val cameraPositionState = rememberCameraPositionState {
                    position = CameraPosition.fromLatLngZoom(initial, 3f)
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
                            title = "Float #${idx + 1}",
                            snippet = "Lat ${ll.latitude}, Lon ${ll.longitude}"
                        )
                    }
                }
                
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
                val coroutineScope = rememberCoroutineScope()
                FloatingActionButton(
                    onClick = {
                        val p = markers.firstOrNull() ?: initial
                        coroutineScope.launch {
                            cameraPositionState.animate(CameraUpdateFactory.newLatLngZoom(p, 5f))
                        }
                    },
                    modifier = Modifier
                        .align(Alignment.BottomEnd)
                        .padding(16.dp),
                    containerColor = MaterialTheme.colorScheme.primary,
                    contentColor = MaterialTheme.colorScheme.onPrimary
                ) {
                    Icon(imageVector = Icons.Default.MyLocation, contentDescription = "Center")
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
