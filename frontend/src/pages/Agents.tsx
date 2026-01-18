import { useQuery } from '@tanstack/react-query'
import { agentsApi } from '../api/client'
import { Server, Plus, CheckCircle, XCircle } from 'lucide-react'
import clsx from 'clsx'

export default function AgentsPage() {
  const { data: agents, isLoading } = useQuery({
    queryKey: ['agents'],
    queryFn: () => agentsApi.list().then((res) => res.data),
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
      <div className="mb-8 flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Agents</h1>
          <p className="text-white/60">On-premise agents managing your miners</p>
        </div>
        <button className="btn btn-primary flex items-center gap-2">
          <Plus className="h-4 w-4" />
          Add Agent
        </button>
      </div>

      <div className="card overflow-hidden p-0">
        <table className="table-glass">
          <thead>
            <tr>
              <th>Agent</th>
              <th>Status</th>
              <th>Miners</th>
              <th>Version</th>
              <th>Last Heartbeat</th>
              <th>API Key</th>
            </tr>
          </thead>
          <tbody>
            {agents?.map((agent) => (
              <tr key={agent.id}>
                <td>
                  <div className="flex items-center gap-3">
                    <div className="p-2 bg-white/5 rounded-lg border border-white/10">
                      <Server className="h-5 w-5 text-white/60" />
                    </div>
                    <div>
                      <p className="font-medium text-white">{agent.name}</p>
                      <p className="text-sm text-white/50">
                        {agent.hostname || agent.ip_address || '--'}
                      </p>
                    </div>
                  </div>
                </td>
                <td>
                  <span
                    className={clsx(
                      'badge',
                      agent.status === 'online'
                        ? 'badge-success'
                        : 'badge-danger'
                    )}
                  >
                    {agent.status === 'online' ? (
                      <CheckCircle className="h-3 w-3" />
                    ) : (
                      <XCircle className="h-3 w-3" />
                    )}
                    {agent.status}
                  </span>
                </td>
                <td className="font-medium text-white">{agent.miner_count}</td>
                <td className="text-sm text-white/60">{agent.version || '--'}</td>
                <td className="text-sm text-white/50">
                  {agent.last_heartbeat
                    ? new Date(agent.last_heartbeat).toLocaleString()
                    : 'Never'}
                </td>
                <td>
                  <code className="text-xs bg-white/5 border border-white/10 px-2 py-1 rounded text-white/70">
                    {agent.api_key}
                  </code>
                </td>
              </tr>
            ))}
            {(!agents || agents.length === 0) && (
              <tr>
                <td colSpan={6} className="p-8 text-center text-white/50">
                  No agents configured
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}
