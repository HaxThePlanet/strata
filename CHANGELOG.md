# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

#### Frontend - Dashboard UI Update
- **8-Card Dashboard Layout**: Redesigned dashboard with 2 rows of 4 stat cards for key metrics
- **Expanded Sidebar Navigation**: 19 navigation items organized into logical sections (Overview, Fleet, Operations, Analytics, Configuration, Support)
- **Action Buttons**: "Add Miner" and "Add Client" buttons in the sidebar for quick access
- **SUPPORT Section**: New navigation section with Guides and Supported Miners pages
- **InfoTooltip Component**: Hover tooltips on stat cards explaining each metric
- **Green Chart Color Scheme**: Updated charts to use green color palette matching mining dashboard aesthetics
- **Pool Distribution Bar Chart**: Visual breakdown of hashrate distribution across mining pools
- **Placeholder Pages**: Scaffold pages for all new navigation items (Clients, Pools, Workers, Logs, Energy, Earnings, Alerts Config, Firmware, Settings, Guides, Supported Miners)
- **Active Navigation State**: Left-border highlight for currently active navigation item
- **Dark Glass-Morphism Theme**: Modern dark theme with backdrop blur effects throughout the UI

### Planned
- Metrics caching layer for real-time dashboard performance
- Per-client WebSocket channel subscriptions
- Email notification integration (SendGrid/SES)

## [0.1.0] - 2025-01-17

Initial release of Strata.

### Added

#### Backend
- **FastAPI Backend**: RESTful API with automatic OpenAPI documentation
- **JWT Authentication**: Secure token-based authentication with refresh tokens
- **Multi-Tenancy**: Organization-based data isolation with row-level security
- **TimescaleDB Integration**: Time-series metrics storage with hypertables
- **Redis Integration**: Caching, pub/sub messaging, and command queues
- **Celery Workers**: Background task processing for async operations
- **WebSocket Support**: Real-time metrics and alerts streaming
- **Alert System**: Rule-based alerting with severity levels (critical, warning, info)
- **Notification Service**: Discord, Slack, PagerDuty, and webhook integrations

#### Frontend
- **React 18 Dashboard**: Modern SPA with TypeScript
- **TanStack Query**: Server state management with caching
- **Zustand**: Client-side state management
- **Tailwind CSS**: Utility-first styling
- **Dashboard Pages**:
  - Real-time fleet overview with metrics aggregation
  - Individual miner detail views
  - Site management and organization
  - Alert configuration and history
  - User management with role-based access

#### Agent
- **Network Scanning**: Automatic discovery of miners on configured subnets
- **CGMiner Protocol**: Support for Bitmain Antminer devices
- **BTMiner Protocol**: Support for MicroBT Whatsminer devices
- **Metrics Collection**: Hashrate, temperature, power, fan speed, pool status
- **Command Execution**: Reboot, pool switching, power mode changes
- **pyasic Integration**: Multi-manufacturer support via pyasic library

#### Simulator
- **Multi-Protocol Simulation**: CGMiner and BTMiner protocol simulation
- **Fleet Testing**: Simulate up to 10,000 miners for load testing
- **Power Modes**: Normal, low-power, and turbo mode simulation
- **Realistic Metrics**: Temperature variance, hashrate fluctuation

#### Infrastructure
- **Docker Compose**: Complete local development environment
- **Multi-Database Setup**: PostgreSQL for config, TimescaleDB for metrics
- **Service Containers**: Backend, frontend, agent, Redis, databases

### Supported Hardware
- Bitmain Antminer S19 series (S19, S19 Pro, S19j Pro, S19 XP, S19 Hydro)
- Bitmain Antminer S21 series (S21, S21 Pro)
- Bitmain Antminer T series (T19, T21)
- Bitmain Antminer ASIC variants (L7, K7, D7, KA3, KS3)
- MicroBT Whatsminer M30 series (M30S, M30S+, M30S++)
- MicroBT Whatsminer M50 series (M50, M50S, M50S++)
- MicroBT Whatsminer M60 series (M60, M60S)
- Canaan Avalon series (A10, A11, A12, A15)
- Custom firmware: BraiinsOS/BOS+, Vnish, LuxOS, ePIC

[Unreleased]: https://github.com/your-org/strata/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/your-org/strata/releases/tag/v0.1.0
