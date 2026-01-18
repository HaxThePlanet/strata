import { useQuery } from '@tanstack/react-query'
import { metricsApi, FleetSummary, SiteMetricsSummary, Alert } from '../api/metrics'
import { alertsApi, AlertCounts } from '../api/alerts'
import { useWebSocketStore } from '../store/websocket'
import AnimatedNumber from '../components/AnimatedNumber'
import InfoTooltip from '../components/InfoTooltip'
import { CHART_TOOLTIP_STYLE, CHART_COLORS } from '../theme/constants'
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

// StatCard component with responsive design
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
    <div className={`${variantClasses[variant]} glass-hover-glow glass-shimmer p-4 sm:p-5`}>
      <div className="flex items-center justify-between mb-2">
        <span className={`text-[10px] sm:text-xs font-medium uppercase tracking-wider ${labelColors[accentColor]}`}>
          {label}
        </span>
        {tooltip && <InfoTooltip text={tooltip} />}
      </div>
      <div className={`text-xl sm:text-2xl font-bold ${valueColors[accentColor]}`}>
        <AnimatedNumber value={value} decimals={decimals} />
        {unit && <span className="text-xs sm:text-sm font-normal text-white/50 ml-1">{unit}</span>}
      </div>
    </div>
  )
}

// Miner Status Card with responsive layout
function MinerStatusCard({ summary }: { summary: FleetSummary }) {
  const total = summary.total_miners || 1
  const online = summary.online_miners
  const offline = summary.offline_miners
  const warning = summary.warning_miners

  return (
    <div className="card card-mobile glass-frost glass-shine">
      <h3 className="text-base sm:text-lg font-medium text-white">
        Miner Status
      </h3>
      <div className="mt-4 flex justify-between gap-2">
        <div className="text-center flex-1">
          <div className="flex items-center justify-center">
            <CheckCircleIcon className="h-6 w-6 sm:h-8 sm:w-8 text-success" />
          </div>
          <p className="mt-1 text-xl sm:text-2xl font-semibold text-white">
            <AnimatedNumber value={online} />
          </p>
          <p className="text-xs sm:text-sm text-white/50">Online</p>
        </div>
        <div className="text-center flex-1">
          <div className="flex items-center justify-center">
            <ExclamationTriangleIcon className="h-6 w-6 sm:h-8 sm:w-8 text-warning" />
          </div>
          <p className="mt-1 text-xl sm:text-2xl font-semibold text-white">
            <AnimatedNumber value={warning} />
          </p>
          <p className="text-xs sm:text-sm text-white/50">Warning</p>
        </div>
        <div className="text-center flex-1">
          <div className="flex items-center justify-center">
            <XCircleIcon className="h-6 w-6 sm:h-8 sm:w-8 text-danger" />
          </div>
          <p className="mt-1 text-xl sm:text-2xl font-semibold text-white">
            <AnimatedNumber value={offline} />
          </p>
          <p className="text-xs sm:text-sm text-white/50">Offline</p>
        </div>
      </div>
      <div className="mt-4">
        <div className="h-2 overflow-hidden rounded-full bg-black/30 shadow-inner">
          <div className="flex h-full">
            <div
              className="bg-success transition-all duration-500 ease-out"
              style={{ width: `${(online / total) * 100}%` }}
            />
            <div
              className="bg-warning transition-all duration-500 ease-out"
              style={{ width: `${(warning / total) * 100}%` }}
            />
            <div
              className="bg-danger transition-all duration-500 ease-out"
              style={{ width: `${(offline / total) * 100}%` }}
            />
          </div>
        </div>
      </div>
    </div>
  )
}

