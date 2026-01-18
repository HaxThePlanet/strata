import { create } from 'zustand'

export type ConnectionStatus = 'disconnected' | 'connecting' | 'connected' | 'reconnecting'

interface WebSocketState {
  status: ConnectionStatus
  reconnectAttempts: number
  lastError: string | null
  lastMessageAt: number | null

  setStatus: (status: ConnectionStatus) => void
  setReconnectAttempts: (attempts: number) => void
  setError: (error: string | null) => void
  setLastMessageAt: (timestamp: number) => void
  reset: () => void
}

export const useWebSocketStore = create<WebSocketState>((set) => ({
  status: 'disconnected',
  reconnectAttempts: 0,
  lastError: null,
  lastMessageAt: null,

  setStatus: (status) => set({ status }),
  setReconnectAttempts: (attempts) => set({ reconnectAttempts: attempts }),
  setError: (error) => set({ lastError: error }),
  setLastMessageAt: (timestamp) => set({ lastMessageAt: timestamp }),
  reset: () => set({
    status: 'disconnected',
    reconnectAttempts: 0,
    lastError: null,
    lastMessageAt: null,
  }),
}))
