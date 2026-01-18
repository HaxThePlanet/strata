"""Redis client for caching, pub/sub, and command queues."""

from typing import Any

import redis.asyncio as redis

from app.config import get_settings

settings = get_settings()


class RedisClient:
    """Async Redis client wrapper."""

    def __init__(self):
        self._client: redis.Redis | None = None
        self._pubsub: redis.client.PubSub | None = None

    async def connect(self) -> None:
        """Connect to Redis."""
        self._client = redis.from_url(
            settings.redis_url,
            encoding="utf-8",
            decode_responses=True,
        )
        await self._client.ping()

    async def disconnect(self) -> None:
        """Disconnect from Redis."""
        if self._pubsub:
            await self._pubsub.close()
        if self._client:
            await self._client.close()

    @property
    def client(self) -> redis.Redis:
        """Get the Redis client."""
        if not self._client:
            raise RuntimeError("Redis client not connected")
        return self._client

    # Cache operations
    async def get(self, key: str) -> str | None:
        """Get a value from cache."""
        return await self.client.get(key)

    async def set(
        self, key: str, value: str, expire: int | None = None
    ) -> None:
        """Set a value in cache with optional expiration (seconds)."""
        if expire:
            await self.client.setex(key, expire, value)
        else:
            await self.client.set(key, value)

    async def delete(self, key: str) -> None:
        """Delete a key from cache."""
        await self.client.delete(key)

    # Pub/Sub operations
    async def publish(self, channel: str, message: str) -> int:
        """Publish a message to a channel."""
        return await self.client.publish(channel, message)

    async def subscribe(self, *channels: str) -> redis.client.PubSub:
        """Subscribe to channels and return pubsub instance."""
        self._pubsub = self.client.pubsub()
        await self._pubsub.subscribe(*channels)
        return self._pubsub

    # Queue operations (for agent commands)
    async def enqueue_command(self, agent_id: str, command: dict[str, Any]) -> None:
        """Add a command to an agent's command queue."""
        import json
        queue_key = f"agent:{agent_id}:commands"
        await self.client.rpush(queue_key, json.dumps(command))

    async def dequeue_command(self, agent_id: str) -> dict[str, Any] | None:
        """Get the next command from an agent's queue."""
        import json
        queue_key = f"agent:{agent_id}:commands"
        result = await self.client.lpop(queue_key)
        if result:
            return json.loads(result)
        return None

    async def get_pending_commands(self, agent_id: str) -> list[dict[str, Any]]:
        """Get all pending commands for an agent without removing them."""
        import json
        queue_key = f"agent:{agent_id}:commands"
        results = await self.client.lrange(queue_key, 0, -1)
        return [json.loads(r) for r in results]

    # Rate limiting
    async def check_rate_limit(
        self, key: str, limit: int, window: int
    ) -> tuple[bool, int]:
        """Check if rate limit is exceeded. Returns (allowed, remaining)."""
        current = await self.client.incr(key)
        if current == 1:
            await self.client.expire(key, window)
        remaining = max(0, limit - current)
        return current <= limit, remaining


# Global Redis client instance
redis_client = RedisClient()


async def get_redis() -> RedisClient:
    """Dependency to get Redis client."""
    return redis_client
