"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Globe2, Palette, Layers } from "lucide-react";
import Link from "next/link";
import { Sidebar } from "@/components/dashboard/sidebar";

// Map style options for Mapbox GL JS
const MAP_STYLES = [
  { id: "satellite", label: "Satellite", value: "mapbox://styles/mapbox/satellite-v9" },
  { id: "terrain", label: "Terrain", value: "mapbox://styles/mapbox/outdoors-v11" },
  { id: "dark", label: "Dark Ocean", value: "mapbox://styles/mapbox/dark-v10" },
  { id: "light", label: "Light", value: "mapbox://styles/mapbox/light-v10" },
];

// Theme options
const THEMES = [
  { id: "dark", label: "Dark" },
  { id: "light", label: "Light" },
  { id: "ocean", label: "Ocean Blue" },
];

export default function SettingsPage() {
  const [mapStyle, setMapStyle] = useState("dark");
  const [theme, setTheme] = useState("dark");

  const handleSave = () => {
    // Save preferences (localStorage, context, or API)
    alert("Settings saved!");
  };

  return (
    <div className="min-h-screen w-full bg-black text-white p-0 m-0 overflow-x-hidden">
      {/* Background effects */}
        <Sidebar/>
      <div className="pointer-events-none fixed inset-0 z-[1] opacity-[0.09] bg-[url('https://grainy-gradients.vercel.app/noise.svg')] mix-blend-soft-light" />
      <div className="absolute top-0 left-1/2 -translate-x-1/2 w-[900px] h-[900px] bg-[#00aaff]/20 blur-[180px] rounded-full" />
      <div className="absolute bottom-[-200px] right-[-150px] w-[600px] h-[600px] bg-[#ff006e]/20 blur-[200px] rounded-full" />
      <div className="absolute top-[200px] left-[-200px] w-[500px] h-[500px] bg-[#3a86ff]/20 blur-[200px] rounded-full" />

      <main className="relative z-[5] max-w-4xl mx-auto pt-12 px-0">
        <div className="flex items-center gap-4 mb-8">
          <Link href="/" className="text-white/60 hover:text-white transition-colors">
            ← Back to Home
          </Link>
          <h1 className="text-3xl font-extralight tracking-tight">
            <span className="bg-clip-text text-transparent bg-gradient-to-b from-white to-white/60">
              Settings
            </span>
          </h1>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {/* Map Style Card */}
          <Card className="bg-white/[0.04] backdrop-blur-xl border border-white/10 shadow-lg">
            <CardHeader>
              <div className="flex items-center gap-3">
                <Globe2 className="w-5 h-5 text-white/70" />
                <CardTitle className="text-white/90">Map Style</CardTitle>
              </div>
            </CardHeader>
            <CardContent>
              <Select value={mapStyle} onValueChange={setMapStyle}>
                <SelectTrigger className="bg-white/[0.06] border-white/20 text-white">
                  <SelectValue placeholder="Select map style" />
                </SelectTrigger>
                <SelectContent
                  className="bg-black/90 border-white/10"
                  // Add overflow-hidden to prevent layout shift
                  style={{ overflow: "hidden" }}
                >
                  {MAP_STYLES.map((style) => (
                    <SelectItem
                      key={style.id}
                      value={style.id}
                      className="text-white/80 hover:bg-white/[0.06]"
                    >
                      {style.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </CardContent>
          </Card>

          {/* Theme Card */}
          <Card className="bg-white/[0.04] backdrop-blur-xl border border-white/10 shadow-lg">
            <CardHeader>
              <div className="flex items-center gap-3">
                <Palette className="w-5 h-5 text-white/70" />
                <CardTitle className="text-white/90">Theme</CardTitle>
              </div>
            </CardHeader>
            <CardContent>
              <Select value={theme} onValueChange={setTheme}>
                <SelectTrigger className="bg-white/[0.06] border-white/20 text-white">
                  <SelectValue placeholder="Select theme" />
                </SelectTrigger>
                <SelectContent
                  className="bg-black/90 border-white/10"
                  // Add overflow-hidden to prevent layout shift
                  style={{ overflow: "hidden" }}
                >
                  {THEMES.map((t) => (
                    <SelectItem
                      key={t.id}
                      value={t.id}
                      className="text-white/80 hover:bg-white/[0.06]"
                    >
                      {t.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </CardContent>
          </Card>
        </div>

        <div className="mt-8 flex justify-end">
          <Button
            onClick={handleSave}
            className="px-6 py-2 rounded-full bg-gradient-to-r from-[#00aaff] to-[#3a86ff] text-white shadow-[0_0_25px_rgba(0,170,255,0.4)] hover:brightness-110"
          >
            Save Settings
          </Button>
        </div>
      </main>
    </div>
  );
}
