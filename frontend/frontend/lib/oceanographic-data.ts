export interface OceanographicData {
  id: string
  lat: number
  lon: number
  salinity: number
  temperature: number
  depth: number
  ph: number
  dissolvedOxygen: number
  location: string
  chlorophyll: number
  turbidity: number
  currentSpeed: number
  currentDirection: number
  waveHeight: number
  timestamp: string
}

export interface OceanBounds {
  minLat: number
  maxLat: number
  minLon: number
  maxLon: number
}

// Enhanced oceanographic data for Indian Ocean and Bay of Bengal
export const INDIAN_OCEAN_DATA: OceanographicData[] = [
  {
    id: "float-001",
    lat: 15.5,
    lon: 73.8,
    salinity: 35.2,
    temperature: 28.5,
    depth: 150,
    ph: 8.1,
    dissolvedOxygen: 6.2,
    location: "Arabian Sea",
    chlorophyll: 0.8,
    turbidity: 2.1,
    currentSpeed: 0.45,
    currentDirection: 225,
    waveHeight: 1.8,
    timestamp: "2024-01-15T10:30:00Z",
  },
  {
    id: "float-002",
    lat: 8.2,
    lon: 77.4,
    salinity: 34.8,
    temperature: 29.1,
    depth: 200,
    ph: 8.0,
    dissolvedOxygen: 5.8,
    location: "Laccadive Sea",
    chlorophyll: 1.2,
    turbidity: 1.8,
    currentSpeed: 0.32,
    currentDirection: 180,
    waveHeight: 1.5,
    timestamp: "2024-01-15T10:30:00Z",
  },
  {
    id: "float-003",
    lat: 21.3,
    lon: 88.2,
    salinity: 32.1,
    temperature: 26.8,
    depth: 80,
    ph: 7.9,
    dissolvedOxygen: 7.1,
    location: "Bay of Bengal",
    chlorophyll: 2.5,
    turbidity: 4.2,
    currentSpeed: 0.28,
    currentDirection: 135,
    waveHeight: 2.1,
    timestamp: "2024-01-15T10:30:00Z",
  },
  {
    id: "float-004",
    lat: 13.1,
    lon: 80.3,
    salinity: 33.5,
    temperature: 27.9,
    depth: 120,
    ph: 8.0,
    dissolvedOxygen: 6.5,
    location: "Bay of Bengal",
    chlorophyll: 1.9,
    turbidity: 3.1,
    currentSpeed: 0.38,
    currentDirection: 160,
    waveHeight: 1.9,
    timestamp: "2024-01-15T10:30:00Z",
  },
  {
    id: "float-005",
    lat: -5.2,
    lon: 60.1,
    salinity: 35.0,
    temperature: 27.2,
    depth: 300,
    ph: 8.1,
    dissolvedOxygen: 5.9,
    location: "Central Indian Ocean",
    chlorophyll: 0.6,
    turbidity: 1.2,
    currentSpeed: 0.52,
    currentDirection: 270,
    waveHeight: 2.3,
    timestamp: "2024-01-15T10:30:00Z",
  },
  {
    id: "float-006",
    lat: 18.9,
    lon: 92.1,
    salinity: 31.8,
    temperature: 25.6,
    depth: 95,
    ph: 7.8,
    dissolvedOxygen: 7.3,
    location: "Northern Bay of Bengal",
    chlorophyll: 3.1,
    turbidity: 5.8,
    currentSpeed: 0.22,
    currentDirection: 90,
    waveHeight: 1.6,
    timestamp: "2024-01-15T10:30:00Z",
  },
  {
    id: "float-007",
    lat: -12.4,
    lon: 67.8,
    salinity: 35.3,
    temperature: 26.1,
    depth: 250,
    ph: 8.2,
    dissolvedOxygen: 6.0,
    location: "Southern Indian Ocean",
    chlorophyll: 0.4,
    turbidity: 0.9,
    currentSpeed: 0.48,
    currentDirection: 315,
    waveHeight: 2.5,
    timestamp: "2024-01-15T10:30:00Z",
  },
  {
    id: "float-008",
    lat: 11.6,
    lon: 85.4,
    salinity: 33.2,
    temperature: 28.3,
    depth: 110,
    ph: 7.9,
    dissolvedOxygen: 6.8,
    location: "Bay of Bengal",
    chlorophyll: 2.2,
    turbidity: 3.8,
    currentSpeed: 0.35,
    currentDirection: 145,
    waveHeight: 1.7,
    timestamp: "2024-01-15T10:30:00Z",
  },
  {
    id: "float-009",
    lat: 6.8,
    lon: 93.9,
    salinity: 32.8,
    temperature: 29.4,
    depth: 75,
    ph: 7.8,
    dissolvedOxygen: 7.5,
    location: "Andaman Sea",
    chlorophyll: 1.8,
    turbidity: 2.9,
    currentSpeed: 0.41,
    currentDirection: 200,
    waveHeight: 1.4,
    timestamp: "2024-01-15T10:30:00Z",
  },
  {
    id: "float-010",
    lat: -8.1,
    lon: 55.2,
    salinity: 35.1,
    temperature: 26.8,
    depth: 180,
    ph: 8.0,
    dissolvedOxygen: 6.1,
    location: "Western Indian Ocean",
    chlorophyll: 0.7,
    turbidity: 1.5,
    currentSpeed: 0.39,
    currentDirection: 285,
    waveHeight: 2.0,
    timestamp: "2024-01-15T10:30:00Z",
  },
]

export const OCEAN_BOUNDS: OceanBounds = {
  minLat: -30, // Southern Indian Ocean
  maxLat: 25, // Northern Bay of Bengal
  minLon: 40, // Western Indian Ocean
  maxLon: 100, // Eastern Bay of Bengal
}

// Utility functions
export function convertToWorldCoords(lat: number, lon: number, bounds: OceanBounds): { x: number; z: number } {
  const x = ((lon - bounds.minLon) / (bounds.maxLon - bounds.minLon) - 0.5) * (bounds.maxLon - bounds.minLon) * 2
  const z = ((lat - bounds.minLat) / (bounds.maxLat - bounds.minLat) - 0.5) * (bounds.maxLat - bounds.minLat) * 2
  return { x, z }
}

export function getTemperatureColor(temperature: number): string {
  // Temperature range: 20-35°C
  const normalized = Math.max(0, Math.min(1, (temperature - 20) / 15))
  const hue = (1 - normalized) * 240 // Blue (240) to Red (0)
  return `hsl(${hue}, 70%, 50%)`
}

export function getSalinityIntensity(salinity: number): number {
  // Salinity range: 30-36 PSU
  return Math.max(0, Math.min(1, (salinity - 30) / 6))
}
