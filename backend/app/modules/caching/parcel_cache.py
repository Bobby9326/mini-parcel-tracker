"""Redis cache-aside for single-parcel reads (GET /parcels/{id}).

- key:  parcel:{id}      value: JSON      ttl: settings.cache_ttl_seconds
- Reads populate the cache on a miss; a successful status change deletes the key.
- Fail-safe: any Redis error is logged and treated as a cache miss, so the API keeps working from the DB.
"""
import json
import logging
from typing import Any

import redis

logger = logging.getLogger(__name__)


def parcel_key(parcel_id: int) -> str:
    return f"parcel:{parcel_id}"


class ParcelCache:
    def __init__(self, client: redis.Redis, ttl_seconds: int = 60):
        self._client = client
        self._ttl = ttl_seconds

    def get(self, parcel_id: int) -> dict[str, Any] | None:
        try:
            raw = self._client.get(parcel_key(parcel_id))
            return json.loads(raw) if raw else None
        except (redis.RedisError, ValueError) as exc:
            logger.warning("Cache get failed for parcel %s: %s", parcel_id, exc)
            return None

    def set(self, parcel_id: int, data: dict[str, Any]) -> None:
        try:
            self._client.set(parcel_key(parcel_id), json.dumps(data), ex=self._ttl)
        except redis.RedisError as exc:
            logger.warning("Cache set failed for parcel %s: %s", parcel_id, exc)

    def invalidate(self, parcel_id: int) -> None:
        try:
            self._client.delete(parcel_key(parcel_id))
        except redis.RedisError as exc:
            logger.warning("Cache invalidate failed for parcel %s: %s", parcel_id, exc)
