package com.example.argooceanexplorer.ui.components

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.LocationOn
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import com.example.argooceanexplorer.data.model.ArgoRecord
import com.example.argooceanexplorer.ui.theme.NeonCyan
import com.example.argooceanexplorer.ui.theme.OceanTextPrimary
import com.example.argooceanexplorer.ui.theme.OceanTextSecondary

/**
 * LocationScanPanel matching website style
 * Website: Right side panel with "Location Scan" title, coordinates,
 * 4 data cards (Temperature, Salinity, Density, Pressure) in 2x2 grid,
 * and action buttons
 */
@Composable
fun LocationScanPanel(
    record: ArgoRecord?,
    onClose: () -> Unit,
    onAnalyze: () -> Unit,
    modifier: Modifier = Modifier
) {
    if (record == null) return

    GlassCard(modifier = modifier) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(16.dp)
        ) {
            // Header with title and close button
            Row(
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically,
                modifier = Modifier.fillMaxWidth()
            ) {
                Column {
                    Text(
                        text = "Location Scan",
                        style = MaterialTheme.typography.titleLarge,
                        color = NeonCyan
                    )
                    Spacer(modifier = Modifier.height(4.dp))
                    Row(
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(4.dp)
                    ) {
                        Icon(
                            imageVector = Icons.Default.LocationOn,
                            contentDescription = null,
                            tint = OceanTextSecondary,
                            modifier = Modifier.size(16.dp)
                        )
                        Text(
                            text = "${String.format("%.4f", record.latitude)}, ${String.format("%.4f", record.longitude)}",
                            style = MaterialTheme.typography.bodySmall,
                            color = OceanTextSecondary
                        )
                    }
                }
                IconButton(onClick = onClose) {
                    Icon(
                        imageVector = Icons.Default.Close,
                        contentDescription = "Close",
                        tint = OceanTextPrimary
                    )
                }
            }
            
            // 2x2 Grid of Data Cards (matching website)
            Column(
                verticalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    DataMetricCard(
                        label = "Temperature",
                        value = String.format("%.2f", record.temp ?: 0.0),
                        unit = "°C",
                        color = Color(0xFF3B82F6), // Blue
                        modifier = Modifier.weight(1f)
                    )
                    DataMetricCard(
                        label = "Salinity",
                        value = String.format("%.2f", record.psal ?: 0.0),
                        unit = "PSU",
                        color = NeonCyan, // Cyan
                        modifier = Modifier.weight(1f)
                    )
                }
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    // Calculate density if possible, otherwise show 0
                    val density = if (record.temp != null && record.psal != null) {
                        1.025 + record.psal!! * 0.0008 - record.temp!! * 0.0002
                    } else 0.0
                    DataMetricCard(
                        label = "Density",
                        value = String.format("%.3f", density),
                        unit = "",
                        color = Color(0xFFA855F7), // Purple
                        modifier = Modifier.weight(1f)
                    )
                    DataMetricCard(
                        label = "Pressure",
                        value = String.format("%.0f", record.pres ?: 0.0),
                        unit = "dbar",
                        color = Color(0xFF6366F1), // Indigo
                        modifier = Modifier.weight(1f)
                    )
                }
            }
            
            // Action Buttons
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                Button(
                    onClick = onAnalyze,
                    colors = ButtonDefaults.buttonColors(
                        containerColor = NeonCyan,
                        contentColor = Color.Black
                    ),
                    modifier = Modifier.weight(1f)
                ) {
                    Text("Scan Location")
                }
                Button(
                    onClick = onClose,
                    colors = ButtonDefaults.buttonColors(
                        containerColor = OceanTextSecondary.copy(alpha = 0.3f),
                        contentColor = OceanTextPrimary
                    ),
                    modifier = Modifier.weight(1f)
                ) {
                    Text("Close")
                }
            }
        }
    }
}

@Composable
private fun DataMetricCard(
    label: String,
    value: String,
    unit: String,
    color: Color,
    modifier: Modifier = Modifier
) {
    Box(
        modifier = modifier
            .background(
                color.copy(alpha = 0.1f),
                RoundedCornerShape(8.dp)
            )
            .border(
                1.dp,
                color.copy(alpha = 0.3f),
                RoundedCornerShape(8.dp)
            )
            .padding(12.dp)
    ) {
        Column {
            Text(
                text = label,
                style = MaterialTheme.typography.labelSmall,
                color = color.copy(alpha = 0.8f)
            )
            Spacer(modifier = Modifier.height(4.dp))
            Row(
                verticalAlignment = Alignment.Bottom
            ) {
                Text(
                    text = value,
                    style = MaterialTheme.typography.titleLarge,
                    color = color,
                    fontWeight = androidx.compose.ui.text.font.FontWeight.Bold
                )
                if (unit.isNotEmpty()) {
                    Spacer(modifier = Modifier.width(4.dp))
                    Text(
                        text = unit,
                        style = MaterialTheme.typography.bodySmall,
                        color = color.copy(alpha = 0.7f),
                        modifier = Modifier.padding(bottom = 2.dp)
                    )
                }
            }
        }
    }
}
