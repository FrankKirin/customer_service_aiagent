"""SessionManager 用例编排单测。

用 fakeredis 当真实存储实现、用 fake query_handler 代替主图：
验证编排（建会话、串行锁、流水、澄清标记、转人工、落库失败不回滚），全程不碰 LLM/网络。
"""

import asyncio

import fakeredis.aioredis
import httpx
import pytest

from agent.state import AgentResponse
from api.session_manager import SessionManager
from api.webhook_manager import WebhookManager
from core.exceptions import SessionClosedError, SessionNotFoundError, SessionStoreError
from memory.session_store import AsyncSessionStore


def _answer(
    text: str = "您好，已收到您的描述",
    query_type: str = "general",
    escalate: bool = False,
    clarification: str | None = None,
) -> AgentResponse:
    return AgentResponse(
        response=text,
        query_type=query_type,
        source_citations=[],
        should_escalate=escalate,
        needs_clarification=clarification is not None,
        clarification_question=clarification or "",
        processing_time_ms=1.0,
    )


def _make_manager(query_handler, webhook=None, checkpoint_cleaner=None):
    redis = fakeredis.aioredis.FakeRedis(decode_responses=True)
    store = AsyncSessionStore(redis, ttl_seconds=600)
    manager = SessionManager(
        store,
        query_handler=query_handler,
        webhook=webhook,
        checkpoint_cleaner=checkpoint_cleaner,
    )
    return manager, store, redis


def test_handle_turn_creates_session_and_persists_history():
    async def handler(user_query: str, session_id: str):
        return _answer(text=f"回答: {user_query}")

    async def scenario():
        manager, store, redis = _make_manager(handler)
        turn = await manager.handle_turn("s1", "机器不制热", user_id="u1")
        session = await store.get_session("s1")
        messages = await store.get_messages("s1")
        await redis.aclose()
        return turn, session, messages

    turn, session, messages = asyncio.run(scenario())

    assert turn.session_id == "s1"
    assert turn.turn_index == 1
    assert turn.result.response == "回答: 机器不制热"
    assert session.user_id == "u1"
    assert session.turn_count == 1
    assert [m.content for m in messages] == ["机器不制热", "回答: 机器不制热"]


def test_second_turn_increments_turn_index():
    async def handler(user_query: str, session_id: str):
        return _answer()

    async def scenario():
        manager, store, redis = _make_manager(handler)
        first = await manager.handle_turn("s1", "第一句")
        second = await manager.handle_turn("s1", "第二句")
        session = await store.get_session("s1")
        await redis.aclose()
        return first, second, session

    first, second, session = asyncio.run(scenario())

    assert (first.turn_index, second.turn_index) == (1, 2)
    assert session.turn_count == 2


def test_clarification_is_mirrored_and_cleared_after_answer():
    async def scenario():
        answers = [_answer(clarification="请问您的机器型号是？"), _answer(text="好的，按型号给您说明")]

        async def handler(user_query: str, session_id: str):
            return answers.pop(0)

        manager, store, redis = _make_manager(handler)
        clarified = await manager.handle_turn("s1", "我需要帮助")
        pending_after_ask = (await store.get_session("s1")).pending_clarification

        answered = await manager.handle_turn("s1", "型号是 HD-200")
        pending_after_answer = (await store.get_session("s1")).pending_clarification
        await redis.aclose()
        return clarified, pending_after_ask, answered, pending_after_answer

    clarified, pending_after_ask, answered, pending_after_answer = asyncio.run(scenario())

    assert clarified.pending_clarification == "请问您的机器型号是？"
    assert pending_after_ask == "请问您的机器型号是？"
    assert answered.pending_clarification is None
    assert pending_after_answer is None


def test_closed_session_rejects_new_turn():
    async def handler(user_query: str, session_id: str):
        return _answer()

    async def scenario():
        manager, _, redis = _make_manager(handler)
        session = await manager.create_session("u1")
        await manager.close_session(session.session_id)
        with pytest.raises(SessionClosedError):
            await manager.handle_turn(session.session_id, "还在吗")
        await redis.aclose()

    asyncio.run(scenario())


def test_unknown_session_lookup_raises_not_found():
    async def handler(user_query: str, session_id: str):
        return _answer()

    async def scenario():
        manager, _, redis = _make_manager(handler)
        with pytest.raises(SessionNotFoundError):
            await manager.get_session("missing")
        await redis.aclose()

    asyncio.run(scenario())


def test_store_failure_does_not_break_the_answer():
    """流水是副本：落库失败只记日志，用户仍拿到已生成好的回答。"""

    class _FailingStore(AsyncSessionStore):
        async def append_turn(self, session_id, user_content, assistant_content, query_type=None):
            raise SessionStoreError("redis down")

    async def handler(user_query: str, session_id: str):
        return _answer(text="回答仍然可用")

    async def scenario():
        redis = fakeredis.aioredis.FakeRedis(decode_responses=True)
        manager = SessionManager(_FailingStore(redis), query_handler=handler)
        turn = await manager.handle_turn("s1", "机器异响")
        await redis.aclose()
        return turn

    turn = asyncio.run(scenario())
    assert turn.result.response == "回答仍然可用"
    assert turn.turn_index == 1


