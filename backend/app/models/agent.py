"""Agent model for on-premise miner management agents."""

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID, uuid4
import enum

from sqlalchemy import String, Text, DateTime, Boolean, Integer, ForeignKey, Enum as SqlEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.organization import Organization
    from app.models.site import Site
    from app.models.miner import Miner
    from app.models.command import Command


class AgentStatus(str, enum.Enum):
    """Agent connection status."""
    ONLINE = "online"
    OFFLINE = "offline"
    DEGRADED = "degraded"


class Agent(Base):
    """On-premise agent that manages miners."""

    __tablename__ = "agents"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    organization_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id"), nullable=False)
    site_id: Mapped[UUID | None] = mapped_column(ForeignKey("sites.id"))
    
    # Identification
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    api_key: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text)
    
    # Agent info
    version: Mapped[str | None] = mapped_column(String(50))
    hostname: Mapped[str | None] = mapped_column(String(255))
    ip_address: Mapped[str | None] = mapped_column(String(45))
    os_info: Mapped[str | None] = mapped_column(String(255))
    
    # Configuration
    scan_interval: Mapped[int] = mapped_column(Integer, default=60)  # seconds
    poll_interval: Mapped[int] = mapped_column(Integer, default=60)  # seconds
    scan_subnets: Mapped[str | None] = mapped_column(Text)  # JSON array of subnets
    
    # Status
    status: Mapped[AgentStatus] = mapped_column(SqlEnum(AgentStatus), default=AgentStatus.OFFLINE)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    miner_count: Mapped[int] = mapped_column(Integer, default=0)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    last_heartbeat: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_scan: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # Relationships
    organization: Mapped["Organization"] = relationship(back_populates="agents")
    site: Mapped["Site | None"] = relationship(back_populates="agents")
    miners: Mapped[list["Miner"]] = relationship(back_populates="agent")
    commands: Mapped[list["Command"]] = relationship(back_populates="agent")

    def __repr__(self) -> str:
        return f"<Agent {self.name}>"
