"""会话级 LangGraph 配置。

checkpoint 的生命周期：
- 生产：FastAPI lifespan 调用 `init_checkpointer()`，使用 `AsyncRedisSaver` 持久化，
  跨进程/重启后仍能续聊（要求 Redis 8+ 或 Redis Stack，含 RedisJSON + RediSearch）；
- 单测/脚本：未装配时 `get_checkpointer()` 回退 `InMemorySaver`，并打告警日志。

`get_checkpointer` 的名字与调用位置保持不变，因此
`tests/unit/test_main_graph.py`（monkeypatch `main_graph.get_checkpointer`）不受影响。
"""

from typing import Any, Dict

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from redis.exceptions import RedisError

from core.exceptions import SessionStoreError
from core.logger import logger
from settings import Settings

_checkpointer: BaseCheckpointSaver | None = None


async def init_checkpointer(settings: Settings) -> BaseCheckpointSaver:
    """创建 Redis checkpoint saver 并建立索引；失败时给出可操作的报错。

    选择「启动即失败」而不是静默回退内存：否则「重启续聊」这个承诺会变成谎言。
    """

    global _checkpointer
    if _checkpointer is not None:
        return _checkpointer
    # 三重防御之1：依赖检查
    try:
        from langgraph.checkpoint.redis.aio import AsyncRedisSaver
    except ImportError as e:
        raise SessionStoreError(
            "缺少依赖 langgraph-checkpoint-redis，无法启用 Redis 会话持久化"
        ) from e

    # 库的 default_ttl 单位是分钟，这里统一由秒级配置换算，最少 1 分钟
    ttl_minutes = max(1, settings.SESSION_TTL_SECONDS // 60)
    # 初始化异步Saver
    try:
        saver = AsyncRedisSaver(
            redis_url=settings.REDIS_URL,
            connection_args=(
                {
                    key:value for value, key in (
                        (settings.REDIS_PASSWORD, "password"),
                        (settings.REDIS_CA_CERT, "ssl_ca_certs"),
                    )
                    if value
                }
            ),
            ttl={"default_ttl": ttl_minutes, "refresh_on_read": True},
        )
        await saver.asetup()
    except (RedisError, ValueError, OSError) as e:
        raise SessionStoreError(
            "Redis checkpoint 初始化失败：请确认 Redis 版本为 8+ 或 Redis Stack"
            "（需要 RedisJSON 与 RediSearch 模块）"
        ) from e
    except Exception as e:  # 兜底：库内部错误（redisvl/索引创建等）也转成可操作报错
        logger.exception("Redis checkpoint 初始化出现未预期错误")
        raise SessionStoreError("Redis checkpoint 初始化失败，请查看日志中的异常堆栈") from e

    _checkpointer = saver
    logger.info("Redis checkpoint 已启用", ttl_minutes=ttl_minutes)
    return saver


def get_checkpointer() -> BaseCheckpointSaver:
    """编译图时复用的 checkpoint saver。"""

    if _checkpointer is None:
        logger.warning("checkpointer 未初始化，使用 InMemorySaver（仅测试或本地直连场景）")
        return InMemorySaver()
    return _checkpointer


async def close_checkpointer() -> None:
    """释放 checkpoint saver 持有的 Redis 客户端（lifespan 退出时调用）。"""

    global _checkpointer
    saver = _checkpointer
    _checkpointer = None
    if saver is None:
        return

    # AsyncRedisSaver 用 redis_url 自建客户端，这里只关闭它自己的连接池
    client = getattr(saver, "_redis", None)
    if client is None:
        return
    try:
        await client.aclose()
    except (RedisError, OSError) as e:
        logger.warning("checkpoint Redis 客户端关闭失败", error=str(e))
    except Exception as e:  # 兜底：关闭失败不应阻断进程退出
        logger.exception("checkpoint Redis 客户端关闭出现未预期错误", error=str(e))


def build_thread_config(session_id: str) -> Dict[str, Any]:
    """用 session_id 作为 thread_id，实现同一会话的多轮记忆。"""

    return {"configurable": {"thread_id": session_id}}

