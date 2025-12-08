"use client"

import { useState, useEffect } from "react"

import { Card, CardContent } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Avatar, AvatarFallback } from "@/components/ui/avatar"
import { User, Bot, Copy, ThumbsUp, ThumbsDown, BarChart3, MapPin } from "lucide-react"

// Recharts
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts"

interface Message {
  id: string
  type: "user" | "assistant"
  content: string
  timestamp: Date
  data?: any
  isLoading?: boolean
}

interface ChatMessageProps {
  message: Message
}

export function ChatMessage({ message }: ChatMessageProps) {
  const [copied, setCopied] = useState(false)
  const [formattedTime, setFormattedTime] = useState<string>("")

  useEffect(() => {
    // Client-only time formatting to avoid hydration mismatch
    const t = new Date(message.timestamp).toLocaleTimeString("en-US", {
      hour: "2-digit",
      minute: "2-digit",
      hour12: true,
    })
    setFormattedTime(t)
  }, [message.timestamp])

  const handleCopy = async () => {
    await navigator.clipboard.writeText(message.content)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  // ================================
  // USER MESSAGE (Right + Neon Bubble)
  // ================================
  if (message.type === "user") {
    return (
      <div className="flex justify-end">
        <div className="flex items-start space-x-3 max-w-2xl">
          <div className="flex-1">
            <Card
              className="bg-gradient-to-br from-[#00aaff]/20 to-[#3a86ff]/20 
                         backdrop-blur-xl border border-white/10 shadow-lg"
            >
              <CardContent className="p-4">
                <p className="text-sm leading-relaxed text-white">
                  {message.content}
                </p>
              </CardContent>
            </Card>

            <p className="text-xs text-white/50 mt-1 text-right">
              {formattedTime}
            </p>
          </div>

          <Avatar className="w-8 h-8">
            <AvatarFallback className="bg-[#00aaff]/20 text-white backdrop-blur-md">
              <User className="w-4 h-4" />
            </AvatarFallback>
          </Avatar>
        </div>
      </div>
    )
  }

  // ================================
  // ASSISTANT MESSAGE (Glassmorphism)
  // ================================
  return (
    <div className="flex justify-start">
      <div className="flex items-start space-x-3 max-w-4xl">
        <Avatar className="w-8 h-8">
          <AvatarFallback className="bg-[#ff006e]/20 text-white backdrop-blur-md">
            <Bot className="w-4 h-4" />
          </AvatarFallback>
        </Avatar>

        <div className="flex-1">
          <Card
            className="bg-white/[0.05] backdrop-blur-xl border border-white/10 
                       shadow-[0_0_30px_rgba(255,255,255,0.05)]"
          >
            <CardContent className="p-4">
              {/* Loading Dots */}
              {message.isLoading ? (
                <div className="flex items-center space-x-2">
                  <div className="flex space-x-1">
                    <div className="w-2 h-2 bg-[#00aaff] rounded-full animate-bounce" />
                    <div
                      className="w-2 h-2 bg-[#00aaff] rounded-full animate-bounce"
                      style={{ animationDelay: "0.1s" }}
                    />
                    <div
                      className="w-2 h-2 bg-[#00aaff] rounded-full animate-bounce"
                      style={{ animationDelay: "0.2s" }}
                    />
                  </div>
                  <span className="text-sm text-white/50">
                    {message.content}
                  </span>
                </div>
              ) : (
                <>
                  <div className="prose prose-sm max-w-none">
                    <p className="text-sm leading-relaxed whitespace-pre-wrap text-white/90">
                      {message.content}
                    </p>
                  </div>

                  {/* Charts + Locations */}
                  {message.data && (
                    <div className="mt-4 space-y-3">
                      {/* Chart */}
                      {message.data.chart && message.data.floats && (
                        <Card className="bg-black/20 backdrop-blur-xl border border-white/10">
                          <CardContent className="p-3">
                            <div className="flex items-center mb-2">
                              <BarChart3 className="w-4 h-4 mr-2 text-[#00aaff]" />
                              <span className="text-sm text-white">
                                Data Visualization
                              </span>
                            </div>

                            <div className="h-48">
                              <ResponsiveContainer width="100%" height="100%">
                                <LineChart data={message.data.floats}>
                                  <CartesianGrid stroke="rgba(255,255,255,0.1)" />
                                  <XAxis dataKey="id" stroke="#888" />
                                  <YAxis stroke="#888" />
                                  <Tooltip />
                                  <Line
                                    type="monotone"
                                    dataKey="temp"
                                    stroke="#00aaff"
                                    strokeWidth={2}
                                  />
                                </LineChart>
                              </ResponsiveContainer>
                            </div>
                          </CardContent>
                        </Card>
                      )}

                      {/* Locations */}
                      {message.data.locations && (
                        <Card className="bg-black/20 backdrop-blur-xl border border-white/10">
                          <CardContent className="p-3">
                            <div className="flex items-center mb-2">
                              <MapPin className="w-4 h-4 mr-2 text-[#ff006e]" />
                              <span className="text-sm text-white">
                                Locations
                              </span>
                            </div>

                            <div className="space-y-1">
                              {message.data.locations.map(
                                (location: any, index: number) => (
                                  <Badge
                                    key={index}
                                    className="bg-white/5 text-white border border-white/10"
                                  >
                                    {location.name}
                                  </Badge>
                                ),
                              )}
                            </div>
                          </CardContent>
                        </Card>
                      )}
                    </div>
                  )}
                </>
              )}
            </CardContent>
          </Card>

          {/* Timestamp + Copy + Like Buttons */}
          <div className="flex items-center justify-between mt-1">
            <p className="text-xs text-white/50">
              {formattedTime}
            </p>

            {!message.isLoading && (
              <div className="flex items-center space-x-1">
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={handleCopy}
                  className="h-6 px-2 text-white/70 hover:text-white"
                >
                  <Copy className="w-3 h-3" />
                  {copied && <span className="ml-1 text-xs">Copied!</span>}
                </Button>

                <Button
                  variant="ghost"
                  size="sm"
                  className="h-6 px-2 text-white/70 hover:text-white"
                >
                  <ThumbsUp className="w-3 h-3" />
                </Button>

                <Button
                  variant="ghost"
                  size="sm"
                  className="h-6 px-2 text-white/70 hover:text-white"
                >
                  <ThumbsDown className="w-3 h-3" />
                </Button>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
