-- Create TimescaleDB extension
CREATE EXTENSION IF NOT EXISTS timescaledb;

-- Create miner_metrics hypertable
CREATE TABLE IF NOT EXISTS miner_metrics (
    time TIMESTAMPTZ NOT NULL,
    miner_id UUID NOT NULL,
    hashrate DOUBLE PRECISION,
    hashrate_avg DOUBLE PRECISION,
    temp_chip_max DOUBLE PRECISION,
    temp_chip_avg DOUBLE PRECISION,
    temp_board_max DOUBLE PRECISION,
    fan_speed_avg INTEGER,
    power DOUBLE PRECISION,
    efficiency DOUBLE PRECISION,
    accepted BIGINT,
    rejected BIGINT,
    hw_errors INTEGER,
    uptime INTEGER
);

-- Convert to hypertable
SELECT create_hypertable('miner_metrics', 'time', if_not_exists => TRUE);

-- Create indexes
CREATE INDEX IF NOT EXISTS idx_miner_metrics_miner_id ON miner_metrics (miner_id, time DESC);

-- Create continuous aggregates for dashboard
CREATE MATERIALIZED VIEW IF NOT EXISTS miner_metrics_1h
WITH (timescaledb.continuous) AS
SELECT
    time_bucket('1 hour', time) AS bucket,
    miner_id,
    AVG(hashrate) as avg_hashrate,
    MAX(hashrate) as max_hashrate,
    AVG(temp_chip_max) as avg_temperature,
    MAX(temp_chip_max) as max_temperature,
    AVG(power) as avg_power,
    SUM(accepted) as total_accepted,
    SUM(rejected) as total_rejected
FROM miner_metrics
GROUP BY bucket, miner_id
WITH NO DATA;

-- Refresh policy for continuous aggregate
SELECT add_continuous_aggregate_policy('miner_metrics_1h',
    start_offset => INTERVAL '3 hours',
    end_offset => INTERVAL '1 hour',
    schedule_interval => INTERVAL '1 hour',
    if_not_exists => TRUE);

-- Retention policy (30 days for raw data)
SELECT add_retention_policy('miner_metrics', INTERVAL '30 days', if_not_exists => TRUE);

-- Compression policy (compress data older than 7 days)
ALTER TABLE miner_metrics SET (
    timescaledb.compress,
    timescaledb.compress_segmentby = 'miner_id'
);

SELECT add_compression_policy('miner_metrics', INTERVAL '7 days', if_not_exists => TRUE);
