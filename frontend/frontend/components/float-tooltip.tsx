"use client"

import { Html } from "@react-three/drei"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { X, Thermometer, Droplets, Activity, Beaker } from "lucide-react"

interface FloatTooltipProps {
  data: {
    id: string
    lat: number
    lon: number
    salinity: number
    temperature: number
    depth: number
    ph: number
    dissolvedOxygen: number
    location: string
  }
  onClose: () => void
}

export function FloatTooltip({ data, onClose }: FloatTooltipProps) {
  return (
    <Html center>
      <Card className="w-80 bg-white/95 backdrop-blur-sm border-blue-200 shadow-xl">
        <CardHeader className="pb-3">
          <div className="flex items-center justify-between">
            <CardTitle className="text-lg font-bold text-blue-900">Float {data.id.split("-")[1]}</CardTitle>
            <Button variant="ghost" size="sm" onClick={onClose} className="h-6 w-6 p-0 hover:bg-blue-100">
              <X className="h-4 w-4" />
            </Button>
          </div>
          <p className="text-sm text-blue-600 font-medium">{data.location}</p>
          <p className="text-xs text-gray-500">
            {data.lat.toFixed(2)}°N, {data.lon.toFixed(2)}°E
          </p>
        </CardHeader>

        <CardContent className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div className="flex items-center space-x-2">
              <Thermometer className="h-4 w-4 text-red-500" />
              <div>
                <p className="text-xs text-gray-500">Temperature</p>
                <p className="font-semibold text-red-600">{data.temperature}°C</p>
              </div>
            </div>

            <div className="flex items-center space-x-2">
              <Droplets className="h-4 w-4 text-blue-500" />
              <div>
                <p className="text-xs text-gray-500">Salinity</p>
                <p className="font-semibold text-blue-600">{data.salinity} PSU</p>
              </div>
            </div>

            <div className="flex items-center space-x-2">
              <Activity className="h-4 w-4 text-green-500" />
              <div>
                <p className="text-xs text-gray-500">Dissolved O₂</p>
                <p className="font-semibold text-green-600">{data.dissolvedOxygen} mg/L</p>
              </div>
            </div>

            <div className="flex items-center space-x-2">
              <Beaker className="h-4 w-4 text-purple-500" />
              <div>
                <p className="text-xs text-gray-500">pH Level</p>
                <p className="font-semibold text-purple-600">{data.ph}</p>
              </div>
            </div>
          </div>

          <div className="pt-2 border-t border-gray-200">
            <div className="flex items-center justify-between text-sm">
              <span className="text-gray-500">Depth:</span>
              <span className="font-semibold text-gray-700">{data.depth}m</span>
            </div>
          </div>
        </CardContent>
      </Card>
    </Html>
  )
}
