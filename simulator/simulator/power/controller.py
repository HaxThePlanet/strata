"""High-level power controller for miner simulation."""

import asyncio
from dataclasses import dataclass
from datetime import datetime, time as dt_time
from typing import Optional
import structlog

from ..config import PowerMode, MinerSpecs
from .state_machine import PowerStateMachine, PowerState

logger = structlog.get_logger()


@dataclass
class CurtailmentSchedule:
    """Scheduled curtailment window."""
    start_time: dt_time      # Daily start time (e.g., 14:00)
    end_time: dt_time        # Daily end time (e.g., 18:00)
    target_pct: float        # Target power percentage
    days: list[int]          # Days of week (0=Monday, 6=Sunday)
    enabled: bool = True
    name: str = "default"


@dataclass
class DemandResponseEvent:
    """External demand response event."""
    event_id: str
    target_pct: float
    start_time: datetime
    end_time: datetime
    source: str = "grid_operator"
    mandatory: bool = False


class PowerController:
    """
    High-level power controller that wraps the state machine.

    Provides:
    - Scheduled curtailment windows
    - Demand response event handling
    - Power mode presets
    - Coordinated startup/shutdown
    """

    def __init__(self, specs: MinerSpecs, boot_time: int = 180, upfreq_time: int = 600):
        self.specs = specs
        self.state_machine = PowerStateMachine(
            specs=specs,
            boot_time=boot_time,
            upfreq_time=upfreq_time,
            on_state_change=self._on_state_change,
        )
        self.curtailment_schedules: list[CurtailmentSchedule] = []
        self.active_dr_events: dict[str, DemandResponseEvent] = {}
        self._schedule_task: Optional[asyncio.Task] = None
        self._callbacks: list = []

    @property
    def state(self) -> PowerState:
        """Get current power state."""
        return self.state_machine.state

    @property
    def mode(self) -> PowerMode:
        """Get current power mode."""
        return self.state_machine.state.mode

    def add_callback(self, callback):
        """Add state change callback."""
        self._callbacks.append(callback)

    async def _on_state_change(self, state: PowerState):
        """Internal state change handler."""
        for callback in self._callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(state)
                else:
                    callback(state)
            except Exception as e:
                logger.error("Callback error", error=str(e))

    # Basic power operations

    async def power_on(self) -> bool:
        """Power on the miner."""
        return await self.state_machine.power_on()

    async def power_off(self) -> bool:
        """Power off the miner."""
        return await self.state_machine.power_off()

    async def reboot(self) -> bool:
        """Reboot the miner."""
        return await self.state_machine.reboot()

    async def restart_mining(self) -> bool:
        """Restart mining software without full reboot."""
        logger.info("Restarting mining software")
        # Brief pause in hashing
        prev_hashrate = self.state.current_hashrate_pct
        self.state_machine.state.current_hashrate_pct = 0
        await asyncio.sleep(2)  # Simulate restart
        self.state_machine.state.upfreq_start_time = asyncio.get_event_loop().time()
        return True

    # Power mode operations

    async def set_low_power(self) -> bool:
        """Set low power mode."""
        return await self.state_machine.set_power_mode(PowerMode.LOW)

    async def set_normal_power(self) -> bool:
        """Set normal power mode."""
        return await self.state_machine.set_power_mode(PowerMode.NORMAL)

    async def set_high_power(self) -> bool:
        """Set high power mode."""
        return await self.state_machine.set_power_mode(PowerMode.HIGH)

    async def set_standby(self) -> bool:
        """Set standby mode (PSU on, not mining)."""
        return await self.state_machine.set_power_mode(PowerMode.STANDBY)

    # Curtailment operations

    async def curtail(self, target_pct: float, duration_seconds: Optional[int] = None) -> bool:
        """
        Start immediate curtailment.

        Args:
            target_pct: Target power as percentage (0-100)
            duration_seconds: Duration in seconds, None for indefinite
        """
        return await self.state_machine.start_curtailment(target_pct, duration_seconds)

    async def release_curtailment(self, restore_mode: PowerMode = PowerMode.NORMAL) -> bool:
        """Release curtailment and restore normal operation."""
        return await self.state_machine.end_curtailment(restore_mode)

    # Schedule management

    def add_curtailment_schedule(self, schedule: CurtailmentSchedule):
        """Add a recurring curtailment schedule."""
        self.curtailment_schedules.append(schedule)
        logger.info(
            "Curtailment schedule added",
            name=schedule.name,
            start=str(schedule.start_time),
            end=str(schedule.end_time),
            target_pct=schedule.target_pct,
        )

    def remove_curtailment_schedule(self, name: str) -> bool:
        """Remove a curtailment schedule by name."""
        for i, schedule in enumerate(self.curtailment_schedules):
            if schedule.name == name:
                self.curtailment_schedules.pop(i)
                logger.info("Curtailment schedule removed", name=name)
                return True
        return False

    def _is_in_schedule_window(self, schedule: CurtailmentSchedule, now: datetime) -> bool:
        """Check if current time is within a schedule window."""
        if not schedule.enabled:
            return False

        if now.weekday() not in schedule.days:
            return False

        current_time = now.time()

        # Handle overnight windows (e.g., 22:00 - 06:00)
        if schedule.start_time <= schedule.end_time:
            return schedule.start_time <= current_time <= schedule.end_time
        else:
            return current_time >= schedule.start_time or current_time <= schedule.end_time

    # Demand response

    async def handle_demand_response(self, event: DemandResponseEvent) -> bool:
        """
        Handle an external demand response event.

        Args:
            event: Demand response event details
        """
        now = datetime.now()

        if event.end_time <= now:
            logger.warning("DR event already expired", event_id=event.event_id)
            return False

        self.active_dr_events[event.event_id] = event

        # Calculate duration until end
        duration = int((event.end_time - now).total_seconds())

        logger.info(
            "Demand response event received",
            event_id=event.event_id,
            target_pct=event.target_pct,
            duration_seconds=duration,
            source=event.source,
        )

        # Apply curtailment
        return await self.curtail(event.target_pct, duration)

    async def cancel_demand_response(self, event_id: str) -> bool:
        """Cancel an active demand response event."""
        if event_id not in self.active_dr_events:
            return False

        del self.active_dr_events[event_id]
        logger.info("Demand response event cancelled", event_id=event_id)

        # Check if other DR events are active
        if not self.active_dr_events:
            await self.release_curtailment()

        return True

    # Lifecycle

    async def start(self):
        """Start the power controller and schedule checker."""
        self._schedule_task = asyncio.create_task(self._schedule_loop())
        logger.info("Power controller started")

    async def stop(self):
        """Stop the power controller."""
        if self._schedule_task:
            self._schedule_task.cancel()
            try:
                await self._schedule_task
            except asyncio.CancelledError:
                pass
        logger.info("Power controller stopped")

    async def tick(self, elapsed: float = 1.0):
        """Update power state based on elapsed time."""
        await self.state_machine.tick(elapsed)

    async def _schedule_loop(self):
        """Background loop to check curtailment schedules."""
        while True:
            try:
                await asyncio.sleep(60)  # Check every minute
                await self._check_schedules()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Schedule loop error", error=str(e))

    async def _check_schedules(self):
        """Check and apply curtailment schedules."""
        now = datetime.now()
        in_any_window = False
        lowest_target = 100.0

        for schedule in self.curtailment_schedules:
            if self._is_in_schedule_window(schedule, now):
                in_any_window = True
                lowest_target = min(lowest_target, schedule.target_pct)

        # Also check DR events
        for event in list(self.active_dr_events.values()):
            if event.start_time <= now <= event.end_time:
                in_any_window = True
                lowest_target = min(lowest_target, event.target_pct)
            elif now > event.end_time:
                # Clean up expired event
                del self.active_dr_events[event.event_id]

        # Apply or release curtailment
        if in_any_window and self.mode != PowerMode.CURTAILED:
            await self.curtail(lowest_target)
        elif not in_any_window and self.mode == PowerMode.CURTAILED:
            await self.release_curtailment()


