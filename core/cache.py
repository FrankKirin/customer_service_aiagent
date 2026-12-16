"""Redis 异步客户端的创建与释放。

连接池的生命周期由 FastAPI lifespan 持有（见 main.py）；
不在模块级缓存客户端：客户端会绑定事件循环，多 worker 之间也无法共享。
"""

from redis.asyncio import Redis
from redis.exceptions import RedisError

from core.exceptions import SessionStoreError
from core.logger import logger


async def create_redis_client(url: str, password: str | None = None, ca_cert: str|None=None) -> Redis:
    """创建 Redis 客户端并做连通性校验。

    失败时抛出可操作的 SessionStoreError（含配置提示），让问题在启动阶段暴露。
    """
    ssl_kwargs = {"ssl_ca_certs": ca_cert} if ca_cert else {}
    try:
        client = Redis.from_url(
            url,
            password=password,
            decode_responses=True,  # 会话元数据/流水以 JSON 文本存取
            health_check_interval=30,
            **ssl_kwargs,
        )
    except (RedisError, ValueError, OSError) as e:
        raise SessionStoreError(
            f"Redis 客户端创建失败（{url}），请检查 REDIS_URL 配置"
        ) from e

    try:
        await client.ping()
    except (RedisError, OSError) as e:
        await close_redis_client(client)
        raise SessionStoreError(
            f"Redis 连接失败（{url}），请确认 Redis 已启动且 REDIS_URL/REDIS_PASSWORD 正确"
        ) from e

    logger.info("Redis 客户端已连接", redis_url=url)
    return client


async def close_redis_client(client: Redis) -> None:
    """释放连接池；关闭失败只告警，不阻断进程退出。"""

    try:
        await client.aclose()
    except (RedisError, OSError) as e:
        logger.warning("Redis 客户端关闭失败", error=str(e))
    except Exception as e:  # 兜底：关闭阶段的未知错误不应影响退出流程
        logger.exception("Redis 客户端关闭出现未预期错误", error=str(e))

