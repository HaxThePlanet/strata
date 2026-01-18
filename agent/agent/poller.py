"""Metrics poller for collecting miner data."""

import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Callable, Awaitable
from uuid import UUID

import structlog

from agent.protocols.base import MinerMetrics
from agent.protocols.pyasic_adapter import PyasicAdapter

logger = structlog.get_logger()


@dataclass
class MinerTarget:
    """Target miner for polling."""
    id: UUID
    ip_address: str
    api_port: int = 4028
    api_password: str | None = None


@dataclass
class PollResult:
    """Result of a polling cycle."""
    timestamp: datetime
    total_miners: int
    successful: int
    failed: int
    metrics: list[tuple[UUID, MinerMetrics]]


class MetricsPoller:
    """Polls miners for metrics at regular intervals."""

    def __init__(
        self,
        targets: list[MinerTarget],
        batch_size: int = 100,
        timeout: float = 10.0,
    ):
        self.targets = {t.id: t for t in targets}
        self.batch_size = batch_size
        self.timeout = timeout
        self.adapter = PyasicAdapter()

    def update_targets(self, targets: list[MinerTarget]) -> None:
        """Update the list of polling targets."""
        self.targets = {t.id: t for t in targets}
        logger.info("Updated polling targets", count=len(self.targets))

    def add_target(self, target: MinerTarget) -> None:
        """Add a single polling target."""
        self.targets[target.id] = target

    def remove_target(self, miner_id: UUID) -> None:
        """Remove a polling target."""
        self.targets.pop(miner_id, None)

    async def _poll_miner(self, target: MinerTarget) -> tuple[UUID, MinerMetrics | None]:
        """Poll a single miner for metrics."""
        try:
            metrics = await self.adapter.get_metrics(
                ip=target.ip_address,
                port=target.api_port,
                password=target.api_password,
                timeout=self.timeout,
            )
            return (target.id, metrics)
        except Exception as e:
            logger.warning("Poll error", ip=target.ip_address, error=str(e))
            return (target.id, None)

    async def poll_all(self) -> PollResult:
        """Poll all configured miners."""
        timestamp = datetime.now(timezone.utc)
        targets = list(self.targets.values())
        
        logger.info("Starting poll cycle", miners=len(targets))
        
        results: list[tuple[UUID, MinerMetrics]] = []
        successful = 0
        failed = 0
        
        # Process in batches
        for i in range(0, len(targets), self.batch_size):
            batch = targets[i:i + self.batch_size]
            tasks = [self._poll_miner(t) for t in batch]
            batch_results = await asyncio.gather(*tasks)
            
            for miner_id, metrics in batch_results:
                if metrics and metrics.is_online:
                    results.append((miner_id, metrics))
                    successful += 1
                else:
                    failed += 1
                    # Include failed metrics with is_online=False
                    if metrics:
                        results.append((miner_id, metrics))

        logger.info(
            "Poll cycle complete",
            total=len(targets),
            successful=successful,
            failed=failed,
        )

        return PollResult(
            timestamp=timestamp,
            total_miners=len(targets),
            successful=successful,
            failed=failed,
            metrics=results,
        )

    async def poll_single(self, miner_id: UUID) -> MinerMetrics | None:
        """Poll a single miner by ID."""
        target = self.targets.get(miner_id)
        if not target:
            logger.warning("Miner not found in targets", miner_id=str(miner_id))
            return None
        
        _, metrics = await self._poll_miner(target)
        return metrics

    async def run_continuous(
        self,
        interval: int,
        callback: Callable[[PollResult], Awaitable[None]],
        stop_event: asyncio.Event | None = None,
    ) -> None:
        """
        Run continuous polling at the specified interval.
        
        Args:
            interval: Polling interval in seconds
            callback: Async callback to handle poll results
            stop_event: Event to signal stopping
        """
        logger.info("Starting continuous polling", interval=interval)
        
        while True:
            if stop_event and stop_event.is_set():
                logger.info("Stopping continuous polling")
                break
            
            try:
                result = await self.poll_all()
                await callback(result)
            except Exception as e:
                logger.error("Error in polling cycle", error=str(e))
            
            await asyncio.sleep(interval)
