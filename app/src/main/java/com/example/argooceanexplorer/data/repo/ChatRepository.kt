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

            // Extract the answer text, prioritizing 'answer', then 'reply', then 'result'
            var text = dto.answer ?: dto.reply

            if (text.isNullOrBlank()) {
                 text = when (val res = dto.result) {
                     is String -> res
                     is Map<*, *> -> {
                         // Check if this is the "nearest float" structure
                         // Structure: {row=[[lat, lon, pres, temp, psal, time, dist]], distance=val}
                         val rowList = res["row"] as? List<*>
                         
                         if (rowList != null && rowList.isNotEmpty()) {
                             val innerList = rowList[0] as? List<*>
                             if (innerList != null && innerList.size >= 6) {
                                 // Extract values (safely)
                                 val lat = innerList[0]?.toString()?.take(7) ?: "?"
                                 val lon = innerList[1]?.toString()?.take(7) ?: "?"
                                 val press = innerList[2]?.toString()?.take(6) ?: "?"
                                 val temp = innerList[3]?.toString()?.take(5) ?: "?"
                                 val psal = innerList[4]?.toString()?.take(5) ?: "?"
                                 val time = innerList[5]?.toString() ?: "?"
                                 val dist = res["distance"]?.toString()?.take(6) ?: "?"

                                 """
                                 Found a float nearby!
                                 
                                 📍 Coordinates: $lat, $lon
                                 📏 Distance: $dist km
                                 🌡️ Temp: $temp °C
                                 💧 Salinity: $psal psu
                                 🌊 Pressure: $press dbar
                                 📅 Time: $time
                                 """.trimIndent()
                             } else {
                                 res.toString()
                             }
                         } else {
                             res.toString()
                         }
                     }
                     null -> null
                     else -> res.toString()
                 }
            }

            if (text.isNullOrBlank()) {
                text = "I received your message but couldn't parse the answer."
            }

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
