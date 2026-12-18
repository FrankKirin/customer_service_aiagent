"""会话应用服务（用例编排）。

职责：一轮对话 = 确保会话存在 → 串行化 → 跑图 → 写流水 → 同步澄清标记 → 可能触发转人工。
这里不包含任何 HTTP 语义（状态码、请求模型），异常直接上抛由 API 边界翻译，
因此可以脱离 FastAPI 单测（注入 fake store + fake query_handler）。
"""

import asyncio
import time
import uuid
from typing import Awaitable, Callable, Dict, List, Optional

from pydantic import BaseModel, Field

from agent.main_graph import get_main_graph, process_query
from agent.session import build_thread_config
from agent.state import AgentResponse, OrchestratorState

# 流式增量队列的结束哨兵；节点不会产出这个对象
_STREAM_END = object()
from api.webhook_manager import WebhookManager
from core import monitoring
from core.exceptions import SessionClosedError, SessionNotFoundError, SessionStoreError
from core.logger import logger
from memory.session_store import AsyncSessionStore, SessionMessage, SessionState

QueryHandler = Callable[..., Awaitable[AgentResponse]]  # 一个异步函数、接收任意形式参数，最终返回AgentResponse
CheckpointCleaner = Callable[[str], Awaitable[None]]  # 一个异步函数，接收session_id，执行清理操作，不返回业务数据


class ChatTurn(BaseModel):
    """一轮对话的结果（API 层直接包装成 ChatResponse）。"""

    session_id: str
    turn_index: int
    result: AgentResponse
    pending_clarification: Optional[str] = Field(
        default=None, description="本轮产生的待回答澄清问题"
    )


