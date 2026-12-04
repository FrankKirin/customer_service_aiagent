"""e2e 测试夹具：真 HTTP 栈 + fakeredis + 可控对话处理器 + Webhook 捕获。

为什么可以用桩 handler：e2e 要验证的是会话编排、HTTP 契约、指标与异常映射，
不是模型输出质量。桩只替换「调用模型」这一步，请求体、流水、状态、指标全走真实实现；
真实模型输出质量由 scripts/evaluate_rag.py + test_rag_accuracy.py 单独评测。

真栈依赖（Redis 8+/Stack、真 LLM、已构建知识库）通过 `real_stack` 夹具做前置检查，
缺少环境时整组 skip，保证 `pytest tests` 在本地永远可跑。
"""

from __future__ import annotations

import asyncio
import os
from dataclasses import dataclass, field
from typing import Callable, List, Optional, Sequence, Tuple

import fakeredis.aioredis
import httpx
import pytest
from fastapi.testclient import TestClient

from agent.state import AgentResponse
from api.session_manager import SessionManager
from api.webhook_manager import WebhookManager
from core.cache import close_redis_client, create_redis_client
from core.exceptions import SessionStoreError
from main import app
from memory.session_store import AsyncSessionStore
from rag.vector_store import POLICY_COLLECTION_NAME, get_vector_store_manager
from settings import get_settings

SESSION_TTL_SECONDS = 600
WEBHOOK_SECRET = "e2e-secret"


def _make_answer(
    text: str = "您好，请描述具体故障",
    query_type: str = "general",
    escalate: bool = False,
    clarification: Optional[str] = None,
) -> AgentResponse:
    """构造一条与真实返回同结构的领域响应（字段全部来自 AgentResponse 契约）。"""

    return AgentResponse(
        response=text,
        query_type=query_type,
        source_citations=[],
        should_escalate=escalate,
        needs_clarification=clarification is not None,
        clarification_question=clarification or "",
        processing_time_ms=1.0,
    )


class QueryScript:
    """按调用顺序返回预设响应，并记录每次调用；超出后重复最后一条。"""

    def __init__(self, responses: Sequence[AgentResponse]) -> None:
        if not responses:
            raise ValueError("QueryScript 至少需要一条预设响应")
        self._responses = list(responses)
        self.calls: List[Tuple[str, str]] = []

    async def __call__(self, user_query: str, session_id: str) -> AgentResponse:
        self.calls.append((user_query, session_id))
        index = min(len(self.calls) - 1, len(self._responses) - 1)
        return self._responses[index]


@dataclass
class SessionHarness:
    """一次 e2e 场景用的测试夹具集合。"""

    client: TestClient
    manager: SessionManager
    captured_webhooks: List[httpx.Request] = field(default_factory=list)

    def script(self, *responses: AgentResponse) -> QueryScript:
        """替换本轮场景的对话处理器（只替代模型输出）。"""

        handler = QueryScript(responses)
        self.manager._query_handler = handler
        return handler


@pytest.fixture
def answer() -> Callable[..., AgentResponse]:
    """响应工厂：让用例用 `answer("文本", escalate=True)` 表达意图。"""

    return _make_answer


@pytest.fixture
def fake_store():
    """fakeredis 版会话存储：真实 Redis 命令语义，不依赖外部服务。"""

    redis = fakeredis.aioredis.FakeRedis(decode_responses=True)
    store = AsyncSessionStore(redis, ttl_seconds=SESSION_TTL_SECONDS)
    try:
        yield store
    finally:
        asyncio.run(redis.aclose())


@pytest.fixture
def webhook_capture() -> Tuple[WebhookManager, List[httpx.Request]]:
    """出站 Webhook 用 MockTransport 捕获，既不发真实请求又能校验签名。"""

    captured: List[httpx.Request] = []

    async def handler(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        return httpx.Response(202)

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    manager = WebhookManager(
        url="https://seat.example.com/escalations",
        secret=WEBHOOK_SECRET,
        client=client,
    )
    try:
        yield manager, captured
    finally:
        asyncio.run(client.aclose())


@pytest.fixture
def app_client(fake_store, webhook_capture) -> SessionHarness:
    """把 fakeredis 版 SessionManager 注入应用状态，不触发 lifespan。"""

    webhook_manager, captured = webhook_capture
    manager = SessionManager(
        fake_store,
        query_handler=QueryScript([_make_answer()]),
        webhook=webhook_manager,
    )

    app.state.session_manager = manager
    app.state.session_store = fake_store
    app.state.graph = object()
    try:
        yield SessionHarness(
            client=TestClient(app),
            manager=manager,
            captured_webhooks=captured,
        )
    finally:
        for name in ("session_manager", "session_store", "graph"):
            try:
                delattr(app.state, name)
            except AttributeError:
                pass


@pytest.fixture(scope="session")
def real_stack() -> None:
    """真实栈前置检查：RUN_E2E=1 + Redis 可用 + 知识库已构建，缺一即 skip。"""

    if os.getenv("RUN_E2E") != "1":
        pytest.skip("设置 RUN_E2E=1 后执行（需要 Redis 8+ / Stack、真 LLM 与已构建的知识库）")

    settings = get_settings()
    try:
        client = asyncio.run(create_redis_client(settings.REDIS_URL, settings.REDIS_PASSWORD))
    except SessionStoreError as e:
        pytest.skip(f"Redis 不可用：{e}")
    else:
        asyncio.run(close_redis_client(client))

    if get_vector_store_manager().get_collection_count(POLICY_COLLECTION_NAME) == 0:
        pytest.skip("policy_docs 集合为空，请先运行 python -m scripts.build_knowledge_base")
