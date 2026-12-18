"""Streamlit 展示组件：侧边栏、对话历史、徽章、引用详情。

所有数据都来自 ApiClient 返回的契约模型；组件不持有业务状态，
也不在前端伪造任何回答、引用或转人工标记。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import streamlit as st

from agent.state import AgentResponse
from frontend.api_client import FrontendError
from memory.session_store import SessionMessage, SessionState

QUERY_TYPE_LABELS = {
    "policy": "政策咨询",
    "manual": "说明书",
    "general": "通用问答",
}


@dataclass(frozen=True)
class FrontendTurn:
    """前端本轮对话的展示载体：轮次序号 + 领域响应契约。"""

    turn_index: int
    result: AgentResponse


def render_sidebar_meta(session: SessionState) -> None:
    """侧边栏下半部分：当前会话信息与生命周期操作按钮。"""

    st.markdown("#### 当前会话")
    st.caption(f"会话 ID：`{session.session_id}`")
    with st.expander("会话详情", expanded=False):
        st.write(f"状态：{session.status}")
        st.write(f"轮次：{session.turn_count}")
        st.write(f"创建时间：{session.created_at}")
        if session.last_query_type:
            label = QUERY_TYPE_LABELS.get(session.last_query_type, session.last_query_type)
            st.write(f"最近路由：{label}")

    if session.pending_clarification:
        st.info(f"等待用户补充：{session.pending_clarification}", icon="💬")

    col_new, col_close, col_delete = st.columns(3)
    with col_new:
        if st.button("新建会话", use_container_width=True):
            st.session_state.new_session_requested = True
    with col_close:
        if st.button(
            "结束会话",
            use_container_width=True,
            disabled=session.status == "closed",
        ):
            st.session_state.close_requested = True
    with col_delete:
        if st.button(
            "删除会话",
            use_container_width=True,
            disabled=session.status == "closed",
        ):
            st.session_state.delete_requested = True


def render_delete_confirmation() -> bool:
    """删除会话需要显式确认，避免误触丢掉整段历史。"""

    if not st.session_state.get("delete_requested"):
        return False
    return st.checkbox("确认删除该会话的全部历史？", key="delete_confirm")


def render_backend_error(error: FrontendError) -> None:
    """后端异常的可读提示；附带 request_id 时放进详情方便报障。"""

    st.error(f"服务暂时不可用：{error}")
    request_id = st.session_state.get("last_request_id")
    if request_id:
        with st.expander("错误详情"):
            st.write(f"Request-ID：{request_id}")


def render_streaming_bubble():
    """流式回答的占位气泡；answer_delta 帧到达后由调用方逐段写入同一条气泡。"""

    with st.chat_message("assistant"):
        return st.empty()


def render_badges(result: AgentResponse) -> None:
    """回答下方的路由类型、耗时与转人工徽章。"""

    cols = st.columns(3)
    cols[0].markdown(
        f"**类型**：{QUERY_TYPE_LABELS.get(result.query_type, result.query_type)}"
    )
    cols[1].markdown(f"**耗时**：{result.processing_time_ms:.0f} ms")
    cols[2].markdown("**已触发转人工** 👨‍💼" if result.should_escalate else "")


def render_citations(turn: FrontendTurn) -> None:
    """当前轮的结构化引用详情；正文里已有 finalize_node 拼好的来源行，这里不重复。"""

    citations = turn.result.source_citations
    if not citations:
        return

    with st.expander(f"引用详情（{len(citations)} 条）"):
        for index, citation in enumerate(citations, start=1):
            st.markdown(f"**{index}. {citation.source}**")
            if citation.source.url:
                st.write(f"链接：{citation.source.url}")
            st.caption(citation.text)
            st.divider()


def render_history(
    messages: list[SessionMessage],
    session: SessionState,
    last_turn: Optional[FrontendTurn],
) -> None:
    """对话历史；最后一条助手消息附带本轮徽章与引用详情。"""

    if not messages:
        st.info("开始对话吧：描述您遇到的问题，例如「冷藏室结冰怎么处理」。")
        return

    last_assistant_index = next(
        (i for i in range(len(messages) - 1, -1, -1) if messages[i].role == "assistant"),
        None,
    )
    for index, message in enumerate(messages):
        with st.chat_message(message.role):
            st.markdown(message.content)
            if (
                last_turn is not None
                and index == last_assistant_index
                and last_turn.turn_index == session.turn_count
            ):
                render_badges(last_turn.result)
                render_citations(last_turn)


def render_clarification_banner(turn: FrontendTurn) -> None:
    """澄清轮的醒目提示：下一句话继续同一会话，不新开会话。"""

    result = turn.result
    if not result.needs_clarification:
        return
    st.info(
        f"💬 {result.clarification_question or '请补充更多信息'}",
        icon="💬",
    )
