import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import apiClient from '../api/client'

interface User {
  id: string
  email: string
  fullName: string | null
  role: string
  organizationId: string
}

interface AuthState {
  user: User | null
  accessToken: string | null
  refreshToken: string | null
  isAuthenticated: boolean
  
  login: (email: string, password: string) => Promise<void>
  logout: () => void
  refreshAccessToken: () => Promise<void>
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set, get) => ({
      user: null,
      accessToken: null,
      refreshToken: null,
      isAuthenticated: false,

      login: async (email: string, password: string) => {
        const response = await apiClient.post('/auth/login', { email, password })
        const { access_token, refresh_token } = response.data
        
        // Set token for subsequent requests
        apiClient.defaults.headers.common['Authorization'] = `Bearer ${access_token}`

        // Fetch user info
        const userResponse = await apiClient.get('/auth/me')
        
        set({
          accessToken: access_token,
          refreshToken: refresh_token,
          user: {
            id: userResponse.data.id,
            email: userResponse.data.email,
            fullName: userResponse.data.full_name,
            role: userResponse.data.role,
            organizationId: userResponse.data.organization_id,
          },
          isAuthenticated: true,
        })
      },

      logout: () => {
        delete apiClient.defaults.headers.common['Authorization']
        set({
          user: null,
          accessToken: null,
          refreshToken: null,
          isAuthenticated: false,
        })
      },

      refreshAccessToken: async () => {
        const { refreshToken } = get()
        if (!refreshToken) {
          get().logout()
          return
        }
        
        try {
          const response = await apiClient.post('/auth/refresh', { refresh_token: refreshToken })
          const { access_token, refresh_token: newRefreshToken } = response.data

          apiClient.defaults.headers.common['Authorization'] = `Bearer ${access_token}`
          
          set({
            accessToken: access_token,
            refreshToken: newRefreshToken,
          })
        } catch {
          get().logout()
        }
      },
    }),
    {
      name: 'auth-storage',
      partialize: (state) => ({
        accessToken: state.accessToken,
        refreshToken: state.refreshToken,
        user: state.user,
        isAuthenticated: state.isAuthenticated,
      }),
    }
  )
)

// Initialize auth header on app load
const { accessToken } = useAuthStore.getState()
if (accessToken) {
  apiClient.defaults.headers.common['Authorization'] = `Bearer ${accessToken}`
}
