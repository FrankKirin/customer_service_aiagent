"""前端 HTTP 客户端契约测试。

用 httpx.MockTransport 注入，不启动真实后端、不调用真实 LLM；
只验证「请求路径/请求体 → 响应反序列化 → 异常翻译」三件事。
"""

from __future__ import annotations

import json

import httpx
import pytest

from agent.state import AgentResponse
from frontend.api_client import (
    ApiClient,
    BackendContractError,
    BackendError,
    BackendUnavailableError,
    InvalidRequestError,
    SessionClosedError,
    SessionNotFoundError,
)
from memory.session_store import SessionState

SESSION_ID = "s-test-001"


def _session_payload(**overrides) -> dict:
    payload = {
        "session_id": SESSION_ID,
        "user_id": "u-1",
        "created_at": "2026-12-13T00:00:00+00:00",
        "updated_at": "2026-12-13T00:00:00+00:00",
        "turn_count": 1,
        "last_query_type": "manual",
        "pending_clarification": None,
        "status": "active",
    }
    payload.update(overrides)
    return payload


def _chat_payload(**overrides) -> dict:
    """真实契约形状：ChatResponse 信封，AgentResponse 嵌套在 result 里。

    旧版假数据是扁平 AgentResponse，与后端实际返回的 ChatResponse 不符，
    导致单测通过但前端真实调用报「后端返回内容不符合契约」。
    """

    result = {
        "response": "请参考说明书第 12 页",
        "query_type": "manual",
        "source_citations": [
            {
                "text": "接通电源后等待 30 分钟",
                "source": {
                    "source_id": "家用冰箱通用说明书_N.30-2-31::12::3",
                    "source_type": "manual",
                    "section": None,
                    "page": 12,
                    "url": None,
                    "relevance_score": 0.91,
                },
                "start_char": 0,
                "end_char": 12,
            }
        ],
        "should_escalate": False,
        "needs_clarification": False,
        "clarification_question": "",
        "processing_time_ms": 1234.5,
    }
    result.update(overrides)
    return {
        "session_id": SESSION_ID,
        "turn_index": 1,
        "result": result,
        "pending_clarification": None,
    }


def _messages_payload() -> dict:
    return {
        "session_id": SESSION_ID,
        "messages": [
            {"role": "user", "content": "冷藏室结冰", "created_at": "2026-12-13T00:00:00+00:00"},
            {
                "role": "assistant",
                "content": "请参考说明书第 12 页",
                "created_at": "2026-12-13T00:00:01+00:00",
                "query_type": "manual",
            },
        ],
    }


def make_transport(handler) -> httpx.MockTransport:
    """把普通函数包成 MockTransport；handler 返回 (status, payload, headers)。"""

    def transport(request: httpx.Request) -> httpx.Response:
        status, payload, headers = handler(request)
        return httpx.Response(status, json=payload, headers=headers)

    return httpx.MockTransport(transport)


def read_body(request: httpx.Request) -> dict:
    """解析请求体 JSON（测试辅助，不属于被测代码）。"""

    return json.loads(request.content.decode("utf-8"))


def test_create_session_sends_user_id_and_parses_state():
    captured = {}

    def handler(request: httpx.Request):
        captured["method"] = request.method
        captured["url"] = str(request.url)
        captured["body"] = read_body(request)
        return 201, _session_payload(), {}

    client = ApiClient(transport=make_transport(handler))
    session = client.create_session("u-1")

    assert captured["method"] == "POST"
    assert captured["url"].endswith("/api/v1/sessions")
    assert captured["body"] == {"user_id": "u-1"}
    assert isinstance(session, SessionState)
    assert session.status == "active"
    assert session.turn_count == 1


def test_create_session_omits_empty_user_id():
    captured = {}

    def handler(request: httpx.Request):
        captured["body"] = read_body(request)
        return 201, _session_payload(user_id=None), {}

    client = ApiClient(transport=make_transport(handler))
    client.create_session(None)

    assert "user_id" not in captured["body"]


