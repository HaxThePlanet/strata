"""Authentication schemas."""

from uuid import UUID

from pydantic import BaseModel


class LoginRequest(BaseModel):
    """Login request schema."""
    email: str
    password: str


class Token(BaseModel):
    """Token response schema."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TokenPayload(BaseModel):
    """JWT token payload."""
    sub: UUID  # User ID
    org_id: UUID  # Organization ID
    role: str
    exp: int
