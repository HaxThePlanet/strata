# Agent Installation Guide

## Prerequisites

- Python 3.11 or higher
- Network access to miners (same subnet or routable)
- Outbound HTTPS access to cloud platform
- 4GB RAM minimum (8GB recommended for >5000 miners)
- Linux (recommended) or Windows

## Installation Methods

### Method 1: Docker (Recommended)

```bash
# Pull the agent image
docker pull strata/agent:latest

# Run with environment variables
docker run -d \
  --name strata-agent \
  --network host \
  -e AGENT_API_KEY=your-api-key-here \
  -e AGENT_CLOUD_URL=https://api.strata.example.com \
  -e AGENT_SCAN_SUBNETS='["192.168.1.0/24"]' \
  strata/agent:latest
```

### Method 2: Python Package

```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install the agent
pip install strata-agent

# Configure environment
export AGENT_API_KEY=your-api-key-here
export AGENT_CLOUD_URL=https://api.strata.example.com
export AGENT_SCAN_SUBNETS='["192.168.1.0/24"]'

# Run the agent
strata-agent
```

### Method 3: Systemd Service

```bash
# Create service file
sudo cat > /etc/systemd/system/strata-agent.service << 'SERVICE'
[Unit]
Description=Strata Agent
After=network.target

[Service]
Type=simple
User=strata
Environment=AGENT_API_KEY=your-api-key-here
Environment=AGENT_CLOUD_URL=https://api.strata.example.com
Environment=AGENT_SCAN_SUBNETS=["192.168.1.0/24"]
ExecStart=/usr/local/bin/strata-agent
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
SERVICE

# Enable and start
sudo systemctl enable strata-agent
sudo systemctl start strata-agent
```

## Configuration

Create a `.env` file or set environment variables:

```bash
# Required
AGENT_API_KEY=your-api-key-from-dashboard

# Cloud connection
AGENT_CLOUD_URL=https://api.strata.example.com
AGENT_CLOUD_TIMEOUT=30

# Network scanning
AGENT_SCAN_ENABLED=true
AGENT_SCAN_INTERVAL=300
AGENT_SCAN_SUBNETS=["192.168.1.0/24","192.168.2.0/24"]
AGENT_SCAN_PORTS=[4028,4029]
AGENT_SCAN_TIMEOUT=3

# Metrics polling
AGENT_POLL_INTERVAL=60
AGENT_POLL_BATCH_SIZE=100
AGENT_POLL_TIMEOUT=10

# Logging
AGENT_LOG_LEVEL=INFO
```

## Getting Your API Key

1. Log in to the Strata dashboard
2. Navigate to Settings > Agents
3. Click "Add Agent"
4. Copy the generated API key (shown only once)

## Verifying Installation

```bash
# Check agent logs
docker logs strata-agent

# Or for systemd
journalctl -u strata-agent -f

# You should see:
# INFO Starting Strata Agent v0.1.0
# INFO Registered with cloud agent_id=xxx
# INFO Starting network scan total_ips=254
```

## Firewall Requirements

Ensure the following ports are accessible:

| Direction | Port | Protocol | Purpose |
|-----------|------|----------|---------|
| Outbound | 443 | HTTPS | Cloud API |
| Inbound | 4028 | TCP | Miner CGMiner API |
| Inbound | 80/443 | HTTP(S) | Miner web interface |
