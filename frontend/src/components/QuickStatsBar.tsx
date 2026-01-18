import clsx from 'clsx'
import {
  Activity,
  Zap,
  TrendingUp,
  TrendingDown,
  Minus,
  Wifi,
  WifiOff,
} from 'lucide-react'
import AnimatedNumber from './AnimatedNumber'

interface QuickStat {
  label: string
  value: number
  unit?: string
  icon: React.ElementType
  color: 'green' | 'blue' | 'yellow' | 'orange' | 'red' | 'white'
  trend?: 'up' | 'down' | 'neutral'
  trendValue?: string
}

interface QuickStatsBarProps {
  stats: QuickStat[]
  connected?: boolean
  lastUpdate?: string
}

const colorClasses = {
  green: 'text-green-400',
  blue: 'text-blue-400',
  yellow: 'text-yellow-400',
  orange: 'text-orange-400',
  red: 'text-red-400',
  white: 'text-white',
}

const trendIcons = {
  up: TrendingUp,
  down: TrendingDown,
  neutral: Minus,
}

export default function QuickStatsBar({ stats, connected = true, lastUpdate }: QuickStatsBarProps) {
  return (
    <div className="glass-deep glass-shimmer rounded-xl p-3">
      <div className="flex items-center justify-between">
        {/* Stats */}
        <div className="flex items-center divide-x divide-white/10">
          {stats.map((stat, i) => {
            const Icon = stat.icon
            const TrendIcon = stat.trend ? trendIcons[stat.trend] : null

            return (
              <div key={i} className="flex items-center gap-3 px-4 first:pl-0 last:pr-0">
                <Icon className={clsx('w-5 h-5', colorClasses[stat.color])} />
                <div>
                  <p className="text-xs text-white/50 uppercase tracking-wide">{stat.label}</p>
                  <div className="flex items-center gap-2">
                    <span className={clsx('text-lg font-bold', colorClasses[stat.color])}>
                      <AnimatedNumber value={stat.value} decimals={stat.unit === '%' ? 1 : 2} />
                      {stat.unit && <span className="text-sm font-normal text-white/50 ml-0.5">{stat.unit}</span>}
                    </span>
                    {TrendIcon && stat.trendValue && (
                      <span className={clsx(
                        'flex items-center text-xs',
                        stat.trend === 'up' ? 'text-green-400' :
                        stat.trend === 'down' ? 'text-red-400' : 'text-white/50'
                      )}>
                        <TrendIcon className="w-3 h-3 mr-0.5" />
                        {stat.trendValue}
                      </span>
                    )}
                  </div>
                </div>
              </div>
            )
          })}
        </div>

        {/* Connection Status */}
        <div className="flex items-center gap-3 pl-4 border-l border-white/10">
          <div className={clsx(
            'flex items-center gap-2 px-3 py-1.5 rounded-full text-sm border',
            connected ? 'glass-accent-green text-green-400' : 'glass-accent-red text-red-400'
          )}>
            {connected ? <Wifi className="w-4 h-4" /> : <WifiOff className="w-4 h-4" />}
            <span>{connected ? 'Live' : 'Disconnected'}</span>
            {connected && <span className="w-2 h-2 rounded-full bg-green-400 animate-pulse" />}
          </div>
          {lastUpdate && (
            <span className="text-xs text-white/40">
              Updated {lastUpdate}
            </span>
          )}
        </div>
      </div>
    </div>
  )
}

// Compact version for sidebar or smaller spaces
export function MiniStatsRow({ stats }: { stats: { label: string; value: string; color?: string }[] }) {
  return (
    <div className="flex items-center gap-4">
      {stats.map((stat, i) => (
        <div key={i} className="text-center">
          <p className="text-xs text-white/50">{stat.label}</p>
          <p className={clsx('text-sm font-semibold', stat.color || 'text-white')}>{stat.value}</p>
        </div>
      ))}
    </div>
  )
}

// Fleet summary bar with counts
export function FleetSummaryBar({
  total,
  online,
  warning,
  offline,
  hashrate,
  power,
}: {
  total: number
  online: number
  warning: number
  offline: number
  hashrate: number
  power: number
}) {
  const onlinePercent = total > 0 ? (online / total) * 100 : 0
  const warningPercent = total > 0 ? (warning / total) * 100 : 0
  const offlinePercent = total > 0 ? (offline / total) * 100 : 0

  return (
    <div className="glass-frost glass-shimmer rounded-xl p-4">
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-6">
          <div className="flex items-center gap-2">
            <div className="w-3 h-3 rounded-full bg-green-500" />
            <span className="text-sm text-white">{online} Online</span>
          </div>
          <div className="flex items-center gap-2">
            <div className="w-3 h-3 rounded-full bg-yellow-500" />
            <span className="text-sm text-white">{warning} Warning</span>
          </div>
          <div className="flex items-center gap-2">
            <div className="w-3 h-3 rounded-full bg-red-500" />
            <span className="text-sm text-white">{offline} Offline</span>
          </div>
        </div>
        <div className="flex items-center gap-6">
          <div className="flex items-center gap-2">
            <Activity className="w-4 h-4 text-green-400" />
            <span className="text-sm text-white">{hashrate.toFixed(2)} PH/s</span>
          </div>
          <div className="flex items-center gap-2">
            <Zap className="w-4 h-4 text-yellow-400" />
            <span className="text-sm text-white">{power.toFixed(2)} MW</span>
          </div>
        </div>
      </div>

      {/* Progress bar */}
      <div className="h-2 rounded-full bg-black/30 shadow-inner overflow-hidden flex">
        <div
          className="bg-green-500 transition-all duration-500"
          style={{ width: `${onlinePercent}%` }}
        />
        <div
          className="bg-yellow-500 transition-all duration-500"
          style={{ width: `${warningPercent}%` }}
        />
        <div
          className="bg-red-500 transition-all duration-500"
          style={{ width: `${offlinePercent}%` }}
        />
      </div>
    </div>
  )
}
