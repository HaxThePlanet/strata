"""Pool configuration schemas."""

from datetime import datetime

from pydantic import BaseModel, Field


class PoolBase(BaseModel):
    """Base pool schema."""
    url: str = Field(..., min_length=1, max_length=500)
    user: str = Field(..., min_length=1, max_length=255)
    password: str = Field("x", max_length=255)


class PoolCreate(PoolBase):
    """Pool creation schema."""
    priority: int = Field(0, ge=0, le=2)


class PoolConfig(BaseModel):
    """Pool configuration for commands."""
    url: str
    user: str
    password: str = "x"


class PoolTemplateCreate(BaseModel):
    """Pool template creation schema."""
    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None

    pool1_url: str
    pool1_user: str
    pool1_password: str = "x"

    pool2_url: str | None = None
    pool2_user: str | None = None
    pool2_password: str | None = None

    pool3_url: str | None = None
    pool3_user: str | None = None
    pool3_password: str | None = None


class PoolTemplateUpdate(BaseModel):
    """Pool template update schema."""
    name: str | None = None
    description: str | None = None
    pool1_url: str | None = None
    pool1_user: str | None = None
    pool1_password: str | None = None
    pool2_url: str | None = None
    pool2_user: str | None = None
    pool2_password: str | None = None
    pool3_url: str | None = None
    pool3_user: str | None = None
    pool3_password: str | None = None


class PoolTemplateResponse(BaseModel):
    """Pool template response schema."""
    id: str
    org_id: str
    name: str
    description: str | None

    pool1_url: str
    pool1_user: str

    pool2_url: str | None
    pool2_user: str | None

    pool3_url: str | None
    pool3_user: str | None

    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
