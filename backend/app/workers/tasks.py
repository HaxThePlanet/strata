"""Celery background tasks."""

import asyncio
from datetime import datetime, timezone, timedelta

from celery import shared_task
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
import structlog

from app.config import settings
from app.models.agent import Agent
from app.models.miner import Miner, MinerStatus
from app.models.alert import Alert, AlertStatus
from app.services.alert_service import AlertService

logger = structlog.get_logger()

# Create async engine for tasks
task_engine = create_async_engine(settings.database_url, pool_size=5)
task_session_factory = async_sessionmaker(task_engine, class_=AsyncSession, expire_on_commit=False)


def run_async(coro):
    """Run async function in sync context."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@shared_task(name="app.workers.tasks.check_agent_heartbeats")
def check_agent_heartbeats():
    """Check for agents that haven't sent heartbeats."""
    async def _check():
        async with task_session_factory() as db:
            timeout = datetime.now(timezone.utc) - timedelta(
                seconds=settings.agent_heartbeat_timeout_seconds
            )

            # Find agents that missed heartbeats
            result = await db.execute(
                select(Agent).where(
                    Agent.is_online == True,
                    Agent.last_heartbeat < timeout,
                )
            )
            agents = result.scalars().all()

            for agent in agents:
                logger.warning(
                    "Agent heartbeat timeout",
                    agent_id=agent.id,
                    last_heartbeat=str(agent.last_heartbeat),
                )
                agent.is_online = False

            await db.commit()

            return len(agents)

    count = run_async(_check())
    logger.info("Checked agent heartbeats", offline_count=count)
    return count


@shared_task(name="app.workers.tasks.check_miner_offline")
def check_miner_offline():
    """Check for miners that haven't been polled recently."""
    async def _check():
        async with task_session_factory() as db:
            # Miners not seen in 5 minutes are considered offline
            timeout = datetime.now(timezone.utc) - timedelta(minutes=5)

            result = await db.execute(
                select(Miner).where(
                    Miner.status == MinerStatus.ONLINE,
                    Miner.last_seen < timeout,
                )
            )
            miners = result.scalars().all()

            alert_service = AlertService(db)

            for miner in miners:
                miner.status = MinerStatus.OFFLINE

                # Trigger alert evaluation
                await alert_service.evaluate_rules_for_miner(miner)

            await db.commit()

            return len(miners)

    count = run_async(_check())
    logger.info("Checked miner offline status", offline_count=count)
    return count


@shared_task(name="app.workers.tasks.cleanup_old_alerts")
def cleanup_old_alerts():
    """Clean up resolved alerts older than 30 days."""
    async def _cleanup():
        async with task_session_factory() as db:
            cutoff = datetime.now(timezone.utc) - timedelta(days=30)

            result = await db.execute(
                select(Alert).where(
                    Alert.status == AlertStatus.RESOLVED,
                    Alert.resolved_at < cutoff,
                )
            )
            old_alerts = result.scalars().all()

            for alert in old_alerts:
                await db.delete(alert)

            await db.commit()

            return len(old_alerts)

    count = run_async(_cleanup())
    logger.info("Cleaned up old alerts", deleted_count=count)
    return count


@shared_task(name="app.workers.tasks.aggregate_metrics")
def aggregate_metrics():
    """Refresh TimescaleDB continuous aggregates."""
    async def _aggregate():
        from app.core.timescale import timescale_engine
        from sqlalchemy import text

        async with timescale_engine.begin() as conn:
            # Refresh the hourly aggregate
            await conn.execute(text("""
                CALL refresh_continuous_aggregate('miner_metrics_hourly', NULL, NULL)
            """))

        logger.info("Refreshed continuous aggregates")

    try:
        run_async(_aggregate())
    except Exception as e:
        logger.error("Failed to aggregate metrics", error=str(e))


@shared_task(name="app.workers.tasks.process_alert")
def process_alert(miner_id: str):
    """Process alert rules for a specific miner."""
    async def _process():
        async with task_session_factory() as db:
            result = await db.execute(select(Miner).where(Miner.id == miner_id))
            miner = result.scalar_one_or_none()

            if not miner:
                return

            alert_service = AlertService(db)
            alerts = await alert_service.evaluate_rules_for_miner(miner)

            return len(alerts)

    count = run_async(_process())
    logger.info("Processed alerts for miner", miner_id=miner_id, alert_count=count)
    return count


@shared_task(name="app.workers.tasks.send_notification")
def send_notification(alert_id: str):
    """Send notifications for an alert."""
    async def _send():
        from app.services.notification_service import NotificationService
        from app.models.user import User
        from app.models.alert import AlertRule

        async with task_session_factory() as db:
            result = await db.execute(select(Alert).where(Alert.id == alert_id))
            alert = result.scalar_one_or_none()

            if not alert:
                return

            # Get alert rule settings
            rule = None
            if alert.rule_id:
                result = await db.execute(select(AlertRule).where(AlertRule.id == alert.rule_id))
                rule = result.scalar_one_or_none()

            # Get users to notify
            result = await db.execute(
                select(User).where(
                    User.org_id == alert.org_id,
                    User.is_active == True,
                )
            )
            users = list(result.scalars().all())

            notification_service = NotificationService()
            try:
                sent = await notification_service.send_alert_notifications(
                    alert,
                    users,
                    rule_notify_email=rule.notify_email if rule else True,
                    rule_notify_discord=rule.notify_discord if rule else False,
                    rule_notify_telegram=rule.notify_telegram if rule else False,
                    webhook_url=rule.notify_webhook if rule else None,
                )

                # Update alert with notification info
                alert.notifications_sent = sent
                await db.commit()

                return len(sent)
            finally:
                await notification_service.close()

    count = run_async(_send())
    logger.info("Sent notifications for alert", alert_id=alert_id, sent_count=count)
    return count
