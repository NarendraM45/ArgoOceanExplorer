package com.example.argooceanexplorer.data.repo

import com.example.argooceanexplorer.data.model.ChatMessage
import com.example.argooceanexplorer.data.model.ChatRole
import com.example.argooceanexplorer.data.model.ChatbotReply
import com.example.argooceanexplorer.data.network.ArgoApi
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

class ChatRepository(private val api: ArgoApi) {

    private var currentSessionId: String? = null

    suspend fun sendMessage(userMessage: String): ChatbotReply = withContext(Dispatchers.IO) {
        val response = api.chatbot(query = userMessage, sessionId = currentSessionId)
        
        if (response.isSuccessful) {
            val dto = response.body() ?: throw Exception("Empty response body")
            
            // Update session ID if present
            if (!dto.sessionId.isNullOrBlank()) {
                currentSessionId = dto.sessionId
            }

            // Extract the answer text, prioritizing 'answer', then 'reply', then fallback
            val text = dto.answer ?: dto.reply ?: "I received your message but couldn't parse the answer."

            val assistantMessage = ChatMessage(
                role = ChatRole.ASSISTANT,
                text = text
            )

            ChatbotReply(
                sessionId = currentSessionId,
                assistantMessage = assistantMessage,
                rawDto = dto
            )
        } else {
            throw Exception("API Error: ${response.code()} ${response.message()}")
        }
    }
    
    fun clearSession() {
        currentSessionId = null
    }
}
