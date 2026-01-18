import { Link } from 'react-router-dom'
import clsx from 'clsx'
import {
  Cpu,
  Thermometer,
  Zap,
  Activity,
  Fan,
  MoreVertical,
  RotateCw,
  Power,
  Settings,
} from 'lucide-react'

export interface WorkerData {
  id: string
  name: string
  ip: string
  model: string
  manufacturer: string
  status: 'online' | 'offline' | 'warning' | 'error' | 'rebooting'
  hashrate: number // TH/s
  hashrateUnit: string
  temperature: number
  fanSpeed: number
  power: number
  efficiency: number // J/TH
  uptime: string
  pool: string
  acceptedShares: number
  rejectedShares: number
  hashboards: { status: 'ok' | 'warning' | 'error' | 'offline'; temp: number }[]
  firmware: string
  lastSeen: string
}

interface WorkerCardProps {
  worker: WorkerData
  selected?: boolean
  onSelect?: (id: string) => void
  onReboot?: (id: string) => void
  compact?: boolean
}

const statusConfig = {
  online: { color: 'bg-green-500', text: 'text-green-400', glow: 'shadow-green-500/20' },
  offline: { color: 'bg-red-500', text: 'text-red-400', glow: 'shadow-red-500/20' },
  warning: { color: 'bg-yellow-500', text: 'text-yellow-400', glow: 'shadow-yellow-500/20' },
  error: { color: 'bg-red-500', text: 'text-red-400', glow: 'shadow-red-500/20' },
  rebooting: { color: 'bg-blue-500', text: 'text-blue-400', glow: 'shadow-blue-500/20' },
}

