"use client"

import { useState } from "react"
import { Card, CardContent } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { ZoomIn, Navigation, Eye, Play, Pause, Home, Map } from "lucide-react"

interface SceneUIProps {
  onAutoRotateToggle: (enabled: boolean) => void
  onResetCamera: () => void
  onFocusFloat: (floatId: string) => void
  floatCount: number
}

export function SceneUI({ onAutoRotateToggle, onResetCamera, onFocusFloat, floatCount }: SceneUIProps) {
  const [autoRotate, setAutoRotate] = useState(false)
  const [showControls, setShowControls] = useState(true)

  const handleAutoRotateToggle = () => {
    const newState = !autoRotate
    setAutoRotate(newState)
    onAutoRotateToggle(newState)
  }

  return (
    <>
      {/* Main Control Panel */}
      <div className="absolute top-4 left-4 z-10">
        <Card className="bg-white/90 backdrop-blur-sm border-blue-200 shadow-lg">
          <CardContent className="p-4">
            <div className="flex items-center space-x-2 mb-3">
              <Map className="h-5 w-5 text-blue-600" />
              <h3 className="font-semibold text-blue-900">Ocean Explorer</h3>
            </div>

            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-sm text-gray-600">Active Floats</span>
                <Badge variant="secondary">{floatCount}</Badge>
              </div>

              <div className="flex space-x-2">
                <Button
                  size="sm"
                  variant={autoRotate ? "default" : "outline"}
                  onClick={handleAutoRotateToggle}
                  className="flex-1"
                >
                  {autoRotate ? <Pause className="h-4 w-4 mr-1" /> : <Play className="h-4 w-4 mr-1" />}
                  {autoRotate ? "Pause" : "Auto"}
                </Button>

                <Button size="sm" variant="outline" onClick={onResetCamera}>
                  <Home className="h-4 w-4" />
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Camera Instructions */}
      <div className="absolute bottom-4 left-4 z-10">
        <Card className="bg-black/70 backdrop-blur-sm border-gray-600">
          <CardContent className="p-3">
            <div className="text-white text-xs space-y-1">
              <div className="flex items-center space-x-2">
                <Navigation className="h-3 w-3" />
                <span>Click + Drag to rotate</span>
              </div>
              <div className="flex items-center space-x-2">
                <ZoomIn className="h-3 w-3" />
                <span>Scroll to zoom</span>
              </div>
              <div className="flex items-center space-x-2">
                <Eye className="h-3 w-3" />
                <span>Click floats for data</span>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Region Info */}
      <div className="absolute top-4 right-4 z-10">
        <Card className="bg-white/90 backdrop-blur-sm border-blue-200 shadow-lg">
          <CardContent className="p-4">
            <div className="text-center">
              <h3 className="font-bold text-blue-900 mb-1">Indian Ocean</h3>
              <p className="text-sm text-blue-600">Bay of Bengal Region</p>
              <div className="mt-2 text-xs text-gray-500">
                <p>Lat: 25°N to -30°S</p>
                <p>Lon: 40°E to 100°E</p>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Performance Stats */}
      <div className="absolute bottom-4 right-4 z-10">
        <Card className="bg-black/70 backdrop-blur-sm border-gray-600">
          <CardContent className="p-2">
            <div className="text-white text-xs">
              <div className="flex items-center space-x-2">
                <div className="w-2 h-2 bg-green-400 rounded-full animate-pulse"></div>
                <span>Real-time Data</span>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    </>
  )
}
