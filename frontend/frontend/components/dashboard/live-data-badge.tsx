"use client"

import { Badge } from "@/components/ui/badge"
import { Wifi } from "lucide-react"

export function LiveDataBadge() {
  return (
    <Badge className="bg-green-500/20 text-green-400 border-green-500/30 animate-pulse">
      <Wifi className="w-3 h-3 mr-1" />
      Live Data
    </Badge>
  )
}
