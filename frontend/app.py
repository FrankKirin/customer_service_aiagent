"""韩电售后 AI 客服 · Streamlit 前端入口。

只通过 HTTP 调用 FastAPI（/api/v1），不直接 import agent/api 内部实现。
前端不保存消息副本，历史始终以 GET /messages 为准；
session_id 写入 URL query_params，刷新页面可恢复会话现场。
"""

from __future__ import annotations

import os
from typing import Optional

import streamlit as st

from frontend.api_client import (
    DEFAULT_BASE_URL,
    ApiClient,
    BackendError,
    BackendUnavailableError,
    FrontendError,
    InvalidRequestError,
    SessionClosedError,
    SessionNotFoundError,
)
from frontend.components import (
    FrontendTurn,
    render_backend_error,
    render_clarification_banner,
    render_delete_confirmation,
    render_history,
    render_sidebar_meta,
    render_streaming_bubble,
)
from agent.state import AgentResponse
from memory.session_store import SessionState

START_HINT = (
    "请先启动后端与 Redis：\n"
    "1) APP_ENV=dev uv run uvicorn main:app --host 127.0.0.1 --port 8000\n"
    "2) BACKEND_BASE_URL=http://127.0.0.1:8000 uv run streamlit run frontend/app.py"
)


@st.cache_resource
def get_client() -> ApiClient:
    """进程内复用 HTTP 客户端；base URL 来自 BACKEND_BASE_URL 环境变量。"""

    return ApiClient(base_url=os.getenv("BACKEND_BASE_URL", DEFAULT_BASE_URL))


def restore_or_create_session(
    client: ApiClient, user_id: Optional[str]
) -> SessionState:
    """URL 里有 session_id 就恢复，否则新建；过期会话不静默续写。"""

    session_id = st.query_params.get("session_id")
    if session_id:
        try:
            return client.get_session(session_id)
        except SessionNotFoundError:
            st.warning("会话已过期或不存在，已为您创建新会话。")
            st.query_params.pop("session_id", None)
        except FrontendError as e:
            # Redis/网络抖动等：保留旧会话参数，直接报错，避免误建会话
            st.error(f"读取会话失败：{e}")
            st.stop()

    session = client.create_session(user_id)
    st.query_params["session_id"] = session.session_id
    return session


def handle_lifecycle(client: ApiClient, session: SessionState) -> SessionState:
    """处理侧边栏的会话操作；删除成功后 st.rerun() 重新拉取状态。"""

    if st.session_state.get("new_session_requested"):
        st.session_state.pop("new_session_requested", None)
        st.query_params.pop("session_id", None)
        st.rerun()

    if st.session_state.get("close_requested"):
        st.session_state.pop("close_requested", None)
        try:
            return client.close_session(session.session_id)
        except FrontendError as e:
            render_backend_error(e)

    if st.session_state.get("delete_requested"):
        if not render_delete_confirmation():
            return session
        st.session_state.pop("delete_requested", None)
        try:
            client.delete_session(session.session_id)
        except SessionNotFoundError:
            pass  # 已删除过，等价于成功
        except FrontendError as e:
            render_backend_error(e)
            return session
        st.session_state.pop("last_turn", None)
        st.query_params.pop("session_id", None)
        st.rerun()

    return session


def send_turn(client: ApiClient, session: SessionState, query: str) -> None:
    """发起一轮流式对话；delta 逐段渲染，done 后 st.rerun() 让历史以服务端为准重新渲染。"""

    status = st.status("正在检索知识库并生成回答…")
    container = None
    last_turn = None
    error: Optional[FrontendError] = None
    turn_index = session.turn_count + 1
    try:
        for frame in client.chat_stream(session.session_id, query):
            event = frame.get("event")
            if event == "answer_delta":
                if container is None:
                    container = render_streaming_bubble()
                    status.stop()
                container.markdown(frame.get("text", ""))
            elif event == "meta":
                turn_index = frame.get("turn_index", turn_index)
            elif event == "done":
                result = frame["result"]
                if not isinstance(result, AgentResponse):
                    result = AgentResponse.model_validate(result)
                last_turn = FrontendTurn(turn_index=turn_index, result=result)
            elif event == "error":
                error = BackendError(
                    f"{frame.get('detail', '后端流式错误')}：{frame.get('error', '')}"
                )
                break
    except BackendUnavailableError as e:
        # 后端暂时不可用：保留用户输入，提供重试按钮
        st.session_state.retry_query = query
        st.session_state.last_request_id = e.request_id
        error = e
    except SessionNotFoundError as e:
        st.session_state.retry_query = None
        st.error(f"会话已过期：{e}。请点击「新建会话」继续。")
        return
    except SessionClosedError as e:
        st.session_state.retry_query = None
        st.error(f"会话已关闭：{e}。历史仍可查看。")
        return
    except InvalidRequestError as e:
        st.session_state.retry_query = None
        st.error(f"请求无效：{e}")
        return
    except FrontendError as e:
        st.session_state.retry_query = None
        error = e

    if last_turn is not None:
        st.session_state.retry_query = None
        st.session_state.last_turn = last_turn
        st.rerun()
        return

    if error is not None:
        if isinstance(error, BackendUnavailableError):
            st.session_state.retry_query = query
            st.session_state.last_request_id = error.request_id
        else:
            st.session_state.retry_query = None
        render_backend_error(error)
        return

    # done 与 error 都没拿到：流中断了；已显示的部分保留，提示用户重试
    st.session_state.retry_query = query
    st.error("流式连接中断，回答可能不完整。可点击「重试上一条消息」重新发起。")


def render_retry(client: ApiClient, session: SessionState) -> None:
    """后端不可用时保留用户输入，提供一次重试。"""

    retry_query = st.session_state.get("retry_query")
    if not retry_query:
        return
    if st.button("重试上一条消息", type="primary"):
        send_turn(client, session, retry_query)


def main() -> None:
    st.set_page_config(page_title="韩电售后 AI 客服", page_icon="🧊", layout="wide")

    client = get_client()
    try:
        health = client.health()
    except FrontendError as e:
        st.error(f"{e}\n\n{START_HINT}")
        st.stop()

    if health.get("status") == "degraded":
        st.warning(
            f"后端健康检查：{health.get('redis', '?')} / {health.get('graph', '?')}。"
            "依赖未就绪，部分功能可能不可用。"
        )

    st.sidebar.markdown("### 用户 ID（可选）")
    st.sidebar.caption("仅在创建会话时生效；服务端以首次创建者为准。")
    user_id = st.sidebar.text_input("用户 ID", placeholder="例如 u-1001")

    session = restore_or_create_session(client, user_id)
    session = handle_lifecycle(client, session)
    render_sidebar_meta(session)

    try:
        messages = client.get_messages(session.session_id)
    except FrontendError as e:
        render_backend_error(e)
        messages = []

    last_turn = st.session_state.get("last_turn")
    render_history(messages, session, last_turn)
    if last_turn is not None:
        render_clarification_banner(last_turn)
    render_retry(client, session)

    if session.status == "closed":
        st.caption("会话已结束，历史只读。点击「新建会话」开始新对话。")
    else:
        prompt = st.chat_input("描述您的问题，例如「冷藏室结冰怎么处理」")
        if prompt:
            with st.chat_message("user"):
                st.markdown(prompt)
            send_turn(client, session, prompt)


if __name__ == "__main__":
    main()
