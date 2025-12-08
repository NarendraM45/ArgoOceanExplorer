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
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import com.example.argooceanexplorer.ui.theme.NeonCyan
import com.example.argooceanexplorer.ui.theme.OceanBlack
import com.example.argooceanexplorer.ui.theme.OceanTextPrimary
import com.example.argooceanexplorer.ui.theme.OceanTextSecondary

/**
 * FloatingFilterPanel matching website style
 * Website: Semi-transparent dark gray bar with Region and Month dropdowns
 * Positioned at top-middle, similar to website screenshot
 */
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
            FilterDropdown(
                label = "Region",
                value = selectedRegion,
                options = regionOptions,
                onSelect = onRegionSelect
            )
            
            // Vertical divider - thin white line
            Box(
                modifier = Modifier
                    .width(1.dp)
                    .height(24.dp)
                    .background(OceanTextPrimary.copy(alpha = 0.3f))
            )
            
            FilterDropdown(
                label = "Month",
                value = selectedMonth,
                options = monthOptions,
                onSelect = onMonthSelect
            )
        }
    }
}

/**
 * FilterDropdown matching website dropdown style
 * Website: Label above, value in cyan/blue-green text, dropdown arrow
 */
@Composable
private fun FilterDropdown(
    label: String,
    value: String,
    options: List<String>,
    onSelect: (String) -> Unit
) {
    var expanded by remember { mutableStateOf(false) }

    Box {
        Column(
            modifier = Modifier.clickable { expanded = true }
        ) {
            // Label above (smaller, secondary color)
            Text(
                text = label,
                style = MaterialTheme.typography.labelSmall,
                color = OceanTextSecondary,
                modifier = Modifier.padding(bottom = 4.dp)
            )
            
            // Value row with dropdown arrow
            Row(
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(4.dp)
            ) {
                Text(
                    text = value,
                    style = MaterialTheme.typography.bodyMedium,
                    color = NeonCyan // Cyan/blue-green text like website
                )
                Icon(
                    imageVector = Icons.Default.ArrowDropDown,
                    contentDescription = "Dropdown",
                    tint = NeonCyan,
                    modifier = Modifier.size(16.dp)
                )
            }
        }

        DropdownMenu(
            expanded = expanded,
            onDismissRequest = { expanded = false },
            modifier = Modifier
                .background(OceanBlack)
                .clip(RoundedCornerShape(8.dp))
        ) {
            options.forEach { option ->
                DropdownMenuItem(
                    text = { 
                        Text(
                            text = option, 
                            color = if (option == value) NeonCyan else OceanTextPrimary
                        ) 
                    },
                    onClick = {
                        onSelect(option)
                        expanded = false
                    },
                    modifier = Modifier.background(
                        if (option == value) NeonCyan.copy(alpha = 0.1f) else Color.Transparent
                    )
                )
            }
        }
    }
}