export default function WorkerCard({ worker, selected, onSelect, onReboot, compact = false }: WorkerCardProps) {
  const config = statusConfig[worker.status]
  const rejectRate = worker.acceptedShares > 0
    ? ((worker.rejectedShares / (worker.acceptedShares + worker.rejectedShares)) * 100).toFixed(2)
    : '0.00'

  if (compact) {
    return (
      <div
        className={clsx(
          'card p-4 cursor-pointer transition-all duration-200 hover:bg-white/10',
          selected && 'ring-2 ring-primary-500 bg-primary-500/10'
        )}
        onClick={() => onSelect?.(worker.id)}
      >
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center gap-2">
            <div className={clsx('w-2 h-2 rounded-full', config.color, worker.status === 'online' && 'animate-pulse')} />
            <Link to={`/miners/${worker.id}`} className="font-medium text-white hover:text-primary-400" onClick={(e) => e.stopPropagation()}>
              {worker.name}
            </Link>
          </div>
          <span className="text-xs text-white/50">{worker.ip}</span>
        </div>

        <div className="grid grid-cols-3 gap-2 text-center">
          <div>
            <p className="text-lg font-bold text-white">{worker.hashrate.toFixed(1)}</p>
            <p className="text-xs text-white/50">{worker.hashrateUnit}</p>
          </div>
          <div>
            <p className={clsx('text-lg font-bold', worker.temperature > 80 ? 'text-red-400' : worker.temperature > 70 ? 'text-yellow-400' : 'text-white')}>
              {worker.temperature}°
            </p>
            <p className="text-xs text-white/50">TEMP</p>
          </div>
          <div>
            <p className="text-lg font-bold text-white">{worker.power}</p>
            <p className="text-xs text-white/50">W</p>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div
      className={clsx(
        'card glass-frost glass-hover-glow p-0 overflow-hidden transition-all duration-200',
        selected && 'ring-2 ring-primary-500',
        config.glow
      )}
    >
      {/* Header */}
      <div className="flex items-center justify-between p-4 border-b border-white/[0.08] glass-layered glass-shine">
        <div className="flex items-center gap-3">
          <input
            type="checkbox"
            checked={selected}
            onChange={() => onSelect?.(worker.id)}
            className="rounded bg-white/10 border-white/20"
            onClick={(e) => e.stopPropagation()}
          />
          <div className={clsx('w-2.5 h-2.5 rounded-full', config.color, worker.status === 'online' && 'animate-pulse')} />
          <div>
            <Link to={`/miners/${worker.id}`} className="font-semibold text-white hover:text-primary-400">
              {worker.name}
            </Link>
            <p className="text-xs text-white/50">{worker.ip} • {worker.model}</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <span className={clsx('badge',
            worker.status === 'online' ? 'badge-success' :
            worker.status === 'warning' ? 'badge-warning' :
            worker.status === 'rebooting' ? 'badge-info' : 'badge-danger'
          )}>
            {worker.status === 'rebooting' && <RotateCw className="w-3 h-3 animate-spin" />}
            {worker.status}
          </span>
          <button className="p-1.5 text-white/40 hover:text-white rounded-lg hover:bg-white/10 transition-colors">
            <MoreVertical className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-4 divide-x divide-white/10">
        {/* Hashrate */}
        <div className="p-4 text-center">
          <div className="flex items-center justify-center gap-1 mb-1">
            <Activity className="w-4 h-4 text-green-400" />
          </div>
          <p className="text-xl font-bold text-white">{worker.hashrate.toFixed(1)}</p>
          <p className="text-xs text-white/50">{worker.hashrateUnit}</p>
        </div>

        {/* Temperature */}
        <div className="p-4 text-center">
          <div className="flex items-center justify-center gap-1 mb-1">
            <Thermometer className={clsx('w-4 h-4', worker.temperature > 80 ? 'text-red-400' : worker.temperature > 70 ? 'text-yellow-400' : 'text-blue-400')} />
          </div>
          <p className={clsx('text-xl font-bold', worker.temperature > 80 ? 'text-red-400' : worker.temperature > 70 ? 'text-yellow-400' : 'text-white')}>
            {worker.temperature}°C
          </p>
          <p className="text-xs text-white/50">TEMP</p>
        </div>

        {/* Fan Speed */}
        <div className="p-4 text-center">
          <div className="flex items-center justify-center gap-1 mb-1">
            <Fan className="w-4 h-4 text-cyan-400" />
          </div>
          <p className="text-xl font-bold text-white">{worker.fanSpeed}%</p>
          <p className="text-xs text-white/50">FAN</p>
        </div>

        {/* Power */}
        <div className="p-4 text-center">
          <div className="flex items-center justify-center gap-1 mb-1">
            <Zap className="w-4 h-4 text-yellow-400" />
          </div>
          <p className="text-xl font-bold text-white">{worker.power}</p>
          <p className="text-xs text-white/50">WATTS</p>
        </div>
      </div>

      {/* Hashboards Visualization */}
      <div className="px-4 py-3 border-t border-white/10 bg-white/[0.02]">
        <div className="flex items-center gap-2 mb-2">
          <Cpu className="w-3.5 h-3.5 text-white/50" />
          <span className="text-xs text-white/50 uppercase tracking-wide">Hashboards</span>
        </div>
        <div className="flex gap-1">
          {worker.hashboards.map((board, i) => (
            <div
              key={i}
              className={clsx(
                'flex-1 h-6 rounded flex items-center justify-center text-xs font-medium',
                board.status === 'ok' && 'bg-green-500/20 text-green-400 border border-green-500/30',
                board.status === 'warning' && 'bg-yellow-500/20 text-yellow-400 border border-yellow-500/30',
                board.status === 'error' && 'bg-red-500/20 text-red-400 border border-red-500/30',
                board.status === 'offline' && 'bg-white/5 text-white/30 border border-white/10'
              )}
            >
              {board.temp}°
            </div>
          ))}
        </div>
      </div>

      {/* Footer Stats */}
      <div className="grid grid-cols-3 divide-x divide-white/10 border-t border-white/[0.08] text-center text-xs glass-inset">
        <div className="px-3 py-2">
          <span className="text-white/50">Pool: </span>
          <span className="text-white truncate">{worker.pool}</span>
        </div>
        <div className="px-3 py-2">
          <span className="text-white/50">Eff: </span>
          <span className="text-white">{worker.efficiency.toFixed(1)} J/TH</span>
        </div>
        <div className="px-3 py-2">
          <span className="text-white/50">Rej: </span>
          <span className={clsx(parseFloat(rejectRate) > 1 ? 'text-red-400' : 'text-white')}>{rejectRate}%</span>
        </div>
      </div>

      {/* Quick Actions */}
      <div className="flex border-t border-white/10">
        <button
          onClick={() => onReboot?.(worker.id)}
          className="flex-1 flex items-center justify-center gap-2 py-2.5 text-sm text-white/60 hover:text-white hover:bg-white/5 transition-colors"
        >
          <RotateCw className="w-4 h-4" />
          Reboot
        </button>
        <div className="w-px bg-white/10" />
        <button className="flex-1 flex items-center justify-center gap-2 py-2.5 text-sm text-white/60 hover:text-white hover:bg-white/5 transition-colors">
          <Settings className="w-4 h-4" />
          Config
        </button>
        <div className="w-px bg-white/10" />
        <button className="flex-1 flex items-center justify-center gap-2 py-2.5 text-sm text-white/60 hover:text-red-400 hover:bg-red-500/10 transition-colors">
          <Power className="w-4 h-4" />
          Power
        </button>
      </div>
    </div>
  )
}
