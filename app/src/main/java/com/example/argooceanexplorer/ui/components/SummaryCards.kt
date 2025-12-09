package com.example.argooceanexplorer.ui.components

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import com.example.argooceanexplorer.ui.theme.GlassCardBorder
import com.example.argooceanexplorer.ui.theme.OceanTextPrimary
import com.example.argooceanexplorer.ui.theme.SignalGreen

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
            // High opacity (0.9f) makes it vivid against the light map
            backgroundColor = Color(0xFF3A86FF).copy(alpha = 0.9f),
            modifier = Modifier.weight(1f)
        )
        SummaryCard(
            label = "Active",
            value = active.toString(),
            backgroundColor = SignalGreen.copy(alpha = 0.9f),
            modifier = Modifier.weight(1f)
        )
        SummaryCard(
            label = "Visible",
            value = visible.toString(),
            backgroundColor = Color(0xFFFF9800).copy(alpha = 0.9f),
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
    // FIX: Use a simple Box instead of GlassCard to avoid "double background" layers.
    Box(
        modifier = modifier
            .clip(RoundedCornerShape(16.dp)) // Match the rounded corners
            .background(backgroundColor)     // Apply the Blue/Green/Orange color DIRECTLY
            .border(
                BorderStroke(1.dp, GlassCardBorder),
                RoundedCornerShape(16.dp)
            )
            .padding(12.dp),
        contentAlignment = Alignment.Center
    ) {
        Column(
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            Text(
                text = label,
                style = MaterialTheme.typography.labelMedium,
                color = OceanTextPrimary.copy(alpha = 0.9f)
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