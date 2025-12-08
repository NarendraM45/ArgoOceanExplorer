"use client"

import type React from "react"
import { useState, useRef, useEffect } from "react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Badge } from "@/components/ui/badge"
import { Sidebar } from "@/components/dashboard/sidebar"
import { ChatMessage } from "@/components/chat/chat-message"
import { SuggestedQuestions } from "@/components/chat/suggested-questions"
import { ChatPreview } from "@/components/chat/chat-preview"
import { Send, Sparkles, RotateCcw, Download } from "lucide-react"

interface Message {
  id: string
  type: "user" | "assistant"
  content: string
  timestamp: Date
  data?: any
  isLoading?: boolean
}

export default function ChatPage() {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: "welcome",
      type: "assistant",
      content:
        "Hello! I'm your AI oceanographic assistant. I can help you explore ARGO float data, analyze ocean conditions, and answer questions about marine science. What would you like to know?",
      timestamp: new Date(),
    },
  ])
  const [inputValue, setInputValue] = useState("")
  const [isLoading, setIsLoading] = useState(false)
  const messagesEndRef = useRef<HTMLDivElement>(null)
  const inputRef = useRef<HTMLInputElement>(null)

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" })
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  const handleSendMessage = async (message?: string) => {
    const messageText = message || inputValue.trim()
    if (!messageText || isLoading) return

    const userMessage: Message = {
      id: Date.now().toString(),
      type: "user",
      content: messageText,
      timestamp: new Date(),
    }

    setMessages((prev) => [...prev, userMessage])
    setInputValue("")
    setIsLoading(true)

    const loadingMessage: Message = {
      id: `loading-${Date.now()}`,
      type: "assistant",
      content: "Analyzing oceanographic data...",
      timestamp: new Date(),
      isLoading: true,
    }

    setMessages((prev) => [...prev, loadingMessage])

    try {
      const response = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          message: messageText,
          history: messages.slice(-5),
        }),
      })

      const data = await response.json()

      setMessages((prev) => {
        const filtered = prev.filter((msg) => !msg.isLoading)
        return [
          ...filtered,
          {
            id: Date.now().toString(),
            type: "assistant",
            content: data.response,
            timestamp: new Date(),
            data: data.data,
          },
        ]
      })
    } catch (error) {
      console.error("Chat error:", error)
      setMessages((prev) => {
        const filtered = prev.filter((msg) => !msg.isLoading)
        return [
          ...filtered,
          {
            id: Date.now().toString(),
            type: "assistant",
            content:
              "I apologize, but I'm having trouble accessing the data right now. Please try again later.",
            timestamp: new Date(),
          },
        ]
      })
    } finally {
      setIsLoading(false)
    }
  }

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault()
      handleSendMessage()
    }
  }

  const handleClearChat = () => {
    setMessages([
      {
        id: "welcome",
        type: "assistant",
        content:
          "Hello! I'm your AI oceanographic assistant. I can help you explore ARGO float data, analyze ocean conditions, and answer questions about marine science. What would you like to know?",
        timestamp: new Date(),
      },
    ])
  }

  const handleExportChat = () => {
    const chatData = {
      timestamp: new Date().toISOString(),
      messages: messages.map((msg) => ({
        type: msg.type,
        content: msg.content,
        timestamp: msg.timestamp.toISOString(),
      })),
    }

    const blob = new Blob([JSON.stringify(chatData, null, 2)], { type: "application/json" })
    const url = URL.createObjectURL(blob)
    const a = document.createElement("a")
    a.href = url
    a.download = `ocean-chat-${new Date().toISOString().split("T")[0]}.json`
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
    URL.revokeObjectURL(url)
  }

  return (
    <div className="min-h-screen relative bg-black text-white overflow-hidden">
      {/* FIXED POSITION BLOBS - DO NOT affect layout */}
      <div className="pointer-events-none fixed inset-0 z-0 opacity-[0.09] bg-[url('https://grainy-gradients.vercel.app/noise.svg')] mix-blend-soft-light" />
      <div className="fixed top-0 left-1/2 -translate-x-1/2 w-[900px] h-[900px] bg-[#00aaff]/20 blur-[180px] rounded-full z-0 pointer-events-none" />
      <div className="fixed bottom-[-200px] right-[-150px] w-[600px] h-[600px] bg-[#ff006e]/20 blur-[200px] rounded-full z-0 pointer-events-none" />
      <div className="fixed top-[200px] left-[-200px] w-[500px] h-[500px] bg-[#3a86ff]/20 blur-[200px] rounded-full z-0 pointer-events-none" />

      {/* LAYOUT - lifts above blobs with z-10 */}
      <div className="relative z-10 flex h-screen">
        <Sidebar />

        <div className="flex-1 lg:ml-64 flex flex-col">
          {/* Header */}
          <header className="bg-[#0B0B0C]/70 backdrop-blur-xl border-b border-white/10 sticky top-0 z-40 shadow-[0_0_20px_rgba(0,0,0,0.4)]">
            <div className="flex items-center justify-between px-6 py-4">
              <div className="flex items-center space-x-4">
                <h1 className="text-2xl font-serif font-bold text-white">AI Assistant</h1>

                <Badge className="bg-white/10 text-white border-white/20 backdrop-blur-md">
                  <Sparkles className="w-3 h-3 mr-1 text-white" />
                  AI Powered
                </Badge>
              </div>

              <div className="flex items-center space-x-3">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={handleExportChat}
                  className="border-white/20 bg-white/5 text-white hover:bg-white/15 hover:border-white/40 hover:shadow-[0_0_12px_rgba(255,255,255,0.1)] transition-all duration-300"
                >
                  <Download className="w-4 h-4 mr-2" />
                  Export
                </Button>

                <Button
                  variant="outline"
                  size="sm"
                  onClick={handleClearChat}
                  className="border-white/20 bg-white/5 text-white hover:bg-white/15 hover:border-white/40 hover:shadow-[0_0_12px_rgba(255,255,255,0.1)] transition-all duration-300"
                >
                  <RotateCcw className="w-4 h-4 mr-2" />
                  Clear
                </Button>
              </div>

            </div>
          </header>

          {/* Chat Interface */}
          <div className="flex flex-1 overflow-hidden">
            <div className="flex-1 flex flex-col">
              {/* Messages - scrollable */}
              <div className="flex-1 overflow-y-auto p-6 space-y-4 scrollbar-thin scrollbar-thumb-transparent scrollbar-track-transparent">
                {messages.map((message) => (
                  <ChatMessage key={message.id} message={message} />
                ))}
                <div ref={messagesEndRef} />
              </div>

              {/* Suggested Questions */}
              {messages.length <= 1 && (
                <div className="px-6 pb-4">
                  <SuggestedQuestions onQuestionSelect={handleSendMessage} />
                </div>
              )}

              {/* Input area - FIXED at bottom, never scrolls */}
              <div className="flex-shrink-0 border-t border-white/10 bg-[#0B0B0C]/60 backdrop-blur-xl p-6">
                <div className="flex space-x-4">
                  <div className="flex-1 relative">
                    <Input
                      ref={inputRef}
                      value={inputValue}
                      onChange={(e) => setInputValue(e.target.value)}
                      onKeyPress={handleKeyPress}
                      placeholder="Ask about ocean data, ARGO floats, or marine conditions..."
                      className="pr-12 bg-white/5 text-white placeholder-white/40 border-white/20 backdrop-blur-sm"
                      disabled={isLoading}
                    />

                    <Button
                      size="sm"
                      onClick={() => handleSendMessage()}
                      disabled={!inputValue.trim() || isLoading}
                      className="absolute right-1 top-1 h-8 w-8 p-0 bg-white/10 hover:bg-white/20 text-white"
                    >
                      <Send className="w-4 h-4" />
                    </Button>
                  </div>
                </div>
                <p className="text-xs text-white/40 mt-2">
                  AI can make mistakes. Verify important information with scientific sources.
                </p>
              </div>
            </div>

            {/* Preview Panel */}
            <div className="hidden lg:flex lg:flex-col lg:w-80 border-l border-white/10 bg-black/40 backdrop-blur-xl overflow-hidden">
              <div className="flex-1 overflow-y-auto scrollbar-thin scrollbar-thumb-transparent scrollbar-track-transparent">
                <ChatPreview messages={messages} />
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}