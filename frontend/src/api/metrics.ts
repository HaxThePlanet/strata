import apiClient from './client'

export interface FleetSummary {
  total_miners: number
  online_miners: number
  offline_miners: number
  warning_miners: number
  total_hashrate_ph: number
  avg_hashrate_th: number
  total_power_mw: number
  avg_temperature: number
  max_temperature: number
  avg_efficiency: number | null
  total_accepted: number
  total_rejected: number
  rejection_rate: number
}

export interface SiteMetricsSummary {
  site_id: string
  site_name: string
  miner_count: number
  online_count: number
  total_hashrate_th: number
  avg_temperature: number
  total_power_kw: number
  efficiency: number | null
}

export interface DashboardData {
  fleet_summary: FleetSummary
  site_summaries: SiteMetricsSummary[]
  recent_alerts: Alert[]
  hashrate_history: MetricsDataPoint[]
}

export interface Alert {
  id: string
  title: string
  message: string
  severity: 'info' | 'warning' | 'critical'
  status: 'active' | 'acknowledged' | 'resolved'
  triggered_at: string
  miner_id: string | null
}

export interface MetricsDataPoint {
  time: string
  hashrate_th: number | null
  temperature_avg: number | null
  temperature_max: number | null
  power_watts: number | null
}

export interface MinerMetricsResponse {
  miner_id: string
  data: MetricsDataPoint[]
}

export const metricsApi = {
  getDashboard: async (): Promise<DashboardData> => {
    const response = await apiClient.get<DashboardData>('/metrics/dashboard')
    return response.data
  },

  getFleetSummary: async (): Promise<FleetSummary> => {
    const response = await apiClient.get<FleetSummary>('/metrics/fleet/summary')
    return response.data
  },

  queryMinerMetrics: async (
    minerId: string,
    startTime: string,
    endTime?: string,
    interval: string = '5 minutes'
  ): Promise<{ data: MetricsDataPoint[] }> => {
    const response = await apiClient.post('/metrics/query', {
      miner_id: minerId,
      start_time: startTime,
      end_time: endTime,
      interval,
    })
    return response.data
  },

  getMinerMetrics: async (
    minerId: string,
    options?: { hours?: number; interval?: string }
  ): Promise<MinerMetricsResponse> => {
    const response = await apiClient.get<MinerMetricsResponse>(
      `/metrics/miner/${minerId}`,
      {
        params: {
          hours: options?.hours || 24,
          interval: options?.interval || '5 minutes',
        },
      }
    )
    return response.data
  },
}
