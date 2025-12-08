import { Sidebar } from "@/components/dashboard/sidebar"
import { OceanScene } from "@/components/ocean-scene"

const page = () => {
  return (
    <div className="min-h-screen relative bg-black text-white overflow-hidden">
      {/* Home-style grain + blobs */}
      <div className="pointer-events-none fixed inset-0 z-0 opacity-[0.09] bg-[url('https://grainy-gradients.vercel.app/noise.svg')] mix-blend-soft-light" />
      <div className="fixed top-0 left-1/2 -translate-x-1/2 w-[900px] h-[900px] bg-[#00aaff]/20 blur-[180px] rounded-full z-0 pointer-events-none" />
      <div className="fixed bottom-[-200px] right-[-150px] w-[600px] h-[600px] bg-[#ff006e]/20 blur-[200px] rounded-full z-0 pointer-events-none" />
      <div className="fixed top-[200px] left-[-200px] w-[500px] h-[500px] bg-[#3a86ff]/20 blur-[200px] rounded-full z-0 pointer-events-none" />

      {/* Layout */}
      <div className="relative z-10 flex">
        <Sidebar />
        
        <div className="flex-1 lg:ml-64 flex flex-col min-h-screen">
          {/* Header */}
          <header className="bg-[#0B0B0C]/70 backdrop-blur-xl border-b border-white/10 sticky top-0 z-40 shadow-[0_0_20px_rgba(0,0,0,0.4)]">
            <div className="px-6 py-4">
              <h1 className="text-2xl font-bold text-white">Data Analytics</h1>
            </div>
          </header>

          {/* Main Content */}
          <div className="flex-1 overflow-y-auto p-6 scrollbar-thin scrollbar-thumb-[#00aaff]/60 scrollbar-track-transparent hover:scrollbar-thumb-[#00aaff]/80">
            <p className="text-white/70 mb-6">Analyze and visualize oceanographic profile data here.</p>
            
            <div className="w-full h-[600px] rounded-2xl overflow-hidden border border-white/10 bg-white/[0.05] backdrop-blur-xl shadow-[0_0_40px_rgba(0,170,255,0.1)]">
              <OceanScene />
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

export default page
