import apiClient from './client'

export interface Alert {
  id: string
  org_id: string
  rule_id: string | null
  miner_id: string | null
  site_id: string | null
  condition: string
  severity: 'info' | 'warning' | 'critical'
  status: 'active' | 'acknowledged' | 'resolved'
  title: string
  message: string | null
  details: Record<string, unknown> | null
  triggered_at: string
  acknowledged_at: string | null
  resolved_at: string | null
  created_at: string
}

export interface AlertRule {
  id: string
  name: string
  description: string | null
  is_enabled: boolean
  condition: string
  severity: 'info' | 'warning' | 'critical'
  threshold_value: number | null
  threshold_percent: number | null
  duration_seconds: number
  cooldown_minutes: number
  notify_email: boolean
  notify_discord: boolean
  notify_telegram: boolean
}

export interface AlertCounts {
  critical: number
  warning: number
  info: number
  total: number
}

export const alertsApi = {
  list: async (params?: {
    status?: string
    severity?: string
    limit?: number
  }): Promise<Alert[]> => {
    const response = await apiClient.get<Alert[]>('/alerts', { params })
    return response.data
  },

  getActiveCounts: async (): Promise<AlertCounts> => {
    const response = await apiClient.get<AlertCounts>('/alerts/active/count')
    return response.data
  },

  acknowledge: async (id: string, note?: string): Promise<Alert> => {
    const response = await apiClient.post<Alert>(`/alerts/${id}/acknowledge`, { note })
    return response.data
  },

  resolve: async (id: string): Promise<Alert> => {
    const response = await apiClient.post<Alert>(`/alerts/${id}/resolve`)
    return response.data
  },

  bulkAcknowledge: async (ids: string[]): Promise<{ acknowledged: number }> => {
    const response = await apiClient.post('/alerts/bulk/acknowledge', ids)
    return response.data
  },

  // Alert Rules
  listRules: async (): Promise<AlertRule[]> => {
    const response = await apiClient.get<AlertRule[]>('/alerts/rules')
    return response.data
  },

  createRule: async (rule: Partial<AlertRule>): Promise<AlertRule> => {
    const response = await apiClient.post<AlertRule>('/alerts/rules', rule)
    return response.data
  },

  updateRule: async (id: string, rule: Partial<AlertRule>): Promise<AlertRule> => {
    const response = await apiClient.patch<AlertRule>(`/alerts/rules/${id}`, rule)
    return response.data
  },

  deleteRule: async (id: string): Promise<void> => {
    await apiClient.delete(`/alerts/rules/${id}`)
  },
}
