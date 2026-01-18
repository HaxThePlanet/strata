# BTMiner Protocol (MicroBT Whatsminer)

## Overview

The BTMiner API is used by MicroBT Whatsminer devices. It operates over TCP port 4028 but requires authentication for write commands.

## Connection

- **Port**: 4028 (default)
- **Protocol**: TCP
- **Authentication**: Required for write commands (token-based)

## Authentication Flow

Write commands require authentication:

1. Request token: `GET /api/get_token`
2. Receive: `{time, salt, newsalt}`
3. Encrypt command with password + token
4. Send encrypted payload
5. Decrypt response

### Token Properties
- Maximum 16 IP clients
- 32 tokens per IP
- 30-minute keepalive
- Password changed via Whatsminer Tool

## Read-Only Commands

| Command | Description |
|---------|-------------|
| `summary` | Hashrate, temperature, fans, power |
| `pools` | Pool configuration |
| `devs` | Device details |
| `status` | BTMiner status, firmware version |
| `get_psu` | Power supply information |
| `get_miner_info` | Model, serial, MAC |
| `get_error_code` | Error codes (v2.0.1+) |

## Write Commands (Authenticated)

| Command | Description |
|---------|-------------|
| `update_pools` | Change pool configuration |
| `restart` | Restart BTMiner software |
| `reboot` | Reboot system |
| `power_off` | Stop mining, PSU standby |
| `power_on` | Resume mining |
| `pre_power_on` | Preheat before power_on |
| `set_low_power` | Set low power mode |
| `set_high_power` | Set high power mode |
| `factory_reset` | Reset to factory defaults |
| `update_firmware` | OTA firmware update |
| `set_hostname` | Change hostname |
| `net_config` | Configure IP/DHCP |

## Response Format

### Summary Response

```json
{
  "STATUS": "S",
  "When": 1609459200,
  "Code": 0,
  "Msg": "summary",
  "Description": "btminer",
  "SUMMARY": [{
    "Elapsed": 86400,
    "MHS av": 95000000,
    "MHS 5s": 96000000,
    "MHS 1m": 95500000,
    "MHS 5m": 95200000,
    "MHS 15m": 95100000,
    "HS RT": 95000000,
    "Found Blocks": 0,
    "Getworks": 1234,
    "Accepted": 5678,
    "Rejected": 12,
    "Hardware Errors": 0,
    "Utility": 3.94,
    "Discarded": 100,
    "Stale": 5,
    "Temperature": 65,
    "freq_avg": 500,
    "Fan Speed In": 4500,
    "Fan Speed Out": 4800,
    "Power": 3250,
    "Power_RT": 3240,
    "Upfreq Complete": 1,
    "Env Temp": 25,
    "Power Mode": "Normal",
    "Factory GHS": 95,
    "Power Limit": 3400,
    "Chip Temp Min": 55,
    "Chip Temp Max": 75,
    "Chip Temp Avg": 65
  }]
}
```

### PSU Response

```json
{
  "Msg": "get_psu",
  "PSU": [{
    "Model": "PSU",
    "Name": "APW12",
    "Hw Ver": "1.0",
    "Sw Ver": "1.0",
    "Serial No": "XXX",
    "Pout": 3250,
    "Pin": 3400,
    "Iin": 15.5,
    "Vin": 220,
    "Iout": 250,
    "Vout": 13.0,
    "FanSpeed": 3000,
    "Temp0": 45,
    "Temp1": 50
  }]
}
```

## Example: Python Client with Authentication

```python
import socket
import json
import hashlib
from Crypto.Cipher import AES

class WhatsminerAPI:
    def __init__(self, ip: str, password: str = "admin", port: int = 4028):
        self.ip = ip
        self.port = port
        self.password = password
        self.token = None

    def _send(self, data: dict) -> dict:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(10)
            s.connect((self.ip, self.port))
            s.send(json.dumps(data).encode() + b'\n')
            response = s.recv(65535)
            return json.loads(response.decode())

    def get_token(self) -> dict:
        result = self._send({"cmd": "get_token"})
        self.token = result
        return result

    def _encrypt_command(self, cmd: dict) -> str:
        # Implementation details for AES encryption
        # with password and token
        pass

    def summary(self) -> dict:
        return self._send({"cmd": "summary"})

    def reboot(self) -> dict:
        self.get_token()
        encrypted = self._encrypt_command({"cmd": "reboot"})
        return self._send({"enc": 1, "data": encrypted})

# Usage
api = WhatsminerAPI("192.168.1.100", password="admin")
summary = api.summary()
print(f"Hashrate: {summary['SUMMARY'][0]['MHS av'] / 1e6} TH/s")
```

## Power Modes

| Mode | Description |
|------|-------------|
| `Normal` | Standard operating mode |
| `Low` | Reduced power consumption (~70%) |
| `High` | Maximum performance |

## Error Codes

Common error codes from `get_error_code`:

| Code | Description |
|------|-------------|
| 0 | No error |
| 1xx | Network errors |
| 2xx | Pool errors |
| 3xx | Hardware errors |
| 4xx | Temperature errors |

## Supported Models

- Whatsminer M20, M20S, M20S+
- Whatsminer M21, M21S
- Whatsminer M30, M30S, M30S+, M30S++
- Whatsminer M31S, M33S, M36S
- Whatsminer M50, M50S, M50S++
- Whatsminer M53, M56, M59
- Whatsminer M60, M60S, M63, M66

## References

- [Whatsminer API Documentation (PDF)](https://www.whatsminer.com/file/WhatsminerAPI%20V2.0.4.pdf)
- [whatsminer-api Python Library](https://github.com/satoshi-anonymoto/whatsminer-api)