def test_chat_sends_query_and_session_id_and_parses_citations():
    captured = {}

    def handler(request: httpx.Request):
        captured["body"] = read_body(request)
        return 200, _chat_payload(), {}

    client = ApiClient(transport=make_transport(handler))
    result = client.chat(SESSION_ID, "冷藏室结冰")

    assert captured["body"] == {"query": "冷藏室结冰", "session_id": SESSION_ID}
    assert isinstance(result, AgentResponse)
    assert result.query_type == "manual"
    assert len(result.source_citations) == 1
    citation = result.source_citations[0]
    assert citation.source.page == 12
    assert citation.source.relevance_score == pytest.approx(0.91)


def test_chat_clarification_payload_parses():
    def handler(request: httpx.Request):
        return (
            200,
            _chat_payload(
                needs_clarification=True,
                clarification_question="请问您的机器型号是？",
            ),
            {},
        )

    client = ApiClient(transport=make_transport(handler))
    result = client.chat(SESSION_ID, "我这个能换吗？")

    assert result.needs_clarification is True
    assert result.clarification_question == "请问您的机器型号是？"


def test_get_messages_returns_ordered_list():
    def handler(request: httpx.Request):
        assert request.url.path == f"/api/v1/sessions/{SESSION_ID}/messages"
        return 200, _messages_payload(), {}

    client = ApiClient(transport=make_transport(handler))
    messages = client.get_messages(SESSION_ID)

    assert [m.role for m in messages] == ["user", "assistant"]
    assert messages[1].query_type == "manual"


def test_health_passes_through_payload():
    def handler(request: httpx.Request):
        return 200, {"status": "ok", "redis": "ok", "graph": "ready"}, {}

    client = ApiClient(transport=make_transport(handler))
    assert client.health() == {"status": "ok", "redis": "ok", "graph": "ready"}


@pytest.mark.parametrize(
    ("status", "error_type"),
    [
        (404, SessionNotFoundError),
        (409, SessionClosedError),
        (422, InvalidRequestError),
        (500, BackendError),
    ],
)
def test_status_codes_map_to_frontend_errors(status, error_type):
    def handler(request: httpx.Request):
        return status, {"detail": "后端说不行"}, {}

    client = ApiClient(transport=make_transport(handler))
    with pytest.raises(error_type) as excinfo:
        client.get_session(SESSION_ID)

    assert "后端说不行" in str(excinfo.value)


def test_503_maps_to_retryable_error_with_request_id():
    def handler(request: httpx.Request):
        return 503, {"detail": "Redis 挂了"}, {"X-Request-ID": "req-abc"}

    client = ApiClient(transport=make_transport(handler))
    with pytest.raises(BackendUnavailableError) as excinfo:
        client.chat(SESSION_ID, "你好")

    assert excinfo.value.request_id == "req-abc"


def test_connection_error_maps_to_unavailable():
    def handler(request: httpx.Request):
        raise httpx.ConnectError("connection refused")

    client = ApiClient(transport=make_transport(handler))
    with pytest.raises(BackendUnavailableError):
        client.get_session(SESSION_ID)


def test_invalid_json_maps_to_contract_error():
    def handler(request: httpx.Request):
        return httpx.Response(200, text="not-json")

    client = ApiClient(transport=httpx.MockTransport(handler))
    with pytest.raises(BackendContractError):
        client.get_session(SESSION_ID)


def test_valid_json_wrong_shape_maps_to_contract_error():
    def handler(request: httpx.Request):
        return 200, {"unexpected": "shape"}, {}

    client = ApiClient(transport=make_transport(handler))
    with pytest.raises(BackendContractError):
        client.get_session(SESSION_ID)


def test_delete_session_accepts_empty_204():
    captured = {}

    def handler(request: httpx.Request):
        captured["method"] = request.method
        return 204, {}, {}

    client = ApiClient(transport=make_transport(handler))
    client.delete_session(SESSION_ID)

    assert captured["method"] == "DELETE"
