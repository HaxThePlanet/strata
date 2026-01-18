import { useWebSocketStore, ConnectionStatus as Status } from '../store/websocket'
import { Wifi, WifiOff, RefreshCw } from 'lucide-react'
import clsx from 'clsx'

const statusConfig: Record<Status, { label: string; color: string; icon: typeof Wifi }> = {
  connected: {
    label: 'Live',
    color: 'text-green-600 bg-green-50',
    icon: Wifi,
  },
  connecting: {
    label: 'Connecting',
    color: 'text-blue-600 bg-blue-50',
    icon: RefreshCw,
  },
  reconnecting: {
    label: 'Reconnecting',
    color: 'text-yellow-600 bg-yellow-50',
    icon: RefreshCw,
  },
  disconnected: {
    label: 'Offline',
    color: 'text-red-600 bg-red-50',
    icon: WifiOff,
  },
}

export default function ConnectionStatus() {
  const { status, reconnectAttempts } = useWebSocketStore()
  const config = statusConfig[status]
  const Icon = config.icon
  const isAnimating = status === 'connecting' || status === 'reconnecting'

  return (
    <div
      className={clsx(
        'inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium transition-colors',
        config.color
      )}
      title={
        status === 'reconnecting'
          ? `Reconnecting (attempt ${reconnectAttempts})`
          : config.label
      }
    >
      <Icon
        className={clsx('h-3.5 w-3.5', isAnimating && 'animate-spin')}
      />
      <span>{config.label}</span>
    </div>
  )
}
