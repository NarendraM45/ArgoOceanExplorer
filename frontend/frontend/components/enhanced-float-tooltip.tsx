"use client"

import { Html } from "@react-three/drei"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { Progress } from "@/components/ui/progress"
import { X, Thermometer, Droplets, Activity, Beaker, Waves, Navigation, Eye, Leaf } from "lucide-react"
import type { OceanographicData } from "@/lib/oceanographic-data"

interface EnhancedFloatTooltipProps {
  data: OceanographicData
  onClose: () => void
}

export function EnhancedFloatTooltip({ data, onClose }: EnhancedFloatTooltipProps) {
  const getQualityStatus = (value: number, min: number, max: number) => {
    const normalized = (value - min) / (max - min)
    if (normalized < 0.3) return { status: "Poor", color: "bg-red-500" }
    if (normalized < 0.7) return { status: "Good", color: "bg-yellow-500" }
    return { status: "Excellent", color: "bg-green-500" }
  }

  const oxygenStatus = getQualityStatus(data.dissolvedOxygen, 4, 8)
  const phStatus = getQualityStatus(data.ph, 7, 8.5)
  const tempStatus = getQualityStatus(data.temperature, 20, 35)

  return (
    <Html center>
      <Card className="w-96 bg-white/95 backdrop-blur-sm border-blue-200 shadow-2xl">
        <CardHeader className="pb-3">
          <div className="flex items-center justify-between">
            <div>
              <CardTitle className="text-xl font-bold text-blue-900">Float {data.id.split("-")[1]}</CardTitle>
              <p className="text-sm text-blue-600 font-medium">{data.location}</p>
            </div>
            <Button variant="ghost" size="sm" onClick={onClose} className="h-8 w-8 p-0 hover:bg-blue-100">
              <X className="h-4 w-4" />
            </Button>
          </div>
          <div className="flex items-center justify-between text-xs text-gray-500">
            <span>
              {data.lat.toFixed(2)}°N, {data.lon.toFixed(2)}°E
            </span>
            <span>Depth: {data.depth}m</span>
          </div>
        </CardHeader>

        <CardContent className="space-y-6">
          {/* Primary Parameters */}
          <div className="grid grid-cols-2 gap-4">
            <div className="flex items-center space-x-3">
              <Thermometer className="h-5 w-5 text-red-500" />
              <div className="flex-1">
                <div className="flex items-center justify-between">
                  <p className="text-xs text-gray-500">Temperature</p>
                  <Badge variant="outline" className={tempStatus.color}>
                    {tempStatus.status}
                  </Badge>
                </div>
                <p className="font-bold text-red-600 text-lg">{data.temperature}°C</p>
                <Progress value={((data.temperature - 20) / 15) * 100} className="h-1 mt-1" />
              </div>
            </div>

            <div className="flex items-center space-x-3">
              <Droplets className="h-5 w-5 text-blue-500" />
              <div className="flex-1">
                <p className="text-xs text-gray-500">Salinity</p>
                <p className="font-bold text-blue-600 text-lg">{data.salinity} PSU</p>
                <Progress value={((data.salinity - 30) / 6) * 100} className="h-1 mt-1" />
              </div>
            </div>

            <div className="flex items-center space-x-3">
              <Activity className="h-5 w-5 text-green-500" />
              <div className="flex-1">
                <div className="flex items-center justify-between">
                  <p className="text-xs text-gray-500">Dissolved O₂</p>
                  <Badge variant="outline" className={oxygenStatus.color}>
                    {oxygenStatus.status}
                  </Badge>
                </div>
                <p className="font-bold text-green-600 text-lg">{data.dissolvedOxygen} mg/L</p>
                <Progress value={((data.dissolvedOxygen - 4) / 4) * 100} className="h-1 mt-1" />
              </div>
            </div>

            <div className="flex items-center space-x-3">
              <Beaker className="h-5 w-5 text-purple-500" />
              <div className="flex-1">
                <div className="flex items-center justify-between">
                  <p className="text-xs text-gray-500">pH Level</p>
                  <Badge variant="outline" className={phStatus.color}>
                    {phStatus.status}
                  </Badge>
                </div>
                <p className="font-bold text-purple-600 text-lg">{data.ph}</p>
                <Progress value={((data.ph - 7) / 1.5) * 100} className="h-1 mt-1" />
              </div>
            </div>
          </div>

          {/* Secondary Parameters */}
          <div className="pt-4 border-t border-gray-200">
            <h4 className="font-semibold text-gray-700 mb-3">Environmental Conditions</h4>
            <div className="grid grid-cols-2 gap-4 text-sm">
              <div className="flex items-center space-x-2">
                <Leaf className="h-4 w-4 text-green-600" />
                <div>
                  <p className="text-gray-500">Chlorophyll</p>
                  <p className="font-semibold">{data.chlorophyll} mg/m³</p>
                </div>
              </div>

              <div className="flex items-center space-x-2">
                <Eye className="h-4 w-4 text-amber-600" />
                <div>
                  <p className="text-gray-500">Turbidity</p>
                  <p className="font-semibold">{data.turbidity} NTU</p>
                </div>
              </div>

              <div className="flex items-center space-x-2">
                <Navigation className="h-4 w-4 text-indigo-600" />
                <div>
                  <p className="text-gray-500">Current</p>
                  <p className="font-semibold">{data.currentSpeed} m/s</p>
                  <p className="text-xs text-gray-400">{data.currentDirection}°</p>
                </div>
              </div>

              <div className="flex items-center space-x-2">
                <Waves className="h-4 w-4 text-cyan-600" />
                <div>
                  <p className="text-gray-500">Wave Height</p>
                  <p className="font-semibold">{data.waveHeight} m</p>
                </div>
              </div>
            </div>
          </div>

          {/* Timestamp */}
          <div className="pt-2 border-t border-gray-100">
            <p className="text-xs text-gray-400">Last updated: {new Date(data.timestamp).toLocaleString()}</p>
          </div>
        </CardContent>
      </Card>
    </Html>
  )
}
