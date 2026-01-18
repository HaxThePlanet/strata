"""Main miner simulator that ties all components together."""

import asyncio
from typing import Optional
import structlog

from .config import (
    MinerConfig,
    MinerType,
    MinerSpecs,
    MINER_SPECS,
    PowerMode,
    MinerState,
)
from .power.controller import PowerController
from .metrics.generator import MetricsGenerator, MinerMetrics
from .protocols.base import ProtocolHandler
from .protocols.cgminer import CGMinerProtocol
from .protocols.btminer import BTMinerProtocol
from .protocols.avalon import AvalonProtocol

logger = structlog.get_logger()


class MinerSimulator:
    """
    Complete miner simulator.

    Combines:
    - Power controller (state machine + curtailment)
    - Metrics generator (realistic metrics)
    - Protocol handler (CGMiner/BTMiner/Avalon)

    Usage:
        config = MinerConfig(
            id="miner-001",
            miner_type=MinerType.ANTMINER_S19_PRO,
            ip_address="0.0.0.0",
            port=4028,
        )
        simulator = MinerSimulator(config)
        await simulator.start()
    """

    def __init__(self, config: MinerConfig):
        self.config = config
        self.specs: MinerSpecs = MINER_SPECS[config.miner_type]

        # Initialize components
        self.power = PowerController(
            specs=self.specs,
            boot_time=config.boot_time_seconds,
            upfreq_time=config.upfreq_time_seconds,
        )

        self.metrics = MetricsGenerator(
            specs=self.specs,
            ambient_temp=config.ambient_temp,
            hashrate_variance=config.hashrate_variance,
            temp_variance=config.temp_variance,
        )

        # Initialize pools in metrics generator
        pools_config = [
            {"url": p.url, "user": p.user, "priority": p.priority}
            for p in config.pools
        ]
        self.metrics.set_pools(pools_config, config.active_pool)

        # Select protocol based on miner type
        self.protocol: ProtocolHandler = self._create_protocol()

        # State
        self._running = False
        self._tick_task: Optional[asyncio.Task] = None
        self._current_metrics: Optional[MinerMetrics] = None

    def _create_protocol(self) -> ProtocolHandler:
        """Create appropriate protocol handler based on miner type."""
        miner_type = self.config.miner_type

        # Whatsminer models use BTMiner
        if miner_type in [
            MinerType.WHATSMINER_M30S,
            MinerType.WHATSMINER_M50,
            MinerType.WHATSMINER_M60,
        ]:
            return BTMinerProtocol(self.config, self.power, self.metrics)

        # Avalon models use Avalon protocol
        elif miner_type in [
            MinerType.AVALON_A1266,
            MinerType.AVALON_A1466,
        ]:
            return AvalonProtocol(self.config, self.power, self.metrics)

        # Default to CGMiner for Antminer
        else:
            return CGMinerProtocol(self.config, self.power, self.metrics)

    @property
    def state(self) -> MinerState:
        """Get current miner state."""
        return self.power.state.miner_state

    @property
    def power_mode(self) -> PowerMode:
        """Get current power mode."""
        return self.power.mode

    @property
    def hashrate(self) -> float:
        """Get current hashrate in TH/s."""
        if self._current_metrics:
            return self._current_metrics.hashrate_5s_ths
        return 0.0

    @property
    def power_watts(self) -> float:
        """Get current power consumption in watts."""
        return self.power.state.current_power_watts

    async def start(self):
        """Start the miner simulator."""
        if self._running:
            return

        self._running = True

        # Set initial state based on config
        if self.config.state == MinerState.HASHING:
            # Start in hashing mode
            await self.power.power_on()
            # Wait for boot
            await asyncio.sleep(0.1)
            await self.power.set_normal_power()
            # Simulate already running
            self.power.state.uptime_seconds = 3600
            self.power.state.current_hashrate_pct = 100.0

        # Start power controller
        await self.power.start()

        # Start protocol server
        await self.protocol.start()

        # Start tick loop
        self._tick_task = asyncio.create_task(self._tick_loop())

        logger.info(
            "Miner simulator started",
            id=self.config.id,
            type=self.config.miner_type.value,
            ip=self.config.ip_address,
            port=self.config.port,
            protocol=self.protocol.protocol_name,
        )

    async def stop(self):
        """Stop the miner simulator."""
        if not self._running:
            return

        self._running = False

        # Stop tick loop
        if self._tick_task:
            self._tick_task.cancel()
            try:
                await self._tick_task
            except asyncio.CancelledError:
                pass

        # Stop protocol server
        await self.protocol.stop()

        # Stop power controller
        await self.power.stop()

        logger.info("Miner simulator stopped", id=self.config.id)

    async def _tick_loop(self):
        """Main simulation loop."""
        tick_interval = 1.0

        while self._running:
            try:
                # Update power state
                await self.power.tick(tick_interval)

                # Generate metrics
                self._current_metrics = self.metrics.generate(
                    self.power.state,
                    tick_interval,
                )

                # Update protocol with current metrics
                self.protocol.update_metrics(self._current_metrics)

                await asyncio.sleep(tick_interval)

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Tick loop error", error=str(e))
                await asyncio.sleep(tick_interval)

    # Direct control methods (for testing/UI)

    async def power_on(self) -> bool:
        """Power on the miner."""
        return await self.power.power_on()

    async def power_off(self) -> bool:
        """Power off the miner."""
        return await self.power.power_off()

    async def reboot(self) -> bool:
        """Reboot the miner."""
        return await self.power.reboot()

    async def set_power_mode(self, mode: str) -> bool:
        """Set power mode (low/normal/high)."""
        mode_lower = mode.lower()
        if mode_lower == "low":
            return await self.power.set_low_power()
        elif mode_lower == "normal":
            return await self.power.set_normal_power()
        elif mode_lower == "high":
            return await self.power.set_high_power()
        return False

    async def curtail(self, target_pct: float, duration_seconds: Optional[int] = None) -> bool:
        """Start curtailment."""
        return await self.power.curtail(target_pct, duration_seconds)

    async def release_curtailment(self) -> bool:
        """Release curtailment."""
        return await self.power.release_curtailment()

    def get_metrics(self) -> Optional[MinerMetrics]:
        """Get current metrics snapshot."""
        return self._current_metrics

    def get_status(self) -> dict:
        """Get miner status summary."""
        m = self._current_metrics
        return {
            "id": self.config.id,
            "type": self.config.miner_type.value,
            "model": self.specs.model,
            "ip": self.config.ip_address,
            "port": self.config.port,
            "protocol": self.protocol.protocol_name,
            "state": self.state.value,
            "power_mode": self.power_mode.value,
            "hashrate_ths": m.hashrate_5s_ths if m else 0,
            "power_watts": m.power_watts if m else 0,
            "temp_avg": m.temp_avg if m else 0,
            "uptime_seconds": m.uptime_seconds if m else 0,
        }
