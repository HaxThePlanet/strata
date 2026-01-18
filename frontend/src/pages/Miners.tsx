import { useState, useEffect, useRef } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { minersApi, Miner } from '../api/client'
import { useWebSocketStore } from '../store/websocket'
import {
  Search,
  RotateCw,
  MoreVertical,
  CheckCircle,
  XCircle,
  AlertTriangle,
  Plus,
} from 'lucide-react'
import AddMinerDialog from '../components/AddMinerDialog'
import clsx from 'clsx'

// Extended Miner type with WebSocket metadata
interface MinerWithMeta extends Miner {
  _statusChanged?: number
}

const statusColors = {
  online: { badge: 'badge-success', icon: CheckCircle },
  offline: { badge: 'badge-danger', icon: XCircle },
  warning: { badge: 'badge-warning', icon: AlertTriangle },
  error: { badge: 'badge-danger', icon: XCircle },
  rebooting: { badge: 'badge-info', icon: RotateCw },
  updating: { badge: 'badge-purple', icon: RotateCw },
}

export default function MinersPage() {
  const queryClient = useQueryClient()
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState<string>('')
  const [selectedMiners, setSelectedMiners] = useState<string[]>([])
  const [highlightedRows, setHighlightedRows] = useState<Set<string>>(new Set())
  const [showAddDialog, setShowAddDialog] = useState(false)
  const previousMinersRef = useRef<MinerWithMeta[] | null>(null)

  const wsStatus = useWebSocketStore((state) => state.status)
  const refetchInterval = wsStatus === 'connected' ? false : 30000

  const { data: miners, isLoading } = useQuery({
    queryKey: ['miners', { status: statusFilter }],
    queryFn: () =>
      minersApi.list({ status: statusFilter || undefined }).then((res) => res.data),
    refetchInterval,
  })

  // Track status changes and highlight rows
  useEffect(() => {
    if (!miners || !previousMinersRef.current) {
      previousMinersRef.current = miners as MinerWithMeta[] || null
      return
    }

    const changedIds = new Set<string>()
    const prevMap = new Map(previousMinersRef.current.map((m) => [m.id, m]))

    for (const miner of miners as MinerWithMeta[]) {
      const prev = prevMap.get(miner.id)
      if (prev && prev.status !== miner.status) {
        changedIds.add(miner.id)
      }
    }

    if (changedIds.size > 0) {
      setHighlightedRows((prev) => new Set([...prev, ...changedIds]))
      // Clear highlights after animation
      setTimeout(() => {
        setHighlightedRows((prev) => {
          const next = new Set(prev)
          changedIds.forEach((id) => next.delete(id))
          return next
        })
      }, 2000)
    }

    previousMinersRef.current = miners as MinerWithMeta[]
  }, [miners])

  const rebootMutation = useMutation({
    mutationFn: (id: string) => minersApi.sendCommand(id, 'reboot'),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['miners'] })
    },
  })

  const bulkRebootMutation = useMutation({
    mutationFn: (ids: string[]) => minersApi.bulkAction(ids, 'reboot'),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['miners'] })
      setSelectedMiners([])
    },
  })

  const filteredMiners = miners?.filter(
    (miner) =>
      miner.ip_address.includes(search) ||
      miner.hostname?.toLowerCase().includes(search.toLowerCase()) ||
      miner.model?.toLowerCase().includes(search.toLowerCase())
  )

  const toggleSelect = (id: string) => {
    setSelectedMiners((prev) =>
      prev.includes(id) ? prev.filter((m) => m !== id) : [...prev, id]
    )
  }

  const toggleSelectAll = () => {
    if (selectedMiners.length === filteredMiners?.length) {
      setSelectedMiners([])
    } else {
      setSelectedMiners(filteredMiners?.map((m) => m.id) || [])
    }
  }

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-500" />
      </div>
    )
  }

  return (
    <div>
      <div className="mb-8 flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Miners</h1>
          <p className="text-white/60">Manage your mining fleet</p>
        </div>
        <div className="flex gap-2">
          {selectedMiners.length > 0 && (
            <button
              onClick={() => bulkRebootMutation.mutate(selectedMiners)}
              className="btn btn-secondary flex items-center gap-2"
            >
              <RotateCw className="h-4 w-4" />
              Reboot Selected ({selectedMiners.length})
            </button>
          )}
          <button
            onClick={() => setShowAddDialog(true)}
            className="btn btn-primary flex items-center gap-2"
          >
            <Plus className="h-4 w-4" />
            Add Miner
          </button>
        </div>
      </div>

      {/* Filters */}
      <div className="card mb-6">
        <div className="flex flex-col sm:flex-row gap-4">
          <div className="flex-1 relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-5 w-5 text-white/40" />
            <input
              type="text"
              placeholder="Search by IP, hostname, or model..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="input pl-10"
            />
          </div>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="input w-auto"
          >
            <option value="">All Status</option>
            <option value="online">Online</option>
            <option value="offline">Offline</option>
            <option value="warning">Warning</option>
            <option value="error">Error</option>
          </select>
        </div>
      </div>

      {/* Miners table */}
      <div className="card overflow-hidden p-0">
        <div className="overflow-x-auto">
          <table className="table-glass">
            <thead>
              <tr>
                <th className="w-12">
                  <input
                    type="checkbox"
                    checked={selectedMiners.length === filteredMiners?.length && filteredMiners?.length > 0}
                    onChange={toggleSelectAll}
                    className="rounded bg-white/10 border-white/20"
                  />
                </th>
                <th>IP Address</th>
                <th>Model</th>
                <th>Hashrate</th>
                <th>Temperature</th>
                <th>Status</th>
                <th>Last Seen</th>
                <th className="w-24"></th>
              </tr>
            </thead>
            <tbody>
              {filteredMiners?.map((miner) => {
                const status = statusColors[miner.status] || statusColors.offline
                const StatusIcon = status.icon
                const isHighlighted = highlightedRows.has(miner.id)
                return (
                  <tr
                    key={miner.id}
                    className={clsx(
                      isHighlighted && 'animate-highlight'
                    )}
                  >
                    <td>
                      <input
                        type="checkbox"
                        checked={selectedMiners.includes(miner.id)}
                        onChange={() => toggleSelect(miner.id)}
                        className="rounded bg-white/10 border-white/20"
                      />
                    </td>
                    <td>
                      <Link
                        to={`/miners/${miner.id}`}
                        className="font-medium text-primary-400 hover:text-primary-300"
                      >
                        {miner.ip_address}
                      </Link>
                      {miner.hostname && (
                        <p className="text-sm text-white/50">{miner.hostname}</p>
                      )}
                    </td>
                    <td>
                      <div className="text-sm">
                        <p className="font-medium text-white">{miner.model || 'Unknown'}</p>
                        <p className="text-white/50">{miner.manufacturer}</p>
                      </div>
                    </td>
                    <td className="text-white/60">--</td>
                    <td className="text-white/60">--</td>
                    <td>
                      <span
                        className={clsx(
                          'badge transition-all duration-300',
                          status.badge
                        )}
                      >
                        <StatusIcon className={clsx('h-3 w-3', miner.status === 'rebooting' && 'animate-spin')} />
                        {miner.status}
                      </span>
                    </td>
                    <td className="text-sm text-white/50">
                      {miner.last_seen
                        ? new Date(miner.last_seen).toLocaleString()
                        : 'Never'}
                    </td>
                    <td>
                      <div className="flex items-center gap-2">
                        <button
                          onClick={() => rebootMutation.mutate(miner.id)}
                          className="p-2 text-white/40 hover:text-white rounded-lg hover:bg-white/10 transition-colors"
                          title="Reboot"
                        >
                          <RotateCw className="h-4 w-4" />
                        </button>
                        <button className="p-2 text-white/40 hover:text-white rounded-lg hover:bg-white/10 transition-colors">
                          <MoreVertical className="h-4 w-4" />
                        </button>
                      </div>
                    </td>
                  </tr>
                )
              })}
              {(!filteredMiners || filteredMiners.length === 0) && (
                <tr>
                  <td colSpan={8} className="p-8 text-center text-white/50">
                    No miners found
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Add Miner Dialog */}
      {showAddDialog && (
        <AddMinerDialog
          onClose={() => setShowAddDialog(false)}
          onSuccess={() => {
            setShowAddDialog(false)
            queryClient.invalidateQueries({ queryKey: ['miners'] })
          }}
        />
      )}
    </div>
  )
}
