import { useState } from 'react'
import clsx from 'clsx'
import {
  Layers,
  Plus,
  Search,
  Edit2,
  Trash2,
  Copy,
  Play,
  Pause,
  Settings,
  Users,
  Cpu,
  Server,
  Zap,
  MoreVertical,
  ChevronRight,
  FolderOpen,
  Tag,
} from 'lucide-react'

interface Flightsheet {
  id: string
  name: string
  description: string
  minerModel: string
  firmware: string
  pool: {
    name: string
    url: string
    user: string
  }
  overclock: {
    frequency: number
    voltage: number
    fanSpeed: number
  }
  minerCount: number
  status: 'active' | 'paused' | 'draft'
  createdAt: string
  updatedAt: string
}

interface MinerGroup {
  id: string
  name: string
  color: string
  minerCount: number
  hashrate: number
  status: { online: number; offline: number; warning: number }
  flightsheet: string | null
}

// Mock data
const mockFlightsheets: Flightsheet[] = [
  {
    id: '1',
    name: 'S19 Pro Standard',
    description: 'Standard configuration for Antminer S19 Pro',
    minerModel: 'Antminer S19 Pro',
    firmware: 'Stock',
    pool: {
      name: 'Primary Pool',
      url: 'stratum+tcp://pool.example.com:3333',
      user: 'wallet.worker',
    },
    overclock: {
      frequency: 675,
      voltage: 1350,
      fanSpeed: 100,
    },
    minerCount: 28,
    status: 'active',
    createdAt: '2024-01-01T00:00:00Z',
    updatedAt: '2024-01-15T10:00:00Z',
  },
  {
    id: '2',
    name: 'S19 Pro Underclocked',
    description: 'Power-saving mode for hot weather',
    minerModel: 'Antminer S19 Pro',
    firmware: 'Vnish',
    pool: {
      name: 'Primary Pool',
      url: 'stratum+tcp://pool.example.com:3333',
      user: 'wallet.worker',
    },
    overclock: {
      frequency: 550,
      voltage: 1200,
      fanSpeed: 80,
    },
    minerCount: 12,
    status: 'active',
    createdAt: '2024-01-05T00:00:00Z',
    updatedAt: '2024-01-14T15:30:00Z',
  },
  {
    id: '3',
    name: 'S21 Optimized',
    description: 'Maximum efficiency configuration',
    minerModel: 'Antminer S21',
    firmware: 'BraiinsOS+',
    pool: {
      name: 'Primary Pool',
      url: 'stratum+tcp://pool.example.com:3333',
      user: 'wallet.worker',
    },
    overclock: {
      frequency: 500,
      voltage: 1300,
      fanSpeed: 60,
    },
    minerCount: 8,
    status: 'active',
    createdAt: '2024-01-08T00:00:00Z',
    updatedAt: '2024-01-15T08:00:00Z',
  },
  {
    id: '4',
    name: 'Test Config',
    description: 'Testing new overclock settings',
    minerModel: 'Antminer S19 XP',
    firmware: 'Vnish',
    pool: {
      name: 'Test Pool',
      url: 'stratum+tcp://testnet.pool.com:3333',
      user: 'test.worker',
    },
    overclock: {
      frequency: 700,
      voltage: 1400,
      fanSpeed: 100,
    },
    minerCount: 2,
    status: 'draft',
    createdAt: '2024-01-12T00:00:00Z',
    updatedAt: '2024-01-15T09:00:00Z',
  },
]

const mockGroups: MinerGroup[] = [
  {
    id: '1',
    name: 'Building A - Row 1',
    color: '#22c55e',
    minerCount: 24,
    hashrate: 2640,
    status: { online: 22, offline: 1, warning: 1 },
    flightsheet: 'S19 Pro Standard',
  },
  {
    id: '2',
    name: 'Building A - Row 2',
    color: '#3b82f6',
    minerCount: 24,
    hashrate: 2580,
    status: { online: 23, offline: 0, warning: 1 },
    flightsheet: 'S19 Pro Standard',
  },
  {
    id: '3',
    name: 'Building B - New Units',
    color: '#8b5cf6',
    minerCount: 8,
    hashrate: 1560,
    status: { online: 8, offline: 0, warning: 0 },
    flightsheet: 'S21 Optimized',
  },
  {
    id: '4',
    name: 'Hot Zone',
    color: '#ef4444',
    minerCount: 12,
    hashrate: 1080,
    status: { online: 10, offline: 0, warning: 2 },
    flightsheet: 'S19 Pro Underclocked',
  },
  {
    id: '5',
    name: 'Test Bench',
    color: '#f59e0b',
    minerCount: 2,
    hashrate: 0,
    status: { online: 0, offline: 2, warning: 0 },
    flightsheet: 'Test Config',
  },
]

