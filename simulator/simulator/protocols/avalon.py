"""Avalon protocol simulator for Canaan Avalon devices."""

import json
import time
from typing import Optional
import structlog

from .base import ProtocolHandler
from ..config import MinerConfig, MinerState, PowerMode, PoolConfig
from ..power.controller import PowerController
from ..metrics.generator import MetricsGenerator

logger = structlog.get_logger()


class AvalonProtocol(ProtocolHandler):
    """
    Avalon API protocol implementation.

    Simulates the Avalon API used by Canaan Avalon devices.
    Uses CGMiner-compatible format with Avalon-specific extensions.
    """

    @property
    def protocol_name(self) -> str:
        return "avalon"

    def parse_request(self, data: bytes) -> tuple[str, Optional[str]]:
        """Parse Avalon request (JSON or text format)."""
        text = data.decode('utf-8', errors='ignore').strip().rstrip('\x00')

        # Try JSON format
        if text.startswith('{'):
            try:
                request = json.loads(text)
                command = request.get('command', '')
                params = request.get('parameter', None)
                return command, params
            except json.JSONDecodeError:
                pass

        # Text format: command|parameter
        if '|' in text:
            parts = text.split('|', 1)
            return parts[0], parts[1] if len(parts) > 1 else None

        return text, None

    def format_response(self, response: dict) -> bytes:
        """Format response as JSON with null terminator."""
        return json.dumps(response).encode('utf-8') + b'\x00'

    async def handle_command(self, command: str, params: Optional[str] = None) -> dict:
        """Handle Avalon API command."""
        command = command.lower()

        # Read commands
        if command == 'version':
            return self._cmd_version()
        elif command == 'summary':
            return self._cmd_summary()
        elif command == 'pools':
            return self._cmd_pools()
        elif command == 'devs':
            return self._cmd_devs()
        elif command == 'stats':
            return self._cmd_stats()
        elif command == 'estats':
            return self._cmd_estats()
        elif command == 'config':
            return self._cmd_config()
        elif command == 'coin':
            return self._cmd_coin()
        elif command == 'asc':
            return self._cmd_asc(params)
        elif command == 'asccount':
            return self._cmd_asccount()

        # Write commands
        elif command == 'switchpool':
            return await self._cmd_switchpool(params)
        elif command == 'addpool':
            return await self._cmd_addpool(params)
        elif command == 'removepool':
            return await self._cmd_removepool(params)
        elif command == 'enablepool':
            return await self._cmd_enablepool(params)
        elif command == 'disablepool':
            return await self._cmd_disablepool(params)
        elif command == 'restart':
            return await self._cmd_restart()
        elif command == 'reboot':
            return await self._cmd_reboot()

        # Avalon-specific commands
        elif command == 'ascset':
            return await self._cmd_ascset(params)
        elif command == 'lcd':
            return self._cmd_lcd()
        elif command == 'debug':
            return self._cmd_debug()

        # Power control (extended)
        elif command == 'power':
            return await self._cmd_power(params)

        else:
            return self._create_error_response(f"Unknown command: {command}")

    # Read Commands

    def _cmd_version(self) -> dict:
        """Return version information."""
        return {
            "STATUS": [self._create_success_status("Version", 22)],
            "VERSION": [{
                "CGMiner": "4.11.1",
                "API": "3.7",
                "Miner": self.specs.firmware_version,
                "CompileTime": "2023-12-01 12:00:00",
                "Type": self.specs.model,
                "DNA": self.config.serial_number,
            }],
            "id": 1,
        }

    def _cmd_summary(self) -> dict:
        """Return summary statistics."""
        m = self._current_metrics
        if not m:
            return self._create_error_response("No metrics available")

        mhs_multiplier = 1_000_000

        return {
            "STATUS": [self._create_success_status("Summary", 11)],
            "SUMMARY": [{
                "Elapsed": m.uptime_seconds,
                "GHS 5s": f"{m.hashrate_5s_ths * 1000:.2f}",
                "GHS av": f"{m.hashrate_avg_ths * 1000:.2f}",
                "MHS av": m.hashrate_avg_ths * mhs_multiplier,
                "MHS 5s": m.hashrate_5s_ths * mhs_multiplier,
                "MHS 1m": m.hashrate_1m_ths * mhs_multiplier,
                "MHS 5m": m.hashrate_5m_ths * mhs_multiplier,
                "MHS 15m": m.hashrate_15m_ths * mhs_multiplier,
                "Found Blocks": 0,
                "Getworks": sum(p.getworks for p in m.pools),
                "Accepted": m.accepted_shares,
                "Rejected": m.rejected_shares,
                "Hardware Errors": m.hardware_errors,
                "Utility": m.accepted_shares / (m.uptime_seconds / 60) if m.uptime_seconds > 0 else 0,
                "Discarded": 0,
                "Stale": m.stale_shares,
                "Get Failures": 0,
                "Local Work": m.accepted_shares * 2,
                "Remote Failures": 0,
                "Network Blocks": 100,
                "Total MH": m.hashrate_avg_ths * mhs_multiplier * m.uptime_seconds,
                "Work Utility": m.accepted_shares / (m.uptime_seconds / 60) if m.uptime_seconds > 0 else 0,
                "Difficulty Accepted": m.difficulty_accepted,
                "Difficulty Rejected": m.rejected_shares * 65536,
                "Difficulty Stale": m.stale_shares * 65536,
                "Best Share": m.best_share,
                "Temperature": m.temp_avg,
                "freq_avg": m.frequency_avg,
                "Fan Speed In": m.fan_speed_in,
                "Fan Speed Out": m.fan_speed_out,
                "Voltage": m.voltage,
                "Power": int(m.power_watts),
                "Efficiency": f"{m.power_efficiency:.2f}",
            }],
            "id": 1,
        }

    def _cmd_pools(self) -> dict:
        """Return pool configuration."""
        m = self._current_metrics
        pools_data = []

        for i, pool in enumerate(self.config.pools):
            pool_metrics = m.pools[i] if m and i < len(m.pools) else None
            pools_data.append({
                "POOL": i,
                "URL": pool.url,
                "Status": "Alive",
                "Priority": pool.priority,
                "Quota": 1,
                "Long Poll": "N",
                "Getworks": pool_metrics.getworks if pool_metrics else 0,
                "Accepted": pool_metrics.accepted if pool_metrics and pool_metrics.is_active else 0,
                "Rejected": pool_metrics.rejected if pool_metrics and pool_metrics.is_active else 0,
                "Works": pool_metrics.accepted if pool_metrics else 0,
                "Discarded": 0,
                "Stale": pool_metrics.stale if pool_metrics and pool_metrics.is_active else 0,
                "Get Failures": 0,
                "Remote Failures": 0,
                "User": pool.user,
                "Last Share Time": int(pool_metrics.last_share_time) if pool_metrics else 0,
                "Diff1 Shares": pool_metrics.accepted * 65536 if pool_metrics else 0,
                "Stratum Active": i == self.config.active_pool,
                "Stratum URL": pool.url,
                "Has GBT": False,
            })

        return {
            "STATUS": [self._create_success_status("Pools", 7)],
            "POOLS": pools_data,
            "id": 1,
        }

    def _cmd_devs(self) -> dict:
        """Return device statistics."""
        m = self._current_metrics
        if not m:
            return self._create_error_response("No metrics available")

        devs_data = []
        mhs_multiplier = 1_000_000

        for board in m.boards:
            devs_data.append({
                "ASC": board.board_id,
                "Name": f"AV{board.board_id}",
                "ID": board.board_id,
                "Enabled": "Y" if board.is_healthy else "N",
                "Status": "Alive" if board.is_healthy else "Dead",
                "Temperature": board.temp_pcb,
                "Chip Temp": board.temp_chip,
                "MHS av": board.hashrate_ths * mhs_multiplier,
                "MHS 5s": board.hashrate_ths * mhs_multiplier * 1.02,
                "MHS 1m": board.hashrate_ths * mhs_multiplier,
                "MHS 5m": board.hashrate_ths * mhs_multiplier,
                "MHS 15m": board.hashrate_ths * mhs_multiplier,
                "Accepted": board.accepted_shares,
                "Rejected": board.rejected_shares,
                "Hardware Errors": board.hardware_errors,
                "Utility": 0,
                "Last Share Pool": 0,
                "Last Share Time": int(time.time()) - 30,
                "Total MH": board.hashrate_ths * mhs_multiplier * m.uptime_seconds,
                "Frequency": board.frequency_mhz,
            })

        return {
            "STATUS": [self._create_success_status("Devs", 9)],
            "DEVS": devs_data,
            "id": 1,
        }

    def _cmd_stats(self) -> dict:
        """Return detailed statistics."""
        m = self._current_metrics
        if not m:
            return self._create_error_response("No metrics available")

        stats_data = {
            "STATS": 0,
            "ID": "AVA100",
            "Elapsed": m.uptime_seconds,
            "Calls": 0,
            "Wait": 0,
            "Max": 0,
            "Min": 99999999,
            "GHS 5s": f"{m.hashrate_5s_ths * 1000:.2f}",
            "GHS av": f"{m.hashrate_avg_ths * 1000:.2f}",
            "MM Count": self.specs.hashboards,
            "Smart Speed": 1,
            "Voltage Level": 0,
            "Nonce Mask": 25,
            "GHSmm": f"{m.hashrate_avg_ths * 1000 / self.specs.hashboards:.2f}",
            "Temp": m.temp_avg,
            "TMax": m.temp_max,
            "TAvg": m.temp_avg,
            "Fan": f"{m.fan_speed_avg}",
            "FanR": f"{m.fan_speed_avg * 100 // 6000}%",
            "PS": f"{int(m.power_watts)}W",
            "PLL": m.frequency_avg,
            "Ver": self.specs.firmware_version,
            "DNA": self.config.serial_number,
            "Elapsed": m.uptime_seconds,
            "Power Mode": m.power_mode.value,
        }

        # Add per-module data
        for board in m.boards:
            i = board.board_id
            stats_data[f"MM ID{i}"] = f"AV{i}"
            stats_data[f"PVT_T{i}"] = f"[{int(board.temp_pcb)} {int(board.temp_chip)}]"
            stats_data[f"ECHU{i}"] = board.chips_detected
            stats_data[f"ECMM{i}"] = 0

        # Add fan data
        for fan in m.fans:
            stats_data[f"Fan{fan.fan_id + 1}"] = fan.rpm

        return {
            "STATUS": [self._create_success_status("Stats", 70)],
            "STATS": [stats_data, {
                "STATS": 1,
                "ID": "POOL0",
                "Elapsed": m.uptime_seconds,
                "Pool Stale%%": 0.01,
            }],
            "id": 1,
        }

    def _cmd_estats(self) -> dict:
        """Return extended statistics."""
        m = self._current_metrics
        if not m:
            return self._create_error_response("No metrics available")

        estats_data = []
        for board in m.boards:
            estats_data.append({
                "MM ID": board.board_id,
                "Ver": self.specs.firmware_version,
                "DNA": f"{self.config.serial_number}-{board.board_id}",
                "Elapsed": m.uptime_seconds,
                "GHSspd": f"{board.hashrate_ths * 1000:.2f}",
                "DH": f"{board.hashrate_ths * 1000 * m.uptime_seconds / 3600:.2f}",
                "Temp": f"{int(board.temp_pcb)}",
                "TMax": f"{int(board.temp_chip)}",
                "Fan": m.fan_speed_avg,
                "FanR": f"{m.fan_speed_avg * 100 // 6000}%",
                "Vo": f"{board.voltage:.2f}",
                "PS": f"{int(m.power_watts / self.specs.hashboards)}",
                "PLL": board.frequency_mhz,
                "ECHU": f"[{board.chips_detected}]",
                "ECMM": f"[0]",
                "SF": board.frequency_mhz,
            })

        return {
            "STATUS": [self._create_success_status("EStats", 71)],
            "ESTATS": estats_data,
            "id": 1,
        }

    def _cmd_config(self) -> dict:
        """Return miner configuration."""
        return {
            "STATUS": [self._create_success_status("Config", 33)],
            "CONFIG": [{
                "ASC Count": self.specs.hashboards,
                "PGA Count": 0,
                "Pool Count": len(self.config.pools),
                "Strategy": "Failover",
                "Log Interval": 5,
                "Device Code": "AVA100",
                "OS": "Linux",
                "Hotplug": "5",
            }],
            "id": 1,
        }

    def _cmd_coin(self) -> dict:
        """Return coin information."""
        return {
            "STATUS": [self._create_success_status("Coin", 78)],
            "COIN": [{
                "Hash Method": self.specs.algorithm,
                "Current Block Time": time.time(),
                "Current Block Hash": "0" * 64,
                "LP": True,
                "Network Difficulty": 55621444139429.57,
            }],
            "id": 1,
        }

    def _cmd_asc(self, params: Optional[str]) -> dict:
        """Get info for specific ASC (hashboard)."""
        if not params:
            return self._create_error_response("Missing ASC number")

        try:
            asc_id = int(params)
        except ValueError:
            return self._create_error_response(f"Invalid ASC number: {params}")

        m = self._current_metrics
        if not m or asc_id >= len(m.boards):
            return self._create_error_response(f"ASC {asc_id} not found")

        board = m.boards[asc_id]
        mhs_multiplier = 1_000_000

        return {
            "STATUS": [self._create_success_status(f"ASC{asc_id}", 15)],
            "ASC": [{
                "ASC": asc_id,
                "Name": f"AV{asc_id}",
                "ID": asc_id,
                "Enabled": "Y" if board.is_healthy else "N",
                "Status": "Alive" if board.is_healthy else "Dead",
                "Temperature": board.temp_pcb,
                "Chip Temp": board.temp_chip,
                "MHS av": board.hashrate_ths * mhs_multiplier,
                "MHS 5s": board.hashrate_ths * mhs_multiplier,
                "Accepted": board.accepted_shares,
                "Rejected": board.rejected_shares,
                "Hardware Errors": board.hardware_errors,
                "Frequency": board.frequency_mhz,
                "Voltage": board.voltage,
            }],
            "id": 1,
        }

    def _cmd_asccount(self) -> dict:
        """Return ASC (hashboard) count."""
        return {
            "STATUS": [self._create_success_status("ASC Count", 34)],
            "ASCS": [{
                "Count": self.specs.hashboards,
            }],
            "id": 1,
        }

    def _cmd_lcd(self) -> dict:
        """Return LCD display info."""
        m = self._current_metrics
        return {
            "STATUS": [self._create_success_status("LCD", 72)],
            "LCD": [{
                "Elapsed": m.uptime_seconds if m else 0,
                "GHS av": f"{m.hashrate_avg_ths * 1000:.2f}" if m else "0.00",
                "GHS 5s": f"{m.hashrate_5s_ths * 1000:.2f}" if m else "0.00",
                "Temp": m.temp_avg if m else 0,
                "Fan": m.fan_speed_avg if m else 0,
            }],
            "id": 1,
        }

    def _cmd_debug(self) -> dict:
        """Return debug info."""
        return {
            "STATUS": [self._create_success_status("Debug", 73)],
            "DEBUG": [{
                "Protocol": self.protocol_name,
                "Model": self.specs.model,
                "Version": self.specs.firmware_version,
            }],
            "id": 1,
        }

    # Write Commands

    async def _cmd_switchpool(self, params: Optional[str]) -> dict:
        """Switch to specified pool."""
        if not params:
            return self._create_error_response("Missing pool number")

        try:
            pool_id = int(params)
            if 0 <= pool_id < len(self.config.pools):
                self.config.active_pool = pool_id
                logger.info("Switched pool", pool_id=pool_id)
                return {
                    "STATUS": [self._create_success_status(f"Switching to pool {pool_id}", 27)],
                    "id": 1,
                }
            else:
                return self._create_error_response(f"Invalid pool number: {pool_id}")
        except ValueError:
            return self._create_error_response(f"Invalid pool number: {params}")

    async def _cmd_addpool(self, params: Optional[str]) -> dict:
        """Add a new pool."""
        if not params:
            return self._create_error_response("Missing pool parameters")

        parts = params.split(',')
        if len(parts) < 2:
            return self._create_error_response("Invalid pool format: URL,USER[,PASS]")

        new_pool = PoolConfig(
            url=parts[0],
            user=parts[1],
            password=parts[2] if len(parts) > 2 else "x",
            priority=len(self.config.pools),
        )
        self.config.pools.append(new_pool)
        logger.info("Added pool", url=parts[0])

        return {
            "STATUS": [self._create_success_status(f"Added pool {len(self.config.pools) - 1}", 55)],
            "id": 1,
        }

    async def _cmd_removepool(self, params: Optional[str]) -> dict:
        """Remove a pool."""
        if not params:
            return self._create_error_response("Missing pool number")

        try:
            pool_id = int(params)
            if 0 <= pool_id < len(self.config.pools):
                self.config.pools.pop(pool_id)
                logger.info("Removed pool", pool_id=pool_id)
                return {
                    "STATUS": [self._create_success_status(f"Removed pool {pool_id}", 68)],
                    "id": 1,
                }
            else:
                return self._create_error_response(f"Invalid pool number: {pool_id}")
        except ValueError:
            return self._create_error_response(f"Invalid pool number: {params}")

    async def _cmd_enablepool(self, params: Optional[str]) -> dict:
        """Enable a pool."""
        return {
            "STATUS": [self._create_success_status(f"Enabled pool {params}", 47)],
            "id": 1,
        }

    async def _cmd_disablepool(self, params: Optional[str]) -> dict:
        """Disable a pool."""
        return {
            "STATUS": [self._create_success_status(f"Disabled pool {params}", 48)],
            "id": 1,
        }

    async def _cmd_restart(self) -> dict:
        """Restart mining software."""
        logger.info("Restart command received")
        await self.power.restart_mining()
        return {
            "STATUS": [self._create_success_status("Restarting", 50)],
            "id": 1,
        }

    async def _cmd_reboot(self) -> dict:
        """Reboot the device."""
        logger.info("Reboot command received")
        asyncio.create_task(self._delayed_reboot())
        return {
            "STATUS": [self._create_success_status("Rebooting", 51)],
            "id": 1,
        }

    async def _delayed_reboot(self):
        """Perform reboot after short delay."""
        import asyncio
        await asyncio.sleep(0.5)
        await self.power.reboot()

    async def _cmd_ascset(self, params: Optional[str]) -> dict:
        """Set ASC parameters."""
        # Parse: ASC|name,value
        if not params:
            return self._create_error_response("Missing ASC parameters")

        parts = params.split(',')
        if len(parts) < 2:
            return self._create_error_response("Invalid ASC set format")

        name = parts[0].lower()
        value = parts[1]

        logger.info("ASC set", name=name, value=value)

        return {
            "STATUS": [self._create_success_status(f"ASC set {name}", 118)],
            "id": 1,
        }

    async def _cmd_power(self, params: Optional[str]) -> dict:
        """Power control command."""
        if not params:
            return self._create_error_response("Missing power command")

        cmd = params.lower()

        if cmd == "off":
            await self.power.power_off()
        elif cmd == "on":
            await self.power.power_on()
        elif cmd == "low":
            await self.power.set_low_power()
        elif cmd == "normal":
            await self.power.set_normal_power()
        elif cmd == "high":
            await self.power.set_high_power()
        else:
            return self._create_error_response(f"Unknown power command: {cmd}")

        logger.info("Power command executed", command=cmd)

        return {
            "STATUS": [self._create_success_status(f"Power {cmd}", 200)],
            "id": 1,
        }
