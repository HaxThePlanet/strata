"""BTMiner protocol simulator for MicroBT Whatsminer devices."""

import asyncio
import base64
import hashlib
import json
import secrets
import time
from dataclasses import dataclass, field
from typing import Optional
import structlog

from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad

from .base import ProtocolHandler
from ..config import MinerConfig, MinerState, PowerMode, PoolConfig
from ..power.controller import PowerController
from ..metrics.generator import MetricsGenerator

logger = structlog.get_logger()


@dataclass
class AuthToken:
    """Authentication token for BTMiner API."""
    time_str: str
    salt: str
    newsalt: str
    created: float = field(default_factory=time.time)
    ip_address: str = ""

    def is_expired(self, max_age: int = 1800) -> bool:
        """Check if token is expired (default 30 min)."""
        return time.time() - self.created > max_age


class BTMinerProtocol(ProtocolHandler):
    """
    BTMiner API protocol implementation.

    Simulates the BTMiner API used by MicroBT Whatsminer devices.
    Includes token-based authentication for write commands.
    """

    # Read-only commands (no auth required)
    READ_COMMANDS = {
        'summary', 'pools', 'devs', 'status', 'get_psu',
        'get_miner_info', 'get_error_code', 'get_token',
        'devdetails', 'edevs', 'estats',
    }

    # Write commands (auth required)
    WRITE_COMMANDS = {
        'update_pools', 'restart', 'reboot', 'power_off', 'power_on',
        'pre_power_on', 'set_low_power', 'set_high_power', 'set_normal_power',
        'factory_reset', 'update_firmware', 'set_hostname', 'net_config',
    }

    def __init__(
        self,
        config: MinerConfig,
        power_controller: PowerController,
        metrics_generator: MetricsGenerator,
    ):
        super().__init__(config, power_controller, metrics_generator)
        # Token storage: ip -> list of tokens
        self._tokens: dict[str, list[AuthToken]] = {}
        self._max_tokens_per_ip = 32
        self._max_ips = 16

    @property
    def protocol_name(self) -> str:
        return "btminer"

    def parse_request(self, data: bytes) -> tuple[str, Optional[str]]:
        """Parse BTMiner request (JSON format)."""
        text = data.decode('utf-8', errors='ignore').strip().rstrip('\x00')

        try:
            request = json.loads(text)

            # Check for encrypted request
            if request.get('enc') == 1:
                return '__encrypted__', json.dumps(request)

            command = request.get('cmd', '')
            params = json.dumps(request) if len(request) > 1 else None
            return command, params

        except json.JSONDecodeError as e:
            logger.warning("Failed to parse BTMiner request", error=str(e))
            return '', None

    def format_response(self, response: dict) -> bytes:
        """Format response as JSON with newline terminator."""
        return json.dumps(response).encode('utf-8') + b'\n'

    async def handle_command(self, command: str, params: Optional[str] = None) -> dict:
        """Handle BTMiner API command."""
        # Handle encrypted commands
        if command == '__encrypted__':
            return await self._handle_encrypted_command(params)

        command = command.lower()

        # Token request
        if command == 'get_token':
            return self._cmd_get_token()

        # Read commands
        if command in self.READ_COMMANDS:
            handler = getattr(self, f'_cmd_{command}', None)
            if handler:
                return handler()
            return self._create_error_response(f"Command not implemented: {command}")

        # Write commands require encryption
        if command in self.WRITE_COMMANDS:
            return self._create_error_response("Write command requires authentication")

        return self._create_error_response(f"Unknown command: {command}")

    async def _handle_encrypted_command(self, params: Optional[str]) -> dict:
        """Handle an encrypted command request."""
        if not params:
            return self._create_error_response("Missing encrypted data")

        try:
            request = json.loads(params)
            encrypted_data = request.get('data', '')

            # Decrypt the command
            decrypted = self._decrypt_command(encrypted_data)
            if not decrypted:
                return self._create_error_response("Decryption failed")

            cmd_data = json.loads(decrypted)
            command = cmd_data.get('cmd', '').lower()

            logger.debug("Decrypted command", command=command)

            # Execute write command
            handler = getattr(self, f'_cmd_{command}', None)
            if handler:
                if asyncio.iscoroutinefunction(handler):
                    result = await handler(cmd_data)
                else:
                    result = handler(cmd_data)

                # Encrypt response
                return self._encrypt_response(result)

            return self._create_error_response(f"Unknown command: {command}")

        except Exception as e:
            logger.error("Encrypted command error", error=str(e))
            return self._create_error_response(str(e))

    def _generate_token(self, ip_address: str = "") -> AuthToken:
        """Generate a new authentication token."""
        # Clean old tokens
        self._cleanup_tokens()

        # Generate token components
        time_str = str(int(time.time()))
        salt = secrets.token_hex(16)
        newsalt = secrets.token_hex(16)

        token = AuthToken(
            time_str=time_str,
            salt=salt,
            newsalt=newsalt,
            ip_address=ip_address,
        )

        # Store token
        if ip_address not in self._tokens:
            self._tokens[ip_address] = []
        self._tokens[ip_address].append(token)

        # Limit tokens per IP
        if len(self._tokens[ip_address]) > self._max_tokens_per_ip:
            self._tokens[ip_address].pop(0)

        return token

    def _cleanup_tokens(self):
        """Remove expired tokens."""
        for ip in list(self._tokens.keys()):
            self._tokens[ip] = [t for t in self._tokens[ip] if not t.is_expired()]
            if not self._tokens[ip]:
                del self._tokens[ip]

    def _get_aes_key(self, password: str, salt: str) -> bytes:
        """Derive AES key from password and salt."""
        # BTMiner uses SHA256(password + salt) for key
        key_material = (password + salt).encode('utf-8')
        return hashlib.sha256(key_material).digest()

    def _decrypt_command(self, encrypted_b64: str) -> Optional[str]:
        """Decrypt an encrypted command."""
        try:
            encrypted = base64.b64decode(encrypted_b64)

            # Try each stored token
            for ip_tokens in self._tokens.values():
                for token in ip_tokens:
                    try:
                        key = self._get_aes_key(self.config.password, token.newsalt)
                        cipher = AES.new(key, AES.MODE_ECB)
                        decrypted = unpad(cipher.decrypt(encrypted), AES.block_size)
                        return decrypted.decode('utf-8')
                    except Exception:
                        continue

            logger.warning("No valid token found for decryption")
            return None

        except Exception as e:
            logger.error("Decryption error", error=str(e))
            return None

    def _encrypt_response(self, response: dict) -> dict:
        """Encrypt a response for the client."""
        # BTMiner typically returns unencrypted responses
        # but we include enc flag for consistency
        return response

    def _create_btminer_response(self, msg: str, status: str = "S", code: int = 0) -> dict:
        """Create standard BTMiner response format."""
        return {
            "STATUS": status,
            "When": int(time.time()),
            "Code": code,
            "Msg": msg,
            "Description": "btminer",
        }

    # Read Commands

    def _cmd_get_token(self) -> dict:
        """Get authentication token."""
        token = self._generate_token()
        return {
            "STATUS": "S",
            "When": int(time.time()),
            "Code": 134,
            "Msg": "get_token",
            "Description": "btminer",
            "Msg": {
                "time": token.time_str,
                "salt": token.salt,
                "newsalt": token.newsalt,
            },
        }

    def _cmd_summary(self) -> dict:
        """Return summary statistics."""
        m = self._current_metrics
        if not m:
            return self._create_error_response("No metrics available")

        mhs_multiplier = 1_000_000

        return {
            **self._create_btminer_response("summary", code=0),
            "SUMMARY": [{
                "Elapsed": m.uptime_seconds,
                "MHS av": m.hashrate_avg_ths * mhs_multiplier,
                "MHS 5s": m.hashrate_5s_ths * mhs_multiplier,
                "MHS 1m": m.hashrate_1m_ths * mhs_multiplier,
                "MHS 5m": m.hashrate_5m_ths * mhs_multiplier,
                "MHS 15m": m.hashrate_15m_ths * mhs_multiplier,
                "HS RT": m.hashrate_1s_ths * mhs_multiplier,
                "Found Blocks": 0,
                "Getworks": sum(p.getworks for p in m.pools),
                "Accepted": m.accepted_shares,
                "Rejected": m.rejected_shares,
                "Hardware Errors": m.hardware_errors,
                "Utility": m.accepted_shares / (m.uptime_seconds / 60) if m.uptime_seconds > 0 else 0,
                "Discarded": 0,
                "Stale": m.stale_shares,
                "Temperature": m.temp_avg,
                "freq_avg": m.frequency_avg,
                "Fan Speed In": m.fan_speed_in,
                "Fan Speed Out": m.fan_speed_out,
                "Power": int(m.power_watts),
                "Power_RT": int(m.power_watts),
                "Upfreq Complete": 1 if m.power_mode != PowerMode.OFF else 0,
                "Env Temp": m.env_temp,
                "Power Mode": self._power_mode_name(m.power_mode),
                "Factory GHS": int(self.specs.hashrate_th * 1000),
                "Power Limit": int(self.specs.power_watts),
                "Chip Temp Min": min(b.temp_chip for b in m.boards) if m.boards else 0,
                "Chip Temp Max": m.temp_chip_max,
                "Chip Temp Avg": m.temp_chip_avg,
            }],
        }

    def _power_mode_name(self, mode: PowerMode) -> str:
        """Convert power mode to BTMiner string."""
        mode_names = {
            PowerMode.OFF: "Off",
            PowerMode.STANDBY: "Standby",
            PowerMode.LOW: "Low",
            PowerMode.NORMAL: "Normal",
            PowerMode.HIGH: "High",
            PowerMode.CURTAILED: "Curtailed",
        }
        return mode_names.get(mode, "Normal")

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
                "Getworks": pool_metrics.getworks if pool_metrics else 0,
                "Accepted": pool_metrics.accepted if pool_metrics and pool_metrics.is_active else 0,
                "Rejected": pool_metrics.rejected if pool_metrics and pool_metrics.is_active else 0,
                "Stale": pool_metrics.stale if pool_metrics and pool_metrics.is_active else 0,
                "User": pool.user,
                "Stratum Active": i == self.config.active_pool,
                "Stratum URL": pool.url,
            })

        return {
            **self._create_btminer_response("pools", code=7),
            "POOLS": pools_data,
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
                "Name": f"SM{board.board_id}",
                "ID": board.board_id,
                "Enabled": "Y" if board.is_healthy else "N",
                "Status": "Alive" if board.is_healthy else "Dead",
                "Temperature": board.temp_pcb,
                "Chip Temp": board.temp_chip,
                "MHS av": board.hashrate_ths * mhs_multiplier,
                "MHS 5s": board.hashrate_ths * mhs_multiplier,
                "MHS 1m": board.hashrate_ths * mhs_multiplier,
                "MHS 5m": board.hashrate_ths * mhs_multiplier,
                "MHS 15m": board.hashrate_ths * mhs_multiplier,
                "Accepted": board.accepted_shares,
                "Rejected": board.rejected_shares,
                "Hardware Errors": board.hardware_errors,
                "Frequency": board.frequency_mhz,
                "Voltage": board.voltage,
            })

        return {
            **self._create_btminer_response("devs", code=9),
            "DEVS": devs_data,
        }

    def _cmd_status(self) -> dict:
        """Return BTMiner status."""
        m = self._current_metrics

        return {
            **self._create_btminer_response("status", code=0),
            "STATUS": {
                "BTMiner": "2.0.4",
                "Miner": self.specs.firmware_version,
                "CompileTime": "2023-12-01 12:00:00",
                "Type": self.specs.model,
                "State": m.miner_state.value if m else "offline",
                "Power Mode": self._power_mode_name(m.power_mode) if m else "Off",
                "Uptime": m.uptime_seconds if m else 0,
            },
        }

    def _cmd_get_psu(self) -> dict:
        """Return PSU information."""
        m = self._current_metrics
        if not m:
            return self._create_error_response("No metrics available")

        psu = m.psu
        return {
            **self._create_btminer_response("get_psu", code=0),
            "PSU": [{
                "Model": psu.model,
                "Name": psu.model,
                "Hw Ver": "1.0",
                "Sw Ver": "1.0",
                "Serial No": self.config.serial_number + "-PSU",
                "Pout": int(psu.power_out_watts),
                "Pin": int(psu.power_in_watts),
                "Iin": round(psu.current_in, 2),
                "Vin": round(psu.voltage_in, 1),
                "Iout": round(psu.current_out, 1),
                "Vout": round(psu.voltage_out, 2),
                "FanSpeed": psu.fan_rpm,
                "Temp0": int(psu.temp_1),
                "Temp1": int(psu.temp_2),
            }],
        }

    def _cmd_get_miner_info(self) -> dict:
        """Return miner hardware info."""
        return {
            **self._create_btminer_response("get_miner_info", code=0),
            "INFO": {
                "Model": self.specs.model,
                "Manufacturer": self.specs.manufacturer,
                "Serial": self.config.serial_number,
                "MAC": self.config.mac_address,
                "Hostname": self.config.hostname,
                "IP": self.config.ip_address,
                "Firmware": self.specs.firmware_version,
                "Hashboards": self.specs.hashboards,
                "Fans": self.specs.fans,
            },
        }

    def _cmd_get_error_code(self) -> dict:
        """Return error codes."""
        m = self._current_metrics
        errors = []

        if m and m.errors:
            for error in m.errors:
                errors.append({
                    "Code": error.code,
                    "Msg": error.message,
                    "Board": error.board,
                })

        return {
            **self._create_btminer_response("get_error_code", code=0),
            "ERRORS": errors,
        }

    # Write Commands (require authentication)

    async def _cmd_update_pools(self, data: dict) -> dict:
        """Update pool configuration."""
        pools = data.get('pools', [])
        if not pools:
            return self._create_error_response("No pools provided")

        self.config.pools = []
        for i, pool in enumerate(pools):
            self.config.pools.append(PoolConfig(
                url=pool.get('url', ''),
                user=pool.get('user', ''),
                password=pool.get('pass', 'x'),
                priority=i,
            ))

        self.config.active_pool = 0
        logger.info("Pools updated", count=len(pools))

        return self._create_btminer_response("update_pools", code=0)

    async def _cmd_restart(self, data: dict = None) -> dict:
        """Restart BTMiner software."""
        logger.info("Restart command received")
        await self.power.restart_mining()
        return self._create_btminer_response("restart", code=0)

    async def _cmd_reboot(self, data: dict = None) -> dict:
        """Reboot the device."""
        logger.info("Reboot command received")
        asyncio.create_task(self._delayed_reboot())
        return self._create_btminer_response("reboot", code=0)

    async def _delayed_reboot(self):
        await asyncio.sleep(0.5)
        await self.power.reboot()

    async def _cmd_power_off(self, data: dict = None) -> dict:
        """Power off - stop mining, PSU standby."""
        logger.info("Power off command received")
        await self.power.set_standby()
        return self._create_btminer_response("power_off", code=0)

    async def _cmd_power_on(self, data: dict = None) -> dict:
        """Power on - resume mining."""
        logger.info("Power on command received")
        if self.power.mode == PowerMode.OFF:
            await self.power.power_on()
        else:
            await self.power.set_normal_power()
        return self._create_btminer_response("power_on", code=0)

    async def _cmd_pre_power_on(self, data: dict = None) -> dict:
        """Pre-power on - preheat before full power."""
        logger.info("Pre-power on command received")
        # Simulate preheating with low power
        await self.power.set_low_power()
        return self._create_btminer_response("pre_power_on", code=0)

    async def _cmd_set_low_power(self, data: dict = None) -> dict:
        """Set low power mode."""
        logger.info("Set low power command received")
        await self.power.set_low_power()
        return self._create_btminer_response("set_low_power", code=0)

    async def _cmd_set_normal_power(self, data: dict = None) -> dict:
        """Set normal power mode."""
        logger.info("Set normal power command received")
        await self.power.set_normal_power()
        return self._create_btminer_response("set_normal_power", code=0)

    async def _cmd_set_high_power(self, data: dict = None) -> dict:
        """Set high power mode."""
        logger.info("Set high power command received")
        await self.power.set_high_power()
        return self._create_btminer_response("set_high_power", code=0)

    async def _cmd_factory_reset(self, data: dict = None) -> dict:
        """Factory reset the miner."""
        logger.info("Factory reset command received")
        # Reset pools to default
        self.config.pools = [
            PoolConfig(url="stratum+tcp://pool.example.com:3333", user="default", priority=0),
        ]
        self.config.active_pool = 0
        await self.power.reboot()
        return self._create_btminer_response("factory_reset", code=0)

    async def _cmd_update_firmware(self, data: dict = None) -> dict:
        """Start firmware update."""
        logger.info("Firmware update command received")
        # Simulate firmware update
        return self._create_btminer_response("update_firmware", code=0)

    async def _cmd_set_hostname(self, data: dict = None) -> dict:
        """Set miner hostname."""
        hostname = data.get('hostname', '') if data else ''
        if hostname:
            self.config.hostname = hostname
            logger.info("Hostname updated", hostname=hostname)
        return self._create_btminer_response("set_hostname", code=0)

    async def _cmd_net_config(self, data: dict = None) -> dict:
        """Configure network settings."""
        # In simulation, we don't actually change network settings
        logger.info("Network config command received", data=data)
        return self._create_btminer_response("net_config", code=0)
