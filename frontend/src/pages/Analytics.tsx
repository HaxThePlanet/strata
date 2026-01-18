import { useState } from 'react'
import clsx from 'clsx'
import {
  TrendingUp,
  TrendingDown,
  Activity,
  Thermometer,
  Zap,
  DollarSign,
  Clock,
  Download,
  RefreshCw,
  BarChart3,
  PieChart,
  LineChart as LineChartIcon,
} from 'lucide-react'
import {
  ResponsiveContainer,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  LineChart,
  Line,
  BarChart,
  Bar,
  PieChart as RechartsPie,
  Pie,
  Cell,
  Legend,
  ComposedChart,
} from 'recharts'

// Mock data for charts
const hashrateHistory = Array.from({ length: 24 }, (_, i) => ({
  time: new Date(Date.now() - (23 - i) * 3600000).toISOString(),
  hashrate: 4500 + Math.random() * 500 - 250,
  target: 4800,
}))

const powerHistory = Array.from({ length: 24 }, (_, i) => ({
  time: new Date(Date.now() - (23 - i) * 3600000).toISOString(),
  power: 2800 + Math.random() * 200 - 100,
  cost: (2800 + Math.random() * 200 - 100) * 0.08 / 1000,
}))

const temperatureHistory = Array.from({ length: 24 }, (_, i) => ({
  time: new Date(Date.now() - (23 - i) * 3600000).toISOString(),
  avg: 65 + Math.random() * 10 - 5,
  max: 75 + Math.random() * 10 - 5,
  ambient: 25 + Math.random() * 5 - 2.5,
}))

const efficiencyHistory = Array.from({ length: 7 }, (_, i) => ({
  day: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'][i],
  efficiency: 28 + Math.random() * 4 - 2,
  target: 30,
}))

const poolDistribution = [
  { name: 'Pool A', value: 45, color: '#22c55e' },
  { name: 'Pool B', value: 30, color: '#3b82f6' },
  { name: 'Pool C', value: 15, color: '#8b5cf6' },
  { name: 'Pool D', value: 10, color: '#f59e0b' },
]

const manufacturerBreakdown = [
  { name: 'Bitmain', value: 52, color: '#3b82f6' },
  { name: 'MicroBT', value: 28, color: '#22c55e' },
  { name: 'IceRiver', value: 12, color: '#8b5cf6' },
  { name: 'Other', value: 8, color: '#6b7280' },
]

const revenueData = Array.from({ length: 30 }, (_, i) => ({
  date: new Date(Date.now() - (29 - i) * 86400000).toLocaleDateString('en-US', { month: 'short', day: 'numeric' }),
  revenue: 450 + Math.random() * 100 - 50,
  btc: (450 + Math.random() * 100 - 50) / 42000,
}))

const uptimeData = Array.from({ length: 7 }, (_, i) => ({
  day: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'][i],
  uptime: 95 + Math.random() * 5,
  downtime: Math.random() * 3,
}))

type TimeRange = '24h' | '7d' | '30d' | '90d'

