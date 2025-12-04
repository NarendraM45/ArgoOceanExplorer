package com.example.argooceanexplorer

import com.example.argooceanexplorer.data.arrow.ArrowParser
import com.example.argooceanexplorer.data.model.ArgoRecord
import kotlinx.coroutines.runBlocking
import okhttp3.mockwebserver.MockResponse
import okhttp3.mockwebserver.MockWebServer
import okio.Buffer
import org.apache.arrow.memory.RootAllocator
import org.junit.After
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import java.io.InputStream

class ArrowStreamMockTest {

    private lateinit var server: MockWebServer

    @Before
    fun setup() {
        server = MockWebServer()
        server.start()
    }

    @After
    fun teardown() {
        server.shutdown()
    }

    @Test
    fun `parse arrow ipc served by mockwebserver`() {
        // Load sample bytes from resources
        val resource = this.javaClass.getResourceAsStream("/sample_stream.ipc")
        requireNotNull(resource) { "Place sample_stream.ipc in src/test/resources" }
        val bytes = resource.readBytes()
        val buffer = Buffer().write(bytes)

        val response = MockResponse()
            .setResponseCode(200)
            .setBody(buffer)
            .addHeader("Content-Type", "application/octet-stream")

        server.enqueue(response)

        val url = server.url("/arrow_stream")

        // Now test parsing directly from the bytes to ensure ArrowParser works
        val parsed = mutableListOf<ArgoRecord>()
        val allocator = RootAllocator(Long.MAX_VALUE)
        ArrowParser.parseStream(resource, allocator) {
            parsed.add(it)
        }
        allocator.close()

        assertTrue(parsed.isNotEmpty())
    }
}
