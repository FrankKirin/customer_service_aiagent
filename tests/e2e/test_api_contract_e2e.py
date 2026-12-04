"""端到端契约测试（默认执行）：真 HTTP 栈 + fakeredis + 桩对话处理器。

覆盖一条完整用户旅程与异常矩阵：建会话 → 多轮 → 澄清 → 转人工 → 流水 →
关闭 → 删除，以及 404/409/503 的状态码约定和指标、request_id 的可见性。
"""

from __future__ import annotations

import hashlib
import hmac
import json


def test_full_lifecycle_from_creation_to_deletion(app_client, answer):
    client = app_client.client
    app_client.script(answer("您好，请描述具体故障"))

    created = client.post("/api/v1/sessions", json={"user_id": "u-e2e"})
    assert created.status_code == 201
    session_id = created.json()["session_id"]

    first = client.post("/api/v1/chat", json={"query": "机器不制热", "session_id": session_id})
    second = client.post("/api/v1/chat", json={"query": "还是不行", "session_id": session_id})

    assert [first.json()["turn_index"], second.json()["turn_index"]] == [1, 2]
    assert second.json()["result"]["response"] == "您好，请描述具体故障"

    messages = client.get(f"/api/v1/sessions/{session_id}/messages").json()["messages"]
    assert [item["role"] for item in messages] == ["user", "assistant", "user", "assistant"]

    assert client.post(f"/api/v1/sessions/{session_id}/close").json()["status"] == "closed"
    # 关闭后拒绝新轮次（409），但历史仍然可读
    assert client.post(
        "/api/v1/chat", json={"query": "还在吗", "session_id": session_id}
    ).status_code == 409
    assert client.get(f"/api/v1/sessions/{session_id}/messages").status_code == 200

    assert client.delete(f"/api/v1/sessions/{session_id}").status_code == 204
    assert client.get(f"/api/v1/sessions/{session_id}").status_code == 404


def test_clarification_round_trip_keeps_pending_state(app_client, answer):
    """澄清不是终点：同一 session_id 的下一句话接上，元数据供前端恢复现场。"""

    client = app_client.client
    app_client.script(
        answer("请提供机器型号", clarification="请问您的机器型号是？"),
        answer("该型号支持自动除霜", query_type="manual"),
    )

    session_id = client.post("/api/v1/sessions", json={}).json()["session_id"]

    first = client.post("/api/v1/chat", json={"query": "我这个能换吗？", "session_id": session_id}).json()
    assert first["result"]["needs_clarification"] is True
    assert first["pending_clarification"] == "请问您的机器型号是？"
    assert (
        client.get(f"/api/v1/sessions/{session_id}").json()["pending_clarification"]
        == "请问您的机器型号是？"
    )

    second = client.post(
        "/api/v1/chat", json={"query": "型号是 KEG-AS", "session_id": session_id}
    ).json()
    assert second["turn_index"] == 2
    assert second["pending_clarification"] is None
    assert second["result"]["query_type"] == "manual"


def test_escalation_webhook_is_signed_and_does_not_block_reply(app_client, answer, webhook_capture):
    """转人工是旁路副作用：回答照常返回，事件按契约签名发出。"""

    _, captured = webhook_capture
    app_client.script(answer("已为您转接人工客服", escalate=True))

    session_id = app_client.client.post("/api/v1/sessions", json={}).json()["session_id"]
    response = app_client.client.post(
        "/api/v1/chat", json={"query": "我要人工处理", "session_id": session_id}
    )

    assert response.status_code == 200
    assert len(captured) == 1
    request = captured[0]
    payload = json.loads(request.content)
    assert payload["event_type"] == "escalation"
    assert payload["session_id"] == session_id
    expected_signature = hmac.new(
        b"e2e-secret", request.content, hashlib.sha256
    ).hexdigest()
    assert request.headers["X-CS-Signature"] == expected_signature


def test_unknown_session_is_rejected_without_creating_it(app_client):
    """打错的 session_id 不能被静默创建，否则多轮上下文会错乱。"""

    client = app_client.client

    chat = client.post("/api/v1/chat", json={"query": "你好", "session_id": "missing-session"})

    assert chat.status_code == 404
    assert client.get("/api/v1/sessions/missing-session").status_code == 404


def test_metrics_expose_turn_outcomes_and_rejections(app_client, answer):
    client = app_client.client
    app_client.script(answer("您好", clarification="请问型号是？"))

    session_id = client.post("/api/v1/sessions", json={}).json()["session_id"]
    client.post("/api/v1/chat", json={"query": "我这个能换吗？", "session_id": session_id})
    client.post("/api/v1/chat", json={"query": "你好", "session_id": "missing-session"})
    # 未匹配路由的 404 也要计数，但不能把任意 URL 写进 label
    client.get("/no-such-path")

    text = client.get("/metrics").text

    assert 'cs_queries_total{outcome="clarified",query_type="general"}' in text
    assert "cs_clarifications_total" in text
    assert 'cs_rejected_requests_total{reason="not_found"}' in text
    assert 'path="unmatched",status="404"' in text
    # 真实 UUID 不能出现在 label 里
    assert session_id not in text


def test_request_id_header_wraps_each_call(app_client, answer):
    client = app_client.client
    app_client.script(answer("您好"))

    session_id = client.post("/api/v1/sessions", json={}).json()["session_id"]
    response = client.post(
        "/api/v1/chat",
        json={"query": "你好", "session_id": session_id},
        headers={"X-Request-ID": "e2e-trace-1"},
    )

    assert response.headers["X-Request-ID"] == "e2e-trace-1"
