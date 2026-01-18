"""Realistic metrics generation for miner simulation."""

import random
import time
from dataclasses import dataclass, field
from typing import Optional
import numpy as np
import structlog

from ..config import MinerSpecs, MinerState, PowerMode, ErrorCondition
from ..power.state_machine import PowerState

logger = structlog.get_logger()


@dataclass
class BoardMetrics:
    """Metrics for a single hashboard."""
    board_id: int
    chips_detected: int
    chips_expected: int
    hashrate_ths: float
    temp_pcb: float          # PCB temperature
    temp_chip: float         # Chip temperature (higher)
    frequency_mhz: int
    voltage: float
    hardware_errors: int = 0
    accepted_shares: int = 0
    rejected_shares: int = 0
    is_healthy: bool = True
    error_codes: list[int] = field(default_factory=list)


@dataclass
class FanMetrics:
    """Metrics for a fan."""
    fan_id: int
    rpm: int
    rpm_target: int
    duty_cycle_pct: float
    is_healthy: bool = True


@dataclass
class PSUMetrics:
    """Power supply metrics."""
    model: str = "APW12"
    power_in_watts: float = 0.0
    power_out_watts: float = 0.0
    voltage_in: float = 220.0
    voltage_out: float = 12.5
    current_in: float = 0.0
    current_out: float = 0.0
    efficiency_pct: float = 93.0
    temp_1: float = 45.0
    temp_2: float = 48.0
    fan_rpm: int = 3000


@dataclass
class PoolMetrics:
    """Pool connection metrics."""
    pool_id: int
    url: str
    user: str
    status: str = "Alive"
    priority: int = 0
    accepted: int = 0
    rejected: int = 0
    stale: int = 0
    difficulty: float = 65536.0
    last_share_time: float = 0.0
    getworks: int = 0
    is_active: bool = False


@dataclass
class MinerMetrics:
    """Complete metrics snapshot for a miner."""
    timestamp: float = field(default_factory=time.time)

    # Summary metrics
    hashrate_1s_ths: float = 0.0
    hashrate_5s_ths: float = 0.0
    hashrate_1m_ths: float = 0.0
    hashrate_5m_ths: float = 0.0
    hashrate_15m_ths: float = 0.0
    hashrate_avg_ths: float = 0.0

    # Temperature (aggregate)
    temp_avg: float = 0.0
    temp_max: float = 0.0
    temp_min: float = 0.0
    temp_chip_avg: float = 0.0
    temp_chip_max: float = 0.0
    env_temp: float = 25.0

    # Power
    power_watts: float = 0.0
    power_efficiency: float = 0.0  # J/TH
    voltage: float = 12.5
    frequency_avg: int = 0

    # Fans
    fan_speed_avg: int = 0
    fan_speed_in: int = 0
    fan_speed_out: int = 0

    # Work stats
    uptime_seconds: int = 0
    elapsed_seconds: int = 0
    accepted_shares: int = 0
    rejected_shares: int = 0
    stale_shares: int = 0
    hardware_errors: int = 0
    difficulty_accepted: float = 0.0
    best_share: int = 0

    # Component metrics
    boards: list[BoardMetrics] = field(default_factory=list)
    fans: list[FanMetrics] = field(default_factory=list)
    psu: PSUMetrics = field(default_factory=PSUMetrics)
    pools: list[PoolMetrics] = field(default_factory=list)

    # Status
    miner_state: MinerState = MinerState.OFFLINE
    power_mode: PowerMode = PowerMode.OFF
    errors: list[ErrorCondition] = field(default_factory=list)


