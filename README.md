# Strata

A cloud-based SaaS platform for managing large-scale ASIC mining operations (100,000+ miners). Built with Python/FastAPI backend, React frontend, and on-premise agents.

**Version:** 0.1.0 | [Changelog](CHANGELOG.md) | [Roadmap](ROADMAP.md) | [TODO](TODO.md)

## Features

- **Real-Time Monitoring**: Hashrate, temperature, power, and status tracking
- **Fleet Management**: Bulk operations, grouping, and filtering
- **Multi-Manufacturer Support**: Bitmain, MicroBT, Canaan, and more
- **Alerting System**: Customizable rules with multi-channel notifications
- **Multi-Tenancy**: Organization-based isolation with role-based access
- **Power Management**: Curtailment scheduling and demand response
- **Modern Dashboard UI**: 8-card stat layout with expanded 19-item sidebar navigation, dark glass-morphism theme, and pool distribution charts

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     CLOUD INFRASTRUCTURE                        │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐  │
│  │   Frontend   │  │   Backend    │  │   Databases          │  │
│  │   (React)    │  │   (FastAPI)  │  │   (PostgreSQL/TSDB)  │  │
│  └──────────────┘  └──────────────┘  └──────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                            ▲
                            │ HTTPS
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                    ON-PREMISE AGENT                             │
│  ┌─────────────┐  ┌─────────────┐  ┌──────────────────────┐    │
│  │  Scanner    │  │  Poller     │  │  Command Executor    │    │
│  └─────────────┘  └─────────────┘  └──────────────────────┘    │
└─────────────────────────────────────────────────────────────────┘
                            ▲
                            │ CGMiner/BTMiner API
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐             │
│  │ Antminer    │  │ Whatsminer  │  │ Avalon      │  ...        │
│  └─────────────┘  └─────────────┘  └─────────────┘             │
└─────────────────────────────────────────────────────────────────┘
```

## Quick Start

### Prerequisites

- Docker 24.0+
- Docker Compose 2.0+

### Running with Docker

```bash
# Clone the repository
git clone https://github.com/your-org/strata.git
cd strata

# Start all services
docker compose up -d

# Access the dashboard
open http://localhost:3000
```

### Development Setup

#### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -e ".[dev]"

# Run migrations
alembic upgrade head

# Start server
uvicorn app.main:app --reload
```

#### Frontend

```bash
cd frontend
npm install
npm run dev
```

#### Agent

```bash
cd agent
python -m venv venv
source venv/bin/activate
pip install -e ".[dev]"

# Configure
export AGENT_API_KEY=your-api-key
export AGENT_CLOUD_URL=http://localhost:8000
export AGENT_SCAN_SUBNETS='["192.168.1.0/24"]'

# Run
python -m agent.main
```

## Project Structure

```
strata/
├── backend/                 # FastAPI backend
│   ├── app/
│   │   ├── api/v1/         # API endpoints
│   │   ├── core/           # Database, security, redis
│   │   ├── models/         # SQLAlchemy models
│   │   ├── schemas/        # Pydantic schemas
│   │   └── services/       # Business logic
│   ├── alembic/            # Database migrations
│   └── tests/
├── agent/                   # On-premise agent
│   ├── agent/
│   │   ├── protocols/      # Miner protocol adapters
│   │   ├── scanner.py      # Network discovery
│   │   ├── poller.py       # Metrics collection
│   │   └── commander.py    # Command execution
│   └── tests/
├── frontend/                # React dashboard
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── api/
│   │   └── store/
│   └── tests/
├── docs/                    # Documentation
└── docker-compose.yml
```

## Supported Miners

### Bitmain (CGMiner API)
- Antminer S19, S19 Pro, S19j Pro, S19 XP, S19 Hydro
- Antminer S21, S21 Pro
- Antminer T19, T21
- Antminer L7, K7, D7, KA3, KS3

### MicroBT (BTMiner API)
- Whatsminer M30S, M30S+, M30S++
- Whatsminer M50, M50S, M50S++
- Whatsminer M60, M60S

### Canaan (Avalon API)
- Avalon A10, A11, A12
- Avalon A15

### Custom Firmware
- BraiinsOS/BOS+
- Vnish
- LuxOS
- ePIC

## API Documentation

Interactive API documentation is available at:
- Swagger UI: http://localhost:8000/api/v1/docs
- ReDoc: http://localhost:8000/api/v1/redoc

## Configuration

### Environment Variables

See `.env.example` for all configuration options.

Key settings:

| Variable | Description | Default |
|----------|-------------|---------|
| `SECRET_KEY` | JWT signing key | (required) |
| `POSTGRES_HOST` | PostgreSQL host | localhost |
| `REDIS_HOST` | Redis host | localhost |
| `DEBUG` | Enable debug mode | false |

### Agent Configuration

| Variable | Description | Default |
|----------|-------------|---------|
| `AGENT_API_KEY` | API key for cloud auth | (required) |
| `AGENT_CLOUD_URL` | Cloud API URL | https://api.strata.example.com |
| `AGENT_SCAN_SUBNETS` | Subnets to scan | [] |
| `AGENT_POLL_INTERVAL` | Polling interval (sec) | 60 |

## Documentation

### Architecture & Guides
- [Architecture Overview](docs/architecture/overview.md)
- [Agent Installation](docs/agent/installation.md)
- [API Authentication](docs/api/authentication.md)
- [Docker Deployment](docs/deployment/docker.md)

### Features
- [Alerting System](docs/features/alerting.md)
- [Multi-Tenancy](docs/features/multi-tenancy.md)
- [Fleet Operations](docs/features/fleet-operations.md)

### Protocols
- [CGMiner Protocol](docs/agent/protocols/cgminer.md)
- [BTMiner Protocol](docs/agent/protocols/btminer.md)

### Planning
- [Changelog](CHANGELOG.md) - Release history
- [Roadmap](ROADMAP.md) - Development plans
- [TODO](TODO.md) - Backlog items

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests: `pytest`
5. Submit a pull request

## License

MIT License - see LICENSE file for details.
