"""Alert schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.alert import (
    AlertSeverity, AlertMetric, AlertCondition, 
    AlertChannel, AlertStatus
)


class AlertRuleBase(BaseModel):
    """Base alert rule schema."""
    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    metric: AlertMetric
    condition: AlertCondition
    threshold: float
    duration_seconds: int = 0
    severity: AlertSeverity = AlertSeverity.WARNING
    channels: list[AlertChannel] = [AlertChannel.EMAIL]
    cooldown_minutes: int = 15


class AlertRuleCreate(AlertRuleBase):
    """Alert rule creation schema."""
    site_id: UUID | None = None
    miner_group_id: UUID | None = None


class AlertRuleUpdate(BaseModel):
    """Alert rule update schema."""
    name: str | None = Field(None, min_length=1, max_length=255)
    description: str | None = None
    metric: AlertMetric | None = None
    condition: AlertCondition | None = None
    threshold: float | None = None
    duration_seconds: int | None = None
    severity: AlertSeverity | None = None
    site_id: UUID | None = None
    miner_group_id: UUID | None = None
    channels: list[AlertChannel] | None = None
    cooldown_minutes: int | None = None
    is_active: bool | None = None


class AlertRuleResponse(AlertRuleBase):
    """Alert rule response schema."""
    id: UUID
    organization_id: UUID
    site_id: UUID | None
    miner_group_id: UUID | None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class AlertResponse(BaseModel):
    """Alert response schema."""
    id: UUID
    rule_id: UUID
    miner_id: UUID
    status: AlertStatus
    severity: AlertSeverity
    message: str
    metric_value: float
    threshold_value: float
    acknowledged_at: datetime | None
    acknowledged_by: UUID | None
    resolved_at: datetime | None
    resolution_note: str | None
    created_at: datetime

    class Config:
        from_attributes = True


class AlertAcknowledge(BaseModel):
    """Alert acknowledgment request."""
    note: str | None = None


class AlertResolve(BaseModel):
    """Alert resolution request."""
    note: str | None = None


class AlertStats(BaseModel):
    """Alert statistics."""
    total_active: int
    critical_count: int
    warning_count: int
    info_count: int
    acknowledged_count: int
