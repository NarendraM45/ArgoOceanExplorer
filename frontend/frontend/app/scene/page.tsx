"use client"

import { Suspense, useState, useCallback } from "react"
import dynamic from "next/dynamic"
import { LoadingScreen } from "@/components/loading-screen"
import { INDIAN_OCEAN_DATA } from "@/lib/oceanographic-data"

const OceanSceneClient = dynamic(() => import("@/components/ocean-scene-client"), {
  ssr: false,
  loading: () => <LoadingScreen />,
})

export default function ScenePage() {
  const [autoRotate, setAutoRotate] = useState(false)
  const [focusPoint, setFocusPoint] = useState<[number, number, number] | undefined>()

  const handleAutoRotateToggle = useCallback((enabled: boolean) => {
    setAutoRotate(enabled)
  }, [])

  const handleResetCamera = useCallback(() => {
    setFocusPoint([0, 0, 0])
    setAutoRotate(false)
  }, [])

  const handleFocusFloat = useCallback((floatId: string) => {
    // Find float and focus camera on it
    const floatData = INDIAN_OCEAN_DATA.find((f) => f.id === floatId)
    if (floatData) {
      // Convert lat/lon to world coordinates for focus
      const x = ((floatData.lon - 40) / (100 - 40) - 0.5) * 120
      const z = ((floatData.lat - -30) / (25 - -30) - 0.5) * 110
      setFocusPoint([x, 5, z])
    }
  }, [])

  return (
    <div className="w-full h-screen relative bg-black text-white overflow-hidden">
      {/* Home-style grain + blobs */}
      <div className="pointer-events-none fixed inset-0 z-0 opacity-[0.09] bg-[url('https://grainy-gradients.vercel.app/noise.svg')] mix-blend-soft-light" />
      <div className="fixed top-0 left-1/2 -translate-x-1/2 w-[900px] h-[900px] bg-[#00aaff]/20 blur-[180px] rounded-full z-0 pointer-events-none" />
      <div className="fixed bottom-[-200px] right-[-150px] w-[600px] h-[600px] bg-[#ff006e]/20 blur-[200px] rounded-full z-0 pointer-events-none" />
      <div className="fixed top-[200px] left-[-200px] w-[500px] h-[500px] bg-[#3a86ff]/20 blur-[200px] rounded-full z-0 pointer-events-none" />

      {/* 3D Scene - lifted above blobs */}
      <div className="relative z-10 w-full h-full">
        <Suspense fallback={<LoadingScreen />}>
          <OceanSceneClient
            autoRotate={autoRotate}
            focusPoint={focusPoint}
            onAutoRotateToggle={handleAutoRotateToggle}
            onResetCamera={handleResetCamera}
            onFocusFloat={handleFocusFloat}
            floatCount={INDIAN_OCEAN_DATA.length}
          />
        </Suspense>
      </div>
    </div>
  )
}