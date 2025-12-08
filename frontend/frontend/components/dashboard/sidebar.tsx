"use client";

import { useState } from "react";
import { usePathname } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import {
  Waves,
  BarChart3,
  MessageCircle,
  Settings,
  User,
  LogOut,
  Menu,
  X,
}
 from "lucide-react";
import Link from "next/link";

const navigation = [
  { name: "Dashboard", href: "/dashboard", icon: BarChart3 },
  { name: "Chat Assistant", href: "/chat", icon: MessageCircle },
  { name: "Float Monitoring", href: "/analyze", icon: Waves },
  { name: "Settings", href: "/settings", icon: Settings },
];

const THEME_COLOR = "#00aaff"; // Blue/Cyan color from home.tsx

export function Sidebar() {
  const [isMobileOpen, setIsMobileOpen] = useState(false);
  const pathname = usePathname();

  return (
    <>
      {/* Mobile Toggle */}
      <div className="lg:hidden fixed top-4 left-4 z-50">
        <Button
          variant="outline"
          size="sm"
          onClick={() => setIsMobileOpen(!isMobileOpen)}
          className="bg-white/10 backdrop-blur-xl border border-white/20 text-white hover:bg-white/20"
        >
          {isMobileOpen ? <X className="w-4 h-4" /> : <Menu className="w-4 h-4" />}
        </Button>
      </div>

      {isMobileOpen && (
        <div
          className="fixed inset-0 bg-black/70 backdrop-blur-sm z-40 lg:hidden"
          onClick={() => setIsMobileOpen(false)}
        />
      )}

      {/* SIDEBAR CONTAINER */}
      <div
        className={`fixed inset-y-0 left-0 z-40 w-64 
        bg-black/80 backdrop-blur-2xl 
        border-r border-white/10 
        transition-transform duration-300 ease-in-out
        lg:translate-x-0 ${
          isMobileOpen ? "translate-x-0" : "-translate-x-full"
        } 
        lg:fixed`} 
      >
        {/* Subtle Blue Glow Effect along the edge */}
        <div 
          className="absolute inset-y-0 right-0 w-20 opacity-20" 
          style={{ backgroundImage: `linear-gradient(to right, transparent, ${THEME_COLOR}15)` }}
        />
        
        <div className="flex flex-col h-full relative z-10">
          
          {/* Logo - Uses Theme Color for background */}
          <div className="flex items-center px-6 py-6 border-b border-white/10">
            <div 
              className="w-9 h-9 rounded-full flex items-center justify-center mr-3 backdrop-blur-xl" 
              style={{ backgroundColor: `${THEME_COLOR}30` }} 
            >
              <Waves className="w-4 h-4 text-white" />
            </div>
            <span className="text-lg font-serif font-bold text-white">
              Ocean Explorer
            </span>
          </div>

          {/* Navigation */}
          <nav className="flex-1 px-4 py-6 space-y-2">
            {navigation.map((item) => {
              const isActive = pathname === item.href;

              return (
                <Link key={item.name} href={item.href}>
                  <Button
                    variant={isActive ? "default" : "ghost"}
                    className={`
                      w-full justify-start rounded-xl 
                      text-white/80 
                      ${
                        isActive ? "" : "hover:bg-white/10 hover:text-white"
                      }
                    `}
                    // Theme Color for Active State (uses style prop for reliable glow/color application)
                    style={isActive ? {
                      backgroundColor: `${THEME_COLOR}20`, 
                      borderColor: `${THEME_COLOR}40`,     
                      borderWidth: '1px',
                      boxShadow: `0 0 15px ${THEME_COLOR}40`, 
                      color: 'white',
                    } : {}}
                  >
                    <item.icon className="w-4 h-4 mr-3" />
                    {item.name}
                  </Button>
                </Link>
              );
            })}
          </nav>

          {/* System Status */}
          <div className="px-4 py-4 border-t border-white/10">
            <div className="flex items-center justify-between mb-4">
              <span className="text-sm text-white/70">System Status</span>

              <Badge className="bg-green-500/20 text-green-400 border border-green-500/30">
                Online
              </Badge>
            </div>
            <div className="space-y-2 text-xs text-white/60">
              <div className="flex justify-between">
                <span>Active Floats:</span>
                <span>2,847</span>
              </div>
              <div className="flex justify-between">
                <span>Last Update:</span>
                <span>2 min ago</span>
              </div>
            </div>
          </div>

          {/* User Profile - Uses Theme Color for icon background */}
          <div className="px-4 py-4 border-t border-white/10">
            <div className="flex items-center mb-3">
              <div 
                className="w-8 h-8 rounded-full flex items-center justify-center mr-3 backdrop-blur-xl" 
                style={{ backgroundColor: `${THEME_COLOR}30` }} 
              >
                <User className="w-4 h-4 text-white" />
              </div>

              <div className="flex-1">
                <p className="text-sm font-medium text-white">Dr. Marine Scientist</p>
                <p className="text-xs text-white/50">scientist@ocean.org</p>
              </div>
            </div>

            <Button
              variant="ghost"
              size="sm"
              className="w-full justify-start text-white/70 hover:bg-white/10 hover:text-white"
            >
              <LogOut className="w-4 h-4 mr-2" />
              Sign Out
            </Button>
          </div>
        </div>
      </div>
    </>
  );
}