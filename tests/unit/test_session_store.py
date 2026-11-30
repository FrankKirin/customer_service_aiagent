"""Redis 会话存储（业务视图）单测：用 fakeredis 验证命令语义与异常转换。

边界说明：fakeredis 不支持 RedisJSON/RediSearch，所以「图 checkpoint 持久化」只能在
tests/integration 里用真 Redis 验证；这里只覆盖纯键命令（meta / 流水 / TTL / 删除）。
"""

import asyncio

import fakeredis.aioredis
import pytest
from redis.exceptions import RedisError

from core.exceptions import SessionNotFoundError, SessionStoreError
from memory.session_store import (
    MESSAGES_KEY,
    META_KEY,
    AsyncSessionStore,
)


def _make_store(ttl_seconds: int = 600, max_messages: int = 50):
    """构造基于 fakeredis 的存储实例。"""

    redis = fakeredis.aioredis.FakeRedis(decode_responses=True)
    return AsyncSessionStore(redis, ttl_seconds=ttl_seconds, max_messages=max_messages), redis


def test_ensure_session_is_idempotent_and_sets_ttl():
    async def scenario():
        store, redis = _make_store(ttl_seconds=120)
        first = await store.ensure_session("s1", "u1")
        second = await store.ensure_session("s1", "u2")
        ttl = await redis.ttl(META_KEY.format(session_id="s1"))
        await redis.aclose()
        return first, second, ttl

    first, second, ttl = asyncio.run(scenario())

    # created_at 不被后来的请求覆盖；user_id 以首次创建者为准
    assert first.created_at == second.created_at
    assert second.user_id == "u1"
    assert second.status == "active"
    assert 0 < ttl <= 120


def test_append_turn_writes_user_and_assistant_messages():
    async def scenario():
        store, redis = _make_store()
        await store.ensure_session("s1")
        state = await store.append_turn("s1", "你好", "请描述具体故障", "general")
        messages = await store.get_messages("s1")
        await redis.aclose()
        return state, messages

    state, messages = asyncio.run(scenario())

    assert state.turn_count == 1
    assert state.last_query_type == "general"
    assert [m.role for m in messages] == ["user", "assistant"]
    assert messages[0].content == "你好"
    # query_type 只记在 assistant 消息上，代表本轮路由结果
    assert messages[0].query_type is None
    assert messages[1].query_type == "general"


def test_append_turn_creates_session_when_missing():
    """旧 /chat 只给 session_id 的路径依赖这个行为。"""

    async def scenario():
        store, redis = _make_store()
        state = await store.append_turn("s-legacy", "你好", "您好", "general")
        await redis.aclose()
        return state

    state = asyncio.run(scenario())
    assert state.session_id == "s-legacy"
    assert state.turn_count == 1


def test_history_is_trimmed_to_max_messages():
    async def scenario():
        store, redis = _make_store(max_messages=4)
        for index in range(3):
            await store.append_turn("s1", f"问题{index}", f"回答{index}", "policy")
        messages = await store.get_messages("s1")
        length = await redis.llen(MESSAGES_KEY.format(session_id="s1"))
        await redis.aclose()
        return messages, length

    messages, length = asyncio.run(scenario())

    # 3 轮共 6 条，LTRIM 后只保留最近 4 条（第 2、3 轮）
    assert length == 4
    assert [m.content for m in messages] == ["问题1", "回答1", "问题2", "回答2"]


def test_pending_clarification_roundtrip_and_close_resets_it():
    async def scenario():
        store, redis = _make_store()
        await store.ensure_session("s1")
        await store.set_pending_clarification("s1", "请问机器型号是？")
        with_pending = await store.get_session("s1")

        closed = await store.close_session("s1")
        await redis.aclose()
        return with_pending, closed

    with_pending, closed = asyncio.run(scenario())

    assert with_pending.pending_clarification == "请问机器型号是？"
    assert closed.status == "closed"
    assert closed.pending_clarification is None


def test_close_unknown_session_raises_not_found():
    store, _ = _make_store()

    with pytest.raises(SessionNotFoundError):
        asyncio.run(store.close_session("missing"))


def test_delete_session_removes_meta_and_messages():
    async def scenario():
        store, redis = _make_store()
        await store.ensure_session("s1")
        await store.append_turn("s1", "你好", "您好", "general")
        await store.delete_session("s1")
        state = await store.get_session("s1")
        messages = await store.get_messages("s1")
        exists = await redis.exists(
            META_KEY.format(session_id="s1"),
            MESSAGES_KEY.format(session_id="s1"),
        )
        await redis.aclose()
        return state, messages, exists

    state, messages, exists = asyncio.run(scenario())

    assert state is None
    assert messages == []
    assert exists == 0


def test_corrupted_meta_is_treated_as_missing():
    async def scenario():
        store, redis = _make_store()
        await redis.set(META_KEY.format(session_id="s1"), "not-json")
        state = await store.get_session("s1")
        rebuilt = await store.ensure_session("s1")
        await redis.aclose()
        return state, rebuilt

    state, rebuilt = asyncio.run(scenario())

    assert state is None
    assert rebuilt.session_id == "s1"
    assert rebuilt.turn_count == 0


class _BrokenRedis:
    """模拟 Redis 访问失败，验证异常被精确转换成领域异常。"""

    async def get(self, *_args, **_kwargs):
        raise RedisError("connection lost")


def test_redis_error_is_translated_to_store_error():
    store = AsyncSessionStore(_BrokenRedis())

    with pytest.raises(SessionStoreError):
        asyncio.run(store.get_session("s1"))
