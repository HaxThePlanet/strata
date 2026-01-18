import { Routes, Route, Navigate } from 'react-router-dom'
import { useAuthStore } from './store/auth'
import { useWebSocket } from './hooks/useWebSocket'
import Layout from './components/Layout'
import LoginPage from './pages/Login'
import DashboardPage from './pages/Dashboard'
import MinersPage from './pages/Miners'
import MinerDetailPage from './pages/MinerDetail'
import SitesPage from './pages/Sites'
import AgentsPage from './pages/Agents'
import AlertsPage from './pages/Alerts'
import SettingsPage from './pages/Settings'
import PlaceholderPage from './pages/Placeholder'
import WorkersPage from './pages/Workers'
import PoolsPage from './pages/Pools'
import FlightsheetsPage from './pages/Flightsheets'
import AnalyticsPage from './pages/Analytics'
import TuningPage from './pages/Tuning'

function PrivateRoute({ children }: { children: React.ReactNode }) {
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated)

  // Initialize WebSocket connection when authenticated
  useWebSocket()

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />
  }

  return <>{children}</>
}

function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route
        path="/*"
        element={
          <PrivateRoute>
            <Layout>
              <Routes>
                <Route path="/" element={<Navigate to="/dashboard" replace />} />
                <Route path="/dashboard" element={<DashboardPage />} />
                <Route path="/miners" element={<MinersPage />} />
                <Route path="/miners/:id" element={<MinerDetailPage />} />
                <Route path="/sites" element={<SitesPage />} />
                <Route path="/agents" element={<AgentsPage />} />
                <Route path="/alerts" element={<AlertsPage />} />
                <Route path="/settings" element={<SettingsPage />} />
                {/* New dashboard routes */}
                <Route path="/workers" element={<WorkersPage />} />
                <Route path="/pools" element={<PoolsPage />} />
                <Route path="/flightsheets" element={<FlightsheetsPage />} />
                <Route path="/analytics" element={<AnalyticsPage />} />
                <Route path="/tuning" element={<TuningPage />} />
                {/* Placeholder routes */}
                <Route path="/issues" element={<PlaceholderPage />} />
                <Route path="/security" element={<PlaceholderPage />} />
                <Route path="/earnings" element={<PlaceholderPage />} />
                <Route path="/assets" element={<PlaceholderPage />} />
                <Route path="/inventory" element={<PlaceholderPage />} />
                <Route path="/tickets" element={<PlaceholderPage />} />
                <Route path="/power" element={<PlaceholderPage />} />
                <Route path="/reports" element={<PlaceholderPage />} />
                <Route path="/guides" element={<PlaceholderPage />} />
                <Route path="/supported-miners" element={<PlaceholderPage />} />
              </Routes>
            </Layout>
          </PrivateRoute>
        }
      />
    </Routes>
  )
}

export default App
