"""Celery application configuration."""

from celery import Celery

from app.config import settings

celery_app = Celery(
    "strata",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=["app.workers.tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=300,  # 5 minutes max per task
    worker_prefetch_multiplier=1,
    task_acks_late=True,
)

# Periodic tasks
celery_app.conf.beat_schedule = {
    "check-agent-heartbeats": {
        "task": "app.workers.tasks.check_agent_heartbeats",
        "schedule": 60.0,  # Every minute
    },
    "check-miner-offline": {
        "task": "app.workers.tasks.check_miner_offline",
        "schedule": 60.0,  # Every minute
    },
    "cleanup-old-alerts": {
        "task": "app.workers.tasks.cleanup_old_alerts",
        "schedule": 3600.0,  # Every hour
    },
    "aggregate-metrics": {
        "task": "app.workers.tasks.aggregate_metrics",
        "schedule": 300.0,  # Every 5 minutes
    },
}
