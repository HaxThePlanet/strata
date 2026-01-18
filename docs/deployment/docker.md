# Docker Deployment Guide

## Prerequisites

- Docker 24.0+
- Docker Compose 2.0+
- 8GB RAM minimum
- 50GB disk space

## Quick Start

```bash
# Clone the repository
git clone https://github.com/your-org/strata.git
cd strata

# Start all services
docker compose up -d

# Check status
docker compose ps

# View logs
docker compose logs -f
```

## Services

| Service | Port | Description |
|---------|------|-------------|
| frontend | 3000 | React web application |
| backend | 8000 | FastAPI REST API |
| postgres | 5432 | PostgreSQL database |
| timescale | 5433 | TimescaleDB metrics |
| redis | 6379 | Cache and pub/sub |

## Configuration

### Environment Variables

Create a `.env` file in the project root:

```bash
# Database
POSTGRES_USER=strata
POSTGRES_PASSWORD=secure-password-here
POSTGRES_DB=strata

# TimescaleDB
TIMESCALE_USER=strata
TIMESCALE_PASSWORD=secure-password-here
TIMESCALE_DB=strata_metrics

# Redis
REDIS_PASSWORD=secure-password-here

# Backend
SECRET_KEY=generate-with-openssl-rand-hex-32
DEBUG=false
ALLOWED_ORIGINS=https://your-domain.com

# Frontend
VITE_API_URL=https://api.your-domain.com
```

### Production Configuration

For production, update `docker-compose.yml`:

```yaml
services:
  backend:
    environment:
      - DEBUG=false
      - SECRET_KEY=${SECRET_KEY}
    deploy:
      replicas: 2
      resources:
        limits:
          cpus: '2'
          memory: 4G

  frontend:
    deploy:
      replicas: 2
```

## Database Initialization

The database is automatically initialized on first run. To manually run migrations:

```bash
# Enter backend container
docker compose exec backend bash

# Run migrations
alembic upgrade head

# Create initial admin user
python -c "
from app.core.database import engine
from app.models import *
# Create user...
"
```

## Scaling

### Horizontal Scaling

```bash
# Scale backend to 4 instances
docker compose up -d --scale backend=4

# Scale frontend
docker compose up -d --scale frontend=2
```

### Load Balancer

Add nginx or traefik as a load balancer:

```yaml
services:
  traefik:
    image: traefik:v2.10
    command:
      - "--api.insecure=true"
      - "--providers.docker=true"
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - /var/run/docker.sock:/var/run/docker.sock

  backend:
    labels:
      - "traefik.http.routers.api.rule=PathPrefix(`/api`)"
```

## Backup

### Database Backup

```bash
# Backup PostgreSQL
docker compose exec postgres pg_dump -U strata strata > backup.sql

# Backup TimescaleDB
docker compose exec timescale pg_dump -U strata strata_metrics > metrics_backup.sql
```

### Restore

```bash
# Restore PostgreSQL
cat backup.sql | docker compose exec -T postgres psql -U strata strata

# Restore TimescaleDB
cat metrics_backup.sql | docker compose exec -T timescale psql -U strata strata_metrics
```

## Monitoring

### Health Checks

```bash
# Check all services
docker compose ps

# Backend health
curl http://localhost:8000/health

# Database health
docker compose exec postgres pg_isready -U strata
```

### Logs

```bash
# All services
docker compose logs -f

# Specific service
docker compose logs -f backend

# Last 100 lines
docker compose logs --tail=100 backend
```

## Troubleshooting

### Database Connection Issues

```bash
# Check database is running
docker compose exec postgres pg_isready

# Check connection from backend
docker compose exec backend python -c "
from app.core.database import engine
import asyncio
async def test():
    async with engine.connect() as conn:
        print('Connected!')
asyncio.run(test())
"
```

### Redis Connection Issues

```bash
# Check Redis
docker compose exec redis redis-cli ping
```

### Out of Memory

```bash
# Check memory usage
docker stats

# Increase limits in docker-compose.yml
deploy:
  resources:
    limits:
      memory: 8G
```

## Updating

```bash
# Pull latest images
docker compose pull

# Recreate containers
docker compose up -d

# Run migrations
docker compose exec backend alembic upgrade head
```
