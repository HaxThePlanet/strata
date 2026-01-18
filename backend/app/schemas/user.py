"""User schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.user import UserRole


class UserBase(BaseModel):
    """Base user schema."""
    email: str
    full_name: str | None = None


class UserCreate(UserBase):
    """User creation schema."""
    password: str = Field(..., min_length=8)


class UserUpdate(BaseModel):
    """User update schema."""
    email: str | None = None
    full_name: str | None = None
    is_active: bool | None = None
    notify_email: bool | None = None


class UserResponse(UserBase):
    """User response schema."""
    id: UUID
    organization_id: UUID  # Property on User model
    role: UserRole  # Property on User model
    is_active: bool
    is_verified: bool
    notify_email: bool
    created_at: datetime

    class Config:
        from_attributes = True
