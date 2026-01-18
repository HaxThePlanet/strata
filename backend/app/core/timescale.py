"""TimescaleDB client for time-series metrics."""

from typing import Any
from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy import text
import structlog

from app.config import settings

logger = structlog.get_logger()

# Separate engine for TimescaleDB (metrics database)
timescale_engine = create_async_engine(
    settings.timescale_url,
    echo=settings.debug,
    pool_size=30,
    max_overflow=20,
    pool_pre_ping=True,
)

timescale_session_factory = async_sessionmaker(
    timescale_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def init_timescale() -> None:
    """Initialize TimescaleDB and create hypertables."""
    logger.info("Initializing TimescaleDB")
    async with timescale_engine.begin() as conn:
        # Enable TimescaleDB extension
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS timescaledb CASCADE"))

        # Create miner_metrics hypertable
        await conn.execute(text("""
            CREATE TABLE IF NOT EXISTS miner_metrics (
                time TIMESTAMPTZ NOT NULL,
                miner_id UUID NOT NULL,
                org_id UUID NOT NULL,
                site_id UUID NOT NULL,
                hashrate_th DOUBLE PRECISION,
                hashrate_avg_th DOUBLE PRECISION,
                temperature_avg DOUBLE PRECISION,
                temperature_max DOUBLE PRECISION,
                fan_speed_avg INTEGER,
                fan_speed_max INTEGER,
                power_watts DOUBLE PRECISION,
                voltage DOUBLE PRECISION,
                accepted_shares BIGINT,
                rejected_shares BIGINT,
                hardware_errors BIGINT,
                uptime_seconds BIGINT,
                pool_url TEXT,
                efficiency DOUBLE PRECISION
            )
        """))

        # Convert to hypertable (ignore if already exists)
        try:
            await conn.execute(text("""
                SELECT create_hypertable('miner_metrics', 'time',
                    chunk_time_interval => INTERVAL '1 day',
                    if_not_exists => TRUE)
            """))
        except Exception as e:
            logger.debug("Hypertable may already exist", error=str(e))

        # Create indexes
        await conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_miner_metrics_miner_id_time
            ON miner_metrics (miner_id, time DESC)
        """))
        await conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_miner_metrics_org_id_time
            ON miner_metrics (org_id, time DESC)
        """))
        await conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_miner_metrics_site_id_time
            ON miner_metrics (site_id, time DESC)
        """))

        # Create continuous aggregates for dashboards
        await conn.execute(text("""
            CREATE MATERIALIZED VIEW IF NOT EXISTS miner_metrics_hourly
            WITH (timescaledb.continuous) AS
            SELECT
                time_bucket('1 hour', time) AS bucket,
                miner_id,
                org_id,
                site_id,
                AVG(hashrate_th) AS avg_hashrate_th,
                MAX(hashrate_th) AS max_hashrate_th,
                AVG(temperature_avg) AS avg_temperature,
                MAX(temperature_max) AS max_temperature,
                AVG(power_watts) AS avg_power_watts,
                SUM(accepted_shares) AS total_accepted,
                SUM(rejected_shares) AS total_rejected
            FROM miner_metrics
            GROUP BY bucket, miner_id, org_id, site_id
            WITH NO DATA
        """))

        # Enable compression on old data
        await conn.execute(text("""
            ALTER TABLE miner_metrics SET (
                timescaledb.compress,
                timescaledb.compress_segmentby = 'miner_id'
            )
        """))

        # Add compression policy (compress data older than 7 days)
        try:
            await conn.execute(text("""
                SELECT add_compression_policy('miner_metrics', INTERVAL '7 days', if_not_exists => TRUE)
            """))
        except Exception as e:
            logger.debug("Compression policy may already exist", error=str(e))

        # Add retention policy (drop data older than 90 days)
        try:
            await conn.execute(text("""
                SELECT add_retention_policy('miner_metrics', INTERVAL '90 days', if_not_exists => TRUE)
            """))
        except Exception as e:
            logger.debug("Retention policy may already exist", error=str(e))

    logger.info("TimescaleDB initialized successfully")


async def close_timescale() -> None:
    """Close TimescaleDB connection."""
    await timescale_engine.dispose()


class MetricsClient:
    """Client for writing and querying miner metrics."""

    @staticmethod
    async def insert_metrics(metrics: list[dict[str, Any]]) -> int:
        """Insert batch of metrics into TimescaleDB."""
        if not metrics:
            return 0

        async with timescale_session_factory() as session:
            # Build batch insert
            values = []
            for m in metrics:
                values.append(f"""(
                    '{m['time'].isoformat()}',
                    '{m['miner_id']}',
                    '{m['org_id']}',
                    '{m['site_id']}',
                    {m.get('hashrate_th', 'NULL')},
                    {m.get('hashrate_avg_th', 'NULL')},
                    {m.get('temperature_avg', 'NULL')},
                    {m.get('temperature_max', 'NULL')},
                    {m.get('fan_speed_avg', 'NULL')},
                    {m.get('fan_speed_max', 'NULL')},
                    {m.get('power_watts', 'NULL')},
                    {m.get('voltage', 'NULL')},
                    {m.get('accepted_shares', 'NULL')},
                    {m.get('rejected_shares', 'NULL')},
                    {m.get('hardware_errors', 'NULL')},
                    {m.get('uptime_seconds', 'NULL')},
                    {("'" + m['pool_url'] + "'") if m.get('pool_url') else 'NULL'},
                    {m.get('efficiency', 'NULL')}
                )""")

            query = f"""
                INSERT INTO miner_metrics (
                    time, miner_id, org_id, site_id,
                    hashrate_th, hashrate_avg_th, temperature_avg, temperature_max,
                    fan_speed_avg, fan_speed_max, power_watts, voltage,
                    accepted_shares, rejected_shares, hardware_errors, uptime_seconds,
                    pool_url, efficiency
                ) VALUES {','.join(values)}
            """
            await session.execute(text(query))
            await session.commit()

        return len(metrics)

    @staticmethod
    async def get_miner_metrics(
        miner_id: str,
        start_time: datetime,
        end_time: datetime | None = None,
        interval: str = "5 minutes",
    ) -> list[dict[str, Any]]:
        """Get aggregated metrics for a miner."""
        end_time = end_time or datetime.utcnow()

        async with timescale_session_factory() as session:
            result = await session.execute(text(f"""
                SELECT
                    time_bucket('{interval}', time) AS bucket,
                    AVG(hashrate_th) AS hashrate_th,
                    AVG(temperature_avg) AS temperature_avg,
                    MAX(temperature_max) AS temperature_max,
                    AVG(power_watts) AS power_watts,
                    SUM(accepted_shares) AS accepted_shares,
                    SUM(rejected_shares) AS rejected_shares
                FROM miner_metrics
                WHERE miner_id = :miner_id
                    AND time >= :start_time
                    AND time <= :end_time
                GROUP BY bucket
                ORDER BY bucket ASC
            """), {
                "miner_id": miner_id,
                "start_time": start_time,
                "end_time": end_time,
            })

            rows = result.fetchall()
            return [
                {
                    "time": row.bucket,
                    "hashrate_th": row.hashrate_th,
                    "temperature_avg": row.temperature_avg,
                    "temperature_max": row.temperature_max,
                    "power_watts": row.power_watts,
                    "accepted_shares": row.accepted_shares,
                    "rejected_shares": row.rejected_shares,
                }
                for row in rows
            ]

    @staticmethod
    async def get_site_summary(
        site_id: str,
        org_id: str,
    ) -> dict[str, Any]:
        """Get current summary metrics for a site."""
        async with timescale_session_factory() as session:
            # Get latest metrics (last 5 minutes)
            result = await session.execute(text("""
                SELECT
                    COUNT(DISTINCT miner_id) AS miner_count,
                    SUM(hashrate_th) AS total_hashrate_th,
                    AVG(temperature_avg) AS avg_temperature,
                    MAX(temperature_max) AS max_temperature,
                    SUM(power_watts) AS total_power_watts,
                    SUM(accepted_shares) AS total_accepted,
                    SUM(rejected_shares) AS total_rejected
                FROM miner_metrics
                WHERE site_id = :site_id
                    AND org_id = :org_id
                    AND time >= NOW() - INTERVAL '5 minutes'
            """), {"site_id": site_id, "org_id": org_id})

            row = result.fetchone()
            if not row:
                return {}

            return {
                "miner_count": row.miner_count or 0,
                "total_hashrate_th": row.total_hashrate_th or 0,
                "avg_temperature": row.avg_temperature or 0,
                "max_temperature": row.max_temperature or 0,
                "total_power_kw": (row.total_power_watts or 0) / 1000,
                "total_accepted": row.total_accepted or 0,
                "total_rejected": row.total_rejected or 0,
            }

    @staticmethod
    async def get_org_summary(org_id: str) -> dict[str, Any]:
        """Get current summary metrics for an organization."""
        async with timescale_session_factory() as session:
            result = await session.execute(text("""
                SELECT
                    COUNT(DISTINCT miner_id) AS miner_count,
                    COUNT(DISTINCT site_id) AS site_count,
                    SUM(hashrate_th) AS total_hashrate_th,
                    AVG(temperature_avg) AS avg_temperature,
                    SUM(power_watts) AS total_power_watts
                FROM miner_metrics
                WHERE org_id = :org_id
                    AND time >= NOW() - INTERVAL '5 minutes'
            """), {"org_id": org_id})

            row = result.fetchone()
            if not row:
                return {}

            return {
                "miner_count": row.miner_count or 0,
                "site_count": row.site_count or 0,
                "total_hashrate_ph": (row.total_hashrate_th or 0) / 1000,
                "avg_temperature": row.avg_temperature or 0,
                "total_power_mw": (row.total_power_watts or 0) / 1_000_000,
            }


metrics_client = MetricsClient()
