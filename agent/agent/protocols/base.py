"""Base protocol interface for miner communication."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any


class MinerManufacturer(str, Enum):
    """Supported miner manufacturers."""
    BITMAIN = "bitmain"
    MICROBT = "microbt"
    CANAAN = "canaan"
    INNOSILICON = "innosilicon"
    GOLDSHELL = "goldshell"
    ICERIVER = "iceriver"
    OTHER = "other"


@dataclass
class MinerInfo:
    """Basic miner information from discovery."""
    ip_address: str
    mac_address: str | None = None
    manufacturer: MinerManufacturer = MinerManufacturer.OTHER
    model: str | None = None
    hostname: str | None = None
    serial_number: str | None = None
    firmware_version: str | None = None
    api_port: int = 4028


@dataclass
class MinerMetrics:
    """Miner metrics snapshot."""
    ip_address: str
    timestamp: datetime = field(default_factory=datetime.utcnow)
    
    # Hashrate (TH/s for SHA256, varies by algorithm)
    hashrate: float = 0.0
    hashrate_1m: float | None = None
    hashrate_5m: float | None = None
    hashrate_15m: float | None = None
    hashrate_avg: float | None = None
    hashrate_unit: str = "TH/s"
    
    # Temperature (Celsius)
    temp_chip_max: float | None = None
    temp_chip_avg: float | None = None
    temp_board_max: float | None = None
    temp_inlet: float | None = None
    temp_outlet: float | None = None
    
    # Fans (RPM)
    fan_speed_avg: int | None = None
    fan_speeds: list[int] = field(default_factory=list)
    
    # Power
    power: float | None = None  # Watts
    voltage: float | None = None
    efficiency: float | None = None  # J/TH
    
    # Shares
    accepted: int = 0
    rejected: int = 0
    stale: int = 0
    hw_errors: int = 0
    
    # Uptime
    uptime: int = 0  # seconds
    elapsed: int = 0  # seconds since mining started
    
    # Pool
    pool_url: str | None = None
    pool_user: str | None = None
    difficulty: float | None = None
    
    # Status
    is_online: bool = True
    error_message: str | None = None


@dataclass
class PoolConfig:
    """Pool configuration."""
    url: str
    worker: str
    password: str = "x"


@dataclass
class CommandResult:
    """Result of a command execution."""
    success: bool
    message: str | None = None
    data: dict[str, Any] | None = None


class MinerProtocol(ABC):
    """Abstract base class for miner protocol adapters."""

    @abstractmethod
    async def identify(self, ip: str, port: int = 4028, timeout: float = 5.0) -> MinerInfo | None:
        """
        Attempt to identify a miner at the given IP.
        
        Returns MinerInfo if a supported miner is found, None otherwise.
        """
        pass

    @abstractmethod
    async def get_metrics(
        self, ip: str, port: int = 4028, password: str | None = None, timeout: float = 10.0
    ) -> MinerMetrics | None:
        """
        Get current metrics from a miner.
        
        Returns MinerMetrics if successful, None on error.
        """
        pass

    @abstractmethod
    async def reboot(
        self, ip: str, port: int = 4028, password: str | None = None, timeout: float = 30.0
    ) -> CommandResult:
        """Reboot the miner."""
        pass

    @abstractmethod
    async def restart_mining(
        self, ip: str, port: int = 4028, password: str | None = None, timeout: float = 30.0
    ) -> CommandResult:
        """Restart miner software without full reboot."""
        pass

    @abstractmethod
    async def set_pools(
        self,
        ip: str,
        pools: list[PoolConfig],
        port: int = 4028,
        password: str | None = None,
        timeout: float = 30.0,
    ) -> CommandResult:
        """Configure mining pools."""
        pass

    @abstractmethod
    async def get_pools(
        self, ip: str, port: int = 4028, password: str | None = None, timeout: float = 10.0
    ) -> list[PoolConfig]:
        """Get current pool configuration."""
        pass

    async def led_on(
        self, ip: str, port: int = 4028, password: str | None = None, timeout: float = 10.0
    ) -> CommandResult:
        """Turn on locate LED (if supported)."""
        return CommandResult(success=False, message="LED control not supported")

    async def led_off(
        self, ip: str, port: int = 4028, password: str | None = None, timeout: float = 10.0
    ) -> CommandResult:
        """Turn off locate LED (if supported)."""
        return CommandResult(success=False, message="LED control not supported")

    async def set_power_mode(
        self,
        ip: str,
        mode: str,
        port: int = 4028,
        password: str | None = None,
        timeout: float = 30.0,
    ) -> CommandResult:
        """Set power mode (low/normal/high) if supported."""
        return CommandResult(success=False, message="Power mode control not supported")
