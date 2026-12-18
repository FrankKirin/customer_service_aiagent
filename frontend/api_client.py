"""Streamlit 前端与 FastAPI 后端之间的 HTTP 客户端。

只消费 /api/v1 契约；刻意不 import api.customer_service_router，
避免把 LangGraph、ChromaDB、Redis 的装配带进前端进程。

异常翻译约定（后端状态码 → 前端异常）：
- 连接失败 / 超时 / 503 → BackendUnavailableError（可重试，附带 request_id）
- 404 → SessionNotFoundError（会话过期）
- 409 → SessionClosedError（会话已关闭）
- 422 → InvalidRequestError（参数错误）
- 其他 HTTP 状态 → BackendError
- 响应不符合 Pydantic 契约 → BackendContractError
"""

from __future__ import annotations

from typing import Any, Optional, Type, TypeVar

import json

import httpx
from pydantic import BaseModel, ValidationError

from agent.state import AgentResponse
from core.logger import logger
from memory.session_store import SessionMessage, SessionState

DEFAULT_BASE_URL = "http://127.0.0.1:8000"
# 覆盖后端 LLM 超时 + 重试（LLM_TIME_OUT=30s × MAX_RETRY_TIME=3 轮）
DEFAULT_TIMEOUT_SECONDS = 180.0
HEALTH_TIMEOUT_SECONDS = 3.0

T = TypeVar("T", bound=BaseModel)


class FrontendError(Exception):
    """前端可预期错误的基类。"""


class BackendUnavailableError(FrontendError):
    """后端不可达、超时或依赖不可用（503）。用户可重试。"""

    def __init__(self, message: str, request_id: Optional[str] = None) -> None:
        super().__init__(message)
        self.request_id = request_id


class SessionNotFoundError(FrontendError):
    """会话不存在或已过期，需要重新创建。"""


class SessionClosedError(FrontendError):
    """会话已关闭，不能继续发起对话轮次。"""


class InvalidRequestError(FrontendError):
    """请求参数被后端拒绝（422）。"""


class BackendContractError(FrontendError):
    """后端返回内容不符合前端契约（结构异常）。"""


class BackendError(FrontendError):
    """未归类到其他异常的 HTTP 错误。"""


class _MessagesEnvelope(BaseModel):
    """GET /messages 的响应包装（session_id + messages 列表）。"""

    session_id: str
    messages: list[SessionMessage]


class _ChatResponseEnvelope(BaseModel):
    """POST /chat 的响应包装；result 才是领域契约 AgentResponse。

    后端 ChatResponse = {session_id, turn_index, result: AgentResponse,
    pending_clarification}；直接按 AgentResponse 校验整个响应体会因
    顶层缺 response/query_type 而报契约错。
    """

    session_id: str
    turn_index: int
    result: AgentResponse
    pending_clarification: Optional[str] = None


