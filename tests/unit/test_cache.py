"""Redis 客户端工厂单测：连接失败必须转成领域异常，不能静默降级。"""

import asyncio

import fakeredis.aioredis
import pytest
from redis.exceptions import ConnectionError as RedisConnectionError

from core import cache
from core.exceptions import SessionStoreError


def test_create_redis_client_returns_connected_client(monkeypatch):
    fake = fakeredis.aioredis.FakeRedis(decode_responses=True)
    monkeypatch.setattr(cache.Redis, "from_url", classmethod(lambda cls, url, **kwargs: fake))

    client = asyncio.run(cache.create_redis_client("redis://localhost:6379/0"))

    assert client is fake
    asyncio.run(fake.aclose())


def test_create_redis_client_translates_connection_error(monkeypatch):
    class _UnreachableRedis:
        async def ping(self):
            raise RedisConnectionError("connection refused")

        async def aclose(self):
            return None

    monkeypatch.setattr(
        cache.Redis, "from_url", classmethod(lambda cls, url, **kwargs: _UnreachableRedis())
    )

    # 启动阶段暴露问题，并给出可操作的配置提示
    with pytest.raises(SessionStoreError, match="REDIS_URL"):
        asyncio.run(cache.create_redis_client("redis://localhost:6379/0"))


def test_close_redis_client_swallows_errors():
    """关闭失败只告警：进程退出路径不能被清理异常打断。"""

    class _BrokenRedis:
        async def aclose(self):
            raise RedisConnectionError("already gone")

    asyncio.run(cache.close_redis_client(_BrokenRedis()))
