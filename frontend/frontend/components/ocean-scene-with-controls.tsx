"use client"

import { useRef } from "react"
import { useFrame } from "@react-three/fiber"
import { OceanWithControls } from "@/components/ocean-with-controls"
import { OceanographicFloats } from "@/components/oceanographic-floats"
import { IndiaMap } from "@/components/india-map"
import { EnhancedOceanEffects } from "@/components/enhanced-ocean-effects"
import { OCEAN_BOUNDS } from "@/lib/oceanographic-data"
import type * as THREE from "three"

export function OceanSceneWithControls() {
  const groupRef = useRef<THREE.Group>(null)

  useFrame((state) => {
    if (groupRef.current) {
      // Subtle scene movement for dynamic feel
      groupRef.current.rotation.y = Math.sin(state.clock.elapsedTime * 0.05) * 0.01
    }
  })

  return (
    <group ref={groupRef}>
      <OceanWithControls bounds={OCEAN_BOUNDS} />
      <OceanographicFloats bounds={OCEAN_BOUNDS} />

      {/* India map overlay */}
      <IndiaMap />

      <EnhancedOceanEffects />

      {/* Enhanced atmospheric effects */}
      <fog attach="fog" args={["#4a90e2", 80, 800]} />

      {/* Enhanced lighting setup */}
      <ambientLight intensity={0.4} color="#87ceeb" />
      <directionalLight
        position={[100, 100, 50]}
        intensity={1.2}
        color="#ffffff"
        castShadow
        shadow-mapSize-width={2048}
        shadow-mapSize-height={2048}
      />
      <directionalLight position={[-50, 50, -50]} intensity={0.6} color="#ffd700" />
    </group>
  )
}
