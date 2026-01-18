"""User model for authentication and authorization."""

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID, uuid4
import enum

from sqlalchemy import String, DateTime, Boolean, ForeignKey, ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.organization import Organization


class UserRole(str, enum.Enum):
    """User roles within an organization."""
    OWNER = "owner"
    ADMIN = "admin"
    OPERATOR = "operator"
    VIEWER = "viewer"


class User(Base):
    """User model."""

    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)

    # Profile
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)

    # Organization
    org_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id"), nullable=False, index=True)
    roles: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False, default=list)

    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # 2FA
    totp_secret: Mapped[str | None] = mapped_column(String(255))
    is_2fa_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Notification preferences
    notify_email: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notify_discord: Mapped[str | None] = mapped_column(String(255))
    notify_telegram: Mapped[str | None] = mapped_column(String(255))

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    # Relationships
    organization: Mapped["Organization"] = relationship(back_populates="users", foreign_keys=[org_id])

    @property
    def organization_id(self) -> UUID:
        """Alias for org_id for compatibility."""
        return self.org_id

    @property
    def role(self) -> UserRole:
        """Get primary role for compatibility."""
        if "admin" in self.roles:
            return UserRole.ADMIN
        if "operator" in self.roles:
            return UserRole.OPERATOR
        if "owner" in self.roles:
            return UserRole.OWNER
        return UserRole.VIEWER

    def has_role(self, role: str) -> bool:
        """Check if user has a specific role."""
        return role in self.roles

    def __repr__(self) -> str:
        return f"<User {self.email}>"
