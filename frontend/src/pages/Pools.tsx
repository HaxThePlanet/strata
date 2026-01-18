import { useState } from 'react'
import clsx from 'clsx'
import {
  Server,
  Plus,
  Search,
  Edit2,
  Trash2,
  Copy,
  CheckCircle,
  XCircle,
  Clock,
  Activity,
  Users,
  TrendingUp,
  AlertTriangle,
  MoreVertical,
  Shield,
} from 'lucide-react'

interface PoolConfig {
  id: string
  name: string
  url: string
  port: number
  user: string
  password: string
  algorithm: string
  coin: string
  status: 'active' | 'standby' | 'dead' | 'testing'
  minerCount: number
  hashrate: number // TH/s
  acceptedShares: number
  rejectedShares: number
  staleShares: number
  lastShare: string
  avgDifficulty: number
  fee: number
  region: string
  ssl: boolean
}

interface PoolTemplate {
  id: string
  name: string
  description: string
  pools: { url: string; user: string; password: string }[]
  minerCount: number
  lastModified: string
}

// Mock data
const mockPools: PoolConfig[] = [
  {
    id: '1',
    name: 'Primary Pool',
    url: 'stratum+tcp://btc.pool.example.com',
    port: 3333,
    user: 'wallet.worker1',
    password: 'x',
    algorithm: 'SHA256',
    coin: 'BTC',
    status: 'active',
    minerCount: 45,
    hashrate: 4500,
    acceptedShares: 1245678,
    rejectedShares: 1234,
    staleShares: 567,
    lastShare: '2024-01-15T10:30:00Z',
    avgDifficulty: 65536,
    fee: 1.0,
    region: 'US East',
    ssl: true,
  },
  {
    id: '2',
    name: 'Backup Pool 1',
    url: 'stratum+tcp://btc.backup-pool.com',
    port: 3333,
    user: 'wallet.worker1',
    password: 'x',
    algorithm: 'SHA256',
    coin: 'BTC',
    status: 'standby',
    minerCount: 45,
    hashrate: 0,
    acceptedShares: 45678,
    rejectedShares: 123,
    staleShares: 45,
    lastShare: '2024-01-14T23:45:00Z',
    avgDifficulty: 32768,
    fee: 1.5,
    region: 'EU West',
    ssl: false,
  },
  {
    id: '3',
    name: 'Nicehash',
    url: 'stratum+tcp://sha256.auto.nicehash.com',
    port: 9200,
    user: 'nicehash_btc_address.worker1',
    password: 'x',
    algorithm: 'SHA256',
    coin: 'BTC',
    status: 'standby',
    minerCount: 12,
    hashrate: 0,
    acceptedShares: 12345,
    rejectedShares: 89,
    staleShares: 23,
    lastShare: '2024-01-13T15:20:00Z',
    avgDifficulty: 16384,
    fee: 2.0,
    region: 'Auto',
    ssl: true,
  },
  {
    id: '4',
    name: 'Foundry USA',
    url: 'stratum+tcp://stratum.foundryusapool.com',
    port: 3333,
    user: 'account.worker1',
    password: 'x',
    algorithm: 'SHA256',
    coin: 'BTC',
    status: 'dead',
    minerCount: 0,
    hashrate: 0,
    acceptedShares: 0,
    rejectedShares: 0,
    staleShares: 0,
    lastShare: '',
    avgDifficulty: 0,
    fee: 0,
    region: 'US',
    ssl: true,
  },
]

const mockTemplates: PoolTemplate[] = [
  {
    id: '1',
    name: 'BTC Main Config',
    description: 'Primary Bitcoin mining configuration with failover',
    pools: [
      { url: 'stratum+tcp://btc.pool.example.com:3333', user: 'wallet.worker', password: 'x' },
      { url: 'stratum+tcp://btc.backup-pool.com:3333', user: 'wallet.worker', password: 'x' },
      { url: 'stratum+tcp://btc.failover.com:3333', user: 'wallet.worker', password: 'x' },
    ],
    minerCount: 45,
    lastModified: '2024-01-15T08:00:00Z',
  },
  {
    id: '2',
    name: 'Nicehash Setup',
    description: 'Nicehash auto-switching configuration',
    pools: [
      { url: 'stratum+tcp://sha256.auto.nicehash.com:9200', user: 'address.worker', password: 'x' },
    ],
    minerCount: 12,
    lastModified: '2024-01-10T12:30:00Z',
  },
  {
    id: '3',
    name: 'Test Config',
    description: 'Testing pool configuration',
    pools: [
      { url: 'stratum+tcp://testnet.pool.com:3333', user: 'test.worker', password: 'x' },
    ],
    minerCount: 3,
    lastModified: '2024-01-08T16:45:00Z',
  },
]

