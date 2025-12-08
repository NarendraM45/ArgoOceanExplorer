"use client"

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Waves, Activity, Thermometer, Droplets } from "lucide-react"

interface ArgoFloat {
  id: string
  status: "active" | "inactive"
  temperature: number
  salinity: number
}

interface StatsCardsProps {
  floats: ArgoFloat[]
}

export function StatsCards({ floats }: StatsCardsProps) {
  const activeFloats = floats.filter((f) => f.status === "active").length
  const avgTemperature = floats.reduce((sum, f) => sum + f.temperature, 0) / floats.length
  const avgSalinity = floats.reduce((sum, f) => sum + f.salinity, 0) / floats.length

  const stats = [
    {
      title: "Active Floats",
      value: activeFloats.toString(),
      total: floats.length,
      icon: Waves,
      color: "text-primary",
      bgColor: "bg-primary/10",
    },
    {
      title: "Data Points",
      value: "2.8K",
      subtitle: "Last 24h",
      icon: Activity,
      color: "text-accent",
      bgColor: "bg-accent/10",
    },
    {
      title: "Avg Temperature",
      value: `${avgTemperature.toFixed(1)}°C`,
      subtitle: "Current",
      icon: Thermometer,
      color: "text-orange-500",
      bgColor: "bg-orange-500/10",
    },
    {
      title: "Avg Salinity",
      value: `${avgSalinity.toFixed(1)} PSU`,
      subtitle: "Current",
      icon: Droplets,
      color: "text-blue-500",
      bgColor: "bg-blue-500/10",
    },
  ]

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
      {stats.map((stat, index) => (
        <Card key={index} className="glass-card">
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">{stat.title}</CardTitle>
            <div className={`p-2 rounded-full ${stat.bgColor}`}>
              <stat.icon className={`w-4 h-4 ${stat.color}`} />
            </div>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{stat.value}</div>
            {stat.total && (
              <div className="flex items-center mt-1">
                <Badge variant="secondary" className="text-xs">
                  {stat.total} total
                </Badge>
              </div>
            )}
            {stat.subtitle && <p className="text-xs text-muted-foreground mt-1">{stat.subtitle}</p>}
          </CardContent>
        </Card>
      ))}
    </div>
  )
}
