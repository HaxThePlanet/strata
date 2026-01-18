"""Alert endpoints for monitoring and notifications."""

from datetime import datetime, timezone
from uuid import UUID
import json

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select, func

from app.api.deps import DbSession, CurrentUser, OperatorUser, AdminUser
from app.models.alert import AlertRule, Alert, AlertStatus, AlertChannel, AlertSeverity
from app.models.site import Site
from app.models.miner import Miner
from app.schemas.alert import (
    AlertRuleCreate, AlertRuleUpdate, AlertRuleResponse,
    AlertResponse, AlertAcknowledge, AlertResolve, AlertStats,
)

router = APIRouter()


# Alert rules
@router.get("/alert-rules", response_model=list[AlertRuleResponse])
async def list_alert_rules(current_user: CurrentUser, db: DbSession):
    """List all alert rules for the organization."""
    result = await db.execute(
        select(AlertRule).where(AlertRule.organization_id == current_user.organization_id)
    )
    return result.scalars().all()


@router.post("/alert-rules", response_model=AlertRuleResponse, status_code=status.HTTP_201_CREATED)
async def create_alert_rule(
    data: AlertRuleCreate,
    current_user: AdminUser,
    db: DbSession,
):
    """Create a new alert rule (admin only)."""
    # Validate site if specified
    if data.site_id:
        result = await db.execute(
            select(Site).where(
                Site.id == data.site_id,
                Site.organization_id == current_user.organization_id,
            )
        )
        if not result.scalar_one_or_none():
            raise HTTPException(status_code=404, detail="Site not found")
    
    rule = AlertRule(
        organization_id=current_user.organization_id,
        name=data.name,
        description=data.description,
        metric=data.metric,
        condition=data.condition,
        threshold=data.threshold,
        duration_seconds=data.duration_seconds,
        severity=data.severity,
        site_id=data.site_id,
        miner_group_id=data.miner_group_id,
        channels=json.dumps([c.value for c in data.channels]),
        cooldown_minutes=data.cooldown_minutes,
    )
    db.add(rule)
    await db.commit()
    await db.refresh(rule)
    return rule


@router.get("/alert-rules/{rule_id}", response_model=AlertRuleResponse)
async def get_alert_rule(rule_id: UUID, current_user: CurrentUser, db: DbSession):
    """Get a specific alert rule."""
    result = await db.execute(
        select(AlertRule).where(
            AlertRule.id == rule_id,
            AlertRule.organization_id == current_user.organization_id,
        )
    )
    rule = result.scalar_one_or_none()
    if not rule:
        raise HTTPException(status_code=404, detail="Alert rule not found")
    return rule


@router.patch("/alert-rules/{rule_id}", response_model=AlertRuleResponse)
async def update_alert_rule(
    rule_id: UUID,
    data: AlertRuleUpdate,
    current_user: AdminUser,
    db: DbSession,
):
    """Update an alert rule (admin only)."""
    result = await db.execute(
        select(AlertRule).where(
            AlertRule.id == rule_id,
            AlertRule.organization_id == current_user.organization_id,
        )
    )
    rule = result.scalar_one_or_none()
    if not rule:
        raise HTTPException(status_code=404, detail="Alert rule not found")
    
    update_data = data.model_dump(exclude_unset=True)
    
    if "channels" in update_data:
        update_data["channels"] = json.dumps([c.value for c in update_data["channels"]])
    
    for field, value in update_data.items():
        setattr(rule, field, value)
    
    await db.commit()
    await db.refresh(rule)
    return rule


