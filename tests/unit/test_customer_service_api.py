"""会话 RESTful API 契约测试。

做法：直接给 `main.app.state` 注入 fakeredis 版 SessionManager（不触发 lifespan，
因此不需要真 Redis / RedisJSON / LLM），只验证 HTTP 契约与异常→状态码矩阵。
"""

import asyncio

import fakeredis.aioredis
import pytest
from fastapi.testclient import TestClient

from agent.state import AgentResponse
from api.session_manager import SessionManager
from core.exceptions import SessionStoreError
from main import app
from memory.session_store import AsyncSessionStore


def _answer(
    text: str = "您好，请描述具体故障",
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


@pytest.fixture
def manager():
    """构造 fakeredis 版会话服务并注入应用状态，测试结束后清理。"""

    async def handler(user_query: str, session_id: str) -> AgentResponse:
        if "型号" in user_query:
            return _answer(text="好的，按该型号为您说明", query_type="manual")
        return _answer()

    redis = fakeredis.aioredis.FakeRedis(decode_responses=True)
    store = AsyncSessionStore(redis, ttl_seconds=600)
    session_manager = SessionManager(store, query_handler=handler)

    app.state.session_manager = session_manager
    app.state.session_store = store
    app.state.graph = object()
    try:
        yield session_manager
    finally:
        for name in ("session_manager", "session_store", "graph"):
            try:
                delattr(app.state, name)
            except AttributeError:
                pass
        asyncio.run(redis.aclose())


@pytest.fixture
def client(manager):
    return TestClient(app)


def test_create_session_returns_metadata(client):
    response = client.post("/api/v1/sessions", json={"user_id": "u1"})

    assert response.status_code == 201
    payload = response.json()
    assert payload["session_id"]
    assert payload["user_id"] == "u1"
    assert payload["status"] == "active"
    assert payload["turn_count"] == 0
    assert payload["pending_clarification"] is None


def test_chat_returns_envelope_and_persists_history(client):
    session_id = client.post("/api/v1/sessions", json={}).json()["session_id"]

    response = client.post(
        "/api/v1/chat",
        json={"query": "机器不制热", "session_id": session_id, "user_id": "u1"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["session_id"] == session_id
    assert payload["turn_index"] == 1
    assert payload["pending_clarification"] is None
    # 领域契约原样嵌套，不被 HTTP 需求污染
    assert payload["result"]["response"] == "您好，请描述具体故障"
    assert payload["result"]["query_type"] == "general"

    history = client.get(f"/api/v1/sessions/{session_id}/messages").json()
    assert [item["role"] for item in history["messages"]] == ["user", "assistant"]

    session = client.get(f"/api/v1/sessions/{session_id}").json()
    assert session["turn_count"] == 1


def test_clarification_is_exposed_on_session_metadata(manager):
    """澄清不设专门端点：同一 session_id 的下一句话即可，元数据只做断点恢复。"""

    async def clarifying_handler(user_query: str, session_id: str) -> AgentResponse:
        return _answer(clarification="请问您的机器型号是？")

    manager._query_handler = clarifying_handler
    client = TestClient(app)
    session_id = client.post("/api/v1/sessions", json={}).json()["session_id"]

    payload = client.post("/api/v1/chat", json={"query": "我需要帮助", "session_id": session_id}).json()
    assert payload["result"]["needs_clarification"] is True
    assert payload["pending_clarification"] == "请问您的机器型号是？"

    session = client.get(f"/api/v1/sessions/{session_id}").json()
    assert session["pending_clarification"] == "请问您的机器型号是？"


def test_chat_on_unknown_session_returns_404(client):
    response = client.post("/api/v1/chat", json={"query": "你好", "session_id": "no-such-session"})

    assert response.status_code == 404


def test_chat_on_closed_session_returns_409(client):
    session_id = client.post("/api/v1/sessions", json={}).json()["session_id"]
    assert client.post(f"/api/v1/sessions/{session_id}/close").status_code == 200

    response = client.post("/api/v1/chat", json={"query": "还在吗", "session_id": session_id})

    assert response.status_code == 409


def test_empty_query_returns_422(client):
    session_id = client.post("/api/v1/sessions", json={}).json()["session_id"]

    response = client.post("/api/v1/chat", json={"query": "", "session_id": session_id})

    assert response.status_code == 422


def test_delete_session_hides_it(client):
    session_id = client.post("/api/v1/sessions", json={}).json()["session_id"]
    client.post("/api/v1/chat", json={"query": "你好", "session_id": session_id})

    assert client.delete(f"/api/v1/sessions/{session_id}").status_code == 204
    assert client.get(f"/api/v1/sessions/{session_id}").status_code == 404
    assert client.post("/api/v1/chat", json={"query": "你好", "session_id": session_id}).status_code == 404


def test_store_failure_returns_503(manager):
    class _BrokenStore(AsyncSessionStore):
        async def get_session(self, session_id):
            raise SessionStoreError("redis down")

    manager._store = _BrokenStore(None)  # 只用到抛异常的方法
    client = TestClient(app)

    response = client.get("/api/v1/sessions/anything")

    assert response.status_code == 503


def test_health_reports_redis_and_graph(client):
    payload = client.get("/health").json()

    assert payload["status"] == "ok"
    assert payload["redis"] == "ok"
    assert payload["graph"] == "ready"


def test_health_reports_degraded_without_graph(client):
    del app.state.graph

    payload = client.get("/health").json()

    assert payload["status"] == "degraded"
    assert payload["graph"] == "missing"
    app.state.graph = object()


def test_request_id_is_echoed_and_generated(client):
    echoed = client.get("/health", headers={"X-Request-ID": "trace-123"})
    generated = client.get("/health")

    assert echoed.headers["X-Request-ID"] == "trace-123"
    # 未传时生成 uuid4().hex：32 位十六进制，便于日志平台串联一次请求
    assert len(generated.headers["X-Request-ID"]) == 32


def test_metrics_endpoint_exposes_business_and_http_series(client):
    session_id = client.post("/api/v1/sessions", json={}).json()["session_id"]
    client.post("/api/v1/chat", json={"query": "机器不制热", "session_id": session_id})
    # 先打一次带路径参数的请求，才能验证 label 用了路由模板而不是真实 UUID
    client.get(f"/api/v1/sessions/{session_id}")

    text = client.get("/metrics").text

    assert 'cs_queries_total{outcome="answered",query_type="general"}' in text
    assert 'path="/api/v1/sessions/{session_id}"' in text
    # 探针与指标端点自身不计入
    assert 'path="/health"' not in text


def test_metrics_endpoint_can_be_disabled(client, monkeypatch):
    from settings import get_settings

    monkeypatch.setattr(get_settings(), "METRICS_ENABLED", False)

    assert client.get("/metrics").status_code == 404


def test_unexpected_error_returns_500_with_request_id(manager, monkeypatch):
    """兜底 5xx 也要回写 request_id：客户端报障时能直接定位整条链路。"""

    async def explode(user_id=None):
        raise RuntimeError("boom")

    monkeypatch.setattr(manager, "create_session", explode)
    # 关掉抛异常行为，才能拿到真实的 500 响应
    client = TestClient(app, raise_server_exceptions=False)

    response = client.post("/api/v1/sessions", json={})

    assert response.status_code == 500
    assert response.headers["X-Request-ID"]
    assert response.json()["detail"] == "服务内部错误，请稍后重试"


def test_lifespan_wires_dependencies(monkeypatch):
    """验证启动装配链路：Redis 客户端 + checkpointer + SessionManager + 删除时清理 checkpoint。

    用 fakeredis 与桩 saver 替换真实依赖，因此不需要 Redis 8+ / LLM 也能验证接线。
    """

    import main as main_module

    class _StubSaver:
        def __init__(self) -> None:
            self.deleted: list[str] = []

        async def adelete_thread(self, thread_id: str) -> None:
            self.deleted.append(thread_id)

    stub_saver = _StubSaver()
    redis = fakeredis.aioredis.FakeRedis(decode_responses=True)

    async def fake_create_redis_client(
        url: str, password: str | None = None, ca_cert: str | None = None
    ):
        return redis

    async def fake_init_checkpointer(settings):
        return stub_saver

    async def fake_close_checkpointer():
        return None

    monkeypatch.setattr(main_module, "create_redis_client", fake_create_redis_client)
    monkeypatch.setattr(main_module, "init_checkpointer", fake_init_checkpointer)
    monkeypatch.setattr(main_module, "close_checkpointer", fake_close_checkpointer)

    try:
        with TestClient(app) as client:
            assert client.get("/health").json()["status"] == "ok"

            session_id = client.post("/api/v1/sessions", json={"user_id": "u1"}).json()["session_id"]
            assert client.get(f"/api/v1/sessions/{session_id}").status_code == 200

            # 删除会话时需要连带清理图 checkpoint，否则同 id 复用会读到旧上下文
            assert client.delete(f"/api/v1/sessions/{session_id}").status_code == 204
            assert stub_saver.deleted == [session_id]
    finally:
        for name in ("session_manager", "session_store", "webhook_manager", "graph"):
            try:
                delattr(app.state, name)
            except AttributeError:
                pass
