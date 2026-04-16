"""
Redis Client — connection management for the session store.
Gracefully degrades to None if Redis is unavailable.
"""

import logging

import redis

from backend.config import settings

logger = logging.getLogger("aegisql.memory.redis")

_pool: redis.ConnectionPool | None = None


def get_redis_client() -> redis.Redis | None:
    """Return a Redis client, or None if connection fails.

    Uses a shared connection pool for efficiency. If Redis is
    unavailable, the system falls back to stateless mode.
    """
    global _pool

    if not settings.redis_host:
        logger.debug("Redis host not configured — memory disabled")
        return None

    try:
        if _pool is None:
            _pool = redis.ConnectionPool(
                host=settings.redis_host,
                port=settings.redis_port,
                db=settings.redis_db,
                decode_responses=True,
                socket_connect_timeout=2,
                socket_timeout=2,
                retry_on_timeout=True,
            )

        client = redis.Redis(connection_pool=_pool)
        client.ping()
        return client

    except redis.ConnectionError as e:
        logger.warning("Redis connection failed (falling back to stateless): %s", e)
        return None
    except Exception as e:
        logger.warning("Redis unexpected error (falling back to stateless): %s", e)
        return None
