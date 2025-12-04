package com.example.argooceanexplorer.debug

import android.content.Context
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import mockwebserver3.MockResponse
import mockwebserver3.MockWebServer
import java.nio.charset.StandardCharsets
import java.io.Closeable

class DebugMockServer(private val ctx: Context) : Closeable {
    private var server: MockWebServer? = null

    fun start(onStarted: (baseUrl: String) -> Unit = {}) {
        CoroutineScope(Dispatchers.IO).launch {
            try {
                server = MockWebServer().apply { start() }

                val sampleBody = try {
                    ctx.assets.open("sample_stream.ipc").use { it.readBytes().toString(StandardCharsets.UTF_8) }
                } catch (t: Throwable) {
                    "{\"note\":\"no sample_stream.ipc in assets\"}"
                }

                // enqueue modern-style
                server?.enqueue(MockResponse(code = 200, body = sampleBody))

                onStarted(server?.url("/")?.toString() ?: "http://localhost/")
            } catch (e: Exception) {
                e.printStackTrace()
            }
        }
    }

    override fun close() {
        try {
            server?.close()
        } catch (e: Exception) {
            e.printStackTrace()
        } finally {
            server = null
        }
    }
}
