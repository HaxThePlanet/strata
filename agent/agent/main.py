"""Main entry point for the mining agent."""

import asyncio
import platform
import signal
import socket
import sys
from datetime import datetime, timezone
from uuid import UUID

import structlog

from agent.config import load_config, AgentConfig
from agent.scanner import NetworkScanner
from agent.poller import MetricsPoller, MinerTarget
from agent.commander import CommandExecutor, MinerCommand
from agent.uploader import CloudUploader, AgentHeartbeat

__version__ = "0.1.0"

logger = structlog.get_logger()


class MiningAgent:
    """Main mining agent daemon."""

    def __init__(self, config: AgentConfig):
        self.config = config
        self.uploader = CloudUploader(config)
        self.scanner = NetworkScanner(
            subnets=config.scan_subnets,
            ports=config.scan_ports,
            timeout=config.scan_timeout,
        )
        self.poller = MetricsPoller(
            targets=[],
            batch_size=config.poll_batch_size,
            timeout=config.poll_timeout,
        )
        self.commander = CommandExecutor(timeout=config.command_timeout)
        
        self._stop_event = asyncio.Event()
        self._miner_registry: dict[str, UUID] = {}  # ip -> miner_id

    def _get_heartbeat(self) -> AgentHeartbeat:
        """Generate heartbeat data."""
        return AgentHeartbeat(
            version=__version__,
            hostname=socket.gethostname(),
            ip_address=self._get_local_ip(),
            os_info=f"{platform.system()} {platform.release()}",
            miner_count=len(self._miner_registry),
        )

    def _get_local_ip(self) -> str:
        """Get local IP address."""
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except Exception:
            return "127.0.0.1"

    async def _register(self) -> None:
        """Register with cloud platform."""
        heartbeat = self._get_heartbeat()
        result = await self.uploader.register(heartbeat)
        
        # Update scanner subnets from cloud config if provided
        if result.get("scan_subnets"):
            self.scanner.subnets = result["scan_subnets"]
        
        logger.info("Agent registered", agent_id=self.uploader.agent_id)

    async def _run_scanner(self) -> None:
        """Run network scanner loop."""
        if not self.config.scan_enabled:
            logger.info("Network scanning disabled")
            return
        
        while not self._stop_event.is_set():
            try:
                logger.info("Starting network scan")
                result = await self.scanner.scan()
                
                if result.miners:
                    # Upload discovered miners
                    upload_result = await self.uploader.upload_discovered_miners(result.miners)
                    logger.info(
                        "Scan complete",
                        found=result.found,
                        created=upload_result.get("created", 0),
                        updated=upload_result.get("updated", 0),
                    )
                    
                    # Update poller targets
                    # Note: In production, we'd get miner IDs from the upload response
                    for miner in result.miners:
                        if miner.ip_address not in self._miner_registry:
                            # Generate temporary ID until we get real one from cloud
                            from uuid import uuid4
                            miner_id = uuid4()
                            self._miner_registry[miner.ip_address] = miner_id
                            self.poller.add_target(MinerTarget(
                                id=miner_id,
                                ip_address=miner.ip_address,
                                api_port=miner.api_port,
                            ))
            
            except Exception as e:
                logger.error("Scanner error", error=str(e))
            
            # Wait for next scan
            await asyncio.sleep(self.config.scan_interval)

    async def _run_poller(self) -> None:
        """Run metrics poller loop."""
        while not self._stop_event.is_set():
            try:
                if self._miner_registry:
                    result = await self.poller.poll_all()
                    
                    if result.metrics:
                        await self.uploader.upload_metrics(result)
                        logger.debug(
                            "Metrics uploaded",
                            total=result.total_miners,
                            successful=result.successful,
                        )
            
            except Exception as e:
                logger.error("Poller error", error=str(e))
            
            await asyncio.sleep(self.config.poll_interval)

    async def _run_heartbeat(self) -> None:
        """Run heartbeat loop."""
        while not self._stop_event.is_set():
            try:
                heartbeat = self._get_heartbeat()
                result = await self.uploader.send_heartbeat(heartbeat)
                
                # Check for pending commands
                if result.get("pending_commands", 0) > 0:
                    await self._process_commands()
            
            except Exception as e:
                logger.error("Heartbeat error", error=str(e))
            
            await asyncio.sleep(self.config.heartbeat_interval)

    async def _run_command_checker(self) -> None:
        """Run command checker loop."""
        while not self._stop_event.is_set():
            try:
                await self._process_commands()
            except Exception as e:
                logger.error("Command checker error", error=str(e))
            
            await asyncio.sleep(self.config.command_check_interval)

    async def _process_commands(self) -> None:
        """Process pending commands from cloud."""
        try:
            commands = await self.uploader.get_pending_commands()
            
            for cmd in commands:
                # Get miner IP from registry
                ip = None
                for miner_ip, miner_id in self._miner_registry.items():
                    if miner_id == cmd.miner_id:
                        ip = miner_ip
                        break
                
                if not ip:
                    logger.warning("Miner not found for command", miner_id=str(cmd.miner_id))
                    continue
                
                cmd.ip_address = ip
                result = await self.commander.execute(cmd)
                await self.uploader.report_command_result(result)
        
        except Exception as e:
            logger.error("Error processing commands", error=str(e))

    async def run(self) -> None:
        """Run the agent."""
        logger.info("Starting Mining Agent", version=__version__)
        
        try:
            # Register with cloud
            await self._register()
            
            # Start background tasks
            tasks = [
                asyncio.create_task(self._run_scanner()),
                asyncio.create_task(self._run_poller()),
                asyncio.create_task(self._run_heartbeat()),
                asyncio.create_task(self._run_command_checker()),
            ]
            
            # Wait for stop signal
            await self._stop_event.wait()
            
            # Cancel tasks
            for task in tasks:
                task.cancel()
            
            await asyncio.gather(*tasks, return_exceptions=True)
        
        finally:
            await self.uploader.close()
            logger.info("Agent stopped")

    def stop(self) -> None:
        """Signal the agent to stop."""
        logger.info("Stop signal received")
        self._stop_event.set()


def setup_logging(config: AgentConfig) -> None:
    """Configure structured logging."""
    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.JSONRenderer() if config.log_file else structlog.dev.ConsoleRenderer(),
        ],
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
    )


def main() -> None:
    """Main entry point."""
    config = load_config()
    setup_logging(config)
    
    agent = MiningAgent(config)
    
    # Handle signals
    def signal_handler(sig, frame):
        agent.stop()
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Run agent
    asyncio.run(agent.run())


if __name__ == "__main__":
    main()
