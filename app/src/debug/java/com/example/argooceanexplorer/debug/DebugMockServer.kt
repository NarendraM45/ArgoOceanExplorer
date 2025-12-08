package com.example.argooceanexplorer.debug

import android.content.Context
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import okhttp3.mockwebserver.MockResponse
import okhttp3.mockwebserver.MockWebServer
import java.nio.charset.StandardCharsets
import java.io.Closeable
import okio.Buffer // Import Buffer for safe body handling

class DebugMockServer(private val ctx: Context) : Closeable {
    private var server: MockWebServer? = null

    fun start(onStarted: (baseUrl: String) -> Unit = {}) {
        CoroutineScope(Dispatchers.IO).launch {
            try {
                server = MockWebServer().apply { start() }

                val sampleBody = try {
                    ctx.assets.open("sample_stream.ipc").use {
                        it.readBytes() // Keep as raw bytes
                    }
                } catch (t: Throwable) {
                    "{\"note\":\"no sample_stream.ipc in assets\"}".toByteArray(StandardCharsets.UTF_8)
                }

                // FIX: Use builder methods (.setResponseCode, .setBody) instead of constructor params
                val response = MockResponse()
                    .setResponseCode(200)
                    .setBody(Buffer().write(sampleBody))
                    .addHeader("Content-Type", "application/vnd.apache.arrow.stream")

                server?.enqueue(response)

                onStarted(server?.url("/")?.toString() ?: "http://localhost/")
            } catch (e: Exception) {
                e.printStackTrace()
            }
        }
    }

    override fun close() {
        try {
            server?.shutdown() // Shutdown is preferred over close() for MockWebServer
        } catch (e: Exception) {
            e.printStackTrace()
        } finally {
            server = null
        }
    }
}