"use client"

import { useState, useEffect, useRef, useCallback, useMemo, memo } from "react"
import MapGL, {
  Marker,
  NavigationControl,
  GeolocateControl,
  Source,
  Layer
} from "react-map-gl/maplibre"
import "maplibre-gl/dist/maplibre-gl.css"
import {
  Settings,
  Thermometer,
  Droplets,
  Weight,
  Gauge,
  MapPin,
  RotateCw,
  Clock,
  Globe,
  Tag,
  AlertTriangle,
  CheckCircle,
  AlertCircle,
  Info,
  RefreshCw,
  Crosshair,
  Loader,
  X
} from "lucide-react"

// ============================================================================
// PRODUCTION CONFIG - Replace endpoint when your backend is ready
// ============================================================================

const CONFIG = {
  USE_DUMMY_DATA: true,
  API_ENDPOINT: "https://your-api-domain.com/api/argo-floats",
  SCAN_ENDPOINT: "https://your-api-domain.com/api/scan-location",
  API_TIMEOUT: 30000,
  REFRESH_INTERVAL: 5 * 60 * 1000,
  MAX_VISIBLE_MARKERS: 1500,
  DATA_CHUNK_SIZE: 500,
}

// ============================================================================
// DUMMY DATA
// ============================================================================

const generateDummyFloats = (count: number = 100) => {
  const regions = [
    { name: "Indian Ocean", lat: [20, 35], lng: [50, 75] },
    { name: "Atlantic", lat: [30, 45], lng: [-20, 40] },
    { name: "Southern", lat: [-60, -30], lng: [0, 180] }
  ]

  return Array.from({ length: count }, (_, i) => {
    const region = regions[Math.floor(Math.random() * regions.length)]
    const lat = Math.random() * (region.lat[1] - region.lat[0]) + region.lat[0]
    const lng = Math.random() * (region.lng[1] - region.lng[0]) + region.lng[0]

    return {
      PLATFORM_NUMBER: 3900000 + i,
      LATITUDE: parseFloat(lat.toFixed(4)),
      LONGITUDE: parseFloat(lng.toFixed(4)),
      TEMP: parseFloat((Math.random() * 25 - 2).toFixed(2)),
      PSAL: parseFloat((30 + Math.random() * 9).toFixed(2)),
      PRES: parseFloat((Math.random() * 5000).toFixed(0)),
      CYCLE_NUMBER: Math.floor(Math.random() * 100),
      TIME: new Date(Date.now() - Math.random() * 30 * 24 * 60 * 60 * 1000).toISOString(),
      POSITION_QC: Math.random() > 0.2 ? 1 : 3,
      PRES_QC: Math.random() > 0.2 ? 1 : 3,
      PSAL_QC: Math.random() > 0.2 ? 1 : 3,
      TEMP_QC: Math.random() > 0.2 ? 1 : 3,
      TIME_QC: 1
    }
  })
}

// ============================================================================
// API FETCHING
// ============================================================================

interface FetchOptions {
  timeout?: number
  headers?: Record<string, string>
}

async function fetchArgoFloatsFromAPI(
  endpoint: string,
  options: FetchOptions = {}
): Promise<any[]> {
  const { timeout = CONFIG.API_TIMEOUT, headers = {} } = options
  const controller = new AbortController()
  const timeoutId = setTimeout(() => controller.abort(), timeout)

  try {
    console.log("Fetching from API:", endpoint)
    const response = await fetch(endpoint, {
      method: "GET",
      headers: { "Content-Type": "application/json", ...headers },
      signal: controller.signal
    })

    clearTimeout(timeoutId)

    if (!response.ok) {
      throw new Error(`HTTP ${response.status}: ${response.statusText}`)
    }

    const jsonData = await response.json()
    const floatData = Array.isArray(jsonData) ? jsonData : jsonData.data || jsonData.floats || []

    if (!Array.isArray(floatData)) {
      throw new Error("Invalid API response format")
    }

    console.log(`Fetched ${floatData.length} floats from API`)
    return floatData
  } catch (error) {
    clearTimeout(timeoutId)
    const msg = error instanceof Error ? error.message : String(error)
    console.error("API Error:", msg)
    throw new Error(msg)
  }
}

async function getFloatData(useDummy: boolean) {
  if (useDummy) {
    console.log("Using dummy data (testing mode)")
    return new Promise<any[]>(resolve => {
      setTimeout(() => resolve(generateDummyFloats(100)), 500)
    })
  }
  return fetchArgoFloatsFromAPI(CONFIG.API_ENDPOINT)
}

// ============================================================================
// SCAN LOCATION FUNCTION
// ============================================================================

interface ScanLocationResult {
  temperature: number
  salinity: number
  density: number
  pressure: number
  timestamp: string
  nearbyFloats: FloatData[]
}

