import { useState } from 'react'
import { useMutation, useQuery } from '@tanstack/react-query'
import { X, Server, Cpu, Zap, Loader2 } from 'lucide-react'
import { minersApi, sitesApi, Site } from '../api/client'

interface AddMinerDialogProps {
  onClose: () => void
  onSuccess: () => void
}

type MinerMode = 'real' | 'simulated'

const MINER_MODELS = {
  bitmain: [
    { value: 'S9', label: 'Antminer S9', hashrate: '14 TH/s', power: '1350W' },
    { value: 'S19', label: 'Antminer S19', hashrate: '95 TH/s', power: '3250W' },
    { value: 'S19 Pro', label: 'Antminer S19 Pro', hashrate: '110 TH/s', power: '3250W' },
    { value: 'S19 XP', label: 'Antminer S19 XP', hashrate: '140 TH/s', power: '3010W' },
    { value: 'S21', label: 'Antminer S21', hashrate: '200 TH/s', power: '3500W' },
  ],
  microbt: [
    { value: 'M30S++', label: 'Whatsminer M30S++', hashrate: '112 TH/s', power: '3472W' },
    { value: 'M50S', label: 'Whatsminer M50S', hashrate: '126 TH/s', power: '3276W' },
    { value: 'M60S', label: 'Whatsminer M60S', hashrate: '186 TH/s', power: '3422W' },
  ],
}

type Manufacturer = keyof typeof MINER_MODELS

