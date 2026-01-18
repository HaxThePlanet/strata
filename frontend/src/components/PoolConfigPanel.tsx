import clsx from 'clsx'
import {
  Server,
  Plus,
  Trash2,
  GripVertical,
  CheckCircle,
  XCircle,
  Clock,
  Edit2,
} from 'lucide-react'

interface Pool {
  id: string
  url: string
  user: string
  password?: string
  priority: number
  status: 'active' | 'standby' | 'dead' | 'disabled'
  accepted: number
  rejected: number
  stale: number
  lastShare?: string
  difficulty: number
}

interface PoolConfigPanelProps {
  pools: Pool[]
  onApply?: () => void
  readOnly?: boolean
}

const statusConfig = {
  active: { badge: 'badge-success', icon: CheckCircle, label: 'Active' },
  standby: { badge: 'badge-info', icon: Clock, label: 'Standby' },
  dead: { badge: 'badge-danger', icon: XCircle, label: 'Dead' },
  disabled: { badge: 'badge bg-white/10 text-white/50', icon: XCircle, label: 'Disabled' },
}

export default function PoolConfigPanel({ pools, onApply, readOnly = false }: PoolConfigPanelProps) {
  const localPools = pools

  const totalShares = localPools.reduce((sum, p) => sum + p.accepted + p.rejected + p.stale, 0)

  return (
    <div className="card glass-frost glass-shine">
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <Server className="w-5 h-5 text-primary-400" />
          <h3 className="text-lg font-medium text-white">Pool Configuration</h3>
        </div>
        {!readOnly && (
          <button className="btn btn-secondary text-sm flex items-center gap-2">
            <Plus className="w-4 h-4" />
            Add Pool
          </button>
        )}
      </div>

      <div className="space-y-3">
        {localPools.map((pool, index) => {
          const config = statusConfig[pool.status]
          const StatusIcon = config.icon
          const sharePercent = totalShares > 0 ? ((pool.accepted / totalShares) * 100).toFixed(1) : '0'
          const rejectRate = pool.accepted > 0
            ? ((pool.rejected / (pool.accepted + pool.rejected)) * 100).toFixed(2)
            : '0.00'

          return (
            <div
              key={pool.id}
              className={clsx(
                'rounded-lg border transition-all glass-hover-glow',
                pool.status === 'active' ? 'glass-accent-green' :
                pool.status === 'dead' ? 'glass-accent-red' :
                'border-white/10 bg-white/5'
              )}
            >
              {/* Pool Header */}
              <div className="flex items-center gap-3 p-4">
                {!readOnly && (
                  <button className="cursor-grab text-white/30 hover:text-white/60">
                    <GripVertical className="w-4 h-4" />
                  </button>
                )}

                <div className="flex items-center justify-center w-8 h-8 rounded-full bg-white/10 text-sm font-bold text-white">
                  {index + 1}
                </div>

                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-1">
                    <span className={clsx('badge', config.badge)}>
                      <StatusIcon className="w-3 h-3" />
                      {config.label}
                    </span>
                    <span className="text-xs text-white/50">Priority {pool.priority}</span>
                  </div>
                  <p className="text-sm font-mono text-white truncate">{pool.url}</p>
                  <p className="text-xs text-white/50 truncate">{pool.user}</p>
                </div>

                {!readOnly && (
                  <div className="flex items-center gap-1">
                    <button className="p-2 text-white/40 hover:text-white rounded-lg hover:bg-white/10 transition-colors">
                      <Edit2 className="w-4 h-4" />
                    </button>
                    <button className="p-2 text-white/40 hover:text-red-400 rounded-lg hover:bg-red-500/10 transition-colors">
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                )}
              </div>

              {/* Pool Stats */}
              <div className="grid grid-cols-4 gap-px bg-white/5 border-t border-white/10">
                <div className="bg-[#0a0a0a] p-3 text-center">
                  <p className="text-xs text-white/50 mb-1">Accepted</p>
                  <p className="text-sm font-semibold text-green-400">{pool.accepted.toLocaleString()}</p>
                </div>
                <div className="bg-[#0a0a0a] p-3 text-center">
                  <p className="text-xs text-white/50 mb-1">Rejected</p>
                  <p className={clsx('text-sm font-semibold', pool.rejected > 0 ? 'text-red-400' : 'text-white')}>
                    {pool.rejected.toLocaleString()}
                  </p>
                </div>
                <div className="bg-[#0a0a0a] p-3 text-center">
                  <p className="text-xs text-white/50 mb-1">Reject %</p>
                  <p className={clsx('text-sm font-semibold', parseFloat(rejectRate) > 1 ? 'text-red-400' : 'text-white')}>
                    {rejectRate}%
                  </p>
                </div>
                <div className="bg-[#0a0a0a] p-3 text-center">
                  <p className="text-xs text-white/50 mb-1">Share %</p>
                  <p className="text-sm font-semibold text-white">{sharePercent}%</p>
                </div>
              </div>
            </div>
          )
        })}
      </div>

      {!readOnly && (
        <div className="flex justify-end gap-3 mt-4 pt-4 border-t border-white/10">
          <button className="btn btn-secondary">Reset</button>
          <button className="btn btn-primary" onClick={onApply}>Apply to Miner</button>
        </div>
      )}
    </div>
  )
}

// Pool Template Card for Flightsheets
export function PoolTemplateCard({
  name,
  pools,
  minerCount,
  isSelected,
  onSelect,
  onEdit,
  onDelete,
}: {
  name: string
  pools: { url: string; user: string }[]
  minerCount: number
  isSelected?: boolean
  onSelect?: () => void
  onEdit?: () => void
  onDelete?: () => void
}) {
  return (
    <div
      className={clsx(
        'card p-4 cursor-pointer transition-all duration-200',
        isSelected ? 'ring-2 ring-primary-500 bg-primary-500/10' : 'hover:bg-white/10'
      )}
      onClick={onSelect}
    >
      <div className="flex items-start justify-between mb-3">
        <div>
          <h4 className="font-semibold text-white">{name}</h4>
          <p className="text-xs text-white/50">{minerCount} miners using this template</p>
        </div>
        <div className="flex gap-1" onClick={(e) => e.stopPropagation()}>
          <button onClick={onEdit} className="p-1.5 text-white/40 hover:text-white rounded hover:bg-white/10">
            <Edit2 className="w-3.5 h-3.5" />
          </button>
          <button onClick={onDelete} className="p-1.5 text-white/40 hover:text-red-400 rounded hover:bg-red-500/10">
            <Trash2 className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      <div className="space-y-2">
        {pools.slice(0, 3).map((pool, i) => (
          <div key={i} className="flex items-center gap-2 text-xs">
            <span className="w-5 h-5 flex items-center justify-center rounded bg-white/10 text-white/60 font-medium">
              {i + 1}
            </span>
            <span className="font-mono text-white/70 truncate">{pool.url}</span>
          </div>
        ))}
      </div>
    </div>
  )
}
