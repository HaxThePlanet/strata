"""Avalon API protocol adapter for Canaan Avalon miners."""

import asyncio
import json
from typing import Any

import structlog

from agent.protocols.base import MinerProtocol

logger = structlog.get_logger()


class AvalonProtocol(MinerProtocol):
    """
    Avalon API protocol for Canaan Avalon miners.

    API Documentation:
    - Port: 4028 (TCP) - CGMiner-based
    - Commands: version, summary, pools, estats, ascset
    - Write commands use ascset format

    Supported models: A10, A11, A12, A15 series
    """

    async def _send_command(self, command: str) -> dict[str, Any]:
        """Send command to Avalon API."""
        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(self.ip, self.port),
                timeout=self.timeout,
            )

            try:
                # Avalon uses plain text commands like CGMiner
                writer.write(command.encode())
                await writer.drain()

                response = b""
                while True:
                    chunk = await asyncio.wait_for(
                        reader.read(4096),
                        timeout=self.timeout,
                    )
                    if not chunk:
                        break
                    response += chunk
                    if b"\x00" in chunk:
                        break

                response_str = response.decode("utf-8", errors="ignore").replace("\x00", "")
                return json.loads(response_str)

            finally:
                writer.close()
                await writer.wait_closed()

        except Exception as e:
            logger.warning("Avalon command error", ip=self.ip, command=command, error=str(e))
            raise

    async def get_version(self) -> dict[str, Any]:
        """Get miner version information."""
        response = await self._send_command("version")

        version_data = response.get("VERSION", [{}])[0]

        return {
            "api_version": version_data.get("API"),
            "cgminer_version": version_data.get("CGMiner"),
            "type": version_data.get("Type"),
            "dna": version_data.get("DNA"),
            "mac": version_data.get("MAC"),
        }

    async def get_summary(self) -> dict[str, Any]:
        """Get miner summary."""
        response = await self._send_command("summary")

        summary = response.get("SUMMARY", [{}])[0]

        # Avalon reports in different units
        # GHS 1m, GHS 5m, GHS 15m for different averages

        return {
            "elapsed": summary.get("Elapsed"),
            "hashrate_ghs_1m": summary.get("GHS 1m", 0),
            "hashrate_ghs_5m": summary.get("GHS 5m", 0),
            "hashrate_ghs_15m": summary.get("GHS 15m", 0),
            "hashrate_ghs_av": summary.get("GHS av", 0),
            "accepted": summary.get("Accepted", 0),
            "rejected": summary.get("Rejected", 0),
            "hardware_errors": summary.get("Hardware Errors", 0),
            "utility": summary.get("Utility"),
            "best_share": summary.get("Best Share"),
            "pool_rejected_percent": summary.get("Pool Rejected%"),
            "stale": summary.get("Stale"),
        }

    async def get_stats(self) -> dict[str, Any]:
        """Get detailed stats using estats command."""
        # Use ESTATS for extended stats (Avalon specific)
        try:
            response = await self._send_command("estats")
        except Exception:
            # Fall back to regular stats
            response = await self._send_command("stats")

        result = {
            "boards": [],
            "fans": [],
            "temperatures": [],
            "modules": [],
        }

        stats_list = response.get("STATS", response.get("ESTATS", []))

        for stat in stats_list:
            # Avalon organizes by modules/AUCs
            if "MM ID" in stat or "AUC" in stat:
                module = {
                    "id": stat.get("MM ID") or stat.get("ID"),
                    "auc": stat.get("AUC"),
                    "ver": stat.get("Ver"),
                    "dna": stat.get("DNA"),
                    "elapsed": stat.get("Elapsed"),
                    "ghsmm": stat.get("GHSmm", 0),
                    "watt": stat.get("WU"),
                    "temp": [],
                    "fan": [],
                }

                # Extract temperatures
                for key in stat:
                    if key.startswith("Temp") or key.startswith("TMax"):
                        try:
                            temp = float(stat[key])
                            if temp > 0:
                                module["temp"].append(temp)
                                result["temperatures"].append(temp)
                        except (ValueError, TypeError):
                            pass

                # Extract fan speeds
                for key in stat:
                    if key.startswith("Fan") or key.startswith("FanR"):
                        try:
                            fan = int(stat[key])
                            if fan > 0:
                                module["fan"].append(fan)
                                result["fans"].append(fan)
                        except (ValueError, TypeError):
                            pass

                result["modules"].append(module)

            # Extract board info
            for i in range(10):
                key = f"MM Count{i}"
                if key in stat:
                    board = {
                        "index": i,
                        "chips": stat.get(f"MM Count{i}"),
                        "hashrate_ghs": stat.get(f"GHS{i}", 0),
                    }
                    result["boards"].append(board)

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
                "diff": pool.get("Diff"),
                "diff_accepted": pool.get("Diff Accepted"),
                "diff_rejected": pool.get("Diff Rejected"),
            })

        return pools

    async def reboot(self) -> bool:
        """Reboot the miner using ascset command."""
        try:
            # ascset|0,reboot,0
            await self._send_command("ascset|0,reboot,0")
            return True
        except Exception:
            return False

    async def restart(self) -> bool:
        """Restart mining - Avalon doesn't have separate restart."""
        return await self.reboot()

    async def set_pools(self, pools: list[dict[str, str]]) -> bool:
        """Set pool configuration using ascset command."""
        try:
            for i, pool in enumerate(pools):
                url = pool["url"]
                user = pool["user"]
                password = pool.get("password", "x")

                # ascset|0,setpool,pool_no,url,user,pass
                cmd = f"ascset|0,setpool,{i},{url},{user},{password}"
                await self._send_command(cmd)

            return True
        except Exception as e:
            logger.error("Failed to set pools", error=str(e))
            return False

    async def set_led(self, on: bool) -> bool:
        """Control LED state."""
        try:
            state = 1 if on else 0
            await self._send_command(f"ascset|0,led,{state}")
            return True
        except Exception:
            return False

    async def set_workmode(self, mode: int) -> bool:
        """
        Set work mode.
        0 = Normal
        1 = Performance/High
        """
        try:
            await self._send_command(f"ascset|0,workmode,{mode}")
            return True
        except Exception:
            return False

    async def set_ip(self, ip: str, mask: str, gateway: str) -> bool:
        """Set static IP configuration."""
        try:
            # ascset|0,ip,s,IP,MASK,GW for static
            await self._send_command(f"ascset|0,ip,s,{ip},{mask},{gateway}")
            return True
        except Exception:
            return False

    async def shutdown_hashboards(self) -> bool:
        """Shut down hash boards (stop mining)."""
        try:
            await self._send_command("ascset|0,hashpower,0")
            return True
        except Exception:
            return False
