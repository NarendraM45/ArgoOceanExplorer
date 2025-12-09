package com.example.argooceanexplorer.data.network

import okhttp3.ResponseBody
import retrofit2.Response
import retrofit2.http.GET
import retrofit2.http.Query
import retrofit2.http.Streaming

interface ArgoApi {
    @GET("argo-data-stream")
    @Streaming
    suspend fun streamArgo(
        @Query("min_long") minLong: Double? = null,
        @Query("max_long") maxLong: Double? = null,
        @Query("min_lat") minLat: Double? = null,
        @Query("max_lat") maxLat: Double? = null,
        @Query("min_depth") minDepth: Double? = null,
        @Query("max_depth") maxDepth: Double? = null,
        @Query("start_date") startDate: String? = null,
        @Query("end_date") endDate: String? = null,
        @Query("columns") columns: String? = null,
        @Query("region") region: String? = null,
        @Query("month") month: String? = null
    ): Response<ResponseBody>

    @GET("map_data")
    suspend fun getMapData(
        @Query("region") region: String? = null,
        @Query("month") month: String? = null,
        @Query("start_date") startDate: String? = null,
        @Query("end_date") endDate: String? = null
    ): Response<List<com.example.argooceanexplorer.data.model.ArgoRecord>>

    @GET("chatbot")
    suspend fun chatbot(
        @Query("query") query: String,
        @Query("session_id") sessionId: String? = null
    ): Response<com.example.argooceanexplorer.data.model.ChatbotResponseDto>
}
