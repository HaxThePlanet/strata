# Fleet Operations

Fleet operations enable managing large numbers of miners efficiently through bulk actions, grouping, and filtering.

## Overview

Strata is designed for fleets of 100,000+ miners. Fleet operations provide:

- **Bulk Actions**: Execute commands on many miners simultaneously
- **Grouping**: Organize miners by site, model, status, or custom tags
- **Filtering**: Find miners matching specific criteria
- **Scheduling**: Plan operations for optimal timing

## Bulk Operations

### Supported Actions

| Action | Description | Parameters |
|--------|-------------|------------|
| Reboot | Restart miners | delay (staggered) |
| Power Mode | Change power profile | mode (normal, low, turbo) |
| Pool Switch | Change mining pool | pool URL, worker, password |
| Firmware Update | Update miner firmware | version, URL |
| Configuration | Apply config template | template ID |

### Execution Modes

#### Immediate
Execute on all selected miners as fast as possible.
- Use for urgent issues
- May cause network/pool spikes

#### Staggered
Execute with delay between miners.
- Configurable delay (1-60 seconds)
- Reduces load on agents and pools
- Recommended for large batches

#### Scheduled
Execute at a specific time.
- Set date/time for execution
- Useful for maintenance windows
- Can be cancelled before execution

### Progress Tracking

Bulk operations show real-time progress:

```
Operation: Reboot 500 miners
Status: In Progress
├── Completed: 342 (68%)
├── In Progress: 23 (5%)
├── Pending: 120 (24%)
└── Failed: 15 (3%)

Failed miners:
- 192.168.1.45: Connection timeout
- 192.168.1.67: Authentication failed
```

## Grouping

### Automatic Groups

The platform automatically groups miners by:

| Group Type | Examples |
|------------|----------|
| Site | "Warehouse A", "Datacenter 1" |
| Model | "Antminer S19 Pro", "M50S" |
| Status | Online, Offline, Error |
| Manufacturer | Bitmain, MicroBT, Canaan |
| Firmware | Stock, BraiinsOS, Vnish |

### Custom Tags

Add custom tags to miners for flexible grouping:

```json
{
  "miner_id": "...",
  "tags": ["rack-5", "phase-1-deployment", "high-priority"]
}
```

Use tags to:
- Track deployment phases
- Mark miners for maintenance
- Group by physical location (row, rack)
- Identify special configurations

### Smart Groups

Create dynamic groups based on conditions:

```json
{
  "name": "Underperforming",
  "conditions": [
    {"metric": "hashrate_percent", "operator": "<", "value": 90},
    {"metric": "status", "operator": "=", "value": "online"}
  ]
}
```

Smart groups update automatically as miner metrics change.

## Filtering

### Filter Syntax

Use filters to find miners:

| Filter | Example | Description |
|--------|---------|-------------|
| Status | `status:online` | By current status |
| Model | `model:"S19 Pro"` | By miner model |
| Site | `site:"Warehouse A"` | By site name |
| IP Range | `ip:192.168.1.*` | By IP address pattern |
| Tag | `tag:maintenance` | By custom tag |
| Hashrate | `hashrate:>100` | By metric value |
| Temperature | `temp:<80` | By metric value |

### Combined Filters

Combine filters with AND/OR:

```
status:online AND model:"S19 Pro" AND temp:>75
```

```
(site:"DC1" OR site:"DC2") AND status:offline
```

### Saved Filters

Save frequently used filters for quick access:

```json
{
  "name": "Hot miners in DC1",
  "filter": "site:DC1 AND temp:>80 AND status:online"
}
```

## Dashboard Views

### Fleet Overview

Aggregated view of entire fleet:

- Total hashrate (actual vs expected)
- Miners by status (online/offline/error)
- Temperature distribution
- Power consumption

### Site View

Per-site breakdown:

- Site-level aggregates
- Miner list with key metrics
- Recent alerts for site
- Agent status

### Miner Detail

Individual miner view:

- Real-time metrics
- Historical charts
- Pool status
- Command history
- Alert history

## API Reference

### Bulk Operations

```http
POST /api/v1/operations/bulk
Content-Type: application/json

{
  "action": "reboot",
  "target": {
    "filter": "site:DC1 AND status:online"
  },
  "options": {
    "mode": "staggered",
    "delay_seconds": 5
  }
}
```

### Response

```json
{
  "operation_id": "op-123",
  "status": "in_progress",
  "total": 500,
  "completed": 0,
  "failed": 0
}
```

### Check Progress

```http
GET /api/v1/operations/op-123
```

## Best Practices

### Large Fleet Operations

1. **Test on small group first**: Run on 10 miners before fleet-wide
2. **Use staggered execution**: Prevents overwhelming agents
3. **Schedule during low-activity periods**: Minimize production impact
4. **Monitor progress**: Watch for high failure rates

### Grouping Strategy

1. **Use sites for physical locations**: Matches agent deployment
2. **Use tags for logical groupings**: Deployment phases, priorities
3. **Create smart groups for monitoring**: Underperformers, hot miners
4. **Keep tag names consistent**: Establish naming conventions

### Filter Performance

1. **Index frequently filtered fields**: Status, site, model
2. **Avoid complex OR chains**: Split into multiple queries
3. **Use pagination for large results**: Default limit 100
4. **Cache filter results**: Reuse within short time window

## Related Documentation

- [Alerting](alerting.md) - Alerts for miner groups
- [Multi-Tenancy](multi-tenancy.md) - Operations within organization
- [Architecture Overview](../architecture/overview.md) - System context
