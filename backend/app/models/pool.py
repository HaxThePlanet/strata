"""Pool models for mining pool configuration."""

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlalchemy import String, Text, DateTime, Boolean, Integer, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.miner import Miner


class Pool(Base):
    """Mining pool configuration for a miner."""

    __tablename__ = "pools"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    miner_id: Mapped[UUID] = mapped_column(ForeignKey("miners.id"), nullable=False)
    
    # Pool order (1, 2, 3)
    priority: Mapped[int] = mapped_column(Integer, default=1)
    
    # Pool configuration
    url: Mapped[str] = mapped_column(String(500), nullable=False)
    worker: Mapped[str] = mapped_column(String(255), nullable=False)
    password: Mapped[str] = mapped_column(String(255), default="x")
    
    # Status (from last poll)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_alive: Mapped[bool | None] = mapped_column(Boolean)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    miner: Mapped["Miner"] = relationship(back_populates="pools")

    def __repr__(self) -> str:
        return f"<Pool {self.url} ({self.priority})>"


class PoolTemplate(Base):
    """Pre-configured pool template for quick assignment."""

    __tablename__ = "pool_templates"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    organization_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id"), nullable=False)
    
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    
    # Pool 1
    pool1_url: Mapped[str] = mapped_column(String(500), nullable=False)
    pool1_worker_template: Mapped[str] = mapped_column(String(255), nullable=False)
    pool1_password: Mapped[str] = mapped_column(String(255), default="x")
    
    # Pool 2 (backup)
    pool2_url: Mapped[str | None] = mapped_column(String(500))
    pool2_worker_template: Mapped[str | None] = mapped_column(String(255))
    pool2_password: Mapped[str | None] = mapped_column(String(255))
    
    # Pool 3 (backup)
    pool3_url: Mapped[str | None] = mapped_column(String(500))
    pool3_worker_template: Mapped[str | None] = mapped_column(String(255))
    pool3_password: Mapped[str | None] = mapped_column(String(255))
    
    # Settings
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    def __repr__(self) -> str:
        return f"<PoolTemplate {self.name}>"
