"""Miner schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, IPvAnyAddress

from app.models.miner import MinerStatus, MinerManufacturer
from app.models.command import CommandType


class PoolConfig(BaseModel):
    """Pool configuration."""
    url: str
    worker: str
    password: str = "x"


class MinerBase(BaseModel):
    """Base miner schema."""
    ip_address: str
    hostname: str | None = None
    manufacturer: MinerManufacturer = MinerManufacturer.OTHER
    model: str | None = None
    location: str | None = None
    api_port: int = 4028
    web_port: int = 80
    tags: list[str] | None = None
    notes: str | None = None


class MinerCreate(MinerBase):
    """Miner creation schema."""
    site_id: UUID
    agent_id: UUID | None = None
    mac_address: str | None = None
    serial_number: str | None = None
    firmware_version: str | None = None
    api_password: str | None = None


class MinerUpdate(BaseModel):
    """Miner update schema."""
    hostname: str | None = None
    manufacturer: MinerManufacturer | None = None
    model: str | None = None
    location: str | None = None
    api_port: int | None = None
    web_port: int | None = None
    api_password: str | None = None
    tags: list[str] | None = None
    notes: str | None = None
    is_active: bool | None = None


class MinerResponse(MinerBase):
    """Miner response schema."""
    id: UUID
    site_id: UUID
    agent_id: UUID | None
    mac_address: str | None
    serial_number: str | None
    firmware_version: str | None
    custom_firmware: str | None
    status: MinerStatus
    is_active: bool
    created_at: datetime
    updated_at: datetime
    last_seen: datetime | None
    discovered_at: datetime | None

    class Config:
        from_attributes = True


class MinerWithMetrics(MinerResponse):
    """Miner with current metrics."""
    hashrate: float | None = None
    hashrate_unit: str = "TH/s"
    temperature: float | None = None
    fan_speed: int | None = None
    power: float | None = None
    efficiency: float | None = None
    uptime: int | None = None
    accepted_shares: int | None = None
    rejected_shares: int | None = None
    pools: list[PoolConfig] | None = None


class MinerBulkAction(BaseModel):
    """Bulk action on multiple miners."""
    miner_ids: list[UUID]
    action: CommandType
    parameters: dict | None = None


class MinerDiscovery(BaseModel):
    """Miner discovered by agent."""
    ip_address: str
    mac_address: str | None = None
    manufacturer: MinerManufacturer
    model: str | None = None
    hostname: str | None = None
    serial_number: str | None = None
    firmware_version: str | None = None
    api_port: int = 4028


class MinerFilter(BaseModel):
    """Miner list filter options."""
    site_id: UUID | None = None
    agent_id: UUID | None = None
    status: MinerStatus | None = None
    manufacturer: MinerManufacturer | None = None
    model: str | None = None
    tags: list[str] | None = None
    search: str | None = None
    page: int = 1
    page_size: int = 50


class SimulatedMinerCreate(BaseModel):
    """Schema for creating a simulated miner."""
    site_id: UUID
    agent_id: UUID | None = None
    manufacturer: str  # "bitmain" | "microbt"
    model: str  # "S9", "S19", "M50S", etc.
    ip_address: str | None = None
    hostname: str | None = None
    pool_url: str | None = None
    pool_worker: str | None = None
