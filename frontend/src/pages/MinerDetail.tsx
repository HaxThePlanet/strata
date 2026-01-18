import { useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { minersApi } from '../api/client'
import { metricsApi } from '../api/metrics'
import clsx from 'clsx'
import {
  ArrowLeft,
  RotateCw,
  Settings,
  Activity,
  Thermometer,
  Zap,
  Clock,
  Cpu,
  Fan,
  Server,
  CheckCircle,
  XCircle,
  AlertTriangle,
  Copy,
  Terminal,
  FileText,
  TrendingUp,
  MoreVertical,
  ExternalLink,
} from 'lucide-react'
import {
  LineChart,
  Line,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from 'recharts'
import HashboardVisualization from '../components/HashboardVisualization'
import PoolConfigPanel from '../components/PoolConfigPanel'

// Mock hashboard data
const mockHashboards = [
  { id: 1, status: 'ok' as const, temperature: 63, chipTemp: 78, hashrate: 36.8, chips: { total: 126, active: 126 }, voltage: 1350, frequency: 675 },
  { id: 2, status: 'ok' as const, temperature: 65, chipTemp: 80, hashrate: 37.2, chips: { total: 126, active: 126 }, voltage: 1350, frequency: 675 },
  { id: 3, status: 'warning' as const, temperature: 72, chipTemp: 88, hashrate: 35.1, chips: { total: 126, active: 124 }, voltage: 1350, frequency: 675 },
]

// Mock pool data
const mockPools = [
  { id: '1', url: 'stratum+tcp://btc.pool.example.com:3333', user: 'wallet.worker1', password: 'x', priority: 1, status: 'active' as const, accepted: 15234, rejected: 12, stale: 5, lastShare: '2024-01-15T10:30:00Z', difficulty: 65536 },
  { id: '2', url: 'stratum+tcp://btc.backup.com:3333', user: 'wallet.worker1', password: 'x', priority: 2, status: 'standby' as const, accepted: 1234, rejected: 8, stale: 2, lastShare: '2024-01-14T23:45:00Z', difficulty: 32768 },
  { id: '3', url: 'stratum+tcp://btc.failover.com:3333', user: 'wallet.worker1', password: 'x', priority: 3, status: 'standby' as const, accepted: 456, rejected: 3, stale: 1, lastShare: '2024-01-13T15:20:00Z', difficulty: 16384 },
]

type TabType = 'overview' | 'hashboards' | 'pools' | 'tuning' | 'logs'

export default function MinerDetailPage() {
  const { id } = useParams<{ id: string }>()
  const queryClient = useQueryClient()
  const [activeTab, setActiveTab] = useState<TabType>('overview')

  const { data: miner, isLoading } = useQuery({
    queryKey: ['miner', id],
    queryFn: () => minersApi.get(id!).then((res) => res.data),
    enabled: !!id,
  })

  const { data: metricsData, isLoading: metricsLoading } = useQuery({
    queryKey: ['miner-metrics', id],
    queryFn: () => metricsApi.getMinerMetrics(id!, { hours: 24 }),
    enabled: !!id,
    refetchInterval: 60000,
  })

  const rebootMutation = useMutation({
    mutationFn: () => minersApi.sendCommand(id!, 'reboot'),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['miner', id] }),
  })

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-500" />
      </div>
    )
  }

  if (!miner) {
    return (
      <div className="text-center py-12">
        <p className="text-white/50">Miner not found</p>
        <Link to="/miners" className="btn btn-primary mt-4">Back to Miners</Link>
      </div>
    )
  }

  const isPending = rebootMutation.isPending

  // Transform metrics data for charts
  const chartData = metricsData?.data?.map((point) => ({
    time: point.time ? new Date(point.time).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : '',
    hashrate: point.hashrate_th,
    temperature: point.temperature_avg ?? point.temperature_max,
    power: point.power_watts,
  })) ?? []

  const chartTooltipStyle = {
    backgroundColor: 'rgba(28, 28, 30, 0.95)',
    border: '1px solid rgba(255,255,255,0.1)',
    borderRadius: '8px',
  }

  // Mock extended miner data
  const extendedMiner = {
    ...miner,
    hashrate: miner.hashrate ?? 110.5,
    hashrate_unit: miner.hashrate_unit ?? 'TH/s',
    temperature: miner.temperature ?? 65,
    power: miner.power ?? 3250,
    uptime: miner.uptime ?? 86400 * 15,
    fanSpeed: 72,
    efficiency: 29.4,
    acceptedShares: 15234,
    rejectedShares: 12,
    hwErrors: 0,
    chipTemp: 78,
  }

  const statusConfig = {
    online: { color: 'bg-green-500', text: 'Online', icon: CheckCircle },
    offline: { color: 'bg-red-500', text: 'Offline', icon: XCircle },
    warning: { color: 'bg-yellow-500', text: 'Warning', icon: AlertTriangle },
    error: { color: 'bg-red-500', text: 'Error', icon: XCircle },
    rebooting: { color: 'bg-blue-500', text: 'Rebooting', icon: RotateCw },
  }

  const status = statusConfig[miner.status as keyof typeof statusConfig] || statusConfig.offline
  const StatusIcon = status.icon

  return (
    <div className="space-y-6">
      {/* Breadcrumb */}
      <Link
        to="/miners"
        className="inline-flex items-center gap-2 text-white/50 hover:text-white transition-colors"
      >
        <ArrowLeft className="h-4 w-4" />
        Back to Miners
      </Link>

      {/* Header Card */}
      <div className="card glass-deep p-0 overflow-hidden">
        <div className="flex items-center justify-between p-6 border-b border-white/[0.08] glass-shine">
          <div className="flex items-center gap-4">
            {/* Status Indicator */}
            <div className={clsx(
              'w-3 h-3 rounded-full',
              status.color,
              miner.status === 'online' && 'animate-pulse'
            )} />

            <div>
              <div className="flex items-center gap-3">
                <h1 className="text-2xl font-bold text-white">{miner.hostname || miner.ip_address}</h1>
                <span className={clsx(
                  'badge',
                  miner.status === 'online' ? 'badge-success' :
                  miner.status === 'warning' ? 'badge-warning' : 'badge-danger'
                )}>
                  <StatusIcon className={clsx('w-3 h-3', miner.status === 'rebooting' && 'animate-spin')} />
                  {status.text}
                </span>
              </div>
              <p className="text-white/60 mt-1">
                {miner.model || 'Unknown Model'} • {miner.manufacturer} • {miner.ip_address}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button className="btn btn-secondary flex items-center gap-2">
              <Terminal className="h-4 w-4" />
              Console
            </button>
            <button
              onClick={() => rebootMutation.mutate()}
              disabled={isPending}
              className="btn btn-secondary flex items-center gap-2"
            >
              <RotateCw className={clsx('h-4 w-4', isPending && 'animate-spin')} />
              Reboot
            </button>
            <button className="btn btn-primary flex items-center gap-2">
              <Settings className="h-4 w-4" />
              Configure
            </button>
            <button className="p-2 text-white/40 hover:text-white rounded-lg hover:bg-white/10 transition-colors">
              <MoreVertical className="w-5 h-5" />
            </button>
          </div>
        </div>

        {/* Quick Stats Row */}
        <div className="grid grid-cols-2 md:grid-cols-6 divide-x divide-white/10">
          <div className="p-4 text-center">
            <div className="flex items-center justify-center gap-1 text-green-400 mb-1">
              <Activity className="w-4 h-4" />
            </div>
            <p className="text-xl font-bold text-white">{extendedMiner.hashrate.toFixed(1)}</p>
            <p className="text-xs text-white/50">{extendedMiner.hashrate_unit}</p>
          </div>
          <div className="p-4 text-center">
            <div className="flex items-center justify-center gap-1 text-blue-400 mb-1">
              <Thermometer className="w-4 h-4" />
            </div>
            <p className={clsx(
              'text-xl font-bold',
              extendedMiner.temperature > 80 ? 'text-red-400' :
              extendedMiner.temperature > 70 ? 'text-yellow-400' : 'text-white'
            )}>
              {extendedMiner.temperature}°C
            </p>
            <p className="text-xs text-white/50">Board Temp</p>
          </div>
          <div className="p-4 text-center">
            <div className="flex items-center justify-center gap-1 text-cyan-400 mb-1">
              <Fan className="w-4 h-4" />
            </div>
            <p className="text-xl font-bold text-white">{extendedMiner.fanSpeed}%</p>
            <p className="text-xs text-white/50">Fan Speed</p>
          </div>
          <div className="p-4 text-center">
            <div className="flex items-center justify-center gap-1 text-yellow-400 mb-1">
              <Zap className="w-4 h-4" />
            </div>
            <p className="text-xl font-bold text-white">{extendedMiner.power}</p>
            <p className="text-xs text-white/50">Watts</p>
          </div>
          <div className="p-4 text-center">
            <div className="flex items-center justify-center gap-1 text-purple-400 mb-1">
              <TrendingUp className="w-4 h-4" />
            </div>
            <p className="text-xl font-bold text-white">{extendedMiner.efficiency.toFixed(1)}</p>
            <p className="text-xs text-white/50">J/TH</p>
          </div>
          <div className="p-4 text-center">
            <div className="flex items-center justify-center gap-1 text-white/50 mb-1">
              <Clock className="w-4 h-4" />
            </div>
            <p className="text-xl font-bold text-white">
              {Math.floor(extendedMiner.uptime / 86400)}d {Math.floor((extendedMiner.uptime % 86400) / 3600)}h
            </p>
            <p className="text-xs text-white/50">Uptime</p>
          </div>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex items-center gap-1 border-b border-white/10">
        {[
          { id: 'overview', label: 'Overview', icon: Activity },
          { id: 'hashboards', label: 'Hashboards', icon: Cpu },
          { id: 'pools', label: 'Pools', icon: Server },
          { id: 'tuning', label: 'Tuning', icon: Settings },
          { id: 'logs', label: 'Logs', icon: FileText },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id as TabType)}
            className={clsx(
              'flex items-center gap-2 px-4 py-3 text-sm font-medium transition-colors border-b-2 -mb-px',
              activeTab === tab.id
                ? 'text-white border-primary-500'
                : 'text-white/50 border-transparent hover:text-white'
            )}
          >
            <tab.icon className="w-4 h-4" />
            {tab.label}
          </button>
        ))}
      </div>

      {/* Tab Content */}
      {activeTab === 'overview' && (
        <div className="space-y-6">
          {/* Charts Row */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Hashrate Chart */}
            <div className="card glass-frost glass-shine">
              <h3 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
                <Activity className="w-5 h-5 text-green-400" />
                Hashrate (24h)
              </h3>
              <div className="h-64">
                {metricsLoading ? (
                  <div className="flex items-center justify-center h-full">
                    <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-500" />
                  </div>
                ) : chartData.length === 0 ? (
                  <div className="flex items-center justify-center h-full text-white/50">No metrics data available</div>
                ) : (
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={chartData}>
                      <defs>
                        <linearGradient id="hashrateGrad" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor="#22c55e" stopOpacity={0.4} />
                          <stop offset="95%" stopColor="#22c55e" stopOpacity={0} />
                        </linearGradient>
                      </defs>
                      <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
                      <XAxis dataKey="time" stroke="rgba(255,255,255,0.5)" />
                      <YAxis stroke="rgba(255,255,255,0.5)" />
                      <Tooltip contentStyle={chartTooltipStyle} labelStyle={{ color: 'rgba(255,255,255,0.7)' }} itemStyle={{ color: '#fff' }} />
                      <Area type="monotone" dataKey="hashrate" stroke="#22c55e" strokeWidth={2} fill="url(#hashrateGrad)" />
                    </AreaChart>
                  </ResponsiveContainer>
                )}
              </div>
            </div>

            {/* Temperature Chart */}
            <div className="card glass-frost glass-shine">
              <h3 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
                <Thermometer className="w-5 h-5 text-blue-400" />
                Temperature (24h)
              </h3>
              <div className="h-64">
                {metricsLoading ? (
                  <div className="flex items-center justify-center h-full">
                    <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-500" />
                  </div>
                ) : chartData.length === 0 ? (
                  <div className="flex items-center justify-center h-full text-white/50">No metrics data available</div>
                ) : (
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={chartData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
                      <XAxis dataKey="time" stroke="rgba(255,255,255,0.5)" />
                      <YAxis stroke="rgba(255,255,255,0.5)" domain={[0, 100]} />
                      <Tooltip contentStyle={chartTooltipStyle} labelStyle={{ color: 'rgba(255,255,255,0.7)' }} itemStyle={{ color: '#fff' }} />
                      <Line type="monotone" dataKey="temperature" stroke="#f59e0b" strokeWidth={2} dot={false} />
                    </LineChart>
                  </ResponsiveContainer>
                )}
              </div>
            </div>
          </div>

          {/* Details Grid */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Mining Stats */}
            <div className="card glass-frost glass-shine">
              <h3 className="text-lg font-semibold text-white mb-4">Mining Statistics</h3>
              <div className="grid grid-cols-2 gap-4">
                <div className="glass-inset rounded-lg p-3">
                  <p className="text-xs text-white/50 mb-1">Accepted Shares</p>
                  <p className="text-lg font-semibold text-green-400">{extendedMiner.acceptedShares.toLocaleString()}</p>
                </div>
                <div className="glass-inset rounded-lg p-3">
                  <p className="text-xs text-white/50 mb-1">Rejected Shares</p>
                  <p className={clsx('text-lg font-semibold', extendedMiner.rejectedShares > 0 ? 'text-red-400' : 'text-white')}>
                    {extendedMiner.rejectedShares.toLocaleString()}
                  </p>
                </div>
                <div className="glass-inset rounded-lg p-3">
                  <p className="text-xs text-white/50 mb-1">Reject Rate</p>
                  <p className="text-lg font-semibold text-white">
                    {((extendedMiner.rejectedShares / (extendedMiner.acceptedShares + extendedMiner.rejectedShares)) * 100).toFixed(2)}%
                  </p>
                </div>
                <div className="glass-inset rounded-lg p-3">
                  <p className="text-xs text-white/50 mb-1">HW Errors</p>
                  <p className={clsx('text-lg font-semibold', extendedMiner.hwErrors > 0 ? 'text-red-400' : 'text-green-400')}>
                    {extendedMiner.hwErrors}
                  </p>
                </div>
              </div>
            </div>

            {/* Device Info */}
            <div className="card glass-frost glass-shine">
              <h3 className="text-lg font-semibold text-white mb-4">Device Information</h3>
              <dl className="grid grid-cols-2 gap-3 text-sm">
                <div>
                  <dt className="text-white/50">IP Address</dt>
                  <dd className="font-medium text-white flex items-center gap-2">
                    {miner.ip_address}
                    <button className="p-1 text-white/40 hover:text-white rounded hover:bg-white/10">
                      <Copy className="w-3 h-3" />
                    </button>
                  </dd>
                </div>
                <div>
                  <dt className="text-white/50">MAC Address</dt>
                  <dd className="font-medium text-white">{miner.mac_address || '--'}</dd>
                </div>
                <div>
                  <dt className="text-white/50">Serial Number</dt>
                  <dd className="font-medium text-white">{miner.serial_number || '--'}</dd>
                </div>
                <div>
                  <dt className="text-white/50">Firmware</dt>
                  <dd className="font-medium text-white">{miner.firmware_version || 'Stock'}</dd>
                </div>
                <div>
                  <dt className="text-white/50">Location</dt>
                  <dd className="font-medium text-white">{miner.location || '--'}</dd>
                </div>
                <div>
                  <dt className="text-white/50">API Port</dt>
                  <dd className="font-medium text-white">{(miner as any).api_port || 4028}</dd>
                </div>
              </dl>
            </div>
          </div>
        </div>
      )}

      {activeTab === 'hashboards' && (
        <div className="space-y-6">
          <div className="card glass-frost glass-shine">
            <h3 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
              <Cpu className="w-5 h-5 text-primary-400" />
              Hashboard Status
            </h3>
            <HashboardVisualization hashboards={mockHashboards} layout="horizontal" showDetails />
          </div>

          {/* Chip Grid Preview */}
          <div className="card glass-frost glass-shine">
            <h3 className="text-lg font-semibold text-white mb-4">Chip Status Overview</h3>
            <div className="grid grid-cols-3 gap-4">
              {mockHashboards.map((board) => (
                <div key={board.id} className="glass-inset rounded-lg p-4">
                  <div className="flex items-center justify-between mb-3">
                    <span className="font-medium text-white">Board {board.id}</span>
                    <span className="text-xs text-white/50">{board.chips.active}/{board.chips.total} chips</span>
                  </div>
                  <div className="grid grid-cols-14 gap-0.5">
                    {Array.from({ length: board.chips.total }).map((_, i) => (
                      <div
                        key={i}
                        className={clsx(
                          'aspect-square rounded-sm',
                          i < board.chips.active ? 'bg-green-500' : 'bg-red-500'
                        )}
                      />
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {activeTab === 'pools' && (
        <PoolConfigPanel pools={mockPools} />
      )}

      {activeTab === 'tuning' && (
        <div className="card glass-deep glass-shine">
          <h3 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
            <Settings className="w-5 h-5 text-primary-400" />
            Tuning Settings
          </h3>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
            <div className="glass-inset rounded-lg p-4">
              <p className="text-xs text-white/50 mb-1">Frequency</p>
              <p className="text-xl font-semibold text-white">675 MHz</p>
            </div>
            <div className="glass-inset rounded-lg p-4">
              <p className="text-xs text-white/50 mb-1">Voltage</p>
              <p className="text-xl font-semibold text-white">1350 mV</p>
            </div>
            <div className="glass-inset rounded-lg p-4">
              <p className="text-xs text-white/50 mb-1">Fan Mode</p>
              <p className="text-xl font-semibold text-white">Auto</p>
            </div>
            <div className="glass-inset rounded-lg p-4">
              <p className="text-xs text-white/50 mb-1">Power Limit</p>
              <p className="text-xl font-semibold text-white">3250 W</p>
            </div>
          </div>
          <div className="flex justify-end">
            <Link to="/tuning" className="btn btn-primary flex items-center gap-2">
              Open Tuning Panel
              <ExternalLink className="w-4 h-4" />
            </Link>
          </div>
        </div>
      )}

      {activeTab === 'logs' && (
        <div className="card glass-frost glass-shine">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-lg font-semibold text-white flex items-center gap-2">
              <FileText className="w-5 h-5 text-primary-400" />
              Miner Logs
            </h3>
            <button className="btn btn-secondary text-sm">Download Logs</button>
          </div>
          <div className="bg-black rounded-lg p-4 font-mono text-sm text-green-400 h-96 overflow-auto">
            <p>[2024-01-15 10:30:45] INFO: Miner started successfully</p>
            <p>[2024-01-15 10:30:46] INFO: Connecting to pool stratum+tcp://btc.pool.example.com:3333</p>
            <p>[2024-01-15 10:30:47] INFO: Pool connection established</p>
            <p>[2024-01-15 10:30:48] INFO: Starting hashboards...</p>
            <p>[2024-01-15 10:30:50] INFO: Board 1: 126/126 chips detected</p>
            <p>[2024-01-15 10:30:52] INFO: Board 2: 126/126 chips detected</p>
            <p>[2024-01-15 10:30:54] INFO: Board 3: 124/126 chips detected</p>
            <p className="text-yellow-400">[2024-01-15 10:30:54] WARN: Board 3: 2 chips failed to initialize</p>
            <p>[2024-01-15 10:31:00] INFO: Mining started at 675 MHz, 1350 mV</p>
            <p>[2024-01-15 10:31:15] INFO: Current hashrate: 110.5 TH/s</p>
            <p>[2024-01-15 10:32:00] INFO: Share accepted (diff: 65536)</p>
            <p>[2024-01-15 10:32:30] INFO: Share accepted (diff: 65536)</p>
            <p>[2024-01-15 10:33:00] INFO: Temperature: Board 1: 63°C, Board 2: 65°C, Board 3: 72°C</p>
            <p>[2024-01-15 10:33:30] INFO: Share accepted (diff: 65536)</p>
            <p>[2024-01-15 10:34:00] INFO: Fan speed adjusted to 72%</p>
            <p>[2024-01-15 10:34:30] INFO: Share accepted (diff: 65536)</p>
            <p className="text-white/50">...</p>
          </div>
        </div>
      )}
    </div>
  )
}
