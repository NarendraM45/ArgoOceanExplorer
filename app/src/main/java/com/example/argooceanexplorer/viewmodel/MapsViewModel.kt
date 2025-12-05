package com.example.argooceanexplorer.viewmodel

import androidx.lifecycle.ViewModel
import androidx.lifecycle.ViewModelProvider
import androidx.lifecycle.viewModelScope
import com.example.argooceanexplorer.data.repo.ArgoRepository
import com.google.android.gms.maps.model.LatLng
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

class MapsViewModel(private val repository: ArgoRepository) : ViewModel() {

    private val _markers = MutableStateFlow<List<LatLng>>(emptyList())
    val markers: StateFlow<List<LatLng>> = _markers.asStateFlow()

    private val _isLoading = MutableStateFlow(false)
    val isLoading: StateFlow<Boolean> = _isLoading.asStateFlow()

    private val _selectedRegion = MutableStateFlow("Arabian Sea")
    val selectedRegion: StateFlow<String> = _selectedRegion.asStateFlow()

    private val _selectedMonth = MutableStateFlow("All Months")
    val selectedMonth: StateFlow<String> = _selectedMonth.asStateFlow()

    val regions = listOf(
        "Arabian Sea", "Indian Ocean", "Pacific Ocean",
        "Atlantic Ocean", "Southern Ocean", "Mediterranean Sea", "Bay of Bengal"
    )

    val months = listOf(
        "All Months", "January", "February", "March", "April", "May", "June",
        "July", "August", "September", "October", "November", "December"
    )

    init {
        loadData()
    }

    fun onRegionSelected(region: String) {
        _selectedRegion.value = region
        loadData()
    }

    fun onMonthSelected(month: String) {
        _selectedMonth.value = month
        loadData()
    }

    private val _errorMessage = MutableStateFlow<String?>(null)
    val errorMessage: StateFlow<String?> = _errorMessage.asStateFlow()

    fun clearError() {
        _errorMessage.value = null
    }

    private fun loadData() {
        viewModelScope.launch {
            _isLoading.value = true
            _errorMessage.value = null
            try {
                // Determine values to send. If "All Months", send null for month.
                val regionParam = _selectedRegion.value
                val monthParam = if (_selectedMonth.value == "All Months") null else _selectedMonth.value

                val records = repository.getMapData(region = regionParam, month = monthParam)
                
                // Map ArgoRecord to LatLng. Filter out invalid lat/lon
                val newMarkers = records.mapNotNull { record ->
                    if (record.latitude != null && record.longitude != null) {
                        LatLng(record.latitude, record.longitude)
                    } else {
                        null
                    }
                }
                _markers.value = newMarkers
            } catch (e: Exception) {
                e.printStackTrace()
                _errorMessage.value = "Failed to load map data: ${e.localizedMessage ?: "Unknown error"}"
            } finally {
                _isLoading.value = false
            }
        }
    }
}

class MapsViewModelFactory(private val repository: ArgoRepository) : ViewModelProvider.Factory {
    override fun <T : ViewModel> create(modelClass: Class<T>): T {
        if (modelClass.isAssignableFrom(MapsViewModel::class.java)) {
            @Suppress("UNCHECKED_CAST")
            return MapsViewModel(repository) as T
        }
        throw IllegalArgumentException("Unknown ViewModel class")
    }
}
