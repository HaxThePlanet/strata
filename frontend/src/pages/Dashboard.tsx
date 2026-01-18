import { useQuery } from '@tanstack/react-query'
import { metricsApi, FleetSummary, SiteMetricsSummary, Alert } from '../api/metrics'
import { alertsApi, AlertCounts } from '../api/alerts'
import { useWebSocketStore } from '../store/websocket'
import AnimatedNumber from '../components/AnimatedNumber'
import InfoTooltip from '../components/InfoTooltip'
import {
  AlertTriangle as ExclamationTriangleIcon,
  CheckCircle2 as CheckCircleIcon,
  XCircle as XCircleIcon,
} from 'lucide-react'
import {
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  AreaChart,
  Area,
  BarChart,
  Bar,
} from 'recharts'

// Updated StatCard component with variants
function StatCard({
  label,
  value,
  unit,
  variant = 'outlined',
  accentColor = 'white',
  tooltip,
  decimals = 0,
}: {
  label: string
  value: number
  unit?: string
  variant?: 'outlined' | 'filled' | 'gold-border'
  accentColor?: 'white' | 'orange' | 'gold'
  tooltip?: string
  decimals?: number
}) {
  const variantClasses = {
    outlined: 'stat-card-outlined',
    filled: 'stat-card-filled',
    'gold-border': 'stat-card-gold-border',
  }

  const labelColors = {
    white: 'text-white/60',
    orange: 'text-accent-orange',
    gold: 'text-accent-gold',
  }

  const valueColors = {
    white: 'text-white',
    orange: 'text-white',
    gold: 'text-accent-gold',
  }

  return (
    <div className={`${variantClasses[variant]} glow-hover`}>
      <div className="flex items-center justify-between mb-2">
        <span className={`text-xs font-medium uppercase tracking-wider ${labelColors[accentColor]}`}>
          {label}
        </span>
        {tooltip && <InfoTooltip text={tooltip} />}
      </div>
      <div className={`text-2xl font-bold ${valueColors[accentColor]}`}>
        <AnimatedNumber value={value} decimals={decimals} />
        {unit && <span className="text-sm font-normal text-white/50 ml-1">{unit}</span>}
      </div>
    </div>
  )
}

function MinerStatusCard({ summary }: { summary: FleetSummary }) {
  const total = summary.total_miners || 1 // Avoid division by zero
  const online = summary.online_miners
  const offline = summary.offline_miners
  const warning = summary.warning_miners

  return (
    <div className="card">
      <h3 className="text-lg font-medium text-white">
        Miner Status
      </h3>
      <div className="mt-4 flex justify-between">
        <div className="text-center">
          <div className="flex items-center justify-center">
            <CheckCircleIcon className="h-8 w-8 text-green-400" />
          </div>
          <p className="mt-1 text-2xl font-semibold text-white">
            <AnimatedNumber value={online} />
          </p>
          <p className="text-sm text-white/50">Online</p>
        </div>
        <div className="text-center">
          <div className="flex items-center justify-center">
            <ExclamationTriangleIcon className="h-8 w-8 text-yellow-400" />
          </div>
          <p className="mt-1 text-2xl font-semibold text-white">
            <AnimatedNumber value={warning} />
          </p>
          <p className="text-sm text-white/50">Warning</p>
        </div>
        <div className="text-center">
          <div className="flex items-center justify-center">
            <XCircleIcon className="h-8 w-8 text-red-400" />
          </div>
          <p className="mt-1 text-2xl font-semibold text-white">
            <AnimatedNumber value={offline} />
          </p>
          <p className="text-sm text-white/50">Offline</p>
        </div>
      </div>
      <div className="mt-4">
        <div className="h-2 overflow-hidden rounded-full bg-white/10">
          <div className="flex h-full">
            <div
              className="bg-green-500 transition-all duration-500 ease-out"
              style={{ width: `${(online / total) * 100}%` }}
            />
            <div
              className="bg-yellow-500 transition-all duration-500 ease-out"
              style={{ width: `${(warning / total) * 100}%` }}
            />
            <div
              className="bg-red-500 transition-all duration-500 ease-out"
              style={{ width: `${(offline / total) * 100}%` }}
            />
          </div>
        </div>
      </div>
    </div>
  )
}

