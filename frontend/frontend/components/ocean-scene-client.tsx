"use client"

import { Canvas } from "@react-three/fiber"
import { Environment } from "@react-three/drei"
import { OceanSceneWithControls } from "@/components/ocean-scene-with-controls"
import { SceneUI } from "@/components/scene-ui"
import { CameraControls } from "@/components/camera-controls"

interface OceanSceneClientProps {
  autoRotate: boolean
  focusPoint: [number, number, number] | undefined
  onAutoRotateToggle: (enabled: boolean) => void
  onResetCamera: () => void
  onFocusFloat: (floatId: string) => void
  floatCount: number
}

export default function OceanSceneClient({
  autoRotate,
  focusPoint,
  onAutoRotateToggle,
  onResetCamera,
  onFocusFloat,
  floatCount,
}: OceanSceneClientProps) {
  return (
    <>
      <Canvas
        camera={{
          position: [0, 80, 120],
          fov: 60,
          near: 0.1,
          far: 2000,
        }}
        gl={{
          antialias: true,
          alpha: false,
          powerPreference: "high-performance",
        }}
      >
        <Environment preset="sunset" />
        <ambientLight intensity={0.4} />
        <directionalLight position={[100, 100, 50]} intensity={1.8} castShadow shadow-mapSize={[2048, 2048]} />
        <pointLight position={[0, 50, 0]} intensity={0.5} color="#66ccff" />

        <CameraControls autoRotate={autoRotate} focusPoint={focusPoint} />

        <OceanSceneWithControls />
      </Canvas>

      <SceneUI
        onAutoRotateToggle={onAutoRotateToggle}
        onResetCamera={onResetCamera}
        onFocusFloat={onFocusFloat}
        floatCount={floatCount}
      />
    </>
  )
}
