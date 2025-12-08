
"use client";
import Link from "next/link";
import { ChartArea, LocateIcon, MessageCircle } from "lucide-react";
import Logo from "./Logo";

export default function Home() {
  return (
    <div className="relative min-h-screen w-full overflow-hidden bg-black text-white">
      <div className="pointer-events-none fixed inset-0 z-[1] opacity-[0.09] bg-[url('https://grainy-gradients.vercel.app/noise.svg')] mix-blend-soft-light" />
      <div className="absolute top-0 left-1/2 -translate-x-1/2 w-[900px] h-[900px] bg-[#00aaff]/20 blur-[180px] rounded-full"></div>
      <div className="absolute bottom-[-200px] right-[-150px] w-[600px] h-[600px] bg-[#ff006e]/20 blur-[200px] rounded-full"></div>
      <div className="absolute top-[200px] left-[-200px] w-[500px] h-[500px] bg-[#3a86ff]/20 blur-[200px] rounded-full"></div>

      {/* HERO SECTION */}
      <section className="relative z-[5] w-full h-screen flex flex-col items-center justify-center text-center px-6">

        {/* Title + Logo */}
        <div className="flex items-center gap-4">
          <Logo />
          <h1 className="text-7xl font-extralight tracking-tight leading-[1.1]">
            <span className="bg-clip-text text-transparent bg-gradient-to-b from-white to-white/60">
              Argo Ocean Explorer
            </span>
          </h1>
        </div>

        <p className="mt-4 text-lg text-white/70 tracking-wide">
          Dive into Ocean Intelligence
        </p>

        <div className="w-24 h-[1px] bg-white/20 my-8"></div>

        {/* NAVIGATION CARDS */}
        <div className="mt-6 flex flex-wrap gap-8 justify-center">

          {[
            {
              icon: <LocateIcon className="w-6 h-6" />,
              title: "Interactive Maps",
              desc: "Explore real-time ARGO float positions and ocean maps.",
              href: "/analyze",
            },
            {
              icon: <MessageCircle className="w-6 h-6" />,
              title: "AI-Powered Chat",
              desc: "Ask ocean-related questions with intelligent responses.",
              href: "/chat",
            },
            {
              icon: <ChartArea className="w-6 h-6" />,
              title: "Data Analytics",
              desc: "Visualize ocean temperature, salinity, and depth profiles.",
              href: "/dashboard",
            },
          ].map((item, i) => (
            <Link
              key={i}
              href={item.href}
              className="
                group relative w-[280px] min-h-[180px] p-6 rounded-2xl
                bg-white/[0.05] backdrop-blur-xl border border-white/10
                hover:bg-white/[0.08] transition-all duration-500
                flex flex-col items-center text-center gap-3
                hover:-translate-y-2 hover:shadow-[0_0_40px_rgba(255,255,255,0.08)]
              "
            >
              <div className="text-white/90 group-hover:text-white transition-colors duration-300">
                {item.icon}
              </div>

              <p className="text-base font-medium text-white/90 group-hover:text-white duration-300">
                {item.title}
              </p>

              <p className="text-xs text-white/60 group-hover:text-white/80 leading-relaxed px-1">
                {item.desc}
              </p>

              <div className="absolute inset-0 rounded-2xl opacity-0 group-hover:opacity-20 transition-all bg-gradient-to-tr from-white/10 to-transparent"></div>
            </Link>
          ))}
        </div>
      </section>
    </div>
  );
}
