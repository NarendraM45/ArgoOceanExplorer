"use client";

import { Sidebar } from "@/components/dashboard/sidebar";

export default function OceanLabPage() {
  return (
    <div className="relative min-h-screen w-full overflow-hidden bg-black text-white">
      {/* same background theme as home/dashboard */}
      <div className="pointer-events-none fixed inset-0 z-0 opacity-[0.09] bg-[url('https://grainy-gradients.vercel.app/noise.svg')] mix-blend-soft-light" />
      <div className="absolute top-0 left-1/2 -translate-x-1/2 w-[900px] h-[900px] bg-[#00aaff]/20 blur-[180px] rounded-full" />
      <div className="absolute bottom-[-200px] right-[-150px] w-[600px] h-[600px] bg-[#ff006e]/20 blur-[200px] rounded-full" />
      <div className="absolute top-[200px] left-[-200px] w-[500px] h-[500px] bg-[#3a86ff]/20 blur-[200px] rounded-full" />

      <div className="relative z-10 flex">
        <Sidebar />

        <div className="flex-1 lg:ml-64 flex flex-col min-h-screen">
          <header className="bg-[#0B0B0C]/70 backdrop-blur-xl border-b border-white/10 sticky top-0 z-40 shadow-[0_0_20px_rgba(0,0,0,0.4)]">
            <div className="px-6 py-4 flex items-center justify-between">
              <h1 className="text-3xl font-bold text-white">Argo Ocean Lab (Streamlit)</h1>
              <p className="text-sm text-white/60">
                Advanced AI + visualization powered by the Python dashboard
              </p>
            </div>
          </header>

          <main className="flex-1">
            <iframe
              src="http://localhost:8501"
              className="w-full h-[calc(100vh-64px)] border-0"
              title="Argo Streamlit Dashboard"
            />
          </main>
        </div>
      </div>
    </div>
  );
}
