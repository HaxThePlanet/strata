"""HTTP client for communicating with the miner simulator API."""

import httpx
import structlog
from typing import Any

from app.config import settings

logger = structlog.get_logger()


class SimulatorClient:
    """HTTP client for the miner simulator."""

    def __init__(self, base_url: str | None = None):
        self.base_url = base_url or settings.simulator_api_url
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create the HTTP client."""
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=10.0,
            )
        return self._client

    async def close(self):
        """Close the HTTP client."""
        if self._client:
            await self._client.aclose()
            self._client = None

    async def health_check(self) -> bool:
        """Check if the simulator is available."""
        try:
            client = await self._get_client()
            response = await client.get("/health")
            return response.status_code == 200
        except Exception as e:
            logger.warning("Simulator health check failed", error=str(e))
            return False

    async def create_miner(self, config: dict[str, Any]) -> dict[str, Any]:
        """Create a new simulated miner.

        Args:
            config: Miner configuration including:
                - id: Unique miner ID
                - miner_type: Type of miner (e.g., "antminer_s19")
                - ip_address: IP address for the miner
                - hostname: Optional hostname
                - pools: Optional list of pool configurations

        Returns:
            The created miner configuration from the simulator.

        Raises:
            httpx.HTTPStatusError: If the request fails
        """
        client = await self._get_client()
        response = await client.post("/api/miners", json=config)
        response.raise_for_status()

        logger.info(
            "Created simulated miner",
            miner_id=config.get("id"),
            miner_type=config.get("miner_type"),
        )

        return response.json()

    async def delete_miner(self, miner_id: str) -> bool:
        """Delete a simulated miner.

        Args:
            miner_id: The ID of the miner to delete.

        Returns:
            True if deleted successfully.

        Raises:
            httpx.HTTPStatusError: If the request fails
        """
        client = await self._get_client()
        response = await client.delete(f"/api/miners/{miner_id}")
        response.raise_for_status()

        logger.info("Deleted simulated miner", miner_id=miner_id)

        return True

    async def get_miner(self, miner_id: str) -> dict[str, Any] | None:
        """Get a simulated miner's status.

        Args:
            miner_id: The ID of the miner.

        Returns:
            The miner status or None if not found.
        """
        try:
            client = await self._get_client()
            response = await client.get(f"/api/miners/{miner_id}")
            if response.status_code == 404:
                return None
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError:
            return None

    async def list_miners(self) -> list[dict[str, Any]]:
        """List all simulated miners.

        Returns:
            List of miner configurations.
        """
        client = await self._get_client()
        response = await client.get("/api/miners")
        response.raise_for_status()
        return response.json()


# Global client instance
simulator_client = SimulatorClient()
