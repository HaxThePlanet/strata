# Strata Backend

FastAPI-based REST API for the Strata mining management platform.

## Technology Stack

- **Framework**: FastAPI
- **Database**: PostgreSQL (config) + TimescaleDB (metrics)
- **Cache/Queue**: Redis
- **ORM**: SQLAlchemy 2.0 (async)
- **Background Tasks**: Celery
- **Auth**: JWT tokens

## Development Setup

### Prerequisites

- Python 3.11+
- PostgreSQL 16+
- TimescaleDB
- Redis 7+

### Local Development

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate

# Install dependencies
pip install -e ".[dev]"

# Set environment variables
export DATABASE_URL="postgresql+asyncpg://user:pass@localhost/strata"
export TIMESCALE_URL="postgresql://user:pass@localhost:5433/metrics"
export REDIS_URL="redis://localhost:6379/0"
export SECRET_KEY="dev-secret-key"

# Run migrations
alembic upgrade head

# Start development server
uvicorn app.main:app --reload
```

### Using Docker

```bash
# From project root
docker-compose up postgres timescaledb redis
make dev
```

## Project Structure

```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI application
│   ├── config.py            # Configuration settings
│   ├── api/
│   │   ├── deps.py          # Dependency injection
│   │   └── v1/
│   │       ├── auth.py      # Authentication endpoints
│   │       ├── users.py     # User management
│   │       ├── organizations.py
│   │       ├── sites.py     # Site management
│   │       ├── agents.py    # Agent management
│   │       ├── miners.py    # Miner CRUD & commands
│   │       ├── metrics.py   # Metrics ingestion/query
│   │       ├── alerts.py    # Alerts & rules
│   │       ├── commands.py  # Command queue
│   │       ├── pools.py     # Pool templates
│   │       └── websocket.py # Real-time updates
│   ├── core/
│   │   ├── database.py      # SQLAlchemy async setup
│   │   ├── timescale.py     # TimescaleDB client
│   │   ├── redis.py         # Redis client
│   │   └── security.py      # JWT, passwords
│   ├── models/              # SQLAlchemy ORM models
│   │   ├── organization.py
│   │   ├── user.py
│   │   ├── site.py
│   │   ├── agent.py
│   │   ├── miner.py
│   │   ├── alert.py
│   │   ├── command.py
│   │   └── pool.py
│   ├── schemas/             # Pydantic schemas
│   │   └── *.py
│   ├── services/            # Business logic
│   │   ├── alert_service.py
│   │   └── notification_service.py
│   └── workers/             # Celery tasks
│       ├── celery_app.py
│       └── tasks.py
├── alembic/                 # Database migrations
│   └── versions/
├── tests/
├── pyproject.toml
└── Dockerfile
```

## API Endpoints

### Authentication

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/login` | Login, get JWT tokens |
| POST | `/api/v1/auth/refresh` | Refresh access token |
| POST | `/api/v1/auth/register` | Register new user |
| GET | `/api/v1/auth/me` | Get current user |

### Miners

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/miners` | List miners (paginated) |
| GET | `/api/v1/miners/{id}` | Get miner details |
| POST | `/api/v1/miners/{id}/reboot` | Reboot miner |
| POST | `/api/v1/miners/bulk/action` | Bulk actions |

### Metrics

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/metrics/dashboard` | Dashboard data |
| GET | `/api/v1/metrics/fleet/summary` | Fleet summary |
| POST | `/api/v1/metrics/ingest` | Ingest metrics (agent) |
| POST | `/api/v1/metrics/query` | Query historical data |

### Alerts

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/alerts` | List alerts |
| POST | `/api/v1/alerts/{id}/acknowledge` | Acknowledge alert |
| POST | `/api/v1/alerts/{id}/resolve` | Resolve alert |
| GET | `/api/v1/alerts/rules` | List alert rules |
| POST | `/api/v1/alerts/rules` | Create alert rule |

### Sites

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/sites` | List sites |
| POST | `/api/v1/sites` | Create site |
| GET | `/api/v1/sites/{id}` | Get site details |
| GET | `/api/v1/sites/{id}/summary` | Get site metrics |

### Agents

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/agents/register` | Register new agent |
| POST | `/api/v1/agents/heartbeat` | Agent heartbeat |
| GET | `/api/v1/agents/{id}/commands` | Get pending commands |
| POST | `/api/v1/agents/{id}/commands/{cmd}/result` | Report result |

## Database Schema

### PostgreSQL (Configuration)

- `organizations` - Multi-tenant organizations
- `users` - User accounts and roles
- `sites` - Physical mining locations
- `agents` - On-premise agents
- `miners` - Miner devices
- `miner_groups` - Logical grouping
- `pools` - Pool templates
- `alert_rules` - Alert configurations
- `alerts` - Active/historical alerts
- `commands` - Command queue

### TimescaleDB (Metrics)

- `miner_metrics` - Time-series metrics (hypertable)
  - Partitioned by time
  - Compressed after 7 days
  - Continuous aggregates for dashboards

## Background Tasks (Celery)

- `check_agent_heartbeats` - Monitor agent connectivity
- `check_offline_miners` - Detect offline miners
- `evaluate_alert_rules` - Process alert conditions
- `cleanup_old_metrics` - Data retention

## Authentication

JWT-based authentication with:
- Access token (15 min expiry)
- Refresh token (7 day expiry)
- Role-based permissions (admin, operator, viewer)

## Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `DATABASE_URL` | PostgreSQL connection | Yes |
| `TIMESCALE_URL` | TimescaleDB connection | Yes |
| `REDIS_URL` | Redis connection | Yes |
| `SECRET_KEY` | JWT signing key | Yes |
| `CORS_ORIGINS` | Allowed CORS origins | No |
| `DEBUG` | Enable debug mode | No |
| `DISCORD_WEBHOOK_URL` | Discord notifications | No |
| `TELEGRAM_BOT_TOKEN` | Telegram bot token | No |

## Testing

```bash
# Run all tests
pytest

# With coverage
pytest --cov=app --cov-report=html

# Specific test file
pytest tests/test_miners.py -v
```

## Migrations

```bash
# Create new migration
alembic revision --autogenerate -m "description"

# Run migrations
alembic upgrade head

# Rollback
alembic downgrade -1
```

## API Documentation

When running, documentation is available at:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- OpenAPI JSON: http://localhost:8000/openapi.json
