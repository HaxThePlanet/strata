import { useState, useEffect, useRef } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { minersApi, Miner } from '../api/client'
import { useWebSocketStore } from '../store/websocket'
import { STATUS_COLORS } from '../theme/constants'
import {
  Search,
  RotateCw,
  MoreVertical,
  CheckCircle,
  XCircle,
  AlertTriangle,
  Plus,
  Filter,
  ChevronRight,
} from 'lucide-react'
import AddMinerDialog from '../components/AddMinerDialog'
import clsx from 'clsx'

// Extended Miner type with WebSocket metadata
interface MinerWithMeta extends Miner {
  _statusChanged?: number
}

const statusIcons = {
  online: CheckCircle,
  offline: XCircle,
  warning: AlertTriangle,
  error: XCircle,
  rebooting: RotateCw,
  updating: RotateCw,
}

// Loading skeleton
function MinersSkeleton() {
  return (
    <div className="animate-fade-in">
      <div className="flex justify-between items-center mb-6">
        <div>
          <div className="h-8 w-32 skeleton-text mb-2" />
          <div className="h-4 w-48 skeleton-text-sm" />
        </div>
        <div className="h-10 w-28 skeleton rounded-lg" />
      </div>
      <div className="card mb-6">
        <div className="h-10 skeleton rounded-lg" />
      </div>
      <div className="card p-0">
        {[...Array(5)].map((_, i) => (
          <div key={i} className="p-4 border-b border-white/5 last:border-0">
            <div className="flex items-center gap-4">
              <div className="h-5 w-5 skeleton rounded" />
              <div className="flex-1">
                <div className="h-4 w-32 skeleton-text mb-2" />
                <div className="h-3 w-24 skeleton-text-sm" />
              </div>
              <div className="h-6 w-16 skeleton rounded-full" />
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

// Mobile card view for a single miner
function MinerCard({
  miner,
  isSelected,
  isHighlighted,
  onSelect,
  onReboot,
}: {
  miner: Miner
  isSelected: boolean
  isHighlighted: boolean
  onSelect: () => void
  onReboot: () => void
}) {
  const statusConfig = STATUS_COLORS[miner.status as keyof typeof STATUS_COLORS] || STATUS_COLORS.offline
  const StatusIcon = statusIcons[miner.status as keyof typeof statusIcons] || XCircle

  return (
    <div
      className={clsx(
        'p-4 border-b border-white/5 last:border-0 transition-all duration-300',
        isHighlighted && 'animate-highlight'
      )}
    >
      <div className="flex items-start gap-3">
        <input
          type="checkbox"
          checked={isSelected}
          onChange={onSelect}
          className="checkbox mt-1 flex-shrink-0"
        />
        <Link to={`/miners/${miner.id}`} className="flex-1 min-w-0">
          <div className="flex items-center justify-between mb-2">
            <span className="font-medium text-primary-400 hover:text-primary-300 truncate">
              {miner.ip_address}
            </span>
            <span className={clsx('badge', statusConfig.badge)}>
              <StatusIcon className={clsx('h-3 w-3', miner.status === 'rebooting' && 'animate-spin')} />
              {miner.status}
            </span>
          </div>
          {miner.hostname && (
            <p className="text-sm text-white/50 truncate mb-2">{miner.hostname}</p>
          )}
          <div className="flex items-center justify-between text-sm">
            <div className="text-white/60">
              {miner.model || 'Unknown'} {miner.manufacturer && `- ${miner.manufacturer}`}
            </div>
            <ChevronRight className="h-4 w-4 text-white/30 flex-shrink-0" />
          </div>
          <div className="text-xs text-white/40 mt-1">
            Last seen: {miner.last_seen ? new Date(miner.last_seen).toLocaleString() : 'Never'}
          </div>
        </Link>
      </div>
      <div className="flex justify-end mt-3 pt-3 border-t border-white/5">
        <button
          onClick={(e) => {
            e.preventDefault()
            onReboot()
          }}
          className="btn btn-sm btn-ghost text-white/60 hover:text-white"
        >
          <RotateCw className="h-4 w-4" />
          Reboot
        </button>
      </div>
    </div>
  )
}

export default function MinersPage() {
  const queryClient = useQueryClient()
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState<string>('')
  const [selectedMiners, setSelectedMiners] = useState<string[]>([])
  const [highlightedRows, setHighlightedRows] = useState<Set<string>>(new Set())
  const [showAddDialog, setShowAddDialog] = useState(false)
  const [showMobileFilters, setShowMobileFilters] = useState(false)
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
    return <MinersSkeleton />
  }

  return (
    <div className="animate-fade-in">
      {/* Header */}
      <div className="mb-4 sm:mb-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl sm:text-2xl font-bold text-white">Miners</h1>
          <p className="text-sm sm:text-base text-white/60">Manage your mining fleet</p>
        </div>
        <div className="flex gap-2">
          {selectedMiners.length > 0 && (
            <button
              onClick={() => bulkRebootMutation.mutate(selectedMiners)}
              className="btn btn-secondary btn-sm sm:btn-md"
            >
              <RotateCw className="h-4 w-4" />
              <span className="hidden sm:inline">Reboot</span> ({selectedMiners.length})
            </button>
          )}
          <button
            onClick={() => setShowAddDialog(true)}
            className="btn btn-primary btn-sm sm:btn-md"
          >
            <Plus className="h-4 w-4" />
            <span className="hidden sm:inline">Add Miner</span>
          </button>
        </div>
      </div>

      {/* Filters */}
      <div className="card card-mobile glass-frost glass-shine mb-4 sm:mb-6">
        <div className="flex flex-col sm:flex-row gap-3 sm:gap-4">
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
          {/* Desktop filter */}
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="select w-full sm:w-auto hidden sm:block"
          >
            <option value="">All Status</option>
            <option value="online">Online</option>
            <option value="offline">Offline</option>
            <option value="warning">Warning</option>
            <option value="error">Error</option>
          </select>
          {/* Mobile filter button */}
          <button
            onClick={() => setShowMobileFilters(!showMobileFilters)}
            className="btn btn-secondary sm:hidden"
          >
            <Filter className="h-4 w-4" />
            Filter
            {statusFilter && <span className="badge badge-primary badge-sm ml-1">1</span>}
          </button>
        </div>
        {/* Mobile filter dropdown */}
        {showMobileFilters && (
          <div className="mt-3 pt-3 border-t border-white/10 sm:hidden">
            <label className="label">Status</label>
            <select
              value={statusFilter}
              onChange={(e) => {
                setStatusFilter(e.target.value)
                setShowMobileFilters(false)
              }}
              className="select w-full"
            >
              <option value="">All Status</option>
              <option value="online">Online</option>
              <option value="offline">Offline</option>
              <option value="warning">Warning</option>
              <option value="error">Error</option>
            </select>
          </div>
        )}
      </div>

      {/* Results count */}
      {filteredMiners && (
        <div className="text-sm text-white/50 mb-3">
          {filteredMiners.length} miner{filteredMiners.length !== 1 ? 's' : ''} found
          {statusFilter && ` (filtered by ${statusFilter})`}
        </div>
      )}

      {/* Mobile card view */}
      <div className="md:hidden card card-flush glass-frost overflow-hidden">
        {filteredMiners?.map((miner) => (
          <MinerCard
            key={miner.id}
            miner={miner}
            isSelected={selectedMiners.includes(miner.id)}
            isHighlighted={highlightedRows.has(miner.id)}
            onSelect={() => toggleSelect(miner.id)}
            onReboot={() => rebootMutation.mutate(miner.id)}
          />
        ))}
        {(!filteredMiners || filteredMiners.length === 0) && (
          <div className="p-8 text-center text-white/50">
            No miners found
          </div>
        )}
      </div>

      {/* Desktop table view */}
      <div className="hidden md:block card glass-deep overflow-hidden p-0">
        <div className="overflow-x-auto">
          <table className="table-glass">
            <thead>
              <tr>
                <th className="w-12">
                  <input
                    type="checkbox"
                    checked={selectedMiners.length === filteredMiners?.length && filteredMiners?.length > 0}
                    onChange={toggleSelectAll}
                    className="checkbox"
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
                const statusConfig = STATUS_COLORS[miner.status as keyof typeof STATUS_COLORS] || STATUS_COLORS.offline
                const StatusIcon = statusIcons[miner.status as keyof typeof statusIcons] || XCircle
                const isHighlighted = highlightedRows.has(miner.id)
                return (
                  <tr
                    key={miner.id}
                    className={clsx(isHighlighted && 'animate-highlight')}
                  >
                    <td>
                      <input
                        type="checkbox"
                        checked={selectedMiners.includes(miner.id)}
                        onChange={() => toggleSelect(miner.id)}
                        className="checkbox"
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
                      <span className={clsx('badge transition-all duration-300', statusConfig.badge)}>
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
                      <div className="flex items-center gap-1">
                        <button
                          onClick={() => rebootMutation.mutate(miner.id)}
                          className="btn btn-icon btn-ghost text-white/40 hover:text-white"
                          title="Reboot"
                        >
                          <RotateCw className="h-4 w-4" />
                        </button>
                        <button className="btn btn-icon btn-ghost text-white/40 hover:text-white">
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
