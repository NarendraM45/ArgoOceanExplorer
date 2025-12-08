"use client"

import { useRef } from "react"
import { useFrame } from "@react-three/fiber"
import { Points, PointMaterial } from "@react-three/drei"
import type * as THREE from "three"

export function EnhancedOceanEffects() {
  const particlesRef = useRef<THREE.Points>(null)

  // Create underwater particles
  const particleCount = 1000
  const positions = new Float32Array(particleCount * 3)

  for (let i = 0; i < particleCount; i++) {
    positions[i * 3] = (Math.random() - 0.5) * 200
    positions[i * 3 + 1] = Math.random() * -20 - 5
    positions[i * 3 + 2] = (Math.random() - 0.5) * 200
  }

  useFrame((state) => {
    if (particlesRef.current) {
      particlesRef.current.rotation.y = state.clock.elapsedTime * 0.02

      // Animate particles floating upward
      const positions = particlesRef.current.geometry.attributes.position.array as Float32Array
      for (let i = 0; i < particleCount; i++) {
        positions[i * 3 + 1] += 0.01
        if (positions[i * 3 + 1] > 2) {
          positions[i * 3 + 1] = -25
        }
      }
      particlesRef.current.geometry.attributes.position.needsUpdate = true
    }
  })

  return (
    <Points ref={particlesRef}>
      <bufferGeometry>
        <bufferAttribute attach="attributes-position" count={particleCount} array={positions} itemSize={3} />
      </bufferGeometry>
      <PointMaterial size={0.5} color="#87ceeb" transparent opacity={0.6} sizeAttenuation />
    </Points>
  )
}
