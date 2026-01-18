"""Metrics endpoints for time-series data."""

from datetime import datetime, timezone, timedelta
from uuid import UUID
import json

from fastapi import APIRouter, HTTPException, status, Query
from sqlalchemy import select, text, func

from app.api.deps import DbSession, CurrentUser, CurrentAgent
from app.core.database import get_timescale_db
from app.core.timescale import MetricsClient
from app.models.site import Site
from app.models.miner import Miner, MinerStatus
from app.schemas.metrics import (
    MetricsBatch, MinerMetrics, MetricsQuery,
    MetricsResponse, AggregatedMetrics, SiteMetrics,
)

router = APIRouter()


# Agent-facing endpoint for metrics ingestion
@router.post("/agent/metrics")
async def ingest_metrics(
    data: MetricsBatch,
    agent: CurrentAgent,
    db: DbSession,
):
    """Ingest metrics batch from agent."""
    from app.core.database import timescale_session_maker
    
    # Validate agent ID matches
    if data.agent_id != agent.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Agent ID mismatch",
        )
    
    # Update miner statuses and last_seen, and get org_id/site_id for metrics
    miner_ids = [m.miner_id for m in data.metrics]
    result = await db.execute(
        select(Miner).where(Miner.id.in_(miner_ids))
    )
    miners = {m.id: m for m in result.scalars().all()}

    # Get site -> org mapping for metrics
    site_ids = list(set(m.site_id for m in miners.values() if m.site_id))
    site_result = await db.execute(
        select(Site).where(Site.id.in_(site_ids))
    )
    sites = {s.id: s for s in site_result.scalars().all()}

    for metric in data.metrics:
        if metric.miner_id in miners:
            miner = miners[metric.miner_id]
            miner.last_seen = datetime.now(timezone.utc)
            miner.status = MinerStatus.ONLINE

            # Check for warning conditions
            if metric.temp_chip_max and metric.temp_chip_max > 85:
                miner.status = MinerStatus.WARNING
            if metric.hashrate and metric.hashrate < 1:  # Near zero hashrate
                miner.status = MinerStatus.WARNING

    await db.commit()

    # Store metrics in TimescaleDB with correct column names
    async with timescale_session_maker() as ts_session:
        for metric in data.metrics:
            miner = miners.get(metric.miner_id)
            if not miner or not miner.site_id:
                continue  # Skip metrics for unknown miners

            site = sites.get(miner.site_id)
            if not site:
                continue  # Skip metrics without valid site

            await ts_session.execute(
                text("""
                    INSERT INTO miner_metrics (
                        time, miner_id, org_id, site_id,
                        hashrate_th, hashrate_avg_th,
                        temperature_max, temperature_avg,
                        fan_speed_avg, power_watts, efficiency,
                        accepted_shares, rejected_shares, hardware_errors, uptime_seconds
                    ) VALUES (
                        :time, :miner_id, :org_id, :site_id,
                        :hashrate_th, :hashrate_avg_th,
                        :temperature_max, :temperature_avg,
                        :fan_speed_avg, :power_watts, :efficiency,
                        :accepted_shares, :rejected_shares, :hardware_errors, :uptime_seconds
                    )
                """),
                {
                    "time": metric.timestamp,
                    "miner_id": str(metric.miner_id),
                    "org_id": str(site.organization_id),
                    "site_id": str(miner.site_id),
                    "hashrate_th": metric.hashrate,
                    "hashrate_avg_th": metric.hashrate_avg,
                    "temperature_max": metric.temp_chip_max,
                    "temperature_avg": metric.temp_chip_avg,
                    "fan_speed_avg": metric.fan_speed_avg,
                    "power_watts": metric.power,
                    "efficiency": metric.efficiency,
                    "accepted_shares": metric.accepted,
                    "rejected_shares": metric.rejected,
                    "hardware_errors": metric.hw_errors,
                    "uptime_seconds": metric.uptime,
                }
            )
        await ts_session.commit()

    return {"processed": len(data.metrics)}


