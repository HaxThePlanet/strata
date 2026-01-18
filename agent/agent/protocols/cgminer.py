"""CGMiner API protocol adapter for Bitmain Antminers."""

import asyncio
import json
from typing import Any

import structlog

from agent.protocols.base import MinerProtocol

logger = structlog.get_logger()


class CGMinerProtocol(MinerProtocol):
    """
    CGMiner API protocol for Bitmain Antminers.

    API Documentation:
    - Port: 4028 (TCP)
    - Format: JSON commands
    - Commands: version, summary, stats, pools, devs, config
    - Write commands require API group permissions

    Supported models: S9, S17, S19, S21, T17, T19, T21, etc.
    """

    async def _send_command(self, command: str, parameter: str = "") -> dict[str, Any]:
        """Send command to CGMiner API and parse response."""
        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(self.ip, self.port),
                timeout=self.timeout,
            )

            try:
                # Build command
                if parameter:
                    cmd = json.dumps({"command": command, "parameter": parameter})
                else:
                    cmd = json.dumps({"command": command})

                writer.write(cmd.encode())
                await writer.drain()

                # Read response
                response = b""
                while True:
                    chunk = await asyncio.wait_for(
                        reader.read(4096),
                        timeout=self.timeout,
                    )
                    if not chunk:
                        break
                    response += chunk
                    # CGMiner responses end with null byte
                    if b"\x00" in chunk:
                        break

                # Parse JSON response
                response_str = response.decode("utf-8", errors="ignore").replace("\x00", "")
                return json.loads(response_str)

            finally:
                writer.close()
                await writer.wait_closed()

        except asyncio.TimeoutError:
            logger.warning("CGMiner command timeout", ip=self.ip, command=command)
            raise
        except Exception as e:
            logger.warning("CGMiner command error", ip=self.ip, command=command, error=str(e))
            raise

    async def get_version(self) -> dict[str, Any]:
        """Get miner version information."""
        response = await self._send_command("version")

        version_data = response.get("VERSION", [{}])[0]

        return {
            "api_version": version_data.get("API"),
            "miner_version": version_data.get("CGMiner") or version_data.get("Miner"),
            "type": version_data.get("Type"),
            "compile_time": version_data.get("CompileTime"),
        }

    async def get_summary(self) -> dict[str, Any]:
        """Get miner summary."""
        response = await self._send_command("summary")

        summary = response.get("SUMMARY", [{}])[0]

        return {
            "elapsed": summary.get("Elapsed"),
            "hashrate_ghs": summary.get("GHS 5s") or summary.get("GHS av") or 0,
            "hashrate_avg_ghs": summary.get("GHS av") or 0,
            "found_blocks": summary.get("Found Blocks", 0),
            "accepted": summary.get("Accepted", 0),
            "rejected": summary.get("Rejected", 0),
            "hardware_errors": summary.get("Hardware Errors", 0),
            "utility": summary.get("Utility"),
            "work_utility": summary.get("Work Utility"),
            "best_share": summary.get("Best Share"),
            "pool_rejected_percent": summary.get("Pool Rejected%"),
        }

    async def get_stats(self) -> dict[str, Any]:
        """Get detailed stats including board/chip info."""
        response = await self._send_command("stats")

        stats_list = response.get("STATS", [])
        result = {
            "boards": [],
            "fans": [],
            "temperatures": [],
        }

        for stat in stats_list:
            # Extract temperature data
            for i in range(1, 20):
                temp_key = f"temp{i}"
                if temp_key in stat:
                    result["temperatures"].append(stat[temp_key])

                temp_chip_key = f"temp2_{i}"
                if temp_chip_key in stat:
                    result["temperatures"].append(stat[temp_chip_key])

            # Extract fan data
            for i in range(1, 10):
                fan_key = f"fan{i}"
                if fan_key in stat and stat[fan_key] > 0:
                    result["fans"].append(stat[fan_key])

            # Extract board data
            for i in range(1, 10):
                chain_key = f"chain_rate{i}"
                if chain_key in stat:
                    board = {
                        "index": i,
                        "hashrate_ghs": stat.get(chain_key, 0),
                        "chips": stat.get(f"chain_acn{i}", 0),
                        "hw_errors": stat.get(f"chain_hw{i}", 0),
                        "temp": stat.get(f"temp{i}", 0),
                        "temp_chip": stat.get(f"temp2_{i}", 0),
                    }
                    result["boards"].append(board)

            # General stats
            if "miner_count" in stat:
                result["miner_count"] = stat["miner_count"]
            if "frequency" in stat:
                result["frequency"] = stat["frequency"]
            if "fan_num" in stat:
                result["fan_count"] = stat["fan_num"]

        return result

    async def get_pools(self) -> list[dict[str, Any]]:
        """Get pool configuration."""
        response = await self._send_command("pools")

        pools = []
        for pool in response.get("POOLS", []):
            pools.append({
                "index": pool.get("POOL"),
                "url": pool.get("URL"),
                "user": pool.get("User"),
                "status": pool.get("Status"),
                "priority": pool.get("Priority"),
                "accepted": pool.get("Accepted"),
                "rejected": pool.get("Rejected"),
                "stale": pool.get("Stale"),
                "difficulty_accepted": pool.get("Difficulty Accepted"),
                "difficulty_rejected": pool.get("Difficulty Rejected"),
                "last_share_time": pool.get("Last Share Time"),
            })

        return pools

    async def reboot(self) -> bool:
        """Reboot the miner (requires write permission)."""
        try:
            await self._send_command("reboot")
            return True
        except Exception:
            return False

    async def restart(self) -> bool:
        """Restart mining software."""
        try:
            await self._send_command("restart")
            return True
        except Exception:
            return False

    async def set_pools(self, pools: list[dict[str, str]]) -> bool:
        """Set pool configuration (requires write permission)."""
        try:
            # CGMiner uses addpool and switchpool commands
            for i, pool in enumerate(pools):
                url = pool["url"]
                user = pool["user"]
                password = pool.get("password", "x")

                # Add pool
                await self._send_command("addpool", f"{url},{user},{password}")

                # If first pool, switch to it
                if i == 0:
                    await self._send_command("switchpool", "0")

            return True
        except Exception as e:
            logger.error("Failed to set pools", error=str(e))
            return False

    async def get_devs(self) -> list[dict[str, Any]]:
        """Get device information."""
        response = await self._send_command("devs")

        devs = []
        for dev in response.get("DEVS", []):
            devs.append({
                "asc": dev.get("ASC"),
                "name": dev.get("Name"),
                "id": dev.get("ID"),
                "enabled": dev.get("Enabled"),
                "status": dev.get("Status"),
                "temperature": dev.get("Temperature"),
                "hashrate_mhs": dev.get("MHS 5s") or dev.get("MHS av"),
                "accepted": dev.get("Accepted"),
                "rejected": dev.get("Rejected"),
                "hardware_errors": dev.get("Hardware Errors"),
            })

        return devs
