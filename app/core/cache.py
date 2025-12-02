import json
from typing import Any

import redis.asyncio as redis
from pydantic import BaseModel

from app.core.config import settings


class RedisCache:
    def __init__(self) -> None:
        self._redis: redis.Redis | None = None

    async def connect(self) -> None:
        if self._redis is None:
            self._redis = await redis.from_url(
                settings.REDIS_URL,
                encoding="utf-8",
                decode_responses=True,
            )

    async def disconnect(self) -> None:
        if self._redis is not None:
            await self._redis.close()
            self._redis = None

    async def get(self, key: str) -> Any | None:
        if self._redis is None:
            await self.connect()

        value = await self._redis.get(key)
        if value is None:
            return None

        try:
            return json.loads(value)
        except (json.JSONDecodeError, TypeError):
            return value

    async def set(self, key: str, value: Any, ttl: int) -> None:
        if self._redis is None:
            await self.connect()

        if isinstance(value, BaseModel):
            serialized_value = value.model_dump_json()
        elif isinstance(value, (dict, list)):
            serialized_value = json.dumps(value)
        else:
            serialized_value = str(value)

        await self._redis.set(key, serialized_value, ex=ttl)

    async def delete(self, key: str) -> None:
        if self._redis is None:
            await self.connect()

        await self._redis.delete(key)

    async def clear(self) -> None:
        if self._redis is None:
            await self.connect()

        await self._redis.flushdb()

    async def exists(self, key: str) -> bool:
        if self._redis is None:
            await self.connect()

        return bool(await self._redis.exists(key))


cache = RedisCache()
