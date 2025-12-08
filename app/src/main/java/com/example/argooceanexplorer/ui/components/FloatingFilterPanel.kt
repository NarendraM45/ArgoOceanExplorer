package com.example.argooceanexplorer.ui.components

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.ArrowDropDown
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.example.argooceanexplorer.ui.theme.NeonCyan
import com.example.argooceanexplorer.ui.theme.OceanBlack
import com.example.argooceanexplorer.ui.theme.OceanTextPrimary

@Composable
fun FloatingFilterPanel(
    selectedRegion: String,
    regionOptions: List<String>,
    onRegionSelect: (String) -> Unit,
    selectedMonth: String,
    monthOptions: List<String>,
    onMonthSelect: (String) -> Unit,
    modifier: Modifier = Modifier
) {
    GlassCard(modifier = modifier) {
        Row(
            modifier = Modifier
                .padding(horizontal = 16.dp, vertical = 12.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            FilterPill(
                label = "Region",
                value = selectedRegion,
                options = regionOptions,
                onSelect = onRegionSelect
            )
            
            VerticalDivider(modifier = Modifier.height(24.dp))
            
            FilterPill(
                label = "Month",
                value = selectedMonth,
                options = monthOptions,
                onSelect = onMonthSelect
            )
        }
    }
}

@Composable
private fun FilterPill(
    label: String,
    value: String,
    options: List<String>,
    onSelect: (String) -> Unit
) {
    var expanded by remember { mutableStateOf(false) }

    Box {
        Row(
            modifier = Modifier.clickable { expanded = true },
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(4.dp)
        ) {
            Column {
                Text(
                    text = label,
                    style = MaterialTheme.typography.labelSmall,
                    color = MaterialTheme.colorScheme.secondary
                )
                Text(
                    text = value,
                    style = MaterialTheme.typography.titleSmall,
                    color = NeonCyan // Highlight active selection
                )
            }
            Icon(
                imageVector = Icons.Default.ArrowDropDown,
                contentDescription = null,
                tint = OceanTextPrimary
            )
        }

        DropdownMenu(
            expanded = expanded,
            onDismissRequest = { expanded = false },
            modifier = Modifier.background(OceanBlack)
        ) {
            options.forEach { option ->
                DropdownMenuItem(
                    text = { Text(text = option, color = OceanTextPrimary) },
                    onClick = {
                        onSelect(option)
                        expanded = false
                    }
                )
            }
        }
    }
}
