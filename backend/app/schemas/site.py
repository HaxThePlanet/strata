"""Site schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class SiteBase(BaseModel):
    """Base site schema."""
    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    address: str | None = None
    city: str | None = None
    state: str | None = None
    country: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    timezone: str = "UTC"
    power_capacity_kw: float | None = None
    power_cost_kwh: float | None = None
    network_subnet: str | None = None


class SiteCreate(SiteBase):
    """Site creation schema."""
    pass


class SiteUpdate(BaseModel):
    """Site update schema."""
    name: str | None = Field(None, min_length=1, max_length=255)
    description: str | None = None
    address: str | None = None
    city: str | None = None
    state: str | None = None
    country: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    timezone: str | None = None
    power_capacity_kw: float | None = None
    power_cost_kwh: float | None = None
    network_subnet: str | None = None


class SiteResponse(SiteBase):
    """Site response schema."""
    id: UUID
    organization_id: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class SiteStats(BaseModel):
    """Site statistics."""
    site_id: UUID
    total_miners: int
    online_miners: int
    offline_miners: int
    warning_miners: int
    total_hashrate: float
    total_power: float
    average_temperature: float | None
