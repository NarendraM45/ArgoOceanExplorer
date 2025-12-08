package com.example.argooceanexplorer.viewmodel

import androidx.lifecycle.ViewModel
import androidx.lifecycle.ViewModelProvider
import androidx.lifecycle.viewModelScope
import com.example.argooceanexplorer.data.model.ArgoRecord
import com.example.argooceanexplorer.data.repo.ArgoRepository
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

class MapsViewModel(private val repository: ArgoRepository) : ViewModel() {

    private val _markers = MutableStateFlow<List<ArgoRecord>>(emptyList())
    val markers: StateFlow<List<ArgoRecord>> = _markers.asStateFlow()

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

    private val _errorMessage = MutableStateFlow<String?>(null)
    val errorMessage: StateFlow<String?> = _errorMessage.asStateFlow()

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

    fun clearError() {
        _errorMessage.value = null
    }

    private fun loadData() {
        android.util.Log.d("MapsViewModel", "loadData: Region=${_selectedRegion.value}, Month=${_selectedMonth.value}")
        viewModelScope.launch(kotlinx.coroutines.Dispatchers.IO) {
            _isLoading.value = true
            // Do NOT clear error immediately if you want to persist old error until new success? 
            // Better to clear it so user sees a fresh attempt state.
            _errorMessage.value = null
            
            try {
                // Determine values to send. If "All Months", send null for month.
                val regionParam = _selectedRegion.value
                val monthParam = if (_selectedMonth.value == "All Months") null else _selectedMonth.value

                val records = repository.getMapData(region = regionParam, month = monthParam)
                
                android.util.Log.d("MapsViewModel", "Success: Received ${records.size} markers")
                _markers.value = records
                // _errorMessage.value = null // Already cleared above

            } catch (e: Exception) {
                e.printStackTrace()
                android.util.Log.e("MapsViewModel", "Error loading data, falling back to dummy data", e)
                
                // Fallback to Dummy Data for verification/demo
                val dummyRecords = com.example.argooceanexplorer.data.model.DummyData.generateArgoRecords(50)
                _markers.value = dummyRecords
                
                _errorMessage.value = "Network error: ${e.localizedMessage}. Showing demo data."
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
