"""Command models for miner control operations."""

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID, uuid4
import enum

from sqlalchemy import String, Text, DateTime, ForeignKey, Enum as SqlEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.agent import Agent
    from app.models.miner import Miner


class CommandType(str, enum.Enum):
    """Types of commands that can be sent to miners."""
    REBOOT = "reboot"
    RESTART = "restart"  # Restart miner software only
    POOL_UPDATE = "pool_update"
    POWER_ON = "power_on"
    POWER_OFF = "power_off"
    SET_POWER_MODE = "set_power_mode"
    FACTORY_RESET = "factory_reset"
    FIRMWARE_UPDATE = "firmware_update"
    LED_ON = "led_on"
    LED_OFF = "led_off"
    SCAN = "scan"  # Trigger network scan
    CUSTOM = "custom"  # Custom API command


class CommandStatus(str, enum.Enum):
    """Command execution status."""
    PENDING = "pending"
    QUEUED = "queued"
    EXECUTING = "executing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    TIMEOUT = "timeout"


class Command(Base):
    """Command to be executed on a miner."""

    __tablename__ = "commands"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    agent_id: Mapped[UUID] = mapped_column(ForeignKey("agents.id"), nullable=False)
    miner_id: Mapped[UUID | None] = mapped_column(ForeignKey("miners.id"))  # Optional for agent-level commands
    
    # Command info
    command_type: Mapped[CommandType] = mapped_column(SqlEnum(CommandType), nullable=False)
    parameters: Mapped[str | None] = mapped_column(Text)  # JSON parameters
    
    # Status
    status: Mapped[CommandStatus] = mapped_column(
        SqlEnum(CommandStatus), default=CommandStatus.PENDING
    )
    error_message: Mapped[str | None] = mapped_column(Text)
    result: Mapped[str | None] = mapped_column(Text)  # JSON result
    
    # User who initiated
    created_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    queued_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # Relationships
    agent: Mapped["Agent"] = relationship(back_populates="commands")
    miner: Mapped["Miner | None"] = relationship(back_populates="commands")

    def __repr__(self) -> str:
        return f"<Command {self.command_type} ({self.status})>"