def test_escalation_triggers_signed_webhook():
    import hashlib
    import hmac
    import json

    received: list[httpx.Request] = []

    def transport_handler(request: httpx.Request) -> httpx.Response:
        received.append(request)
        return httpx.Response(200, json={"ok": True})

    async def handler(user_query: str, session_id: str):
        return _answer(text="已为您转接人工", escalate=True)

    async def scenario():
        client = httpx.AsyncClient(transport=httpx.MockTransport(transport_handler))
        webhook = WebhookManager(
            url="https://seat.example.com/hooks/escalation",
            secret="s3cret",
            client=client,
        )
        manager, _, redis = _make_manager(handler, webhook=webhook)
        await manager.handle_turn("s1", "我要投诉", user_id="u9")
        await client.aclose()
        await redis.aclose()

    asyncio.run(scenario())

    assert len(received) == 1
    request = received[0]
    assert request.method == "POST"
    # 签名用于接收方校验来源，防止伪造转人工事件
    expected = hmac.new(b"s3cret", request.content, hashlib.sha256).hexdigest()
    assert request.headers["X-CS-Signature"] == expected

    payload = json.loads(request.content)
    assert payload["event_type"] == "escalation"
    assert payload["session_id"] == "s1"
    assert payload["question"] == "我要投诉"
    assert payload["user_id"] == "u9"


def test_webhook_failure_does_not_block_the_answer():
    def transport_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, json={"error": "seat system down"})

    async def handler(user_query: str, session_id: str):
        return _answer(text="已为您转接人工", escalate=True)

    async def scenario():
        client = httpx.AsyncClient(transport=httpx.MockTransport(transport_handler))
        webhook = WebhookManager(url="https://seat.example.com/hook", client=client)
        manager, _, redis = _make_manager(handler, webhook=webhook)
        turn = await manager.handle_turn("s1", "我要转人工")
        await client.aclose()
        await redis.aclose()
        return turn

    turn = asyncio.run(scenario())
    assert turn.result.response == "已为您转接人工"


def test_webhook_disabled_is_noop():
    async def handler(user_query: str, session_id: str):
        return _answer(escalate=True)

    async def scenario():
        webhook = WebhookManager(url=None)
        manager, _, redis = _make_manager(handler, webhook=webhook)
        turn = await manager.handle_turn("s1", "我要转人工")
        await webhook.close()
        await redis.aclose()
        return turn, webhook.enabled

    turn, enabled = asyncio.run(scenario())
    assert enabled is False
    assert turn.result.should_escalate is True


def test_same_session_turns_are_serialized():
    """同会话并发请求必须串行：checkpoint 是按 thread 的读-改-写。"""

    state = {"active": 0, "max_active": 0}

    async def handler(user_query: str, session_id: str):
        state["active"] += 1
        state["max_active"] = max(state["max_active"], state["active"])
        await asyncio.sleep(0.02)
        state["active"] -= 1
        return _answer()

    async def scenario():
        manager, store, redis = _make_manager(handler)
        turns = await asyncio.gather(*(manager.handle_turn("s1", f"q{index}") for index in range(3)))
        session = await store.get_session("s1")
        await redis.aclose()
        return turns, session

    turns, session = asyncio.run(scenario())

    assert state["max_active"] == 1
    assert sorted(turn.turn_index for turn in turns) == [1, 2, 3]
    assert session.turn_count == 3


def test_delete_session_cleans_checkpoint_and_releases_lock():
    cleaned: list[str] = []

    async def cleaner(session_id: str) -> None:
        cleaned.append(session_id)

    async def handler(user_query: str, session_id: str):
        return _answer()

    async def scenario():
        manager, _, redis = _make_manager(handler, checkpoint_cleaner=cleaner)
        session = await manager.create_session("u1")
        await manager.handle_turn(session.session_id, "你好")
        await manager.delete_session(session.session_id)
        with pytest.raises(SessionNotFoundError):
            await manager.get_session(session.session_id)
        await redis.aclose()
        return session

    session = asyncio.run(scenario())

    assert cleaned == [session.session_id]


def test_checkpoint_cleanup_failure_does_not_fail_delete():
    async def failing_cleaner(session_id: str) -> None:
        raise RuntimeError("checkpoint backend down")

    async def handler(user_query: str, session_id: str):
        return _answer()

    async def scenario():
        manager, _, redis = _make_manager(handler, checkpoint_cleaner=failing_cleaner)
        session = await manager.create_session()
        await manager.delete_session(session.session_id)  # 不应抛出
        await redis.aclose()
        return session

    asyncio.run(scenario())
