"""Agent schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.agent import AgentStatus


class AgentBase(BaseModel):
    """Base agent schema."""
    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    scan_interval: int = 60
    poll_interval: int = 60
    scan_subnets: list[str] | None = None


class AgentCreate(AgentBase):
    """Agent creation schema."""
    site_id: UUID | None = None


class AgentUpdate(BaseModel):
    """Agent update schema."""
    name: str | None = Field(None, min_length=1, max_length=255)
    description: str | None = None
    site_id: UUID | None = None
    scan_interval: int | None = None
    poll_interval: int | None = None
    scan_subnets: list[str] | None = None
    is_active: bool | None = None


class AgentResponse(AgentBase):
    """Agent response schema."""
    id: UUID
    organization_id: UUID
    site_id: UUID | None
    api_key: str  # Only shown once on creation, then masked
    version: str | None
    hostname: str | None
    ip_address: str | None
    os_info: str | None
    status: AgentStatus
    is_active: bool
    miner_count: int
    created_at: datetime
    updated_at: datetime
    last_heartbeat: datetime | None
    last_scan: datetime | None

    class Config:
        from_attributes = True


class AgentHeartbeat(BaseModel):
    """Agent heartbeat payload."""
    version: str
    hostname: str
    ip_address: str
    os_info: str
    miner_count: int
    cpu_usage: float | None = None
    memory_usage: float | None = None


class AgentRegistration(BaseModel):
    """Agent registration request (from agent to cloud)."""
    api_key: str
    version: str
    hostname: str
    ip_address: str
    os_info: str