async function scanLocation(
  lat: number,
  lng: number,
  floatData: FloatData[]
): Promise<ScanLocationResult> {
  if (CONFIG.USE_DUMMY_DATA) {
    // Simulate API delay
    await new Promise(resolve => setTimeout(resolve, 2000))

    // Generate realistic data based on latitude
    const baseTemp = 15 + 8 * Math.sin((2 * Math.PI * lat) / 180)
    const temp = baseTemp + (Math.random() - 0.5) * 5
    const salinity = 34.5 + (Math.random() - 0.5) * 2

    // Find 5 nearest floats
    const nearby = floatData
      .map(f => ({
        ...f,
        distance: Math.sqrt(
          Math.pow(f.position.lat - lat, 2) + Math.pow(f.position.lng - lng, 2)
        )
      }))
      .sort((a, b) => a.distance - b.distance)
      .slice(0, 5)
      .map(({ distance, ...f }) => f)

    return {
      temperature: parseFloat(temp.toFixed(2)),
      salinity: parseFloat(salinity.toFixed(2)),
      density: parseFloat((1.025 + salinity * 0.0008 - temp * 0.0002).toFixed(3)),
      pressure: Math.floor(Math.random() * 5000),
      timestamp: new Date().toISOString(),
      nearbyFloats: nearby
    }
  }

  try {
    const response = await fetch(CONFIG.SCAN_ENDPOINT, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ latitude: lat, longitude: lng }),
      signal: AbortSignal.timeout(CONFIG.API_TIMEOUT)
    })

    if (!response.ok) throw new Error(`HTTP ${response.status}`)

    const data = await response.json()
    return {
      temperature: data.temperature,
      salinity: data.salinity,
      density: data.density,
      pressure: data.pressure,
      timestamp: new Date().toISOString(),
      nearbyFloats: data.nearbyFloats || []
    }
  } catch (error) {
    console.error("Scan error:", error)
    throw new Error("Failed to scan location")
  }
}

// ============================================================================
// SCAN ANIMATION COMPONENT
// ============================================================================

const ScanAnimation = memo(() => {
  return (
    <div className="absolute pointer-events-none" style={{ left: 0, top: 0 }}>
      <svg
        width="200"
        height="200"
        viewBox="0 0 200 200"
        style={{
          position: "absolute",
          left: "-100px",
          top: "-100px",
          animation: "spin 2s linear infinite"
        }}
      >
        <style>{`
          @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
          }
          @keyframes pulse-ring {
            0% { 
              r: 10;
              opacity: 1;
            }
            100% { 
              r: 100;
              opacity: 0;
            }
          }
        `}</style>

        <circle cx="100" cy="100" r="50" fill="none" stroke="#00aaff" strokeWidth="2" opacity="0.5" />
        <circle cx="100" cy="100" r="70" fill="none" stroke="#00aaff" strokeWidth="1" opacity="0.3" />
        <circle cx="100" cy="100" r="5" fill="#00aaff" />
      </svg>

      <svg
        width="200"
        height="200"
        viewBox="0 0 200 200"
        style={{
          position: "absolute",
          left: "-100px",
          top: "-100px"
        }}
      >
        <circle
          cx="100"
          cy="100"
          r="10"
          fill="none"
          stroke="#00aaff"
          strokeWidth="2"
          style={{
            animation: "pulse-ring 2s ease-out infinite"
          }}
        />
      </svg>
    </div>
  )
})

ScanAnimation.displayName = "ScanAnimation"

// ============================================================================
// DATA PROCESSING
// ============================================================================

interface FloatData {
  id: number
  position: { lat: number; lng: number }
  density: number
  salinity: number
  temperature: number
  name: string
  status: string
  lastUpdate: string
  rawTime: string
  cycle: number
  pressure: number
  region?: string
  floatType?: string
}

interface ScannedLocation {
  lat: number
  lng: number
  data: ScanLocationResult
  isScanning: boolean
}

const createDensityCalculator = () => {
  const cache = new Map<string, number>()
  return (salinity: number, temperature: number, pressure: number = 0) => {
    const key = `${salinity}-${temperature}-${pressure}`
    if (cache.has(key)) return cache.get(key)!

    const s = salinity
    const t = temperature
    const rho0 = 999.842594 + 6.793952e-2 * t - 9.09529e-3 * t * t + 1.001685e-4 * t * t * t
    const rho1 = 0.824493 - 4.0899e-3 * t + 7.6438e-5 * t * t - 8.2467e-7 * t * t * t + 5.3875e-9 * t * t * t * t
    const rho = (rho0 + rho1 * s) / 1000
    const result = Math.round(rho * 1000) / 1000

    cache.set(key, result)
    return result
  }
}

const REGION_BOUNDS = [
  { name: "Indian Ocean", bounds: { latMin: 20, latMax: 35, lngMin: 50, lngMax: 75 } },
  { name: "Atlantic", bounds: { latMin: 30, latMax: 45, lngMin: -20, lngMax: 40 } },
  { name: "Southern", bounds: { latMin: -60, latMax: -30, lngMin: 0, lngMax: 180 } }
]

const getRegion = (lat: number, lng: number): string => {
  for (const region of REGION_BOUNDS) {
    const { latMin, latMax, lngMin, lngMax } = region.bounds
    if (lat >= latMin && lat <= latMax && lng >= lngMin && lng <= lngMax) {
      return region.name
    }
  }
  return "Other"
}

const formatLastUpdate = (timeStr: string): string => {
  try {
    const date = new Date(timeStr)
    const now = new Date()
    const diffMs = now.getTime() - date.getTime()
    const diffHours = Math.floor(diffMs / (1000 * 60 * 60))
    const diffDays = Math.floor(diffHours / 24)

    if (diffDays > 0) return `${diffDays}d ago`
    else if (diffHours > 0) return `${diffHours}h ago`
    else {
      const diffMins = Math.floor(diffMs / (1000 * 60))
      return `${diffMins}m ago`
    }
  } catch {
    return timeStr
  }
}