class ApiClient:
    """/api/v1 契约的同步 HTTP 封装。

    Streamlit 是同步执行模型，这里用同步 httpx.Client；
    transport 参数仅供测试注入 httpx.MockTransport。
    """

    def __init__(
        self,
        base_url: str = DEFAULT_BASE_URL,
        timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
        transport: Optional[httpx.BaseTransport] = None,
    ) -> None:
        self._client = httpx.Client(
            base_url=base_url.rstrip("/"),
            timeout=timeout_seconds,
            transport=transport,
        )

    def close(self) -> None:
        self._client.close()

    # ------------------------------------------------------------ 基础设施

    def _request(
        self,
        method: str,
        path: str,
        *,
        model: Type[T],
        timeout: float = DEFAULT_TIMEOUT_SECONDS,
        json: Optional[dict[str, Any]] = None,
    ) -> T:
        """发请求并把响应反序列化成契约模型；状态码翻译成前端异常。"""

        try:
            response = self._client.request(method, path, json=json, timeout=timeout)
        except (httpx.ConnectError, httpx.TimeoutException) as e:
            raise BackendUnavailableError(
                f"无法连接后端 {self._client.base_url}: {e}"
            ) from e
        except httpx.HTTPError as e:
            raise BackendError(f"HTTP 请求失败: {e}") from e

        return self._parse(response, model)

    def _parse(self, response: httpx.Response, model: Type[T]) -> T:
        """按状态码翻译异常；2xx 才反序列化模型。"""

        if response.status_code == 404:
            raise SessionNotFoundError(_detail(response, "会话不存在或已过期"))
        if response.status_code == 409:
            raise SessionClosedError(_detail(response, "会话已关闭"))
        if response.status_code == 422:
            raise InvalidRequestError(_detail(response, "请求参数无效"))
        if response.status_code == 503:
            raise BackendUnavailableError(
                _detail(response, "后端依赖暂时不可用，请稍后重试"),
                request_id=response.headers.get("X-Request-ID"),
            )
        if response.status_code >= 400:
            raise BackendError(_detail(response, f"后端返回 {response.status_code}"))

        try:
            payload = response.json()
        except ValueError as e:
            raise BackendContractError(
                f"后端返回的不是 JSON: {response.text[:200]}"
            ) from e

        try:
            return model.model_validate(payload)
        except ValidationError as e:
            raise BackendContractError(f"后端返回内容不符合契约: {e}") from e

    # ------------------------------------------------------------ 健康检查

    def health(self) -> dict[str, str]:
        """GET /health；后端未启动或 Redis 不可用时抛 BackendUnavailableError。"""

        try:
            response = self._client.get("/health", timeout=HEALTH_TIMEOUT_SECONDS)
        except (httpx.ConnectError, httpx.TimeoutException) as e:
            raise BackendUnavailableError(
                f"无法连接后端 {self._client.base_url}: {e}"
            ) from e
        except httpx.HTTPError as e:
            raise BackendError(f"HTTP 请求失败: {e}") from e

        if response.status_code >= 400:
            raise BackendUnavailableError(_detail(response, "后端健康检查未通过"))
        try:
            return response.json()
        except ValueError as e:
            raise BackendContractError(
                f"健康检查返回的不是 JSON: {response.text[:200]}"
            ) from e

    # ------------------------------------------------------------ 会话生命周期

    def create_session(self, user_id: Optional[str] = None) -> SessionState:
        """POST /api/v1/sessions；user_id 以服务端首次创建者为准。"""

        payload: dict[str, Any] = {}
        if user_id:
            payload["user_id"] = user_id
        return self._request("POST", "/api/v1/sessions", model=SessionState, json=payload)

    def get_session(self, session_id: str) -> SessionState:
        """GET /api/v1/sessions/{id}；用于刷新恢复与断点续聊。"""

        return self._request("GET", f"/api/v1/sessions/{session_id}", model=SessionState)

    def get_messages(
        self, session_id: str, limit: Optional[int] = None
    ) -> list[SessionMessage]:
        """GET /api/v1/sessions/{id}/messages；历史以服务端为准，前端不缓存副本。"""

        path = f"/api/v1/sessions/{session_id}/messages"
        params = {"limit": limit} if limit else None
        try:
            response = self._client.get(path, params=params)
        except (httpx.ConnectError, httpx.TimeoutException) as e:
            raise BackendUnavailableError(f"无法连接后端: {e}") from e
        except httpx.HTTPError as e:
            raise BackendError(f"HTTP 请求失败: {e}") from e

        return self._parse(response, _MessagesEnvelope).messages

    def close_session(self, session_id: str) -> SessionState:
        """POST /api/v1/sessions/{id}/close；关闭后历史保留、对话返回 409。"""

        return self._request(
            "POST", f"/api/v1/sessions/{session_id}/close", model=SessionState
        )

    def delete_session(self, session_id: str) -> None:
        """DELETE /api/v1/sessions/{id}；返回 204，无响应体。"""

        try:
            response = self._client.delete(
                f"/api/v1/sessions/{session_id}", timeout=DEFAULT_TIMEOUT_SECONDS
            )
        except (httpx.ConnectError, httpx.TimeoutException) as e:
            raise BackendUnavailableError(f"无法连接后端: {e}") from e
        except httpx.HTTPError as e:
            raise BackendError(f"HTTP 请求失败: {e}") from e

        if response.status_code == 404:
            raise SessionNotFoundError("会话不存在或已过期")
        if response.status_code >= 400:
            raise BackendError(_detail(response, f"后端返回 {response.status_code}"))

    # ------------------------------------------------------------ 一轮对话

    def chat(
        self,
        session_id: str,
        query: str,
        user_id: Optional[str] = None,
    ) -> AgentResponse:
        """POST /api/v1/chat；返回本轮 AgentResponse（含引用与处理耗时）。"""

        payload: dict[str, Any] = {"query": query, "session_id": session_id}
        if user_id:
            payload["user_id"] = user_id
        envelope = self._request(
            "POST", "/api/v1/chat", model=_ChatResponseEnvelope, json=payload
        )
        return envelope.result

    def chat_stream(
        self,
        session_id: str,
        query: str,
        user_id: Optional[str] = None,
    ):
        """POST /api/v1/chat/stream（SSE）；逐帧 yield dict（event: meta/answer_delta/done/error）。

        Streamlit 是同步执行模型，这里用同步 httpx 的流式响应 + iter_lines
        解析 SSE；断连/超时按现有异常约定翻译（BackendUnavailableError 可重试）。
        """

        payload: dict[str, Any] = {"query": query, "session_id": session_id}
        if user_id:
            payload["user_id"] = user_id
        try:
            with self._client.stream(
                "POST", "/api/v1/chat/stream", json=payload
            ) as response:
                if response.status_code == 404:
                    raise SessionNotFoundError("会话不存在或已过期")
                if response.status_code == 409:
                    raise SessionClosedError("会话已关闭")
                if response.status_code >= 400:
                    raise BackendError(
                        _detail(response, f"后端返回 {response.status_code}")
                    )
                event_name: Optional[str] = None
                data: dict[str, Any] = {}
                for line in response.iter_lines():
                    if not line:
                        # 空行 = 一帧结束：交付事件名 + 已累积的 data
                        if event_name is not None:
                            yield {"event": event_name, **data}
                            event_name = None
                            data = {}
                        continue
                    if line.startswith("event: "):
                        event_name = line[len("event: "):].strip()
                    elif line.startswith("data: "):
                        try:
                            data = json.loads(line[len("data: "):])
                        except ValueError as e:
                            raise BackendContractError(
                                f"SSE data 行不是 JSON: {line[:120]}"
                            ) from e
                if event_name is not None:
                    yield {"event": event_name, **data}
        except (httpx.ConnectError, httpx.TimeoutException) as e:
            raise BackendUnavailableError(f"无法连接后端 {self._client.base_url}: {e}") from e
        except httpx.HTTPError as e:
            raise BackendError(f"流式 HTTP 请求失败: {e}") from e



def _detail(response: httpx.Response, fallback: str) -> str:
    """提取后端 {"detail": "..."}；取不到时用兜底文案。"""

    try:
        payload = response.json()
    except ValueError:
        return fallback
    if isinstance(payload, dict):
        detail = payload.get("detail")
        if isinstance(detail, str) and detail.strip():
            return detail.strip()
    return fallback


def log_unexpected_error(error: Exception) -> None:
    """兜底记录：前端所有未归类异常都要留下日志，避免错误无痕消失。"""

    logger.exception("前端未预期异常", error=str(error))
