import clsx from 'clsx'
import { Cpu, AlertTriangle, XCircle, CheckCircle } from 'lucide-react'

interface Hashboard {
  id: number
  status: 'ok' | 'warning' | 'error' | 'offline'
  temperature: number
  chipTemp: number
  hashrate: number // TH/s
  chips: { total: number; active: number }
  voltage: number
  frequency: number
}

interface HashboardVisualizationProps {
  hashboards: Hashboard[]
  layout?: 'horizontal' | 'vertical' | 'grid'
  showDetails?: boolean
}

const statusConfig = {
  ok: {
    bg: 'bg-green-500/10',
    border: 'border-green-500/30',
    text: 'text-green-400',
    icon: CheckCircle,
  },
  warning: {
    bg: 'bg-yellow-500/10',
    border: 'border-yellow-500/30',
    text: 'text-yellow-400',
    icon: AlertTriangle,
  },
  error: {
    bg: 'bg-red-500/10',
    border: 'border-red-500/30',
    text: 'text-red-400',
    icon: XCircle,
  },
  offline: {
    bg: 'bg-white/5',
    border: 'border-white/10',
    text: 'text-white/30',
    icon: XCircle,
  },
}

export default function HashboardVisualization({
  hashboards,
  layout = 'horizontal',
  showDetails = true,
}: HashboardVisualizationProps) {
  const layoutClasses = {
    horizontal: 'flex gap-3',
    vertical: 'flex flex-col gap-3',
    grid: 'grid grid-cols-2 gap-3',
  }

  return (
    <div className={layoutClasses[layout]}>
      {hashboards.map((board) => {
        const config = statusConfig[board.status]
        const StatusIcon = config.icon
        const chipPercent = (board.chips.active / board.chips.total) * 100

        return (
          <div
            key={board.id}
            className={clsx(
              'flex-1 rounded-lg border p-4 transition-all duration-200 backdrop-blur-md glass-shine glass-hover-glow',
              config.bg,
              config.border,
              board.status === 'ok' && 'hover:border-green-500/50'
            )}
          >
            {/* Header */}
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-2">
                <Cpu className={clsx('w-4 h-4', config.text)} />
                <span className="font-medium text-white">Board {board.id}</span>
              </div>
              <StatusIcon className={clsx('w-4 h-4', config.text)} />
            </div>

            {/* Hashrate */}
            <div className="mb-3">
              <p className="text-2xl font-bold text-white">{board.hashrate.toFixed(1)}</p>
              <p className="text-xs text-white/50">TH/s</p>
            </div>

            {showDetails && (
              <>
                {/* Temperature */}
                <div className="grid grid-cols-2 gap-2 mb-3">
                  <div className="glass-inset rounded p-2">
                    <p className="text-xs text-white/50 mb-1">PCB Temp</p>
                    <p className={clsx(
                      'text-lg font-semibold',
                      board.temperature > 85 ? 'text-red-400' :
                      board.temperature > 75 ? 'text-yellow-400' : 'text-white'
                    )}>
                      {board.temperature}°C
                    </p>
                  </div>
                  <div className="glass-inset rounded p-2">
                    <p className="text-xs text-white/50 mb-1">Chip Temp</p>
                    <p className={clsx(
                      'text-lg font-semibold',
                      board.chipTemp > 95 ? 'text-red-400' :
                      board.chipTemp > 85 ? 'text-yellow-400' : 'text-white'
                    )}>
                      {board.chipTemp}°C
                    </p>
                  </div>
                </div>

                {/* Chip Status */}
                <div className="mb-3">
                  <div className="flex items-center justify-between text-xs mb-1">
                    <span className="text-white/50">Chips Active</span>
                    <span className={clsx(chipPercent < 100 ? 'text-yellow-400' : 'text-green-400')}>
                      {board.chips.active}/{board.chips.total}
                    </span>
                  </div>
                  <div className="h-1.5 rounded-full bg-white/10 overflow-hidden">
                    <div
                      className={clsx(
                        'h-full transition-all duration-500',
                        chipPercent === 100 ? 'bg-green-500' :
                        chipPercent >= 95 ? 'bg-yellow-500' : 'bg-red-500'
                      )}
                      style={{ width: `${chipPercent}%` }}
                    />
                  </div>
                </div>

                {/* Voltage & Frequency */}
                <div className="grid grid-cols-2 gap-2 text-xs">
                  <div>
                    <span className="text-white/50">Voltage: </span>
                    <span className="text-white">{board.voltage}mV</span>
                  </div>
                  <div>
                    <span className="text-white/50">Freq: </span>
                    <span className="text-white">{board.frequency}MHz</span>
                  </div>
                </div>
              </>
            )}
          </div>
        )
      })}
    </div>
  )
}

// Compact chip grid visualization
export function ChipGrid({ chips, columns = 16 }: { chips: ('ok' | 'error' | 'warning')[], columns?: number }) {
  return (
    <div
      className="grid gap-0.5"
      style={{ gridTemplateColumns: `repeat(${columns}, minmax(0, 1fr))` }}
    >
      {chips.map((status, i) => (
        <div
          key={i}
          className={clsx(
            'aspect-square rounded-sm',
            status === 'ok' && 'bg-green-500',
            status === 'warning' && 'bg-yellow-500',
            status === 'error' && 'bg-red-500'
          )}
          title={`Chip ${i + 1}: ${status}`}
        />
      ))}
    </div>
  )
}
