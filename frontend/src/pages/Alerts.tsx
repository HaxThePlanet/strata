import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { alertsApi } from '../api/client'
import { AlertTriangle, CheckCircle } from 'lucide-react'
import clsx from 'clsx'

const severityColors = {
  info: { bg: 'bg-blue-500/10', text: 'text-blue-400', border: 'border-blue-500/30', badge: 'badge-info' },
  warning: { bg: 'bg-yellow-500/10', text: 'text-yellow-400', border: 'border-yellow-500/30', badge: 'badge-warning' },
  critical: { bg: 'bg-red-500/10', text: 'text-red-400', border: 'border-red-500/30', badge: 'badge-danger' },
}

export default function AlertsPage() {
  const queryClient = useQueryClient()

  const { data: alerts, isLoading } = useQuery({
    queryKey: ['alerts'],
    queryFn: () => alertsApi.list().then((res) => res.data),
  })

  const { data: stats } = useQuery({
    queryKey: ['alertStats'],
    queryFn: () => alertsApi.getStats().then((res) => res.data),
  })

  const acknowledgeMutation = useMutation({
    mutationFn: (id: string) => alertsApi.acknowledge(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['alerts'] })
      queryClient.invalidateQueries({ queryKey: ['alertStats'] })
    },
  })

  const resolveMutation = useMutation({
    mutationFn: (id: string) => alertsApi.resolve(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['alerts'] })
      queryClient.invalidateQueries({ queryKey: ['alertStats'] })
    },
  })

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-500" />
      </div>
    )
  }

  return (
    <div>
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-white">Alerts</h1>
        <p className="text-white/60">Monitor and manage alerts</p>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
        <div className="card">
          <p className="text-sm text-white/50">Active Alerts</p>
          <p className="text-2xl font-semibold text-white">{stats?.total_active || 0}</p>
        </div>
        <div className="card">
          <p className="text-sm text-white/50">Critical</p>
          <p className="text-2xl font-semibold text-red-400">
            {stats?.critical_count || 0}
          </p>
        </div>
        <div className="card">
          <p className="text-sm text-white/50">Warning</p>
          <p className="text-2xl font-semibold text-yellow-400">
            {stats?.warning_count || 0}
          </p>
        </div>
        <div className="card">
          <p className="text-sm text-white/50">Acknowledged</p>
          <p className="text-2xl font-semibold text-blue-400">
            {stats?.acknowledged_count || 0}
          </p>
        </div>
      </div>

      {/* Alerts list */}
      <div className="space-y-4">
        {alerts?.map((alert) => {
          const colors = severityColors[alert.severity] || severityColors.info
          return (
            <div
              key={alert.id}
              className={clsx(
                'card border-l-4',
                colors.border,
                alert.status === 'resolved' && 'opacity-60'
              )}
            >
              <div className="flex items-start justify-between">
                <div className="flex items-start gap-4">
                  <div className={clsx('p-2 rounded-lg', colors.bg)}>
                    <AlertTriangle className={clsx('h-5 w-5', colors.text)} />
                  </div>
                  <div>
                    <p className="font-medium text-white">{alert.message}</p>
                    <p className="text-sm text-white/50 mt-1">
                      Value: {alert.metric_value} (Threshold: {alert.threshold_value})
                    </p>
                    <p className="text-xs text-white/40 mt-2">
                      {new Date(alert.created_at).toLocaleString()}
                    </p>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <span className={clsx('badge', colors.badge)}>
                    {alert.severity}
                  </span>
                  {alert.status === 'active' && (
                    <>
                      <button
                        onClick={() => acknowledgeMutation.mutate(alert.id)}
                        className="btn btn-secondary text-sm py-1 px-3"
                      >
                        Acknowledge
                      </button>
                      <button
                        onClick={() => resolveMutation.mutate(alert.id)}
                        className="btn btn-primary text-sm py-1 px-3"
                      >
                        Resolve
                      </button>
                    </>
                  )}
                  {alert.status === 'acknowledged' && (
                    <button
                      onClick={() => resolveMutation.mutate(alert.id)}
                      className="btn btn-primary text-sm py-1 px-3"
                    >
                      Resolve
                    </button>
                  )}
                  {alert.status === 'resolved' && (
                    <span className="text-sm text-green-400 flex items-center gap-1">
                      <CheckCircle className="h-4 w-4" />
                      Resolved
                    </span>
                  )}
                </div>
              </div>
            </div>
          )
        })}

        {(!alerts || alerts.length === 0) && (
          <div className="card text-center py-12 text-white/50">
            No alerts to display
          </div>
        )}
      </div>
    </div>
  )
}
