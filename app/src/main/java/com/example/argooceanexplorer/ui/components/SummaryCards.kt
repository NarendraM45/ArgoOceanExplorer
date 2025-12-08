package com.example.argooceanexplorer.ui.components

import androidx.compose.foundation.layout.*
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.foundation.background
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import com.example.argooceanexplorer.ui.theme.OceanTextPrimary
import com.example.argooceanexplorer.ui.theme.SignalGreen

/**
 * SummaryCards matching website style
 * Website shows: "Total 100", "Active 43", "Visible 100"
 */
@Composable
fun SummaryCards(
    total: Int,
    active: Int,
    visible: Int,
    modifier: Modifier = Modifier
) {
    Row(
        modifier = modifier.fillMaxWidth(),
        horizontalArrangement = Arrangement.spacedBy(8.dp)
    ) {
        SummaryCard(
            label = "Total",
            value = total.toString(),
            // Change alpha from 0.3f to 0.85f (Much more solid)
            backgroundColor = Color(0xFF3A86FF).copy(alpha = 0.85f),
            modifier = Modifier.weight(1f)
        )
        SummaryCard(
            label = "Active",
            value = active.toString(),
            // Change alpha from 0.3f to 0.85f
            backgroundColor = SignalGreen.copy(alpha = 0.85f),
            modifier = Modifier.weight(1f)
        )
        SummaryCard(
            label = "Visible",
            value = visible.toString(),
            // Change alpha from 0.3f to 0.85f
            backgroundColor = Color(0xFFFF9800).copy(alpha = 0.85f),
            modifier = Modifier.weight(1f)
        )
    }
}

@Composable
private fun SummaryCard(
    label: String,
    value: String,
    backgroundColor: Color,
    modifier: Modifier = Modifier
) {
    GlassCard(modifier = modifier) {
        Box(
            modifier = Modifier
                .fillMaxWidth()
                .background(backgroundColor)
                .padding(12.dp),
            contentAlignment = Alignment.Center
        ) {
            Column(
                horizontalAlignment = Alignment.CenterHorizontally
            ) {
                Text(
                    text = label,
                    style = MaterialTheme.typography.labelMedium,
                    color = OceanTextPrimary.copy(alpha = 0.8f)
                )
                Spacer(modifier = Modifier.height(4.dp))
                Text(
                    text = value,
                    style = MaterialTheme.typography.titleLarge,
                    color = OceanTextPrimary,
                    fontWeight = androidx.compose.ui.text.font.FontWeight.Bold
                )
            }
        }
    }
}

