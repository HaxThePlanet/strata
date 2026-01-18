"""Multi-miner orchestrator for managing fleets of simulated miners."""

import asyncio
import json
import random
from pathlib import Path
from typing import Optional
import structlog

from .config import (
    MinerConfig,
    MinerType,
    PowerMode,
    MinerState,
    PoolConfig,
    SimulatorSettings,
)
from .miner import MinerSimulator

logger = structlog.get_logger()


class MinerOrchestrator:
    """
    Orchestrates multiple miner simulators.

    Features:
    - Create miners from config or dynamically
    - Manage miner lifecycle
    - Bulk operations (power control, curtailment)
    - State persistence
    - Control API for web UI
    """

    def __init__(self, settings: Optional[SimulatorSettings] = None):
        self.settings = settings or SimulatorSettings()
        self.miners: dict[str, MinerSimulator] = {}
        self._running = False

    async def add_miner(self, config: MinerConfig) -> MinerSimulator:
        """Add a new miner simulator."""
        if config.id in self.miners:
            raise ValueError(f"Miner {config.id} already exists")

        simulator = MinerSimulator(config)

        if self._running:
            await simulator.start()

        self.miners[config.id] = simulator
        logger.info("Miner added", id=config.id, type=config.miner_type.value)

        return simulator

    async def remove_miner(self, miner_id: str) -> bool:
        """Remove a miner simulator."""
        if miner_id not in self.miners:
            return False

        simulator = self.miners.pop(miner_id)
        await simulator.stop()
        logger.info("Miner removed", id=miner_id)

        return True

    def get_miner(self, miner_id: str) -> Optional[MinerSimulator]:
        """Get a miner by ID."""
        return self.miners.get(miner_id)

    def list_miners(self) -> list[dict]:
        """List all miners with their status."""
        return [miner.get_status() for miner in self.miners.values()]

    async def start(self):
        """Start all miners."""
        self._running = True

        tasks = [miner.start() for miner in self.miners.values()]
        if tasks:
            await asyncio.gather(*tasks)

        logger.info("Orchestrator started", miner_count=len(self.miners))

    async def stop(self):
        """Stop all miners."""
        self._running = False

        tasks = [miner.stop() for miner in self.miners.values()]
        if tasks:
            await asyncio.gather(*tasks)

        logger.info("Orchestrator stopped")

    # Bulk operations

    async def bulk_power_on(self, miner_ids: Optional[list[str]] = None) -> dict:
        """Power on multiple miners."""
        results = {}
        targets = self._get_targets(miner_ids)

        for miner_id, miner in targets.items():
            try:
                success = await miner.power_on()
                results[miner_id] = {"success": success}
            except Exception as e:
                results[miner_id] = {"success": False, "error": str(e)}

        return results

    async def bulk_power_off(self, miner_ids: Optional[list[str]] = None) -> dict:
        """Power off multiple miners."""
        results = {}
        targets = self._get_targets(miner_ids)

        for miner_id, miner in targets.items():
            try:
                success = await miner.power_off()
                results[miner_id] = {"success": success}
            except Exception as e:
                results[miner_id] = {"success": False, "error": str(e)}

        return results

    async def bulk_reboot(self, miner_ids: Optional[list[str]] = None) -> dict:
        """Reboot multiple miners."""
        results = {}
        targets = self._get_targets(miner_ids)

        for miner_id, miner in targets.items():
            try:
                success = await miner.reboot()
                results[miner_id] = {"success": success}
            except Exception as e:
                results[miner_id] = {"success": False, "error": str(e)}

        return results

    async def bulk_set_power_mode(
        self,
        mode: str,
        miner_ids: Optional[list[str]] = None,
    ) -> dict:
        """Set power mode for multiple miners."""
        results = {}
        targets = self._get_targets(miner_ids)

        for miner_id, miner in targets.items():
            try:
                success = await miner.set_power_mode(mode)
                results[miner_id] = {"success": success}
            except Exception as e:
                results[miner_id] = {"success": False, "error": str(e)}

        return results

    async def bulk_curtail(
        self,
        target_pct: float,
        duration_seconds: Optional[int] = None,
        miner_ids: Optional[list[str]] = None,
    ) -> dict:
        """Start curtailment for multiple miners."""
        results = {}
        targets = self._get_targets(miner_ids)

        for miner_id, miner in targets.items():
            try:
                success = await miner.curtail(target_pct, duration_seconds)
                results[miner_id] = {"success": success}
            except Exception as e:
                results[miner_id] = {"success": False, "error": str(e)}

        return results

    async def bulk_release_curtailment(
        self,
        miner_ids: Optional[list[str]] = None,
    ) -> dict:
        """Release curtailment for multiple miners."""
        results = {}
        targets = self._get_targets(miner_ids)

        for miner_id, miner in targets.items():
            try:
                success = await miner.release_curtailment()
                results[miner_id] = {"success": success}
            except Exception as e:
                results[miner_id] = {"success": False, "error": str(e)}

        return results

    def _get_targets(self, miner_ids: Optional[list[str]] = None) -> dict[str, MinerSimulator]:
        """Get target miners for bulk operation."""
        if miner_ids is None:
            return self.miners.copy()
        return {mid: self.miners[mid] for mid in miner_ids if mid in self.miners}

    # Aggregate metrics

    def get_fleet_summary(self) -> dict:
        """Get aggregate metrics for the entire fleet."""
        total_hashrate = 0.0
        total_power = 0.0
        online_count = 0
        offline_count = 0
        error_count = 0

        by_type: dict[str, dict] = {}

        for miner in self.miners.values():
            status = miner.get_status()
            miner_type = status["type"]

            # Aggregate by type
            if miner_type not in by_type:
                by_type[miner_type] = {
                    "count": 0,
                    "hashrate_ths": 0,
                    "power_watts": 0,
                    "online": 0,
                }

            by_type[miner_type]["count"] += 1

            state = MinerState(status["state"])
            if state == MinerState.HASHING:
                total_hashrate += status["hashrate_ths"]
                total_power += status["power_watts"]
                online_count += 1
                by_type[miner_type]["hashrate_ths"] += status["hashrate_ths"]
                by_type[miner_type]["power_watts"] += status["power_watts"]
                by_type[miner_type]["online"] += 1
            elif state == MinerState.OFFLINE:
                offline_count += 1
            elif state == MinerState.ERROR:
                error_count += 1
            else:
                # Booting, updating, etc.
                pass

        return {
            "total_miners": len(self.miners),
            "online": online_count,
            "offline": offline_count,
            "error": error_count,
            "total_hashrate_ths": round(total_hashrate, 2),
            "total_hashrate_phs": round(total_hashrate / 1000, 3),
            "total_power_watts": round(total_power, 0),
            "total_power_mw": round(total_power / 1_000_000, 3),
            "efficiency_jth": round(total_power / total_hashrate, 2) if total_hashrate > 0 else 0,
            "by_type": by_type,
        }

    # State persistence

    async def save_state(self, filepath: str):
        """Save orchestrator state to file."""
        state = {
            "miners": [
                {
                    "id": config.id,
                    "miner_type": config.miner_type.value,
                    "ip_address": config.ip_address,
                    "port": config.port,
                    "mac_address": config.mac_address,
                    "serial_number": config.serial_number,
                    "hostname": config.hostname,
                    "password": config.password,
                    "pools": [
                        {"url": p.url, "user": p.user, "password": p.password, "priority": p.priority}
                        for p in config.pools
                    ],
                    "active_pool": config.active_pool,
                    "ambient_temp": config.ambient_temp,
                    "power_mode": miner.power_mode.value,
                    "state": miner.state.value,
                }
                for miner_id, miner in self.miners.items()
                for config in [miner.config]
            ]
        }

        Path(filepath).write_text(json.dumps(state, indent=2))
        logger.info("State saved", filepath=filepath, miner_count=len(self.miners))

    async def load_state(self, filepath: str):
        """Load orchestrator state from file."""
        data = json.loads(Path(filepath).read_text())

        for miner_data in data.get("miners", []):
            config = MinerConfig(
                id=miner_data["id"],
                miner_type=MinerType(miner_data["miner_type"]),
                ip_address=miner_data.get("ip_address", "0.0.0.0"),
                port=miner_data.get("port", 4028),
                mac_address=miner_data.get("mac_address", ""),
                serial_number=miner_data.get("serial_number", ""),
                hostname=miner_data.get("hostname", ""),
                password=miner_data.get("password", "admin"),
                pools=[
                    PoolConfig(**p) for p in miner_data.get("pools", [])
                ],
                active_pool=miner_data.get("active_pool", 0),
                ambient_temp=miner_data.get("ambient_temp", 25.0),
                power_mode=PowerMode(miner_data.get("power_mode", "normal")),
                state=MinerState(miner_data.get("state", "hashing")),
            )
            await self.add_miner(config)

        logger.info("State loaded", filepath=filepath, miner_count=len(self.miners))


