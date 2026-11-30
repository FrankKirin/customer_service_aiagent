"""客服会话 RESTful API（阶段5）。

资源用 REST（/sessions），对话用 action（/chat）：
- 会话是资源：POST/GET/DELETE 语义天然对齐；
- 对话是对会话施加的动作，客户端只需要记住一个 session_id（无状态客户端 + 有状态会话）；
- 澄清不设专门端点：它就是「同一 session_id 的下一句话」，图里的 prepare_turn 会把
  上一轮的 needs_clarification 带上，业务层只把 pending_clarification 镜像出来供前端恢复现场。

本模块只做 HTTP 契约（校验/序列化/依赖获取），异常由 main.py 的全局处理器统一翻译。
"""

from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel, Field

from agent.state import AgentResponse
from api.session_manager import SessionManager
from memory.session_store import SessionMessage, SessionState

router = APIRouter(prefix="/api/v1", tags=["客服会话"])


class CreateSessionRequest(BaseModel):
    """创建会话请求。"""

    user_id: Optional[str] = Field(default=None, description="用户ID，用于会话归属与审计")


class ChatRequest(BaseModel):
    """一轮对话请求。"""

    query: str = Field(min_length=1, description="用户问题")
    session_id: str = Field(min_length=1, description="会话ID，多轮对话必须复用同一ID")
    user_id: Optional[str] = Field(default=None, description="用户ID")


class ChatResponse(BaseModel):
    """一轮对话响应：传输契约与领域契约（AgentResponse）分离。"""

    session_id: str
    turn_index: int = Field(description="本会话内的轮次序号，从 1 开始")
    result: AgentResponse
    pending_clarification: Optional[str] = Field(
        default=None, description="本轮提出的澄清问题；为空表示无待回答问题"
    )


class HistoryResponse(BaseModel):
    """会话流水响应。"""

    session_id: str
    messages: List[SessionMessage]


def _get_manager(request: Request) -> SessionManager:
    """从应用状态取会话服务；未装配说明服务没启动完成。"""

    # 从state获取"session_manager"属性，没有就返回None
    manager = getattr(request.app.state, "session_manager", None)
    if manager is None:
        raise HTTPException(status_code=503, detail="会话服务尚未初始化，请稍后重试")
    return manager


@router.post("/sessions", response_model=SessionState, status_code=201)
async def create_session(request: Request, payload: Optional[CreateSessionRequest] = None) -> SessionState:
    """创建会话。"""

    manager = _get_manager(request)
    return await manager.create_session(payload.user_id if payload else None)


@router.get("/sessions/{session_id}", response_model=SessionState)
async def get_session(request: Request, session_id: str) -> SessionState:
    """查询会话元数据（含 pending_clarification，便于前端断点恢复）。"""

    manager = _get_manager(request)
    return await manager.get_session(session_id)


@router.get("/sessions/{session_id}/messages", response_model=HistoryResponse)
async def get_session_messages(
    request: Request,
    session_id: str,
    limit: Optional[int] = Query(default=None, ge=1, le=200, description="返回最近多少条流水"),
) -> HistoryResponse:
    """查询会话对话流水。"""

    manager = _get_manager(request)
    messages = await manager.get_history(session_id, limit)
    return HistoryResponse(session_id=session_id, messages=messages)


@router.post("/sessions/{session_id}/close", response_model=SessionState)
async def close_session(request: Request, session_id: str) -> SessionState:
    """结束会话：保留历史，但拒绝新的对话轮次（后续对话返回 409）。"""

    manager = _get_manager(request)
    return await manager.close_session(session_id)


@router.delete("/sessions/{session_id}", status_code=204)
async def delete_session(request: Request, session_id: str) -> None:
    """删除会话（业务流水 + 图 checkpoint 一并清理）。"""

    manager = _get_manager(request)
    await manager.delete_session(session_id)


@router.post("/chat", response_model=ChatResponse)
async def chat(request: Request, payload: ChatRequest) -> ChatResponse:
    """处理一轮对话。

    会话必须已通过 POST /sessions 创建（不存在返回 404），
    并且会写会话流水、同步澄清标记、按需触发转人工通知。
    """

    manager = _get_manager(request)
    # 显式校验会话存在：避免打错的 session_id 被静默创建成一个新会话
    await manager.get_session(payload.session_id)

    turn = await manager.handle_turn(payload.session_id, payload.query, payload.user_id)
    return ChatResponse(
        session_id=turn.session_id,
        turn_index=turn.turn_index,
        result=turn.result,
        pending_clarification=turn.pending_clarification,
    )
