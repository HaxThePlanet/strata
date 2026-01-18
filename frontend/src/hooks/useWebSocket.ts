import { useEffect, useRef, useCallback } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { useAuthStore } from '../store/auth'
import { useWebSocketStore } from '../store/websocket'
import type { WSMessage, WSMetricsUpdate, WSMinerStatusChange, WSAlertCreated, WSAlertResolved } from '../types/websocket'

const WS_BASE_URL = (import.meta as unknown as { env: Record<string, string> }).env.VITE_WS_URL || `ws://${window.location.host}`
const RECONNECT_DELAYS = [1000, 2000, 5000, 10000, 30000] // Exponential backoff
const PING_INTERVAL = 30000 // 30 seconds
const PONG_TIMEOUT = 10000 // 10 seconds to receive pong

export function useWebSocket() {
  const queryClient = useQueryClient()
  const { accessToken, isAuthenticated } = useAuthStore()
  const {
    status,
    reconnectAttempts,
    setStatus,
    setReconnectAttempts,
    setError,
    setLastMessageAt,
    reset,
  } = useWebSocketStore()

  const wsRef = useRef<WebSocket | null>(null)
  const pingIntervalRef = useRef<ReturnType<typeof setInterval> | null>(null)
  const pongTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const reconnectTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null)

  const clearTimers = useCallback(() => {
    if (pingIntervalRef.current) {
      clearInterval(pingIntervalRef.current)
      pingIntervalRef.current = null
    }
    if (pongTimeoutRef.current) {
      clearTimeout(pongTimeoutRef.current)
      pongTimeoutRef.current = null
    }
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current)
      reconnectTimeoutRef.current = null
    }
  }, [])

  const handleMessage = useCallback((event: MessageEvent) => {
    try {
      const message: WSMessage = JSON.parse(event.data)
      setLastMessageAt(Date.now())

      switch (message.type) {
        case 'pong':
          // Clear pong timeout - connection is alive
          if (pongTimeoutRef.current) {
            clearTimeout(pongTimeoutRef.current)
            pongTimeoutRef.current = null
          }
          break

        case 'metrics_update':
          handleMetricsUpdate(message)
          break

        case 'miner_status_change':
          handleMinerStatusChange(message)
          break

        case 'alert_created':
          handleAlertCreated(message)
          break

        case 'alert_resolved':
          handleAlertResolved(message)
          break

        case 'site_update':
          // Invalidate dashboard data to refresh site summaries
          queryClient.invalidateQueries({ queryKey: ['dashboard'] })
          break
      }
    } catch (err) {
      console.error('Failed to parse WebSocket message:', err)
    }
  }, [queryClient, setLastMessageAt])

  const handleMetricsUpdate = useCallback((message: WSMetricsUpdate) => {
    const { miner_id, hashrate_th, temperature, power_w } = message.data

    // Update miners list cache
    queryClient.setQueryData(['miners', {}], (old: any[] | undefined) => {
      if (!old) return old
      return old.map((miner) =>
        miner.id === miner_id
          ? { ...miner, hashrate_th, temperature, power_w }
          : miner
      )
    })

    // Update miner detail cache if viewing that miner
    queryClient.setQueryData(['miner', miner_id], (old: any) => {
      if (!old) return old
      return { ...old, hashrate_th, temperature, power_w }
    })
  }, [queryClient])

  const handleMinerStatusChange = useCallback((message: WSMinerStatusChange) => {
    const { miner_id, new_status } = message.data

    // Update miners list cache
    queryClient.setQueryData(['miners', {}], (old: any[] | undefined) => {
      if (!old) return old
      return old.map((miner) =>
        miner.id === miner_id
          ? { ...miner, status: new_status, _statusChanged: Date.now() }
          : miner
      )
    })

    // Invalidate dashboard to update counts
    queryClient.invalidateQueries({ queryKey: ['dashboard'] })
  }, [queryClient])

  const handleAlertCreated = useCallback((_message: WSAlertCreated) => {
    // Invalidate alerts to refresh the list
    queryClient.invalidateQueries({ queryKey: ['alerts'] })
    queryClient.invalidateQueries({ queryKey: ['alertCounts'] })
    queryClient.invalidateQueries({ queryKey: ['dashboard'] })
  }, [queryClient])

  const handleAlertResolved = useCallback((_message: WSAlertResolved) => {
    queryClient.invalidateQueries({ queryKey: ['alerts'] })
    queryClient.invalidateQueries({ queryKey: ['alertCounts'] })
    queryClient.invalidateQueries({ queryKey: ['dashboard'] })
  }, [queryClient])

  const startPingInterval = useCallback(() => {
    pingIntervalRef.current = setInterval(() => {
      if (wsRef.current?.readyState === WebSocket.OPEN) {
        wsRef.current.send(JSON.stringify({ type: 'ping', timestamp: new Date().toISOString() }))

        // Set timeout for pong response
        pongTimeoutRef.current = setTimeout(() => {
          console.warn('WebSocket pong timeout - reconnecting')
          wsRef.current?.close()
        }, PONG_TIMEOUT)
      }
    }, PING_INTERVAL)
  }, [])

  const connect = useCallback(() => {
    if (!accessToken || !isAuthenticated) {
      return
    }

    // Clean up existing connection
    if (wsRef.current) {
      wsRef.current.close()
      wsRef.current = null
    }
    clearTimers()

    setStatus('connecting')

    const wsUrl = `${WS_BASE_URL}/api/v1/updates?token=${encodeURIComponent(accessToken)}`
    const ws = new WebSocket(wsUrl)
    wsRef.current = ws

    ws.onopen = () => {
      setStatus('connected')
      setReconnectAttempts(0)
      setError(null)
      startPingInterval()
    }

    ws.onmessage = handleMessage

    ws.onerror = (event) => {
      console.error('WebSocket error:', event)
      setError('Connection error')
    }

    ws.onclose = (_event) => {
      clearTimers()

      if (!isAuthenticated) {
        setStatus('disconnected')
        return
      }

      // Schedule reconnection with exponential backoff
      const attempt = reconnectAttempts
      const delay = RECONNECT_DELAYS[Math.min(attempt, RECONNECT_DELAYS.length - 1)]

      setStatus('reconnecting')
      setReconnectAttempts(attempt + 1)

      reconnectTimeoutRef.current = setTimeout(() => {
        connect()
      }, delay)
    }
  }, [accessToken, isAuthenticated, reconnectAttempts, clearTimers, setStatus, setReconnectAttempts, setError, startPingInterval, handleMessage])

  const disconnect = useCallback(() => {
    clearTimers()
    if (wsRef.current) {
      wsRef.current.close()
      wsRef.current = null
    }
    reset()
  }, [clearTimers, reset])

  // Connect when authenticated, disconnect when logged out
  useEffect(() => {
    if (isAuthenticated && accessToken) {
      connect()
    } else {
      disconnect()
    }

    return () => {
      disconnect()
    }
  }, [isAuthenticated, accessToken]) // Intentionally not including connect/disconnect to avoid loops

  return {
    status,
    reconnectAttempts,
    disconnect,
    reconnect: connect,
  }
}
