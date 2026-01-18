# Strata Roadmap

This document outlines the development roadmap for Strata.

## Current Status: v0.1.0

The initial release includes core functionality for miner discovery, monitoring, alerting, and fleet management. See [CHANGELOG.md](CHANGELOG.md) for details.

---

## Short-Term (v0.2.0)

Target: Complete core feature gaps and improve reliability.

### WebSocket Improvements
- [ ] Per-client channel subscriptions (subscribe to specific miners/sites)
- [ ] Connection reconnection with exponential backoff
- [ ] Message batching for high-frequency updates

### Notification System
- [ ] Email integration via SendGrid/AWS SES
- [ ] SMS notifications via Twilio
- [ ] Notification preferences per user
- [ ] Alert escalation chains

### Performance
- [ ] Metrics caching layer with Redis
- [ ] Dashboard query optimization
- [ ] Lazy loading for large miner lists

### API Enhancements
- [ ] Rate limiting per organization
- [ ] API versioning headers
- [ ] Bulk operations endpoints

---

## Mid-Term (v0.3.0 - v0.5.0)

Target: Enterprise features and operational improvements.

### Data Management
- [ ] Configurable metrics retention policies
- [ ] Data export (CSV, JSON, Parquet)
- [ ] Automated data archival to cold storage
- [ ] Backup and restore procedures

### Advanced Alerting
- [ ] Alert correlation and deduplication
- [ ] Maintenance windows (alert suppression)
- [ ] SLA tracking and reporting
- [ ] Custom alert rule scripting

### Power Management
- [ ] Scheduled power curtailment
- [ ] Demand response integration
- [ ] Power cost optimization
- [ ] Grid signal integration

### Security & Compliance
- [ ] Comprehensive audit logging
- [ ] SSO integration (SAML, OIDC)
- [ ] Two-factor authentication
- [ ] API key management with scopes
- [ ] SOC 2 compliance preparation

### Fleet Operations
- [ ] Firmware update management
- [ ] Configuration templates
- [ ] Scheduled maintenance tasks
- [ ] Pool rotation automation

---

## Long-Term (v1.0.0+)

Target: Scale, intelligence, and platform expansion.

### Infrastructure
- [ ] Kubernetes deployment with Helm charts
- [ ] Multi-region support
- [ ] Horizontal auto-scaling
- [ ] High availability (HA) configuration

### Machine Learning
- [ ] Anomaly detection for miner health
- [ ] Predictive maintenance alerts
- [ ] Hashrate optimization recommendations
- [ ] Power efficiency analysis

### Mobile
- [ ] iOS application
- [ ] Android application
- [ ] Push notifications
- [ ] Quick actions (reboot, power mode)

### Integrations
- [ ] Pool API integrations (hashrate verification)
- [ ] Accounting software integration
- [ ] Energy management systems
- [ ] Custom firmware update channels

### Platform
- [ ] White-label support
- [ ] Plugin/extension system
- [ ] Public API marketplace
- [ ] Multi-language support (i18n)

---

## Contributing

Have ideas for the roadmap? Open an issue with the `enhancement` label or join our community discussions.

See [CONTRIBUTING.md](CONTRIBUTING.md) for how to get involved.

---

## Version History

| Version | Status | Target |
|---------|--------|--------|
| v0.1.0 | Released | Initial release |
| v0.2.0 | In Development | Core improvements |
| v0.3.0 | Planned | Enterprise features |
| v1.0.0 | Future | Production ready |
