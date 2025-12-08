"use client"

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Activity, MapPin, AlertCircle, CheckCircle } from "lucide-react"

const activities = [
  {
    id: 1,
    type: "data_update",
    message: "ARGO_001 transmitted new profile data",
    timestamp: "2 minutes ago",
    status: "success",
    location: "35.2°N, 120.5°W",
  },
  {
    id: 2,
    type: "alert",
    message: "ARGO_003 missed scheduled transmission",
    timestamp: "15 minutes ago",
    status: "warning",
    location: "32.8°N, 118.2°W",
  },
  {
    id: 3,
    type: "data_update",
    message: "ARGO_002 completed deep dive cycle",
    timestamp: "1 hour ago",
    status: "success",
    location: "40.1°N, 125.3°W",
  },
  {
    id: 4,
    type: "system",
    message: "Daily data quality check completed",
    timestamp: "2 hours ago",
    status: "success",
    location: "Global",
  },
]

export function RecentActivity() {
  return (
    <Card className="glass-card">
      <CardHeader>
        <CardTitle className="flex items-center">
          <Activity className="w-5 h-5 mr-2 text-primary" />
          Recent Activity
        </CardTitle>
      </CardHeader>
      <CardContent>
        <div className="space-y-4">
          {activities.map((activity) => (
            <div key={activity.id} className="flex items-start space-x-3 p-3 rounded-lg bg-muted/30">
              <div className="flex-shrink-0 mt-0.5">
                {activity.status === "success" ? (
                  <CheckCircle className="w-4 h-4 text-green-500" />
                ) : (
                  <AlertCircle className="w-4 h-4 text-yellow-500" />
                )}
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium text-foreground">{activity.message}</p>
                <div className="flex items-center mt-1 space-x-2">
                  <span className="text-xs text-muted-foreground">{activity.timestamp}</span>
                  <div className="flex items-center text-xs text-muted-foreground">
                    <MapPin className="w-3 h-3 mr-1" />
                    {activity.location}
                  </div>
                </div>
              </div>
              <Badge
                variant={activity.status === "success" ? "default" : "secondary"}
                className={
                  activity.status === "success"
                    ? "bg-green-500/20 text-green-400 border-green-500/30"
                    : "bg-yellow-500/20 text-yellow-400 border-yellow-500/30"
                }
              >
                {activity.type.replace("_", " ")}
              </Badge>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  )
}
