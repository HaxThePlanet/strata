# TODO

Development backlog and known issues for Strata.

## Code TODOs

Items identified in the codebase that need implementation:

### High Priority

- [ ] **Metrics cache implementation** - `backend/app/api/v1/miners.py:173`
  - Get current metrics from Redis cache instead of querying TimescaleDB on every request
  - Improves dashboard latency for real-time views

- [ ] **Per-client WebSocket subscriptions** - `backend/app/api/v1/websocket.py:121`
  - Allow clients to subscribe to specific channels (miner:{id}, site:{id}, alerts, commands)
  - Reduces bandwidth by only sending relevant updates

- [ ] **Email notification sending** - `backend/app/services/notification_service.py:71`
  - Integrate with SendGrid or AWS SES for email delivery
  - Add email templates for different alert severities

### Medium Priority

- [ ] **Rate limiting** - API rate limiting per organization/user
  - Prevent abuse and ensure fair resource usage
  - Configure limits via environment variables

- [ ] **API versioning** - Add version headers and deprecation warnings
  - Support multiple API versions simultaneously
  - Clear migration path for breaking changes

- [ ] **Bulk operations UI** - Frontend support for bulk miner actions
  - Select multiple miners and apply actions
  - Progress tracking for long-running operations

### Low Priority

- [ ] **Test coverage** - Increase test coverage to 80%+
  - Backend API endpoint tests
  - Frontend component tests
  - Agent protocol adapter tests
  - Integration tests with simulator

---

## Feature Backlog

### Backend
- [ ] Implement refresh token rotation
- [ ] Add request ID tracing across services
- [ ] Database connection pooling optimization
- [ ] GraphQL API (experimental)

### Frontend
- [x] Dark mode theme *(Implemented with dark glass-morphism design)*
- [x] Dashboard layout customization *(8-card layout with 2 rows of 4 cards)*
- [x] WorkerCard component *(Advanced miner card with metrics grid, hashboard viz, quick actions)*
- [x] Expanded sidebar navigation *(19-item navigation with organized sections)*
- [x] InfoTooltip component *(Hover explanations for dashboard stats)*
- [x] Pool distribution chart *(Bar chart visualization)*
- [x] Active navigation state *(Left-border highlight for current page)*
- [ ] Export dashboard as PDF
- [ ] Keyboard shortcuts

### Agent
- [ ] Protocol auto-detection
- [ ] Local caching for offline resilience
- [ ] Compressed metric transmission
- [ ] Agent health reporting

### Infrastructure
- [ ] Prometheus metrics endpoint
- [ ] Structured logging with correlation IDs
- [ ] Database migration automation
- [ ] CI/CD pipeline templates

---

## Known Issues

- WebSocket reconnection can be slow under high load
- Large miner lists (5000+) cause frontend performance degradation
- Alert history pagination missing on mobile view

---

## Contributing

Pick an item from this list and open a PR! See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

When working on a TODO:
1. Create a branch: `feature/short-description`
2. Reference the TODO in your commit message
3. Remove the TODO comment from code when complete
4. Update this file to mark as complete or remove
