"use client"

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Label } from "@/components/ui/label"
import { Slider } from "@/components/ui/slider"
import { Button } from "@/components/ui/button"
import { Filter, RotateCcw } from "lucide-react"

interface DataFiltersProps {
  selectedRegion: string
  selectedParameter: string
  dateRange: number
  onFilterChange: (filters: { region: string; parameter: string; days: number }) => void
}

export function DataFilters({ selectedRegion, selectedParameter, dateRange, onFilterChange }: DataFiltersProps) {
  const handleRegionChange = (region: string) => {
    onFilterChange({ region, parameter: selectedParameter, days: dateRange })
  }

  const handleParameterChange = (parameter: string) => {
    onFilterChange({ region: selectedRegion, parameter, days: dateRange })
  }

  const handleDateRangeChange = (days: number[]) => {
    onFilterChange({ region: selectedRegion, parameter: selectedParameter, days: days[0] })
  }

  const handleReset = () => {
    onFilterChange({ region: "global", parameter: "temperature", days: 30 })
  }

  return (
    <Card className="glass-card">
      <CardHeader className="pb-3">
        <CardTitle className="flex items-center text-lg">
          <Filter className="w-4 h-4 mr-2 text-primary" />
          Data Filters
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-6">
        {/* Region Filter */}
        <div className="space-y-2">
          <Label htmlFor="region-select">Region</Label>
          <Select value={selectedRegion} onValueChange={handleRegionChange}>
            <SelectTrigger id="region-select">
              <SelectValue placeholder="Select region" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="global">Global Ocean</SelectItem>
              <SelectItem value="pacific">Pacific Ocean</SelectItem>
              <SelectItem value="atlantic">Atlantic Ocean</SelectItem>
              <SelectItem value="indian">Indian Ocean</SelectItem>
              <SelectItem value="arctic">Arctic Ocean</SelectItem>
              <SelectItem value="southern">Southern Ocean</SelectItem>
            </SelectContent>
          </Select>
        </div>

        {/* Parameter Filter */}
        <div className="space-y-2">
          <Label htmlFor="parameter-select">Parameter</Label>
          <Select value={selectedParameter} onValueChange={handleParameterChange}>
            <SelectTrigger id="parameter-select">
              <SelectValue placeholder="Select parameter" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="temperature">Temperature</SelectItem>
              <SelectItem value="salinity">Salinity</SelectItem>
              <SelectItem value="pressure">Pressure</SelectItem>
              <SelectItem value="oxygen">Dissolved Oxygen</SelectItem>
              <SelectItem value="ph">pH Level</SelectItem>
              <SelectItem value="chlorophyll">Chlorophyll</SelectItem>
            </SelectContent>
          </Select>
        </div>

        {/* Date Range Filter */}
        <div className="space-y-3">
          <Label>Time Range: Last {dateRange} days</Label>
          <Slider
            value={[dateRange]}
            onValueChange={handleDateRangeChange}
            max={365}
            min={1}
            step={1}
            className="w-full"
          />
          <div className="flex justify-between text-xs text-muted-foreground">
            <span>1 day</span>
            <span>6 months</span>
            <span>1 year</span>
          </div>
        </div>

        {/* Depth Range */}
        <div className="space-y-2">
          <Label htmlFor="depth-select">Depth Range</Label>
          <Select defaultValue="all">
            <SelectTrigger id="depth-select">
              <SelectValue placeholder="Select depth" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Depths</SelectItem>
              <SelectItem value="surface">Surface (0-50m)</SelectItem>
              <SelectItem value="shallow">Shallow (50-200m)</SelectItem>
              <SelectItem value="intermediate">Intermediate (200-1000m)</SelectItem>
              <SelectItem value="deep">Deep (1000m+)</SelectItem>
            </SelectContent>
          </Select>
        </div>

        {/* Reset Button */}
        <Button variant="outline" onClick={handleReset} className="w-full bg-transparent">
          <RotateCcw className="w-4 h-4 mr-2" />
          Reset Filters
        </Button>
      </CardContent>
    </Card>
  )
}
