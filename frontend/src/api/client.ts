import axios from 'axios'

const apiClient = axios.create({
  baseURL: '/api/v1',
  headers: {
    'Content-Type': 'application/json',
  },
})

// Response interceptor for handling errors
apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    if (error.response?.status === 401) {
      // Only redirect to login if not already on login page and not during login/auth flow
      const isAuthEndpoint = error.config?.url?.startsWith('/auth/')
      const isOnLoginPage = window.location.pathname === '/login'

      if (!isAuthEndpoint && !isOnLoginPage) {
        window.location.href = '/login'
      }
    }
    return Promise.reject(error)
  }
)

// Types
export interface Miner {
  id: string
  site_id: string
  agent_id: string | null
  ip_address: string
  mac_address: string | null
  hostname: string | null
  manufacturer: string
  model: string | null
  serial_number: string | null
  firmware_version: string | null
  status: 'online' | 'offline' | 'warning' | 'error' | 'rebooting' | 'updating'
  is_active: boolean
  location: string | null
  tags: string[] | null
  last_seen: string | null
}

export interface MinerWithMetrics extends Miner {
  hashrate: number | null
  hashrate_unit: string
  temperature: number | null
  fan_speed: number | null
  power: number | null
  efficiency: number | null
  uptime: number | null
}

export interface Site {
  id: string
  organization_id: string
  name: string
  description: string | null
  address: string | null
  city: string | null
  country: string | null
  timezone: string
  power_capacity_kw: number | null
  power_cost_kwh: number | null
}

export interface Agent {
  id: string
  organization_id: string
  site_id: string | null
  name: string
  description: string | null
  api_key: string
  version: string | null
  hostname: string | null
  ip_address: string | null
  status: 'online' | 'offline' | 'degraded'
  is_active: boolean
  miner_count: number
  last_heartbeat: string | null
}

export interface Alert {
  id: string
  rule_id: string
  miner_id: string
  status: 'active' | 'acknowledged' | 'resolved'
  severity: 'info' | 'warning' | 'critical'
  message: string
  metric_value: number
  threshold_value: number
  created_at: string
  acknowledged_at: string | null
  resolved_at: string | null
}

export interface DashboardStats {
  total_miners: number
  online: number
  offline: number
  warning: number
  error: number
  total_hashrate: number
  total_power: number
  sites: Array<{
    id: string
    name: string
    miner_count: number
  }>
}

// API functions
export const dashboardApi = {
  getStats: () => apiClient.get<DashboardStats>('/metrics/dashboard'),
}

export interface CreateSimulatedMinerRequest {
  site_id: string
  manufacturer: 'bitmain' | 'microbt'
  model: string
  ip_address?: string
  hostname?: string
}

export const minersApi = {
  list: (params?: { site_id?: string; status?: string; page?: number }) =>
    apiClient.get<Miner[]>('/miners', { params }),
  get: (id: string) => apiClient.get<MinerWithMetrics>(`/miners/${id}`),
  create: (data: Partial<Miner>) => apiClient.post<Miner>('/miners', data),
  createSimulated: (data: CreateSimulatedMinerRequest) =>
    apiClient.post<Miner>('/miners/simulated', data),
  update: (id: string, data: Partial<Miner>) => apiClient.patch<Miner>(`/miners/${id}`, data),
  delete: (id: string) => apiClient.delete(`/miners/${id}`),
  sendCommand: (id: string, command: string, params?: Record<string, unknown>) =>
    apiClient.post(`/miners/${id}/commands`, { command_type: command, parameters: params }),
  bulkAction: (minerIds: string[], action: string, params?: Record<string, unknown>) =>
    apiClient.post('/miners/bulk-action', { miner_ids: minerIds, action, parameters: params }),
  getStats: () => apiClient.get('/miners/stats'),
}

export const sitesApi = {
  list: () => apiClient.get<Site[]>('/sites'),
  get: (id: string) => apiClient.get<Site>(`/sites/${id}`),
  create: (data: Partial<Site>) => apiClient.post<Site>('/sites', data),
  update: (id: string, data: Partial<Site>) => apiClient.patch<Site>(`/sites/${id}`, data),
  delete: (id: string) => apiClient.delete(`/sites/${id}`),
}

export const agentsApi = {
  list: () => apiClient.get<Agent[]>('/agents'),
  get: (id: string) => apiClient.get<Agent>(`/agents/${id}`),
  create: (data: Partial<Agent>) => apiClient.post<Agent>('/agents', data),
  update: (id: string, data: Partial<Agent>) => apiClient.patch<Agent>(`/agents/${id}`, data),
  delete: (id: string) => apiClient.delete(`/agents/${id}`),
  regenerateKey: (id: string) => apiClient.post<Agent>(`/agents/${id}/regenerate-key`),
}

export const alertsApi = {
  list: (params?: { status?: string; severity?: string }) =>
    apiClient.get<Alert[]>('/alerts', { params }),
  get: (id: string) => apiClient.get<Alert>(`/alerts/${id}`),
  acknowledge: (id: string, note?: string) =>
    apiClient.post(`/alerts/${id}/acknowledge`, { note }),
  resolve: (id: string, note?: string) =>
    apiClient.post(`/alerts/${id}/resolve`, { note }),
  getStats: () => apiClient.get('/alerts/stats'),
}

export default apiClient