function transformFloatDataOptimized(rawData: any[]): FloatData[] {
  const floatMap = new Map<number, FloatData>()
  const densityCalc = createDensityCalculator()
  let validRows = 0
  let invalidRows = 0

  for (let i = 0; i < rawData.length; i += CONFIG.DATA_CHUNK_SIZE) {
    const chunk = rawData.slice(i, Math.min(i + CONFIG.DATA_CHUNK_SIZE, rawData.length))

    chunk.forEach(row => {
      try {
        const platformId = parseInt(row.PLATFORM_NUMBER)
        if (isNaN(platformId)) {
          invalidRows++
          return
        }

        const qcFlags = [
          parseInt(row.POSITION_QC),
          parseInt(row.PRES_QC),
          parseInt(row.PSAL_QC),
          parseInt(row.TEMP_QC),
          parseInt(row.TIME_QC)
        ]
        const status = qcFlags.every(flag => flag === 1) ? "active" : "warning"

        const latitude = parseFloat(row.LATITUDE)
        const longitude = parseFloat(row.LONGITUDE)
        const salinity = parseFloat(row.PSAL)
        const temperature = parseFloat(row.TEMP)
        const pressure = parseFloat(row.PRES)
        const cycle = parseInt(row.CYCLE_NUMBER)

        if (isNaN(latitude) || isNaN(longitude)) {
          invalidRows++
          return
        }

        const existingFloat = floatMap.get(platformId)
        const newTimestamp = new Date(row.TIME).getTime()

        if (!existingFloat || new Date(existingFloat.rawTime).getTime() < newTimestamp) {
          floatMap.set(platformId, {
            id: platformId,
            position: { lat: latitude, lng: longitude },
            density: densityCalc(salinity, temperature, pressure),
            salinity: Math.round(salinity * 1000) / 1000,
            temperature: Math.round(temperature * 1000) / 1000,
            name: `Float ${platformId}`,
            status: status,
            lastUpdate: formatLastUpdate(row.TIME),
            rawTime: row.TIME,
            cycle: cycle,
            pressure: Math.round(pressure * 100) / 100,
            region: getRegion(latitude, longitude),
            floatType: temperature > 20 ? "BGC Float" : "Active Float"
          })
          validRows++
        }
      } catch (error) {
        invalidRows++
      }
    })
  }

  const result = Array.from(floatMap.values())
  console.log(`Processed: ${validRows} valid, ${invalidRows} invalid, ${result.length} unique`)
  return result
}

// ============================================================================
// SCAN POPUP COMPONENT
// ============================================================================

