import apiClient from './client'

export interface Site {
  id: string
  name: string
  description: string | null
  org_id: string
  address: string | null
  city: string | null
  country: string | null
  timezone: string
  electricity_cost_kwh: number | null
  power_capacity_kw: number | null
  subnet: string | null
  created_at: string
}

export interface SiteSummary {
  id: string
  name: string
  total_miners: number
  online_miners: number
  offline_miners: number
  warning_miners: number
  total_hashrate_th: number
  avg_temperature: number
  max_temperature: number
  total_power_kw: number
}

export const sitesApi = {
  list: async (): Promise<Site[]> => {
    const response = await apiClient.get<Site[]>('/sites')
    return response.data
  },

  get: async (id: string): Promise<Site> => {
    const response = await apiClient.get<Site>(`/sites/${id}`)
    return response.data
  },

  create: async (site: Partial<Site>): Promise<Site> => {
    const response = await apiClient.post<Site>('/sites', site)
    return response.data
  },

  update: async (id: string, site: Partial<Site>): Promise<Site> => {
    const response = await apiClient.patch<Site>(`/sites/${id}`, site)
    return response.data
  },

  delete: async (id: string): Promise<void> => {
    await apiClient.delete(`/sites/${id}`)
  },

  getSummary: async (id: string): Promise<SiteSummary> => {
    const response = await apiClient.get<SiteSummary>(`/sites/${id}/summary`)
    return response.data
  },
}
