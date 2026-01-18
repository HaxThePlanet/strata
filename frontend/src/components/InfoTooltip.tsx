import { HelpCircle } from 'lucide-react'
import { useState } from 'react'

interface InfoTooltipProps {
  text: string
}

export default function InfoTooltip({ text }: InfoTooltipProps) {
  const [isVisible, setIsVisible] = useState(false)

  return (
    <div className="relative inline-block">
      <HelpCircle
        className="h-4 w-4 text-white/40 cursor-help hover:text-white/60 transition-colors"
        onMouseEnter={() => setIsVisible(true)}
        onMouseLeave={() => setIsVisible(false)}
      />
      {isVisible && (
        <div className="absolute bottom-full left-1/2 -translate-x-1/2 mb-2 z-50">
          <div className="bg-[#1C1C1E] border border-white/20 rounded-lg px-3 py-2 text-xs text-white/80 whitespace-nowrap shadow-lg">
            {text}
          </div>
          <div className="absolute top-full left-1/2 -translate-x-1/2 -mt-1">
            <div className="border-4 border-transparent border-t-[#1C1C1E]" />
          </div>
        </div>
      )}
    </div>
  )
}
