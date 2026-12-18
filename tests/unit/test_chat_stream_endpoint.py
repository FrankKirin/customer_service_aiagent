"""流式对话编排测试（handle_stream_turn + SSE 帧语义）。

注入 fake store + fake graph（astream 产出 custom/values 事件），
不启动真实后端、不调用真实 LLM；验证帧序列、流水写入与澄清语义。
"""

from __future__ import annotations

import json
from typing import Any, AsyncIterator, Optional

import pytest

from agent.state import AgentResponse, OrchestratorState
from api.session_manager import SessionManager
from core.exceptions import SessionClosedError, SessionStoreError
from memory.session_store import SessionState


class FakeStore:
    """最小会话存储：记录调用，支撑流式编排断言。"""

    def __init__(self, status: str = "active") -> None:
        self.status = status
        self.turns: list[dict[str, Any]] = []
        self.pending: Optional[str] = None
        self.closed = False

    async def ensure_session(self, session_id: str, user_id: Optional[str] = None) -> SessionState:
        return SessionState(
            session_id=session_id,
            user_id=user_id,
            created_at="2026-12-16T00:00:00+00:00",
            updated_at="2026-12-16T00:00:00+00:00",
            turn_count=len(self.turns),
            last_query_type=None,
            pending_clarification=None,
            status=self.status,
        )

    async def append_turn(self, **kwargs: Any) -> SessionState:
        self.turns.append(kwargs)
        return await self.ensure_session(kwargs["session_id"])

    async def set_pending_clarification(self, session_id: str, pending: Optional[str]) -> None:
        self.pending = pending

    async def close_session(self, session_id: str) -> SessionState:
        self.closed = True
        return await self.ensure_session(session_id)


def _final_state(**overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "user_query": "冷藏室结冰怎么处理",
        "messages": [],
        "query_type": "manual",
        "needs_clarification": False,
        "clarification_question": "",
        "clarified_info": {},
        "missing_info": [],
        "final_answer": "排查步骤…",
        "source_citations": [],
        "should_escalate": False,
    }
    payload.update(overrides)
    return payload


class FakeGraph:
    """模拟主图 astream：按序产出 custom 增量与 values 终态。"""

    def __init__(self, deltas: list[str], final: Optional[dict[str, Any]] = None) -> None:
        self.deltas = deltas
        self.final = final if final is not None else _final_state()
        self.seen_input: Optional[dict[str, Any]] = None
        self.seen_config: Optional[dict[str, Any]] = None

    async def astream(self, input: dict[str, Any], config: dict[str, Any], **kwargs: Any) -> AsyncIterator[tuple[str, Any]]:
        self.seen_input = input
        self.seen_config = config
        assert kwargs.get("stream_mode") == "values"
        # 模拟节点行为：增量经 config 里的队列推送（与真实节点一致）
        queue = (config.get("configurable") or {}).get("delta_queue")
        for delta in self.deltas:
            if queue is not None:
                queue.put_nowait({"type": "answer_delta", "text": delta})
        # stream_mode="values" 直接吐 state 值（真实行为），不带元组
        yield self.final


def _collect(manager: SessionManager, session_id: str = "s-stream-1", query: str = "冷藏室结冰") -> list[dict[str, Any]]:
    """同步收集异步生成器帧（测试辅助）。"""

    import asyncio

    async def _run() -> list[dict[str, Any]]:
        return [frame async for frame in manager.handle_stream_turn(session_id, query)]

    return asyncio.run(_run())


def test_stream_yields_meta_deltas_done_and_writes_turn():
    store = FakeStore()
    graph = FakeGraph(deltas=["冷藏室", "冷藏室结冰"])
    manager = SessionManager(store, query_handler=None, checkpoint_cleaner=None)
    # 直接替换图入口：handle_stream_turn 用的是 get_main_graph()，这里 monkeypatch
    import api.session_manager as sm

    original = sm.get_main_graph
    sm.get_main_graph = lambda: graph  # type: ignore[assignment]
    try:
        frames = _collect(manager)
    finally:
        sm.get_main_graph = original

    events = [frame["event"] for frame in frames]
    assert events == ["meta", "answer_delta", "answer_delta", "done"]

    meta, delta1, delta2, done = frames
    assert meta["session_id"] == "s-stream-1"
    assert meta["turn_index"] == 1
    assert delta1["text"] == "冷藏室"
    assert delta2["text"] == "冷藏室结冰"

    result: AgentResponse = done["result"]
    assert result.response == "排查步骤…"
    assert result.query_type == "manual"
    assert result.processing_time_ms >= 0.0

    # 流水与 handle_turn 语义一致
    assert len(store.turns) == 1
    assert store.turns[0]["user_content"] == "冷藏室结冰"
    assert store.turns[0]["assistant_content"] == "排查步骤…"
    assert store.turns[0]["query_type"] == "manual"
    assert store.pending is None


def test_stream_done_frame_carries_clarification():
    store = FakeStore()
    final = _final_state(
        needs_clarification=True,
        clarification_question="请问您的产品具体型号是什么？",
        final_answer="请补充型号",
    )
    manager = SessionManager(store, query_handler=None, checkpoint_cleaner=None)
    import api.session_manager as sm

    original = sm.get_main_graph
    sm.get_main_graph = lambda: FakeGraph([], final)  # type: ignore[assignment]
    try:
        frames = _collect(manager)
    finally:
        sm.get_main_graph = original

    assert frames[-1]["event"] == "done"
    result = frames[-1]["result"]
    assert result.needs_clarification is True
    assert result.clarification_question == "请问您的产品具体型号是什么？"
    assert store.pending == "请问您的产品具体型号是什么？"


def test_stream_closed_session_raises():
    store = FakeStore(status="closed")
    manager = SessionManager(store, query_handler=None, checkpoint_cleaner=None)
    import api.session_manager as sm

    original = sm.get_main_graph
    sm.get_main_graph = lambda: FakeGraph([])  # type: ignore[assignment]
    try:
        with pytest.raises(SessionClosedError):
            _collect(manager)
    finally:
        sm.get_main_graph = original


def test_stream_graph_without_final_state_raises():
    store = FakeStore()

    class NoFinalGraph(FakeGraph):
        async def astream(self, input, config, **kwargs):
            queue = (config.get("configurable") or {}).get("delta_queue")
            queue.put_nowait({"type": "answer_delta", "text": "部分"})
            # 故意不产出 values 事件
            return
            yield  # 不可达：让 astream 成为异步生成器

    manager = SessionManager(store, query_handler=None, checkpoint_cleaner=None)
    import api.session_manager as sm

    original = sm.get_main_graph
    sm.get_main_graph = lambda: NoFinalGraph([])  # type: ignore[assignment]
    try:
        with pytest.raises(SessionStoreError):
            _collect(manager)
    finally:
        sm.get_main_graph = original
