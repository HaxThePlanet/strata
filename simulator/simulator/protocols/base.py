"""Base protocol handler for miner simulation."""

import asyncio
import json
from abc import ABC, abstractmethod
from typing import Any, Callable, Optional
import structlog

from ..config import MinerConfig, MinerSpecs, MINER_SPECS
from ..power.controller import PowerController
from ..metrics.generator import MetricsGenerator, MinerMetrics

logger = structlog.get_logger()


class ProtocolHandler(ABC):
    """
    Abstract base class for miner protocol handlers.

    Subclasses implement specific protocols (CGMiner, BTMiner, Avalon).
    """

    def __init__(
        self,
        config: MinerConfig,
        power_controller: PowerController,
        metrics_generator: MetricsGenerator,
    ):
        self.config = config
        self.power = power_controller
        self.metrics = metrics_generator
        self.specs: MinerSpecs = MINER_SPECS[config.miner_type]

        self._server: Optional[asyncio.Server] = None
        self._running = False
        self._current_metrics: Optional[MinerMetrics] = None

    @property
    @abstractmethod
    def protocol_name(self) -> str:
        """Return the protocol name (e.g., 'cgminer', 'btminer')."""
        pass

    @abstractmethod
    async def handle_command(self, command: str, params: Optional[str] = None) -> dict:
        """
        Handle a protocol command and return the response.

        Args:
            command: The command name (e.g., 'summary', 'pools')
            params: Optional command parameters

        Returns:
            Response dictionary to send back to client
        """
        pass

    @abstractmethod
    def format_response(self, response: dict) -> bytes:
        """
        Format response dictionary as bytes for sending.

        Args:
            response: Response dictionary

        Returns:
            Formatted response bytes
        """
        pass

    @abstractmethod
    def parse_request(self, data: bytes) -> tuple[str, Optional[str]]:
        """
        Parse incoming request data.

        Args:
            data: Raw request bytes

        Returns:
            Tuple of (command, parameters)
        """
        pass

    def update_metrics(self, metrics: MinerMetrics):
        """Update the current metrics snapshot."""
        self._current_metrics = metrics

    async def start(self):
        """Start the protocol server."""
        self._running = True
        self._server = await asyncio.start_server(
            self._handle_client,
            self.config.ip_address if self.config.ip_address != "0.0.0.0" else "",
            self.config.port,
        )
        addr = self._server.sockets[0].getsockname()
        logger.info(
            "Protocol server started",
            protocol=self.protocol_name,
            address=addr[0],
            port=addr[1],
            miner_type=self.config.miner_type.value,
        )

    async def stop(self):
        """Stop the protocol server."""
        self._running = False
        if self._server:
            self._server.close()
            await self._server.wait_closed()
            logger.info("Protocol server stopped", protocol=self.protocol_name)

    async def _handle_client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        """Handle a client connection."""
        addr = writer.get_extra_info('peername')
        logger.debug("Client connected", address=addr, protocol=self.protocol_name)

        try:
            while self._running:
                # Read data with timeout
                try:
                    data = await asyncio.wait_for(reader.read(4096), timeout=30.0)
                except asyncio.TimeoutError:
                    break

                if not data:
                    break

                # Parse and handle command
                try:
                    command, params = self.parse_request(data)
                    logger.debug(
                        "Received command",
                        command=command,
                        params=params,
                        address=addr,
                    )

                    response = await self.handle_command(command, params)
                    response_bytes = self.format_response(response)

                    writer.write(response_bytes)
                    await writer.drain()

                except Exception as e:
                    logger.error("Command handling error", error=str(e), address=addr)
                    error_response = self._create_error_response(str(e))
                    writer.write(self.format_response(error_response))
                    await writer.drain()

        except ConnectionResetError:
            logger.debug("Client disconnected", address=addr)
        except Exception as e:
            logger.error("Client handler error", error=str(e), address=addr)
        finally:
            writer.close()
            try:
                await writer.wait_closed()
            except Exception:
                pass

    def _create_error_response(self, message: str) -> dict:
        """Create a standard error response."""
        return {
            "STATUS": [{
                "STATUS": "E",
                "When": int(asyncio.get_event_loop().time()),
                "Code": -1,
                "Msg": message,
                "Description": self.protocol_name,
            }],
            "id": 1,
        }

    def _create_success_status(self, msg: str, code: int = 0) -> dict:
        """Create a success status block."""
        return {
            "STATUS": "S",
            "When": int(asyncio.get_event_loop().time()),
            "Code": code,
            "Msg": msg,
            "Description": self.protocol_name,
        }
