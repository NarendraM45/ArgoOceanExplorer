export function LoadingScreen() {
  return (
    <div className="w-full h-screen flex items-center justify-center bg-gradient-to-b from-sky-200 to-blue-900">
      <div className="text-center">
        <div className="animate-spin rounded-full h-16 w-16 border-b-2 border-white mx-auto mb-4"></div>
        <h2 className="text-white text-xl font-semibold">Loading Ocean Scene...</h2>
        <p className="text-blue-100 mt-2">Preparing oceanographic data visualization</p>
      </div>
    </div>
  )
}
