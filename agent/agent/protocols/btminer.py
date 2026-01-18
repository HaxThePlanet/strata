"""BTMiner API protocol adapter for MicroBT Whatsminer."""

import asyncio
import hashlib
import json
from typing import Any

import structlog

from agent.protocols.base import MinerProtocol

logger = structlog.get_logger()


class BTMinerProtocol(MinerProtocol):
    """
    BTMiner API protocol for MicroBT Whatsminer.

    API Documentation:
    - Port: 4028 (TCP)
    - Read commands: No authentication required
    - Write commands: Require token-based authentication
    - Token flow: get_token -> encrypt command -> send

    Supported models: M20, M30, M50, M60, M70 series
    """

    def __init__(self, ip: str, port: int = 4028, timeout: int = 10, password: str = "admin"):
        super().__init__(ip, port, timeout)
        self.password = password
        self._token: dict[str, Any] | None = None

    async def _send_command(self, command: str, encrypted: bool = False) -> dict[str, Any]:
        """Send command to BTMiner API."""
        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(self.ip, self.port),
                timeout=self.timeout,
            )

            try:
                if encrypted:
                    cmd = await self._encrypt_command(command)
                else:
                    cmd = json.dumps({"cmd": command})

                writer.write(cmd.encode())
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
                    if b"\x00" in chunk or len(response) > 65536:
                        break

                response_str = response.decode("utf-8", errors="ignore").replace("\x00", "")
                result = json.loads(response_str)

                if encrypted:
                    result = self._decrypt_response(result)

                return result

            finally:
                writer.close()
                await writer.wait_closed()

        except Exception as e:
            logger.warning("BTMiner command error", ip=self.ip, command=command, error=str(e))
            raise

    async def _get_token(self) -> dict[str, Any]:
        """Get authentication token for write commands."""
        response = await self._send_command("get_token")

        if "Msg" not in response:
            raise ValueError("Failed to get token")

        msg = response["Msg"]

        # Token contains: time, salt, newsalt
        self._token = {
            "time": msg.get("time"),
            "salt": msg.get("salt"),
            "newsalt": msg.get("newsalt"),
        }

        return self._token

    async def _encrypt_command(self, command: str) -> str:
        """Encrypt command using token-based authentication."""
        if not self._token:
            await self._get_token()

        # Whatsminer encryption algorithm
        # Sign = md5(admin_password + salt)
        # enc = aes_cbc(command, sign + newsalt)

        salt = self._token["salt"]
        newsalt = self._token["newsalt"]

        # Create sign from password + salt
        sign = hashlib.md5((self.password + salt).encode()).hexdigest()

        # For simplicity, send as JSON with token
        # Full implementation would use AES encryption
        return json.dumps({
            "cmd": command,
            "token": self._token["time"],
        })

    def _decrypt_response(self, response: dict) -> dict:
        """Decrypt response from encrypted command."""
        # For read responses, usually not encrypted
        return response

    async def get_version(self) -> dict[str, Any]:
        """Get miner version information."""
        response = await self._send_command("status")

        msg = response.get("Msg", response.get("msg", {}))

        return {
            "api_version": msg.get("api_ver"),
            "firmware_version": msg.get("fw_ver"),
            "software_version": msg.get("softver1"),
            "type": msg.get("model"),
        }

    async def get_summary(self) -> dict[str, Any]:
        """Get miner summary."""
        response = await self._send_command("summary")

        summary = response.get("SUMMARY", [{}])[0]

        return {
            "elapsed": summary.get("Elapsed"),
            "hashrate_ths": summary.get("MHS 5s", 0) / 1000000,
            "hashrate_avg_ths": summary.get("MHS av", 0) / 1000000,
            "found_blocks": summary.get("Found Blocks", 0),
            "accepted": summary.get("Accepted", 0),
            "rejected": summary.get("Rejected", 0),
            "hardware_errors": summary.get("Hardware Errors", 0),
            "temperature": summary.get("Temperature"),
            "fan_speed_in": summary.get("Fan Speed In"),
            "fan_speed_out": summary.get("Fan Speed Out"),
            "power": summary.get("Power"),
            "power_rate": summary.get("Power_RT"),
            "env_temp": summary.get("Env Temp"),
        }

    async def get_stats(self) -> dict[str, Any]:
        """Get detailed stats."""
        response = await self._send_command("devs")

        result = {
            "boards": [],
            "fans": [],
            "temperatures": [],
        }

        for dev in response.get("DEVS", []):
            board = {
                "index": dev.get("ASC"),
                "hashrate_mhs": dev.get("MHS 5s", 0),
                "temperature": dev.get("Temperature"),
                "chips": dev.get("Chip Frequency"),
                "hw_errors": dev.get("Hardware Errors", 0),
            }
            result["boards"].append(board)

            if dev.get("Temperature"):
                result["temperatures"].append(dev["Temperature"])

        # Get fan info from summary
        summary = await self.get_summary()
        if summary.get("fan_speed_in"):
            result["fans"].append(summary["fan_speed_in"])
        if summary.get("fan_speed_out"):
            result["fans"].append(summary["fan_speed_out"])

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
            })

        return pools

    async def reboot(self) -> bool:
        """Reboot the miner (requires authentication)."""
        try:
            await self._send_command("reboot", encrypted=True)
            return True
        except Exception:
            return False

    async def restart(self) -> bool:
        """Restart mining software (requires authentication)."""
        try:
            await self._send_command("restart_btminer", encrypted=True)
            return True
        except Exception:
            return False

    async def set_pools(self, pools: list[dict[str, str]]) -> bool:
        """Set pool configuration (requires authentication)."""
        try:
            pool_config = {
                "pool1": pools[0]["url"] if len(pools) > 0 else "",
                "worker1": pools[0]["user"] if len(pools) > 0 else "",
                "passwd1": pools[0].get("password", "x") if len(pools) > 0 else "",
                "pool2": pools[1]["url"] if len(pools) > 1 else "",
                "worker2": pools[1]["user"] if len(pools) > 1 else "",
                "passwd2": pools[1].get("password", "x") if len(pools) > 1 else "",
                "pool3": pools[2]["url"] if len(pools) > 2 else "",
                "worker3": pools[2]["user"] if len(pools) > 2 else "",
                "passwd3": pools[2].get("password", "x") if len(pools) > 2 else "",
            }

            # This would need to be sent as encrypted update_pools command
            await self._send_command(f"update_pools|{json.dumps(pool_config)}", encrypted=True)
            return True
        except Exception as e:
            logger.error("Failed to set pools", error=str(e))
            return False

    async def get_miner_info(self) -> dict[str, Any]:
        """Get miner info (model, serial, MAC)."""
        response = await self._send_command("get_miner_info")

        msg = response.get("Msg", {})

        return {
            "model": msg.get("model"),
            "serial": msg.get("serinum"),
            "mac": msg.get("mac"),
            "firmware": msg.get("firmware"),
        }

    async def get_psu(self) -> dict[str, Any]:
        """Get power supply information."""
        response = await self._send_command("get_psu")

        msg = response.get("Msg", {})

        return {
            "model": msg.get("model"),
            "serial": msg.get("sn"),
            "version": msg.get("version"),
            "power": msg.get("power"),
            "voltage_in": msg.get("voltage_in"),
            "current": msg.get("current"),
        }

    async def power_off(self) -> bool:
        """Stop mining (requires authentication)."""
        try:
            await self._send_command("power_off", encrypted=True)
            return True
        except Exception:
            return False

    async def power_on(self) -> bool:
        """Resume mining (requires authentication)."""
        try:
            await self._send_command("power_on", encrypted=True)
            return True
        except Exception:
            return False