def generate_fleet(
    count: int,
    miner_types: Optional[list[MinerType]] = None,
    base_ip: str = "192.168.1",
    start_ip: int = 100,
    base_port: int = 4028,
    pool_url: str = "stratum+tcp://pool.example.com:3333",
    pool_user: str = "worker",
) -> list[MinerConfig]:
    """
    Generate a fleet of miner configurations.

    Args:
        count: Number of miners to generate
        miner_types: List of miner types to use (random selection)
        base_ip: Base IP prefix (e.g., "192.168.1")
        start_ip: Starting last octet
        base_port: Starting port (if using different ports)
        pool_url: Pool URL for all miners
        pool_user: Base pool user (will append miner number)
    """
    if miner_types is None:
        miner_types = list(MinerType)

    configs = []

    for i in range(count):
        miner_type = random.choice(miner_types)

        # Generate IP: use incrementing last octet
        ip_octet = start_ip + i
        if ip_octet > 254:
            # Wrap to next subnet
            subnet = int((start_ip + i) / 254)
            ip_octet = (start_ip + i) % 254 + 1
            ip_parts = base_ip.rsplit(".", 1)
            base_subnet = int(ip_parts[1]) if len(ip_parts) > 1 else 1
            ip_address = f"{ip_parts[0]}.{base_subnet + subnet}.{ip_octet}"
        else:
            ip_address = f"{base_ip}.{ip_octet}"

        # Generate MAC address
        mac_bytes = [0x02, 0x00, 0x00, (i >> 16) & 0xFF, (i >> 8) & 0xFF, i & 0xFF]
        mac_address = ":".join(f"{b:02X}" for b in mac_bytes)

        # Serial number
        serial_number = f"SIM{i:06d}"

        config = MinerConfig(
            id=f"miner-{i:04d}",
            miner_type=miner_type,
            ip_address=ip_address,
            port=base_port,
            mac_address=mac_address,
            serial_number=serial_number,
            hostname=f"miner-{i:04d}",
            pools=[
                PoolConfig(
                    url=pool_url,
                    user=f"{pool_user}.{i:04d}",
                    password="x",
                    priority=0,
                ),
            ],
            # Randomize ambient temp slightly
            ambient_temp=25.0 + random.uniform(-3, 5),
        )
        configs.append(config)

    return configs


async def create_demo_fleet(orchestrator: MinerOrchestrator, count: int = 10):
    """Create a demo fleet with mixed miner types."""
    configs = generate_fleet(
        count=count,
        miner_types=[
            MinerType.ANTMINER_S19_PRO,
            MinerType.ANTMINER_S21,
            MinerType.WHATSMINER_M50,
            MinerType.WHATSMINER_M60,
        ],
        pool_url="stratum+tcp://demo.pool.com:3333",
        pool_user="demo",
    )

    for config in configs:
        await orchestrator.add_miner(config)

    logger.info("Demo fleet created", count=count)
