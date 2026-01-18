"""Alert evaluation and management service."""

from datetime import datetime, timezone, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
import structlog

from app.models.alert import Alert, AlertRule, AlertCondition, AlertSeverity, AlertStatus
from app.models.miner import Miner, MinerStatus
from app.core.redis import pubsub_client

logger = structlog.get_logger()


class AlertService:
    """Service for evaluating alert rules and creating alerts."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def evaluate_rules_for_miner(self, miner: Miner) -> list[Alert]:
        """Evaluate all applicable alert rules for a miner."""
        alerts_created = []

        # Get applicable rules for this miner's org
        result = await self.db.execute(
            select(AlertRule).where(
                AlertRule.org_id == miner.org_id,
                AlertRule.is_enabled == True,
            )
        )
        rules = result.scalars().all()

        for rule in rules:
            # Check if rule applies to this miner
            if not self._rule_applies_to_miner(rule, miner):
                continue

            # Check cooldown
            if rule.last_triggered_at:
                cooldown_end = rule.last_triggered_at + timedelta(minutes=rule.cooldown_minutes)
                if datetime.now(timezone.utc) < cooldown_end:
                    continue

            # Evaluate condition
            triggered, message, details = self._evaluate_condition(rule, miner)

            if triggered:
                alert = await self._create_alert(rule, miner, message, details)
                if alert:
                    alerts_created.append(alert)

                    # Update rule last triggered time
                    rule.last_triggered_at = datetime.now(timezone.utc)

        await self.db.commit()

        # Publish alerts to real-time channel
        for alert in alerts_created:
            await pubsub_client.publish(f"org:{miner.org_id}", {
                "type": "alert",
                "data": {
                    "id": alert.id,
                    "severity": alert.severity.value,
                    "title": alert.title,
                    "miner_id": miner.id,
                },
            })

        return alerts_created

    def _rule_applies_to_miner(self, rule: AlertRule, miner: Miner) -> bool:
        """Check if rule applies to specific miner."""
        # If rule has specific miner IDs, check membership
        if rule.miner_ids:
            return miner.id in rule.miner_ids

        # If rule has specific group, check membership
        if rule.group_id:
            # Would need to check miner's group assignments
            return True  # Simplified - would need group check

        # If rule has specific site, check site
        if rule.site_id:
            return miner.site_id == rule.site_id

        # Rule applies to all miners in org
        return True

    def _evaluate_condition(
        self,
        rule: AlertRule,
        miner: Miner,
    ) -> tuple[bool, str, dict]:
        """Evaluate rule condition against miner state."""
        triggered = False
        message = ""
        details = {}

        if rule.condition == AlertCondition.OFFLINE:
            if miner.status == MinerStatus.OFFLINE:
                triggered = True
                message = f"Miner {miner.ip_address} is offline"
                details = {"ip": miner.ip_address, "last_seen": str(miner.last_seen)}

        elif rule.condition == AlertCondition.HASHRATE_ZERO:
            if miner.hashrate_th is not None and miner.hashrate_th == 0:
                triggered = True
                message = f"Miner {miner.ip_address} has zero hashrate"
                details = {"ip": miner.ip_address, "hashrate": 0}

        elif rule.condition == AlertCondition.HASHRATE_LOW:
            if rule.threshold_percent and miner.hashrate_th and miner.hashrate_avg_th:
                drop_percent = (
                    (miner.hashrate_avg_th - miner.hashrate_th) / miner.hashrate_avg_th * 100
                )
                if drop_percent > rule.threshold_percent:
                    triggered = True
                    message = f"Miner {miner.ip_address} hashrate dropped {drop_percent:.1f}%"
                    details = {
                        "ip": miner.ip_address,
                        "current": miner.hashrate_th,
                        "average": miner.hashrate_avg_th,
                        "drop_percent": drop_percent,
                    }

        elif rule.condition == AlertCondition.TEMPERATURE_HIGH:
            if rule.threshold_value and miner.temperature_max:
                if miner.temperature_max > rule.threshold_value:
                    triggered = True
                    message = f"Miner {miner.ip_address} temperature {miner.temperature_max}°C exceeds {rule.threshold_value}°C"
                    details = {
                        "ip": miner.ip_address,
                        "temperature": miner.temperature_max,
                        "threshold": rule.threshold_value,
                    }

        elif rule.condition == AlertCondition.FAN_SPEED_LOW:
            if rule.threshold_value and miner.fan_speed_avg:
                if miner.fan_speed_avg < rule.threshold_value:
                    triggered = True
                    message = f"Miner {miner.ip_address} fan speed {miner.fan_speed_avg} RPM below {rule.threshold_value} RPM"
                    details = {
                        "ip": miner.ip_address,
                        "fan_speed": miner.fan_speed_avg,
                        "threshold": rule.threshold_value,
                    }

        elif rule.condition == AlertCondition.HARDWARE_ERROR:
            if miner.error_message:
                triggered = True
                message = f"Miner {miner.ip_address} hardware error: {miner.error_message}"
                details = {"ip": miner.ip_address, "error": miner.error_message}

        return triggered, message, details

    async def _create_alert(
        self,
        rule: AlertRule,
        miner: Miner,
        message: str,
        details: dict,
    ) -> Alert | None:
        """Create alert if not already active."""
        # Check for existing active alert for same rule and miner
        result = await self.db.execute(
            select(Alert).where(
                Alert.rule_id == rule.id,
                Alert.miner_id == miner.id,
                Alert.status == AlertStatus.ACTIVE,
            )
        )
        existing = result.scalar_one_or_none()

        if existing:
            return None  # Don't create duplicate

        alert = Alert(
            org_id=miner.org_id,
            rule_id=rule.id,
            miner_id=miner.id,
            site_id=miner.site_id,
            condition=rule.condition,
            severity=rule.severity,
            status=AlertStatus.ACTIVE,
            title=f"{rule.condition.value.replace('_', ' ').title()}: {miner.ip_address}",
            message=message,
            details=details,
            triggered_at=datetime.now(timezone.utc),
        )
        self.db.add(alert)

        logger.info(
            "Alert created",
            alert_id=alert.id,
            condition=rule.condition.value,
            miner_ip=miner.ip_address,
        )

        return alert

    async def auto_resolve_alerts(self, miner: Miner) -> int:
        """Auto-resolve alerts that are no longer applicable."""
        resolved_count = 0

        # Get active alerts for this miner
        result = await self.db.execute(
            select(Alert).where(
                Alert.miner_id == miner.id,
                Alert.status == AlertStatus.ACTIVE,
            )
        )
        alerts = result.scalars().all()

        for alert in alerts:
            should_resolve = False

            if alert.condition == AlertCondition.OFFLINE:
                if miner.status == MinerStatus.ONLINE:
                    should_resolve = True

            elif alert.condition == AlertCondition.HASHRATE_ZERO:
                if miner.hashrate_th and miner.hashrate_th > 0:
                    should_resolve = True

            elif alert.condition == AlertCondition.TEMPERATURE_HIGH:
                if miner.temperature_max and alert.details:
                    threshold = alert.details.get("threshold", 0)
                    if miner.temperature_max <= threshold:
                        should_resolve = True

            if should_resolve:
                alert.status = AlertStatus.RESOLVED
                alert.resolved_at = datetime.now(timezone.utc)
                resolved_count += 1

                logger.info(
                    "Alert auto-resolved",
                    alert_id=alert.id,
                    condition=alert.condition.value,
                    miner_ip=miner.ip_address,
                )

        await self.db.commit()

        return resolved_count