const ScanPopup = memo(({
  location,
  onClose,
  onScan,
  nearbyFloatIds
}: {
  location: ScannedLocation | null
  onClose: () => void
  onScan: () => void
  nearbyFloatIds: number[]
}) => {
  if (!location) return null

  return (
    <div className="absolute right-4 top-4 w-96 bg-gray-900/40 backdrop-blur-xl rounded-xl shadow-2xl border border-gray-700/50 p-5 z-30 text-white animate-in fade-in slide-in-from-right duration-300">
      <div className="mb-4 pb-3 border-b border-gray-700/50">
        <div className="flex items-center justify-between mb-2">
          <h3 className="text-lg font-bold text-cyan-400">Location Scan</h3>
          <button
            onClick={onClose}
            className="text-gray-400 hover:text-white transition"
          >
            <X className="w-5 h-5" />
          </button>
        </div>
        <div className="flex items-center gap-2 text-sm text-gray-300">
          <MapPin className="w-4 h-4" />
          <span className="font-mono">{location.lat.toFixed(4)}, {location.lng.toFixed(4)}</span>
        </div>
      </div>

      {location.isScanning ? (
        <div className="text-center py-8">
          <Loader className="w-8 h-8 animate-spin mx-auto mb-3 text-cyan-400" />
          <p className="text-sm text-gray-300">Scanning location...</p>
        </div>
      ) : (
        <>
          <div className="grid grid-cols-2 gap-3 mb-4">
            <div className="bg-blue-500/10 border border-blue-500/30 rounded-lg p-3 backdrop-blur-sm">
              <div className="flex items-center gap-1 text-xs text-blue-300 mb-1">
                <Thermometer className="w-3 h-3" />
                Temperature
              </div>
              <div className="text-lg font-bold text-blue-400">
                {location.data.temperature.toFixed(2)}°C
              </div>
            </div>

            <div className="bg-cyan-500/10 border border-cyan-500/30 rounded-lg p-3 backdrop-blur-sm">
              <div className="flex items-center gap-1 text-xs text-cyan-300 mb-1">
                <Droplets className="w-3 h-3" />
                Salinity
              </div>
              <div className="text-lg font-bold text-cyan-400">
                {location.data.salinity.toFixed(2)} PSU
              </div>
            </div>

            <div className="bg-purple-500/10 border border-purple-500/30 rounded-lg p-3 backdrop-blur-sm">
              <div className="flex items-center gap-1 text-xs text-purple-300 mb-1">
                <Weight className="w-3 h-3" />
                Density
              </div>
              <div className="text-lg font-bold text-purple-400">
                {location.data.density.toFixed(3)}
              </div>
            </div>

            <div className="bg-indigo-500/10 border border-indigo-500/30 rounded-lg p-3 backdrop-blur-sm">
              <div className="flex items-center gap-1 text-xs text-indigo-300 mb-1">
                <Gauge className="w-3 h-3" />
                Pressure
              </div>
              <div className="text-lg font-bold text-indigo-400">
                {location.data.pressure} dbar
              </div>
            </div>
          </div>

          <div className="mb-4 pb-4 border-b border-gray-700/50">
            <h4 className="text-sm font-semibold text-gray-300 mb-3 flex items-center gap-2">
              <Info className="w-4 h-4" />
              Nearby Floats ({location.data.nearbyFloats.length})
            </h4>

            <div className="space-y-2 max-h-48 overflow-y-auto">
              {location.data.nearbyFloats.map((float) => (
                <div
                  key={float.id}
                  className={`rounded-lg p-2 border text-xs ${
                    nearbyFloatIds.includes(float.id)
                      ? "bg-yellow-500/20 border-yellow-500/50"
                      : "bg-gray-800/30 border-gray-700/30"
                  }`}
                >
                  <div className="flex justify-between items-start mb-1">
                    <span className="font-semibold text-blue-300">{float.name}</span>
                    <span
                      className={`px-2 py-0.5 rounded text-xs font-medium ${
                        float.status === "active"
                          ? "bg-green-500/20 text-green-300"
                          : "bg-yellow-500/20 text-yellow-300"
                      }`}
                    >
                      {float.status}
                    </span>
                  </div>
                  <div className="grid grid-cols-2 gap-2 text-gray-300">
                    <div className="flex items-center gap-1">
                      <Thermometer className="w-3 h-3" />
                      {float.temperature.toFixed(2)}°C
                    </div>
                    <div className="flex items-center gap-1">
                      <Droplets className="w-3 h-3" />
                      {float.salinity.toFixed(2)} PSU
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="text-xs text-gray-400 text-center py-2 bg-gray-800/30 rounded">
            Scanned at {new Date(location.data.timestamp).toLocaleTimeString()}
          </div>
        </>
      )}

      <div className="flex gap-2 mt-4">
        <button
          onClick={onScan}
          disabled={location.isScanning}
          className="flex-1 px-3 py-2 bg-cyan-600 hover:bg-cyan-700 disabled:opacity-50 disabled:cursor-not-allowed text-white rounded-lg text-sm font-semibold transition-colors flex items-center justify-center gap-2"
        >
          {location.isScanning ? (
            <>
              <Loader className="w-4 h-4 animate-spin" />
              Scanning...
            </>
          ) : (
            <>
              <Crosshair className="w-4 h-4" />
              Scan Location
            </>
          )}
        </button>
        <button
          onClick={onClose}
          className="flex-1 px-3 py-2 bg-gray-700/50 hover:bg-gray-600/50 text-white rounded-lg text-sm font-semibold transition-colors"
        >
          Close
        </button>
      </div>
    </div>
  )
})

ScanPopup.displayName = "ScanPopup"

// ============================================================================
// FLOAT MARKER COMPONENT
// ============================================================================

interface FloatMarkerProps {
  float: FloatData
  isHovered: boolean
  isNearby: boolean
  onHover: (float: FloatData | null) => void
  onClick: (float: FloatData) => void
}

const FloatMarker = memo(
  ({ float, isHovered, isNearby, onHover, onClick }: FloatMarkerProps) => {
    return (
      <Marker
        longitude={float.position.lng}
        latitude={float.position.lat}
        anchor="center"
      >
        <div
          className={`rounded-full border-2 shadow-lg cursor-pointer transition-all hover:scale-150 ${
            isNearby
              ? "w-5 h-5 bg-yellow-400 border-white ring-2 ring-yellow-300"
              : float.status === "active"
              ? "w-3 h-3 bg-green-500 border-white"
              : "w-3 h-3 bg-yellow-500 border-white"
          }`}
          onClick={() => onClick(float)}
          onMouseEnter={() => onHover(float)}
          onMouseLeave={() => onHover(null)}
          role="button"
          tabIndex={0}
        />
        {isHovered && (
          <div className="absolute bottom-full left-1/2 -translate-x-1/2 mb-2 bg-gray-900/95 backdrop-blur-md border border-gray-700 rounded-lg shadow-xl p-3 text-white text-xs whitespace-nowrap pointer-events-none z-50">
            <div className="flex items-center gap-2 mb-1">
              <Tag className="w-3 h-3 text-blue-400" />
              <span className="font-semibold">ID: {float.id}</span>
            </div>
            <div className="flex items-center gap-2">
              <Thermometer className="w-3 h-3 text-red-400" />
              <span>{float.temperature}°C</span>
            </div>
          </div>
        )}
      </Marker>
    )
  },
  (prev, next) =>
    prev.float.id === next.float.id &&
    prev.isHovered === next.isHovered &&
    prev.isNearby === next.isNearby
)

FloatMarker.displayName = "FloatMarker"

// ============================================================================
// HOVER CARD COMPONENT
// ============================================================================

const HoverCard = memo(({ data, visible }: { data: FloatData | null; visible: boolean }) => {
  if (!visible || !data) return null

  return (
    <div className="absolute right-4 top-4 w-80 bg-gray-900/40 backdrop-blur-xl rounded-xl shadow-2xl border border-gray-700/50 p-5 z-30 text-white animate-in fade-in slide-in-from-right duration-300">
      <div className="mb-4 pb-3 border-b border-gray-700/50">
        <h3 className="text-lg font-bold text-cyan-400">{data.name}</h3>
        <span
          className={`inline-flex items-center gap-1 px-2 py-1 rounded text-xs font-medium mt-1 ${
            data.status === "active"
              ? "bg-green-500/20 text-green-300 border border-green-500/50"
              : "bg-yellow-500/20 text-yellow-300 border border-yellow-500/50"
          }`}
        >
          {data.status === "active" ? (
            <CheckCircle className="w-3 h-3" />
          ) : (
            <AlertCircle className="w-3 h-3" />
          )}
          {data.status.toUpperCase()}
        </span>
      </div>

      <div className="grid grid-cols-2 gap-3 mb-4">
        <div className="bg-blue-500/10 border border-blue-500/30 rounded-lg p-3 backdrop-blur-sm">
          <div className="flex items-center gap-1 text-xs text-blue-300 mb-1">
            <Thermometer className="w-3 h-3" />
            Temperature
          </div>
          <div className="text-lg font-bold text-blue-400">{data.temperature}°C</div>
        </div>

        <div className="bg-cyan-500/10 border border-cyan-500/30 rounded-lg p-3 backdrop-blur-sm">
          <div className="flex items-center gap-1 text-xs text-cyan-300 mb-1">
            <Droplets className="w-3 h-3" />
            Salinity
          </div>
          <div className="text-lg font-bold text-cyan-400">{data.salinity} PSU</div>
        </div>

        <div className="bg-purple-500/10 border border-purple-500/30 rounded-lg p-3 backdrop-blur-sm">
          <div className="flex items-center gap-1 text-xs text-purple-300 mb-1">
            <Weight className="w-3 h-3" />
            Density
          </div>
          <div className="text-lg font-bold text-purple-400">{data.density}</div>
        </div>

        <div className="bg-indigo-500/10 border border-indigo-500/30 rounded-lg p-3 backdrop-blur-sm">
          <div className="flex items-center gap-1 text-xs text-indigo-300 mb-1">
            <Gauge className="w-3 h-3" />
            Pressure
          </div>
          <div className="text-lg font-bold text-indigo-400">{data.pressure} dbar</div>
        </div>
      </div>

      <div className="space-y-2 mb-4 pb-4 border-b border-gray-700/50 text-xs">
        <div className="flex justify-between">
          <span className="flex items-center gap-1 text-gray-400">
            <MapPin className="w-3 h-3" />
            Position:
          </span>
          <span className="text-gray-200 font-mono">
            {data.position.lat.toFixed(2)} / {data.position.lng.toFixed(2)}
          </span>
        </div>
        <div className="flex justify-between">
          <span className="flex items-center gap-1 text-gray-400">
            <RotateCw className="w-3 h-3" />
            Cycle:
          </span>
          <span className="text-gray-200">{data.cycle}</span>
        </div>
        <div className="flex justify-between">
          <span className="flex items-center gap-1 text-gray-400">
            <Clock className="w-3 h-3" />
            Updated:
          </span>
          <span className="text-gray-200">{data.lastUpdate}</span>
        </div>
        <div className="flex justify-between">
          <span className="flex items-center gap-1 text-gray-400">
            <Globe className="w-3 h-3" />
            Region:
          </span>
          <span className="text-gray-200">{data.region}</span>
        </div>
        <div className="flex justify-between">
          <span className="flex items-center gap-1 text-gray-400">
            <Info className="w-3 h-3" />
            Type:
          </span>
          <span className="text-gray-200">{data.floatType}</span>
        </div>
      </div>

      <div className="text-xs text-gray-400 text-center py-2 bg-gray-800/30 rounded backdrop-blur-sm border border-gray-700/30">
        ID: {data.id}
      </div>
    </div>
  )
})

HoverCard.displayName = "HoverCard"

// ============================================================================
// FILTER PANEL COMPONENT
// ============================================================================

interface FilterPanelProps {
  floatData: FloatData[]
  filteredFloats: FloatData[]
  onFilterChange: (
    filtered: FloatData[],
    bounds: [[number, number], [number, number]] | null
  ) => void
  error?: string | null
  isLoading?: boolean
  onRefresh?: () => void
}

const FilterPanel = memo(
  ({
    floatData,
    filteredFloats,
    onFilterChange,
    error,
    isLoading,
    onRefresh
  }: FilterPanelProps) => {
    const [isOpen, setIsOpen] = useState(false)
    const [tempMin, setTempMin] = useState<number>(-5)
    const [tempMax, setTempMax] = useState<number>(30)
    const [salinityMin, setSalinityMin] = useState<number>(30)
    const [salinityMax, setSalinityMax] = useState<number>(40)
    const [statusFilter, setStatusFilter] = useState<string>("All Status")
    const [regionFilter, setRegionFilter] = useState<string>("All Regions")
    const [typeFilter, setTypeFilter] = useState<string>("All Types")

    const regions = ["All Regions", "Indian Ocean", "Atlantic", "Southern", "Other"]
    const types = ["All Types", "Active Float", "BGC Float"]
    const statuses = ["All Status", "active", "warning"]

    const stats = useMemo(
      () => ({
        total: floatData.length,
        active: floatData.filter(f => f.status === "active").length,
        visible: filteredFloats.length
      }),
      [floatData.length, filteredFloats.length]
    )

    const applyFilters = useCallback(() => {
      const filtered = floatData.filter(f => {
        const tempMatch = f.temperature >= tempMin && f.temperature <= tempMax
        const salMatch = f.salinity >= salinityMin && f.salinity <= salinityMax
        const statusMatch = statusFilter === "All Status" || f.status === statusFilter
        const regionMatch = regionFilter === "All Regions" || f.region === regionFilter
        const typeMatch = typeFilter === "All Types" || f.floatType === typeFilter
        return tempMatch && salMatch && statusMatch && regionMatch && typeMatch
      })

      if (filtered.length > 0) {
        const lats = filtered.map(f => f.position.lat)
        const lngs = filtered.map(f => f.position.lng)
        const minLat = Math.min(...lats)
        const maxLat = Math.max(...lats)
        const minLng = Math.min(...lngs)
        const maxLng = Math.max(...lngs)

        const latPadding = (maxLat - minLat) * 0.15 || 5
        const lngPadding = (maxLng - minLng) * 0.15 || 5

        onFilterChange(filtered, [
          [minLng - lngPadding, minLat - latPadding],
          [maxLng + lngPadding, maxLat + latPadding]
        ])
      } else {
        onFilterChange([], null)
      }
      setIsOpen(false)
    }, [
      floatData,
      tempMin,
      tempMax,
      salinityMin,
      salinityMax,
      statusFilter,
      regionFilter,
      typeFilter,
      onFilterChange
    ])

    const resetFilters = useCallback(() => {
      setTempMin(-5)
      setTempMax(30)
      setSalinityMin(30)
      setSalinityMax(40)
      setStatusFilter("All Status")
      setRegionFilter("All Regions")
      setTypeFilter("All Types")
      onFilterChange(floatData, null)
      setIsOpen(false)
    }, [floatData, onFilterChange])

    return (
      <div className="absolute left-4 top-4 z-20 flex gap-2">
        <button
          onClick={() => setIsOpen(!isOpen)}
          className="flex items-center gap-2 px-4 py-2 bg-gray-800/40 hover:bg-gray-700/50 border border-gray-600/50 rounded-lg text-white font-semibold text-sm transition-all backdrop-blur-md hover:backdrop-blur-lg"
        >
          <Settings className="w-4 h-4" />
          <span>Filters</span>
          <span className="bg-blue-600 text-xs px-2 py-1 rounded">{isOpen ? "-" : "+"}</span>
        </button>

        {onRefresh && (
          <button
            onClick={onRefresh}
            disabled={isLoading}
            className="flex items-center gap-2 px-4 py-2 bg-gray-800/40 hover:bg-gray-700/50 border border-gray-600/50 rounded-lg text-white font-semibold text-sm transition-all backdrop-blur-md disabled:opacity-50"
          >
            <RefreshCw className={`w-4 h-4 ${isLoading ? "animate-spin" : ""}`} />
            <span>Refresh</span>
          </button>
        )}

        {error && (
          <div className="absolute top-12 left-0 w-80 bg-red-900/40 backdrop-blur-xl border border-red-700/50 rounded-lg shadow-2xl p-4 z-30 text-red-200 text-sm max-h-[50vh] overflow-y-auto">
            <div className="flex items-center gap-2 font-semibold mb-2">
              <AlertTriangle className="w-4 h-4" />
              Error
            </div>
            <div className="text-xs mb-2 break-words">{error}</div>
            <div className="text-xs text-red-300 mt-2">Tip: Check console (F12) for details</div>
          </div>
        )}

        {isOpen && !error && (
          <div className="absolute top-12 left-0 w-72 bg-gray-900/40 backdrop-blur-xl border border-gray-700/50 rounded-lg shadow-2xl p-4 z-30 text-gray-200 max-h-[70vh] overflow-y-auto">
            <div className="grid grid-cols-3 gap-2 mb-4">
              <div className="bg-blue-900/30 border border-blue-700/50 p-2 rounded text-center backdrop-blur-sm">
                <div className="text-xs text-blue-400">Total</div>
                <div className="text-sm font-bold text-blue-300">{stats.total}</div>
              </div>
              <div className="bg-green-900/30 border border-green-700/50 p-2 rounded text-center backdrop-blur-sm">
                <div className="text-xs text-green-400">Active</div>
                <div className="text-sm font-bold text-green-300">{stats.active}</div>
              </div>
              <div className="bg-amber-900/30 border border-amber-700/50 p-2 rounded text-center backdrop-blur-sm">
                <div className="text-xs text-amber-400">Visible</div>
                <div className="text-sm font-bold text-amber-300">{stats.visible}</div>
              </div>
            </div>

            <div className="border-t border-gray-700/50 mb-3"></div>

            <div className="space-y-2.5">
              <div>
                <label className="text-xs font-medium text-gray-400 block mb-1 flex items-center gap-1">
                  <Globe className="w-3 h-3" />
                  Region
                </label>
                <select
                  value={regionFilter}
                  onChange={e => setRegionFilter(e.target.value)}
                  className="w-full px-2 py-1.5 bg-gray-800/50 backdrop-blur-sm border border-gray-600/50 rounded text-xs text-white focus:outline-none focus:border-blue-500"
                >
                  {regions.map(r => (
                    <option key={r} value={r}>
                      {r}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="text-xs font-medium text-gray-400 block mb-1 flex items-center gap-1">
                  <CheckCircle className="w-3 h-3" />
                  Status
                </label>
                <select
                  value={statusFilter}
                  onChange={e => setStatusFilter(e.target.value)}
                  className="w-full px-2 py-1.5 bg-gray-800/50 backdrop-blur-sm border border-gray-600/50 rounded text-xs text-white focus:outline-none focus:border-blue-500"
                >
                  {statuses.map(s => (
                    <option key={s} value={s}>
                      {s === "All Status" ? s : s.toUpperCase()}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="text-xs font-medium text-gray-400 block mb-1 flex items-center gap-1">
                  <Info className="w-3 h-3" />
                  Type
                </label>
                <select
                  value={typeFilter}
                  onChange={e => setTypeFilter(e.target.value)}
                  className="w-full px-2 py-1.5 bg-gray-800/50 backdrop-blur-sm border border-gray-600/50 rounded text-xs text-white focus:outline-none focus:border-blue-500"
                >
                  {types.map(t => (
                    <option key={t} value={t}>
                      {t}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="text-xs font-medium text-gray-400 block mb-1 flex items-center gap-1">
                  <Thermometer className="w-3 h-3" />
                  Temp: {tempMin} - {tempMax}C
                </label>
                <div className="flex gap-1">
                  <input
                    type="number"
                    value={tempMin}
                    onChange={e => setTempMin(parseFloat(e.target.value))}
                    className="w-1/2 px-2 py-1 bg-gray-800/50 backdrop-blur-sm border border-gray-600/50 rounded text-xs text-white focus:outline-none focus:border-blue-500"
                  />
                  <input
                    type="number"
                    value={tempMax}
                    onChange={e => setTempMax(parseFloat(e.target.value))}
                    className="w-1/2 px-2 py-1 bg-gray-800/50 backdrop-blur-sm border border-gray-600/50 rounded text-xs text-white focus:outline-none focus:border-blue-500"
                  />
                </div>
              </div>

              <div>
                <label className="text-xs font-medium text-gray-400 block mb-1 flex items-center gap-1">
                  <Droplets className="w-3 h-3" />
                  Salinity: {salinityMin} - {salinityMax}
                </label>
                <div className="flex gap-1">
                  <input
                    type="number"
                    value={salinityMin}
                    onChange={e => setSalinityMin(parseFloat(e.target.value))}
                    className="w-1/2 px-2 py-1 bg-gray-800/50 backdrop-blur-sm border border-gray-600/50 rounded text-xs text-white focus:outline-none focus:border-blue-500"
                    step="0.1"
                  />
                  <input
                    type="number"
                    value={salinityMax}
                    onChange={e => setSalinityMax(parseFloat(e.target.value))}
                    className="w-1/2 px-2 py-1 bg-gray-800/50 backdrop-blur-sm border border-gray-600/50 rounded text-xs text-white focus:outline-none focus:border-blue-500"
                    step="0.1"
                  />
                </div>
              </div>
            </div>

            <div className="border-t border-gray-700/50 my-3"></div>

            <div className="flex gap-2">
              <button
                onClick={applyFilters}
                className="flex-1 px-3 py-2 bg-blue-600/80 hover:bg-blue-700/80 backdrop-blur-sm text-white rounded text-xs font-semibold transition-colors"
              >
                Apply
              </button>
              <button
                onClick={resetFilters}
                className="flex-1 px-3 py-2 bg-gray-700/50 hover:bg-gray-600/50 backdrop-blur-sm text-white rounded text-xs font-semibold transition-colors"
              >
                Reset
              </button>
            </div>

            <div className="border-t border-gray-700/50 mt-3 pt-3">
              <div className="text-xs font-semibold text-gray-300 mb-2 flex items-center gap-1">
                <Info className="w-3 h-3" />
                Legend
              </div>
              <div className="space-y-1 text-xs">
                <div className="flex items-center gap-2">
                  <div className="w-2 h-2 rounded-full bg-green-500"></div>
                  <span>Active</span>
                </div>
                <div className="flex items-center gap-2">
                  <div className="w-2 h-2 rounded-full bg-yellow-500"></div>
                  <span>Warning</span>
                </div>
                <div className="flex items-center gap-2">
                  <div className="w-3 h-3 rounded-full bg-yellow-400 ring-2 ring-yellow-300"></div>
                  <span>Nearby Float</span>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    )
  }
)

FilterPanel.displayName = "FilterPanel"

// ============================================================================
// MAIN COMPONENT
// ============================================================================

export const OceanScene = () => {
  const [floatData, setFloatData] = useState<FloatData[]>([])
  const [filteredFloats, setFilteredFloats] = useState<FloatData[]>([])
  const [hoveredFloatId, setHoveredFloatId] = useState<number | null>(null)
  const [selectedFloat, setSelectedFloat] = useState<FloatData | null>(null)
  const [scannedLocation, setScannedLocation] = useState<ScannedLocation | null>(null)
  const [nearbyFloatIds, setNearbyFloatIds] = useState<number[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const mapRef = useRef<any>(null)
  const [viewport, setViewport] = useState({
    latitude: 5.63588,
    longitude: 68.17242,
    zoom: 3
  })

  const handleMarkerHover = useCallback((float: FloatData | null) => {
    setHoveredFloatId(float?.id ?? null)
  }, [])

  const handleMarkerClick = useCallback((float: FloatData) => {
    setSelectedFloat(float)
  }, [])

  const handleMapClick = useCallback((event: any) => {
    const { lngLat } = event
    setScannedLocation({
      lat: lngLat.lat,
      lng: lngLat.lng,
      data: {
        temperature: 0,
        salinity: 0,
        density: 0,
        pressure: 0,
        timestamp: new Date().toISOString(),
        nearbyFloats: []
      },
      isScanning: false
    })
    setNearbyFloatIds([])
  }, [])

  const handleScan = useCallback(async () => {
    if (!scannedLocation) return

    setScannedLocation(prev => (prev ? { ...prev, isScanning: true } : null))

    try {
      const result = await scanLocation(
        scannedLocation.lat,
        scannedLocation.lng,
        floatData
      )
      const nearby = result.nearbyFloats.map(f => f.id)
      setNearbyFloatIds(nearby)
      setScannedLocation(prev =>
        prev
          ? {
              ...prev,
              data: result,
              isScanning: false
            }
          : null
      )
    } catch (err) {
      console.error("Scan failed:", err)
      setError("Failed to scan location")
      setScannedLocation(prev => (prev ? { ...prev, isScanning: false } : null))
    }
  }, [scannedLocation, floatData])

  const fetchAndProcessData = useCallback(async () => {
    try {
      setLoading(true)
      setError(null)

      console.time("Data Load & Transform")
      const rawData = await getFloatData(CONFIG.USE_DUMMY_DATA)

      if (!rawData || rawData.length === 0) {
        throw new Error("No data received")
      }

      const transformed = transformFloatDataOptimized(rawData)
      console.timeEnd("Data Load & Transform")

      if (transformed.length === 0) {
        throw new Error("No valid floats after processing")
      }

      setFloatData(transformed)
      setFilteredFloats(transformed)

      if (transformed.length > 0) {
        const lats = transformed.map(f => f.position.lat)
        const lngs = transformed.map(f => f.position.lng)
        const centerLat = (Math.min(...lats) + Math.max(...lats)) / 2
        const centerLng = (Math.min(...lngs) + Math.max(...lngs)) / 2

        setViewport(prev => ({
          ...prev,
          latitude: centerLat,
          longitude: centerLng,
          zoom: 4
        }))
      }
    } catch (err) {
      const errorMsg = err instanceof Error ? err.message : String(err)
      console.error("Error:", errorMsg)
      setError(errorMsg)
      setFloatData([])
      setFilteredFloats([])
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    fetchAndProcessData()
  }, [fetchAndProcessData])

  const handleFilterChange = useCallback(
    (filtered: FloatData[], bounds: [[number, number], [number, number]] | null) => {
      setFilteredFloats(filtered)

      if (bounds && mapRef.current) {
        try {
          const mapInstance = mapRef.current.getMap?.() || mapRef.current
          if (mapInstance?.fitBounds) {
            mapInstance.fitBounds(bounds, {
              padding: 100,
              duration: 1500,
              maxZoom: 12
            })
          }
        } catch (err) {
          console.error("Bounds fit error:", err)
        }
      }
    },
    []
  )

  const geojsonData = useMemo(
    () => ({
      type: "FeatureCollection" as const,
      features: filteredFloats.map((f: FloatData) => ({
        type: "Feature" as const,
        geometry: {
          type: "Point" as const,
          coordinates: [f.position.lng, f.position.lat]
        },
        properties: f
      }))
    }),
    [filteredFloats]
  )

  const visibleMarkers = useMemo(
    () => filteredFloats.slice(0, CONFIG.MAX_VISIBLE_MARKERS),
    [filteredFloats]
  )

  if (loading) {
    return (
      <div className="w-full h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 to-indigo-100">
        <div className="text-center">
          <div className="animate-spin rounded-full h-16 w-16 border-b-2 border-blue-600 mx-auto mb-4"></div>
          <p className="text-xl font-semibold text-blue-600">Loading ARGO Floats...</p>
          <p className="text-sm text-blue-500 mt-2">
            {CONFIG.USE_DUMMY_DATA ? "Using dummy data" : "Fetching from API"}
          </p>
        </div>
      </div>
    )
  }

  return (
    <div className="relative w-full h-screen bg-gray-950">
      <MapGL
        ref={mapRef}
        initialViewState={{
          latitude: viewport.latitude,
          longitude: viewport.longitude,
          zoom: viewport.zoom
        }}
        style={{ width: "100%", height: "100%" }}
        mapStyle="https://tiles.stadiamaps.com/styles/osm_bright/style.json"
        onClick={handleMapClick}
      >
        {scannedLocation && scannedLocation.isScanning && (
          <Marker longitude={scannedLocation.lng} latitude={scannedLocation.lat} anchor="center">
            <ScanAnimation />
          </Marker>
        )}

        {scannedLocation && (
          <Marker longitude={scannedLocation.lng} latitude={scannedLocation.lat} anchor="center">
            <div className="w-4 h-4 bg-cyan-400 rounded-full border-2 border-white shadow-lg animate-pulse" />
          </Marker>
        )}

        <Source
          id="floats"
          type="geojson"
          data={geojsonData}
          cluster={true}
          clusterMaxZoom={14}
          clusterRadius={50}
        >
          <Layer
            id="clusters"
            type="circle"
            filter={["has", "point_count"]}
            paint={{
              "circle-color": [
                "step",
                ["get", "point_count"],
                "#10B981",
                10,
                "#F59E0B",
                50,
                "#EF4444",
                100
              ],
              "circle-radius": [
                "step",
                ["get", "point_count"],
                20,
                10,
                30,
                50,
                40
              ]
            }}
          />
          <Layer
            id="cluster-count"
            type="symbol"
            filter={["has", "point_count"]}
            layout={{
              "text-field": "{point_count_abbreviated}",
              "text-font": ["DIN Offc Pro Medium", "Arial Unicode MS Bold"],
              "text-size": 12
            }}
            paint={{
              "text-color": "#ffffff"
            }}
          />
        </Source>

        <NavigationControl position="top-right" />
        <GeolocateControl position="top-right" />

        {visibleMarkers.map(float => (
          <FloatMarker
            key={float.id}
            float={float}
            isHovered={hoveredFloatId === float.id}
            isNearby={nearbyFloatIds.includes(float.id)}
            onHover={handleMarkerHover}
            onClick={handleMarkerClick}
          />
        ))}
      </MapGL>

      <FilterPanel
        floatData={floatData}
        filteredFloats={filteredFloats}
        onFilterChange={handleFilterChange}
        error={error}
        isLoading={loading}
        onRefresh={fetchAndProcessData}
      />

      <HoverCard data={selectedFloat} visible={!!selectedFloat} />

      <ScanPopup
        location={scannedLocation}
        onClose={() => {
          setScannedLocation(null)
          setNearbyFloatIds([])
        }}
        onScan={handleScan}
        nearbyFloatIds={nearbyFloatIds}
      />

      <div className="absolute left-4 bottom-4 px-3 py-2 bg-gray-900/50 border border-gray-700/50 rounded-lg text-xs text-gray-300 backdrop-blur-sm max-w-xs">
        <p className="font-semibold mb-1">Click on map to scan location</p>
        <p className="text-gray-400">View temperature, salinity, and nearby floats</p>
      </div>

      <div className="absolute left-4 bottom-12 px-3 py-1 bg-gray-900/50 border border-gray-700/50 rounded text-xs text-gray-400 backdrop-blur-sm">
        {CONFIG.USE_DUMMY_DATA ? "Demo Mode" : "API Mode"}
      </div>
    </div>
  )
}