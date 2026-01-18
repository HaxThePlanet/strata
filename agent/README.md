# Strata Agent

On-premise agent for collecting miner metrics and executing commands. Deploy this on a server within your mining facility's network.

## Requirements

- Python 3.11+
- Network access to miners (same subnet)
- Outbound HTTPS to Strata cloud API

## Installation

### From Source

```bash
# Clone repository
git clone https://github.com/yourorg/strata.git
cd strata/agent

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install
pip install .
```

### Using Docker

```bash
docker build -t strata-agent .
docker run -d \
  -e API_URL=https://api.strata.example.com \
  -e API_KEY=your-agent-api-key \
  -e SITE_ID=your-site-uuid \
  --network host \
  strata-agent
```

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `API_URL` | Strata API URL | Required |
| `API_KEY` | Agent authentication key | Required |
| `SITE_ID` | Site UUID from dashboard | Required |
| `POLL_INTERVAL` | Metrics collection interval (seconds) | `60` |
| `UPLOAD_INTERVAL` | Metrics upload interval (seconds) | `10` |
| `SUBNETS` | Comma-separated subnets to scan | `192.168.1.0/24` |
| `LOG_LEVEL` | Logging level | `INFO` |

### Config File

Create `config.yaml`:

```yaml
api_url: https://api.strata.example.com
api_key: your-agent-api-key
site_id: your-site-uuid

poll_interval: 60
upload_interval: 10

subnets:
  - 192.168.1.0/24
  - 192.168.2.0/24

# Optional: specific miner IPs (skip scanning)
miners:
  - 192.168.1.100
  - 192.168.1.101

log_level: INFO
```

## Usage

### Run Agent

```bash
# With environment variables
API_URL=https://api.strata.example.com \
API_KEY=your-key \
SITE_ID=your-site-id \
python -m agent.main run

# With config file
python -m agent.main run --config config.yaml
```

### Network Scan

Manually scan network for miners:

```bash
python -m agent.main scan --subnet 192.168.1.0/24
```

### Test Single Miner

Test connectivity to a specific miner:

```bash
python -m agent.main test --ip 192.168.1.100
```

## Supported Miners

The agent uses [pyasic](https://docs.pyasic.org) for miner communication:

### Bitmain Antminer (CGMiner API, port 4028)
- S19, S19 Pro, S19j, S19 XP, S21 series
- L7, D7, KA3, KS3

### MicroBT Whatsminer (BTMiner API, port 4028)
- M30S, M50, M60 series
- Requires password for write operations

### Canaan Avalon (CGMiner-based, port 4028)
- A10, A11, A12, A15 series

### Custom Firmware
- BraiinsOS/BOS+
- Vnish
- LuxOS

## Miner API Access

### Bitmain Antminer

Enable API access in miner configuration (`/config/bmminer.conf`):

```json
{
  "api-listen": true,
  "api-network": true,
  "api-allow": "W:192.168.1.0/24"
}
```

### MicroBT Whatsminer

1. Set admin password using Whatsminer Tool
2. Configure the password in agent settings

### Canaan Avalon

API is enabled by default on port 4028.

## Hardware Recommendations

| Miner Count | CPU | RAM | Network |
|-------------|-----|-----|---------|
| < 1,000 | 2 cores | 2 GB | 100 Mbps |
| 1,000-5,000 | 4 cores | 4 GB | 1 Gbps |
| 5,000-10,000 | 8 cores | 8 GB | 1 Gbps |
| > 10,000 | Multiple agents recommended |

## Systemd Service

Create `/etc/systemd/system/strata-agent.service`:

```ini
[Unit]
Description=Strata Agent
After=network.target

[Service]
Type=simple
User=strata
WorkingDirectory=/opt/strata-agent
Environment=API_URL=https://api.strata.example.com
Environment=API_KEY=your-key
Environment=SITE_ID=your-site-id
ExecStart=/opt/strata-agent/venv/bin/python -m agent.main run
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Enable and start:

```bash
sudo systemctl enable strata-agent
sudo systemctl start strata-agent
sudo systemctl status strata-agent
```

## Troubleshooting

### Cannot connect to miners

1. Verify network connectivity: `ping 192.168.1.100`
2. Check port 4028 is open: `nc -zv 192.168.1.100 4028`
3. Ensure miner API is enabled
4. Check firewall rules

### Authentication failed

1. Verify API key is correct
2. Check site ID matches dashboard
3. Ensure agent is registered in dashboard

### High CPU usage

1. Reduce poll frequency
2. Add specific miner IPs instead of subnet scanning
3. Consider deploying multiple agents

## Logs

View agent logs:

```bash
# Systemd
journalctl -u strata-agent -f

# Docker
docker logs -f strata-agent
```

## Security

- Agent uses HTTPS for all cloud communication
- API key is never logged
- Miner passwords are stored encrypted
- Network access limited to configured subnets
