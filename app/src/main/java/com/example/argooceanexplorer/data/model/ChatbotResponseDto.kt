package com.example.argooceanexplorer.data.model

import com.google.gson.annotations.SerializedName

/**
 * Flexible DTO to capture the response from /chatbot.
 * Designed to handle various modes (raw, analysis, summary, general).
 */
data class ChatbotResponseDto(
    @SerializedName("session_id")
    val sessionId: String? = null,

    @SerializedName("mode")
    val mode: String? = null,

    // General text answer
    @SerializedName("answer")
    val answer: String? = null,

    // Sometimes the answer might be in 'reply' or other fields depending on the mode
    @SerializedName("reply")
    val reply: String? = null,

    // Nested analysis/summary objects (if needed in future)
    @SerializedName("analysis")
    val analysis: Any? = null,

    @SerializedName("summary")
    val summary: Any? = null,

    // Backend often returns "result" for general/closest/summary modes
    @SerializedName("result")
    val result: Any? = null
)

// Domain Models

enum class ChatRole {
    USER, ASSISTANT, SYSTEM
}

data class ChatMessage(
    val role: ChatRole,
    val text: String,
    val timestamp: Long = System.currentTimeMillis()
)

data class ChatbotReply(
    val sessionId: String?,
    val assistantMessage: ChatMessage,
    val rawDto: ChatbotResponseDto
)
