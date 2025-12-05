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

    suspend fun getMapData(region: String?, month: String?): List<ArgoRecord> {
        return kotlinx.coroutines.withContext(kotlinx.coroutines.Dispatchers.IO) {
            val response = api.streamArgo(
                region = region,
                month = month
                // You can add other defaults here if needed, e.g. columns="LATITUDE,LONGITUDE" to save bandwidth
            )

            if (!response.isSuccessful) {
                throw java.io.IOException("Network error: ${response.code()}")
            }

            val body = response.body() ?: throw java.io.IOException("Empty body")
            val input = body.byteStream()
            val records = mutableListOf<ArgoRecord>()

            val allocator = org.apache.arrow.memory.RootAllocator(Long.MAX_VALUE)
            try {
                com.example.argooceanexplorer.data.arrow.ArrowParser.parseStream(input, allocator) { rec ->
                    records.add(rec)
                }
            } catch (e: Exception) {
                e.printStackTrace()
            } finally {
                try { allocator.close() } catch (e: Exception) { e.printStackTrace() }
                body.close()
            }
            records
        }
    }
}
