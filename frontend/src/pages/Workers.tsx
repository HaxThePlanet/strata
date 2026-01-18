import { useState } from 'react'
import WorkerCard, { WorkerData } from '../components/WorkerCard'
import { FleetSummaryBar } from '../components/QuickStatsBar'
import clsx from 'clsx'
import {
  Search,
  LayoutGrid,
  List,
  SortAsc,
  RotateCw,
  Power,
  Settings,
  Download,
  RefreshCw,
  Zap,
  Activity,
  Thermometer,
  Fan,
} from 'lucide-react'

// Mock data for demonstration
const mockWorkers: WorkerData[] = [
  {
    id: '1',
    name: 'antminer-s19-001',
    ip: '192.168.1.101',
    model: 'Antminer S19 Pro',
    manufacturer: 'Bitmain',
    status: 'online',
    hashrate: 110.5,
    hashrateUnit: 'TH/s',
    temperature: 65,
    fanSpeed: 72,
    power: 3250,
    efficiency: 29.4,
    uptime: '15d 4h',
    pool: 'stratum+tcp://pool.example.com:3333',
    acceptedShares: 15234,
    rejectedShares: 12,
    hashboards: [
      { status: 'ok', temp: 63 },
      { status: 'ok', temp: 65 },
      { status: 'ok', temp: 64 },
    ],
    firmware: 'Stock',
    lastSeen: '2024-01-15T10:30:00Z',
  },
  {
    id: '2',
    name: 'antminer-s19-002',
    ip: '192.168.1.102',
    model: 'Antminer S19 Pro',
    manufacturer: 'Bitmain',
    status: 'warning',
    hashrate: 95.2,
    hashrateUnit: 'TH/s',
    temperature: 78,
    fanSpeed: 95,
    power: 3450,
    efficiency: 36.2,
    uptime: '8d 12h',
    pool: 'stratum+tcp://pool.example.com:3333',
    acceptedShares: 12456,
    rejectedShares: 156,
    hashboards: [
      { status: 'ok', temp: 75 },
      { status: 'warning', temp: 82 },
      { status: 'ok', temp: 76 },
    ],
    firmware: 'Vnish',
    lastSeen: '2024-01-15T10:29:00Z',
  },
  {
    id: '3',
    name: 'whatsminer-m30s-001',
    ip: '192.168.1.103',
    model: 'Whatsminer M30S++',
    manufacturer: 'MicroBT',
    status: 'online',
    hashrate: 112.0,
    hashrateUnit: 'TH/s',
    temperature: 62,
    fanSpeed: 68,
    power: 3100,
    efficiency: 27.7,
    uptime: '22d 8h',
    pool: 'stratum+tcp://pool.example.com:3333',
    acceptedShares: 28450,
    rejectedShares: 45,
    hashboards: [
      { status: 'ok', temp: 60 },
      { status: 'ok', temp: 63 },
      { status: 'ok', temp: 61 },
    ],
    firmware: 'Stock',
    lastSeen: '2024-01-15T10:30:00Z',
  },
  {
    id: '4',
    name: 'antminer-s21-001',
    ip: '192.168.1.104',
    model: 'Antminer S21',
    manufacturer: 'Bitmain',
    status: 'online',
    hashrate: 195.0,
    hashrateUnit: 'TH/s',
    temperature: 58,
    fanSpeed: 55,
    power: 3500,
    efficiency: 17.9,
    uptime: '5d 16h',
    pool: 'stratum+tcp://pool.example.com:3333',
    acceptedShares: 8765,
    rejectedShares: 8,
    hashboards: [
      { status: 'ok', temp: 56 },
      { status: 'ok', temp: 59 },
      { status: 'ok', temp: 57 },
      { status: 'ok', temp: 58 },
    ],
    firmware: 'BraiinsOS+',
    lastSeen: '2024-01-15T10:30:00Z',
  },
  {
    id: '5',
    name: 'antminer-s19-003',
    ip: '192.168.1.105',
    model: 'Antminer S19 XP',
    manufacturer: 'Bitmain',
    status: 'offline',
    hashrate: 0,
    hashrateUnit: 'TH/s',
    temperature: 0,
    fanSpeed: 0,
    power: 0,
    efficiency: 0,
    uptime: '0d 0h',
    pool: 'stratum+tcp://pool.example.com:3333',
    acceptedShares: 45678,
    rejectedShares: 234,
    hashboards: [
      { status: 'offline', temp: 0 },
      { status: 'offline', temp: 0 },
      { status: 'offline', temp: 0 },
    ],
    firmware: 'Stock',
    lastSeen: '2024-01-14T23:45:00Z',
  },
  {
    id: '6',
    name: 'iceriver-ks3-001',
    ip: '192.168.1.106',
    model: 'IceRiver KS3',
    manufacturer: 'IceRiver',
    status: 'online',
    hashrate: 8.0,
    hashrateUnit: 'TH/s',
    temperature: 45,
    fanSpeed: 40,
    power: 3200,
    efficiency: 400.0,
    uptime: '30d 2h',
    pool: 'stratum+tcp://kaspa.pool.com:3333',
    acceptedShares: 156789,
    rejectedShares: 89,
    hashboards: [
      { status: 'ok', temp: 44 },
      { status: 'ok', temp: 46 },
    ],
    firmware: 'Stock',
    lastSeen: '2024-01-15T10:30:00Z',
  },
  {
    id: '7',
    name: 'antminer-s19-004',
    ip: '192.168.1.107',
    model: 'Antminer S19 Pro',
    manufacturer: 'Bitmain',
    status: 'error',
    hashrate: 35.2,
    hashrateUnit: 'TH/s',
    temperature: 89,
    fanSpeed: 100,
    power: 3600,
    efficiency: 102.3,
    uptime: '2d 4h',
    pool: 'stratum+tcp://pool.example.com:3333',
    acceptedShares: 2345,
    rejectedShares: 567,
    hashboards: [
      { status: 'error', temp: 92 },
      { status: 'ok', temp: 75 },
      { status: 'error', temp: 88 },
    ],
    firmware: 'Vnish',
    lastSeen: '2024-01-15T10:28:00Z',
  },
  {
    id: '8',
    name: 'whatsminer-m50-001',
    ip: '192.168.1.108',
    model: 'Whatsminer M50',
    manufacturer: 'MicroBT',
    status: 'rebooting',
    hashrate: 0,
    hashrateUnit: 'TH/s',
    temperature: 0,
    fanSpeed: 0,
    power: 0,
    efficiency: 0,
    uptime: '0d 0h',
    pool: 'stratum+tcp://pool.example.com:3333',
    acceptedShares: 34567,
    rejectedShares: 123,
    hashboards: [
      { status: 'offline', temp: 0 },
      { status: 'offline', temp: 0 },
      { status: 'offline', temp: 0 },
    ],
    firmware: 'Stock',
    lastSeen: '2024-01-15T10:25:00Z',
  },
]

