package com.example.argooceanexplorer.data.network

import okhttp3.OkHttpClient
import okhttp3.logging.HttpLoggingInterceptor
import retrofit2.Retrofit
import retrofit2.converter.scalars.ScalarsConverterFactory
import java.util.concurrent.TimeUnit

object RetrofitClient {
    // For Android Emulator, localhost is 10.0.2.2
    private const val BASE_URL = "http://192.168.0.10:8000/"

    private val loggingInterceptor = HttpLoggingInterceptor().apply {
        // BODY level buffers the entire response in memory, causing OOM with large streams.
        // Use HEADERS or BASIC for large data endpoints.
        level = HttpLoggingInterceptor.Level.HEADERS
    }

    private val okHttpClient = OkHttpClient.Builder()
        .addInterceptor(loggingInterceptor)
        .connectTimeout(30, TimeUnit.SECONDS)
        .readTimeout(30, TimeUnit.SECONDS)
        .build()

    private val retrofit = Retrofit.Builder()
        .baseUrl(BASE_URL)
        .client(okHttpClient)
        .addConverterFactory(ScalarsConverterFactory.create())
        .addConverterFactory(retrofit2.converter.gson.GsonConverterFactory.create())
        .build()

    val api: ArgoApi = retrofit.create(ArgoApi::class.java)
}
