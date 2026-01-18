"""Core agent orchestration."""

import asyncio
from datetime import datetime, timezone
import platform
import socket
from typing import Any

import httpx
import structlog

from agent.config import AgentConfig
from agent.scanner import NetworkScanner
from agent.poller import MinerPoller
from agent.commander import CommandExecutor
from agent.uploader import CloudUploader

logger = structlog.get_logger()


class AgentCore:
    """Core agent orchestrating all components."""

    def __init__(self, config: AgentConfig):
        self.config = config
        self.scanner = NetworkScanner(config.miner_timeout_seconds)
        self.poller = MinerPoller(config)
        self.commander = CommandExecutor(config)
        self.uploader = CloudUploader(config)

        self._running = False
        self._tasks: list[asyncio.Task] = []
        self._miners: dict[str, dict] = {}  # ip -> miner info
        self._agent_info: dict[str, Any] = {}
        self._start_time = datetime.now(timezone.utc)

    async def start(self) -> None:
        """Start all agent components."""
        self._running = True

        # Register with cloud
        await self._register()

        # Start background tasks
        self._tasks = [
            asyncio.create_task(self._heartbeat_loop()),
            asyncio.create_task(self._polling_loop()),
            asyncio.create_task(self._command_loop()),
        ]

        if self.config.scan_enabled:
            self._tasks.append(asyncio.create_task(self._scan_loop()))

        logger.info("Agent core started", task_count=len(self._tasks))

    async def stop(self) -> None:
        """Stop all agent components."""
        self._running = False

        # Cancel all tasks
        for task in self._tasks:
            task.cancel()

        # Wait for tasks to complete
        await asyncio.gather(*self._tasks, return_exceptions=True)

        # Close uploader
        await self.uploader.close()

        logger.info("Agent core stopped")

    async def _register(self) -> None:
        """Register agent with cloud."""
        hostname = socket.gethostname()
        try:
            ip_address = socket.gethostbyname(hostname)
        except socket.error:
            ip_address = "unknown"

        registration_data = {
            "version": "0.1.0",
            "hostname": hostname,
            "ip_address": ip_address,
            "os_info": f"{platform.system()} {platform.release()}",
        }

        try:
            result = await self.uploader.register(registration_data)
            self._agent_info = result
            logger.info(
                "Agent registered",
                agent_id=result.get("agent_id"),
                site_id=result.get("site_id"),
            )

            # Update config from server
            if "poll_interval_seconds" in result:
                self.config.poll_interval_seconds = result["poll_interval_seconds"]
            if "scan_subnets" in result and result["scan_subnets"]:
                self.config.scan_subnets = result["scan_subnets"].split(",")

        except Exception as e:
            logger.error("Failed to register agent", error=str(e))
            raise

    async def _heartbeat_loop(self) -> None:
        """Send periodic heartbeats to cloud."""
        while self._running:
            try:
                await asyncio.sleep(self.config.heartbeat_interval_seconds)

                hostname = socket.gethostname()
                try:
                    ip_address = socket.gethostbyname(hostname)
                except socket.error:
                    ip_address = "unknown"

                uptime = (datetime.now(timezone.utc) - self._start_time).total_seconds()

                heartbeat_data = {
                    "version": "0.1.0",
                    "hostname": hostname,
                    "ip_address": ip_address,
                    "os_info": f"{platform.system()} {platform.release()}",
                    "miner_count": len(self._miners),
                    "uptime_seconds": int(uptime),
                }

                result = await self.uploader.heartbeat(heartbeat_data)

                # Process any pending commands from heartbeat response
                commands = result.get("commands", [])
                if commands:
                    logger.info("Received commands from heartbeat", count=len(commands))
                    for cmd in commands:
                        await self.commander.queue_command(cmd)

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Heartbeat failed", error=str(e))

    async def _scan_loop(self) -> None:
        """Periodically scan for new miners."""
        while self._running:
            try:
                if not self.config.scan_subnets:
                    await asyncio.sleep(60)
                    continue

                logger.info("Starting network scan", subnets=self.config.scan_subnets)

                discovered = []
                for subnet in self.config.scan_subnets:
                    miners = await self.scanner.scan_subnet(subnet)
                    discovered.extend(miners)

                if discovered:
                    logger.info("Discovered miners", count=len(discovered))

                    # Update local miner registry
                    for miner in discovered:
                        ip = miner["ip_address"]
                        self._miners[ip] = miner

                    # Report to cloud
                    await self.uploader.report_discovered_miners(discovered)

                await asyncio.sleep(self.config.scan_interval_seconds)

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Scan failed", error=str(e))
                await asyncio.sleep(60)

    async def _polling_loop(self) -> None:
        """Poll all known miners for metrics."""
        while self._running:
            try:
                if not self._miners:
                    await asyncio.sleep(10)
                    continue

                logger.info("Starting polling cycle", miner_count=len(self._miners))

                # Poll all miners concurrently with limit
                semaphore = asyncio.Semaphore(self.config.max_concurrent_miners)
                metrics_batch = []

                async def poll_with_limit(ip: str, info: dict):
                    async with semaphore:
                        try:
                            metrics = await self.poller.poll_miner(ip, info)
                            if metrics:
                                metrics_batch.append(metrics)
                        except Exception as e:
                            logger.warning("Failed to poll miner", ip=ip, error=str(e))

                tasks = [
                    poll_with_limit(ip, info)
                    for ip, info in self._miners.items()
                ]
                await asyncio.gather(*tasks)

                # Upload metrics batch
                if metrics_batch:
                    await self.uploader.upload_metrics(metrics_batch)
                    logger.info("Uploaded metrics", count=len(metrics_batch))

                await asyncio.sleep(self.config.poll_interval_seconds)

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Polling cycle failed", error=str(e))
                await asyncio.sleep(30)

    async def _command_loop(self) -> None:
        """Process pending commands."""
        while self._running:
            try:
                # Get and execute pending commands
                results = await self.commander.process_pending()

                # Report results to cloud
                for result in results:
                    await self.uploader.report_command_result(result)

                await asyncio.sleep(1)

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Command processing failed", error=str(e))
                await asyncio.sleep(5)
