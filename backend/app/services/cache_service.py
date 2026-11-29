import hashlib
import json
import logging
import time
from collections import OrderedDict
from typing import Optional, Tuple
from redis.exceptions import RedisError

from app.core.rate_limit import get_valkey_client
from app.core.telemetry import CACHE_HITS_TOTAL, CACHE_MISSES_TOTAL

logger = logging.getLogger(__name__)


def compute_image_hash(image_bytes: bytes) -> str:
    """Computes a SHA-256 cryptographic digest of raw image bytes."""
    return hashlib.sha256(image_bytes).hexdigest()


class InMemoryLRUCache:
    """
    In-memory LRU cache fallback with TTL expiration and maxsize memory cap.
    Used when Valkey is offline or unconfigured.
    """

    def __init__(self, maxsize: int = 1000):
        self.maxsize = maxsize
        self._cache: OrderedDict[str, Tuple[list[dict], float]] = OrderedDict()

    def get(self, key: str) -> Optional[list[dict]]:
        if key not in self._cache:
            return None
        value, expire_at = self._cache[key]
        if time.time() > expire_at:
            del self._cache[key]
            return None
        # Move key to end to mark as recently used
        self._cache.move_to_end(key)
        return value

    def set(self, key: str, value: list[dict], ttl_seconds: int = 86400) -> None:
        if key in self._cache:
            del self._cache[key]
        elif len(self._cache) >= self.maxsize:
            # Evict least recently used item (oldest accessed item)
            self._cache.popitem(last=False)
        self._cache[key] = (value, time.time() + ttl_seconds)

    def clear(self) -> None:
        self._cache.clear()


class InferenceCacheService:
    """
    Dual-layer inference caching service:
      1. Primary: Distributed Valkey / Redis cluster (with 24h TTL).
      2. Fallback: Local In-Memory LRU cache (OrderedDict with 1,000 max size).
      3. Fail-Open: Logs cache errors and allows requests to proceed to the model.
    """

    def __init__(self):
        self._in_memory = InMemoryLRUCache(maxsize=1000)

    async def get(
        self, image_hash: str, model_version: str
    ) -> Optional[Tuple[list[dict], str]]:
        """
        Attempts to retrieve cached predictions.
        Returns: (top_5, cache_layer) if found, else None.
        """
        key = f"cache:predict:{model_version}:{image_hash}"

        # 1. Try Primary (Valkey)
        try:
            client = get_valkey_client()
            cached_json = await client.get(key)
            if cached_json:
                data = json.loads(cached_json)
                CACHE_HITS_TOTAL.labels(cache_layer="valkey").inc()
                return data, "valkey"
        except (RedisError, ConnectionError, OSError):
            pass

        # 2. Try Fallback (In-Memory LRU)
        local_val = self._in_memory.get(key)
        if local_val is not None:
            CACHE_HITS_TOTAL.labels(cache_layer="in_memory").inc()
            return local_val, "in_memory"

        # Cache Miss
        CACHE_MISSES_TOTAL.inc()
        return None

    async def set(
        self,
        image_hash: str,
        model_version: str,
        top_5: list[dict],
        ttl_seconds: int = 86400,
    ) -> None:
        """
        Stores prediction output in both Valkey and local LRU cache.
        """
        key = f"cache:predict:{model_version}:{image_hash}"

        # 1. Store in In-Memory LRU
        self._in_memory.set(key, top_5, ttl_seconds=ttl_seconds)

        # 2. Store in Primary Valkey
        try:
            client = get_valkey_client()
            await client.setex(key, ttl_seconds, json.dumps(top_5))
        except (RedisError, ConnectionError, OSError) as exc:
            logger.debug("Failed to write to Valkey cache (%s). Stored in local LRU.", exc)


# Global singleton
cache_service = InferenceCacheService()