function AlertsCard({ counts, alerts }: { counts: AlertCounts | undefined; alerts: Alert[] }) {
  return (
    <div className="card">
      <div className="flex items-center justify-between">
        <h3 className="text-lg font-medium text-white">
          Active Alerts
        </h3>
        {counts && (
          <div className="flex space-x-2">
            {counts.critical > 0 && (
              <span className="badge badge-danger">
                {counts.critical} Critical
              </span>
            )}
            {counts.warning > 0 && (
              <span className="badge badge-warning">
                {counts.warning} Warning
              </span>
            )}
          </div>
        )}
      </div>
      <div className="mt-4 space-y-3">
        {alerts.length === 0 ? (
          <p className="text-sm text-white/50">
            No active alerts
          </p>
        ) : (
          alerts.slice(0, 5).map((alert) => (
            <div
              key={alert.id}
              className={`rounded-md p-3 border ${
                alert.severity === 'critical'
                  ? 'bg-red-500/10 border-red-500/30'
                  : alert.severity === 'warning'
                  ? 'bg-yellow-500/10 border-yellow-500/30'
                  : 'bg-blue-500/10 border-blue-500/30'
              }`}
            >
              <div className="flex">
                <div className="flex-1">
                  <p
                    className={`text-sm font-medium ${
                      alert.severity === 'critical'
                        ? 'text-red-400'
                        : alert.severity === 'warning'
                        ? 'text-yellow-400'
                        : 'text-blue-400'
                    }`}
                  >
                    {alert.title}
                  </p>
                  <p className="mt-1 text-xs text-white/50">
                    {new Date(alert.triggered_at).toLocaleString()}
                  </p>
                </div>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  )
}

function SitesTable({ sites }: { sites: SiteMetricsSummary[] }) {
  return (
    <div className="card">
      <h3 className="text-lg font-medium text-white mb-4">
        Sites Overview
      </h3>
      <div className="overflow-x-auto">
        <table className="table-glass">
          <thead>
            <tr>
              <th>Site</th>
              <th>Miners</th>
              <th>Hashrate</th>
              <th>Temp</th>
              <th>Power</th>
            </tr>
          </thead>
          <tbody>
            {sites.map((site) => (
              <tr key={site.site_id}>
                <td className="font-medium text-white">
                  {site.site_name}
                </td>
                <td className="text-white/60">
                  {site.online_count}/{site.miner_count}
                </td>
                <td className="text-white/60">
                  {(site.total_hashrate_th / 1000).toFixed(2)} PH/s
                </td>
                <td className="text-white/60">
                  {site.avg_temperature.toFixed(1)}°C
                </td>
                <td className="text-white/60">
                  {(site.total_power_kw / 1000).toFixed(2)} MW
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

// Pool statistics placeholder data
const poolData = [
  { name: 'Pool A', hashrate: 45 },
  { name: 'Pool B', hashrate: 30 },
  { name: 'Pool C', hashrate: 15 },
  { name: 'Pool D', hashrate: 10 },
]

export default function Dashboard() {
  const wsStatus = useWebSocketStore((state) => state.status)
  // Disable polling when WebSocket is connected, fall back to 30s when disconnected
  const refetchInterval = wsStatus === 'connected' ? false : 30000

  const { data: dashboardData, isLoading: dashboardLoading } = useQuery({
    queryKey: ['dashboard'],
    queryFn: metricsApi.getDashboard,
    refetchInterval,
  })

  const { data: alertCounts } = useQuery({
    queryKey: ['alertCounts'],
    queryFn: alertsApi.getActiveCounts,
    refetchInterval,
  })

  if (dashboardLoading) {
    return (
      <div className="flex h-64 items-center justify-center">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-primary-500 border-t-transparent" />
      </div>
    )
  }

  const summary = dashboardData?.fleet_summary
  const sites = dashboardData?.site_summaries || []
  const alerts = dashboardData?.recent_alerts || []
  const hashrateHistory = dashboardData?.hashrate_history || []

  // Calculate ASICs Hashing percentage
  const asicsHashingPercent = summary
    ? Math.round((summary.online_miners / (summary.total_miners || 1)) * 100)
    : 0

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-white">Dashboard</h1>

      {/* Stats Grid - Row 1 (4 cards) */}
      {summary && (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <StatCard
            label="TOTAL HASHRATE"
            value={summary.total_hashrate_ph}
            unit="PH/s"
            accentColor="orange"
            tooltip="Combined hashrate of all active miners"
            decimals={2}
          />
          <StatCard
            label="TOTAL MINERS"
            value={summary.total_miners}
            accentColor="orange"
            tooltip="Total number of registered miners"
          />
          <StatCard
            label="ASICs Hashing"
            value={asicsHashingPercent}
            unit="%"
            variant="filled"
            tooltip="Percentage of miners currently online"
          />
          <StatCard
            label="DAILY REVENUE"
            value={0}
            unit="USD/Day"
            variant="filled"
            accentColor="gold"
            tooltip="Estimated daily revenue (coming soon)"
            decimals={2}
          />
        </div>
      )}

      {/* Stats Grid - Row 2 (4 cards) */}
      {summary && (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <StatCard
            label="AVG TEMPERATURE"
            value={summary.avg_temperature}
            unit="°C"
            accentColor="orange"
            tooltip="Average temperature across all miners"
            decimals={1}
          />
          <StatCard
            label="BTC / Day"
            value={0}
            variant="gold-border"
            accentColor="gold"
            tooltip="Daily BTC earnings (coming soon)"
            decimals={6}
          />
          <StatCard
            label="Total Power Draw"
            value={summary.total_power_mw}
            unit="MW"
            tooltip="Current total power consumption"
            decimals={2}
          />
          <StatCard
            label="Power Cost (24h)"
            value={0}
            unit="USD"
            variant="filled"
            accentColor="gold"
            tooltip="24-hour power cost (coming soon)"
            decimals={2}
          />
        </div>
      )}

      {/* Miner Status and Alerts */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        {summary && <MinerStatusCard summary={summary} />}
        <AlertsCard counts={alertCounts} alerts={alerts} />
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        {/* Hashrate Chart - Green color scheme */}
        {hashrateHistory.length > 0 && (
          <div className="card">
            <h3 className="text-lg font-medium text-white mb-4">
              Hashrate History (24h)
            </h3>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={hashrateHistory}>
                  <defs>
                    <linearGradient id="hashrateGradient" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#22c55e" stopOpacity={0.4}/>
                      <stop offset="95%" stopColor="#22c55e" stopOpacity={0}/>
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
                  <XAxis
                    dataKey="time"
                    stroke="rgba(255,255,255,0.5)"
                    tickFormatter={(value) =>
                      new Date(value).toLocaleTimeString([], {
                        hour: '2-digit',
                        minute: '2-digit',
                      })
                    }
                  />
                  <YAxis
                    stroke="rgba(255,255,255,0.5)"
                    tickFormatter={(value) => `${(value / 1000).toFixed(0)} PH`}
                  />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: 'rgba(28, 28, 30, 0.95)',
                      border: '1px solid rgba(255,255,255,0.1)',
                      borderRadius: '8px',
                      backdropFilter: 'blur(10px)',
                    }}
                    labelStyle={{ color: 'rgba(255,255,255,0.7)' }}
                    itemStyle={{ color: '#fff' }}
                    labelFormatter={(value) => new Date(value).toLocaleString()}
                    formatter={(value: number) => [
                      `${(value / 1000).toFixed(2)} PH/s`,
                      'Hashrate',
                    ]}
                  />
                  <Area
                    type="monotone"
                    dataKey="hashrate_th"
                    stroke="#22c55e"
                    strokeWidth={2}
                    fill="url(#hashrateGradient)"
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}

        {/* Pool Statistics Bar Chart */}
        <div className="card">
          <h3 className="text-lg font-medium text-white mb-4">
            Pool Distribution
          </h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={poolData}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
                <XAxis
                  dataKey="name"
                  stroke="rgba(255,255,255,0.5)"
                />
                <YAxis
                  stroke="rgba(255,255,255,0.5)"
                  tickFormatter={(value) => `${value}%`}
                />
                <Tooltip
                  contentStyle={{
                    backgroundColor: 'rgba(28, 28, 30, 0.95)',
                    border: '1px solid rgba(255,255,255,0.1)',
                    borderRadius: '8px',
                    backdropFilter: 'blur(10px)',
                  }}
                  labelStyle={{ color: 'rgba(255,255,255,0.7)' }}
                  itemStyle={{ color: '#fff' }}
                  formatter={(value: number) => [`${value}%`, 'Hashrate Share']}
                />
                <Bar
                  dataKey="hashrate"
                  fill="#22c55e"
                  radius={[4, 4, 0, 0]}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Sites Table */}
      {sites.length > 0 && <SitesTable sites={sites} />}
    </div>
  )
}
