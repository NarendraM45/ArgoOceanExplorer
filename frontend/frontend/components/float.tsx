"use client"

import { useRef, useState } from "react"
import { useFrame } from "@react-three/fiber"
import { Text } from "@react-three/drei"
import * as THREE from "three"

interface FloatProps {
  position: [number, number, number]
  data: {
    id: string
    salinity: number
    temperature: number
    location: string
  }
  onClick: () => void
  isSelected: boolean
}

export function Float({ position, data, onClick, isSelected }: FloatProps) {
  const meshRef = useRef<THREE.Mesh>(null)
  const [hovered, setHovered] = useState(false)

  useFrame((state) => {
    if (meshRef.current) {
      // Floating animation
      meshRef.current.position.y = position[1] + Math.sin(state.clock.elapsedTime * 2 + position[0]) * 0.5

      // Gentle rotation
      meshRef.current.rotation.y = state.clock.elapsedTime * 0.5

      // Scale effect when selected or hovered
      const targetScale = isSelected ? 1.3 : hovered ? 1.1 : 1.0
      meshRef.current.scale.lerp(new THREE.Vector3(targetScale, targetScale, targetScale), 0.1)
    }
  })

  // Color based on temperature (cooler = blue, warmer = red)
  const getTemperatureColor = (temp: number) => {
    const normalized = (temp - 20) / 15 // Normalize between 20-35°C
    return new THREE.Color().setHSL(0.6 - normalized * 0.6, 0.8, 0.5)
  }

  return (
    <group position={position}>
      <mesh
        ref={meshRef}
        onClick={onClick}
        onPointerOver={() => setHovered(true)}
        onPointerOut={() => setHovered(false)}
      >
        {/* Main float body */}
        <cylinderGeometry args={[1, 1.2, 3, 8]} />
        <meshStandardMaterial
          color={getTemperatureColor(data.temperature)}
          metalness={0.3}
          roughness={0.4}
          emissive={isSelected ? new THREE.Color(0x004466) : new THREE.Color(0x000000)}
          emissiveIntensity={isSelected ? 0.3 : 0}
        />
      </mesh>

      {/* Antenna */}
      <mesh position={[0, 2, 0]}>
        <cylinderGeometry args={[0.1, 0.1, 2, 6]} />
        <meshStandardMaterial color="#333333" />
      </mesh>

      {/* Sensor array */}
      <mesh position={[0, -2, 0]}>
        <sphereGeometry args={[0.8, 12, 8]} />
        <meshStandardMaterial color="#2a4d3a" metalness={0.7} roughness={0.3} />
      </mesh>

      {/* ID Label */}
      <Text
        position={[0, 4, 0]}
        fontSize={0.8}
        color="white"
        anchorX="center"
        anchorY="middle"
        font="/fonts/Geist-Bold.ttf"
      >
        {data.id.split("-")[1]}
      </Text>

      {/* Location label when hovered */}
      {hovered && (
        <Text
          position={[0, -4, 0]}
          fontSize={0.6}
          color="#66ccff"
          anchorX="center"
          anchorY="middle"
          font="/fonts/Geist-Regular.ttf"
        >
          {data.location}
        </Text>
      )}
    </group>
  )
}
