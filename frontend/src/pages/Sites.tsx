import { useQuery } from '@tanstack/react-query'
import { sitesApi } from '../api/client'
import { Building2, Plus, MapPin } from 'lucide-react'

export default function SitesPage() {
  const { data: sites, isLoading } = useQuery({
    queryKey: ['sites'],
    queryFn: () => sitesApi.list().then((res) => res.data),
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
          <h1 className="text-2xl font-bold text-white">Sites</h1>
          <p className="text-white/60">Manage your mining locations</p>
        </div>
        <button className="btn btn-primary flex items-center gap-2">
          <Plus className="h-4 w-4" />
          Add Site
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {sites?.map((site) => (
          <div key={site.id} className="card glow-hover">
            <div className="flex items-start gap-4">
              <div className="p-3 bg-primary-500/20 rounded-lg border border-primary-500/30">
                <Building2 className="h-6 w-6 text-primary-400" />
              </div>
              <div className="flex-1">
                <h3 className="font-semibold text-lg text-white">{site.name}</h3>
                {site.city && (
                  <p className="text-sm text-white/50 flex items-center gap-1 mt-1">
                    <MapPin className="h-3 w-3" />
                    {site.city}, {site.country}
                  </p>
                )}
              </div>
            </div>

            <div className="mt-4 pt-4 border-t border-white/10 grid grid-cols-2 gap-4 text-sm">
              <div>
                <p className="text-white/50">Power Capacity</p>
                <p className="font-medium text-white">
                  {site.power_capacity_kw ? `${site.power_capacity_kw} kW` : '--'}
                </p>
              </div>
              <div>
                <p className="text-white/50">Power Cost</p>
                <p className="font-medium text-white">
                  {site.power_cost_kwh ? `$${site.power_cost_kwh}/kWh` : '--'}
                </p>
              </div>
            </div>
          </div>
        ))}

        {(!sites || sites.length === 0) && (
          <div className="col-span-full text-center py-12 text-white/50">
            No sites configured. Add your first site to get started.
          </div>
        )}
      </div>
    </div>
  )
}
