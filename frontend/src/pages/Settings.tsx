import { useAuthStore } from '../store/auth'

export default function SettingsPage() {
  const user = useAuthStore((state) => state.user)

  return (
    <div>
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-white">Settings</h1>
        <p className="text-white/60">Manage your account and preferences</p>
      </div>

      <div className="max-w-2xl space-y-6">
        {/* Profile */}
        <div className="card">
          <h2 className="text-lg font-semibold text-white mb-4">Profile</h2>
          <div className="space-y-4">
            <div>
              <label className="label">Email</label>
              <input
                type="email"
                value={user?.email || ''}
                disabled
                className="input bg-white/[0.03] cursor-not-allowed"
              />
            </div>
            <div>
              <label className="label">Full Name</label>
              <input
                type="text"
                defaultValue={user?.fullName || ''}
                className="input"
              />
            </div>
            <button className="btn btn-primary">Save Changes</button>
          </div>
        </div>

        {/* Password */}
        <div className="card">
          <h2 className="text-lg font-semibold text-white mb-4">Change Password</h2>
          <div className="space-y-4">
            <div>
              <label className="label">Current Password</label>
              <input type="password" className="input" />
            </div>
            <div>
              <label className="label">New Password</label>
              <input type="password" className="input" />
            </div>
            <div>
              <label className="label">Confirm New Password</label>
              <input type="password" className="input" />
            </div>
            <button className="btn btn-primary">Update Password</button>
          </div>
        </div>

        {/* Notifications */}
        <div className="card">
          <h2 className="text-lg font-semibold text-white mb-4">Notifications</h2>
          <div className="space-y-4">
            <label className="flex items-center gap-3 text-white/80 cursor-pointer">
              <input type="checkbox" defaultChecked className="rounded bg-white/10 border-white/20 text-primary-500 focus:ring-primary-500/50" />
              <span>Email alerts for critical issues</span>
            </label>
            <label className="flex items-center gap-3 text-white/80 cursor-pointer">
              <input type="checkbox" defaultChecked className="rounded bg-white/10 border-white/20 text-primary-500 focus:ring-primary-500/50" />
              <span>Email alerts for offline miners</span>
            </label>
            <label className="flex items-center gap-3 text-white/80 cursor-pointer">
              <input type="checkbox" className="rounded bg-white/10 border-white/20 text-primary-500 focus:ring-primary-500/50" />
              <span>Daily summary reports</span>
            </label>
          </div>
        </div>
      </div>
    </div>
  )
}
