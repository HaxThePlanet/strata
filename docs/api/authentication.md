# API Authentication

## Overview

The Strata API uses JWT (JSON Web Tokens) for user authentication and API keys for agent authentication.

## User Authentication

### Login

```http
POST /api/v1/auth/login
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "your-password"
}
```

Response:
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer"
}
```

### Using Access Token

Include the token in the Authorization header:

```http
GET /api/v1/miners
Authorization: Bearer eyJhbGciOiJIUzI1NiIs...
```

### Token Refresh

Access tokens expire after 30 minutes. Use the refresh token to get a new access token:

```http
POST /api/v1/auth/refresh
Content-Type: application/json

{
  "refresh_token": "eyJhbGciOiJIUzI1NiIs..."
}
```

### Token Payload

```json
{
  "sub": "user-uuid",
  "org_id": "organization-uuid",
  "role": "admin",
  "exp": 1609459200
}
```

## Agent Authentication

Agents authenticate using API keys instead of JWT tokens.

### Getting an API Key

1. Create an agent in the dashboard (Settings > Agents > Add Agent)
2. Copy the API key (shown only once)
3. Store securely in agent configuration

### Using API Key

Include the API key in the Authorization header:

```http
POST /api/v1/agent/heartbeat
Authorization: Bearer agent-api-key-here
```

### Agent Registration

On startup, agents register with the cloud:

```http
POST /api/v1/agent/register
Content-Type: application/json

{
  "api_key": "agent-api-key",
  "version": "0.1.0",
  "hostname": "miner-agent-01",
  "ip_address": "192.168.1.10",
  "os_info": "Linux 5.15"
}
```

Response:
```json
{
  "agent_id": "agent-uuid",
  "organization_id": "org-uuid",
  "site_id": "site-uuid",
  "scan_interval": 300,
  "poll_interval": 60,
  "scan_subnets": ["192.168.1.0/24"]
}
```

## Role-Based Access Control

### Roles

| Role | Description |
|------|-------------|
| `owner` | Full access, can delete organization |
| `admin` | Full access except org deletion |
| `operator` | Can manage miners, execute commands |
| `viewer` | Read-only access |

### Permission Matrix

| Resource | Owner | Admin | Operator | Viewer |
|----------|-------|-------|----------|--------|
| View miners | ✓ | ✓ | ✓ | ✓ |
| Create miners | ✓ | ✓ | ✓ | ✗ |
| Execute commands | ✓ | ✓ | ✓ | ✗ |
| Manage users | ✓ | ✓ | ✗ | ✗ |
| Manage agents | ✓ | ✓ | ✗ | ✗ |
| Organization settings | ✓ | ✓ | ✗ | ✗ |

## Security Best Practices

1. **Store tokens securely**: Never store in localStorage for production
2. **Use HTTPS**: All API calls should use HTTPS
3. **Rotate API keys**: Periodically regenerate agent API keys
4. **Short token expiry**: Access tokens expire in 30 minutes
5. **Audit logging**: All authentication events are logged

## Error Responses

### 401 Unauthorized

```json
{
  "detail": "Could not validate credentials"
}
```

### 403 Forbidden

```json
{
  "detail": "Admin privileges required"
}
```

## Example: Python Client

```python
import httpx

class StrataClient:
    def __init__(self, base_url: str):
        self.base_url = base_url
        self.access_token = None
        self.refresh_token = None
        self.client = httpx.Client()

    def login(self, email: str, password: str):
        response = self.client.post(
            f"{self.base_url}/api/v1/auth/login",
            json={"email": email, "password": password}
        )
        response.raise_for_status()
        data = response.json()
        self.access_token = data["access_token"]
        self.refresh_token = data["refresh_token"]

    def _headers(self):
        return {"Authorization": f"Bearer {self.access_token}"}

    def get_miners(self):
        response = self.client.get(
            f"{self.base_url}/api/v1/miners",
            headers=self._headers()
        )
        response.raise_for_status()
        return response.json()

# Usage
client = StrataClient("https://api.strata.example.com")
client.login("user@example.com", "password")
miners = client.get_miners()
```
