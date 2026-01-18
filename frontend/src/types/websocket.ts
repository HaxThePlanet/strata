// WebSocket message types for real-time updates

export type WSMessageType =
  | 'metrics_update'
  | 'miner_status_change'
  | 'alert_created'
  | 'alert_resolved'
  | 'site_update'
  | 'ping'
  | 'pong'

export interface WSBaseMessage {
  type: WSMessageType
  timestamp: string
}

export interface WSMetricsUpdate extends WSBaseMessage {
  type: 'metrics_update'
  data: {
    miner_id: string
    hashrate_th: number
    temperature: number
    power_w: number
    fan_speed: number
  }
}

export interface WSMinerStatusChange extends WSBaseMessage {
  type: 'miner_status_change'
  data: {
    miner_id: string
    old_status: string
    new_status: string
    ip_address: string
  }
}

export interface WSAlertCreated extends WSBaseMessage {
  type: 'alert_created'
  data: {
    id: string
    title: string
    severity: 'info' | 'warning' | 'critical'
    miner_id?: string
    site_id?: string
  }
}

export interface WSAlertResolved extends WSBaseMessage {
  type: 'alert_resolved'
  data: {
    id: string
  }
}

export interface WSSiteUpdate extends WSBaseMessage {
  type: 'site_update'
  data: {
    site_id: string
    total_hashrate_th: number
    online_count: number
    offline_count: number
  }
}

export interface WSPing extends WSBaseMessage {
  type: 'ping'
}

export interface WSPong extends WSBaseMessage {
  type: 'pong'
}

export type WSMessage =
  | WSMetricsUpdate
  | WSMinerStatusChange
  | WSAlertCreated
  | WSAlertResolved
  | WSSiteUpdate
  | WSPing
  | WSPong
