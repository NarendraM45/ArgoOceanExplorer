"use client"

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Eye, MapPin, BarChart3, Download } from "lucide-react"

interface Message {
  id: string
  type: "user" | "assistant"
  content: string
  timestamp: Date
  data?: any
  isLoading?: boolean
}

interface ChatPreviewProps {
  messages: Message[]
}

export function ChatPreview({ messages }: ChatPreviewProps) {
  const lastAssistantMessage = messages.filter(
    (msg) => msg.type === "assistant" && !msg.isLoading
  ).slice(-1)[0]

  const hasData = lastAssistantMessage?.data

  return (
    <div className="h-full flex flex-col 
      bg-white/[0.03] backdrop-blur-xl 
      border-l border-white/10 
      text-white"
    >
      {/* Header */}
      <div className="p-4 border-b border-white/10">
        <h3 className="font-medium flex items-center text-white">
          <Eye className="w-4 h-4 mr-2 text-[#00aaff]" />
          Preview
        </h3>
      </div>

      {/* Content */}
      <div className="flex-1 p-4 space-y-4 
        overflow-y-auto 
        scrollbar-thin scrollbar-thumb-white/20 scrollbar-track-transparent"
      >
        {hasData ? (
          <>
            {/* Data Summary */}
            <Card
              className="
                bg-white/[0.05] backdrop-blur-xl 
                border border-white/10 
                shadow-[0_0_20px_rgba(255,255,255,0.04)]
              "
            >
              <CardHeader className="pb-2 border-b border-white/10">
                <CardTitle className="text-sm text-white">Data Summary</CardTitle>
              </CardHeader>
              <CardContent className="space-y-2 text-white/80">
                {lastAssistantMessage.data.floats && (
                  <div className="flex items-center justify-between text-xs">
                    <span>ARGO Floats:</span>
                    <Badge
                      variant="secondary"
                      className="bg-white/10 text-white border border-white/20"
                    >
                      {lastAssistantMessage.data.floats.length}
                    </Badge>
                  </div>
                )}
                {lastAssistantMessage.data.region && (
                  <div className="flex items-center justify-between text-xs">
                    <span>Region:</span>
                    <Badge
                      variant="secondary"
                      className="bg-white/10 text-white border border-white/20"
                    >
                      {lastAssistantMessage.data.region}
                    </Badge>
                  </div>
                )}
                {lastAssistantMessage.data.parameter && (
                  <div className="flex items-center justify-between text-xs">
                    <span>Parameter:</span>
                    <Badge
                      variant="secondary"
                      className="bg-white/10 text-white border border-white/20"
                    >
                      {lastAssistantMessage.data.parameter}
                    </Badge>
                  </div>
                )}
              </CardContent>
            </Card>

            {/* Quick Actions */}
            <Card
              className="
                bg-white/[0.05] backdrop-blur-xl 
                border border-white/10 
                shadow-[0_0_20px_rgba(255,255,255,0.04)]
              "
            >
              <CardHeader className="pb-2 border-b border-white/10">
                <CardTitle className="text-sm text-white">Quick Actions</CardTitle>
              </CardHeader>
              <CardContent className="space-y-2">
                <Button
                  variant="outline"
                  size="sm"
                  className="
                    w-full justify-start bg-white/[0.04] 
                    border border-white/10 text-white/80
                    hover:bg-white/[0.08] hover:text-white backdrop-blur-xl
                  "
                >
                  <MapPin className="w-3 h-3 mr-2 text-[#00aaff]" />
                  View on Map
                </Button>

                <Button
                  variant="outline"
                  size="sm"
                  className="
                    w-full justify-start bg-white/[0.04] 
                    border border-white/10 text-white/80
                    hover:bg-white/[0.08] hover:text-white backdrop-blur-xl
                  "
                >
                  <BarChart3 className="w-3 h-3 mr-2 text-[#00aaff]" />
                  Create Chart
                </Button>

                <Button
                  variant="outline"
                  size="sm"
                  className="
                    w-full justify-start bg-white/[0.04] 
                    border border-white/10 text-white/80
                    hover:bg-white/[0.08] hover:text-white backdrop-blur-xl
                  "
                >
                  <Download className="w-3 h-3 mr-2 text-[#00aaff]" />
                  Export Data
                </Button>
              </CardContent>
            </Card>

            {/* Mini Map Preview */}
            {lastAssistantMessage.data.locations && (
              <Card
                className="
                  bg-white/[0.05] backdrop-blur-xl 
                  border border-white/10 
                  shadow-[0_0_20px_rgba(255,255,255,0.04)]
                "
              >
                <CardHeader className="pb-2 border-b border-white/10">
                  <CardTitle className="text-sm text-white">
                    Location Preview
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div
                    className="
                      h-32 rounded overflow-hidden
                      bg-gradient-to-br from-blue-900/40 to-blue-700/40
                    "
                  >
                    {lastAssistantMessage.data.locations.map(
                      (location: any, index: number) => (
                        <div
                          key={index}
                          className="absolute w-2 h-2 bg-[#00aaff] rounded-full opacity-80"
                          style={{
                            left: `${Math.random() * 80 + 10}%`,
                            top: `${Math.random() * 60 + 20}%`,
                          }}
                        />
                      )
                    )}
                  </div>
                </CardContent>
              </Card>
            )}
          </>
        ) : (
          <div className="flex-1 flex items-center justify-center text-center text-white/60">
            <div>
              <Eye className="w-8 h-8 mx-auto mb-2 opacity-40" />
              <p className="text-sm">Ask a question to see data preview</p>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
