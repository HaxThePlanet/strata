# ASIC Miner Simulator

A full-featured simulator for ASIC mining hardware. Test your mining management platform without real hardware.

## Features

- **Multiple Protocols**: CGMiner (Bitmain), BTMiner (MicroBT), Avalon (Canaan)
- **Full Power Control**: On/off, low/normal/high modes, curtailment
- **Realistic Metrics**: Hashrate variance, temperature correlation, share statistics
- **Fleet Management**: Simulate 100+ miners with bulk operations
- **REST API**: Control simulators programmatically
- **Demand Response**: Simulate grid curtailment events

## Quick Start

### Single Miner

```bash
# Install
pip install -e .

# Run single Antminer S19 Pro simulator
miner-sim single --type antminer_s19_pro --port 4028

# Test with cgminer API
echo '{"command":"summary"}' | nc localhost 4028
```

### Fleet of Miners

```bash
# Run 10 miners with control API
miner-sim fleet --count 10 --control-port 8080

# Check fleet status
curl http://localhost:8080/api/fleet/summary

# Curtail entire fleet to 50%
curl -X POST http://localhost:8080/api/fleet/curtail \
  -H "Content-Type: application/json" \
  -d '{"target_pct": 50}'
```

### Docker

```bash
# Run demo fleet
docker compose --profile demo up

# Run large fleet for load testing
docker compose --profile load-test up
```

## Supported Miner Types

| Type | Model | Manufacturer | Hashrate | Power |
|------|-------|--------------|----------|-------|
| `antminer_s19` | Antminer S19 | Bitmain | 95 TH/s | 3250W |
| `antminer_s19_pro` | Antminer S19 Pro | Bitmain | 110 TH/s | 3250W |
| `antminer_s19_xp` | Antminer S19 XP | Bitmain | 140 TH/s | 3010W |
| `antminer_s21` | Antminer S21 | Bitmain | 200 TH/s | 3500W |
| `whatsminer_m30s` | Whatsminer M30S++ | MicroBT | 112 TH/s | 3472W |
| `whatsminer_m50` | Whatsminer M50S | MicroBT | 126 TH/s | 3276W |
| `whatsminer_m60` | Whatsminer M60S | MicroBT | 186 TH/s | 3422W |
| `avalon_a1266` | Avalon A1266 | Canaan | 100 TH/s | 3500W |
| `avalon_a1466` | Avalon A1466 | Canaan | 150 TH/s | 3300W |

## API Reference

### Fleet Management

```bash
# List all miners
GET /api/miners

# Add a miner
POST /api/miners
{
  "id": "miner-100",
  "type": "antminer_s19_pro",
  "ip": "0.0.0.0",
  "port": 4028
}

# Get fleet summary
GET /api/fleet/summary
```

### Power Control

```bash
# Power on/off
POST /api/miners/{id}/power-on
POST /api/miners/{id}/power-off

# Set power mode
POST /api/miners/{id}/power-mode
{"mode": "low"}  # low, normal, high

# Curtailment (reduce to 50% for 1 hour)
POST /api/miners/{id}/curtail
{"target_pct": 50, "duration": 3600}

# Release curtailment
POST /api/miners/{id}/release-curtailment
```

### Bulk Operations

```bash
# All operations accept optional miner_ids array
POST /api/fleet/power-on
{"miner_ids": ["miner-001", "miner-002"]}

POST /api/fleet/curtail
{"target_pct": 50, "duration": 3600}
```

### Metrics

```bash
# Get detailed metrics
GET /api/miners/{id}/metrics

# Response includes:
# - hashrate_ths, hashrate_avg_ths
# - power_watts, efficiency_jth
# - temp_avg, temp_max
# - boards[], fans[]
# - accepted_shares, rejected_shares
```

## Protocol Details

### CGMiner (Bitmain Antminer)

```bash
# JSON format
echo '{"command":"summary"}' | nc localhost 4028

# Available commands
summary, pools, devs, stats, version
switchpool|N, addpool|URL,USER,PASS, restart, reboot
```

### BTMiner (MicroBT Whatsminer)

```bash
# Read commands (no auth)
echo '{"cmd":"summary"}' | nc localhost 4028
echo '{"cmd":"get_psu"}' | nc localhost 4028

# Write commands require token authentication
# 1. Get token
echo '{"cmd":"get_token"}' | nc localhost 4028

# 2. Encrypt command with AES using token
# 3. Send encrypted command
```

### Avalon (Canaan)

```bash
# CGMiner-compatible with Avalon extensions
echo '{"command":"estats"}' | nc localhost 4028
echo '{"command":"lcd"}' | nc localhost 4028
```

## Power Modes

| Mode | Description | Hashrate | Power |
|------|-------------|----------|-------|
| `off` | Powered off | 0% | 0% |
| `standby` | PSU on, not mining | 0% | 5% |
| `low` | Reduced power | 70% | 70% |
| `normal` | Standard operation | 100% | 100% |
| `high` | Maximum performance | 110% | 110% |
| `curtailed` | External curtailment | Variable | Variable |

## Realistic Simulation

The simulator provides realistic behavior:

- **Hashrate Variance**: ±3% around nominal
- **Temperature Correlation**: Higher power = higher temps
- **Boot Sequence**: 3 minute boot, 10 minute hashrate ramp
- **Fan Response**: Speed adjusts to temperature
- **Share Statistics**: 98% acceptance rate with realistic variance
- **Hardware Errors**: Occasional simulated errors

## Configuration File

```json
{
  "miners": [
    {
      "id": "miner-001",
      "type": "antminer_s19_pro",
      "ip": "0.0.0.0",
      "port": 4028,
      "pools": [
        {"url": "stratum+tcp://pool.com:3333", "user": "worker", "password": "x", "priority": 0}
      ]
    }
  ]
}
```

```bash
miner-sim config fleet-config.json --control-port 8080
```

## Integration with Strata

Add to your docker-compose.yml:

```yaml
services:
  miner-simulator:
    build: ./simulator
    command: miner-sim fleet --count 50 --control-port 8080
    ports:
      - "8080:8080"
    networks:
      - miner-network

  agent:
    environment:
      - AGENT_SCAN_SUBNETS=["172.20.0.0/24"]
```

The agent will discover and poll the simulated miners as if they were real hardware.

## Development

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Format code
black simulator/
ruff check simulator/
```

## License

MIT