@router.delete("/alert-rules/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_alert_rule(rule_id: UUID, current_user: AdminUser, db: DbSession):
    """Delete an alert rule (admin only)."""
    result = await db.execute(
        select(AlertRule).where(
            AlertRule.id == rule_id,
            AlertRule.organization_id == current_user.organization_id,
        )
    )
    rule = result.scalar_one_or_none()
    if not rule:
        raise HTTPException(status_code=404, detail="Alert rule not found")
    
    await db.delete(rule)
    await db.commit()


# Alerts
@router.get("/alerts", response_model=list[AlertResponse])
async def list_alerts(
    current_user: CurrentUser,
    db: DbSession,
    status_filter: AlertStatus | None = Query(None, alias="status"),
    severity: str | None = None,
    site_id: UUID | None = None,
    limit: int = 100,
):
    """List alerts for the organization."""
    # Use JOIN to filter by organization in a single query
    query = (
        select(Alert)
        .join(AlertRule)
        .where(AlertRule.organization_id == current_user.organization_id)
    )

    if status_filter:
        query = query.where(Alert.status == status_filter)
    if severity:
        query = query.where(Alert.severity == severity)

    query = query.order_by(Alert.created_at.desc()).limit(limit)

    result = await db.execute(query)
    return result.scalars().all()


@router.get("/alerts/stats", response_model=AlertStats)
async def get_alert_stats(current_user: CurrentUser, db: DbSession):
    """Get alert statistics."""
    # Count active alerts by severity using SQL aggregation with JOIN
    severity_result = await db.execute(
        select(Alert.severity, func.count())
        .join(AlertRule)
        .where(
            AlertRule.organization_id == current_user.organization_id,
            Alert.status == AlertStatus.ACTIVE,
        )
        .group_by(Alert.severity)
    )
    severity_counts = {row[0]: row[1] for row in severity_result.all()}
    total_active = sum(severity_counts.values())

    # Count acknowledged alerts using SQL
    acknowledged_result = await db.execute(
        select(func.count())
        .select_from(Alert)
        .join(AlertRule)
        .where(
            AlertRule.organization_id == current_user.organization_id,
            Alert.status == AlertStatus.ACTIVE,
            Alert.acknowledged_at.isnot(None),
        )
    )
    acknowledged_count = acknowledged_result.scalar() or 0

    return AlertStats(
        total_active=total_active,
        critical_count=severity_counts.get(AlertSeverity.CRITICAL, 0),
        warning_count=severity_counts.get(AlertSeverity.WARNING, 0),
        info_count=severity_counts.get(AlertSeverity.INFO, 0),
        acknowledged_count=acknowledged_count,
    )


@router.get("/alerts/{alert_id}", response_model=AlertResponse)
async def get_alert(alert_id: UUID, current_user: CurrentUser, db: DbSession):
    """Get a specific alert."""
    rule_result = await db.execute(
        select(AlertRule.id).where(AlertRule.organization_id == current_user.organization_id)
    )
    rule_ids = [row[0] for row in rule_result.all()]
    
    result = await db.execute(
        select(Alert).where(
            Alert.id == alert_id,
            Alert.rule_id.in_(rule_ids),
        )
    )
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    return alert


@router.post("/alerts/{alert_id}/acknowledge")
async def acknowledge_alert(
    alert_id: UUID,
    data: AlertAcknowledge,
    current_user: OperatorUser,
    db: DbSession,
):
    """Acknowledge an alert."""
    rule_result = await db.execute(
        select(AlertRule.id).where(AlertRule.organization_id == current_user.organization_id)
    )
    rule_ids = [row[0] for row in rule_result.all()]
    
    result = await db.execute(
        select(Alert).where(
            Alert.id == alert_id,
            Alert.rule_id.in_(rule_ids),
        )
    )
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    
    alert.status = AlertStatus.ACKNOWLEDGED
    alert.acknowledged_at = datetime.now(timezone.utc)
    alert.acknowledged_by = current_user.id
    
    await db.commit()
    return {"status": "acknowledged"}


@router.post("/alerts/{alert_id}/resolve")
async def resolve_alert(
    alert_id: UUID,
    data: AlertResolve,
    current_user: OperatorUser,
    db: DbSession,
):
    """Resolve an alert."""
    rule_result = await db.execute(
        select(AlertRule.id).where(AlertRule.organization_id == current_user.organization_id)
    )
    rule_ids = [row[0] for row in rule_result.all()]
    
    result = await db.execute(
        select(Alert).where(
            Alert.id == alert_id,
            Alert.rule_id.in_(rule_ids),
        )
    )
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    
    alert.status = AlertStatus.RESOLVED
    alert.resolved_at = datetime.now(timezone.utc)
    alert.resolution_note = data.note
    
    await db.commit()
    return {"status": "resolved"}
