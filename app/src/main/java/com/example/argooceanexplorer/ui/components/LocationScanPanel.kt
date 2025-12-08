package com.example.argooceanexplorer.ui.components

import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.example.argooceanexplorer.data.model.ArgoRecord
import com.example.argooceanexplorer.ui.theme.OceanTextPrimary
import com.example.argooceanexplorer.ui.theme.OceanTextSecondary

@Composable
fun LocationScanPanel(
    record: ArgoRecord?,
    onClose: () -> Unit,
    onAnalyze: () -> Unit,
    modifier: Modifier = Modifier
) {
    if (record == null) return

    GlassCard(modifier = modifier.fillMaxWidth()) {
        Column(
            modifier = Modifier.padding(16.dp)
        ) {
            Row(
                horizontalArrangement = Arrangement.SpaceBetween,
                modifier = Modifier.fillMaxWidth()
            ) {
                Column {
                    Text(
                        text = "FLOAT ID: ${record.platformNumber}",
                        style = MaterialTheme.typography.titleMedium,
                        color = OceanTextPrimary
                    )
                    Text(
                        text = "Lat: ${record.latitude}  Lon: ${record.longitude}",
                        style = MaterialTheme.typography.bodySmall,
                        color = OceanTextSecondary
                    )
                }
                IconButton(onClick = onClose) {
                    Text("✕", color = OceanTextPrimary)
                }
            }
            
            Spacer(modifier = Modifier.height(16.dp))
            
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                MetricCard(
                    label = "Temp",
                    value = String.format("%.1f", record.temp ?: 0.0),
                    unit = "°C",
                    modifier = Modifier.weight(1f)
                )
                MetricCard(
                    label = "Salinity",
                    value = String.format("%.1f", record.psal ?: 0.0),
                    unit = "psu",
                    modifier = Modifier.weight(1f)
                )
                MetricCard(
                    label = "Pressure",
                    value = String.format("%.0f", record.pres ?: 0.0),
                    unit = "dbar",
                    modifier = Modifier.weight(1f)
                )
            }
            
            Spacer(modifier = Modifier.height(16.dp))
            
            Button(
                onClick = onAnalyze,
                colors = ButtonDefaults.buttonColors(
                    containerColor = MaterialTheme.colorScheme.primary,
                    contentColor = MaterialTheme.colorScheme.onPrimary
                ),
                modifier = Modifier.fillMaxWidth(),
                shape = MaterialTheme.shapes.medium
            ) {
                Text("Analyze Data")
            }
        }
    }
}
