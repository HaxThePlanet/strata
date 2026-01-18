"""Alert models for monitoring and notifications."""

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID, uuid4
import enum

from sqlalchemy import String, Text, DateTime, Boolean, Float, Integer, ForeignKey, Enum as SqlEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.core.database import Base


class AlertSeverity(str, enum.Enum):
    """Alert severity levels."""
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class AlertMetric(str, enum.Enum):
    """Metrics that can trigger alerts."""
    HASHRATE = "hashrate"
    HASHRATE_DEVIATION = "hashrate_deviation"
    TEMPERATURE = "temperature"
    FAN_SPEED = "fan_speed"
    POWER = "power"
    EFFICIENCY = "efficiency"
    OFFLINE_DURATION = "offline_duration"
    REJECTED_SHARES = "rejected_shares"
    HW_ERRORS = "hw_errors"


class AlertCondition(str, enum.Enum):
    """Alert condition operators."""
    LESS_THAN = "lt"
    LESS_THAN_OR_EQUAL = "lte"
    GREATER_THAN = "gt"
    GREATER_THAN_OR_EQUAL = "gte"
    EQUAL = "eq"
    NOT_EQUAL = "neq"


class AlertChannel(str, enum.Enum):
    """Notification channels."""
    EMAIL = "email"
    SMS = "sms"
    DISCORD = "discord"
    TELEGRAM = "telegram"
    SLACK = "slack"
    WEBHOOK = "webhook"


class AlertRule(Base):
    """Alert rule configuration."""

    __tablename__ = "alert_rules"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    organization_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id"), nullable=False)
    
    # Rule definition
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    
    # Condition
    metric: Mapped[AlertMetric] = mapped_column(SqlEnum(AlertMetric), nullable=False)
    condition: Mapped[AlertCondition] = mapped_column(SqlEnum(AlertCondition), nullable=False)
    threshold: Mapped[float] = mapped_column(Float, nullable=False)
    duration_seconds: Mapped[int] = mapped_column(Integer, default=0)  # How long condition must persist
    
    # Severity
    severity: Mapped[AlertSeverity] = mapped_column(
        SqlEnum(AlertSeverity), default=AlertSeverity.WARNING
    )
    
    # Scope (optional - if not set, applies to all miners)
    site_id: Mapped[UUID | None] = mapped_column(ForeignKey("sites.id"))
    miner_group_id: Mapped[UUID | None] = mapped_column(ForeignKey("miner_groups.id"))
    
    # Notification settings
    channels: Mapped[str] = mapped_column(Text, default="[]")  # JSON array of AlertChannel
    cooldown_minutes: Mapped[int] = mapped_column(Integer, default=15)  # Min time between alerts
    
    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    alerts: Mapped[list["Alert"]] = relationship(back_populates="rule")

    def __repr__(self) -> str:
        return f"<AlertRule {self.name}>"


class AlertStatus(str, enum.Enum):
    """Alert status."""
    ACTIVE = "active"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"


class Alert(Base):
    """Alert instance triggered by a rule."""

    __tablename__ = "alerts"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    rule_id: Mapped[UUID] = mapped_column(ForeignKey("alert_rules.id"), nullable=False)
    miner_id: Mapped[UUID] = mapped_column(ForeignKey("miners.id"), nullable=False)
    
    # Alert details
    status: Mapped[AlertStatus] = mapped_column(SqlEnum(AlertStatus), default=AlertStatus.ACTIVE)
    severity: Mapped[AlertSeverity] = mapped_column(SqlEnum(AlertSeverity), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    
    # Values at alert time
    metric_value: Mapped[float] = mapped_column(Float, nullable=False)
    threshold_value: Mapped[float] = mapped_column(Float, nullable=False)
    
    # Resolution
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    acknowledged_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    resolution_note: Mapped[str | None] = mapped_column(Text)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Relationships
    rule: Mapped["AlertRule"] = relationship(back_populates="alerts")

    def __repr__(self) -> str:
        return f"<Alert {self.id} ({self.status})>"
