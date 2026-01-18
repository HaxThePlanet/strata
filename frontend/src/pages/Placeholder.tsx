import { useLocation } from 'react-router-dom'
import { Construction } from 'lucide-react'

export default function Placeholder() {
  const location = useLocation()

  // Extract page name from path (e.g., "/workers" -> "Workers")
  const pageName = location.pathname
    .replace('/', '')
    .replace(/-/g, ' ')
    .split(' ')
    .map(word => word.charAt(0).toUpperCase() + word.slice(1))
    .join(' ')

  return (
    <div className="flex flex-col items-center justify-center min-h-[60vh]">
      <div className="card max-w-md w-full text-center">
        <div className="flex justify-center mb-6">
          <div className="p-4 rounded-full bg-primary-600/20 border border-primary-500/30">
            <Construction className="h-12 w-12 text-primary-400" />
          </div>
        </div>
        <h1 className="text-2xl font-bold text-white mb-2">{pageName}</h1>
        <p className="text-white/60 mb-6">
          This feature is coming soon. We're working hard to bring you powerful
          tools for managing your mining operations.
        </p>
        <div className="flex items-center justify-center gap-2 text-sm text-white/40">
          <span className="h-2 w-2 rounded-full bg-amber-400 animate-pulse" />
          Under Development
        </div>
      </div>
    </div>
  )
}
