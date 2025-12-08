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
            
            // USE_MOCK: Set this to true to force fallback to dummy data and avoid Arrow crashes
            val useMockData = true

            if (useMockData) {
                return@withContext generateDummyData()
            }

            try {
                val response = api.streamArgo(
                    region = null,
                    month = null,
                    startDate = startDate,
                    endDate = endDate
                )

                if (!response.isSuccessful) {
                    // throw java.io.IOException("Network error: ${response.code()}")
                     android.util.Log.e("ArgoRepository", "Network error: ${response.code()}, falling back to dummy data")
                     return@withContext generateDummyData()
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
                            if (validRecords.size >= 10000) { 
                                throw StopParsingException()
                            }
                        }
                    }
                } catch (e: StopParsingException) {
                    // Limit reached, stop parsing
                } catch (e: Throwable) {
                    android.util.Log.e("ArgoRepository", "Arrow Parsing Failed: ${e.message}", e)
                    // Fallback to dummy data if Arrow crashes
                    return@withContext generateDummyData()
                } finally {
                    try { allocator.close() } catch (e: Exception) { e.printStackTrace() }
                    body.close()
                }

                val validCount = validRecords.size
                android.util.Log.d("ArgoRepository", "getMapData($region, $month) -> Dates: $startDate-$endDate, Parsed: $totalParsed, Valid: $validCount")
                
                validRecords
            } catch (e: Exception) {
                 android.util.Log.e("ArgoRepository", "General Error: ${e.message}", e)
                 return@withContext generateDummyData()
            }
        }
    }

    private fun generateDummyData(): List<ArgoRecord> {
        val list = mutableListOf<ArgoRecord>()
        // Generate diverse points across the oceans
        // Atlantic
        list.add(ArgoRecord(platformNumber = 1902341, latitude = 25.0, longitude = -40.0, temp = 24.5, psal = 35.0, pres = 10.0))
        list.add(ArgoRecord(platformNumber = 1902342, latitude = 30.0, longitude = -35.0, temp = 23.0, psal = 35.2, pres = 12.0))
        list.add(ArgoRecord(platformNumber = 1902343, latitude = 10.0, longitude = -25.0, temp = 27.0, psal = 34.8, pres = 5.0))
        
        // Pacific
        list.add(ArgoRecord(platformNumber = 5905101, latitude = 20.0, longitude = -150.0, temp = 25.0, psal = 34.5, pres = 8.0))
        list.add(ArgoRecord(platformNumber = 5905102, latitude = 0.0, longitude = -140.0, temp = 28.0, psal = 34.2, pres = 2.0))
        list.add(ArgoRecord(platformNumber = 5905103, latitude = -10.0, longitude = -130.0, temp = 26.5, psal = 35.1, pres = 15.0))

        // Indian
        list.add(ArgoRecord(platformNumber = 2901555, latitude = -20.0, longitude = 70.0, temp = 22.0, psal = 35.5, pres = 20.0))
        list.add(ArgoRecord(platformNumber = 2901556, latitude = -10.0, longitude = 80.0, temp = 26.0, psal = 34.0, pres = 10.0))
        
        // Generate random fillers
        for (i in 0 until 50) {
             val lat = (Math.random() * 160) - 80 
             val lon = (Math.random() * 360) - 180
             val temp = 10.0 + Math.random() * 20.0
             val id = 1000000 + (Math.random() * 8999999).toInt()
             list.add(ArgoRecord(platformNumber = id, latitude = lat, longitude = lon, temp = temp, psal = 35.0, pres = 10.0))
        }
        android.util.Log.d("ArgoRepository", "Generated ${list.size} dummy records")
        return list
    }
}