const statusConfig = {
  active: { badge: 'badge-success', icon: CheckCircle, label: 'Active', color: 'text-green-400' },
  standby: { badge: 'badge-info', icon: Clock, label: 'Standby', color: 'text-blue-400' },
  dead: { badge: 'badge-danger', icon: XCircle, label: 'Dead', color: 'text-red-400' },
  testing: { badge: 'badge-warning', icon: AlertTriangle, label: 'Testing', color: 'text-yellow-400' },
}

export default function PoolsPage() {
  const [activeTab, setActiveTab] = useState<'pools' | 'templates'>('pools')
  const [search, setSearch] = useState('')
  const [showAddPool, setShowAddPool] = useState(false)
  const [selectedTemplate, setSelectedTemplate] = useState<string | null>(null)

  const filteredPools = mockPools.filter(
    (p) =>
      p.name.toLowerCase().includes(search.toLowerCase()) ||
      p.url.toLowerCase().includes(search.toLowerCase()) ||
      p.coin.toLowerCase().includes(search.toLowerCase())
  )

  const totalHashrate = mockPools.filter((p) => p.status === 'active').reduce((sum, p) => sum + p.hashrate, 0)
  const activePoolCount = mockPools.filter((p) => p.status === 'active').length

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Pools</h1>
          <p className="text-white/60">Manage pool configurations and templates</p>
        </div>
        <button
          onClick={() => setShowAddPool(true)}
          className="btn btn-primary flex items-center gap-2"
        >
          <Plus className="w-4 h-4" />
          Add Pool
        </button>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="card glass-frost glass-hover-glow p-4">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg glass-accent-green">
              <Server className="w-5 h-5 text-green-400" />
            </div>
            <div>
              <p className="text-xs text-white/50 uppercase">Active Pools</p>
              <p className="text-xl font-bold text-white">{activePoolCount}</p>
            </div>
          </div>
        </div>
        <div className="card glass-frost glass-hover-glow p-4">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg glass-accent-blue">
              <Activity className="w-5 h-5 text-blue-400" />
            </div>
            <div>
              <p className="text-xs text-white/50 uppercase">Total Hashrate</p>
              <p className="text-xl font-bold text-white">{(totalHashrate / 1000).toFixed(2)} PH/s</p>
            </div>
          </div>
        </div>
        <div className="card glass-frost glass-hover-glow p-4">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-purple-500/10">
              <Users className="w-5 h-5 text-purple-400" />
            </div>
            <div>
              <p className="text-xs text-white/50 uppercase">Connected Miners</p>
              <p className="text-xl font-bold text-white">{mockPools[0]?.minerCount || 0}</p>
            </div>
          </div>
        </div>
        <div className="card glass-frost glass-hover-glow p-4">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg glass-accent-orange">
              <TrendingUp className="w-5 h-5 text-yellow-400" />
            </div>
            <div>
              <p className="text-xs text-white/50 uppercase">Avg Reject Rate</p>
              <p className="text-xl font-bold text-white">0.12%</p>
            </div>
          </div>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex items-center gap-4 border-b border-white/10">
        <button
          onClick={() => setActiveTab('pools')}
          className={clsx(
            'pb-3 text-sm font-medium transition-colors border-b-2 -mb-px',
            activeTab === 'pools'
              ? 'text-white border-primary-500'
              : 'text-white/50 border-transparent hover:text-white'
          )}
        >
          Pool Configurations
        </button>
        <button
          onClick={() => setActiveTab('templates')}
          className={clsx(
            'pb-3 text-sm font-medium transition-colors border-b-2 -mb-px',
            activeTab === 'templates'
              ? 'text-white border-primary-500'
              : 'text-white/50 border-transparent hover:text-white'
          )}
        >
          Templates
        </button>
      </div>

      {/* Search */}
      <div className="relative max-w-md">
        <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-white/40" />
        <input
          type="text"
          placeholder="Search pools..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="input pl-10"
        />
      </div>

      {/* Pools Tab */}
      {activeTab === 'pools' && (
        <div className="space-y-4">
          {filteredPools.map((pool) => {
            const config = statusConfig[pool.status]
            const StatusIcon = config.icon
            const rejectRate =
              pool.acceptedShares > 0
                ? ((pool.rejectedShares / (pool.acceptedShares + pool.rejectedShares)) * 100).toFixed(2)
                : '0.00'

            return (
              <div
                key={pool.id}
                className={clsx(
                  'card glass-deep glass-hover-glow p-0 overflow-hidden',
                  pool.status === 'active' && 'border-green-500/30',
                  pool.status === 'dead' && 'border-red-500/30 opacity-60'
                )}
              >
                {/* Pool Header */}
                <div className="flex items-center justify-between p-4 border-b border-white/10 bg-white/5">
                  <div className="flex items-center gap-4">
                    <div className={clsx(
                      'w-10 h-10 rounded-lg flex items-center justify-center',
                      pool.status === 'active' ? 'bg-green-500/10' :
                      pool.status === 'dead' ? 'bg-red-500/10' : 'bg-white/10'
                    )}>
                      <Server className={clsx('w-5 h-5', config.color)} />
                    </div>
                    <div>
                      <div className="flex items-center gap-2">
                        <h3 className="font-semibold text-white">{pool.name}</h3>
                        <span className={clsx('badge', config.badge)}>
                          <StatusIcon className="w-3 h-3" />
                          {config.label}
                        </span>
                        {pool.ssl && (
                          <span className="badge bg-green-500/10 text-green-400 border border-green-500/30">
                            <Shield className="w-3 h-3" />
                            SSL
                          </span>
                        )}
                      </div>
                      <p className="text-sm font-mono text-white/50 mt-1">{pool.url}:{pool.port}</p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <button className="p-2 text-white/40 hover:text-white rounded-lg hover:bg-white/10 transition-colors">
                      <Copy className="w-4 h-4" />
                    </button>
                    <button className="p-2 text-white/40 hover:text-white rounded-lg hover:bg-white/10 transition-colors">
                      <Edit2 className="w-4 h-4" />
                    </button>
                    <button className="p-2 text-white/40 hover:text-red-400 rounded-lg hover:bg-red-500/10 transition-colors">
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </div>

                {/* Pool Stats Grid */}
                <div className="grid grid-cols-2 md:grid-cols-6 divide-x divide-white/10">
                  <div className="p-4 text-center">
                    <p className="text-xs text-white/50 mb-1">Hashrate</p>
                    <p className="text-lg font-semibold text-white">
                      {pool.hashrate > 0 ? `${(pool.hashrate / 1000).toFixed(2)} PH/s` : '--'}
                    </p>
                  </div>
                  <div className="p-4 text-center">
                    <p className="text-xs text-white/50 mb-1">Miners</p>
                    <p className="text-lg font-semibold text-white">{pool.minerCount}</p>
                  </div>
                  <div className="p-4 text-center">
                    <p className="text-xs text-white/50 mb-1">Accepted</p>
                    <p className="text-lg font-semibold text-green-400">{pool.acceptedShares.toLocaleString()}</p>
                  </div>
                  <div className="p-4 text-center">
                    <p className="text-xs text-white/50 mb-1">Rejected</p>
                    <p className={clsx('text-lg font-semibold', pool.rejectedShares > 0 ? 'text-red-400' : 'text-white')}>
                      {pool.rejectedShares.toLocaleString()}
                    </p>
                  </div>
                  <div className="p-4 text-center">
                    <p className="text-xs text-white/50 mb-1">Reject Rate</p>
                    <p className={clsx('text-lg font-semibold', parseFloat(rejectRate) > 1 ? 'text-red-400' : 'text-white')}>
                      {rejectRate}%
                    </p>
                  </div>
                  <div className="p-4 text-center">
                    <p className="text-xs text-white/50 mb-1">Fee</p>
                    <p className="text-lg font-semibold text-white">{pool.fee}%</p>
                  </div>
                </div>

                {/* Pool Details Footer */}
                <div className="flex items-center justify-between px-4 py-2 bg-white/[0.02] text-xs text-white/50">
                  <div className="flex items-center gap-4">
                    <span>Algorithm: <span className="text-white">{pool.algorithm}</span></span>
                    <span>Coin: <span className="text-white">{pool.coin}</span></span>
                    <span>Region: <span className="text-white">{pool.region}</span></span>
                  </div>
                  <div className="flex items-center gap-2">
                    <span>Last share: </span>
                    <span className="text-white">
                      {pool.lastShare ? new Date(pool.lastShare).toLocaleString() : 'Never'}
                    </span>
                  </div>
                </div>
              </div>
            )
          })}
        </div>
      )}

      {/* Templates Tab */}
      {activeTab === 'templates' && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {/* Add New Template Card */}
          <button
            className="card p-6 border-dashed border-2 border-white/20 hover:border-primary-500 hover:bg-primary-500/5 transition-all flex flex-col items-center justify-center gap-3 min-h-[200px]"
            onClick={() => console.log('Create template')}
          >
            <div className="w-12 h-12 rounded-full bg-white/10 flex items-center justify-center">
              <Plus className="w-6 h-6 text-white/60" />
            </div>
            <span className="text-white/60 font-medium">Create New Template</span>
          </button>

          {/* Template Cards */}
          {mockTemplates.map((template) => (
            <div
              key={template.id}
              className={clsx(
                'card p-0 cursor-pointer transition-all duration-200',
                selectedTemplate === template.id
                  ? 'ring-2 ring-primary-500 bg-primary-500/5'
                  : 'hover:bg-white/5'
              )}
              onClick={() => setSelectedTemplate(template.id)}
            >
              <div className="p-4 border-b border-white/10">
                <div className="flex items-start justify-between mb-2">
                  <div>
                    <h3 className="font-semibold text-white">{template.name}</h3>
                    <p className="text-xs text-white/50 mt-1">{template.description}</p>
                  </div>
                  <button
                    onClick={(e) => {
                      e.stopPropagation()
                      console.log('More options', template.id)
                    }}
                    className="p-1.5 text-white/40 hover:text-white rounded hover:bg-white/10"
                  >
                    <MoreVertical className="w-4 h-4" />
                  </button>
                </div>
                <div className="flex items-center gap-2 text-xs text-white/50">
                  <Users className="w-3 h-3" />
                  <span>{template.minerCount} miners</span>
                  <span className="mx-2">•</span>
                  <span>Modified {new Date(template.lastModified).toLocaleDateString()}</span>
                </div>
              </div>

              <div className="p-4 space-y-2">
                {template.pools.map((pool, i) => (
                  <div key={i} className="flex items-center gap-2 text-sm">
                    <span className="w-5 h-5 flex items-center justify-center rounded bg-white/10 text-white/60 text-xs font-medium">
                      {i + 1}
                    </span>
                    <span className="font-mono text-white/60 truncate">{pool.url}</span>
                  </div>
                ))}
              </div>

              <div className="flex border-t border-white/10">
                <button
                  onClick={(e) => {
                    e.stopPropagation()
                    console.log('Apply template', template.id)
                  }}
                  className="flex-1 py-2.5 text-sm text-primary-400 hover:bg-primary-500/10 transition-colors"
                >
                  Apply to Miners
                </button>
                <div className="w-px bg-white/10" />
                <button
                  onClick={(e) => {
                    e.stopPropagation()
                    console.log('Edit template', template.id)
                  }}
                  className="flex-1 py-2.5 text-sm text-white/60 hover:text-white hover:bg-white/5 transition-colors"
                >
                  Edit
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Add Pool Modal Placeholder */}
      {showAddPool && (
        <div className="fixed inset-0 bg-black/70 backdrop-blur-md flex items-center justify-center z-50">
          <div className="card glass-deep glass-shimmer max-w-lg w-full mx-4">
            <div className="flex items-center justify-between mb-6">
              <h2 className="text-xl font-bold text-white">Add New Pool</h2>
              <button
                onClick={() => setShowAddPool(false)}
                className="p-2 text-white/40 hover:text-white rounded-lg hover:bg-white/10"
              >
                <XCircle className="w-5 h-5" />
              </button>
            </div>

            <div className="space-y-4">
              <div>
                <label className="label">Pool Name</label>
                <input type="text" className="input" placeholder="e.g., Primary BTC Pool" />
              </div>
              <div>
                <label className="label">Pool URL</label>
                <input type="text" className="input" placeholder="stratum+tcp://pool.example.com:3333" />
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="label">Username / Wallet</label>
                  <input type="text" className="input" placeholder="wallet.worker" />
                </div>
                <div>
                  <label className="label">Password</label>
                  <input type="password" className="input" placeholder="x" />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="label">Algorithm</label>
                  <select className="input">
                    <option>SHA256</option>
                    <option>Scrypt</option>
                    <option>Ethash</option>
                    <option>KHeavyHash</option>
                  </select>
                </div>
                <div>
                  <label className="label">Coin</label>
                  <select className="input">
                    <option>BTC</option>
                    <option>BCH</option>
                    <option>LTC</option>
                    <option>KAS</option>
                  </select>
                </div>
              </div>
              <div className="flex items-center gap-3">
                <input type="checkbox" id="ssl" className="rounded bg-white/10 border-white/20" />
                <label htmlFor="ssl" className="text-sm text-white/70">Use SSL/TLS connection</label>
              </div>
            </div>

            <div className="flex justify-end gap-3 mt-6 pt-4 border-t border-white/10">
              <button onClick={() => setShowAddPool(false)} className="btn btn-secondary">
                Cancel
              </button>
              <button className="btn btn-primary">Add Pool</button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