class SessionManager:
    """客服会话用例服务。

    依赖注入（store / query_handler / checkpoint_cleaner / webhook）让单测不必碰真
    LLM、真 Redis；默认值指向真实的图入口。
    """

    def __init__(
        self,
        store: AsyncSessionStore,
        query_handler: QueryHandler = process_query,
        # webhook和checkpointer_cleaner是可选依赖
        webhook: Optional[WebhookManager] = None,
        checkpoint_cleaner: Optional[CheckpointCleaner] = None,
    ) -> None:
        self._store = store
        self._query_handler = query_handler
        self._webhook = webhook
        self._checkpoint_cleaner = checkpoint_cleaner
        self._locks: Dict[str, asyncio.Lock] = {}  # 保存不同会话的异步锁, 一个session_id对应一把锁

    # ---------------- 会话生命周期 ----------------

    async def create_session(self, user_id: Optional[str] = None) -> SessionState:
        """创建会话并返回元数据（session_id 由服务端生成）。"""

        session_id = uuid.uuid4().hex  # 长度32
        return await self._store.ensure_session(session_id, user_id)

    async def get_session(self, session_id: str) -> SessionState:
        """读取会话元数据；不存在时抛 SessionNotFoundError。"""

        state = await self._store.get_session(session_id)
        if state is None:
            # 打错 session_id 是最常见的客户端错误，单独计数便于排查
            monitoring.record_rejection("not_found")
            raise SessionNotFoundError(session_id)
        return state

    async def get_history(self, session_id: str, limit: Optional[int] = None) -> List[SessionMessage]:
        """读取会话流水（会先校验会话存在）。体现业务规则，而不是单纯的数据查询"""

        await self.get_session(session_id)
        return await self._store.get_messages(session_id, limit)

    async def close_session(self, session_id: str) -> SessionState:
        """关闭会话：之后的新对话轮次返回 409。"""

        async with self._session_lock(session_id):
            return await self._store.close_session(session_id)

    async def delete_session(self, session_id: str) -> None:
        """删除会话：业务键 + 图 checkpoint 一起清理，避免同 id 复用时读到旧上下文。"""
        # 删除会话数据时，不仅仅要删除业务数据，还要考虑Agent的内部状态
        # Agent使用了LangGraph Checkpointer

        await self.get_session(session_id)
        async with self._session_lock(session_id):
            await self._store.delete_session(session_id)
            await self._clean_checkpoint(session_id)
        # 锁在删除后即可释放，避免字典随会话数无界增长
        self._locks.pop(session_id, None)

    # ---------------- 一轮对话 ----------------

    # 整个类的核心, 完整体现Service层如何编排AI Agent项目中的一次业务流程
    async def handle_turn(
        self,
        session_id: str,
        query: str,
        user_id: Optional[str] = None,
    ) -> ChatTurn:
        """编排一轮对话。

        同一会话串行执行：LangGraph 的 checkpoint 是按 thread 的读-改-写，
        并发请求交错会丢消息、串味澄清状态；不同会话之间仍然并行。
        
        处理：获取同一session_id的会话锁，ensure_session来获取或者创建会话
             
        """
        # 计时从进入方法开始：包含排队等会话锁的时间，这才是用户的真实等待
        started_at = time.perf_counter()
        # 锁是为了保护一次完整对话轮次的状态读写过程
        async with self._session_lock(session_id):
            state = await self._store.ensure_session(session_id, user_id)
            if state.status == "closed":
                monitoring.record_rejection("closed")
                raise SessionClosedError(session_id)

            turn_index = state.turn_count + 1
            # 图是唯一的对话真相源；这里只负责把它跑起来
            result = await self._query_handler(user_query=query, session_id=session_id)

            pending = result.clarification_question.strip() if result.needs_clarification else None
            try:
                # 写入对话流水和澄清标记, but why？为什么要这样做？
                state = await self._store.append_turn(
                    session_id=session_id,
                    user_content=query,
                    assistant_content=result.response,
                    query_type=result.query_type,
                )
                await self._store.set_pending_clarification(session_id, pending)
            except SessionStoreError as e:
                # 流水是业务视图副本；回答已经生成，落库失败只告警，不回滚、不影响用户
                logger.error("会话流水写入失败", session_id=session_id, error=str(e))

            turn = ChatTurn(
                session_id=session_id,
                turn_index=turn_index,
                result=result,
                pending_clarification=pending,
            )

            if result.should_escalate:
                await self._notify_escalation(session_id, query, result, state.user_id)

            # outcome 用来区分三条主路径：正常回答 / 中途澄清 / 转人工
            if pending:
                outcome = "clarified"
            elif result.should_escalate:
                outcome = "escalated"
            else:
                outcome = "answered"
            monitoring.record_query(result.query_type, outcome, time.perf_counter() - started_at)
            if pending:
                monitoring.record_clarification(result.query_type)

            return turn

    async def handle_stream_turn(
        self,
        session_id: str,
        query: str,
        user_id: Optional[str] = None,
    ):
        """流式编排一轮对话；与 handle_turn 逐行对称，只是「跑图」换成消费 astream。

        yield 帧 dict（event: meta / answer_delta / done）：
        - meta：会话元信息（前端建气泡用）；
        - answer_delta：节点内 writer 推的回答增量（text 为「当前累计文本」）；
        - done：完整 AgentResponse（与 /chat 的 result 同契约），流水已写入。
        会话锁、closed 检查、流水、澄清镜像、转人工、监控全部复用 handle_turn 语义。
        """

        started_at = time.perf_counter()
        async with self._session_lock(session_id):
            state = await self._store.ensure_session(session_id, user_id)
            if state.status == "closed":
                monitoring.record_rejection("closed")
                raise SessionClosedError(session_id)

            turn_index = state.turn_count + 1
            yield {"event": "meta", "session_id": session_id, "turn_index": turn_index}

            # 增量通道：节点经 config 里的队列推 delta，与图执行并发消费。
            # langgraph custom 事件不透传嵌套子图，故用队列而非 writer 事件。
            queue: asyncio.Queue = asyncio.Queue()
            stream_config = build_thread_config(session_id)
            stream_config.setdefault("configurable", {})["delta_queue"] = queue
            outcome: dict[str, Any] = {}

            async def _run_graph() -> None:
                try:
                    # stream_mode="values"（字符串）直接吐 state 值，不带 (mode, payload) 元组
                    async for payload in get_main_graph().astream(
                        {"user_query": query.strip()},
                        stream_config,
                        stream_mode="values",
                    ):
                        # 每个节点结束都会推一次，取最后一次作为终态
                        outcome["state"] = payload
                except Exception as e:  # 图异常也要收尾，让外层发 error 帧或兜底
                    outcome["error"] = e
                finally:
                    await queue.put(_STREAM_END)

            graph_task = asyncio.create_task(_run_graph())
            try:
                while True:
                    item = await queue.get()
                    if item is _STREAM_END:
                        break
                    text = item.get("text") if isinstance(item, dict) else None
                    if text:
                        yield {"event": "answer_delta", "text": text}
            finally:
                if not graph_task.done():
                    graph_task.cancel()

            if "error" in outcome:
                raise outcome["error"]
            final_payload = outcome.get("state")
            if final_payload is None:
                raise SessionStoreError("流式对话未产生终态，请稍后重试")
            final_state = OrchestratorState.model_validate(final_payload)

            result = AgentResponse(
                response=final_state.final_answer,
                query_type=final_state.query_type,
                source_citations=final_state.source_citations,
                should_escalate=final_state.should_escalate,
                needs_clarification=final_state.needs_clarification,
                clarification_question=final_state.clarification_question,
                processing_time_ms=round((time.perf_counter() - started_at) * 1000, 2),
            )

            pending = result.clarification_question.strip() if result.needs_clarification else None
            try:
                await self._store.append_turn(
                    session_id=session_id,
                    user_content=query,
                    assistant_content=result.response,
                    query_type=result.query_type,
                )
                await self._store.set_pending_clarification(session_id, pending)
            except SessionStoreError as e:
                # 与 handle_turn 一致：回答已生成，落库失败只告警，不影响用户
                logger.error("会话流水写入失败", session_id=session_id, error=str(e))

            if result.should_escalate:
                await self._notify_escalation(session_id, query, result, state.user_id)

            outcome = "clarified" if pending else ("escalated" if result.should_escalate else "answered")
            monitoring.record_query(result.query_type, outcome, time.perf_counter() - started_at)
            if pending:
                monitoring.record_clarification(result.query_type)

            yield {"event": "done", "result": result}

    # ---------------- 内部工具 ----------------

    async def _notify_escalation(
        self,
        session_id: str,
        query: str,
        result: AgentResponse,
        user_id: Optional[str],
    ) -> None:
        """转人工是旁路副作用：投递结果只进指标，不影响已经生成的回答。"""

        if self._webhook is None or not self._webhook.enabled:
            monitoring.record_escalation("disabled")
            return
        delivered = await self._webhook.notify_escalation(
            session_id=session_id,
            question=query,
            answer=result.response,
            user_id=user_id,
        )
        monitoring.record_escalation("delivered" if delivered else "failed")

    def _session_lock(self, session_id: str) -> asyncio.Lock:
        """同一 session_id 的进程内互斥锁。

        注意：`asyncio.Lock` 只在单进程内有效；多 worker 部署前必须升级为
        Redis 分布式锁（阶段7 的已知升级点），否则并发保护会失效。
        """

        lock = self._locks.get(session_id)
        if lock is None:
            lock = asyncio.Lock()
            self._locks[session_id] = lock
        return lock

    async def _clean_checkpoint(self, session_id: str) -> None:
        """清理图 checkpoint；失败只告警（业务数据已删除，残留会由 TTL 兜底）。"""

        if self._checkpoint_cleaner is None:
            return
        try:
            await self._checkpoint_cleaner(session_id)
        except Exception as e:  # 兜底：checkpoint 清理失败不应让删除接口失败
            logger.warning("会话 checkpoint 清理失败", session_id=session_id, error=str(e))