export default function AnalyticsPage() {
  const [timeRange, setTimeRange] = useState<TimeRange>('24h')

  const tooltipStyle = {
    backgroundColor: 'rgba(28, 28, 30, 0.95)',
    border: '1px solid rgba(255,255,255,0.1)',
    borderRadius: '8px',
    backdropFilter: 'blur(10px)',
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Analytics</h1>
          <p className="text-white/60">Performance metrics and insights</p>
        </div>
        <div className="flex items-center gap-3">
          {/* Time Range Selector */}
          <div className="flex items-center border border-white/10 rounded-lg overflow-hidden">
            {(['24h', '7d', '30d', '90d'] as TimeRange[]).map((range) => (
              <button
                key={range}
                onClick={() => setTimeRange(range)}
                className={clsx(
                  'px-4 py-2 text-sm transition-colors',
                  timeRange === range
                    ? 'bg-primary-600 text-white'
                    : 'text-white/60 hover:text-white hover:bg-white/10'
                )}
              >
                {range}
              </button>
            ))}
          </div>
          <button className="btn btn-secondary flex items-center gap-2">
            <Download className="w-4 h-4" />
            Export
          </button>
          <button className="btn btn-primary flex items-center gap-2">
            <RefreshCw className="w-4 h-4" />
            Refresh
          </button>
        </div>
      </div>

      {/* Summary Stats */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="card glass-frost glass-shimmer glass-hover-glow p-4">
          <div className="flex items-start justify-between">
            <div>
              <p className="text-xs text-white/50 uppercase tracking-wide">Avg Hashrate</p>
              <p className="text-2xl font-bold text-white mt-1">4.52 PH/s</p>
              <div className="flex items-center gap-1 mt-1">
                <TrendingUp className="w-4 h-4 text-green-400" />
                <span className="text-sm text-green-400">+2.3%</span>
                <span className="text-xs text-white/40">vs last period</span>
              </div>
            </div>
            <div className="p-2 rounded-lg glass-accent-green">
              <Activity className="w-5 h-5 text-green-400" />
            </div>
          </div>
        </div>

        <div className="card glass-frost glass-shimmer glass-hover-glow p-4">
          <div className="flex items-start justify-between">
            <div>
              <p className="text-xs text-white/50 uppercase tracking-wide">Avg Temperature</p>
              <p className="text-2xl font-bold text-white mt-1">67.3°C</p>
              <div className="flex items-center gap-1 mt-1">
                <TrendingDown className="w-4 h-4 text-green-400" />
                <span className="text-sm text-green-400">-1.2°C</span>
                <span className="text-xs text-white/40">vs last period</span>
              </div>
            </div>
            <div className="p-2 rounded-lg glass-accent-blue">
              <Thermometer className="w-5 h-5 text-blue-400" />
            </div>
          </div>
        </div>

        <div className="card glass-frost glass-shimmer glass-hover-glow p-4">
          <div className="flex items-start justify-between">
            <div>
              <p className="text-xs text-white/50 uppercase tracking-wide">Power Consumed</p>
              <p className="text-2xl font-bold text-white mt-1">2.85 MW</p>
              <div className="flex items-center gap-1 mt-1">
                <TrendingUp className="w-4 h-4 text-yellow-400" />
                <span className="text-sm text-yellow-400">+0.8%</span>
                <span className="text-xs text-white/40">vs last period</span>
              </div>
            </div>
            <div className="p-2 rounded-lg glass-accent-orange">
              <Zap className="w-5 h-5 text-yellow-400" />
            </div>
          </div>
        </div>

        <div className="card glass-frost glass-shimmer glass-hover-glow p-4">
          <div className="flex items-start justify-between">
            <div>
              <p className="text-xs text-white/50 uppercase tracking-wide">Est. Revenue</p>
              <p className="text-2xl font-bold text-white mt-1">$12,450</p>
              <div className="flex items-center gap-1 mt-1">
                <TrendingUp className="w-4 h-4 text-green-400" />
                <span className="text-sm text-green-400">+5.2%</span>
                <span className="text-xs text-white/40">vs last period</span>
              </div>
            </div>
            <div className="p-2 rounded-lg bg-purple-500/10">
              <DollarSign className="w-5 h-5 text-purple-400" />
            </div>
          </div>
        </div>
      </div>

      {/* Main Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Hashrate Chart */}
        <div className="card glass-deep glass-shine">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-lg font-medium text-white flex items-center gap-2">
              <LineChartIcon className="w-5 h-5 text-green-400" />
              Hashrate History
            </h3>
            <span className="text-sm text-white/50">Last 24 hours</span>
          </div>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart data={hashrateHistory}>
                <defs>
                  <linearGradient id="hashrateGradient" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#22c55e" stopOpacity={0.4} />
                    <stop offset="95%" stopColor="#22c55e" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
                <XAxis
                  dataKey="time"
                  stroke="rgba(255,255,255,0.5)"
                  tickFormatter={(value) =>
                    new Date(value).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
                  }
                />
                <YAxis stroke="rgba(255,255,255,0.5)" domain={['dataMin - 100', 'dataMax + 100']} />
                <Tooltip
                  contentStyle={tooltipStyle}
                  labelStyle={{ color: 'rgba(255,255,255,0.7)' }}
                  labelFormatter={(value) => new Date(value).toLocaleString()}
                />
                <Line type="monotone" dataKey="target" stroke="#6b7280" strokeDasharray="5 5" dot={false} />
                <Area
                  type="monotone"
                  dataKey="hashrate"
                  stroke="#22c55e"
                  strokeWidth={2}
                  fill="url(#hashrateGradient)"
                />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Temperature Chart */}
        <div className="card glass-deep glass-shine">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-lg font-medium text-white flex items-center gap-2">
              <Thermometer className="w-5 h-5 text-blue-400" />
              Temperature History
            </h3>
            <span className="text-sm text-white/50">Last 24 hours</span>
          </div>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={temperatureHistory}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
                <XAxis
                  dataKey="time"
                  stroke="rgba(255,255,255,0.5)"
                  tickFormatter={(value) =>
                    new Date(value).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
                  }
                />
                <YAxis stroke="rgba(255,255,255,0.5)" domain={[0, 100]} />
                <Tooltip contentStyle={tooltipStyle} labelStyle={{ color: 'rgba(255,255,255,0.7)' }} />
                <Legend />
                <Line type="monotone" dataKey="max" stroke="#ef4444" name="Max" strokeWidth={2} dot={false} />
                <Line type="monotone" dataKey="avg" stroke="#3b82f6" name="Avg" strokeWidth={2} dot={false} />
                <Line type="monotone" dataKey="ambient" stroke="#6b7280" name="Ambient" strokeWidth={1} strokeDasharray="3 3" dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Second Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Power & Cost */}
        <div className="card glass-deep glass-shine lg:col-span-2">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-lg font-medium text-white flex items-center gap-2">
              <Zap className="w-5 h-5 text-yellow-400" />
              Power Consumption & Cost
            </h3>
            <span className="text-sm text-white/50">Last 24 hours</span>
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart data={powerHistory}>
                <defs>
                  <linearGradient id="powerGradient" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#f59e0b" stopOpacity={0.4} />
                    <stop offset="95%" stopColor="#f59e0b" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
                <XAxis
                  dataKey="time"
                  stroke="rgba(255,255,255,0.5)"
                  tickFormatter={(value) =>
                    new Date(value).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
                  }
                />
                <YAxis yAxisId="left" stroke="rgba(255,255,255,0.5)" />
                <YAxis yAxisId="right" orientation="right" stroke="rgba(255,255,255,0.5)" />
                <Tooltip contentStyle={tooltipStyle} />
                <Area
                  yAxisId="left"
                  type="monotone"
                  dataKey="power"
                  stroke="#f59e0b"
                  fill="url(#powerGradient)"
                  name="Power (kW)"
                />
                <Line
                  yAxisId="right"
                  type="monotone"
                  dataKey="cost"
                  stroke="#8b5cf6"
                  strokeWidth={2}
                  dot={false}
                  name="Cost ($/h)"
                />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Pool Distribution */}
        <div className="card glass-deep glass-shine">
          <h3 className="text-lg font-medium text-white mb-4 flex items-center gap-2">
            <PieChart className="w-5 h-5 text-primary-400" />
            Pool Distribution
          </h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <RechartsPie>
                <Pie
                  data={poolDistribution}
                  cx="50%"
                  cy="50%"
                  innerRadius={50}
                  outerRadius={80}
                  paddingAngle={2}
                  dataKey="value"
                  label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                  labelLine={false}
                >
                  {poolDistribution.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip contentStyle={tooltipStyle} />
              </RechartsPie>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Third Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Efficiency */}
        <div className="card glass-deep glass-shine">
          <h3 className="text-lg font-medium text-white mb-4 flex items-center gap-2">
            <BarChart3 className="w-5 h-5 text-cyan-400" />
            Weekly Efficiency
          </h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={efficiencyHistory}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
                <XAxis dataKey="day" stroke="rgba(255,255,255,0.5)" />
                <YAxis stroke="rgba(255,255,255,0.5)" domain={[20, 35]} />
                <Tooltip contentStyle={tooltipStyle} />
                <Bar dataKey="efficiency" fill="#06b6d4" radius={[4, 4, 0, 0]} name="J/TH" />
                <Line type="monotone" dataKey="target" stroke="#6b7280" strokeDasharray="5 5" dot={false} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Manufacturer Breakdown */}
        <div className="card glass-deep glass-shine">
          <h3 className="text-lg font-medium text-white mb-4 flex items-center gap-2">
            <PieChart className="w-5 h-5 text-blue-400" />
            Manufacturer Breakdown
          </h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <RechartsPie>
                <Pie
                  data={manufacturerBreakdown}
                  cx="50%"
                  cy="50%"
                  innerRadius={50}
                  outerRadius={80}
                  paddingAngle={2}
                  dataKey="value"
                >
                  {manufacturerBreakdown.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip contentStyle={tooltipStyle} />
                <Legend />
              </RechartsPie>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Uptime */}
        <div className="card glass-deep glass-shine">
          <h3 className="text-lg font-medium text-white mb-4 flex items-center gap-2">
            <Clock className="w-5 h-5 text-green-400" />
            Weekly Uptime
          </h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={uptimeData}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
                <XAxis dataKey="day" stroke="rgba(255,255,255,0.5)" />
                <YAxis stroke="rgba(255,255,255,0.5)" domain={[90, 100]} />
                <Tooltip contentStyle={tooltipStyle} />
                <Bar dataKey="uptime" fill="#22c55e" radius={[4, 4, 0, 0]} stackId="a" name="Uptime %" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Revenue Chart */}
      <div className="card glass-deep glass-shine">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-medium text-white flex items-center gap-2">
            <DollarSign className="w-5 h-5 text-green-400" />
            Revenue History (30 Days)
          </h3>
          <div className="flex items-center gap-4 text-sm">
            <span className="flex items-center gap-2">
              <div className="w-3 h-3 rounded-full bg-green-500" />
              USD
            </span>
            <span className="flex items-center gap-2">
              <div className="w-3 h-3 rounded-full bg-orange-500" />
              BTC
            </span>
          </div>
        </div>
        <div className="h-72">
          <ResponsiveContainer width="100%" height="100%">
            <ComposedChart data={revenueData}>
              <defs>
                <linearGradient id="revenueGradient" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#22c55e" stopOpacity={0.4} />
                  <stop offset="95%" stopColor="#22c55e" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
              <XAxis dataKey="date" stroke="rgba(255,255,255,0.5)" />
              <YAxis yAxisId="left" stroke="rgba(255,255,255,0.5)" />
              <YAxis yAxisId="right" orientation="right" stroke="rgba(255,255,255,0.5)" />
              <Tooltip contentStyle={tooltipStyle} />
              <Area
                yAxisId="left"
                type="monotone"
                dataKey="revenue"
                stroke="#22c55e"
                fill="url(#revenueGradient)"
                name="USD"
              />
              <Line
                yAxisId="right"
                type="monotone"
                dataKey="btc"
                stroke="#f59e0b"
                strokeWidth={2}
                dot={false}
                name="BTC"
              />
            </ComposedChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  )
}
