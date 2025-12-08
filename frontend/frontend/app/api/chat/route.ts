import { type NextRequest, NextResponse } from "next/server"
import { BACKEND_URL } from "@/lib/config"

// This route handler provides the interface for Flask backend integration
export async function POST(request: NextRequest) {
  try {
    const { message, history } = await request.json()

    // Call backend using centralized base URL
    const flaskResponse = await fetch(
      `${BACKEND_URL}/chatbot?query=${encodeURIComponent(message)}`,
      {
        method: "GET",
        headers: {
          Authorization: `Bearer ${request.cookies.get("auth-token")?.value}`,
        },
      }
    )

    if (!flaskResponse.ok) {
      throw new Error("Flask backend error")
    }

    const data = await flaskResponse.json()

    // Mock response for development/demo fallback
    const mockResponse = generateMockResponse(message)

    return NextResponse.json({
      response: data.answer || mockResponse.response, // Flask returns "answer"
      data: mockResponse.data, // your backend does not send structured data yet
      suggestions: [], // not provided by backend
    })
  } catch (error) {
    console.error("Chat API error:", error)

    // Fallback mock response
    const mockResponse = generateMockResponse("default message")
    return NextResponse.json(mockResponse)
  }
}

// Mock response generator for development/demo purposes
function generateMockResponse(message: string) {
  const lowerMessage = message.toLowerCase()

  if (lowerMessage.includes("temperature")) {
    return {
      response: `Based on the latest ARGO float data, I found temperature measurements across your specified region. The average sea surface temperature is 18.5°C, with variations between 16.8°C and 19.2°C. The data shows a slight warming trend over the past 30 days.

Key findings:
• 3 active ARGO floats in the region
• Temperature range: 16.8°C - 19.2°C
• Average depth of measurements: 150m
• Data quality: Excellent (98% valid readings)

Would you like me to show you a detailed temperature profile or compare this with historical data?`,
      data: {
        parameter: "temperature",
        floats: [
          { id: "ARGO_001", temp: 18.5, lat: 35.2, lng: -120.5 },
          { id: "ARGO_002", temp: 16.8, lat: 40.1, lng: -125.3 },
          { id: "ARGO_003", temp: 19.2, lat: 32.8, lng: -118.2 },
        ],
        chart: true,
        locations: [
          { name: "Pacific Coast", lat: 35.2, lng: -120.5 },
          { name: "Northern Pacific", lat: 40.1, lng: -125.3 },
        ],
      },
    }
  }

  if (lowerMessage.includes("salinity")) {
    return {
      response: `Here's the salinity data from our ARGO float network. The current measurements show salinity levels ranging from 33.9 to 34.5 PSU (Practical Salinity Units), which are within normal ranges for this oceanic region.

Salinity Analysis:
• Average salinity: 34.2 PSU
• Range: 33.9 - 34.5 PSU
• Measurement depth: 120-200m
• All readings within expected parameters

The slight variations are typical for this region and season. The data indicates healthy ocean conditions with no unusual salinity anomalies detected.`,
      data: {
        parameter: "salinity",
        region: "Pacific Ocean",
        floats: 3,
        chart: true,
      },
    }
  }

  if (lowerMessage.includes("float") || lowerMessage.includes("argo")) {
    return {
      response: `I found information about ARGO floats in our database. Currently, we have 3 floats in the monitoring area:

ARGO Float Status:
• ARGO_001: Active, last transmission 2 minutes ago
• ARGO_002: Active, completed deep dive cycle 1 hour ago  
• ARGO_003: Inactive, missed scheduled transmission

The active floats are providing real-time oceanographic data including temperature, salinity, and pressure measurements. ARGO_003 requires attention as it hasn't transmitted in over 15 minutes.

Would you like detailed information about a specific float or help troubleshooting the inactive one?`,
      data: {
        floats: [
          { id: "ARGO_001", status: "active", lastUpdate: "2 minutes ago" },
          { id: "ARGO_002", status: "active", lastUpdate: "1 hour ago" },
          { id: "ARGO_003", status: "inactive", lastUpdate: "15 minutes ago" },
        ],
        locations: [
          { name: "Float ARGO_001", lat: 35.2, lng: -120.5 },
          { name: "Float ARGO_002", lat: 40.1, lng: -125.3 },
          { name: "Float ARGO_003", lat: 32.8, lng: -118.2 },
        ],
      },
    }
  }

  // Default response
  return {
    response: `I understand you're asking about "${message}". I can help you explore oceanographic data, analyze ARGO float measurements, and provide insights about ocean conditions.

Here are some things I can help you with:
• Temperature and salinity analysis
• ARGO float status and locations
• Ocean data trends and patterns
• Data quality assessments
• Regional ocean condition reports

Could you be more specific about what oceanographic data you'd like to explore? For example, you could ask about temperature trends, salinity levels, or specific ARGO float information.`,
    data: null,
  }
}
