import { useState } from 'react'
import clsx from 'clsx'
import {
  Zap,
  Activity,
  Settings,
  Save,
  RotateCcw,
  AlertTriangle,
  CheckCircle,
  Copy,
  Plus,
  Cpu,
  Fan,
  Gauge,
  Clock,
  TrendingUp,
  TrendingDown,
} from 'lucide-react'

interface TuningProfile {
  id: string
  name: string
  description: string
  minerModel: string
  firmware: string
  settings: {
    frequency: number
    voltage: number
    fanSpeed: number | 'auto'
    powerLimit: number
  }
  stats: {
    hashrate: number
    power: number
    efficiency: number
    temperature: number
  }
  minerCount: number
  status: 'active' | 'testing' | 'draft'
}

// Mock data
const mockProfiles: TuningProfile[] = [
  {
    id: '1',
    name: 'S19 Pro - Balanced',
    description: 'Balanced performance and efficiency',
    minerModel: 'Antminer S19 Pro',
    firmware: 'Vnish',
    settings: {
      frequency: 675,
      voltage: 1350,
      fanSpeed: 'auto',
      powerLimit: 3250,
    },
    stats: {
      hashrate: 110,
      power: 3250,
      efficiency: 29.5,
      temperature: 65,
    },
    minerCount: 28,
    status: 'active',
  },
  {
    id: '2',
    name: 'S19 Pro - Eco Mode',
    description: 'Power saving for high electricity costs',
    minerModel: 'Antminer S19 Pro',
    firmware: 'Vnish',
    settings: {
      frequency: 550,
      voltage: 1200,
      fanSpeed: 70,
      powerLimit: 2400,
    },
    stats: {
      hashrate: 85,
      power: 2400,
      efficiency: 28.2,
      temperature: 58,
    },
    minerCount: 12,
    status: 'active',
  },
  {
    id: '3',
    name: 'S19 Pro - Max Hash',
    description: 'Maximum hashrate for low electricity costs',
    minerModel: 'Antminer S19 Pro',
    firmware: 'Vnish',
    settings: {
      frequency: 750,
      voltage: 1450,
      fanSpeed: 100,
      powerLimit: 3600,
    },
    stats: {
      hashrate: 125,
      power: 3600,
      efficiency: 28.8,
      temperature: 72,
    },
    minerCount: 5,
    status: 'testing',
  },
  {
    id: '4',
    name: 'S21 - Optimal',
    description: 'Optimized for S21 efficiency',
    minerModel: 'Antminer S21',
    firmware: 'BraiinsOS+',
    settings: {
      frequency: 500,
      voltage: 1300,
      fanSpeed: 'auto',
      powerLimit: 3500,
    },
    stats: {
      hashrate: 195,
      power: 3500,
      efficiency: 17.9,
      temperature: 58,
    },
    minerCount: 8,
    status: 'active',
  },
]

