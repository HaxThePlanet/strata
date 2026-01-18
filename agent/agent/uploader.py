"""Cloud uploader for syncing data with the cloud platform."""

import asyncio
import json
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

import aiohttp
import structlog
from tenacity import retry, stop_after_attempt, wait_exponential

from agent.config import AgentConfig
from agent.protocols.base import MinerInfo, MinerMetrics
from agent.poller import PollResult
from agent.commander import CommandExecResult, MinerCommand, CommandType

logger = structlog.get_logger()


@dataclass
class AgentHeartbeat:
    """Agent heartbeat data."""
    version: str
    hostname: str
    ip_address: str
    os_info: str
    miner_count: int
    cpu_usage: float | None = None
    memory_usage: float | None = None


class CloudUploader:
    """Handles communication with the cloud platform."""

    def __init__(self, config: AgentConfig):
        self.config = config
        self.base_url = config.cloud_url.rstrip("/")
        self.api_key = config.api_key
        self._session: aiohttp.ClientSession | None = None
        self._agent_id: str | None = None
        self._organization_id: str | None = None
        self._site_id: str | None = None

    async def _get_session(self) -> aiohttp.ClientSession:
        """Get or create HTTP session."""
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                timeout=aiohttp.ClientTimeout(total=self.config.cloud_timeout),
            )
        return self._session

    async def close(self) -> None:
        """Close HTTP session."""
        if self._session and not self._session.closed:
            await self._session.close()

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10))
    async def _request(
        self,
        method: str,
        path: str,
        data: dict | None = None,
    ) -> dict[str, Any]:
        """Make HTTP request to cloud API."""
        session = await self._get_session()
        url = f"{self.base_url}/api/v1{path}"
        
        async with session.request(method, url, json=data) as response:
            if response.status >= 400:
                text = await response.text()
                logger.error(
                    "API request failed",
                    method=method,
                    path=path,
                    status=response.status,
                    response=text,
                )
                response.raise_for_status()
            
            return await response.json()

    async def register(self, heartbeat: AgentHeartbeat) -> dict[str, Any]:
        """Register agent with cloud platform."""
        logger.info("Registering with cloud platform")
        
        result = await self._request("POST", "/agent/register", {
            "api_key": self.api_key,
            "version": heartbeat.version,
            "hostname": heartbeat.hostname,
            "ip_address": heartbeat.ip_address,
            "os_info": heartbeat.os_info,
        })
        
        self._agent_id = result.get("agent_id")
        self._organization_id = result.get("organization_id")
        self._site_id = result.get("site_id")
        
        logger.info(
            "Registered with cloud",
            agent_id=self._agent_id,
            site_id=self._site_id,
        )
        
        return result

    async def send_heartbeat(self, heartbeat: AgentHeartbeat) -> dict[str, Any]:
        """Send heartbeat to cloud platform."""
        result = await self._request("POST", "/agent/heartbeat", {
            "version": heartbeat.version,
            "hostname": heartbeat.hostname,
            "ip_address": heartbeat.ip_address,
            "os_info": heartbeat.os_info,
            "miner_count": heartbeat.miner_count,
            "cpu_usage": heartbeat.cpu_usage,
            "memory_usage": heartbeat.memory_usage,
        })
        
        logger.debug("Heartbeat sent", pending_commands=result.get("pending_commands", 0))
        return result

    async def upload_discovered_miners(self, miners: list[MinerInfo]) -> dict[str, Any]:
        """Upload discovered miners to cloud."""
        if not miners:
            return {"created": 0, "updated": 0}
        
        logger.info("Uploading discovered miners", count=len(miners))
        
        miner_data = []
        for m in miners:
            miner_data.append({
                "ip_address": m.ip_address,
                "mac_address": m.mac_address,
                "manufacturer": m.manufacturer.value,
                "model": m.model,
                "hostname": m.hostname,
                "serial_number": m.serial_number,
                "firmware_version": m.firmware_version,
                "api_port": m.api_port,
            })
        
        return await self._request("POST", "/agent/miners/discovered", miner_data)

    async def upload_metrics(self, poll_result: PollResult) -> dict[str, Any]:
        """Upload metrics batch to cloud."""
        if not poll_result.metrics:
            return {"processed": 0}
        
        metrics_data = []
        for miner_id, metrics in poll_result.metrics:
            metrics_data.append({
                "miner_id": str(miner_id),
                "timestamp": metrics.timestamp.isoformat(),
                "hashrate": metrics.hashrate,
                "hashrate_avg": metrics.hashrate_avg,
                "temp_chip_max": metrics.temp_chip_max,
                "temp_chip_avg": metrics.temp_chip_avg,
                "temp_board_max": metrics.temp_board_max,
                "fan_speed_avg": metrics.fan_speed_avg,
                "power": metrics.power,
                "efficiency": metrics.efficiency,
                "accepted": metrics.accepted,
                "rejected": metrics.rejected,
                "hw_errors": metrics.hw_errors,
                "uptime": metrics.uptime,
                "pool_url": metrics.pool_url,
                "pool_user": metrics.pool_user,
            })
        
        return await self._request("POST", "/agent/metrics", {
            "agent_id": self._agent_id,
            "timestamp": poll_result.timestamp.isoformat(),
            "metrics": metrics_data,
        })

    async def get_pending_commands(self) -> list[MinerCommand]:
        """Fetch pending commands from cloud."""
        result = await self._request("GET", "/agent/commands")
        
        commands = []
        for cmd_data in result:
            commands.append(MinerCommand(
                id=UUID(cmd_data["id"]),
                miner_id=UUID(cmd_data["miner_id"]) if cmd_data.get("miner_id") else None,
                ip_address=cmd_data.get("ip_address", ""),
                api_port=cmd_data.get("api_port", 4028),
                api_password=cmd_data.get("api_password"),
                command_type=CommandType(cmd_data["command_type"]),
                parameters=cmd_data.get("parameters"),
            ))
        
        if commands:
            logger.info("Received pending commands", count=len(commands))
        
        return commands

    async def report_command_result(self, result: CommandExecResult) -> None:
        """Report command execution result to cloud."""
        await self._request("POST", f"/agent/commands/{result.command_id}/result", {
            "status": "completed" if result.success else "failed",
            "result": result.data,
            "error_message": result.message if not result.success else None,
        })
        
        logger.debug(
            "Reported command result",
            command_id=str(result.command_id),
            success=result.success,
        )

    @property
    def agent_id(self) -> str | None:
        """Get registered agent ID."""
        return self._agent_id

    @property
    def site_id(self) -> str | None:
        """Get assigned site ID."""
        return self._site_id