# User-facing endpoints for metrics queries
@router.get("/metrics/dashboard")
async def get_dashboard_metrics(current_user: CurrentUser, db: DbSession):
    """Get aggregated metrics for the dashboard."""
    # Get sites with miner counts in a single query
    site_result = await db.execute(
        select(Site.id, Site.name)
        .where(Site.organization_id == current_user.organization_id)
    )
    sites = site_result.all()
    site_ids = [s[0] for s in sites]

    # Count miners by status using SQL aggregation
    status_result = await db.execute(
        select(Miner.status, func.count())
        .where(Miner.site_id.in_(site_ids))
        .group_by(Miner.status)
    )
    status_counts = {row[0]: row[1] for row in status_result.all()}
    total_miners = sum(status_counts.values())

    # Count miners per site using SQL aggregation
    site_counts_result = await db.execute(
        select(Miner.site_id, func.count())
        .where(Miner.site_id.in_(site_ids))
        .group_by(Miner.site_id)
    )
    site_miner_counts = {row[0]: row[1] for row in site_counts_result.all()}

    # Get real metrics from TimescaleDB
    org_summary = await MetricsClient.get_org_summary(str(current_user.organization_id))

    return {
        "total_miners": total_miners,
        "online": status_counts.get(MinerStatus.ONLINE, 0),
        "offline": status_counts.get(MinerStatus.OFFLINE, 0),
        "warning": status_counts.get(MinerStatus.WARNING, 0),
        "error": status_counts.get(MinerStatus.ERROR, 0),
        "total_hashrate": org_summary.get("total_hashrate_ph", 0),
        "total_power": org_summary.get("total_power_mw", 0),
        "avg_temperature": org_summary.get("avg_temperature", 0),
        "sites": [
            {
                "id": str(s[0]),
                "name": s[1],
                "miner_count": site_miner_counts.get(s[0], 0),
            }
            for s in sites
        ],
    }


@router.post("/metrics/query", response_model=list[MetricsResponse])
async def query_metrics(
    query: MetricsQuery,
    current_user: CurrentUser,
    db: DbSession,
):
    """Query historical metrics."""
    from app.core.database import timescale_session_maker
    
    # Validate miner access
    if query.miner_ids:
        site_result = await db.execute(
            select(Site.id).where(Site.organization_id == current_user.organization_id)
        )
        org_site_ids = [row[0] for row in site_result.all()]
        
        miner_result = await db.execute(
            select(Miner).where(
                Miner.id.in_(query.miner_ids),
                Miner.site_id.in_(org_site_ids),
            )
        )
        miners = miner_result.scalars().all()
        
        if len(miners) != len(query.miner_ids):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to some miners",
            )
    
    # Query TimescaleDB
    interval_map = {
        "1m": "1 minute",
        "5m": "5 minutes",
        "15m": "15 minutes",
        "1h": "1 hour",
        "1d": "1 day",
    }
    bucket = interval_map.get(query.interval, "1 minute")
    
    async with timescale_session_maker() as ts_session:
        result = await ts_session.execute(
            text(f"""
                SELECT 
                    miner_id,
                    time_bucket('{bucket}', time) AS bucket,
                    AVG(hashrate) as hashrate,
                    AVG(temp_chip_max) as temperature,
                    AVG(power) as power,
                    AVG(efficiency) as efficiency,
                    AVG(fan_speed_avg) as fan_speed
                FROM miner_metrics
                WHERE miner_id = ANY(:miner_ids)
                    AND time >= :start_time
                    AND time <= :end_time
                GROUP BY miner_id, bucket
                ORDER BY bucket
            """),
            {
                "miner_ids": [str(m) for m in query.miner_ids],
                "start_time": query.start_time,
                "end_time": query.end_time,
            }
        )
        rows = result.fetchall()
    
    # Group by miner
    miner_data = {}
    for row in rows:
        miner_id = UUID(row[0])
        if miner_id not in miner_data:
            miner_data[miner_id] = {
                "miner_id": miner_id,
                "timestamps": [],
                "hashrate": [],
                "temperature": [],
                "power": [],
                "efficiency": [],
                "fan_speed": [],
            }
        miner_data[miner_id]["timestamps"].append(row[1])
        miner_data[miner_id]["hashrate"].append(row[2])
        miner_data[miner_id]["temperature"].append(row[3])
        miner_data[miner_id]["power"].append(row[4])
        miner_data[miner_id]["efficiency"].append(row[5])
        miner_data[miner_id]["fan_speed"].append(row[6])
    
    return list(miner_data.values())


