# Multi-Tenancy

Strata supports multi-tenant deployments where multiple organizations share the same infrastructure while maintaining complete data isolation.

## Overview

Multi-tenancy is implemented through:
- **Organization-based isolation**: All data belongs to an organization
- **Row-level security**: PostgreSQL RLS enforces isolation at the database level
- **Role-based access control**: Fine-grained permissions within organizations

## Organizations

### Structure

```
Organization
├── Users (with roles)
├── Sites
│   └── Miners
├── Alert Rules
├── Notification Channels
└── Settings
```

### Organization Settings

| Setting | Description | Default |
|---------|-------------|---------|
| `timezone` | Display timezone | UTC |
| `temperature_unit` | Celsius or Fahrenheit | Celsius |
| `hashrate_unit` | TH/s, PH/s, EH/s | TH/s |
| `retention_days` | Metrics retention period | 90 |
| `max_miners` | Miner limit (plan-based) | 1000 |

## Roles and Permissions

### Role Hierarchy

| Role | Description |
|------|-------------|
| **Owner** | Full access, billing, org settings |
| **Admin** | User management, all operations |
| **Operator** | Miner operations, alerts |
| **Viewer** | Read-only dashboard access |

### Permission Matrix

| Permission | Owner | Admin | Operator | Viewer |
|------------|:-----:|:-----:|:--------:|:------:|
| View dashboard | Yes | Yes | Yes | Yes |
| View miner details | Yes | Yes | Yes | Yes |
| Execute commands | Yes | Yes | Yes | No |
| Manage alert rules | Yes | Yes | Yes | No |
| Create/edit sites | Yes | Yes | No | No |
| Manage users | Yes | Yes | No | No |
| Organization settings | Yes | No | No | No |
| Billing | Yes | No | No | No |
| Delete organization | Yes | No | No | No |

### API Key Scopes

Agent API keys have limited scopes:

| Scope | Permissions |
|-------|-------------|
| `site:read` | Read miners for assigned site |
| `site:write` | Register new miners, update status |
| `metrics:write` | Submit metrics data |
| `commands:read` | Poll for pending commands |
| `commands:write` | Report command results |

## Data Isolation

### Database Level

PostgreSQL Row-Level Security (RLS) policies automatically filter queries:

```sql
-- Example RLS policy
CREATE POLICY org_isolation ON miners
  FOR ALL
  USING (site_id IN (
    SELECT id FROM sites WHERE organization_id = current_setting('app.organization_id')::uuid
  ));
```

### Application Level

- All API endpoints require authentication
- User's organization_id extracted from JWT
- Database session configured with organization context
- Queries automatically filtered by RLS

### WebSocket Level

- Connections authenticated with JWT
- Subscriptions scoped to organization
- Redis pub/sub channels namespaced: `org:{org_id}:metrics`

## User Management

### Inviting Users

1. Admin creates invitation with role assignment
2. Invitation email sent with signup link
3. User creates account and joins organization
4. User inherits invited role

### User Actions

| Action | Who Can Perform |
|--------|-----------------|
| Invite user | Owner, Admin |
| Change user role | Owner, Admin |
| Remove user | Owner, Admin |
| Transfer ownership | Owner only |
| Leave organization | Any user (except sole owner) |

## Site Assignment

Sites group miners by physical location. Users can optionally be restricted to specific sites:

```json
{
  "user_id": "...",
  "role": "operator",
  "site_restrictions": ["site-1", "site-2"]
}
```

When site restrictions are set:
- User only sees miners from assigned sites
- Commands can only target assigned sites
- Alerts filtered to assigned sites

## Audit Logging

All organization actions are logged:

| Event | Details Captured |
|-------|-----------------|
| User login | IP, user agent, success/failure |
| Role change | Who changed, old role, new role |
| Miner command | Command type, target, result |
| Alert rule change | Before/after configuration |
| Settings change | Which setting, old/new value |

## API Reference

See [API Documentation](/api/v1/docs) for organization endpoints:

- `GET /api/v1/organizations/current` - Current org details
- `GET /api/v1/users` - List organization users
- `POST /api/v1/users/invite` - Invite new user
- `PATCH /api/v1/users/{id}/role` - Change user role

## Related Documentation

- [Alerting](alerting.md) - Alerts per organization
- [Fleet Operations](fleet-operations.md) - Operations within org context
- [API Authentication](../api/authentication.md) - JWT and API keys
