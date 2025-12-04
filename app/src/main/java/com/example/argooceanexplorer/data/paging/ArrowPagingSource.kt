package com.example.argooceanexplorer.data.paging

import androidx.paging.PagingSource
import androidx.paging.PagingState
import com.example.argooceanexplorer.data.arrow.ArrowParser
import com.example.argooceanexplorer.data.model.ArgoRecord
import com.example.argooceanexplorer.data.network.ArgoApi
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import okhttp3.ResponseBody
import org.apache.arrow.memory.RootAllocator
import java.io.IOException

class ArrowPagingSource(
    private val api: ArgoApi,
    private val requestParams: Map<String, String> = emptyMap()
) : PagingSource<Int, ArgoRecord>() {

    override suspend fun load(params: LoadParams<Int>): LoadResult<Int, ArgoRecord> {
        return try {
            val response = api.streamArgo(
                minLong = requestParams["min_long"]?.toDoubleOrNull(),
                maxLong = requestParams["max_long"]?.toDoubleOrNull(),
                minLat = requestParams["min_lat"]?.toDoubleOrNull(),
                maxLat = requestParams["max_lat"]?.toDoubleOrNull(),
                minDepth = requestParams["min_depth"]?.toDoubleOrNull(),
                maxDepth = requestParams["max_depth"]?.toDoubleOrNull(),
                startDate = requestParams["start_date"],
                endDate = requestParams["end_date"],
                columns = requestParams["columns"]
            )

            if (!response.isSuccessful) {
                return LoadResult.Error(IOException("Network error: ${response.code()}"))
            }

            val body: ResponseBody = response.body() ?: return LoadResult.Error(IOException("Empty body"))
            val input = body.byteStream()

            val records = mutableListOf<ArgoRecord>()
            // Use IO dispatcher for blocking IO and Arrow parsing
            withContext(Dispatchers.IO) {
                // Use a modest allocator and close it once done
                val allocator = RootAllocator(Long.MAX_VALUE)
                try {
                    // Parse until we have params.loadSize items or stream ends
                    ArrowParser.parseStream(input, allocator) { rec ->
                        if (records.size < params.loadSize) {
                            records.add(rec)
                        }
                    }
                } finally {
                    allocator.close()
                    // close the response body to release connection/streams
                    body.close()
                }
            }

            val nextKey = if (records.isEmpty()) null else (params.key ?: 0) + 1
            LoadResult.Page(data = records, prevKey = null, nextKey = nextKey)
        } catch (e: Exception) {
            LoadResult.Error(e)
        }
    }

    override fun getRefreshKey(state: PagingState<Int, ArgoRecord>): Int? = null
}