export default function AddMinerDialog({ onClose, onSuccess }: AddMinerDialogProps) {
  const [mode, setMode] = useState<MinerMode>('simulated')
  const [manufacturer, setManufacturer] = useState<Manufacturer>('bitmain')
  const [model, setModel] = useState(MINER_MODELS.bitmain[0].value)
  const [siteId, setSiteId] = useState('')
  const [ipAddress, setIpAddress] = useState('')
  const [hostname, setHostname] = useState('')
  const [error, setError] = useState<string | null>(null)

  const { data: sites } = useQuery({
    queryKey: ['sites'],
    queryFn: () => sitesApi.list().then((res) => res.data),
  })

  const createMutation = useMutation({
    mutationFn: (data: {
      site_id: string
      manufacturer: Manufacturer
      model: string
      ip_address?: string
      hostname?: string
    }) => minersApi.createSimulated(data),
    onSuccess: () => {
      onSuccess()
    },
    onError: (err: Error & { response?: { data?: { detail?: string } } }) => {
      setError(err.response?.data?.detail || 'Failed to create miner')
    },
  })

  const handleManufacturerChange = (newManufacturer: Manufacturer) => {
    setManufacturer(newManufacturer)
    setModel(MINER_MODELS[newManufacturer][0].value)
  }

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)

    if (!siteId) {
      setError('Please select a site')
      return
    }

    createMutation.mutate({
      site_id: siteId,
      manufacturer,
      model,
      ip_address: ipAddress || undefined,
      hostname: hostname || undefined,
    })
  }

  const selectedModel = MINER_MODELS[manufacturer].find((m) => m.value === model)

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center">
      {/* Backdrop */}
      <div
        className="absolute inset-0 bg-black/60 backdrop-blur-sm"
        onClick={onClose}
      />

      {/* Dialog */}
      <div className="relative w-full max-w-lg mx-4 bg-gradient-to-b from-white/[0.08] to-white/[0.04] border border-white/10 rounded-2xl shadow-2xl">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-white/10">
          <h2 className="text-lg font-semibold text-white">Add Miner</h2>
          <button
            onClick={onClose}
            className="p-1 text-white/40 hover:text-white rounded-lg hover:bg-white/10 transition-colors"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Content */}
        <form onSubmit={handleSubmit} className="p-6 space-y-6">
          {/* Mode Toggle */}
          <div>
            <label className="block text-sm text-white/60 mb-2">Miner Type</label>
            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => setMode('simulated')}
                className={`flex-1 px-4 py-2 rounded-lg text-sm font-medium transition-all ${
                  mode === 'simulated'
                    ? 'bg-primary-500/20 text-primary-400 border border-primary-500/30'
                    : 'bg-white/5 text-white/60 border border-white/10 hover:bg-white/10'
                }`}
              >
                <Cpu className="h-4 w-4 inline-block mr-2" />
                Simulated
              </button>
              <button
                type="button"
                onClick={() => setMode('real')}
                disabled
                className="flex-1 px-4 py-2 rounded-lg text-sm font-medium bg-white/5 text-white/40 border border-white/10 cursor-not-allowed"
                title="Coming soon"
              >
                <Server className="h-4 w-4 inline-block mr-2" />
                Real Miner
              </button>
            </div>
          </div>

          {mode === 'simulated' && (
            <>
              {/* Manufacturer */}
              <div>
                <label className="block text-sm text-white/60 mb-2">Manufacturer</label>
                <div className="flex gap-2">
                  <button
                    type="button"
                    onClick={() => handleManufacturerChange('bitmain')}
                    className={`flex-1 px-4 py-2 rounded-lg text-sm font-medium transition-all ${
                      manufacturer === 'bitmain'
                        ? 'bg-orange-500/20 text-orange-400 border border-orange-500/30'
                        : 'bg-white/5 text-white/60 border border-white/10 hover:bg-white/10'
                    }`}
                  >
                    Bitmain
                  </button>
                  <button
                    type="button"
                    onClick={() => handleManufacturerChange('microbt')}
                    className={`flex-1 px-4 py-2 rounded-lg text-sm font-medium transition-all ${
                      manufacturer === 'microbt'
                        ? 'bg-blue-500/20 text-blue-400 border border-blue-500/30'
                        : 'bg-white/5 text-white/60 border border-white/10 hover:bg-white/10'
                    }`}
                  >
                    MicroBT
                  </button>
                </div>
              </div>

              {/* Model */}
              <div>
                <label className="block text-sm text-white/60 mb-2">Model</label>
                <select
                  value={model}
                  onChange={(e) => setModel(e.target.value)}
                  className="input w-full"
                >
                  {MINER_MODELS[manufacturer].map((m) => (
                    <option key={m.value} value={m.value}>
                      {m.label}
                    </option>
                  ))}
                </select>
                {selectedModel && (
                  <div className="mt-2 flex gap-4 text-sm text-white/50">
                    <span className="flex items-center gap-1">
                      <Cpu className="h-3.5 w-3.5" />
                      {selectedModel.hashrate}
                    </span>
                    <span className="flex items-center gap-1">
                      <Zap className="h-3.5 w-3.5" />
                      {selectedModel.power}
                    </span>
                  </div>
                )}
              </div>

              {/* Site */}
              <div>
                <label className="block text-sm text-white/60 mb-2">Site *</label>
                <select
                  value={siteId}
                  onChange={(e) => setSiteId(e.target.value)}
                  className="input w-full"
                  required
                >
                  <option value="">Select a site...</option>
                  {sites?.map((site: Site) => (
                    <option key={site.id} value={site.id}>
                      {site.name}
                    </option>
                  ))}
                </select>
              </div>

              {/* Optional Fields */}
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm text-white/60 mb-2">
                    IP Address <span className="text-white/40">(optional)</span>
                  </label>
                  <input
                    type="text"
                    value={ipAddress}
                    onChange={(e) => setIpAddress(e.target.value)}
                    className="input w-full"
                    placeholder="Auto-generated"
                  />
                </div>
                <div>
                  <label className="block text-sm text-white/60 mb-2">
                    Hostname <span className="text-white/40">(optional)</span>
                  </label>
                  <input
                    type="text"
                    value={hostname}
                    onChange={(e) => setHostname(e.target.value)}
                    className="input w-full"
                    placeholder="Auto-generated"
                  />
                </div>
              </div>
            </>
          )}

          {/* Error */}
          {error && (
            <div className="p-3 bg-red-500/10 border border-red-500/20 rounded-lg text-red-400 text-sm">
              {error}
            </div>
          )}

          {/* Actions */}
          <div className="flex gap-3 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="flex-1 btn btn-secondary"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={createMutation.isPending}
              className="flex-1 btn btn-primary flex items-center justify-center gap-2"
            >
              {createMutation.isPending ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Creating...
                </>
              ) : (
                'Create Miner'
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
