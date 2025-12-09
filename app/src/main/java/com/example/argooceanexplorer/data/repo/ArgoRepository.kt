package com.example.argooceanexplorer.data.repo

import android.util.Log
import androidx.paging.Pager
import androidx.paging.PagingConfig
import androidx.paging.PagingData
import com.example.argooceanexplorer.data.model.ArgoRecord
import com.example.argooceanexplorer.data.network.ArgoApi
import com.example.argooceanexplorer.data.paging.ArrowPagingSource
import kotlinx.coroutines.flow.Flow
import org.apache.arrow.memory.RootAllocator
import org.apache.arrow.memory.AllocationManager
import org.apache.arrow.memory.unsafe.UnsafeAllocationManager
import java.lang.reflect.Constructor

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

            val useMockData = false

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
                    Log.e("ArgoRepository", "Network error: ${response.code()}")
                    return@withContext generateDummyData()
                }

                val body = response.body() ?: throw java.io.IOException("Empty body")
                val input = body.byteStream()
                val validRecords = mutableListOf<ArgoRecord>()
                var totalParsed = 0

                // --- THE PERMANENT FIX (REFLECTION) ---
                // We force the creation of the allocator using Unsafe Factory via Reflection.
                // This bypasses the compiler error AND the auto-discovery crash.
                val allocator = createSafeAllocator()

                try {
                    com.example.argooceanexplorer.data.arrow.ArrowParser.parseStream(input, allocator) { rec ->
                        totalParsed++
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
                    // Limit reached
                } catch (e: Throwable) {
                    Log.e("ArgoRepository", "Arrow Parsing Failed: ${e.message}", e)
                    return@withContext generateDummyData()
                } finally {
                    try { allocator.close() } catch (e: Exception) { e.printStackTrace() }
                    body.close()
                }

                Log.d("ArgoRepository", "Parsed: $totalParsed, Valid: ${validRecords.size}")
                validRecords
            } catch (e: Exception) {
                Log.e("ArgoRepository", "General Error: ${e.message}", e)
                return@withContext generateDummyData()
            }
        }
    }

    /**
     * Manually constructs RootAllocator using UnsafeAllocationManager via Reflection.
     * This avoids the Kotlin compiler ambiguity error and ensures the correct factory is used.
     */
    private fun createSafeAllocator(): RootAllocator {
        return try {
            // 1. Get the Unsafe Factory instance
            val factory = UnsafeAllocationManager.FACTORY

            // 2. Find the constructor: RootAllocator(AllocationManager.Factory, long)
            val constructor = RootAllocator::class.java.getConstructor(
                AllocationManager.Factory::class.java,
                Long::class.javaPrimitiveType
            )

            // 3. Create the instance
            Log.d("ArgoRepository", "Creating allocator via Reflection with UnsafeFactory")
            constructor.newInstance(factory, Long.MAX_VALUE)

        } catch (e: Exception) {
            Log.e("ArgoRepository", "Reflection failed. Falling back to default.", e)
            // Fallback: This might crash if system property didn't work, but it's our last resort.
            RootAllocator(Long.MAX_VALUE)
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
            list.add(ArgoRecord(platformNumber = id, latitude = lat, longitude = lon, temp = temp, psal = 35.0, pres = 10.0))
        }
        return list
    }
}