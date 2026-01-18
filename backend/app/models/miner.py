"""Miner models for ASIC miner management."""

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID, uuid4
import enum

from sqlalchemy import (
    String, Text, DateTime, Boolean, Integer, Float, 
    ForeignKey, Enum as SqlEnum, Table, Column
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.site import Site
    from app.models.agent import Agent
    from app.models.pool import Pool
    from app.models.command import Command


class MinerStatus(str, enum.Enum):
    """Miner operational status."""
    ONLINE = "online"
    OFFLINE = "offline"
    WARNING = "warning"
    ERROR = "error"
    REBOOTING = "rebooting"
    UPDATING = "updating"


class MinerManufacturer(str, enum.Enum):
    """Supported miner manufacturers."""
    BITMAIN = "bitmain"
    MICROBT = "microbt"
    CANAAN = "canaan"
    INNOSILICON = "innosilicon"
    GOLDSHELL = "goldshell"
    ICERIVER = "iceriver"
    OTHER = "other"


class Miner(Base):
    """ASIC Miner model."""

    __tablename__ = "miners"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    site_id: Mapped[UUID] = mapped_column(ForeignKey("sites.id"), nullable=False, index=True)
    agent_id: Mapped[UUID | None] = mapped_column(ForeignKey("agents.id"), index=True)
    
    # Network identity
    ip_address: Mapped[str] = mapped_column(String(45), nullable=False, index=True)
    mac_address: Mapped[str | None] = mapped_column(String(17), index=True)
    hostname: Mapped[str | None] = mapped_column(String(255))
    
    # Miner identification
    manufacturer: Mapped[MinerManufacturer] = mapped_column(
        SqlEnum(MinerManufacturer), default=MinerManufacturer.OTHER
    )
    model: Mapped[str | None] = mapped_column(String(100))
    serial_number: Mapped[str | None] = mapped_column(String(100), index=True)
    firmware_version: Mapped[str | None] = mapped_column(String(100))
    
    # Custom firmware
    custom_firmware: Mapped[str | None] = mapped_column(String(50))  # vnish, braiins, etc.
    
    # API info
    api_port: Mapped[int] = mapped_column(Integer, default=4028)
    web_port: Mapped[int] = mapped_column(Integer, default=80)
    api_password: Mapped[str | None] = mapped_column(String(255))  # encrypted
    
    # Location within site
    location: Mapped[str | None] = mapped_column(String(100))  # e.g., "Row A, Rack 1, Slot 3"
    
    # Status
    status: Mapped[MinerStatus] = mapped_column(SqlEnum(MinerStatus), default=MinerStatus.OFFLINE, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    
    # Tags and notes
    tags: Mapped[str | None] = mapped_column(Text)  # JSON array
    notes: Mapped[str | None] = mapped_column(Text)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    last_seen: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    discovered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # Relationships
    site: Mapped["Site"] = relationship(back_populates="miners")
    agent: Mapped["Agent | None"] = relationship(back_populates="miners")
    pools: Mapped[list["Pool"]] = relationship(back_populates="miner", cascade="all, delete-orphan")
    commands: Mapped[list["Command"]] = relationship(back_populates="miner")
    group_assignments: Mapped[list["MinerGroupAssignment"]] = relationship(
        back_populates="miner", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Miner {self.ip_address} ({self.model})>"


class MinerGroup(Base):
    """Logical grouping of miners."""

    __tablename__ = "miner_groups"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    site_id: Mapped[UUID] = mapped_column(ForeignKey("sites.id"), nullable=False)
    
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    color: Mapped[str | None] = mapped_column(String(7))  # Hex color
    
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    assignments: Mapped[list["MinerGroupAssignment"]] = relationship(
        back_populates="group", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<MinerGroup {self.name}>"


class MinerGroupAssignment(Base):
    """Many-to-many relationship between miners and groups."""

    __tablename__ = "miner_group_assignments"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    miner_id: Mapped[UUID] = mapped_column(ForeignKey("miners.id"), nullable=False)
    group_id: Mapped[UUID] = mapped_column(ForeignKey("miner_groups.id"), nullable=False)
    
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Relationships
    miner: Mapped["Miner"] = relationship(back_populates="group_assignments")
    group: Mapped["MinerGroup"] = relationship(back_populates="assignments")
