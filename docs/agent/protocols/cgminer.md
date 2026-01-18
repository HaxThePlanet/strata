# CGMiner Protocol (Bitmain Antminer)

## Overview

The CGMiner API is used by Bitmain Antminer devices. It operates over TCP port 4028 and uses a simple text/JSON protocol.

## Connection

- **Port**: 4028 (default)
- **Protocol**: TCP
- **Authentication**: Optional API groups

## Request Format

Text format:
```
command|parameter
```

JSON format:
```json
{"command":"CMD","parameter":"PARAM"}
```

## Response Format

```json
{
  "STATUS": [{
    "STATUS": "S",
    "When": 1234567890,
    "Code": 69,
    "Msg": "Summary",
    "Description": "cgminer 4.9.2"
  }],
  "SUMMARY": [{...}],
  "id": 1
}
```

## Core Commands

### Read Commands

| Command | Description | Example |
|---------|-------------|---------|
| `version` | Get firmware/API version | `{"command":"version"}` |
| `summary` | Get hashrate, shares, uptime | `{"command":"summary"}` |
| `pools` | Get pool configuration | `{"command":"pools"}` |
| `devs` | Get per-device stats | `{"command":"devs"}` |
| `stats` | Get detailed chip stats | `{"command":"stats"}` |

### Write Commands (Privileged)

| Command | Description | Example |
|---------|-------------|---------|
| `switchpool\|N` | Switch to pool N | `{"command":"switchpool","parameter":"0"}` |
| `addpool\|URL,USER,PASS` | Add new pool | `{"command":"addpool","parameter":"stratum+tcp://...,worker,x"}` |
| `removepool\|N` | Remove pool N | `{"command":"removepool","parameter":"2"}` |
| `restart` | Restart miner software | `{"command":"restart"}` |
| `reboot` | Reboot entire device | `{"command":"reboot"}` |

## API Security

Configure in `/config/bmminer.conf`:

```json
{
  "api-listen": true,
  "api-network": true,
  "api-groups": "A:stats:pools:devs:summary:version",
  "api-allow": "A:0/0,W:192.168.1.0/24"
}
```

Groups:
- `R`: Read-only commands
- `W`: Write commands (privileged)
- `A-Z`: Custom groups

## Response Parsing

### Summary Response

```json
{
  "SUMMARY": [{
    "Elapsed": 86400,
    "MHS av": 95000000,
    "MHS 5s": 96000000,
    "MHS 1m": 95500000,
    "MHS 5m": 95200000,
    "MHS 15m": 95100000,
    "Found Blocks": 0,
    "Getworks": 1234,
    "Accepted": 5678,
    "Rejected": 12,
    "Hardware Errors": 0,
    "Utility": 3.94,
    "Discarded": 100,
    "Stale": 5,
    "Get Failures": 0,
    "Local Work": 12345,
    "Remote Failures": 0,
    "Network Blocks": 100,
    "Total MH": 8208000000000,
    "Work Utility": 123.45,
    "Difficulty Accepted": 1234567890,
    "Difficulty Rejected": 12345,
    "Difficulty Stale": 1234,
    "Best Share": 12345678,
    "Temperature": 65.0,
    "freq_avg": 500,
    "Fan Speed In": 4500,
    "Fan Speed Out": 4800,
    "Power": 3250
  }]
}
```

### Stats Response (Chip Level)

```json
{
  "STATS": [{
    "STATS": 0,
    "ID": "BC50",
    "Elapsed": 86400,
    "Calls": 0,
    "Wait": 0,
    "Max": 0,
    "Min": 99999999,
    "chain_num": 3,
    "chain_acn1": 114,
    "chain_acn2": 114,
    "chain_acn3": 114,
    "temp1": 65,
    "temp2": 68,
    "temp3": 67,
    "temp2_1": 70,
    "temp2_2": 72,
    "temp2_3": 71,
    "freq1": 500,
    "freq2": 500,
    "freq3": 500,
    "chain_hw1": 0,
    "chain_hw2": 0,
    "chain_hw3": 0,
    "chain_rate1": "31.5",
    "chain_rate2": "31.8",
    "chain_rate3": "31.6"
  }]
}
```

## Example: Python Client

```python
import socket
import json

def cgminer_command(ip: str, command: str, port: int = 4028) -> dict:
    """Send command to CGMiner API."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(10)
        s.connect((ip, port))
        s.send(json.dumps({"command": command}).encode())
        
        response = b""
        while True:
            chunk = s.recv(4096)
            if not chunk:
                break
            response += chunk
        
        # Response ends with null byte
        return json.loads(response.decode().rstrip('\x00'))

# Usage
summary = cgminer_command("192.168.1.100", "summary")
print(f"Hashrate: {summary['SUMMARY'][0]['MHS av'] / 1e6} TH/s")
```

## Supported Models

- Antminer S9, S9i, S9j
- Antminer S17, S17+, S17 Pro
- Antminer S19, S19 Pro, S19j Pro, S19 XP
- Antminer S21, S21 Pro
- Antminer T17, T19, T21
- Antminer L3+, L7
- Antminer D7, K7, KA3, KS3

## References

- [Bitmain CGMiner Repository](https://github.com/bitmaintech/cgminer)
- [CGMiner API Documentation](https://github.com/ckolivas/cgminer/blob/master/API-README)
