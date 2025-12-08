package com.example.argooceanexplorer.data.repo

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
            
            // Map month to date range (YYYYMMDD)
            var startDate: String? = null
            var endDate: String? = null
            
            if (month != null && month != "All Months") {
                val year = "2025" // Backend is configured for 2025
                val monthMap = mapOf(
                    "January" to "01", "February" to "02", "March" to "03", "April" to "04",
                    "May" to "05", "June" to "06", "July" to "07", "August" to "08",
                    "September" to "09", "October" to "10", "November" to "11", "December" to "12"
                )
                val mm = monthMap[month]
                if (mm != null) {
                    startDate = "$year-$mm-01"
                    // Simple logic for end day
                    val endDay = when(mm) {
                        "02" -> "28" // 2025 is not a leap year
                        "04", "06", "09", "11" -> "30"
                        else -> "31"
                    }
                    endDate = "$year-$mm-$endDay"
                }
            }

            // User requested to ignore region/month params as backend implementation is pending/different
            // Passing start_date and end_date instead
            val response = api.streamArgo(
                region = null,
                month = null,
                startDate = startDate,
                endDate = endDate
            )

            if (!response.isSuccessful) {
                throw java.io.IOException("Network error: ${response.code()}")
            }

            val body = response.body() ?: throw java.io.IOException("Empty body")
            val input = body.byteStream()
            val validRecords = mutableListOf<ArgoRecord>()
            var totalParsed = 0

            val allocator = org.apache.arrow.memory.RootAllocator(Long.MAX_VALUE)
            try {
                com.example.argooceanexplorer.data.arrow.ArrowParser.parseStream(input, allocator) { rec ->
                    totalParsed++
                    
                    // Filter invalid coordinates immediately
                    if (rec.latitude != null && rec.longitude != null &&
                        !rec.latitude.isNaN() && !rec.longitude.isNaN() &&
                        rec.latitude >= -90.0 && rec.latitude <= 90.0 &&
                        rec.longitude >= -180.0 && rec.longitude <= 180.0
                    ) {
                        validRecords.add(rec)
                        if (validRecords.size >= 10000) { // Increased cap slightly as 1000 might be too sparse for world map
                            throw StopParsingException()
                        }
                    }
                }
            } catch (e: StopParsingException) {
                // Limit reached, stop parsing
            } catch (e: Exception) {
                e.printStackTrace()
            } finally {
                try { allocator.close() } catch (e: Exception) { e.printStackTrace() }
                body.close()
            }

            val validCount = validRecords.size
            android.util.Log.d("ArgoRepository", "getMapData($region, $month) -> Dates: $startDate-$endDate, Parsed: $totalParsed, Valid: $validCount")
            
            validRecords
        }
    }
}
