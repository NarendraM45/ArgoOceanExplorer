"use client"

import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Lightbulb } from "lucide-react"

interface SuggestedQuestionsProps {
  onQuestionSelect: (question: string) => void
}

const suggestedQuestions = [
  "Show me temperature data for the Pacific Ocean",
  "What are the salinity levels in the Atlantic?",
  "Find ARGO floats near the equator",
  "Compare ocean temperatures from last month",
  "Show me the deepest measurements available",
  "What's the current status of float ARGO_001?",
  "Analyze pH levels in the Southern Ocean",
  "Show me recent data quality issues",
]

export function SuggestedQuestions({ onQuestionSelect }: SuggestedQuestionsProps) {
  return (
    <Card
      className="
        bg-white/[0.05] 
        backdrop-blur-xl 
        border border-white/10 
        shadow-[0_0_30px_rgba(255,255,255,0.05)]
      "
    >
      <CardHeader className="pb-3 border-b border-white/10">
        <CardTitle className="flex items-center text-lg text-white">
          <Lightbulb className="w-4 h-4 mr-2 text-[#00aaff]" />
          Suggested Questions
        </CardTitle>
      </CardHeader>

      <CardContent>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
          {suggestedQuestions.map((question, index) => (
            <Button
              key={index}
              variant="outline"
              className="
                justify-start text-left h-auto p-3
                bg-white/[0.04]
                border border-white/10
                text-white/80
                hover:bg-white/[0.08]
                hover:text-white
                backdrop-blur-xl
              "
              onClick={() => onQuestionSelect(question)}
            >
              <span className="text-sm leading-relaxed">{question}</span>
            </Button>
          ))}
        </div>
      </CardContent>
    </Card>
  )
}