// Alerts Card with responsive design
function AlertsCard({ counts, alerts }: { counts: AlertCounts | undefined; alerts: Alert[] }) {
  return (
    <div className="card card-mobile glass-frost glass-shine">
      <div className="flex items-center justify-between flex-wrap gap-2">
        <h3 className="text-base sm:text-lg font-medium text-white">
          Active Alerts
        </h3>
        {counts && (
          <div className="flex gap-2">
            {counts.critical > 0 && (
              <span className="badge badge-danger badge-sm sm:badge">
                {counts.critical} Critical
              </span>
            )}
            {counts.warning > 0 && (
              <span className="badge badge-warning badge-sm sm:badge">
                {counts.warning} Warning
              </span>
            )}
          </div>
        )}
      </div>
      <div className="mt-4 space-y-2 sm:space-y-3">
        {alerts.length === 0 ? (
          <p className="text-sm text-white/50">
            No active alerts
          </p>
        ) : (
          alerts.slice(0, 5).map((alert) => (
            <div
              key={alert.id}
              className={`rounded-md p-2.5 sm:p-3 border transition-colors ${
                alert.severity === 'critical'
                  ? 'bg-danger/10 border-danger/30'
                  : alert.severity === 'warning'
                  ? 'bg-warning/10 border-warning/30'
                  : 'bg-info/10 border-info/30'
              }`}
            >
              <div className="flex">
                <div className="flex-1 min-w-0">
                  <p
                    className={`text-sm font-medium truncate ${
                      alert.severity === 'critical'
                        ? 'text-danger-light'
                        : alert.severity === 'warning'
                        ? 'text-warning'
                        : 'text-info-light'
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

// Sites Table with responsive design
function SitesTable({ sites }: { sites: SiteMetricsSummary[] }) {
  return (
    <div className="card card-mobile glass-deep overflow-hidden">
      <h3 className="text-base sm:text-lg font-medium text-white mb-4">
        Sites Overview
      </h3>
      {/* Mobile: Card view */}
      <div className="sm:hidden space-y-3">
        {sites.map((site) => (
          <div
            key={site.site_id}
            className="p-3 rounded-lg bg-white/5 border border-white/10"
          >
            <div className="font-medium text-white mb-2">{site.site_name}</div>
            <div className="grid grid-cols-2 gap-2 text-sm">
              <div>
                <span className="text-white/50">Miners: </span>
                <span className="text-white">{site.online_count}/{site.miner_count}</span>
              </div>
              <div>
                <span className="text-white/50">Hashrate: </span>
                <span className="text-white">{(site.total_hashrate_th / 1000).toFixed(2)} PH/s</span>
              </div>
              <div>
                <span className="text-white/50">Temp: </span>
                <span className="text-white">{site.avg_temperature.toFixed(1)}°C</span>
              </div>
              <div>
                <span className="text-white/50">Power: </span>
                <span className="text-white">{(site.total_power_kw / 1000).toFixed(2)} MW</span>
              </div>
            </div>
          </div>
        ))}
      </div>
      {/* Desktop: Table view */}
      <div className="hidden sm:block overflow-x-auto -mx-4 sm:-mx-6 px-4 sm:px-6">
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

// Loading skeleton for dashboard
function DashboardSkeleton() {
  return (
    <div className="space-y-4 sm:space-y-6 animate-fade-in">
      <div className="h-8 w-32 skeleton-text" />
      <div className="grid grid-cols-2 sm:grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4">
        {[...Array(4)].map((_, i) => (
          <div key={i} className="h-24 skeleton-card" />
        ))}
      </div>
      <div className="grid grid-cols-2 sm:grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4">
        {[...Array(4)].map((_, i) => (
          <div key={i} className="h-24 skeleton-card" />
        ))}
      </div>
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 sm:gap-5">
        <div className="h-48 skeleton-card" />
        <div className="h-48 skeleton-card" />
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
    return <DashboardSkeleton />
  }

  const summary = dashboardData?.fleet_summary
  const sites = dashboardData?.site_summaries || []
  const alerts = dashboardData?.recent_alerts || []
  const hashrateHistory = dashboardData?.hashrate_history || []

  const asicsHashingPercent = summary
    ? Math.round((summary.online_miners / (summary.total_miners || 1)) * 100)
    : 0

  return (
    <div className="space-y-4 sm:space-y-6 animate-fade-in">
      <h1 className="text-xl sm:text-2xl font-bold text-white">Dashboard</h1>

      {/* Stats Grid - Row 1 */}
      {summary && (
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4">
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

      {/* Stats Grid - Row 2 */}
      {summary && (
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4">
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
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 sm:gap-5">
        {summary && <MinerStatusCard summary={summary} />}
        <AlertsCard counts={alertCounts} alerts={alerts} />
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 sm:gap-5">
        {/* Hashrate Chart */}
        {hashrateHistory.length > 0 && (
          <div className="card card-mobile glass-frost glass-shine">
            <h3 className="text-base sm:text-lg font-medium text-white mb-4">
              Hashrate History (24h)
            </h3>
            <div className="h-48 sm:h-64">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={hashrateHistory}>
                  <defs>
                    <linearGradient id="hashrateGradient" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor={CHART_COLORS.primary} stopOpacity={0.4}/>
                      <stop offset="95%" stopColor={CHART_COLORS.primary} stopOpacity={0}/>
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
                  <XAxis
                    dataKey="time"
                    stroke="rgba(255,255,255,0.5)"
                    tick={{ fontSize: 11 }}
                    tickFormatter={(value) =>
                      new Date(value).toLocaleTimeString([], {
                        hour: '2-digit',
                        minute: '2-digit',
                      })
                    }
                  />
                  <YAxis
                    stroke="rgba(255,255,255,0.5)"
                    tick={{ fontSize: 11 }}
                    width={50}
                    tickFormatter={(value) => `${(value / 1000).toFixed(0)} PH`}
                  />
                  <Tooltip
                    contentStyle={CHART_TOOLTIP_STYLE.contentStyle}
                    labelStyle={CHART_TOOLTIP_STYLE.labelStyle}
                    itemStyle={CHART_TOOLTIP_STYLE.itemStyle}
                    labelFormatter={(value) => new Date(value).toLocaleString()}
                    formatter={(value: number) => [
                      `${(value / 1000).toFixed(2)} PH/s`,
                      'Hashrate',
                    ]}
                  />
                  <Area
                    type="monotone"
                    dataKey="hashrate_th"
                    stroke={CHART_COLORS.primary}
                    strokeWidth={2}
                    fill="url(#hashrateGradient)"
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}

        {/* Pool Statistics Bar Chart */}
        <div className="card card-mobile glass-frost glass-shine">
          <h3 className="text-base sm:text-lg font-medium text-white mb-4">
            Pool Distribution
          </h3>
          <div className="h-48 sm:h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={poolData}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
                <XAxis
                  dataKey="name"
                  stroke="rgba(255,255,255,0.5)"
                  tick={{ fontSize: 11 }}
                />
                <YAxis
                  stroke="rgba(255,255,255,0.5)"
                  tick={{ fontSize: 11 }}
                  width={40}
                  tickFormatter={(value) => `${value}%`}
                />
                <Tooltip
                  contentStyle={CHART_TOOLTIP_STYLE.contentStyle}
                  labelStyle={CHART_TOOLTIP_STYLE.labelStyle}
                  itemStyle={CHART_TOOLTIP_STYLE.itemStyle}
                  formatter={(value: number) => [`${value}%`, 'Hashrate Share']}
                />
                <Bar
                  dataKey="hashrate"
                  fill={CHART_COLORS.primary}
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
