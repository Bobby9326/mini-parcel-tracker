"""Redis connection and FastAPI dependency."""
from functools import lru_cache

import redis

from app.core.config import get_settings


@lru_cache
def _client() -> redis.Redis:
    # Short timeouts: if Redis is down we want to fall back to the DB quickly, not hang the request.
    return redis.Redis.from_url(
        get_settings().redis_url,
        decode_responses=True,
        socket_connect_timeout=1,
        socket_timeout=1,
    )


def get_redis() -> redis.Redis:
    return _client()
