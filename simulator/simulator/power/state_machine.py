"""Power state machine for miner simulation."""

import asyncio
import time
from dataclasses import dataclass, field
from typing import Callable, Optional
import structlog

from ..config import PowerMode, MinerState, MinerSpecs

logger = structlog.get_logger()


@dataclass
class PowerState:
    """Current power state of a miner."""
    mode: PowerMode = PowerMode.NORMAL
    miner_state: MinerState = MinerState.HASHING

    # Timing
    last_state_change: float = field(default_factory=time.time)
    boot_start_time: Optional[float] = None
    upfreq_start_time: Optional[float] = None
    uptime_seconds: int = 0

    # Power metrics
    current_power_watts: float = 0.0
    target_power_watts: float = 0.0

    # Hashrate ramping
    current_hashrate_pct: float = 0.0  # 0-100% of nominal
    target_hashrate_pct: float = 100.0

    # Curtailment
    curtailment_active: bool = False
    curtailment_target_pct: float = 100.0  # Target power as % of normal
    curtailment_end_time: Optional[float] = None


class PowerStateMachine:
    """
    State machine for miner power control.

    Handles:
    - Power on/off sequences
    - Mode transitions (low/normal/high)
    - Curtailment events
    - Hashrate ramping during startup
    - Realistic power consumption modeling
    """

    # Valid state transitions
    VALID_TRANSITIONS = {
        PowerMode.OFF: [PowerMode.STANDBY],
        PowerMode.STANDBY: [PowerMode.OFF, PowerMode.LOW, PowerMode.NORMAL, PowerMode.HIGH],
        PowerMode.LOW: [PowerMode.OFF, PowerMode.STANDBY, PowerMode.NORMAL, PowerMode.HIGH, PowerMode.CURTAILED],
        PowerMode.NORMAL: [PowerMode.OFF, PowerMode.STANDBY, PowerMode.LOW, PowerMode.HIGH, PowerMode.CURTAILED],
        PowerMode.HIGH: [PowerMode.OFF, PowerMode.STANDBY, PowerMode.LOW, PowerMode.NORMAL, PowerMode.CURTAILED],
        PowerMode.CURTAILED: [PowerMode.OFF, PowerMode.STANDBY, PowerMode.LOW, PowerMode.NORMAL, PowerMode.HIGH],
    }

    def __init__(
        self,
        specs: MinerSpecs,
        boot_time: int = 180,
        upfreq_time: int = 600,
        on_state_change: Optional[Callable] = None,
    ):
        self.specs = specs
        self.boot_time = boot_time
        self.upfreq_time = upfreq_time
        self.on_state_change = on_state_change
        self.state = PowerState()
        self._lock = asyncio.Lock()

    def get_power_multiplier(self, mode: PowerMode) -> float:
        """Get power/hashrate multiplier for a power mode."""
        if mode == PowerMode.OFF:
            return 0.0
        elif mode == PowerMode.STANDBY:
            return 0.05  # Standby power ~5%
        elif mode == PowerMode.LOW:
            return self.specs.low_power_mult
        elif mode == PowerMode.HIGH:
            return self.specs.high_power_mult
        elif mode == PowerMode.CURTAILED:
            return self.state.curtailment_target_pct / 100.0
        else:  # NORMAL
            return 1.0

    async def power_on(self) -> bool:
        """Initiate power on sequence."""
        async with self._lock:
            if self.state.mode != PowerMode.OFF:
                logger.warning("Cannot power on - not in OFF state", current_mode=self.state.mode)
                return False

            self.state.mode = PowerMode.STANDBY
            self.state.miner_state = MinerState.BOOTING
            self.state.boot_start_time = time.time()
            self.state.last_state_change = time.time()
            self.state.current_hashrate_pct = 0.0
            self.state.uptime_seconds = 0

            logger.info("Power on initiated - booting")

            if self.on_state_change:
                await self.on_state_change(self.state)

            return True

    async def power_off(self) -> bool:
        """Power off the miner."""
        async with self._lock:
            prev_mode = self.state.mode
            self.state.mode = PowerMode.OFF
            self.state.miner_state = MinerState.OFFLINE
            self.state.current_power_watts = 0.0
            self.state.current_hashrate_pct = 0.0
            self.state.boot_start_time = None
            self.state.upfreq_start_time = None
            self.state.last_state_change = time.time()
            self.state.curtailment_active = False

            logger.info("Power off", previous_mode=prev_mode)

            if self.on_state_change:
                await self.on_state_change(self.state)

            return True

    async def set_power_mode(self, mode: PowerMode) -> bool:
        """Change power mode."""
        async with self._lock:
            if mode not in self.VALID_TRANSITIONS.get(self.state.mode, []):
                logger.warning(
                    "Invalid power mode transition",
                    current=self.state.mode,
                    requested=mode,
                )
                return False

            prev_mode = self.state.mode
            self.state.mode = mode
            self.state.last_state_change = time.time()

            # Calculate new target hashrate based on mode
            multiplier = self.get_power_multiplier(mode)
            self.state.target_hashrate_pct = multiplier * 100.0
            self.state.target_power_watts = self.specs.power_watts * multiplier

            # If transitioning to hashing mode from standby, start upfreq
            if prev_mode == PowerMode.STANDBY and mode in [PowerMode.LOW, PowerMode.NORMAL, PowerMode.HIGH]:
                self.state.upfreq_start_time = time.time()
                self.state.miner_state = MinerState.HASHING

            logger.info("Power mode changed", previous=prev_mode, new=mode)

            if self.on_state_change:
                await self.on_state_change(self.state)

            return True

    async def start_curtailment(self, target_pct: float, duration_seconds: Optional[int] = None) -> bool:
        """
        Start power curtailment.

        Args:
            target_pct: Target power as percentage of normal (e.g., 50 = 50% power)
            duration_seconds: Optional duration, None for indefinite
        """
        async with self._lock:
            if self.state.mode == PowerMode.OFF:
                logger.warning("Cannot curtail - miner is off")
                return False

            self.state.curtailment_active = True
            self.state.curtailment_target_pct = max(0.0, min(100.0, target_pct))
            self.state.mode = PowerMode.CURTAILED

            if duration_seconds:
                self.state.curtailment_end_time = time.time() + duration_seconds
            else:
                self.state.curtailment_end_time = None

            # Update targets
            multiplier = target_pct / 100.0
            self.state.target_hashrate_pct = multiplier * 100.0
            self.state.target_power_watts = self.specs.power_watts * multiplier

            logger.info(
                "Curtailment started",
                target_pct=target_pct,
                duration=duration_seconds,
            )

            if self.on_state_change:
                await self.on_state_change(self.state)

            return True

    async def end_curtailment(self, restore_mode: PowerMode = PowerMode.NORMAL) -> bool:
        """End curtailment and restore previous power mode."""
        async with self._lock:
            if not self.state.curtailment_active:
                return True

            self.state.curtailment_active = False
            self.state.curtailment_end_time = None
            self.state.mode = restore_mode

            multiplier = self.get_power_multiplier(restore_mode)
            self.state.target_hashrate_pct = multiplier * 100.0
            self.state.target_power_watts = self.specs.power_watts * multiplier

            logger.info("Curtailment ended", restored_mode=restore_mode)

            if self.on_state_change:
                await self.on_state_change(self.state)

            return True

    async def reboot(self) -> bool:
        """Reboot the miner (power cycle)."""
        logger.info("Reboot initiated")
        await self.power_off()
        # Small delay to simulate power cycle
        await asyncio.sleep(0.5)
        await self.power_on()
        # Auto-start in normal mode after boot
        asyncio.create_task(self._auto_start_after_boot())
        return True

    async def _auto_start_after_boot(self):
        """Automatically start mining after boot completes."""
        await asyncio.sleep(self.boot_time)
        if self.state.miner_state == MinerState.BOOTING:
            await self.set_power_mode(PowerMode.NORMAL)

    async def tick(self, elapsed_seconds: float = 1.0):
        """
        Update state based on elapsed time.

        Called periodically to:
        - Progress boot sequence
        - Ramp hashrate during upfreq
        - Check curtailment expiration
        - Update power consumption
        """
        async with self._lock:
            now = time.time()

            # Update uptime
            if self.state.miner_state not in [MinerState.OFFLINE, MinerState.BOOTING]:
                self.state.uptime_seconds += int(elapsed_seconds)

            # Handle boot sequence
            if self.state.miner_state == MinerState.BOOTING and self.state.boot_start_time:
                boot_elapsed = now - self.state.boot_start_time
                if boot_elapsed >= self.boot_time:
                    # Boot complete, transition to normal mode
                    self.state.miner_state = MinerState.HASHING
                    self.state.mode = PowerMode.NORMAL
                    self.state.upfreq_start_time = now
                    self.state.target_hashrate_pct = 100.0
                    logger.info("Boot complete, starting hashrate ramp")

            # Handle hashrate ramping during upfreq
            if self.state.upfreq_start_time and self.state.current_hashrate_pct < self.state.target_hashrate_pct:
                upfreq_elapsed = now - self.state.upfreq_start_time
                ramp_progress = min(1.0, upfreq_elapsed / self.upfreq_time)
                self.state.current_hashrate_pct = ramp_progress * self.state.target_hashrate_pct

                if ramp_progress >= 1.0:
                    self.state.upfreq_start_time = None
                    logger.info("Upfreq complete", hashrate_pct=self.state.current_hashrate_pct)

            # Handle hashrate reduction (mode change to lower power)
            elif self.state.current_hashrate_pct > self.state.target_hashrate_pct:
                # Instant reduction (safety feature)
                self.state.current_hashrate_pct = self.state.target_hashrate_pct

            # Update power consumption based on current hashrate
            if self.state.mode == PowerMode.OFF:
                self.state.current_power_watts = 0.0
            elif self.state.mode == PowerMode.STANDBY:
                self.state.current_power_watts = self.specs.power_watts * 0.05
            else:
                # Power scales roughly linearly with hashrate
                self.state.current_power_watts = (
                    self.specs.power_watts * (self.state.current_hashrate_pct / 100.0)
                )

            # Check curtailment expiration
            if self.state.curtailment_active and self.state.curtailment_end_time:
                if now >= self.state.curtailment_end_time:
                    # Release lock and end curtailment
                    self._lock.release()
                    try:
                        await self.end_curtailment()
                    finally:
                        await self._lock.acquire()
