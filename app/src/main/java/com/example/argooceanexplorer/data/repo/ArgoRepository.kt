package com.example.argooceanexplorer.data.repo

import android.util.Log
import androidx.paging.Pager
import androidx.paging.PagingConfig
import androidx.paging.PagingData
import com.example.argooceanexplorer.data.model.ArgoRecord
import com.example.argooceanexplorer.data.network.ArgoApi
import com.example.argooceanexplorer.data.paging.ArrowPagingSource
import kotlinx.coroutines.flow.Flow

class ArgoRepository(private val api: ArgoApi) {

    fun streamArgoPaged(pageSize: Int = 50, requestParams: Map<String, String> = emptyMap()): Flow<PagingData<ArgoRecord>> {
        val pager = Pager(PagingConfig(pageSize = pageSize, enablePlaceholders = false)) {
            ArrowPagingSource(api, requestParams)
        }
        return pager.flow
    }

    private class StopParsingException : Exception()

    suspend fun getMapData(region: String?, month: String?): List<ArgoRecord> {
        return kotlinx.coroutines.withContext(kotlinx.coroutines.Dispatchers.IO) {

            var startDate: String? = null
            var endDate: String? = null

            if (month != null && month != "All Months") {
                val year = "2025"
                val monthMap = mapOf(
                    "January" to "01", "February" to "02", "March" to "03", "April" to "04",
                    "May" to "05", "June" to "06", "July" to "07", "August" to "08",
                    "September" to "09", "October" to "10", "November" to "11", "December" to "12"
                )
                val mm = monthMap[month]
                if (mm != null) {
                    startDate = "$year-$mm-01"
                    val endDay = when(mm) {
                        "02" -> "28"
                        "04", "06", "09", "11" -> "30"
                        else -> "31"
                    }
                    endDate = "$year-$mm-$endDay"
                }
            }

            // Using JSON endpoint now - much more stable than Arrow on Android
            try {
                // Call the new JSON endpoint
                val response = api.getMapData(
                    region = region,
                    month = month, // Pass if API supports it, or rely on date range
                    startDate = startDate,
                    endDate = endDate
                )

                if (!response.isSuccessful) {
                    Log.e("ArgoRepository", "Network error: ${response.code()}")
                    return@withContext generateDummyData()
                }

                val records = response.body() ?: emptyList()
                Log.d("ArgoRepository", "Success: Received ${records.size} markers via JSON")
                
                // Basic filtering validation if needed
                records.filter { rec ->
                    rec.latitude != null && rec.longitude != null &&
                    !rec.latitude.isNaN() && !rec.longitude.isNaN() &&
                    rec.latitude >= -90.0 && rec.latitude <= 90.0 &&
                    rec.longitude >= -180.0 && rec.longitude <= 180.0
                }

            } catch (e: Exception) {
                Log.e("ArgoRepository", "General Error: ${e.message}", e)
                return@withContext generateDummyData()
            }
        }
    }

    private fun generateDummyData(): List<ArgoRecord> {
        val list = mutableListOf<ArgoRecord>()
        list.add(ArgoRecord(platformNumber = 1902341, latitude = 25.0, longitude = -40.0, temp = 24.5, psal = 35.0, pres = 10.0))
        for (i in 0 until 50) {
            val lat = (Math.random() * 160) - 80
            val lon = (Math.random() * 360) - 180
            val temp = 10.0 + Math.random() * 20.0
            val id = 1000000 + (Math.random() * 8999999).toInt()
            list.add(ArgoRecord(platformNumber = id, latitude = lat, longitude = lon, temp = temp, psal = 35.0, pres = 10.0, time = "2025-01-01 12:00:00"))
        }
        return list
    }
}