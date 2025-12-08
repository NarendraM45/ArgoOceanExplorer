"use client"

import { useRef, useEffect } from "react"
import { useFrame, useThree } from "@react-three/fiber"
import type { OrbitControls as OrbitControlsImpl } from "three-stdlib"
import { OrbitControls } from "@react-three/drei"
import * as THREE from "three"

interface CameraControlsProps {
  autoRotate?: boolean
  focusPoint?: [number, number, number]
}

export function CameraControls({ autoRotate = false, focusPoint }: CameraControlsProps) {
  const controlsRef = useRef<OrbitControlsImpl>(null)
  const { camera } = useThree()

  useEffect(() => {
    if (focusPoint && controlsRef.current) {
      // Smoothly move camera to focus on a specific point
      const targetPosition = new THREE.Vector3(...focusPoint)
      controlsRef.current.target.copy(targetPosition)
      controlsRef.current.update()
    }
  }, [focusPoint])

  useFrame((state) => {
    if (controlsRef.current && autoRotate) {
      controlsRef.current.autoRotate = true
      controlsRef.current.autoRotateSpeed = 0.5
    }
  })

  return (
    <OrbitControls
      ref={controlsRef}
      enablePan={true}
      enableZoom={true}
      enableRotate={true}
      minDistance={15}
      maxDistance={800}
      minPolarAngle={0}
      maxPolarAngle={Math.PI / 2.1}
      maxAzimuthAngle={Number.POSITIVE_INFINITY}
      minAzimuthAngle={Number.NEGATIVE_INFINITY}
      enableDamping={true}
      dampingFactor={0.05}
      screenSpacePanning={false}
      autoRotate={autoRotate}
      autoRotateSpeed={0.5}
    />
  )
}
