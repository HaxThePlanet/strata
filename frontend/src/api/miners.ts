import apiClient from './client'

export interface Miner {
  id: string
  ip_address: string
  mac_address: string | null
  hostname: string | null
  name: string | null
  org_id: string
  site_id: string
  agent_id: string | null
  manufacturer: string
  model: string | null
  serial_number: string | null
  firmware_version: string | null
  status: 'online' | 'offline' | 'warning' | 'error' | 'maintenance' | 'unknown'
  hashrate_th: number | null
  hashrate_avg_th: number | null
  temperature_avg: number | null
  temperature_max: number | null
  fan_speed_avg: number | null
  power_watts: number | null
  efficiency: number | null
  uptime_seconds: number | null
  current_pool_url: string | null
  current_pool_user: string | null
  last_seen: string | null
  created_at: string
}

export interface MinerListResponse {
  items: Miner[]
  total: number
  page: number
  page_size: number
  pages: number
}

export interface MinerListParams {
  page?: number
  page_size?: number
  site_id?: string
  status?: string
  manufacturer?: string
  search?: string
}

export const minersApi = {
  list: async (params: MinerListParams = {}): Promise<MinerListResponse> => {
    const response = await apiClient.get<MinerListResponse>('/miners', { params })
    return response.data
  },

  get: async (id: string): Promise<Miner> => {
    const response = await apiClient.get<Miner>(`/miners/${id}`)
    return response.data
  },

  reboot: async (id: string): Promise<{ command_id: string; status: string }> => {
    const response = await apiClient.post(`/miners/${id}/reboot`)
    return response.data
  },

  bulkAction: async (
    minerIds: string[],
    action: string,
    params?: Record<string, unknown>
  ): Promise<{ batch_id: string; total: number; queued: number }> => {
    const response = await apiClient.post('/miners/bulk/action', {
      miner_ids: minerIds,
      action,
      params,
    })
    return response.data
  },
}
