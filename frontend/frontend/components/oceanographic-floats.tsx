"use client"

import { useState } from "react"
import { EnhancedFloat } from "@/components/enhanced-float"
import { EnhancedFloatTooltip } from "@/components/enhanced-float-tooltip"
import {
  INDIAN_OCEAN_DATA,
  type OCEAN_BOUNDS,
  convertToWorldCoords,
  type OceanographicData,
} from "@/lib/oceanographic-data"

interface OceanographicFloatsProps {
  bounds: typeof OCEAN_BOUNDS
}

export function OceanographicFloats({ bounds }: OceanographicFloatsProps) {
  const [selectedFloat, setSelectedFloat] = useState<OceanographicData | null>(null)

  return (
    <>
      {INDIAN_OCEAN_DATA.map((data) => {
        const { x, z } = convertToWorldCoords(data.lat, data.lon, bounds)
        return (
          <EnhancedFloat
            key={data.id}
            position={[x, 5, z]}
            data={data}
            onClick={() => setSelectedFloat(data)}
            isSelected={selectedFloat?.id === data.id}
          />
        )
      })}

      {selectedFloat && <EnhancedFloatTooltip data={selectedFloat} onClose={() => setSelectedFloat(null)} />}
    </>
  )
}
