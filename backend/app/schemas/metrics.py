"""Metrics schemas for time-series data."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class MinerMetrics(BaseModel):
    """Single miner metrics snapshot."""
    miner_id: UUID
    timestamp: datetime
    
    # Hashrate
    hashrate: float  # In TH/s for BTC miners
    hashrate_1m: float | None = None
    hashrate_5m: float | None = None
    hashrate_15m: float | None = None
    hashrate_avg: float | None = None
    
    # Temperature (Celsius)
    temp_chip_max: float | None = None
    temp_chip_avg: float | None = None
    temp_board_max: float | None = None
    temp_inlet: float | None = None
    temp_outlet: float | None = None
    
    # Fans (RPM or %)
    fan_speed_avg: int | None = None
    fan_speed_1: int | None = None
    fan_speed_2: int | None = None
    fan_speed_3: int | None = None
    fan_speed_4: int | None = None
    
    # Power
    power: float | None = None  # Watts
    voltage: float | None = None
    efficiency: float | None = None  # J/TH
    
    # Shares
    accepted: int | None = None
    rejected: int | None = None
    stale: int | None = None
    hw_errors: int | None = None
    
    # Uptime
    uptime: int | None = None  # seconds
    elapsed: int | None = None  # seconds since mining started
    
    # Pool status
    pool_url: str | None = None
    pool_user: str | None = None
    difficulty: float | None = None


class MetricsBatch(BaseModel):
    """Batch of metrics from an agent."""
    agent_id: UUID
    timestamp: datetime
    metrics: list[MinerMetrics]


class MetricsQuery(BaseModel):
    """Query parameters for metrics retrieval."""
    miner_ids: list[UUID] | None = None
    site_id: UUID | None = None
    start_time: datetime
    end_time: datetime
    interval: str = "1m"  # 1m, 5m, 15m, 1h, 1d
    metrics: list[str] | None = None  # Specific metrics to return


class MetricsResponse(BaseModel):
    """Metrics query response."""
    miner_id: UUID
    timestamps: list[datetime]
    hashrate: list[float | None] | None = None
    temperature: list[float | None] | None = None
    power: list[float | None] | None = None
    efficiency: list[float | None] | None = None
    fan_speed: list[int | None] | None = None


class AggregatedMetrics(BaseModel):
    """Aggregated metrics for dashboard."""
    total_hashrate: float
    total_power: float
    average_efficiency: float | None
    average_temperature: float | None
    online_count: int
    offline_count: int
    warning_count: int
    timestamp: datetime


class SiteMetrics(BaseModel):
    """Site-level aggregated metrics."""
    site_id: UUID
    site_name: str
    metrics: AggregatedMetrics