type ViewMode = 'grid' | 'list' | 'compact'
type SortField = 'name' | 'hashrate' | 'temperature' | 'power' | 'status'

export default function WorkersPage() {
  const [viewMode, setViewMode] = useState<ViewMode>('grid')
  const [selectedWorkers, setSelectedWorkers] = useState<string[]>([])
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState<string>('')
  const [sortField, setSortField] = useState<SortField>('name')
  const [sortAsc, setSortAsc] = useState(true)

  // Filter and sort workers
  const filteredWorkers = mockWorkers
    .filter((w) => {
      const matchesSearch =
        w.name.toLowerCase().includes(search.toLowerCase()) ||
        w.ip.includes(search) ||
        w.model.toLowerCase().includes(search.toLowerCase())
      const matchesStatus = !statusFilter || w.status === statusFilter
      return matchesSearch && matchesStatus
    })
    .sort((a, b) => {
      let compare = 0
      switch (sortField) {
        case 'name':
          compare = a.name.localeCompare(b.name)
          break
        case 'hashrate':
          compare = a.hashrate - b.hashrate
          break
        case 'temperature':
          compare = a.temperature - b.temperature
          break
        case 'power':
          compare = a.power - b.power
          break
        case 'status':
          compare = a.status.localeCompare(b.status)
          break
      }
      return sortAsc ? compare : -compare
    })

  const toggleSelect = (id: string) => {
    setSelectedWorkers((prev) =>
      prev.includes(id) ? prev.filter((w) => w !== id) : [...prev, id]
    )
  }

  const toggleSelectAll = () => {
    if (selectedWorkers.length === filteredWorkers.length) {
      setSelectedWorkers([])
    } else {
      setSelectedWorkers(filteredWorkers.map((w) => w.id))
    }
  }

  // Calculate fleet stats
  const online = mockWorkers.filter((w) => w.status === 'online').length
  const warning = mockWorkers.filter((w) => w.status === 'warning').length
  const offline = mockWorkers.filter((w) => ['offline', 'error'].includes(w.status)).length
  const totalHashrate = mockWorkers.reduce((sum, w) => sum + w.hashrate, 0) / 1000 // PH/s
  const totalPower = mockWorkers.reduce((sum, w) => sum + w.power, 0) / 1000000 // MW

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Workers</h1>
          <p className="text-white/60">Manage and monitor your mining fleet</p>
        </div>
        <div className="flex items-center gap-2">
          <button className="btn btn-secondary flex items-center gap-2">
            <Download className="w-4 h-4" />
            Export
          </button>
          <button className="btn btn-primary flex items-center gap-2">
            <RefreshCw className="w-4 h-4" />
            Refresh All
          </button>
        </div>
      </div>

      {/* Fleet Summary Bar */}
      <FleetSummaryBar
        total={mockWorkers.length}
        online={online}
        warning={warning}
        offline={offline}
        hashrate={totalHashrate}
        power={totalPower}
      />

      {/* Controls Bar */}
      <div className="card glass-frost p-4">
        <div className="flex flex-col lg:flex-row gap-4">
          {/* Search */}
          <div className="flex-1 relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-white/40" />
            <input
              type="text"
              placeholder="Search by name, IP, or model..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="input pl-10"
            />
          </div>

          {/* Filters */}
          <div className="flex items-center gap-2">
            {/* Status Filter */}
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="input w-auto"
            >
              <option value="">All Status</option>
              <option value="online">Online</option>
              <option value="warning">Warning</option>
              <option value="error">Error</option>
              <option value="offline">Offline</option>
              <option value="rebooting">Rebooting</option>
            </select>

            {/* Sort */}
            <div className="flex items-center">
              <select
                value={sortField}
                onChange={(e) => setSortField(e.target.value as SortField)}
                className="input w-auto rounded-r-none border-r-0"
              >
                <option value="name">Name</option>
                <option value="hashrate">Hashrate</option>
                <option value="temperature">Temperature</option>
                <option value="power">Power</option>
                <option value="status">Status</option>
              </select>
              <button
                onClick={() => setSortAsc(!sortAsc)}
                className={clsx(
                  'px-3 py-2 border border-white/10 rounded-r-lg bg-white/5 text-white/60 hover:text-white transition-colors',
                  !sortAsc && 'rotate-180'
                )}
              >
                <SortAsc className="w-4 h-4" />
              </button>
            </div>

            {/* View Toggle */}
            <div className="flex items-center border border-white/10 rounded-lg overflow-hidden glass-layered">
              <button
                onClick={() => setViewMode('grid')}
                className={clsx(
                  'p-2 transition-colors',
                  viewMode === 'grid' ? 'bg-primary-600 text-white' : 'text-white/60 hover:text-white hover:bg-white/10'
                )}
                title="Grid View"
              >
                <LayoutGrid className="w-4 h-4" />
              </button>
              <button
                onClick={() => setViewMode('compact')}
                className={clsx(
                  'p-2 transition-colors border-l border-r border-white/10',
                  viewMode === 'compact' ? 'bg-primary-600 text-white' : 'text-white/60 hover:text-white hover:bg-white/10'
                )}
                title="Compact View"
              >
                <LayoutGrid className="w-4 h-4" style={{ transform: 'scale(0.8)' }} />
              </button>
              <button
                onClick={() => setViewMode('list')}
                className={clsx(
                  'p-2 transition-colors',
                  viewMode === 'list' ? 'bg-primary-600 text-white' : 'text-white/60 hover:text-white hover:bg-white/10'
                )}
                title="List View"
              >
                <List className="w-4 h-4" />
              </button>
            </div>
          </div>
        </div>

        {/* Bulk Actions */}
        {selectedWorkers.length > 0 && (
          <div className="flex items-center gap-4 mt-4 pt-4 border-t border-white/10">
            <span className="text-sm text-white/60">
              {selectedWorkers.length} worker{selectedWorkers.length > 1 ? 's' : ''} selected
            </span>
            <div className="flex items-center gap-2">
              <button className="btn btn-secondary text-sm flex items-center gap-2">
                <RotateCw className="w-4 h-4" />
                Reboot
              </button>
              <button className="btn btn-secondary text-sm flex items-center gap-2">
                <Settings className="w-4 h-4" />
                Configure
              </button>
              <button className="btn btn-secondary text-sm flex items-center gap-2">
                <Zap className="w-4 h-4" />
                Apply Tuning
              </button>
              <button className="btn btn-danger text-sm flex items-center gap-2">
                <Power className="w-4 h-4" />
                Power Off
              </button>
            </div>
            <button
              onClick={() => setSelectedWorkers([])}
              className="ml-auto text-sm text-white/50 hover:text-white"
            >
              Clear Selection
            </button>
          </div>
        )}
      </div>

      {/* Workers Grid/List */}
      {viewMode === 'grid' && (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {filteredWorkers.map((worker) => (
            <WorkerCard
              key={worker.id}
              worker={worker}
              selected={selectedWorkers.includes(worker.id)}
              onSelect={toggleSelect}
              onReboot={(id) => console.log('Reboot', id)}
            />
          ))}
        </div>
      )}

      {viewMode === 'compact' && (
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5 gap-3">
          {filteredWorkers.map((worker) => (
            <WorkerCard
              key={worker.id}
              worker={worker}
              selected={selectedWorkers.includes(worker.id)}
              onSelect={toggleSelect}
              compact
            />
          ))}
        </div>
      )}

      {viewMode === 'list' && (
        <div className="card glass-deep overflow-hidden p-0">
          <div className="overflow-x-auto">
            <table className="table-glass">
              <thead>
                <tr>
                  <th className="w-12">
                    <input
                      type="checkbox"
                      checked={selectedWorkers.length === filteredWorkers.length && filteredWorkers.length > 0}
                      onChange={toggleSelectAll}
                      className="rounded bg-white/10 border-white/20"
                    />
                  </th>
                  <th>Status</th>
                  <th>Worker</th>
                  <th>Model</th>
                  <th>
                    <div className="flex items-center gap-1">
                      <Activity className="w-4 h-4 text-green-400" />
                      Hashrate
                    </div>
                  </th>
                  <th>
                    <div className="flex items-center gap-1">
                      <Thermometer className="w-4 h-4 text-blue-400" />
                      Temp
                    </div>
                  </th>
                  <th>
                    <div className="flex items-center gap-1">
                      <Fan className="w-4 h-4 text-cyan-400" />
                      Fan
                    </div>
                  </th>
                  <th>
                    <div className="flex items-center gap-1">
                      <Zap className="w-4 h-4 text-yellow-400" />
                      Power
                    </div>
                  </th>
                  <th>Efficiency</th>
                  <th>Pool</th>
                  <th>Uptime</th>
                  <th className="w-20"></th>
                </tr>
              </thead>
              <tbody>
                {filteredWorkers.map((worker) => (
                  <tr
                    key={worker.id}
                    className={clsx(selectedWorkers.includes(worker.id) && 'bg-primary-500/10')}
                  >
                    <td>
                      <input
                        type="checkbox"
                        checked={selectedWorkers.includes(worker.id)}
                        onChange={() => toggleSelect(worker.id)}
                        className="rounded bg-white/10 border-white/20"
                      />
                    </td>
                    <td>
                      <div className="flex items-center gap-2">
                        <div className={clsx(
                          'w-2.5 h-2.5 rounded-full',
                          worker.status === 'online' && 'bg-green-500',
                          worker.status === 'warning' && 'bg-yellow-500',
                          worker.status === 'error' && 'bg-red-500',
                          worker.status === 'offline' && 'bg-gray-500',
                          worker.status === 'rebooting' && 'bg-blue-500 animate-pulse'
                        )} />
                      </div>
                    </td>
                    <td>
                      <div>
                        <p className="font-medium text-white">{worker.name}</p>
                        <p className="text-xs text-white/50">{worker.ip}</p>
                      </div>
                    </td>
                    <td className="text-sm text-white/70">{worker.model}</td>
                    <td>
                      <span className="font-semibold text-white">
                        {worker.hashrate.toFixed(1)} {worker.hashrateUnit}
                      </span>
                    </td>
                    <td>
                      <span className={clsx(
                        'font-medium',
                        worker.temperature > 80 ? 'text-red-400' :
                        worker.temperature > 70 ? 'text-yellow-400' : 'text-white'
                      )}>
                        {worker.temperature}°C
                      </span>
                    </td>
                    <td className="text-white/70">{worker.fanSpeed}%</td>
                    <td className="text-white/70">{worker.power}W</td>
                    <td className="text-white/70">{worker.efficiency.toFixed(1)} J/TH</td>
                    <td className="text-xs text-white/50 max-w-[150px] truncate">{worker.pool}</td>
                    <td className="text-sm text-white/50">{worker.uptime}</td>
                    <td>
                      <div className="flex items-center gap-1">
                        <button className="p-1.5 text-white/40 hover:text-white rounded hover:bg-white/10 transition-colors">
                          <RotateCw className="w-4 h-4" />
                        </button>
                        <button className="p-1.5 text-white/40 hover:text-white rounded hover:bg-white/10 transition-colors">
                          <Settings className="w-4 h-4" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Empty State */}
      {filteredWorkers.length === 0 && (
        <div className="card p-12 text-center">
          <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-white/5 flex items-center justify-center">
            <Search className="w-8 h-8 text-white/30" />
          </div>
          <h3 className="text-lg font-medium text-white mb-2">No workers found</h3>
          <p className="text-white/50">Try adjusting your search or filters</p>
        </div>
      )}
    </div>
  )
}
