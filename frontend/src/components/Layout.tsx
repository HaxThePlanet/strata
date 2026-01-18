import { Link, useLocation } from 'react-router-dom'
import { useAuthStore } from '../store/auth'
import ConnectionStatus from './ConnectionStatus'
import {
  LayoutDashboard,
  Monitor,
  Users,
  AlertTriangle,
  Shield,
  Hammer,
  Layers,
  Coins,
  Wallet,
  Package,
  MapPin,
  Server,
  Ticket,
  Zap,
  FileText,
  Bell,
  BookOpen,
  List,
  Settings,
  LogOut,
  Menu,
  X,
  Plus,
  UserPlus,
} from 'lucide-react'
import { useState } from 'react'
import clsx from 'clsx'

const navigation = [
  { name: 'Dashboard', href: '/dashboard', icon: LayoutDashboard },
  { name: 'Miners', href: '/miners', icon: Monitor },
  { name: 'Workers', href: '/workers', icon: Users },
  { name: 'Issues', href: '/issues', icon: AlertTriangle },
  { name: 'Security', href: '/security', icon: Shield },
  { name: 'Pickaxe', href: '/pickaxe', icon: Hammer },
  { name: 'Pools', href: '/pools', icon: Layers },
  { name: 'Earnings', href: '/earnings', icon: Coins },
  { name: 'Assets', href: '/assets', icon: Wallet },
  { name: 'Inventory', href: '/inventory', icon: Package },
  { name: 'Site Map', href: '/sites', icon: MapPin },
  { name: 'Infrastructure', href: '/agents', icon: Server },
  { name: 'Tickets', href: '/tickets', icon: Ticket },
  { name: 'Power', href: '/power', icon: Zap },
  { name: 'Reports', href: '/reports', icon: FileText },
  { name: 'Alerts & Triggers', href: '/alerts', icon: Bell },
  { name: 'Settings', href: '/settings', icon: Settings },
]

const supportNavigation = [
  { name: 'Guides', href: '/guides', icon: BookOpen },
  { name: 'Supported Miners', href: '/supported-miners', icon: List },
]

export default function Layout({ children }: { children: React.ReactNode }) {
  const location = useLocation()
  const { user, logout } = useAuthStore()
  const [sidebarOpen, setSidebarOpen] = useState(false)

  return (
    <div className="min-h-screen bg-[#0A0A0A]">
      {/* Mobile sidebar overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 bg-black/60 backdrop-blur-sm z-40 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={clsx(
          'fixed inset-y-0 left-0 z-50 w-64 transform transition-transform duration-200 ease-in-out lg:translate-x-0',
          'glass-solid bg-gradient-to-b from-white/[0.08] to-transparent',
          sidebarOpen ? 'translate-x-0' : '-translate-x-full'
        )}
      >
        <div className="flex h-16 items-center justify-between px-6 border-b border-white/10">
          <Link to="/" className="flex items-center gap-2">
            <Monitor className="h-8 w-8 text-primary-500" />
            <span className="text-xl font-bold text-white">Strata</span>
          </Link>
          <button
            className="lg:hidden text-white/60 hover:text-white"
            onClick={() => setSidebarOpen(false)}
          >
            <X className="h-6 w-6" />
          </button>
        </div>

        {/* Action Buttons */}
        <div className="px-3 pt-4 pb-2 space-y-2">
          <button className="btn btn-orange w-full flex items-center justify-center gap-2 text-sm">
            <Plus className="h-4 w-4" />
            Add Miner
          </button>
          <button className="btn btn-primary w-full flex items-center justify-center gap-2 text-sm">
            <UserPlus className="h-4 w-4" />
            Add Client
          </button>
        </div>

        {/* Main Navigation - Scrollable */}
        <div className="flex-1 overflow-y-auto h-[calc(100vh-280px)]">
          <nav className="mt-2 px-3">
            {navigation.map((item) => {
              const isActive = location.pathname === item.href ||
                (item.href !== '/dashboard' && location.pathname.startsWith(item.href))
              return (
                <Link
                  key={item.name}
                  to={item.href}
                  className={clsx(
                    'flex items-center gap-3 px-3 py-2 rounded-r-lg mb-1 transition-all duration-200',
                    isActive
                      ? 'nav-active text-white pl-2'
                      : 'text-white/60 hover:bg-white/5 hover:text-white'
                  )}
                >
                  <item.icon className="h-5 w-5" />
                  {item.name}
                </Link>
              )
            })}

            {/* Support Section */}
            <div className="mt-6 mb-2">
              <span className="px-3 text-xs font-semibold text-white/40 uppercase tracking-wider">
                Support
              </span>
            </div>
            {supportNavigation.map((item) => {
              const isActive = location.pathname === item.href
              return (
                <Link
                  key={item.name}
                  to={item.href}
                  className={clsx(
                    'flex items-center gap-3 px-3 py-2 rounded-r-lg mb-1 transition-all duration-200',
                    isActive
                      ? 'nav-active text-white pl-2'
                      : 'text-white/60 hover:bg-white/5 hover:text-white'
                  )}
                >
                  <item.icon className="h-5 w-5" />
                  {item.name}
                </Link>
              )
            })}
          </nav>
        </div>

        <div className="absolute bottom-0 left-0 right-0 p-4 border-t border-white/10 bg-[#0A0A0A]/80 backdrop-blur-sm">
          <div className="flex items-center gap-3 mb-4 px-3">
            <div className="h-8 w-8 rounded-full bg-primary-600 flex items-center justify-center text-white font-medium">
              {user?.email?.charAt(0).toUpperCase()}
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium text-white truncate">
                {user?.fullName || user?.email}
              </p>
              <p className="text-xs text-white/50 truncate">{user?.role}</p>
            </div>
          </div>
          <button
            onClick={logout}
            className="flex items-center gap-2 w-full px-3 py-2 text-white/60 hover:text-white hover:bg-white/10 rounded-lg transition-colors"
          >
            <LogOut className="h-5 w-5" />
            Sign out
          </button>
        </div>
      </aside>

      {/* Main content */}
      <div className="lg:pl-64">
        {/* Top bar */}
        <header className="sticky top-0 z-30 h-16 glass border-b border-white/10 flex items-center px-4 lg:px-8">
          <button
            className="lg:hidden text-white/60 hover:text-white"
            onClick={() => setSidebarOpen(true)}
          >
            <Menu className="h-6 w-6" />
          </button>
          <div className="flex-1" />
          <div className="flex items-center gap-4">
            <ConnectionStatus />
            <button className="relative text-white/60 hover:text-white transition-colors">
              <Bell className="h-6 w-6" />
              <span className="absolute -top-1 -right-1 h-4 w-4 bg-red-500 rounded-full text-xs text-white flex items-center justify-center">
                3
              </span>
            </button>
          </div>
        </header>

        {/* Page content */}
        <main className="p-4 lg:p-8">{children}</main>
      </div>
    </div>
  )
}
