"use client"

import type React from "react"

import { useState, useRef } from "react"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { Card, CardContent } from "@/components/ui/card"
import { MapPin, Thermometer, Droplets, Ruler, ZoomIn, ZoomOut, RotateCcw } from "lucide-react"

interface ArgoFloat {
  id: string
  lat: number
  lng: number
  status: "active" | "inactive"
  lastUpdate: string
  temperature: number
  salinity: number
  depth: number
}

interface InteractiveMapProps {
  floats: ArgoFloat[]
  onFloatSelect: (floatId: string) => void
  selectedFloat: string | null
}

export function InteractiveMap({ floats, onFloatSelect, selectedFloat }: InteractiveMapProps) {
  const mapRef = useRef<HTMLDivElement>(null)
  const [zoom, setZoom] = useState(1)
  const [pan, setPan] = useState({ x: 0, y: 0 })
  const [isDragging, setIsDragging] = useState(false)
  const [dragStart, setDragStart] = useState({ x: 0, y: 0 })
  const [hoveredFloat, setHoveredFloat] = useState<string | null>(null)

  // Convert lat/lng to screen coordinates
  const projectCoordinates = (lat: number, lng: number) => {
    const x = ((lng + 180) / 360) * 800 + pan.x
    const y = ((90 - lat) / 180) * 400 + pan.y
    return { x: x * zoom, y: y * zoom }
  }

  const handleMouseDown = (e: React.MouseEvent) => {
    setIsDragging(true)
    setDragStart({ x: e.clientX - pan.x, y: e.clientY - pan.y })
  }

  const handleMouseMove = (e: React.MouseEvent) => {
    if (isDragging) {
      setPan({
        x: e.clientX - dragStart.x,
        y: e.clientY - dragStart.y,
      })
    }
  }

  const handleMouseUp = () => {
    setIsDragging(false)
  }

  const handleZoomIn = () => {
    setZoom((prev) => Math.min(prev * 1.2, 3))
  }

  const handleZoomOut = () => {
    setZoom((prev) => Math.max(prev / 1.2, 0.5))
  }

  const handleReset = () => {
    setZoom(1)
    setPan({ x: 0, y: 0 })
  }

  const selectedFloatData = floats.find((f) => f.id === selectedFloat)

  return (
    <div className="relative">
      {/* Map Controls */}
      <div className="absolute top-4 right-4 z-10 flex flex-col space-y-2">
        <Button variant="outline" size="sm" onClick={handleZoomIn} className="glass-card bg-transparent">
          <ZoomIn className="w-4 h-4" />
        </Button>
        <Button variant="outline" size="sm" onClick={handleZoomOut} className="glass-card bg-transparent">
          <ZoomOut className="w-4 h-4" />
        </Button>
        <Button variant="outline" size="sm" onClick={handleReset} className="glass-card bg-transparent">
          <RotateCcw className="w-4 h-4" />
        </Button>
      </div>

      {/* Map Container */}
      <div
        ref={mapRef}
        className="relative w-full h-96 bg-gradient-to-br from-blue-50 to-blue-100 dark:from-blue-950 dark:to-blue-900 rounded-lg overflow-hidden cursor-move"
        onMouseDown={handleMouseDown}
        onMouseMove={handleMouseMove}
        onMouseUp={handleMouseUp}
        onMouseLeave={handleMouseUp}
      >
        {/* Ocean Background Pattern */}
        <div
          className="absolute inset-0 opacity-20"
          style={{
            backgroundImage: `radial-gradient(circle at 25% 25%, rgba(14, 78, 109, 0.1) 0%, transparent 50%),
                             radial-gradient(circle at 75% 75%, rgba(69, 123, 157, 0.1) 0%, transparent 50%)`,
            transform: `scale(${zoom}) translate(${pan.x}px, ${pan.y}px)`,
          }}
        />

        {/* Grid Lines */}
        <svg
          className="absolute inset-0 w-full h-full pointer-events-none"
          style={{
            transform: `scale(${zoom}) translate(${pan.x}px, ${pan.y}px)`,
          }}
        >
          <defs>
            <pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse">
              <path d="M 40 0 L 0 0 0 40" fill="none" stroke="currentColor" strokeWidth="0.5" opacity="0.1" />
            </pattern>
          </defs>
          <rect width="100%" height="100%" fill="url(#grid)" />
        </svg>

        {/* ARGO Float Markers */}
        {floats.map((float) => {
          const { x, y } = projectCoordinates(float.lat, float.lng)
          const isSelected = selectedFloat === float.id
          const isHovered = hoveredFloat === float.id

          return (
            <div
              key={float.id}
              className={`absolute transform -translate-x-1/2 -translate-y-1/2 cursor-pointer transition-all duration-200 ${
                isSelected || isHovered ? "scale-125 z-20" : "z-10"
              }`}
              style={{ left: x, top: y }}
              onClick={() => onFloatSelect(float.id)}
              onMouseEnter={() => setHoveredFloat(float.id)}
              onMouseLeave={() => setHoveredFloat(null)}
            >
              <div
                className={`w-4 h-4 rounded-full border-2 ${
                  float.status === "active"
                    ? "bg-primary border-primary-foreground shadow-lg shadow-primary/50"
                    : "bg-muted border-muted-foreground"
                } ${isSelected ? "ring-4 ring-accent ring-opacity-50" : ""}`}
              >
                {float.status === "active" && (
                  <div className="absolute inset-0 rounded-full bg-primary animate-ping opacity-75" />
                )}
              </div>

              {/* Tooltip */}
              {(isHovered || isSelected) && (
                <div className="absolute bottom-6 left-1/2 transform -translate-x-1/2 pointer-events-none">
                  <div className="glass-card px-3 py-2 text-xs whitespace-nowrap">
                    <div className="font-medium">{float.id}</div>
                    <div className="text-muted-foreground">
                      {float.lat.toFixed(2)}°, {float.lng.toFixed(2)}°
                    </div>
                  </div>
                </div>
              )}
            </div>
          )
        })}
      </div>

      {/* Selected Float Details */}
      {selectedFloatData && (
        <Card className="glass-card mt-4">
          <CardContent className="p-4">
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center">
                <MapPin className="w-4 h-4 text-primary mr-2" />
                <span className="font-medium">{selectedFloatData.id}</span>
              </div>
              <Badge variant={selectedFloatData.status === "active" ? "default" : "secondary"}>
                {selectedFloatData.status}
              </Badge>
            </div>
            <div className="grid grid-cols-3 gap-4 text-sm">
              <div className="flex items-center">
                <Thermometer className="w-4 h-4 text-accent mr-2" />
                <span>{selectedFloatData.temperature}°C</span>
              </div>
              <div className="flex items-center">
                <Droplets className="w-4 h-4 text-primary mr-2" />
                <span>{selectedFloatData.salinity} PSU</span>
              </div>
              <div className="flex items-center">
                <Ruler className="w-4 h-4 text-muted-foreground mr-2" />
                <span>{selectedFloatData.depth}m</span>
              </div>
            </div>
            <div className="mt-3 text-xs text-muted-foreground">
              Last update: {new Date(selectedFloatData.lastUpdate).toLocaleString()}
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  )
}
