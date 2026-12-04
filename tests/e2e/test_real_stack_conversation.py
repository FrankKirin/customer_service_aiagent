"""真实栈端到端（默认跳过）：真 Redis + 真 LLM + 真知识库。

    RUN_E2E=1 python -m pytest tests/e2e/test_real_stack_conversation.py -q

与 test_api_contract_e2e 的分工：那边用桩证明「编排与契约可预测」，这边证明
「真模型 + 真持久化」能跑通，包括两次 lifespan（相当于重启进程）后仍能续聊。
"""

from fastapi.testclient import TestClient

from main import app

# golden_set 里唯一的歧义样本：模型要么澄清、要么转人工，不该直接给结论
AMBIGUOUS_QUERY = "我这个能换吗？"
FOLLOW_UP_QUERY = "冰箱买了两天，刚收到，想退"


def test_ambiguous_question_does_not_get_conclusive_answer(real_stack):
    with TestClient(app) as client:
        session_id = client.post("/api/v1/sessions", json={"user_id": "e2e-real"}).json()[
            "session_id"
        ]

        first = client.post(
            "/api/v1/chat", json={"query": AMBIGUOUS_QUERY, "session_id": session_id}
        )
        assert first.status_code == 200
        result = first.json()["result"]
        assert result["needs_clarification"] or result["should_escalate"]

        second = client.post(
            "/api/v1/chat", json={"query": FOLLOW_UP_QUERY, "session_id": session_id}
        )
        assert second.status_code == 200
        assert second.json()["turn_index"] == 2
        assert second.json()["result"]["response"].strip()


def test_conversation_survives_app_restart(real_stack):
    """两段 `with TestClient(app)` = 两次 lifespan，等价于杀掉进程再启动。"""

    with TestClient(app) as client:
        session_id = client.post("/api/v1/sessions", json={}).json()["session_id"]
        first = client.post(
            "/api/v1/chat", json={"query": "机器不制热", "session_id": session_id}
        )
        assert first.json()["turn_index"] == 1
        first_messages = client.get(f"/api/v1/sessions/{session_id}/messages").json()["messages"]
        assert len(first_messages) == 2

    with TestClient(app) as client:
        messages = client.get(f"/api/v1/sessions/{session_id}/messages").json()["messages"]
        # 流水必须落在 Redis，而不是进程内内存
        assert len(messages) == 2

        second = client.post(
            "/api/v1/chat", json={"query": "还是不制热", "session_id": session_id}
        )
        assert second.status_code == 200
        assert second.json()["turn_index"] == 2
