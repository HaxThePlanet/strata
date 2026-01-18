"""Network scanner for miner discovery."""

import asyncio
from dataclasses import dataclass
from ipaddress import IPv4Network, IPv4Address
from typing import AsyncIterator

import structlog

from agent.protocols.base import MinerInfo
from agent.protocols.pyasic_adapter import PyasicAdapter

logger = structlog.get_logger()


@dataclass
class ScanResult:
    """Result of a network scan."""
    total_ips: int
    scanned: int
    found: int
    miners: list[MinerInfo]


class NetworkScanner:
    """Scans network subnets to discover miners."""

    def __init__(
        self,
        subnets: list[str],
        ports: list[int] | None = None,
        timeout: float = 3.0,
        concurrency: int = 100,
    ):
        self.subnets = subnets
        self.ports = ports or [4028]
        self.timeout = timeout
        self.concurrency = concurrency
        self.adapter = PyasicAdapter()

    def _expand_subnets(self) -> list[str]:
        """Expand CIDR subnets to individual IP addresses."""
        ips = []
        for subnet in self.subnets:
            try:
                network = IPv4Network(subnet, strict=False)
                for ip in network.hosts():
                    ips.append(str(ip))
            except ValueError as e:
                logger.error("Invalid subnet", subnet=subnet, error=str(e))
        return ips

    async def _scan_ip(self, ip: str) -> MinerInfo | None:
        """Scan a single IP for miners."""
        for port in self.ports:
            try:
                result = await self.adapter.identify(ip, port=port, timeout=self.timeout)
                if result:
                    logger.debug("Found miner", ip=ip, port=port, model=result.model)
                    return result
            except Exception as e:
                logger.debug("Scan error", ip=ip, port=port, error=str(e))
        return None

    async def scan(self, progress_callback=None) -> ScanResult:
        """
        Scan all configured subnets for miners.
        
        Args:
            progress_callback: Optional async callback(scanned, total, found) for progress updates
        """
        ips = self._expand_subnets()
        total = len(ips)
        
        logger.info("Starting network scan", total_ips=total, subnets=self.subnets)
        
        miners = []
        scanned = 0
        semaphore = asyncio.Semaphore(self.concurrency)

        async def scan_with_semaphore(ip: str) -> MinerInfo | None:
            async with semaphore:
                return await self._scan_ip(ip)

        # Create all tasks
        tasks = [scan_with_semaphore(ip) for ip in ips]
        
        # Process results as they complete
        for coro in asyncio.as_completed(tasks):
            result = await coro
            scanned += 1
            
            if result:
                miners.append(result)
            
            if progress_callback and scanned % 10 == 0:
                await progress_callback(scanned, total, len(miners))

        logger.info(
            "Network scan complete",
            total_ips=total,
            found=len(miners),
        )

        return ScanResult(
            total_ips=total,
            scanned=scanned,
            found=len(miners),
            miners=miners,
        )

    async def scan_single(self, ip: str) -> MinerInfo | None:
        """Scan a single IP address."""
        return await self._scan_ip(ip)

    async def scan_range(self, start_ip: str, end_ip: str) -> list[MinerInfo]:
        """Scan a range of IPs."""
        start = int(IPv4Address(start_ip))
        end = int(IPv4Address(end_ip))
        
        ips = [str(IPv4Address(i)) for i in range(start, end + 1)]
        
        miners = []
        semaphore = asyncio.Semaphore(self.concurrency)

        async def scan_with_semaphore(ip: str) -> MinerInfo | None:
            async with semaphore:
                return await self._scan_ip(ip)

        tasks = [scan_with_semaphore(ip) for ip in ips]
        results = await asyncio.gather(*tasks)
        
        return [r for r in results if r is not None]
