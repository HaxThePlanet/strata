"""WebSocket endpoints for real-time updates."""

import asyncio
import json
from typing import Any

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from sqlalchemy import select
import structlog

from app.core.database import async_session_factory
from app.core.security import decode_token
from app.core.redis import pubsub_client
from app.models.user import User

logger = structlog.get_logger()

router = APIRouter()


class ConnectionManager:
    """Manage WebSocket connections."""

    def __init__(self):
        self.active_connections: dict[str, list[WebSocket]] = {}  # org_id -> connections

    async def connect(self, websocket: WebSocket, org_id: str) -> None:
        """Accept and track new connection."""
        await websocket.accept()
        if org_id not in self.active_connections:
            self.active_connections[org_id] = []
        self.active_connections[org_id].append(websocket)
        logger.info("WebSocket connected", org_id=org_id)

    def disconnect(self, websocket: WebSocket, org_id: str) -> None:
        """Remove disconnected connection."""
        if org_id in self.active_connections:
            if websocket in self.active_connections[org_id]:
                self.active_connections[org_id].remove(websocket)
            if not self.active_connections[org_id]:
                del self.active_connections[org_id]
        logger.info("WebSocket disconnected", org_id=org_id)

    async def broadcast_to_org(self, org_id: str, message: dict[str, Any]) -> None:
        """Send message to all connections for an organization."""
        if org_id in self.active_connections:
            dead_connections = []
            for connection in self.active_connections[org_id]:
                try:
                    await connection.send_json(message)
                except Exception:
                    dead_connections.append(connection)

            # Clean up dead connections
            for conn in dead_connections:
                self.active_connections[org_id].remove(conn)


manager = ConnectionManager()


async def authenticate_websocket(token: str) -> tuple[str, str] | None:
    """Authenticate WebSocket connection via JWT token."""
    payload = decode_token(token)
    if not payload or payload.type != "access":
        return None

    async with async_session_factory() as db:
        result = await db.execute(select(User).where(User.id == payload.sub))
        user = result.scalar_one_or_none()

        if not user or not user.is_active:
            return None

        return user.id, user.org_id


@router.websocket("/updates")
async def websocket_updates(
    websocket: WebSocket,
    token: str = Query(...),
) -> None:
    """WebSocket endpoint for real-time updates."""
    # Authenticate
    auth_result = await authenticate_websocket(token)
    if not auth_result:
        await websocket.close(code=4001, reason="Unauthorized")
        return

    user_id, org_id = auth_result

    await manager.connect(websocket, org_id)

    try:
        # Subscribe to org-specific Redis channel
        async def redis_listener():
            async for message in pubsub_client.subscribe([f"org:{org_id}"]):
                await websocket.send_json(message["data"])

        # Start Redis listener in background
        listener_task = asyncio.create_task(redis_listener())

        # Handle incoming messages from client
        while True:
            try:
                data = await websocket.receive_json()

                # Handle ping/pong for keepalive
                if data.get("type") == "ping":
                    await websocket.send_json({"type": "pong"})

                # Handle subscription requests
                elif data.get("type") == "subscribe":
                    channel = data.get("channel")
                    if channel:
                        # Client can subscribe to specific channels like:
                        # - miner:{miner_id}
                        # - site:{site_id}
                        # - alerts
                        # - commands
                        pass  # TODO: Implement per-client channel subscriptions

            except WebSocketDisconnect:
                break
            except Exception as e:
                logger.error("WebSocket error", error=str(e))
                break

        listener_task.cancel()

    finally:
        manager.disconnect(websocket, org_id)


@router.websocket("/agent")
async def websocket_agent(
    websocket: WebSocket,
    api_key: str = Query(...),
) -> None:
    """WebSocket endpoint for agent real-time communication."""
    from app.models.agent import Agent

    # Authenticate agent
    async with async_session_factory() as db:
        result = await db.execute(select(Agent).where(Agent.api_key == api_key))
        agent = result.scalar_one_or_none()

        if not agent or not agent.is_active:
            await websocket.close(code=4001, reason="Unauthorized")
            return

        agent_id = agent.id
        org_id = agent.org_id

    await websocket.accept()
    logger.info("Agent WebSocket connected", agent_id=agent_id)

    try:
        # Subscribe to agent-specific command channel
        async def command_listener():
            async for message in pubsub_client.subscribe([f"agent:{agent_id}:commands"]):
                await websocket.send_json({
                    "type": "command",
                    "data": message["data"],
                })

        listener_task = asyncio.create_task(command_listener())

        while True:
            try:
                data = await websocket.receive_json()

                if data.get("type") == "ping":
                    await websocket.send_json({"type": "pong"})

                elif data.get("type") == "metrics":
                    # Agent pushing real-time metrics
                    await pubsub_client.publish(f"org:{org_id}", {
                        "type": "metrics",
                        "agent_id": agent_id,
                        "data": data.get("data"),
                    })

                elif data.get("type") == "alert":
                    # Agent reporting alert
                    await pubsub_client.publish(f"org:{org_id}", {
                        "type": "alert",
                        "agent_id": agent_id,
                        "data": data.get("data"),
                    })

                elif data.get("type") == "command_result":
                    # Agent reporting command result
                    await pubsub_client.publish(f"org:{org_id}", {
                        "type": "command_result",
                        "agent_id": agent_id,
                        "data": data.get("data"),
                    })

            except WebSocketDisconnect:
                break
            except Exception as e:
                logger.error("Agent WebSocket error", error=str(e), agent_id=agent_id)
                break

        listener_task.cancel()

    finally:
        logger.info("Agent WebSocket disconnected", agent_id=agent_id)