export default function TuningPage() {
  const [selectedProfile, setSelectedProfile] = useState<string | null>('1')
  const [editMode, setEditMode] = useState(false)
  const [_showCreateModal, setShowCreateModal] = useState(false)

  // Local state for tuning sliders
  const [frequency, setFrequency] = useState(675)
  const [voltage, setVoltage] = useState(1350)
  const [fanSpeed, setFanSpeed] = useState(100)
  const [powerLimit, setPowerLimit] = useState(3250)
  const [autoFan, setAutoFan] = useState(true)

  const activeProfile = mockProfiles.find((p) => p.id === selectedProfile)

  // Estimated stats based on tuning
  const estimatedHashrate = Math.round((frequency / 675) * 110 * 10) / 10
  const estimatedPower = Math.round((frequency / 675) * (voltage / 1350) * 3250)
  const estimatedEfficiency = Math.round((estimatedPower / estimatedHashrate) * 10) / 10

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Overclocking & Tuning</h1>
          <p className="text-white/60">Optimize miner performance and efficiency</p>
        </div>
        <button
          onClick={() => setShowCreateModal(true)}
          className="btn btn-primary flex items-center gap-2"
        >
          <Plus className="w-4 h-4" />
          New Profile
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Profiles List */}
        <div className="space-y-4">
          <h2 className="text-lg font-medium text-white">Tuning Profiles</h2>
          {mockProfiles.map((profile) => (
            <div
              key={profile.id}
              onClick={() => setSelectedProfile(profile.id)}
              className={clsx(
                'card glass-frost glass-hover-glow p-4 cursor-pointer transition-all duration-200',
                selectedProfile === profile.id
                  ? 'ring-2 ring-primary-500 bg-primary-500/10'
                  : 'hover:bg-white/5'
              )}
            >
              <div className="flex items-start justify-between mb-2">
                <div>
                  <div className="flex items-center gap-2">
                    <h3 className="font-medium text-white">{profile.name}</h3>
                    <span
                      className={clsx(
                        'badge',
                        profile.status === 'active' && 'badge-success',
                        profile.status === 'testing' && 'badge-warning',
                        profile.status === 'draft' && 'bg-white/10 text-white/50'
                      )}
                    >
                      {profile.status}
                    </span>
                  </div>
                  <p className="text-xs text-white/50 mt-1">{profile.description}</p>
                </div>
              </div>

              <div className="grid grid-cols-4 gap-2 mt-3 text-center text-xs">
                <div>
                  <p className="text-white/50">Hash</p>
                  <p className="text-white font-medium">{profile.stats.hashrate} TH</p>
                </div>
                <div>
                  <p className="text-white/50">Power</p>
                  <p className="text-white font-medium">{profile.stats.power}W</p>
                </div>
                <div>
                  <p className="text-white/50">Eff</p>
                  <p className="text-white font-medium">{profile.stats.efficiency} J/TH</p>
                </div>
                <div>
                  <p className="text-white/50">Miners</p>
                  <p className="text-white font-medium">{profile.minerCount}</p>
                </div>
              </div>
            </div>
          ))}
        </div>

        {/* Tuning Panel */}
        <div className="lg:col-span-2 space-y-4">
          {activeProfile ? (
            <>
              {/* Profile Header */}
              <div className="card glass-deep glass-shine">
                <div className="flex items-center justify-between mb-4">
                  <div>
                    <h2 className="text-xl font-bold text-white">{activeProfile.name}</h2>
                    <p className="text-sm text-white/50">
                      {activeProfile.minerModel} • {activeProfile.firmware}
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <button className="btn btn-secondary flex items-center gap-2">
                      <Copy className="w-4 h-4" />
                      Duplicate
                    </button>
                    <button
                      onClick={() => setEditMode(!editMode)}
                      className={clsx(
                        'btn flex items-center gap-2',
                        editMode ? 'btn-primary' : 'btn-secondary'
                      )}
                    >
                      <Settings className="w-4 h-4" />
                      {editMode ? 'Editing' : 'Edit'}
                    </button>
                  </div>
                </div>

                {/* Warning Banner */}
                <div className="flex items-center gap-3 p-3 rounded-lg glass-accent-orange text-yellow-400 mb-4">
                  <AlertTriangle className="w-5 h-5 flex-shrink-0" />
                  <p className="text-sm">
                    Modifying overclock settings can affect miner stability and hardware warranty.
                    Changes will be applied to {activeProfile.minerCount} miners.
                  </p>
                </div>

                {/* Tuning Sliders */}
                <div className="space-y-6">
                  {/* Frequency */}
                  <div>
                    <div className="flex items-center justify-between mb-2">
                      <label className="flex items-center gap-2 text-sm font-medium text-white">
                        <Gauge className="w-4 h-4 text-blue-400" />
                        Core Frequency
                      </label>
                      <div className="flex items-center gap-2">
                        <input
                          type="number"
                          value={frequency}
                          onChange={(e) => setFrequency(Number(e.target.value))}
                          disabled={!editMode}
                          className="input w-24 text-center"
                        />
                        <span className="text-sm text-white/50">MHz</span>
                      </div>
                    </div>
                    <input
                      type="range"
                      min={400}
                      max={800}
                      step={25}
                      value={frequency}
                      onChange={(e) => setFrequency(Number(e.target.value))}
                      disabled={!editMode}
                      className="w-full h-2 bg-white/10 rounded-lg appearance-none cursor-pointer accent-blue-500"
                    />
                    <div className="flex justify-between text-xs text-white/40 mt-1">
                      <span>400 MHz</span>
                      <span className="text-white/60">Default: 675</span>
                      <span>800 MHz</span>
                    </div>
                  </div>

                  {/* Voltage */}
                  <div>
                    <div className="flex items-center justify-between mb-2">
                      <label className="flex items-center gap-2 text-sm font-medium text-white">
                        <Zap className="w-4 h-4 text-yellow-400" />
                        Core Voltage
                      </label>
                      <div className="flex items-center gap-2">
                        <input
                          type="number"
                          value={voltage}
                          onChange={(e) => setVoltage(Number(e.target.value))}
                          disabled={!editMode}
                          className="input w-24 text-center"
                        />
                        <span className="text-sm text-white/50">mV</span>
                      </div>
                    </div>
                    <input
                      type="range"
                      min={1100}
                      max={1500}
                      step={10}
                      value={voltage}
                      onChange={(e) => setVoltage(Number(e.target.value))}
                      disabled={!editMode}
                      className="w-full h-2 bg-white/10 rounded-lg appearance-none cursor-pointer accent-yellow-500"
                    />
                    <div className="flex justify-between text-xs text-white/40 mt-1">
                      <span>1100 mV</span>
                      <span className="text-white/60">Default: 1350</span>
                      <span>1500 mV</span>
                    </div>
                  </div>

                  {/* Fan Speed */}
                  <div>
                    <div className="flex items-center justify-between mb-2">
                      <label className="flex items-center gap-2 text-sm font-medium text-white">
                        <Fan className="w-4 h-4 text-cyan-400" />
                        Fan Speed
                      </label>
                      <div className="flex items-center gap-3">
                        <label className="flex items-center gap-2 text-sm text-white/60">
                          <input
                            type="checkbox"
                            checked={autoFan}
                            onChange={(e) => setAutoFan(e.target.checked)}
                            disabled={!editMode}
                            className="rounded bg-white/10 border-white/20"
                          />
                          Auto
                        </label>
                        {!autoFan && (
                          <>
                            <input
                              type="number"
                              value={fanSpeed}
                              onChange={(e) => setFanSpeed(Number(e.target.value))}
                              disabled={!editMode}
                              className="input w-20 text-center"
                            />
                            <span className="text-sm text-white/50">%</span>
                          </>
                        )}
                      </div>
                    </div>
                    {!autoFan && (
                      <>
                        <input
                          type="range"
                          min={0}
                          max={100}
                          value={fanSpeed}
                          onChange={(e) => setFanSpeed(Number(e.target.value))}
                          disabled={!editMode}
                          className="w-full h-2 bg-white/10 rounded-lg appearance-none cursor-pointer accent-cyan-500"
                        />
                        <div className="flex justify-between text-xs text-white/40 mt-1">
                          <span>0%</span>
                          <span>100%</span>
                        </div>
                      </>
                    )}
                  </div>

                  {/* Power Limit */}
                  <div>
                    <div className="flex items-center justify-between mb-2">
                      <label className="flex items-center gap-2 text-sm font-medium text-white">
                        <Activity className="w-4 h-4 text-green-400" />
                        Power Limit
                      </label>
                      <div className="flex items-center gap-2">
                        <input
                          type="number"
                          value={powerLimit}
                          onChange={(e) => setPowerLimit(Number(e.target.value))}
                          disabled={!editMode}
                          className="input w-24 text-center"
                        />
                        <span className="text-sm text-white/50">W</span>
                      </div>
                    </div>
                    <input
                      type="range"
                      min={2000}
                      max={4000}
                      step={50}
                      value={powerLimit}
                      onChange={(e) => setPowerLimit(Number(e.target.value))}
                      disabled={!editMode}
                      className="w-full h-2 bg-white/10 rounded-lg appearance-none cursor-pointer accent-green-500"
                    />
                    <div className="flex justify-between text-xs text-white/40 mt-1">
                      <span>2000W</span>
                      <span className="text-white/60">Default: 3250</span>
                      <span>4000W</span>
                    </div>
                  </div>
                </div>

                {/* Action Buttons */}
                {editMode && (
                  <div className="flex justify-between items-center mt-6 pt-4 border-t border-white/10">
                    <button
                      onClick={() => {
                        setFrequency(675)
                        setVoltage(1350)
                        setFanSpeed(100)
                        setPowerLimit(3250)
                        setAutoFan(true)
                      }}
                      className="btn btn-secondary flex items-center gap-2"
                    >
                      <RotateCcw className="w-4 h-4" />
                      Reset to Defaults
                    </button>
                    <div className="flex gap-2">
                      <button onClick={() => setEditMode(false)} className="btn btn-secondary">
                        Cancel
                      </button>
                      <button className="btn btn-primary flex items-center gap-2">
                        <Save className="w-4 h-4" />
                        Save & Apply
                      </button>
                    </div>
                  </div>
                )}
              </div>

              {/* Estimated Performance */}
              <div className="card glass-frost glass-shine">
                <h3 className="text-lg font-medium text-white mb-4">Estimated Performance</h3>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                  <div className="glass-inset rounded-lg p-4 text-center">
                    <div className="flex items-center justify-center gap-2 mb-2">
                      <Activity className="w-5 h-5 text-green-400" />
                    </div>
                    <p className="text-2xl font-bold text-white">{estimatedHashrate}</p>
                    <p className="text-xs text-white/50">TH/s Hashrate</p>
                    <div className="flex items-center justify-center gap-1 mt-1 text-xs">
                      {estimatedHashrate > activeProfile.stats.hashrate ? (
                        <>
                          <TrendingUp className="w-3 h-3 text-green-400" />
                          <span className="text-green-400">
                            +{(estimatedHashrate - activeProfile.stats.hashrate).toFixed(1)}
                          </span>
                        </>
                      ) : (
                        <>
                          <TrendingDown className="w-3 h-3 text-red-400" />
                          <span className="text-red-400">
                            {(estimatedHashrate - activeProfile.stats.hashrate).toFixed(1)}
                          </span>
                        </>
                      )}
                    </div>
                  </div>

                  <div className="glass-inset rounded-lg p-4 text-center">
                    <div className="flex items-center justify-center gap-2 mb-2">
                      <Zap className="w-5 h-5 text-yellow-400" />
                    </div>
                    <p className="text-2xl font-bold text-white">{estimatedPower}</p>
                    <p className="text-xs text-white/50">Watts Power</p>
                    <div className="flex items-center justify-center gap-1 mt-1 text-xs">
                      {estimatedPower > activeProfile.stats.power ? (
                        <>
                          <TrendingUp className="w-3 h-3 text-red-400" />
                          <span className="text-red-400">
                            +{estimatedPower - activeProfile.stats.power}
                          </span>
                        </>
                      ) : (
                        <>
                          <TrendingDown className="w-3 h-3 text-green-400" />
                          <span className="text-green-400">
                            {estimatedPower - activeProfile.stats.power}
                          </span>
                        </>
                      )}
                    </div>
                  </div>

                  <div className="glass-inset rounded-lg p-4 text-center">
                    <div className="flex items-center justify-center gap-2 mb-2">
                      <Gauge className="w-5 h-5 text-cyan-400" />
                    </div>
                    <p className="text-2xl font-bold text-white">{estimatedEfficiency}</p>
                    <p className="text-xs text-white/50">J/TH Efficiency</p>
                    <div className="flex items-center justify-center gap-1 mt-1 text-xs">
                      {estimatedEfficiency < activeProfile.stats.efficiency ? (
                        <>
                          <TrendingDown className="w-3 h-3 text-green-400" />
                          <span className="text-green-400">
                            {(estimatedEfficiency - activeProfile.stats.efficiency).toFixed(1)}
                          </span>
                        </>
                      ) : (
                        <>
                          <TrendingUp className="w-3 h-3 text-red-400" />
                          <span className="text-red-400">
                            +{(estimatedEfficiency - activeProfile.stats.efficiency).toFixed(1)}
                          </span>
                        </>
                      )}
                    </div>
                  </div>

                  <div className="glass-inset rounded-lg p-4 text-center">
                    <div className="flex items-center justify-center gap-2 mb-2">
                      <Clock className="w-5 h-5 text-purple-400" />
                    </div>
                    <p className="text-2xl font-bold text-white">
                      ${((estimatedPower * 24 * 0.08) / 1000).toFixed(2)}
                    </p>
                    <p className="text-xs text-white/50">$/day Power Cost</p>
                    <p className="text-xs text-white/40 mt-1">@ $0.08/kWh</p>
                  </div>
                </div>
              </div>

              {/* Hashboard Tuning (Advanced) */}
              <div className="card glass-frost glass-shine">
                <div className="flex items-center justify-between mb-4">
                  <h3 className="text-lg font-medium text-white flex items-center gap-2">
                    <Cpu className="w-5 h-5 text-primary-400" />
                    Per-Hashboard Tuning
                  </h3>
                  <span className="badge bg-purple-500/10 text-purple-400 border border-purple-500/30">
                    Advanced
                  </span>
                </div>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  {[1, 2, 3].map((board) => (
                    <div key={board} className="glass-inset rounded-lg p-4 border border-white/10">
                      <div className="flex items-center justify-between mb-3">
                        <span className="font-medium text-white">Board {board}</span>
                        <span className="badge badge-success">
                          <CheckCircle className="w-3 h-3" />
                          OK
                        </span>
                      </div>
                      <div className="space-y-2 text-sm">
                        <div className="flex justify-between">
                          <span className="text-white/50">Frequency</span>
                          <span className="text-white">{frequency} MHz</span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-white/50">Voltage</span>
                          <span className="text-white">{voltage} mV</span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-white/50">Temp</span>
                          <span className="text-white">{62 + board}°C</span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-white/50">Chips</span>
                          <span className="text-green-400">126/126</span>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
                <p className="text-xs text-white/40 mt-4">
                  Individual hashboard tuning allows fine-grained control over each board's performance.
                  Enable per-board tuning to compensate for variations in chip quality.
                </p>
              </div>
            </>
          ) : (
            <div className="card p-12 text-center">
              <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-white/5 flex items-center justify-center">
                <Settings className="w-8 h-8 text-white/30" />
              </div>
              <h3 className="text-lg font-medium text-white mb-2">Select a Profile</h3>
              <p className="text-white/50">Choose a tuning profile from the list to view and edit settings</p>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