@router.get("/metrics/sites", response_model=list[SiteMetrics])
async def get_site_metrics(current_user: CurrentUser, db: DbSession):
    """Get aggregated metrics per site."""
    # Get all sites for org
    site_result = await db.execute(
        select(Site.id, Site.name)
        .where(Site.organization_id == current_user.organization_id)
    )
    sites = site_result.all()
    site_ids = [s[0] for s in sites]

    # Get miner status counts per site in a single query
    status_counts_result = await db.execute(
        select(Miner.site_id, Miner.status, func.count())
        .where(Miner.site_id.in_(site_ids))
        .group_by(Miner.site_id, Miner.status)
    )
    # Build a dict: {site_id: {status: count}}
    site_status_counts = {}
    for row in status_counts_result.all():
        site_id, status, count = row
        if site_id not in site_status_counts:
            site_status_counts[site_id] = {}
        site_status_counts[site_id][status] = count

    result = []
    for site_id, site_name in sites:
        status_counts = site_status_counts.get(site_id, {})

        # Get real metrics from TimescaleDB
        site_summary = await MetricsClient.get_site_summary(
            str(site_id), str(current_user.organization_id)
        )

        result.append(SiteMetrics(
            site_id=site_id,
            site_name=site_name,
            metrics=AggregatedMetrics(
                total_hashrate=site_summary.get("total_hashrate_th", 0),
                total_power=site_summary.get("total_power_kw", 0),
                average_efficiency=None,
                average_temperature=site_summary.get("avg_temperature"),
                online_count=status_counts.get(MinerStatus.ONLINE, 0),
                offline_count=status_counts.get(MinerStatus.OFFLINE, 0),
                warning_count=status_counts.get(MinerStatus.WARNING, 0),
                timestamp=datetime.now(timezone.utc),
            ),
        ))

    return result


@router.get("/metrics/miner/{miner_id}")
async def get_miner_metrics_history(
    miner_id: UUID,
    current_user: CurrentUser,
    db: DbSession,
    hours: int = Query(default=24, ge=1, le=168),
    interval: str = Query(default="5 minutes"),
):
    """Get historical metrics for a single miner."""
    # Validate miner access
    site_result = await db.execute(
        select(Site.id).where(Site.organization_id == current_user.organization_id)
    )
    org_site_ids = [row[0] for row in site_result.all()]

    miner_result = await db.execute(
        select(Miner).where(
            Miner.id == miner_id,
            Miner.site_id.in_(org_site_ids),
        )
    )
    miner = miner_result.scalar_one_or_none()

    if not miner:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Miner not found or access denied",
        )

    # Calculate time range
    end_time = datetime.now(timezone.utc)
    start_time = end_time - timedelta(hours=hours)

    # Get metrics from TimescaleDB
    metrics = await MetricsClient.get_miner_metrics(
        str(miner_id),
        start_time,
        end_time,
        interval,
    )

    # Transform to frontend-friendly format
    return {
        "miner_id": str(miner_id),
        "data": [
            {
                "time": m["time"].isoformat() if m["time"] else None,
                "hashrate_th": m.get("hashrate_th"),
                "temperature_avg": m.get("temperature_avg"),
                "temperature_max": m.get("temperature_max"),
                "power_watts": m.get("power_watts"),
            }
            for m in metrics
        ],
    }