const statusConfig = {
  active: { badge: 'badge-success', label: 'Active', icon: Play },
  paused: { badge: 'badge-warning', label: 'Paused', icon: Pause },
  draft: { badge: 'badge bg-white/10 text-white/50 border-white/10', label: 'Draft', icon: Edit2 },
}

export default function FlightsheetsPage() {
  const [activeTab, setActiveTab] = useState<'flightsheets' | 'groups'>('flightsheets')
  const [search, setSearch] = useState('')
  const [selectedFlightsheet, setSelectedFlightsheet] = useState<string | null>(null)

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Flightsheets & Groups</h1>
          <p className="text-white/60">Configure and manage miner profiles</p>
        </div>
        <button className="btn btn-primary flex items-center gap-2">
          <Plus className="w-4 h-4" />
          {activeTab === 'flightsheets' ? 'New Flightsheet' : 'New Group'}
        </button>
      </div>

      {/* Tabs */}
      <div className="flex items-center gap-4 border-b border-white/10">
        <button
          onClick={() => setActiveTab('flightsheets')}
          className={clsx(
            'pb-3 text-sm font-medium transition-colors border-b-2 -mb-px flex items-center gap-2',
            activeTab === 'flightsheets'
              ? 'text-white border-primary-500'
              : 'text-white/50 border-transparent hover:text-white'
          )}
        >
          <Layers className="w-4 h-4" />
          Flightsheets
        </button>
        <button
          onClick={() => setActiveTab('groups')}
          className={clsx(
            'pb-3 text-sm font-medium transition-colors border-b-2 -mb-px flex items-center gap-2',
            activeTab === 'groups'
              ? 'text-white border-primary-500'
              : 'text-white/50 border-transparent hover:text-white'
          )}
        >
          <FolderOpen className="w-4 h-4" />
          Groups
        </button>
      </div>

      {/* Search */}
      <div className="relative max-w-md">
        <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-white/40" />
        <input
          type="text"
          placeholder={`Search ${activeTab}...`}
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="input pl-10"
        />
      </div>

      {/* Flightsheets Tab */}
      {activeTab === 'flightsheets' && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          {mockFlightsheets.map((fs) => {
            const config = statusConfig[fs.status]
            const StatusIcon = config.icon

            return (
              <div
                key={fs.id}
                className={clsx(
                  'card glass-frost glass-hover-glow p-0 overflow-hidden cursor-pointer transition-all duration-200',
                  selectedFlightsheet === fs.id
                    ? 'ring-2 ring-primary-500 bg-primary-500/5'
                    : 'hover:bg-white/5'
                )}
                onClick={() => setSelectedFlightsheet(fs.id)}
              >
                {/* Header */}
                <div className="p-4 border-b border-white/10">
                  <div className="flex items-start justify-between mb-2">
                    <div className="flex items-center gap-3">
                      <div className="p-2 rounded-lg bg-primary-500/10">
                        <Layers className="w-5 h-5 text-primary-400" />
                      </div>
                      <div>
                        <div className="flex items-center gap-2">
                          <h3 className="font-semibold text-white">{fs.name}</h3>
                          <span className={clsx('badge', config.badge)}>
                            <StatusIcon className="w-3 h-3" />
                            {config.label}
                          </span>
                        </div>
                        <p className="text-xs text-white/50 mt-1">{fs.description}</p>
                      </div>
                    </div>
                    <button
                      onClick={(e) => {
                        e.stopPropagation()
                      }}
                      className="p-1.5 text-white/40 hover:text-white rounded hover:bg-white/10"
                    >
                      <MoreVertical className="w-4 h-4" />
                    </button>
                  </div>
                </div>

                {/* Config Details */}
                <div className="grid grid-cols-3 divide-x divide-white/10 glass-layered">
                  <div className="p-3">
                    <div className="flex items-center gap-2 text-xs text-white/50 mb-1">
                      <Cpu className="w-3 h-3" />
                      Model
                    </div>
                    <p className="text-sm text-white">{fs.minerModel}</p>
                    <p className="text-xs text-white/50">{fs.firmware}</p>
                  </div>
                  <div className="p-3">
                    <div className="flex items-center gap-2 text-xs text-white/50 mb-1">
                      <Server className="w-3 h-3" />
                      Pool
                    </div>
                    <p className="text-sm text-white truncate">{fs.pool.name}</p>
                    <p className="text-xs text-white/50 truncate">{fs.pool.user}</p>
                  </div>
                  <div className="p-3">
                    <div className="flex items-center gap-2 text-xs text-white/50 mb-1">
                      <Zap className="w-3 h-3" />
                      Overclock
                    </div>
                    <p className="text-sm text-white">{fs.overclock.frequency} MHz</p>
                    <p className="text-xs text-white/50">{fs.overclock.voltage} mV</p>
                  </div>
                </div>

                {/* Footer */}
                <div className="flex items-center justify-between p-3 border-t border-white/10">
                  <div className="flex items-center gap-2 text-sm text-white/60">
                    <Users className="w-4 h-4" />
                    <span>{fs.minerCount} miners</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      onClick={(e) => {
                        e.stopPropagation()
                      }}
                      className="px-3 py-1.5 text-xs text-white/60 hover:text-white rounded hover:bg-white/10 transition-colors"
                    >
                      <Copy className="w-3 h-3 inline mr-1" />
                      Duplicate
                    </button>
                    <button
                      onClick={(e) => {
                        e.stopPropagation()
                      }}
                      className="px-3 py-1.5 text-xs bg-primary-500/10 text-primary-400 rounded hover:bg-primary-500/20 transition-colors"
                    >
                      Apply
                      <ChevronRight className="w-3 h-3 inline ml-1" />
                    </button>
                  </div>
                </div>
              </div>
            )
          })}
        </div>
      )}

      {/* Groups Tab */}
      {activeTab === 'groups' && (
        <div className="space-y-4">
          {mockGroups.map((group) => {
            const total = group.status.online + group.status.offline + group.status.warning
            const onlinePercent = (group.status.online / total) * 100

            return (
              <div key={group.id} className="card glass-frost glass-hover-glow p-0 overflow-hidden">
                <div className="flex items-center">
                  {/* Color Strip */}
                  <div className="w-2 self-stretch" style={{ backgroundColor: group.color }} />

                  {/* Content */}
                  <div className="flex-1 p-4">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-4">
                        <div
                          className="w-10 h-10 rounded-lg flex items-center justify-center"
                          style={{ backgroundColor: `${group.color}20` }}
                        >
                          <FolderOpen className="w-5 h-5" style={{ color: group.color }} />
                        </div>
                        <div>
                          <div className="flex items-center gap-2">
                            <h3 className="font-semibold text-white">{group.name}</h3>
                            {group.flightsheet && (
                              <span className="badge bg-white/10 text-white/60 border border-white/10">
                                <Tag className="w-3 h-3" />
                                {group.flightsheet}
                              </span>
                            )}
                          </div>
                          <p className="text-sm text-white/50 mt-1">
                            {group.minerCount} miners • {(group.hashrate / 1000).toFixed(2)} PH/s
                          </p>
                        </div>
                      </div>

                      {/* Status */}
                      <div className="flex items-center gap-6">
                        <div className="flex items-center gap-4 text-sm">
                          <span className="flex items-center gap-1">
                            <div className="w-2 h-2 rounded-full bg-green-500" />
                            <span className="text-white">{group.status.online}</span>
                          </span>
                          <span className="flex items-center gap-1">
                            <div className="w-2 h-2 rounded-full bg-yellow-500" />
                            <span className="text-white">{group.status.warning}</span>
                          </span>
                          <span className="flex items-center gap-1">
                            <div className="w-2 h-2 rounded-full bg-red-500" />
                            <span className="text-white">{group.status.offline}</span>
                          </span>
                        </div>

                        {/* Progress Bar */}
                        <div className="w-32 h-2 rounded-full bg-white/10 overflow-hidden">
                          <div
                            className="h-full bg-green-500 transition-all"
                            style={{ width: `${onlinePercent}%` }}
                          />
                        </div>

                        {/* Actions */}
                        <div className="flex items-center gap-1">
                          <button className="p-2 text-white/40 hover:text-white rounded hover:bg-white/10">
                            <Settings className="w-4 h-4" />
                          </button>
                          <button className="p-2 text-white/40 hover:text-white rounded hover:bg-white/10">
                            <Edit2 className="w-4 h-4" />
                          </button>
                          <button className="p-2 text-white/40 hover:text-red-400 rounded hover:bg-red-500/10">
                            <Trash2 className="w-4 h-4" />
                          </button>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            )
          })}

          {/* Empty State for Groups */}
          {mockGroups.length === 0 && (
            <div className="card p-12 text-center">
              <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-white/5 flex items-center justify-center">
                <FolderOpen className="w-8 h-8 text-white/30" />
              </div>
              <h3 className="text-lg font-medium text-white mb-2">No groups yet</h3>
              <p className="text-white/50 mb-4">Create groups to organize your miners</p>
              <button className="btn btn-primary">Create First Group</button>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
