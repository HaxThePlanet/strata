# Strata Architecture Overview

## System Architecture

Strata is a cloud-based SaaS solution for managing ASIC mining operations at scale (100,000+ miners). It consists of three main components:

### 1. Cloud Platform (Backend + Frontend)
- **FastAPI Backend**: RESTful API, WebSocket support, authentication, multi-tenancy
- **React Frontend**: Real-time dashboard, fleet management, alerts
- **PostgreSQL**: Configuration, users, miners, alerts
- **TimescaleDB**: Time-series metrics storage
- **Redis**: Caching, pub/sub, command queues

### 2. On-Premise Agent
- Deployed at each mining site
- Discovers and polls miners on local network
- Communicates with cloud via HTTPS
- Executes commands (reboot, pool change, etc.)
- Uses pyasic library for multi-manufacturer support

### 3. Miners
- Bitmain (Antminer S19, S21, etc.)
- MicroBT (Whatsminer M50, M60, etc.)
- Canaan (Avalon A12, A15, etc.)
- Innosilicon, Goldshell, IceRiver, and more

## Data Flow

```
Miners ─────► Agent ─────► Cloud API ─────► Database
   ▲            │              │
   │            │              ▼
   └────────────┘         Dashboard
   (commands)            (real-time)
```

### Metrics Flow
1. Agent polls miners every 60 seconds using pyasic
2. Metrics batched and sent to cloud API
3. Stored in TimescaleDB hypertable
4. Aggregated via continuous aggregates
5. Pushed to dashboard via WebSocket

### Command Flow
1. User clicks action in dashboard
2. Command queued in Redis
3. Agent polls for pending commands
4. Agent executes command via pyasic
5. Result reported back to cloud

## Multi-Tenancy

- Organization-based isolation
- Row-level security in PostgreSQL
- Separate data partitions per org
- Role-based access control (Owner, Admin, Operator, Viewer)

## Scaling

### Scaling Guidelines by Fleet Size

| Fleet Size | Agents | Backend | Database | Redis |
|------------|--------|---------|----------|-------|
| 1,000 miners | 1 | 1 instance | Single node | Single node |
| 10,000 miners | 1-2 | 2 instances | Single node | Single node |
| 50,000 miners | 5 | 4 instances + LB | Primary + replica | Cluster (3 nodes) |
| 100,000 miners | 10+ | 8 instances + LB | Primary + 2 replicas | Cluster (6 nodes) |

### Performance Optimizations

- **TimescaleDB Compression**: 10x storage reduction for metrics older than 7 days
- **Continuous Aggregates**: Pre-computed 1-hour and 1-day rollups for fast dashboard queries
- **Redis Caching**: Miner metadata cached for 5 minutes, metrics cached for 60 seconds
- **Connection Pooling**: 20 connections per backend instance by default
- **Batch Processing**: Agent sends metrics in batches of 100 miners

## Database Schema

### PostgreSQL (Configuration)

```
organizations (id, name, settings, created_at)
    └── users (id, org_id, email, role, created_at)
    └── sites (id, org_id, name, location, agent_id)
            └── miners (id, site_id, ip, mac, model, status)
    └── alert_rules (id, org_id, name, conditions, severity)
    └── notifications (id, org_id, channels, settings)
```

### TimescaleDB (Metrics)

```
miner_metrics (time, miner_id, hashrate, temp, power, fan_speed, pool_status)
    └── Hypertable with 1-day chunks
    └── Continuous aggregate: hourly_metrics
    └── Continuous aggregate: daily_metrics
```

## Security Architecture

### Authentication Flow

1. User submits credentials to `/api/v1/auth/login`
2. Backend validates against bcrypt-hashed password
3. JWT access token (15min) + refresh token (7 days) issued
4. Access token included in Authorization header for API calls
5. Refresh token used to obtain new access tokens

### Authorization Layers

- **API Gateway**: Rate limiting, request validation
- **JWT Validation**: Token signature and expiration
- **Role-Based Access**: Owner > Admin > Operator > Viewer
- **Row-Level Security**: PostgreSQL RLS policies filter by organization_id
- **Agent Authentication**: API keys with site-level scope

### Data Isolation

- All database queries filtered by `organization_id`
- WebSocket connections scoped to organization
- Redis pub/sub channels namespaced by organization
- Agent API keys bound to specific sites

## Technology Stack

| Component | Technology |
|-----------|------------|
| Backend | Python 3.11, FastAPI, SQLAlchemy 2.0 |
| Frontend | React 18, TypeScript, TanStack Query |
| Database | PostgreSQL 16, TimescaleDB |
| Cache | Redis 7 |
| Agent | Python 3.11, pyasic |
| Deployment | Docker, Kubernetes |
