import { Link, useLocation } from 'react-router-dom'
import { useAuthStore } from '../store/auth'
import ConnectionStatus from './ConnectionStatus'
import StrataLogo from './StrataLogo'
import {
  LayoutDashboard,
  Monitor,
  Users,
  AlertTriangle,
  Shield,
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
  BarChart3,
  Cpu,
  Gauge,
  ChevronDown,
} from 'lucide-react'
import { useState, useEffect, useCallback } from 'react'
import clsx from 'clsx'

// Navigation sections for collapsible groups
const mainNavigation = [
  { name: 'Dashboard', href: '/dashboard', icon: LayoutDashboard },
  { name: 'Miners', href: '/miners', icon: Monitor },
  { name: 'Workers', href: '/workers', icon: Users },
  { name: 'Analytics', href: '/analytics', icon: BarChart3 },
]

const operationsNavigation = [
  { name: 'Pools', href: '/pools', icon: Layers },
  { name: 'Flightsheets', href: '/flightsheets', icon: Cpu },
  { name: 'Tuning', href: '/tuning', icon: Gauge },
  { name: 'Issues', href: '/issues', icon: AlertTriangle },
  { name: 'Security', href: '/security', icon: Shield },
]

const financeNavigation = [
  { name: 'Earnings', href: '/earnings', icon: Coins },
  { name: 'Assets', href: '/assets', icon: Wallet },
  { name: 'Power', href: '/power', icon: Zap },
]

const managementNavigation = [
  { name: 'Inventory', href: '/inventory', icon: Package },
  { name: 'Site Map', href: '/sites', icon: MapPin },
  { name: 'Infrastructure', href: '/agents', icon: Server },
  { name: 'Tickets', href: '/tickets', icon: Ticket },
  { name: 'Reports', href: '/reports', icon: FileText },
  { name: 'Alerts & Triggers', href: '/alerts', icon: Bell },
  { name: 'Settings', href: '/settings', icon: Settings },
]

const supportNavigation = [
  { name: 'Guides', href: '/guides', icon: BookOpen },
  { name: 'Supported Miners', href: '/supported-miners', icon: List },
]

// Collapsible section component
function NavSection({
  title,
  items,
  isCollapsible = false,
  defaultOpen = true,
  pathname,
  onNavigate,
}: {
  title?: string
  items: { name: string; href: string; icon: React.ComponentType<{ className?: string }> }[]
  isCollapsible?: boolean
  defaultOpen?: boolean
  pathname: string
  onNavigate?: () => void
}) {
  const [isOpen, setIsOpen] = useState(defaultOpen)

  return (
    <div className="mb-2">
      {title && (
        <button
          onClick={() => isCollapsible && setIsOpen(!isOpen)}
          className={clsx(
            'w-full flex items-center justify-between px-3 py-2 text-xs font-semibold text-white/40 uppercase tracking-wider',
            isCollapsible && 'hover:text-white/60 cursor-pointer transition-colors'
          )}
        >
          <span>{title}</span>
          {isCollapsible && (
            <ChevronDown
              className={clsx(
                'h-4 w-4 transition-transform duration-200',
                !isOpen && '-rotate-90'
              )}
            />
          )}
        </button>
      )}
      <div
        className={clsx(
          'overflow-hidden transition-all duration-200',
          isCollapsible && !isOpen && 'max-h-0',
          (!isCollapsible || isOpen) && 'max-h-[1000px]'
        )}
      >
        {items.map((item) => {
          const isActive =
            pathname === item.href ||
            (item.href !== '/dashboard' && pathname.startsWith(item.href))
          return (
            <Link
              key={item.name}
              to={item.href}
              onClick={onNavigate}
              className={clsx(
                'flex items-center gap-3 px-3 py-2.5 rounded-r-lg mb-0.5 transition-all duration-200 touch-target',
                isActive
                  ? 'glass-accent-blue text-white pl-2 rounded-lg'
                  : 'text-white/60 hover:bg-white/5 hover:text-white'
              )}
            >
              <item.icon className="h-5 w-5 flex-shrink-0" />
              <span className="truncate">{item.name}</span>
            </Link>
          )
        })}
      </div>
    </div>
  )
}

