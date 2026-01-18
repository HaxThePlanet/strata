"""CGMiner protocol simulator for Bitmain Antminer devices."""

import json
import time
from typing import Optional
import structlog

from .base import ProtocolHandler
from ..config import MinerConfig, MinerState, PowerMode, PoolConfig
from ..power.controller import PowerController
from ..metrics.generator import MetricsGenerator

logger = structlog.get_logger()


class CGMinerProtocol(ProtocolHandler):
    """
    CGMiner API protocol implementation.

    Simulates the CGMiner API used by Bitmain Antminer devices.
    Supports both text and JSON request formats.
    """

    @property
    def protocol_name(self) -> str:
        return "cgminer"

    def parse_request(self, data: bytes) -> tuple[str, Optional[str]]:
        """Parse CGMiner request (text or JSON format)."""
        text = data.decode('utf-8', errors='ignore').strip().rstrip('\x00')

        # Try JSON format first
        if text.startswith('{'):
            try:
                request = json.loads(text)
                command = request.get('command', '')
                params = request.get('parameter', None)
                return command, params
            except json.JSONDecodeError:
                pass

        # Fall back to text format: command|parameter
        if '|' in text:
            parts = text.split('|', 1)
            return parts[0], parts[1] if len(parts) > 1 else None

        return text, None

    def format_response(self, response: dict) -> bytes:
        """Format response as JSON with null terminator."""
        return json.dumps(response).encode('utf-8') + b'\x00'

    async def handle_command(self, command: str, params: Optional[str] = None) -> dict:
        """Handle CGMiner API command."""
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
        elif command == 'config':
            return self._cmd_config()
        elif command == 'coin':
            return self._cmd_coin()

        # Write commands (privileged)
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

        # Power control commands (extended API)
        elif command == 'power_off':
            return await self._cmd_power_off()
        elif command == 'power_on':
            return await self._cmd_power_on()
        elif command == 'set_power_mode':
            return await self._cmd_set_power_mode(params)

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
                "CompileTime": "2023-06-01 12:00:00",
                "Type": self.specs.model,
            }],
            "id": 1,
        }

    def _cmd_summary(self) -> dict:
        """Return summary statistics."""
        m = self._current_metrics
        if not m:
            return self._create_error_response("No metrics available")

        # Convert TH/s to MH/s for CGMiner format
        mhs_multiplier = 1_000_000

        return {
            "STATUS": [self._create_success_status("Summary", 11)],
            "SUMMARY": [{
                "Elapsed": m.uptime_seconds,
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
                "Power": int(m.power_watts),
                "Power Mode": m.power_mode.value,
                "Chip Temp Avg": m.temp_chip_avg,
                "Chip Temp Max": m.temp_chip_max,
            }],
            "id": 1,
        }

    def _cmd_pools(self) -> dict:
        """Return pool configuration."""
        m = self._current_metrics
        pools_data = []

        pools = m.pools if m else []
        if not pools:
            # Use config pools
            for i, pool in enumerate(self.config.pools):
                pools_data.append({
                    "POOL": i,
                    "URL": pool.url,
                    "Status": "Alive",
                    "Priority": pool.priority,
                    "Quota": 1,
                    "Long Poll": "N",
                    "Getworks": 0,
                    "Accepted": 0,
                    "Rejected": 0,
                    "Works": 0,
                    "Discarded": 0,
                    "Stale": 0,
                    "Get Failures": 0,
                    "Remote Failures": 0,
                    "User": pool.user,
                    "Last Share Time": 0,
                    "Diff1 Shares": 0,
                    "Proxy": "",
                    "Difficulty Accepted": 0,
                    "Difficulty Rejected": 0,
                    "Difficulty Stale": 0,
                    "Last Share Difficulty": 0,
                    "Stratum Active": True,
                    "Stratum URL": pool.url,
                    "Has GBT": False,
                })
        else:
            for pool in pools:
                pools_data.append({
                    "POOL": pool.pool_id,
                    "URL": pool.url,
                    "Status": pool.status,
                    "Priority": pool.priority,
                    "Quota": 1,
                    "Long Poll": "N",
                    "Getworks": pool.getworks,
                    "Accepted": pool.accepted if pool.is_active else 0,
                    "Rejected": pool.rejected if pool.is_active else 0,
                    "Works": pool.accepted,
                    "Discarded": 0,
                    "Stale": pool.stale if pool.is_active else 0,
                    "Get Failures": 0,
                    "Remote Failures": 0,
                    "User": pool.user,
                    "Last Share Time": int(pool.last_share_time),
                    "Diff1 Shares": pool.accepted * 65536,
                    "Proxy": "",
                    "Difficulty Accepted": pool.accepted * pool.difficulty,
                    "Difficulty Rejected": pool.rejected * pool.difficulty,
                    "Difficulty Stale": pool.stale * pool.difficulty,
                    "Last Share Difficulty": pool.difficulty,
                    "Stratum Active": pool.is_active,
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
                "Name": f"BC{board.board_id}",
                "ID": board.board_id,
                "Enabled": "Y" if board.is_healthy else "N",
                "Status": "Alive" if board.is_healthy else "Dead",
                "Temperature": board.temp_pcb,
                "Chip Temperature": board.temp_chip,
                "MHS av": board.hashrate_ths * mhs_multiplier,
                "MHS 5s": board.hashrate_ths * mhs_multiplier * 1.02,  # Slight variance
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
                "Voltage": board.voltage,
            })

        return {
            "STATUS": [self._create_success_status("Devs", 9)],
            "DEVS": devs_data,
            "id": 1,
        }

    def _cmd_stats(self) -> dict:
        """Return detailed chip statistics."""
        m = self._current_metrics
        if not m:
            return self._create_error_response("No metrics available")

        # Build detailed stats block
        stats_data = {
            "STATS": 0,
            "ID": "BC50",
            "Elapsed": m.uptime_seconds,
            "Calls": 0,
            "Wait": 0,
            "Max": 0,
            "Min": 99999999,
            "GHS 5s": f"{m.hashrate_5s_ths * 1000:.2f}",
            "GHS av": f"{m.hashrate_avg_ths * 1000:.2f}",
            "miner_count": self.specs.hashboards,
            "frequency": m.frequency_avg,
            "fan_num": self.specs.fans,
            "chain_num": self.specs.hashboards,
            "hwp_total": m.hardware_errors,
            "miner_version": self.specs.firmware_version,
            "Env Temp": m.env_temp,
        }

        # Add per-chain data
        for board in m.boards:
            i = board.board_id + 1
            stats_data[f"chain_acn{i}"] = board.chips_detected
            stats_data[f"chain_acs{i}"] = "o" * board.chips_detected + "x" * (board.chips_expected - board.chips_detected)
            stats_data[f"chain_hw{i}"] = board.hardware_errors
            stats_data[f"chain_rate{i}"] = f"{board.hashrate_ths * 1000:.2f}"
            stats_data[f"temp{i}"] = int(board.temp_pcb)
            stats_data[f"temp2_{i}"] = int(board.temp_chip)
            stats_data[f"freq{i}"] = board.frequency_mhz

        # Add fan data
        for fan in m.fans:
            stats_data[f"fan{fan.fan_id + 1}"] = fan.rpm

        return {
            "STATUS": [self._create_success_status("Stats", 70)],
            "STATS": [stats_data],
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
                "Device Code": "",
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

        url = parts[0]
        user = parts[1]
        password = parts[2] if len(parts) > 2 else "x"

        new_pool = PoolConfig(
            url=url,
            user=user,
            password=password,
            priority=len(self.config.pools),
        )
        self.config.pools.append(new_pool)
        logger.info("Added pool", url=url, user=user)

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
        # In simulation, all pools are enabled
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
        # Schedule reboot (don't await, let response go first)
        asyncio.create_task(self._delayed_reboot())
        return {
            "STATUS": [self._create_success_status("Rebooting", 51)],
            "id": 1,
        }

    async def _delayed_reboot(self):
        """Perform reboot after short delay."""
        await asyncio.sleep(0.5)
        await self.power.reboot()

    # Extended Power Control Commands

    async def _cmd_power_off(self) -> dict:
        """Power off the miner."""
        logger.info("Power off command received")
        await self.power.power_off()
        return {
            "STATUS": [self._create_success_status("Powering off", 100)],
            "id": 1,
        }

    async def _cmd_power_on(self) -> dict:
        """Power on the miner."""
        logger.info("Power on command received")
        await self.power.power_on()
        return {
            "STATUS": [self._create_success_status("Powering on", 101)],
            "id": 1,
        }

    async def _cmd_set_power_mode(self, params: Optional[str]) -> dict:
        """Set power mode (low/normal/high)."""
        if not params:
            return self._create_error_response("Missing power mode")

        mode_map = {
            "low": PowerMode.LOW,
            "normal": PowerMode.NORMAL,
            "high": PowerMode.HIGH,
        }

        mode = mode_map.get(params.lower())
        if not mode:
            return self._create_error_response(f"Invalid power mode: {params}")

        logger.info("Set power mode command", mode=params)
        success = await self.power.set_low_power() if mode == PowerMode.LOW else \
                  await self.power.set_normal_power() if mode == PowerMode.NORMAL else \
                  await self.power.set_high_power()

        if success:
            return {
                "STATUS": [self._create_success_status(f"Power mode set to {params}", 102)],
                "id": 1,
            }
        else:
            return self._create_error_response(f"Failed to set power mode: {params}")
