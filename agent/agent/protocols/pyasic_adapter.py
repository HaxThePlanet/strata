"""PyASIC adapter for unified miner communication."""

from datetime import datetime, timezone
import asyncio

import structlog
from pyasic import get_miner
from pyasic.miners.base import BaseMiner
from pyasic.data import MinerData

from agent.protocols.base import (
    MinerProtocol, MinerInfo, MinerMetrics, MinerManufacturer,
    PoolConfig, CommandResult,
)

logger = structlog.get_logger()


class PyasicAdapter(MinerProtocol):
    """Adapter using pyasic library for miner communication."""

    # Mapping pyasic make to our enum
    MANUFACTURER_MAP = {
        "antminer": MinerManufacturer.BITMAIN,
        "bitmain": MinerManufacturer.BITMAIN,
        "whatsminer": MinerManufacturer.MICROBT,
        "microbt": MinerManufacturer.MICROBT,
        "avalon": MinerManufacturer.CANAAN,
        "canaan": MinerManufacturer.CANAAN,
        "innosilicon": MinerManufacturer.INNOSILICON,
        "goldshell": MinerManufacturer.GOLDSHELL,
        "iceriver": MinerManufacturer.ICERIVER,
    }

    async def _get_miner(
        self, ip: str, password: str | None = None, timeout: float = 10.0
    ) -> BaseMiner | None:
        """Get pyasic miner instance."""
        try:
            miner = await asyncio.wait_for(
                get_miner(ip),
                timeout=timeout,
            )
            if miner and password:
                miner.pwd = password
            return miner
        except asyncio.TimeoutError:
            logger.debug("Timeout getting miner", ip=ip)
            return None
        except Exception as e:
            logger.debug("Error getting miner", ip=ip, error=str(e))
            return None

    def _map_manufacturer(self, make: str | None) -> MinerManufacturer:
        """Map pyasic make to our manufacturer enum."""
        if not make:
            return MinerManufacturer.OTHER
        make_lower = make.lower()
        for key, value in self.MANUFACTURER_MAP.items():
            if key in make_lower:
                return value
        return MinerManufacturer.OTHER

    async def identify(self, ip: str, port: int = 4028, timeout: float = 5.0) -> MinerInfo | None:
        """Identify miner using pyasic."""
        try:
            miner = await self._get_miner(ip, timeout=timeout)
            if not miner:
                return None

            # Get basic data
            data = await asyncio.wait_for(
                miner.get_data(),
                timeout=timeout,
            )

            return MinerInfo(
                ip_address=ip,
                mac_address=data.mac if data else None,
                manufacturer=self._map_manufacturer(miner.make if hasattr(miner, 'make') else None),
                model=data.model if data else (miner.model if hasattr(miner, 'model') else None),
                hostname=data.hostname if data else None,
                serial_number=None,  # Not always available
                firmware_version=data.fw_ver if data else None,
                api_port=port,
            )

        except asyncio.TimeoutError:
            logger.debug("Timeout identifying miner", ip=ip)
            return None
        except Exception as e:
            logger.debug("Error identifying miner", ip=ip, error=str(e))
            return None

    async def get_metrics(
        self, ip: str, port: int = 4028, password: str | None = None, timeout: float = 10.0
    ) -> MinerMetrics | None:
        """Get metrics using pyasic."""
        try:
            miner = await self._get_miner(ip, password=password, timeout=timeout)
            if not miner:
                return None

            data: MinerData = await asyncio.wait_for(
                miner.get_data(),
                timeout=timeout,
            )

            if not data:
                return MinerMetrics(ip_address=ip, is_online=False)

            # Calculate average fan speed
            fan_speeds = []
            if data.fans:
                fan_speeds = [f.speed for f in data.fans if f and f.speed]
            fan_avg = sum(fan_speeds) // len(fan_speeds) if fan_speeds else None

            # Get chip temperatures
            temps = []
            if data.hashboards:
                for board in data.hashboards:
                    if board and board.temp:
                        temps.append(board.temp)

            # Get pool info
            pool_url = None
            pool_user = None
            if data.pools and len(data.pools) > 0:
                pool = data.pools[0]
                if pool:
                    pool_url = pool.url
                    pool_user = pool.user

            return MinerMetrics(
                ip_address=ip,
                timestamp=datetime.now(timezone.utc),
                hashrate=float(data.hashrate) if data.hashrate else 0.0,
                hashrate_avg=float(data.hashrate) if data.hashrate else None,
                hashrate_unit="TH/s",
                temp_chip_max=max(temps) if temps else None,
                temp_chip_avg=sum(temps) / len(temps) if temps else None,
                temp_board_max=max(temps) if temps else None,
                fan_speed_avg=fan_avg,
                fan_speeds=fan_speeds,
                power=float(data.wattage) if data.wattage else None,
                efficiency=float(data.efficiency) if data.efficiency else None,
                accepted=data.total_accepted if data.total_accepted else 0,
                rejected=data.total_rejected if data.total_rejected else 0,
                hw_errors=data.errors if data.errors else 0,
                uptime=data.uptime if data.uptime else 0,
                pool_url=pool_url,
                pool_user=pool_user,
                is_online=True,
            )

        except asyncio.TimeoutError:
            logger.warning("Timeout getting metrics", ip=ip)
            return MinerMetrics(ip_address=ip, is_online=False, error_message="Timeout")
        except Exception as e:
            logger.warning("Error getting metrics", ip=ip, error=str(e))
            return MinerMetrics(ip_address=ip, is_online=False, error_message=str(e))

    async def reboot(
        self, ip: str, port: int = 4028, password: str | None = None, timeout: float = 30.0
    ) -> CommandResult:
        """Reboot miner using pyasic."""
        try:
            miner = await self._get_miner(ip, password=password, timeout=timeout)
            if not miner:
                return CommandResult(success=False, message="Could not connect to miner")

            result = await asyncio.wait_for(
                miner.reboot(),
                timeout=timeout,
            )

            return CommandResult(success=True, message="Reboot command sent")

        except asyncio.TimeoutError:
            return CommandResult(success=False, message="Timeout sending reboot command")
        except Exception as e:
            return CommandResult(success=False, message=str(e))

    async def restart_mining(
        self, ip: str, port: int = 4028, password: str | None = None, timeout: float = 30.0
    ) -> CommandResult:
        """Restart mining software using pyasic."""
        try:
            miner = await self._get_miner(ip, password=password, timeout=timeout)
            if not miner:
                return CommandResult(success=False, message="Could not connect to miner")

            result = await asyncio.wait_for(
                miner.restart_backend(),
                timeout=timeout,
            )

            return CommandResult(success=True, message="Restart command sent")

        except asyncio.TimeoutError:
            return CommandResult(success=False, message="Timeout sending restart command")
        except Exception as e:
            return CommandResult(success=False, message=str(e))

    async def set_pools(
        self,
        ip: str,
        pools: list[PoolConfig],
        port: int = 4028,
        password: str | None = None,
        timeout: float = 30.0,
    ) -> CommandResult:
        """Set pool configuration using pyasic."""
        try:
            miner = await self._get_miner(ip, password=password, timeout=timeout)
            if not miner:
                return CommandResult(success=False, message="Could not connect to miner")

            # Convert to pyasic format
            pool_data = []
            for pool in pools:
                pool_data.append({
                    "url": pool.url,
                    "user": pool.worker,
                    "password": pool.password,
                })

            # Pad to 3 pools if needed
            while len(pool_data) < 3:
                pool_data.append(pool_data[-1] if pool_data else {"url": "", "user": "", "password": ""})

            result = await asyncio.wait_for(
                miner.set_pools(
                    pool_1_url=pool_data[0]["url"],
                    pool_1_user=pool_data[0]["user"],
                    pool_1_password=pool_data[0]["password"],
                    pool_2_url=pool_data[1]["url"],
                    pool_2_user=pool_data[1]["user"],
                    pool_2_password=pool_data[1]["password"],
                    pool_3_url=pool_data[2]["url"],
                    pool_3_user=pool_data[2]["user"],
                    pool_3_password=pool_data[2]["password"],
                ),
                timeout=timeout,
            )

            return CommandResult(success=True, message="Pools configured")

        except asyncio.TimeoutError:
            return CommandResult(success=False, message="Timeout configuring pools")
        except Exception as e:
            return CommandResult(success=False, message=str(e))

    async def get_pools(
        self, ip: str, port: int = 4028, password: str | None = None, timeout: float = 10.0
    ) -> list[PoolConfig]:
        """Get current pool configuration using pyasic."""
        try:
            miner = await self._get_miner(ip, password=password, timeout=timeout)
            if not miner:
                return []

            data = await asyncio.wait_for(
                miner.get_data(),
                timeout=timeout,
            )

            if not data or not data.pools:
                return []

            pools = []
            for pool in data.pools:
                if pool and pool.url:
                    pools.append(PoolConfig(
                        url=pool.url,
                        worker=pool.user or "",
                        password="x",
                    ))

            return pools

        except Exception as e:
            logger.warning("Error getting pools", ip=ip, error=str(e))
            return []

    async def led_on(
        self, ip: str, port: int = 4028, password: str | None = None, timeout: float = 10.0
    ) -> CommandResult:
        """Turn on locate LED."""
        try:
            miner = await self._get_miner(ip, password=password, timeout=timeout)
            if not miner:
                return CommandResult(success=False, message="Could not connect to miner")

            if hasattr(miner, 'set_led') or hasattr(miner, 'fault_light_on'):
                await asyncio.wait_for(
                    miner.fault_light_on() if hasattr(miner, 'fault_light_on') else miner.set_led(True),
                    timeout=timeout,
                )
                return CommandResult(success=True, message="LED turned on")
            
            return CommandResult(success=False, message="LED control not supported for this miner")

        except Exception as e:
            return CommandResult(success=False, message=str(e))

    async def led_off(
        self, ip: str, port: int = 4028, password: str | None = None, timeout: float = 10.0
    ) -> CommandResult:
        """Turn off locate LED."""
        try:
            miner = await self._get_miner(ip, password=password, timeout=timeout)
            if not miner:
                return CommandResult(success=False, message="Could not connect to miner")

            if hasattr(miner, 'set_led') or hasattr(miner, 'fault_light_off'):
                await asyncio.wait_for(
                    miner.fault_light_off() if hasattr(miner, 'fault_light_off') else miner.set_led(False),
                    timeout=timeout,
                )
                return CommandResult(success=True, message="LED turned off")
            
            return CommandResult(success=False, message="LED control not supported for this miner")

        except Exception as e:
            return CommandResult(success=False, message=str(e))
