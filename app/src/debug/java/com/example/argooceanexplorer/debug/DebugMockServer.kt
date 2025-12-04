package com.example.argooceanexplorer.debug

import android.content.Context
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import mockwebserver3.MockResponse
import mockwebserver3.MockWebServer
import java.nio.charset.StandardCharsets
import java.io.Closeable

/**
 * Debug-only MockWebServer helper.
 * Keep this file inside debug source set: app/src/debug/...
 */
class DebugMockServer(private val ctx: Context) : Closeable {
    private var server: MockWebServer? = null

    fun start(onStarted: (baseUrl: String) -> Unit = {}) {
        // Start on IO to avoid NetworkOnMainThreadException
        CoroutineScope(Dispatchers.IO).launch {
            try {
                server = MockWebServer().also { it.start() }

                val sampleBody = try {
                    ctx.assets.open("sample_stream.ipc").use { ins ->
                        ins.readBytes().toString(StandardCharsets.UTF_8)
                    }
                } catch (t: Throwable) {
                    // asset missing -> fallback minimal json
                    "{\"note\":\"no sample_stream.ipc in assets\"}"
                }

                server?.enqueue(MockResponse(code = 200, body = sampleBody))

                val url = server?.url("/")?.toString() ?: "http://localhost/"
                onStarted(url)
            } catch (e: Exception) {
                e.printStackTrace()
            }
        }
    }

    override fun close() {
        // Use close() which is safe across versions (MockWebServer implements Closeable)
        try {
            server?.close()
        } catch (e: Exception) {
            e.printStackTrace()
        } finally {
            server = null
        }
    }

    // old convenience name (optional)
    fun shutdownSafely() {
        close()
    }
}
