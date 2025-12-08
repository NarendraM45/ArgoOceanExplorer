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
import androidx.compose.ui.text.input.TextFieldValue
import androidx.compose.ui.unit.dp
import com.example.argooceanexplorer.ui.theme.NeonCyan
import com.example.argooceanexplorer.ui.theme.OceanBlack
import com.example.argooceanexplorer.ui.theme.OceanTextPrimary
import com.example.argooceanexplorer.ui.theme.OceanTextSecondary
import com.example.argooceanexplorer.ui.theme.SignalGreen

/**
 * EnhancedFilterPanel matching website style
 * Website: Left side panel with Region, Status, Type dropdowns
 * Temperature and Salinity range inputs, Apply/Reset buttons, and Legend
 */
@Composable
fun EnhancedFilterPanel(
    selectedRegion: String,
    regionOptions: List<String>,
    onRegionSelect: (String) -> Unit,
    selectedStatus: String,
    statusOptions: List<String>,
    onStatusSelect: (String) -> Unit,
    selectedType: String,
    typeOptions: List<String>,
    onTypeSelect: (String) -> Unit,
    tempMin: String,
    tempMax: String,
    onTempMinChange: (String) -> Unit,
    onTempMaxChange: (String) -> Unit,
    salinityMin: String,
    salinityMax: String,
    onSalinityMinChange: (String) -> Unit,
    onSalinityMaxChange: (String) -> Unit,
    onApply: () -> Unit,
    onReset: () -> Unit,
    modifier: Modifier = Modifier
) {
    GlassCard(modifier = modifier) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(16.dp)
        ) {
            // Filter Dropdowns
            FilterDropdown(
                label = "Region",
                value = selectedRegion,
                options = regionOptions,
                onSelect = onRegionSelect
            )
            
            FilterDropdown(
                label = "Status",
                value = selectedStatus,
                options = statusOptions,
                onSelect = onStatusSelect
            )
            
            FilterDropdown(
                label = "Type",
                value = selectedType,
                options = typeOptions,
                onSelect = onTypeSelect
            )
            
            // Temperature Range
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(8.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                Text(
                    text = "Temp:",
                    style = MaterialTheme.typography.labelMedium,
                    color = OceanTextSecondary,
                    modifier = Modifier.width(60.dp)
                )
                RangeInput(
                    value = tempMin,
                    onValueChange = onTempMinChange,
                    modifier = Modifier.weight(1f)
                )
                Text(
                    text = "-",
                    color = OceanTextPrimary,
                    modifier = Modifier.padding(horizontal = 4.dp)
                )
                RangeInput(
                    value = tempMax,
                    onValueChange = onTempMaxChange,
                    modifier = Modifier.weight(1f)
                )
                Text(
                    text = "C",
                    style = MaterialTheme.typography.labelSmall,
                    color = OceanTextSecondary
                )
            }
            
            // Salinity Range
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(8.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                Text(
                    text = "Salinity:",
                    style = MaterialTheme.typography.labelMedium,
                    color = OceanTextSecondary,
                    modifier = Modifier.width(60.dp)
                )
                RangeInput(
                    value = salinityMin,
                    onValueChange = onSalinityMinChange,
                    modifier = Modifier.weight(1f)
                )
                Text(
                    text = "-",
                    color = OceanTextPrimary,
                    modifier = Modifier.padding(horizontal = 4.dp)
                )
                RangeInput(
                    value = salinityMax,
                    onValueChange = onSalinityMaxChange,
                    modifier = Modifier.weight(1f)
                )
            }
            
            // Action Buttons
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                Button(
                    onClick = onApply,
                    colors = ButtonDefaults.buttonColors(
                        containerColor = NeonCyan,
                        contentColor = OceanBlack
                    ),
                    modifier = Modifier.weight(1f)
                ) {
                    Text("Apply")
                }
                Button(
                    onClick = onReset,
                    colors = ButtonDefaults.buttonColors(
                        containerColor = OceanTextSecondary.copy(alpha = 0.3f),
                        contentColor = OceanTextPrimary
                    ),
                    modifier = Modifier.weight(1f)
                ) {
                    Text("Reset")
                }
            }
            
            // Legend
            Column(
                verticalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                Text(
                    text = "Legend",
                    style = MaterialTheme.typography.titleSmall,
                    color = OceanTextPrimary
                )
                LegendItem(
                    color = SignalGreen,
                    label = "Active"
                )
                LegendItem(
                    color = Color(0xFFFF5252),
                    label = "Warning"
                )
                LegendItem(
                    color = Color(0xFFFF9800),
                    label = "Nearby Float"
                )
            }
        }
    }
}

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
            modifier = Modifier
                .fillMaxWidth()
                .clickable { expanded = true }
        ) {
            Text(
                text = label,
                style = MaterialTheme.typography.labelSmall,
                color = OceanTextSecondary,
                modifier = Modifier.padding(bottom = 4.dp)
            )
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Text(
                    text = value,
                    style = MaterialTheme.typography.bodyMedium,
                    color = if (value.startsWith("All")) OceanTextPrimary else NeonCyan
                )
                Icon(
                    imageVector = Icons.Default.ArrowDropDown,
                    contentDescription = "Dropdown",
                    tint = OceanTextPrimary,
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

@Composable
private fun RangeInput(
    value: String,
    onValueChange: (String) -> Unit,
    modifier: Modifier = Modifier
) {
    OutlinedTextField(
        value = value,
        onValueChange = onValueChange,
        modifier = modifier,
        colors = OutlinedTextFieldDefaults.colors(
            // Text Colors
            focusedTextColor = OceanTextPrimary,
            unfocusedTextColor = OceanTextPrimary,

            // Border Colors
            focusedBorderColor = NeonCyan.copy(alpha = 0.5f),
            unfocusedBorderColor = OceanTextPrimary.copy(alpha = 0.3f),

            // Container (Background) Colors
            focusedContainerColor = OceanBlack.copy(alpha = 0.5f),
            unfocusedContainerColor = OceanBlack.copy(alpha = 0.5f),

            // Cursor Color
            cursorColor = NeonCyan
        ),
        textStyle = MaterialTheme.typography.bodySmall,
        singleLine = true
    )
}

@Composable
private fun LegendItem(
    color: Color,
    label: String
) {
    Row(
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(8.dp)
    ) {
        Box(
            modifier = Modifier
                .size(12.dp)
                .background(color, RoundedCornerShape(6.dp))
        )
        Text(
            text = label,
            style = MaterialTheme.typography.labelSmall,
            color = OceanTextSecondary
        )
    }
}


