import { useParams, Link } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { minersApi } from '../api/client'
import { metricsApi } from '../api/metrics'
import {
  ArrowLeft,
  RotateCw,
  Settings,
  Activity,
  Thermometer,
  Zap,
  Clock,
} from 'lucide-react'
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from 'recharts'

function StatBox({ label, value, icon: Icon, unit }: { label: string; value: string | number | null; icon: React.ElementType; unit?: string }) {
  return (
    <div className="rounded-lg p-4 bg-white/5 border border-white/10">
      <div className="flex items-center gap-2 text-white/50 mb-2">
        <Icon className="h-4 w-4" />
        <span className="text-sm">{label}</span>
      </div>
      <p className="text-2xl font-semibold text-white">
        {value ?? '--'} {unit && <span className="text-sm text-white/50">{unit}</span>}
      </p>
    </div>
  )
}

export default function MinerDetailPage() {
  const { id } = useParams<{ id: string }>()
  const queryClient = useQueryClient()

  const { data: miner, isLoading } = useQuery({
    queryKey: ['miner', id],
    queryFn: () => minersApi.get(id!).then((res) => res.data),
    enabled: !!id,
  })

  const { data: metricsData, isLoading: metricsLoading } = useQuery({
    queryKey: ['miner-metrics', id],
    queryFn: () => metricsApi.getMinerMetrics(id!, { hours: 24 }),
    enabled: !!id,
    refetchInterval: 60000, // Refresh every minute
  })

  const rebootMutation = useMutation({
    mutationFn: () => minersApi.sendCommand(id!, 'reboot'),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['miner', id] }),
  })

  if (isLoading) {
    return <div className="flex items-center justify-center h-64"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-500" /></div>
  }

  if (!miner) {
    return <div className="text-center py-12"><p className="text-white/50">Miner not found</p><Link to="/miners" className="btn btn-primary mt-4">Back to Miners</Link></div>
  }

  const isPending = rebootMutation.isPending

  // Transform metrics data for charts
  const chartData = metricsData?.data?.map((point) => ({
    time: point.time ? new Date(point.time).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : '',
    hashrate: point.hashrate_th,
    temperature: point.temperature_avg ?? point.temperature_max,
  })) ?? []

  const chartTooltipStyle = {
    backgroundColor: 'rgba(28, 28, 30, 0.95)',
    border: '1px solid rgba(255,255,255,0.1)',
    borderRadius: '8px',
  }

  return (
    <div>
      <div className="mb-8">
        <Link to="/miners" className="inline-flex items-center gap-2 text-white/50 hover:text-white mb-4 transition-colors">
          <ArrowLeft className="h-4 w-4" />Back to Miners
        </Link>
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-white">{miner.ip_address}</h1>
            <p className="text-white/60">{miner.model || 'Unknown Model'} - {miner.manufacturer}</p>
          </div>
          <div className="flex gap-2">
            <button onClick={() => rebootMutation.mutate()} disabled={isPending} className="btn btn-secondary flex items-center gap-2">
              <RotateCw className={'h-4 w-4 ' + (isPending ? 'animate-spin' : '')} />Reboot
            </button>
            <button className="btn btn-primary flex items-center gap-2"><Settings className="h-4 w-4" />Configure</button>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
        <StatBox label="Hashrate" value={miner.hashrate?.toFixed(1) ?? null} icon={Activity} unit={miner.hashrate_unit} />
        <StatBox label="Temperature" value={miner.temperature?.toFixed(0) ?? null} icon={Thermometer} unit="C" />
        <StatBox label="Power" value={miner.power?.toFixed(0) ?? null} icon={Zap} unit="W" />
        <StatBox label="Uptime" value={miner.uptime ? Math.floor(miner.uptime / 3600) : null} icon={Clock} unit="hours" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
        <div className="card">
          <h3 className="text-lg font-semibold text-white mb-4">Hashrate (TH/s)</h3>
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
                  <YAxis stroke="rgba(255,255,255,0.5)" />
                  <Tooltip contentStyle={chartTooltipStyle} labelStyle={{ color: 'rgba(255,255,255,0.7)' }} itemStyle={{ color: '#fff' }} />
                  <Line type="monotone" dataKey="hashrate" stroke="#2563eb" strokeWidth={2} dot={false} />
                </LineChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>
        <div className="card">
          <h3 className="text-lg font-semibold text-white mb-4">Temperature (C)</h3>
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
                  <YAxis stroke="rgba(255,255,255,0.5)" />
                  <Tooltip contentStyle={chartTooltipStyle} labelStyle={{ color: 'rgba(255,255,255,0.7)' }} itemStyle={{ color: '#fff' }} />
                  <Line type="monotone" dataKey="temperature" stroke="#f59e0b" strokeWidth={2} dot={false} />
                </LineChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>
      </div>

      <div className="card">
        <h3 className="text-lg font-semibold text-white mb-4">Details</h3>
        <dl className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div><dt className="text-sm text-white/50">IP Address</dt><dd className="font-medium text-white">{miner.ip_address}</dd></div>
          <div><dt className="text-sm text-white/50">MAC Address</dt><dd className="font-medium text-white">{miner.mac_address || '--'}</dd></div>
          <div><dt className="text-sm text-white/50">Hostname</dt><dd className="font-medium text-white">{miner.hostname || '--'}</dd></div>
          <div><dt className="text-sm text-white/50">Serial Number</dt><dd className="font-medium text-white">{miner.serial_number || '--'}</dd></div>
          <div><dt className="text-sm text-white/50">Firmware</dt><dd className="font-medium text-white">{miner.firmware_version || '--'}</dd></div>
          <div><dt className="text-sm text-white/50">Location</dt><dd className="font-medium text-white">{miner.location || '--'}</dd></div>
        </dl>
      </div>
    </div>
  )
}
