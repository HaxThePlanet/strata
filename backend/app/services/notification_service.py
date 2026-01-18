"""Notification service for alerts and events."""

from typing import Any
import httpx
import structlog

from app.models.alert import Alert, AlertSeverity
from app.models.user import User
from app.config import settings

logger = structlog.get_logger()


class NotificationService:
    """Service for sending notifications across channels."""

    def __init__(self):
        self.http_client = httpx.AsyncClient(timeout=30.0)

    async def send_alert_notifications(
        self,
        alert: Alert,
        users: list[User],
        rule_notify_email: bool = True,
        rule_notify_discord: bool = False,
        rule_notify_telegram: bool = False,
        webhook_url: str | None = None,
    ) -> list[str]:
        """Send notifications for an alert to applicable channels."""
        sent_channels = []

        for user in users:
            # Email notification
            if rule_notify_email and user.notify_email:
                try:
                    await self._send_email(user.email, alert)
                    sent_channels.append(f"email:{user.email}")
                except Exception as e:
                    logger.error("Failed to send email", error=str(e), email=user.email)

            # Discord notification
            if rule_notify_discord and user.notify_discord:
                try:
                    await self._send_discord(user.notify_discord, alert)
                    sent_channels.append(f"discord:{user.id}")
                except Exception as e:
                    logger.error("Failed to send Discord", error=str(e))

            # Telegram notification
            if rule_notify_telegram and user.notify_telegram:
                try:
                    await self._send_telegram(user.notify_telegram, alert)
                    sent_channels.append(f"telegram:{user.id}")
                except Exception as e:
                    logger.error("Failed to send Telegram", error=str(e))

        # Webhook notification
        if webhook_url:
            try:
                await self._send_webhook(webhook_url, alert)
                sent_channels.append(f"webhook:{webhook_url[:50]}")
            except Exception as e:
                logger.error("Failed to send webhook", error=str(e), url=webhook_url)

        return sent_channels

    async def _send_email(self, email: str, alert: Alert) -> None:
        """Send email notification."""
        # In production, use a proper email service (SendGrid, SES, etc.)
        logger.info("Sending email notification", email=email, alert_id=alert.id)
        # TODO: Implement email sending
        pass

    async def _send_discord(self, webhook_url: str, alert: Alert) -> None:
        """Send Discord webhook notification."""
        color = {
            AlertSeverity.CRITICAL: 0xFF0000,  # Red
            AlertSeverity.WARNING: 0xFFA500,   # Orange
            AlertSeverity.INFO: 0x0000FF,      # Blue
        }.get(alert.severity, 0x808080)

        payload = {
            "embeds": [{
                "title": alert.title,
                "description": alert.message,
                "color": color,
                "fields": [
                    {"name": "Severity", "value": alert.severity.value, "inline": True},
                    {"name": "Condition", "value": alert.condition.value, "inline": True},
                ],
                "timestamp": alert.triggered_at.isoformat(),
            }]
        }

        response = await self.http_client.post(webhook_url, json=payload)
        response.raise_for_status()

        logger.info("Discord notification sent", alert_id=alert.id)

    async def _send_telegram(self, chat_id: str, alert: Alert) -> None:
        """Send Telegram notification."""
        # Would need TELEGRAM_BOT_TOKEN in config
        bot_token = getattr(settings, "telegram_bot_token", None)
        if not bot_token:
            logger.warning("Telegram bot token not configured")
            return

        severity_emoji = {
            AlertSeverity.CRITICAL: "🚨",
            AlertSeverity.WARNING: "⚠️",
            AlertSeverity.INFO: "ℹ️",
        }.get(alert.severity, "📢")

        message = f"""
{severity_emoji} *{alert.title}*

{alert.message}

Severity: {alert.severity.value}
Condition: {alert.condition.value}
Time: {alert.triggered_at.strftime('%Y-%m-%d %H:%M:%S UTC')}
"""

        url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
        payload = {
            "chat_id": chat_id,
            "text": message,
            "parse_mode": "Markdown",
        }

        response = await self.http_client.post(url, json=payload)
        response.raise_for_status()

        logger.info("Telegram notification sent", alert_id=alert.id, chat_id=chat_id)

    async def _send_webhook(self, url: str, alert: Alert) -> None:
        """Send generic webhook notification."""
        payload = {
            "event": "alert",
            "alert": {
                "id": alert.id,
                "title": alert.title,
                "message": alert.message,
                "severity": alert.severity.value,
                "condition": alert.condition.value,
                "miner_id": alert.miner_id,
                "site_id": alert.site_id,
                "triggered_at": alert.triggered_at.isoformat(),
                "details": alert.details,
            },
        }

        response = await self.http_client.post(url, json=payload)
        response.raise_for_status()

        logger.info("Webhook notification sent", alert_id=alert.id, url=url[:50])

    async def close(self) -> None:
        """Close HTTP client."""
        await self.http_client.aclose()
