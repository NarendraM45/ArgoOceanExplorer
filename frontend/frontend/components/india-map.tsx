"use client"

import { useRef } from "react"
import { useFrame } from "@react-three/fiber"
import * as THREE from "three"

export function IndiaMap() {
  const mapRef = useRef<THREE.Mesh>(null)

  // Simplified India coastline coordinates (lat, lon) converted to world space
  const indiaCoastline = [
    // Western coast
    [8.4, 77.5],
    [10.8, 76.3],
    [12.9, 74.8],
    [15.3, 73.8],
    [17.7, 73.1],
    [19.1, 72.8],
    [20.2, 72.8],
    [21.6, 72.2],
    [22.3, 68.9],
    [23.0, 68.4],
    // Northern border
    [23.4, 68.1],
    [24.5, 67.0],
    [25.2, 66.8],
    [26.9, 75.8],
    [28.0, 77.2],
    [29.5, 79.7],
    [30.3, 78.1],
    [32.5, 78.3],
    [33.5, 78.4],
    [34.1, 78.3],
    [35.5, 76.6],
    [36.0, 74.4],
    [37.1, 74.4],
    // Eastern border
    [35.7, 76.8],
    [34.5, 77.6],
    [33.2, 78.3],
    [30.1, 79.5],
    [28.2, 83.3],
    [27.1, 88.1],
    [26.6, 89.4],
    [25.6, 89.4],
    [24.5, 91.9],
    [23.8, 91.3],
    [22.6, 88.4],
    [21.5, 87.5],
    [20.4, 85.8],
    [19.3, 84.8],
    [18.3, 83.9],
    // Southern coast
    [17.4, 83.3],
    [16.5, 81.8],
    [15.9, 80.3],
    [13.1, 80.3],
    [11.4, 79.8],
    [10.8, 79.1],
    [9.9, 78.1],
    [8.9, 76.6],
    [8.4, 77.5], // Close the loop
  ]

  // Convert lat/lon to world coordinates
  const worldCoords = indiaCoastline.map(([lat, lon]) => {
    const x = (lon - 77) * 2 // Center around India
    const z = -(lat - 20) * 2 // Center around India, flip Z
    return new THREE.Vector3(x, 0.5, z)
  })

  // Create geometry from coastline
  const geometry = new THREE.BufferGeometry().setFromPoints(worldCoords)

  useFrame((state) => {
    if (mapRef.current) {
      // Subtle glow animation
      const material = mapRef.current.material as THREE.LineBasicMaterial
      material.opacity = 0.6 + Math.sin(state.clock.elapsedTime * 2) * 0.2
    }
  })

  return (
    <line ref={mapRef} geometry={geometry}>
      <lineBasicMaterial
        color="#ff6b35"
        linewidth={3}
        transparent
        opacity={0.8}
        emissive="#ff6b35"
        emissiveIntensity={0.3}
      />
    </line>
  )
}
