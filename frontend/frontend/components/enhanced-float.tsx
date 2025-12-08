"use client"

import { useRef, useState } from "react"
import { useFrame } from "@react-three/fiber"
import { Text, Cylinder, Sphere } from "@react-three/drei"
import * as THREE from "three"
import type { OceanographicData } from "@/lib/oceanographic-data"

interface EnhancedFloatProps {
  position: [number, number, number]
  data: OceanographicData
  onClick: () => void
  isSelected: boolean
}

export function EnhancedFloat({ position, data, onClick, isSelected }: EnhancedFloatProps) {
  const groupRef = useRef<THREE.Group>(null)
  const [hovered, setHovered] = useState(false)

  useFrame((state) => {
    if (groupRef.current) {
      // Floating animation based on wave height
      const waveOffset = data.waveHeight * 0.5
      groupRef.current.position.y = position[1] + Math.sin(state.clock.elapsedTime * 2 + position[0]) * waveOffset

      // Rotation based on current direction
      const targetRotation = (data.currentDirection * Math.PI) / 180
      groupRef.current.rotation.y = THREE.MathUtils.lerp(groupRef.current.rotation.y, targetRotation, 0.02)

      // Scale effect
      const targetScale = isSelected ? 1.4 : hovered ? 1.2 : 1.0
      groupRef.current.scale.lerp(new THREE.Vector3(targetScale, targetScale, targetScale), 0.1)
    }
  })

  // Color based on multiple parameters
  const getFloatColor = () => {
    const tempNorm = (data.temperature - 20) / 15
    const salinityNorm = (data.salinity - 30) / 6
    const phNorm = (data.ph - 7) / 2

    // Blend colors based on parameters
    const r = tempNorm * 0.8 + 0.2
    const g = salinityNorm * 0.6 + phNorm * 0.4
    const b = (1 - tempNorm) * 0.8 + 0.2

    return new THREE.Color(r, g, b)
  }

  return (
    <group
      ref={groupRef}
      position={position}
      onClick={onClick}
      onPointerOver={() => setHovered(true)}
      onPointerOut={() => setHovered(false)}
    >
      {/* Main float body with enhanced materials */}
      <Cylinder args={[1, 1.2, 3, 12]} position={[0, 0, 0]}>
        <meshStandardMaterial
          color={getFloatColor()}
          metalness={0.4}
          roughness={0.3}
          emissive={isSelected ? new THREE.Color(0x004466) : new THREE.Color(0x000000)}
          emissiveIntensity={isSelected ? 0.4 : 0}
        />
      </Cylinder>

      {/* Communication antenna */}
      <Cylinder args={[0.08, 0.08, 2.5, 8]} position={[0, 2.5, 0]}>
        <meshStandardMaterial color="#1a1a1a" metalness={0.8} roughness={0.2} />
      </Cylinder>

      {/* Sensor dome */}
      <Sphere args={[0.9, 16, 12]} position={[0, -2.2, 0]}>
        <meshStandardMaterial color="#2a4d3a" metalness={0.7} roughness={0.2} transparent opacity={0.8} />
      </Sphere>

      {/* Current direction indicator */}
      <Cylinder args={[0.1, 0.05, 1.5, 6]} position={[0, 0, 1.5]} rotation={[Math.PI / 2, 0, 0]}>
        <meshStandardMaterial color="#ff6b35" emissive="#ff6b35" emissiveIntensity={0.2} />
      </Cylinder>

      {/* Data quality indicators (small lights) */}
      <Sphere args={[0.15, 8, 6]} position={[0.8, 1, 0]}>
        <meshStandardMaterial
          color={data.dissolvedOxygen > 6 ? "#00ff00" : "#ff0000"}
          emissive={data.dissolvedOxygen > 6 ? "#00ff00" : "#ff0000"}
          emissiveIntensity={0.5}
        />
      </Sphere>

      {/* Float ID */}
      <Text
        position={[0, 4.5, 0]}
        fontSize={0.9}
        color="white"
        anchorX="center"
        anchorY="middle"
        font="/fonts/Geist-Bold.ttf"
      >
        {data.id.split("-")[1]}
      </Text>

      {/* Location and status when hovered */}
      {hovered && (
        <>
          <Text
            position={[0, -4.5, 0]}
            fontSize={0.7}
            color="#66ccff"
            anchorX="center"
            anchorY="middle"
            font="/fonts/Geist-Regular.ttf"
          >
            {data.location}
          </Text>
          <Text
            position={[0, -5.5, 0]}
            fontSize={0.5}
            color="#99ddff"
            anchorX="center"
            anchorY="middle"
            font="/fonts/Geist-Regular.ttf"
          >
            {data.temperature}°C | {data.salinity} PSU
          </Text>
        </>
      )}
    </group>
  )
}
