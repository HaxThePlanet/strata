# Alerting System

Strata includes a comprehensive alerting system for monitoring miner health and performance.

## Overview

The alerting system continuously evaluates miner metrics against user-defined rules and triggers notifications when conditions are met.

```
Metrics → Alert Engine → Rules Evaluation → Notification Service → Channels
```

## Alert Rules

### Creating Rules

Alert rules define conditions that trigger alerts. Each rule specifies:

- **Name**: Human-readable identifier
- **Metric**: The metric to monitor (hashrate, temperature, power, etc.)
- **Condition**: Comparison operator and threshold
- **Duration**: How long the condition must persist before triggering
- **Severity**: Critical, Warning, or Info
- **Scope**: All miners, specific site, or specific miners

### Example Rules

| Rule | Condition | Duration | Severity |
|------|-----------|----------|----------|
| High Temperature | temp > 85°C | 5 min | Critical |
| Low Hashrate | hashrate < 80% of expected | 10 min | Warning |
| Offline Miner | status = offline | 2 min | Critical |
| High Power | power > 3500W | 15 min | Warning |
| Fan Failure | fan_speed = 0 | 1 min | Critical |

### Metric Types

| Metric | Unit | Description |
|--------|------|-------------|
| `hashrate` | TH/s | Current mining hashrate |
| `hashrate_percent` | % | Percentage of expected hashrate |
| `temperature` | °C | Chip/board temperature |
| `power` | W | Power consumption |
| `fan_speed` | RPM | Fan speed (0 = stopped) |
| `accepted_shares` | count | Pool accepted shares |
| `rejected_shares` | count | Pool rejected shares |
| `status` | enum | online, offline, error |

## Severity Levels

### Critical
- Immediate attention required
- Examples: Miner offline, overheating, fan failure
- Default notification: All channels, immediate

### Warning
- Attention needed soon
- Examples: Low hashrate, high power consumption
- Default notification: Email/Slack, batched every 5 minutes

### Info
- Informational alerts
- Examples: Miner rebooted, pool changed
- Default notification: Dashboard only

## Notification Channels

### Supported Channels

| Channel | Configuration | Batching |
|---------|--------------|----------|
| Email | SMTP or SendGrid/SES API | Yes (5 min) |
| Slack | Webhook URL | No |
| Discord | Webhook URL | No |
| PagerDuty | Integration key | No |
| Webhook | Custom URL | Configurable |

### Channel Configuration

```json
{
  "channels": [
    {
      "type": "slack",
      "webhook_url": "https://hooks.slack.com/services/...",
      "severities": ["critical", "warning"]
    },
    {
      "type": "email",
      "recipients": ["ops@example.com"],
      "severities": ["critical"]
    },
    {
      "type": "pagerduty",
      "integration_key": "...",
      "severities": ["critical"]
    }
  ]
}
```

## Alert Lifecycle

1. **Triggered**: Condition met, alert created
2. **Active**: Alert is ongoing, notifications sent
3. **Acknowledged**: User acknowledged, notifications paused
4. **Resolved**: Condition no longer met, auto-closed
5. **Closed**: Manually closed by user

## Alert Actions

### From Dashboard
- **Acknowledge**: Pause notifications, mark as seen
- **Close**: Manually resolve the alert
- **View Miner**: Navigate to affected miner details
- **Reboot Miner**: Quick action to reboot affected miner

### Bulk Actions
- Acknowledge all alerts for a site
- Close all resolved alerts
- Export alert history

## Best Practices

### Rule Design
- Start with higher thresholds and adjust based on false positives
- Use duration to avoid transient spikes triggering alerts
- Create separate rules for different miner models (different temp thresholds)

### Notification Strategy
- Route critical alerts to PagerDuty for on-call rotation
- Use Slack/Discord for warning alerts during business hours
- Batch info alerts to avoid notification fatigue

### Maintenance Windows
- Disable alerts during planned maintenance
- Re-enable automatically after window expires
- Track which alerts were suppressed

## API Reference

See [API Documentation](/api/v1/docs) for alert endpoints:

- `GET /api/v1/alerts` - List alerts
- `POST /api/v1/alert-rules` - Create rule
- `PATCH /api/v1/alerts/{id}/acknowledge` - Acknowledge alert
- `POST /api/v1/alerts/{id}/close` - Close alert

## Related Documentation

- [Multi-Tenancy](multi-tenancy.md) - Alert rules per organization
- [Fleet Operations](fleet-operations.md) - Bulk alert actions
- [Architecture Overview](../architecture/overview.md) - System context