export default function Layout({ children }: { children: React.ReactNode }) {
  const location = useLocation()
  const { user, logout } = useAuthStore()
  const [sidebarOpen, setSidebarOpen] = useState(false)

  // Close sidebar on route change (mobile)
  useEffect(() => {
    setSidebarOpen(false)
  }, [location.pathname])

  // Close sidebar on escape key
  useEffect(() => {
    const handleEscape = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setSidebarOpen(false)
    }
    document.addEventListener('keydown', handleEscape)
    return () => document.removeEventListener('keydown', handleEscape)
  }, [])

  // Prevent body scroll when sidebar is open
  useEffect(() => {
    if (sidebarOpen) {
      document.body.style.overflow = 'hidden'
    } else {
      document.body.style.overflow = ''
    }
    return () => {
      document.body.style.overflow = ''
    }
  }, [sidebarOpen])

  const closeSidebar = useCallback(() => setSidebarOpen(false), [])

  return (
    <div className="min-h-screen bg-surface-900">
      {/* Mobile sidebar overlay with improved animation */}
      <div
        className={clsx(
          'fixed inset-0 bg-black/60 backdrop-blur-sm z-40 lg:hidden transition-opacity duration-300',
          sidebarOpen ? 'opacity-100' : 'opacity-0 pointer-events-none'
        )}
        onClick={closeSidebar}
        aria-hidden="true"
      />

      {/* Sidebar */}
      <aside
        className={clsx(
          'fixed inset-y-0 left-0 z-50 w-64 flex flex-col',
          'transform transition-transform duration-300 ease-out lg:translate-x-0',
          'glass-frost glass-shimmer bg-gradient-to-b from-white/[0.08] to-transparent',
          sidebarOpen ? 'translate-x-0' : '-translate-x-full'
        )}
      >
        {/* Header */}
        <div className="flex h-16 items-center justify-between px-6 border-b border-white/10 flex-shrink-0">
          <Link to="/" className="flex items-center gap-2.5 hover-lift">
            <StrataLogo size={32} />
            <span className="text-xl font-bold text-white">Strata</span>
          </Link>
          <button
            className="lg:hidden p-2 -mr-2 text-white/60 hover:text-white hover:bg-white/10 rounded-lg transition-colors touch-target"
            onClick={closeSidebar}
            aria-label="Close sidebar"
          >
            <X className="h-6 w-6" />
          </button>
        </div>

        {/* Action Buttons */}
        <div className="px-3 pt-4 pb-2 space-y-2 flex-shrink-0">
          <button className="btn btn-orange w-full text-sm touch-target">
            <Plus className="h-4 w-4" />
            Add Miner
          </button>
          <button className="btn btn-primary w-full text-sm touch-target">
            <UserPlus className="h-4 w-4" />
            Add Client
          </button>
        </div>

        {/* Navigation - Scrollable */}
        <div className="flex-1 overflow-y-auto scrollbar-hide py-2">
          <nav className="px-3">
            {/* Main Navigation */}
            <NavSection
              items={mainNavigation}
              pathname={location.pathname}
              onNavigate={closeSidebar}
            />

            {/* Operations Section */}
            <NavSection
              title="Operations"
              items={operationsNavigation}
              isCollapsible
              pathname={location.pathname}
              onNavigate={closeSidebar}
            />

            {/* Finance Section */}
            <NavSection
              title="Finance"
              items={financeNavigation}
              isCollapsible
              pathname={location.pathname}
              onNavigate={closeSidebar}
            />

            {/* Management Section */}
            <NavSection
              title="Management"
              items={managementNavigation}
              isCollapsible
              pathname={location.pathname}
              onNavigate={closeSidebar}
            />

            {/* Support Section */}
            <NavSection
              title="Support"
              items={supportNavigation}
              pathname={location.pathname}
              onNavigate={closeSidebar}
            />
          </nav>
        </div>

        {/* User Profile */}
        <div className="flex-shrink-0 p-4 border-t border-white/10 glass-layered">
          <div className="flex items-center gap-3 mb-3 px-2">
            <div className="h-10 w-10 rounded-full bg-primary-600 flex items-center justify-center text-white font-medium flex-shrink-0">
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
            className="flex items-center gap-2 w-full px-3 py-2.5 text-white/60 hover:text-white hover:bg-white/10 rounded-lg transition-colors touch-target"
          >
            <LogOut className="h-5 w-5" />
            Sign out
          </button>
        </div>
      </aside>

      {/* Main content */}
      <div className="lg:pl-64 min-h-screen flex flex-col">
        {/* Top bar */}
        <header className="sticky top-0 z-30 h-16 glass-deep glass-shine border-b border-white/10 flex items-center px-4 lg:px-8 flex-shrink-0">
          <button
            className="lg:hidden p-2 -ml-2 text-white/60 hover:text-white hover:bg-white/10 rounded-lg transition-colors touch-target"
            onClick={() => setSidebarOpen(true)}
            aria-label="Open sidebar"
          >
            <Menu className="h-6 w-6" />
          </button>

          {/* Mobile logo - shown only on small screens */}
          <div className="lg:hidden flex-1 flex justify-center">
            <Link to="/" className="flex items-center gap-2">
              <StrataLogo size={24} />
              <span className="text-lg font-bold text-white">Strata</span>
            </Link>
          </div>

          <div className="hidden lg:block flex-1" />

          <div className="flex items-center gap-2 sm:gap-4">
            <ConnectionStatus />
            <button className="relative p-2 text-white/60 hover:text-white hover:bg-white/10 rounded-lg transition-colors touch-target">
              <Bell className="h-5 w-5 sm:h-6 sm:w-6" />
              <span className="absolute top-1 right-1 h-4 w-4 bg-danger rounded-full text-xs text-white flex items-center justify-center font-medium">
                3
              </span>
            </button>
          </div>
        </header>

        {/* Page content */}
        <main className="flex-1 p-4 sm:p-6 lg:p-8">{children}</main>
      </div>
    </div>
  )
}