class MetricsGenerator:
    """
    Generates realistic miner metrics with proper variance and correlations.

    Features:
    - Hashrate variance based on chip quality distribution
    - Temperature correlation with power and ambient
    - Fan speed response to temperature
    - Realistic share acceptance rates
    - Hardware error injection
    """

    def __init__(
        self,
        specs: MinerSpecs,
        ambient_temp: float = 25.0,
        hashrate_variance: float = 0.03,
        temp_variance: float = 2.0,
    ):
        self.specs = specs
        self.ambient_temp = ambient_temp
        self.hashrate_variance = hashrate_variance
        self.temp_variance = temp_variance

        # Running state
        self._accepted_shares = 0
        self._rejected_shares = 0
        self._stale_shares = 0
        self._hardware_errors = 0
        self._best_share = 0
        self._difficulty_accepted = 0.0
        self._start_time = time.time()

        # Moving averages for hashrate
        self._hashrate_samples: list[float] = []
        self._max_samples = 900  # 15 minutes at 1s intervals

        # Board-specific state (some variance per board)
        self._board_quality = [
            random.gauss(1.0, 0.02) for _ in range(specs.hashboards)
        ]

        # Initialize pool metrics
        self._pool_metrics: list[PoolMetrics] = []

    def set_pools(self, pools: list[dict], active_pool: int = 0):
        """Configure pool metrics."""
        self._pool_metrics = []
        for i, pool in enumerate(pools):
            self._pool_metrics.append(PoolMetrics(
                pool_id=i,
                url=pool.get("url", ""),
                user=pool.get("user", ""),
                priority=pool.get("priority", i),
                is_active=(i == active_pool),
            ))

    def _generate_hashrate(self, power_state: PowerState) -> float:
        """Generate current hashrate with realistic variance."""
        if power_state.miner_state in [MinerState.OFFLINE, MinerState.BOOTING]:
            return 0.0

        # Base hashrate from specs and current power percentage
        base_hashrate = self.specs.hashrate_th * (power_state.current_hashrate_pct / 100.0)

        # Add gaussian noise
        variance = base_hashrate * self.hashrate_variance
        hashrate = random.gauss(base_hashrate, variance)

        return max(0.0, hashrate)

    def _generate_board_metrics(
        self,
        power_state: PowerState,
        total_hashrate: float,
    ) -> list[BoardMetrics]:
        """Generate per-board metrics."""
        boards = []

        if power_state.miner_state in [MinerState.OFFLINE, MinerState.BOOTING]:
            # Return empty/offline boards
            for i in range(self.specs.hashboards):
                boards.append(BoardMetrics(
                    board_id=i,
                    chips_detected=0,
                    chips_expected=self.specs.chips_per_board,
                    hashrate_ths=0.0,
                    temp_pcb=self.ambient_temp,
                    temp_chip=self.ambient_temp,
                    frequency_mhz=0,
                    voltage=0.0,
                    is_healthy=False,
                ))
            return boards

        # Distribute hashrate among boards based on quality factor
        total_quality = sum(self._board_quality)
        base_frequency = 500  # MHz

        for i in range(self.specs.hashboards):
            quality = self._board_quality[i]
            board_hashrate = total_hashrate * (quality / total_quality)

            # Temperature increases with hashrate/power
            # Chip temp is typically 10-20C above PCB temp
            power_factor = power_state.current_hashrate_pct / 100.0
            base_temp = self.ambient_temp + (40 * power_factor)  # Up to 40C above ambient at full power
            temp_pcb = base_temp + random.gauss(0, self.temp_variance)
            temp_chip = temp_pcb + random.uniform(8, 15)

            # Some chips may be missing (simulate real-world conditions)
            chips_missing = random.choices([0, 0, 0, 0, 1, 2], weights=[80, 10, 5, 3, 1, 1])[0]
            chips_detected = self.specs.chips_per_board - chips_missing

            # Frequency scales with power mode
            frequency = int(base_frequency * power_factor * quality)

            boards.append(BoardMetrics(
                board_id=i,
                chips_detected=chips_detected,
                chips_expected=self.specs.chips_per_board,
                hashrate_ths=board_hashrate,
                temp_pcb=round(temp_pcb, 1),
                temp_chip=round(temp_chip, 1),
                frequency_mhz=frequency,
                voltage=round(12.0 + random.uniform(-0.3, 0.3), 2),
                hardware_errors=random.choices([0, 0, 0, 1], weights=[97, 1, 1, 1])[0],
                is_healthy=chips_missing < 3 and temp_chip < self.specs.max_temp,
            ))

        return boards

    def _generate_fan_metrics(self, boards: list[BoardMetrics]) -> list[FanMetrics]:
        """Generate fan metrics based on temperature."""
        if not boards or all(b.temp_chip == self.ambient_temp for b in boards):
            # Miner off - fans at minimum or off
            return [
                FanMetrics(
                    fan_id=i,
                    rpm=0,
                    rpm_target=0,
                    duty_cycle_pct=0,
                    is_healthy=True,
                )
                for i in range(self.specs.fans)
            ]

        max_temp = max(b.temp_chip for b in boards)

        # Fan speed calculation: linear scale based on temperature
        # At 50C: ~30% duty, at 80C: ~100% duty
        temp_range = self.specs.max_temp - 50
        temp_above_baseline = max(0, max_temp - 50)
        duty_cycle = min(100, 30 + (70 * temp_above_baseline / temp_range))

        # Convert to RPM
        rpm_range = self.specs.max_fan_speed - self.specs.min_fan_speed
        target_rpm = int(self.specs.min_fan_speed + (rpm_range * duty_cycle / 100))

        fans = []
        for i in range(self.specs.fans):
            # Add some variance between fans
            actual_rpm = int(target_rpm * random.uniform(0.95, 1.05))
            fans.append(FanMetrics(
                fan_id=i,
                rpm=actual_rpm,
                rpm_target=target_rpm,
                duty_cycle_pct=round(duty_cycle, 1),
                is_healthy=actual_rpm > self.specs.min_fan_speed * 0.5,
            ))

        return fans

    def _generate_psu_metrics(self, power_state: PowerState) -> PSUMetrics:
        """Generate PSU metrics."""
        power_out = power_state.current_power_watts
        efficiency = 0.93 + random.uniform(-0.02, 0.02)
        power_in = power_out / efficiency if efficiency > 0 else 0

        voltage_in = 220 + random.uniform(-5, 5)
        current_in = power_in / voltage_in if voltage_in > 0 else 0

        voltage_out = 12.5 + random.uniform(-0.2, 0.2)
        current_out = power_out / voltage_out if voltage_out > 0 else 0

        # PSU temp correlates with power
        psu_base_temp = 35 + (25 * power_out / self.specs.power_watts) if self.specs.power_watts > 0 else 35

        return PSUMetrics(
            model="APW12",
            power_in_watts=round(power_in, 1),
            power_out_watts=round(power_out, 1),
            voltage_in=round(voltage_in, 1),
            voltage_out=round(voltage_out, 2),
            current_in=round(current_in, 2),
            current_out=round(current_out, 1),
            efficiency_pct=round(efficiency * 100, 1),
            temp_1=round(psu_base_temp + random.uniform(-2, 2), 1),
            temp_2=round(psu_base_temp + 3 + random.uniform(-2, 2), 1),
            fan_rpm=int(2000 + (2000 * power_out / self.specs.power_watts)) if self.specs.power_watts > 0 else 0,
        )

    def _update_share_stats(self, hashrate: float, elapsed: float):
        """Update share statistics based on hashrate."""
        if hashrate <= 0:
            return

        # Approximate shares per second based on hashrate and difficulty
        # This is simplified - real calculation depends on pool difficulty
        base_difficulty = 65536
        shares_per_th_per_hour = 3600 / (base_difficulty / 1e12)
        expected_shares = hashrate * shares_per_th_per_hour * (elapsed / 3600)

        # Add some randomness
        actual_shares = int(expected_shares * random.uniform(0.8, 1.2))

        if actual_shares > 0:
            # 98% acceptance rate
            accepted = int(actual_shares * 0.98)
            rejected = int(actual_shares * 0.015)
            stale = actual_shares - accepted - rejected

            self._accepted_shares += accepted
            self._rejected_shares += rejected
            self._stale_shares += stale
            self._difficulty_accepted += accepted * base_difficulty

            # Occasional hardware error
            if random.random() < 0.001:
                self._hardware_errors += 1

            # Update best share (log-normal distribution)
            if random.random() < 0.01:  # 1% chance of new best
                new_best = int(base_difficulty * random.lognormvariate(3, 1.5))
                self._best_share = max(self._best_share, new_best)

    def _update_pool_metrics(self, elapsed: float):
        """Update pool metrics."""
        for pool in self._pool_metrics:
            if pool.is_active:
                # Increment stats for active pool
                pool.accepted = self._accepted_shares
                pool.rejected = self._rejected_shares
                pool.stale = self._stale_shares
                pool.last_share_time = time.time()
                pool.getworks += int(elapsed)  # Approximate

    def generate(self, power_state: PowerState, elapsed: float = 1.0) -> MinerMetrics:
        """
        Generate a complete metrics snapshot.

        Args:
            power_state: Current power state from state machine
            elapsed: Time since last generation in seconds

        Returns:
            Complete MinerMetrics snapshot
        """
        # Generate hashrate
        hashrate = self._generate_hashrate(power_state)

        # Update hashrate moving averages
        self._hashrate_samples.append(hashrate)
        if len(self._hashrate_samples) > self._max_samples:
            self._hashrate_samples.pop(0)

        # Calculate averages
        def avg_last_n(n: int) -> float:
            samples = self._hashrate_samples[-n:] if len(self._hashrate_samples) >= n else self._hashrate_samples
            return sum(samples) / len(samples) if samples else 0.0

        hashrate_5s = avg_last_n(5)
        hashrate_1m = avg_last_n(60)
        hashrate_5m = avg_last_n(300)
        hashrate_15m = avg_last_n(900)

        # Generate component metrics
        boards = self._generate_board_metrics(power_state, hashrate)
        fans = self._generate_fan_metrics(boards)
        psu = self._generate_psu_metrics(power_state)

        # Update share stats
        self._update_share_stats(hashrate, elapsed)
        self._update_pool_metrics(elapsed)

        # Calculate aggregate temperatures
        if boards and any(b.temp_chip > self.ambient_temp for b in boards):
            temps_pcb = [b.temp_pcb for b in boards]
            temps_chip = [b.temp_chip for b in boards]
            temp_avg = sum(temps_pcb) / len(temps_pcb)
            temp_chip_avg = sum(temps_chip) / len(temps_chip)
            temp_max = max(temps_pcb)
            temp_chip_max = max(temps_chip)
            temp_min = min(temps_pcb)
        else:
            temp_avg = temp_max = temp_min = self.ambient_temp
            temp_chip_avg = temp_chip_max = self.ambient_temp

        # Calculate efficiency (J/TH)
        efficiency = power_state.current_power_watts / hashrate if hashrate > 0 else 0

        # Fan averages
        fan_speeds = [f.rpm for f in fans]
        fan_speed_avg = sum(fan_speeds) // len(fan_speeds) if fan_speeds else 0

        # Frequency average
        freqs = [b.frequency_mhz for b in boards if b.frequency_mhz > 0]
        freq_avg = sum(freqs) // len(freqs) if freqs else 0

        return MinerMetrics(
            timestamp=time.time(),
            hashrate_1s_ths=round(hashrate, 2),
            hashrate_5s_ths=round(hashrate_5s, 2),
            hashrate_1m_ths=round(hashrate_1m, 2),
            hashrate_5m_ths=round(hashrate_5m, 2),
            hashrate_15m_ths=round(hashrate_15m, 2),
            hashrate_avg_ths=round(avg_last_n(len(self._hashrate_samples)), 2),
            temp_avg=round(temp_avg, 1),
            temp_max=round(temp_max, 1),
            temp_min=round(temp_min, 1),
            temp_chip_avg=round(temp_chip_avg, 1),
            temp_chip_max=round(temp_chip_max, 1),
            env_temp=self.ambient_temp,
            power_watts=round(power_state.current_power_watts, 1),
            power_efficiency=round(efficiency, 2),
            voltage=round(psu.voltage_out, 2),
            frequency_avg=freq_avg,
            fan_speed_avg=fan_speed_avg,
            fan_speed_in=fans[0].rpm if fans else 0,
            fan_speed_out=fans[-1].rpm if fans else 0,
            uptime_seconds=power_state.uptime_seconds,
            elapsed_seconds=int(time.time() - self._start_time),
            accepted_shares=self._accepted_shares,
            rejected_shares=self._rejected_shares,
            stale_shares=self._stale_shares,
            hardware_errors=self._hardware_errors,
            difficulty_accepted=self._difficulty_accepted,
            best_share=self._best_share,
            boards=boards,
            fans=fans,
            psu=psu,
            pools=self._pool_metrics.copy(),
            miner_state=power_state.miner_state,
            power_mode=power_state.mode,
        )
