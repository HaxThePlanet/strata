"""Configuration and data models for miner simulator."""

from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings


class MinerType(str, Enum):
    """Supported miner types."""
    ANTMINER_S9 = "antminer_s9"
    ANTMINER_S19 = "antminer_s19"
    ANTMINER_S19_PRO = "antminer_s19_pro"
    ANTMINER_S19_XP = "antminer_s19_xp"
    ANTMINER_S21 = "antminer_s21"
    WHATSMINER_M30S = "whatsminer_m30s"
    WHATSMINER_M50 = "whatsminer_m50"
    WHATSMINER_M60 = "whatsminer_m60"
    AVALON_A1266 = "avalon_a1266"
    AVALON_A1466 = "avalon_a1466"


class PowerMode(str, Enum):
    """Miner power modes."""
    OFF = "off"
    STANDBY = "standby"      # PSU on, not mining
    LOW = "low"              # ~70% power
    NORMAL = "normal"        # Standard operation
    HIGH = "high"            # Maximum performance
    CURTAILED = "curtailed"  # External curtailment active


class MinerState(str, Enum):
    """Miner operational states."""
    OFFLINE = "offline"
    BOOTING = "booting"
    HASHING = "hashing"
    ERROR = "error"
    UPDATING = "updating"


class PoolConfig(BaseModel):
    """Pool configuration."""
    url: str = "stratum+tcp://pool.example.com:3333"
    user: str = "worker.001"
    password: str = "x"
    priority: int = 0


class MinerSpecs(BaseModel):
    """Hardware specifications for a miner model."""
    model: str
    manufacturer: str
    algorithm: str = "SHA256"
    hashrate_th: float          # Nominal TH/s
    power_watts: int            # Nominal power consumption
    hashboards: int = 3
    chips_per_board: int = 114
    fans: int = 4
    max_temp: int = 85          # Chip temp threshold
    min_fan_speed: int = 1000
    max_fan_speed: int = 6000
    firmware_version: str = "1.0.0"
    # Power mode multipliers
    low_power_mult: float = 0.7
    high_power_mult: float = 1.1


# Predefined miner specifications
MINER_SPECS: dict[MinerType, MinerSpecs] = {
    MinerType.ANTMINER_S9: MinerSpecs(
        model="Antminer S9",
        manufacturer="Bitmain",
        hashrate_th=14.0,
        power_watts=1350,
        hashboards=3,
        chips_per_board=63,
        fans=2,
        max_temp=85,
        min_fan_speed=2000,
        max_fan_speed=6000,
        firmware_version="Antminer-S9-2019.09.01",
        low_power_mult=0.7,
        high_power_mult=1.05,
    ),
    MinerType.ANTMINER_S19: MinerSpecs(
        model="Antminer S19",
        manufacturer="Bitmain",
        hashrate_th=95.0,
        power_watts=3250,
        firmware_version="Antminer-S19-2023.06.01",
    ),
    MinerType.ANTMINER_S19_PRO: MinerSpecs(
        model="Antminer S19 Pro",
        manufacturer="Bitmain",
        hashrate_th=110.0,
        power_watts=3250,
        firmware_version="Antminer-S19Pro-2023.06.01",
    ),
    MinerType.ANTMINER_S19_XP: MinerSpecs(
        model="Antminer S19 XP",
        manufacturer="Bitmain",
        hashrate_th=140.0,
        power_watts=3010,
        firmware_version="Antminer-S19XP-2023.09.01",
    ),
    MinerType.ANTMINER_S21: MinerSpecs(
        model="Antminer S21",
        manufacturer="Bitmain",
        hashrate_th=200.0,
        power_watts=3500,
        firmware_version="Antminer-S21-2024.01.01",
    ),
    MinerType.WHATSMINER_M30S: MinerSpecs(
        model="Whatsminer M30S++",
        manufacturer="MicroBT",
        hashrate_th=112.0,
        power_watts=3472,
        firmware_version="20231201.22.REL",
    ),
    MinerType.WHATSMINER_M50: MinerSpecs(
        model="Whatsminer M50S",
        manufacturer="MicroBT",
        hashrate_th=126.0,
        power_watts=3276,
        firmware_version="20231215.18.REL",
    ),
    MinerType.WHATSMINER_M60: MinerSpecs(
        model="Whatsminer M60S",
        manufacturer="MicroBT",
        hashrate_th=186.0,
        power_watts=3422,
        firmware_version="20240115.10.REL",
    ),
    MinerType.AVALON_A1266: MinerSpecs(
        model="Avalon A1266",
        manufacturer="Canaan",
        hashrate_th=100.0,
        power_watts=3500,
        hashboards=4,
        chips_per_board=72,
        firmware_version="A1266-2023.12.01",
    ),
    MinerType.AVALON_A1466: MinerSpecs(
        model="Avalon A1466",
        manufacturer="Canaan",
        hashrate_th=150.0,
        power_watts=3300,
        hashboards=4,
        chips_per_board=72,
        firmware_version="A1466-2024.01.01",
    ),
}


class ErrorCondition(BaseModel):
    """Simulated error condition."""
    code: int
    message: str
    board: Optional[int] = None
    recoverable: bool = True


class MinerConfig(BaseModel):
    """Configuration for a single simulated miner."""
    id: str
    miner_type: MinerType = MinerType.ANTMINER_S19_PRO
    ip_address: str = "192.168.1.100"
    port: int = 4028
    mac_address: str = "AA:BB:CC:DD:EE:FF"
    serial_number: str = "SIM000001"
    hostname: str = "miner-sim-001"

    # Authentication (for BTMiner)
    password: str = "admin"

    # Initial state
    power_mode: PowerMode = PowerMode.NORMAL
    state: MinerState = MinerState.HASHING

    # Pool configuration
    pools: list[PoolConfig] = Field(default_factory=lambda: [
        PoolConfig(url="stratum+tcp://pool1.example.com:3333", user="worker.001", priority=0),
        PoolConfig(url="stratum+tcp://pool2.example.com:3333", user="worker.001", priority=1),
        PoolConfig(url="stratum+tcp://pool3.example.com:3333", user="worker.001", priority=2),
    ])
    active_pool: int = 0

    # Environment simulation
    ambient_temp: float = 25.0  # Ambient temperature in Celsius

    # Error injection
    inject_errors: list[ErrorCondition] = Field(default_factory=list)
    error_probability: float = 0.001  # Chance of random error per poll

    # Metrics variance
    hashrate_variance: float = 0.03   # ±3% hashrate variance
    temp_variance: float = 2.0        # ±2°C temperature variance

    # Behavior settings
    boot_time_seconds: int = 180      # Time to boot
    upfreq_time_seconds: int = 600    # Time to reach full hashrate


class SimulatorSettings(BaseSettings):
    """Global simulator settings."""

    # Network
    bind_address: str = "0.0.0.0"
    base_port: int = 4028
    control_api_port: int = 8080

    # Logging
    log_level: str = "INFO"
    log_format: str = "json"  # json or console

    # Simulation
    tick_interval: float = 1.0  # Seconds between state updates

    # State persistence
    state_file: Optional[str] = None

    class Config:
        env_prefix = "MINER_SIM_"
