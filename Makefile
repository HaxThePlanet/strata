.PHONY: help dev prod down logs clean migrate test lint format

# Default target
help:
	@echo "Strata Development Commands"
	@echo ""
	@echo "  make dev        - Start development environment"
	@echo "  make prod       - Start production environment"
	@echo "  make down       - Stop all containers"
	@echo "  make logs       - View container logs"
	@echo "  make clean      - Remove all containers and volumes"
	@echo "  make migrate    - Run database migrations"
	@echo "  make test       - Run tests"
	@echo "  make lint       - Run linters"
	@echo "  make format     - Format code"
	@echo ""

# Development environment
dev:
	docker-compose -f docker-compose.yml -f docker-compose.dev.yml up --build

# Production environment
prod:
	docker-compose up --build -d

# Stop all containers
down:
	docker-compose down

# View logs
logs:
	docker-compose logs -f

# Clean everything
clean:
	docker-compose down -v --remove-orphans
	docker system prune -f

# Run database migrations
migrate:
	docker-compose exec backend alembic upgrade head

# Create new migration
migration:
	@read -p "Migration message: " msg; \
	docker-compose exec backend alembic revision --autogenerate -m "$$msg"

# Run tests
test:
	docker-compose exec backend pytest -v
	cd frontend && npm test

# Backend tests only
test-backend:
	docker-compose exec backend pytest -v

# Frontend tests only
test-frontend:
	cd frontend && npm test

# Lint code
lint:
	docker-compose exec backend ruff check .
	cd frontend && npm run lint

# Format code
format:
	docker-compose exec backend ruff format .
	cd frontend && npm run format

# Build all images
build:
	docker-compose build

# Start only infrastructure (databases, redis)
infra:
	docker-compose up -d postgres timescaledb redis

# Generate API types for frontend
generate-types:
	docker-compose exec backend python -m scripts.generate_openapi
	cd frontend && npm run generate-api-types

# Shell into backend container
shell-backend:
	docker-compose exec backend /bin/bash

# Shell into frontend container
shell-frontend:
	docker-compose exec frontend /bin/sh

# View backend logs
logs-backend:
	docker-compose logs -f backend celery-worker celery-beat

# View frontend logs
logs-frontend:
	docker-compose logs -f frontend

# Restart backend services
restart-backend:
	docker-compose restart backend celery-worker celery-beat

# Database shell
db-shell:
	docker-compose exec postgres psql -U strata -d strata

# Redis shell
redis-shell:
	docker-compose exec redis redis-cli -a $${REDIS_PASSWORD:-redis_secret}
