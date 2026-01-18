"""Organization schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

class OrganizationBase(BaseModel):
    """Base organization schema."""
    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    timezone: str = "UTC"
    currency: str = "USD"


class OrganizationCreate(OrganizationBase):
    """Organization creation schema."""
    slug: str = Field(..., min_length=1, max_length=100, pattern=r"^[a-z0-9-]+$")


class OrganizationUpdate(BaseModel):
    """Organization update schema."""
    name: str | None = Field(None, min_length=1, max_length=255)
    description: str | None = None
    timezone: str | None = None
    currency: str | None = None


class OrganizationResponse(OrganizationBase):
    """Organization response schema."""
    id: UUID
    slug: str
    subscription_tier: str
    max_miners: int
    max_sites: int
    max_users: int
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
