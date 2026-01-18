"""Command executor for miner control operations."""

import asyncio
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import UUID

import structlog

from agent.protocols.base import PoolConfig, CommandResult
from agent.protocols.pyasic_adapter import PyasicAdapter

logger = structlog.get_logger()


class CommandType(str, Enum):
    """Types of commands that can be executed."""
    REBOOT = "reboot"
    RESTART = "restart"
    POOL_UPDATE = "pool_update"
    POWER_ON = "power_on"
    POWER_OFF = "power_off"
    SET_POWER_MODE = "set_power_mode"
    LED_ON = "led_on"
    LED_OFF = "led_off"


@dataclass
class MinerCommand:
    """Command to execute on a miner."""
    id: UUID
    miner_id: UUID
    ip_address: str
    api_port: int
    api_password: str | None
    command_type: CommandType
    parameters: dict[str, Any] | None = None


@dataclass
class CommandExecResult:
    """Result of command execution."""
    command_id: UUID
    miner_id: UUID
    success: bool
    message: str | None = None
    data: dict[str, Any] | None = None
    executed_at: datetime = None

    def __post_init__(self):
        if self.executed_at is None:
            self.executed_at = datetime.now(timezone.utc)


class CommandExecutor:
    """Executes commands on miners."""

    def __init__(self, timeout: float = 30.0):
        self.timeout = timeout
        self.adapter = PyasicAdapter()

    async def execute(self, command: MinerCommand) -> CommandExecResult:
        """Execute a command on a miner."""
        logger.info(
            "Executing command",
            command_id=str(command.id),
            miner_id=str(command.miner_id),
            type=command.command_type.value,
            ip=command.ip_address,
        )

        try:
            result = await self._dispatch_command(command)
            
            return CommandExecResult(
                command_id=command.id,
                miner_id=command.miner_id,
                success=result.success,
                message=result.message,
                data=result.data,
            )

        except Exception as e:
            logger.error(
                "Command execution failed",
                command_id=str(command.id),
                error=str(e),
            )
            return CommandExecResult(
                command_id=command.id,
                miner_id=command.miner_id,
                success=False,
                message=str(e),
            )

    async def _dispatch_command(self, command: MinerCommand) -> CommandResult:
        """Dispatch command to appropriate handler."""
        ip = command.ip_address
        port = command.api_port
        password = command.api_password
        params = command.parameters or {}

        match command.command_type:
            case CommandType.REBOOT:
                return await self.adapter.reboot(ip, port, password, self.timeout)
            
            case CommandType.RESTART:
                return await self.adapter.restart_mining(ip, port, password, self.timeout)
            
            case CommandType.POOL_UPDATE:
                pools = self._parse_pools(params)
                return await self.adapter.set_pools(ip, pools, port, password, self.timeout)
            
            case CommandType.LED_ON:
                return await self.adapter.led_on(ip, port, password, self.timeout)
            
            case CommandType.LED_OFF:
                return await self.adapter.led_off(ip, port, password, self.timeout)
            
            case CommandType.SET_POWER_MODE:
                mode = params.get("mode", "normal")
                return await self.adapter.set_power_mode(ip, mode, port, password, self.timeout)
            
            case _:
                return CommandResult(
                    success=False,
                    message=f"Unknown command type: {command.command_type}",
                )

    def _parse_pools(self, params: dict) -> list[PoolConfig]:
        """Parse pool configuration from command parameters."""
        pools = []
        
        # Check for pool1, pool2, pool3 format
        for i in range(1, 4):
            url_key = f"pool{i}_url"
            worker_key = f"pool{i}_worker"
            pass_key = f"pool{i}_password"
            
            if url_key in params and params[url_key]:
                pools.append(PoolConfig(
                    url=params[url_key],
                    worker=params.get(worker_key, ""),
                    password=params.get(pass_key, "x"),
                ))
        
        # Also check for pools array format
        if "pools" in params:
            for pool_data in params["pools"]:
                pools.append(PoolConfig(
                    url=pool_data.get("url", ""),
                    worker=pool_data.get("worker", ""),
                    password=pool_data.get("password", "x"),
                ))
        
        return pools

    async def execute_batch(
        self,
        commands: list[MinerCommand],
        concurrency: int = 10,
    ) -> list[CommandExecResult]:
        """Execute multiple commands with controlled concurrency."""
        semaphore = asyncio.Semaphore(concurrency)

        async def execute_with_semaphore(cmd: MinerCommand) -> CommandExecResult:
            async with semaphore:
                return await self.execute(cmd)

        tasks = [execute_with_semaphore(cmd) for cmd in commands]
        return await asyncio.gather(*tasks)
