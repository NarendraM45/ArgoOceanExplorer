package com.example.argooceanexplorer.data.model

import kotlin.random.Random

object DummyData {
    fun generateArgoRecords(count: Int = 20): List<ArgoRecord> {
        return List(count) { id ->
            ArgoRecord(
                platformNumber = 5900000 + Random.nextInt(1000, 9999),
                latitude = Random.nextDouble(-60.0, 60.0),
                longitude = Random.nextDouble(-180.0, 180.0),
                timeUs = System.currentTimeMillis() - Random.nextLong(0, 86400000),
                temp = Random.nextDouble(0.0, 30.0),
                psal = Random.nextDouble(32.0, 37.0),
                pres = Random.nextDouble(0.0, 2000.0)
            )
        }
    }

    val sampleChatMessages = listOf(
        ChatMessage(ChatRole.ASSISTANT, "Hello! How can I help you explore the ocean today?"),
        ChatMessage(ChatRole.USER, "Show me recent float positions near Hawaii."),
        ChatMessage(ChatRole.ASSISTANT, "I found 12 floats near Hawaii reporting data within the last 24 hours.")
    )
}