# Preset power profiles
class PowerProfiles:
    """Common power configuration presets."""

    @staticmethod
    def eco_mode(controller: PowerController) -> list[CurtailmentSchedule]:
        """
        Eco mode: Reduce power during peak hours.
        Runs at 70% during 2-6 PM weekdays.
        """
        return [
            CurtailmentSchedule(
                name="eco_peak_hours",
                start_time=dt_time(14, 0),
                end_time=dt_time(18, 0),
                target_pct=70.0,
                days=[0, 1, 2, 3, 4],  # Monday-Friday
            )
        ]

    @staticmethod
    def night_boost(controller: PowerController) -> list[CurtailmentSchedule]:
        """
        Night boost: Run at high power during cheap electricity hours.
        Normal during day, high power 10 PM - 6 AM.
        """
        # This is actually the inverse - we want HIGH during night
        # Implement as: curtail during day
        return [
            CurtailmentSchedule(
                name="day_reduction",
                start_time=dt_time(6, 0),
                end_time=dt_time(22, 0),
                target_pct=85.0,  # Slight reduction during day
                days=[0, 1, 2, 3, 4, 5, 6],
            )
        ]

    @staticmethod
    def demand_response_ready() -> list[CurtailmentSchedule]:
        """
        Demand response ready: Prepared for grid events.
        No scheduled curtailment, but controller ready for DR signals.
        """
        return []
