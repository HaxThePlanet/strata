# Strata Frontend

React-based web dashboard for the Strata mining management platform.

## Technology Stack

- **Framework**: React 18 with TypeScript
- **Build Tool**: Vite
- **State Management**: Zustand
- **Data Fetching**: TanStack Query (React Query)
- **Routing**: React Router v6
- **Styling**: Tailwind CSS
- **Charts**: Recharts
- **Icons**: Heroicons

## Development Setup

### Prerequisites

- Node.js 20+
- npm or yarn

### Local Development

```bash
# Install dependencies
npm install

# Start development server
npm run dev

# Build for production
npm run build

# Preview production build
npm run preview
```

### Environment Variables

Create `.env.local`:

```env
VITE_API_URL=http://localhost:8000/api
VITE_WS_URL=ws://localhost:8000/ws
```

## Project Structure

```
frontend/
├── public/
├── src/
│   ├── api/                 # API client functions
│   │   ├── client.ts       # Axios instance
│   │   ├── auth.ts         # Authentication
│   │   ├── miners.ts       # Miner endpoints
│   │   ├── metrics.ts      # Metrics/dashboard
│   │   ├── alerts.ts       # Alerts & rules
│   │   └── sites.ts        # Site management
│   ├── components/
│   │   └── Layout.tsx      # Main layout
│   ├── pages/
│   │   ├── Login.tsx       # Login page
│   │   ├── Dashboard.tsx   # Main dashboard
│   │   ├── Miners.tsx      # Miner list
│   │   ├── MinerDetail.tsx # Single miner view
│   │   ├── Sites.tsx       # Site management
│   │   ├── Alerts.tsx      # Alerts & rules
│   │   └── Settings.tsx    # User settings
│   ├── store/
│   │   └── auth.ts         # Auth state (Zustand)
│   ├── hooks/              # Custom React hooks
│   ├── utils/              # Utility functions
│   ├── App.tsx             # Root component
│   ├── main.tsx            # Entry point
│   └── index.css           # Global styles
├── index.html
├── package.json
├── tailwind.config.js
├── tsconfig.json
├── vite.config.ts
├── Dockerfile              # Production image
├── Dockerfile.dev          # Development image
└── nginx.conf              # Nginx configuration
```

## Features

### Dashboard
- Fleet summary (total miners, hashrate, power)
- Status breakdown (online/offline/warning)
- Hashrate trend chart (24h)
- Site overview table
- Recent alerts

### Miners
- Paginated miner list with search
- Filter by status, site, manufacturer
- Bulk selection and actions
- Individual miner detail view
- Hashrate and temperature charts
- Remote reboot capability

### Sites
- Create and manage mining sites
- Site metrics summary
- Power and cost tracking
- Subnet configuration for discovery

### Alerts
- Real-time alert list
- Filter by status and severity
- Acknowledge and resolve alerts
- Bulk acknowledge
- Alert rule management

### Settings
- User profile
- Notification preferences
- API key management
- Display preferences

## State Management

### Auth Store (Zustand)

```typescript
interface AuthState {
  accessToken: string | null
  refreshToken: string | null
  user: User | null
  isAuthenticated: boolean
  setTokens: (access: string, refresh: string) => void
  setUser: (user: User) => void
  logout: () => void
}
```

### Data Fetching (TanStack Query)

```typescript
// Example: Fetch miners with pagination
const { data, isLoading } = useQuery({
  queryKey: ['miners', { page, status, site_id }],
  queryFn: () => minersApi.list({ page, status, site_id }),
})

// Example: Mutation with cache invalidation
const rebootMutation = useMutation({
  mutationFn: minersApi.reboot,
  onSuccess: () => {
    queryClient.invalidateQueries({ queryKey: ['miners'] })
  },
})
```

## API Client

The API client (`src/api/client.ts`) handles:
- Base URL configuration
- JWT token injection
- Automatic token refresh
- Error handling

```typescript
// Token refresh interceptor
apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    if (error.response?.status === 401) {
      // Attempt token refresh
      const newToken = await refreshToken()
      // Retry original request
    }
  }
)
```

## Styling

Using Tailwind CSS with dark mode support:

```typescript
// Example component with dark mode
<div className="bg-white dark:bg-gray-800 text-gray-900 dark:text-white">
  Content
</div>
```

## Building for Production

```bash
# Build optimized bundle
npm run build

# Output in ./dist directory
```

### Docker Build

```bash
# Build production image
docker build -t strata-frontend .

# Run container
docker run -p 80:80 strata-frontend
```

## Testing

```bash
# Run tests
npm test

# Run tests with coverage
npm run test:coverage

# Run tests in watch mode
npm run test:watch
```

## Linting & Formatting

```bash
# Lint code
npm run lint

# Fix lint issues
npm run lint:fix

# Format code
npm run format
```

## Scripts

| Script | Description |
|--------|-------------|
| `npm run dev` | Start dev server |
| `npm run build` | Production build |
| `npm run preview` | Preview production build |
| `npm run lint` | Run ESLint |
| `npm run format` | Format with Prettier |
| `npm test` | Run tests |

## Browser Support

- Chrome (latest)
- Firefox (latest)
- Safari (latest)
- Edge (latest)

## Performance

- Code splitting by route
- Lazy loading for pages
- Image optimization
- Gzip compression (nginx)
- Service worker caching (optional)
