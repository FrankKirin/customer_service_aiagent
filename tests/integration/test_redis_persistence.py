"""集成测试：真 Redis（Redis 8+ / Redis Stack）下的持久化验证。

为什么单独一层：fakeredis 不支持 RedisJSON/RediSearch，图 checkpoint 只能在真环境验证。
没有可用 Redis 时整组 skip，不阻塞无 Redis 的本地/CI 环境。

运行方式（本机需先启动 Redis 8+ 或 Redis Stack）：
    .venv/bin/python -m pytest tests/integration -q
"""

import asyncio
import operator
import uuid
from typing import Annotated, List, TypedDict

import pytest
from langgraph.graph import END, START, StateGraph
from redis.asyncio import Redis
from redis.exceptions import RedisError

from agent.session import build_thread_config, close_checkpointer, init_checkpointer
from core.cache import close_redis_client, create_redis_client
from core.exceptions import SessionStoreError
from memory.session_store import AsyncSessionStore
from settings import get_settings


def _redis_available() -> bool:
    """探测配置里的 Redis 是否可连接（1 秒超时，避免拖慢测试）。"""

    async def probe() -> bool:
        client = Redis.from_url(
            get_settings().REDIS_URL,
            socket_connect_timeout=1,
            decode_responses=True,
        )
        try:
            await client.ping()
            return True
        except (RedisError, OSError):
            return False
        finally:
            try:
                await client.aclose()
            except (RedisError, OSError):
                pass

    return asyncio.run(probe())


requires_redis = pytest.mark.skipif(not _redis_available(), reason="需要可用的 Redis（Redis 8+/Redis Stack）")


class NotesState(TypedDict):
    """测试用最小图状态：只依赖 reducer，不调用任何模型。"""

    notes: Annotated[List[str], operator.add]


def _build_notes_graph(checkpointer):
    """编译一个「打一轮标记」的最小图，用于验证 checkpoint 持久化。"""

    workflow = StateGraph(NotesState)

    async def mark(state: NotesState) -> dict:
        return {"notes": ["processed"]}

    workflow.add_node("mark", mark)
    workflow.add_edge(START, "mark")
    workflow.add_edge("mark", END)
    return workflow.compile(checkpointer=checkpointer)


@requires_redis
def test_session_view_roundtrip_on_real_redis():
    async def scenario():
        settings = get_settings()
        client = await create_redis_client(settings.REDIS_URL, settings.REDIS_PASSWORD)
        store = AsyncSessionStore(client, ttl_seconds=120, max_messages=10)
        session_id = f"it-{uuid.uuid4().hex}"
        try:
            await store.ensure_session(session_id, "u-integration")
            await store.append_turn(session_id, "集成问题", "集成回答", "policy")
            await store.set_pending_clarification(session_id, "请补充型号")
            messages = await store.get_messages(session_id)
            state = await store.get_session(session_id)
            return messages, state
        finally:
            await store.delete_session(session_id)
            await close_redis_client(client)

    messages, state = asyncio.run(scenario())

    assert [item.role for item in messages] == ["user", "assistant"]
    assert messages[1].query_type == "policy"
    assert state.turn_count == 1
    assert state.pending_clarification == "请补充型号"


@requires_redis
def test_checkpoint_survives_saver_rebuild():
    """模拟「进程重启」：换一个 AsyncRedisSaver 实例后仍能读回上一轮状态。"""

    async def scenario():
        settings = get_settings()
        session_id = f"it-{uuid.uuid4().hex}"
        config = build_thread_config(session_id)
        first_saver = None
        active_saver = None

        try:
            try:
                first_saver = await init_checkpointer(settings)
            except SessionStoreError as e:
                pytest.skip(f"Redis 缺少 RedisJSON/RediSearch 模块：{e}")

            first_graph = _build_notes_graph(first_saver)
            await first_graph.ainvoke({"notes": ["第一轮"]}, config)

            # 重建 saver + 重新编译图，等价于「杀掉进程再启动」
            await close_checkpointer()
            active_saver = await init_checkpointer(settings)
            second_graph = _build_notes_graph(active_saver)

            snapshot = await second_graph.aget_state(config)
            return snapshot.values
        finally:
            # 清理测试数据；真实环境里这些键也有 TTL 兜底
            cleaner = active_saver or first_saver
            if cleaner is not None:
                await cleaner.adelete_thread(session_id)
            await close_checkpointer()

    values = asyncio.run(scenario())

    assert values["notes"] == ["第一轮", "processed"]
