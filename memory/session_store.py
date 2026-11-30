"""会话业务视图（Redis 存储）。

职责边界（阶段5 核心设计）：
- 这里只负责「会话元数据」和「可展示对话流水」，不认识 LangGraph，也不认识 FastAPI；
- 图执行状态（messages / clarified_info / needs_clarification）由 agent/session.py 的
  checkpointer 负责，它是唯一的对话真相源；本模块存的是可展示、可审计的投影副本；
- 只暴露两个 Redis 键：`cs:session:{id}:meta`（字符串/JSON）与
  `cs:session:{id}:messages`（列表/JSON），结构最小、语义清晰。
"""

from datetime import datetime, timezone
from typing import List, Optional, Literal

from pydantic import BaseModel, Field, ValidationError
from redis.asyncio import Redis
from redis.exceptions import RedisError

from core.exceptions import SessionNotFoundError, SessionStoreError
from core.logger import logger

META_KEY = "cs:session:{session_id}:meta"  # 保存一个完整的SessionState JSON
MESSAGES_KEY = "cs:session:{session_id}:messages" # 按时间顺序保存用户和Agent消息

# QueryType = Optional[str]  # "policy" / "manual" / "general"，取值来自 AgentResponse
QueryType = Literal["policy", "manual", "general"] | None # "policy" / "manual" / "general"，取值来自 AgentResponse


def _now_iso() -> str:
    """统一的会话时间戳格式（UTC、秒级），便于跨服务比较。"""

    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class SessionMessage(BaseModel):
    """一条可展示的对话消息。

    `query_type` 只记录在本轮的 assistant 消息上（代表本轮路由结果），
    避免同一条信息在用户消息里重复一份。
    """

    role: str = Field(description="user 或 assistant")
    content: str
    created_at: str
    query_type: QueryType = None


class SessionState(BaseModel):
    # 不是聊天记录，描述一个会话目前处于什么状态
    """会话元数据（业务视图）。"""

    session_id: str
    user_id: Optional[str] = None
    created_at: str
    updated_at: str
    turn_count: int = 0
    last_query_type: QueryType = None
    pending_clarification: Optional[str] = Field(
        default=None, description="上一轮向用户提出的澄清问题；为空表示无待回答问题"
    )
    status: str = Field(default="active", description="active 或 closed")


class AsyncSessionStore:
    """异步 Redis 会话存储。

    只捕获 `redis.RedisError` 并转换成 `SessionStoreError`，让路由层永远看不到 Redis 细节。
    """

    def __init__(self, redis: Redis, ttl_seconds: int = 86400, max_messages: int = 50) -> None:
        self._redis = redis
        self._ttl_seconds = max(1, ttl_seconds)
        # 至少保留一整轮（用户 + 助手各一条）
        self._max_messages = max(2, max_messages)

    # ---------------- 会话生命周期 ----------------

    async def ensure_session(self, session_id: str, user_id: Optional[str] = None) -> SessionState:
        """幂等创建会话：已存在则返回现成对象并续期。

        会话可能被三个入口首次触碰（POST /sessions、旧 /chat、并发首轮请求），
        用 `SET NX` 保证「谁先到谁建」，后到的不会覆盖 created_at。
        """

        key = META_KEY.format(session_id=session_id)
        now = _now_iso()
        fresh = SessionState(session_id=session_id, user_id=user_id, created_at=now, updated_at=now)

        try:
            # nx=True表示key不在时才写入
            # ex表示设置过期时间
            # set 返回True或False
            created = await self._redis.set(key, fresh.model_dump_json(), nx=True, ex=self._ttl_seconds)
            if created:
                return fresh
            # 表示会话已经存在
            raw = await self._redis.get(key)
        except (RedisError, OSError) as e:
            raise SessionStoreError(f"创建会话失败: {session_id}") from e

        if raw is None:
            # 极端竞态：SET NX 之后、GET 之前键过期，直接写入并返回
            await self._save_state(fresh)
            return fresh

        try:
            state = SessionState.model_validate_json(raw)
        except ValidationError as e:
            logger.warning("会话元数据结构异常，按新会话处理", session_id=session_id, error=str(e))
            await self._save_state(fresh)
            return fresh

        # user_id 以首次创建者为准，只允许补齐空值，避免同一会话被不同用户接管
        if state.user_id is None and user_id:
            state.user_id = user_id
        await self._save_state(state)
        return state

    async def get_session(self, session_id: str) -> Optional[SessionState]:
        """读取会话元数据；不存在（或已过期）返回 None。"""

        key = META_KEY.format(session_id=session_id)
        try:
            raw = await self._redis.get(key)
        except (RedisError, OSError) as e:
            raise SessionStoreError(f"读取会话失败: {session_id}") from e

        if raw is None:
            return None
        try:
            return SessionState.model_validate_json(raw)
        except ValidationError as e:
            # 元数据损坏等同于不存在，交由上层决定是否重建（容错策略，也会隐藏数据损坏和真正不存在之间的区别）
            logger.warning("会话元数据无法解析", session_id=session_id, error=str(e))
            return None

    async def close_session(self, session_id: str) -> SessionState:
        """关闭会话：保留历史供查询，但拒绝新的对话轮次。"""

        state = await self.get_session(session_id)
        if state is None:
            raise SessionNotFoundError(session_id)

        state.status = "closed"
        state.pending_clarification = None
        state.updated_at = _now_iso()
        await self._save_state(state)
        return state

    async def delete_session(self, session_id: str) -> None:
        """删除会话元数据与对话流水（checkpoint 由调用方单独清理）。"""

        keys = [
            META_KEY.format(session_id=session_id),
            MESSAGES_KEY.format(session_id=session_id),
        ]
        try:
            await self._redis.delete(*keys)
        except (RedisError, OSError) as e:
            raise SessionStoreError(f"删除会话失败: {session_id}") from e

    # ---------------- 对话流水 ----------------

    async def append_turn(
        self,
        session_id: str,
        user_content: str,
        assistant_content: str,
        query_type: QueryType = None,
    ) -> SessionState:
        """追加一轮对话（用户问题 + 助手回答）。

        一次 pipeline 完成 RPUSH + LTRIM + EXPIRE + 元数据更新，避免「消息进了、计数没进」
        的中间状态；LIST 追加是 O(1)，不要换成整块 JSON 的读-改-写。
        
        将用户问题、Agent回答以及会话统计信息作为一轮对话写入Redis
        """

        meta_key = META_KEY.format(session_id=session_id)
        messages_key = MESSAGES_KEY.format(session_id=session_id)
        now = _now_iso()

        state = await self.get_session(session_id)
        if state is None:
            state = await self.ensure_session(session_id)

        user_message = SessionMessage(role="user", content=user_content, created_at=now)
        assistant_message = SessionMessage(
            role="assistant", content=assistant_content, created_at=now, query_type=query_type
        )

        state.turn_count += 1
        state.updated_at = now
        state.last_query_type = query_type

        try:
            pipe = self._redis.pipeline()
            # 用户消息和助手消息追加到List尾部
            pipe.rpush(
                messages_key,
                user_message.model_dump_json(),
                assistant_message.model_dump_json(),
            )
            # 保留最近N条消息
            pipe.ltrim(messages_key, -self._max_messages, -1)  # 有界内存：只保留最近 N 条
            pipe.expire(messages_key, self._ttl_seconds)
            pipe.set(meta_key, state.model_dump_json(), ex=self._ttl_seconds)
            await pipe.execute()
        except (RedisError, OSError) as e:
            raise SessionStoreError(f"写入会话流水失败: {session_id}") from e

        return state

    async def get_messages(self, session_id: str, limit: Optional[int] = None) -> List[SessionMessage]:
        """读取最近若干条流水（默认上限为构造时的 max_messages）。"""

        messages_key = MESSAGES_KEY.format(session_id=session_id)
        count = self._max_messages if limit is None else max(1, min(limit, self._max_messages))

        try:
            # 使用lrange比整个历史消息取出来再由python截取高效
            raw_items = await self._redis.lrange(messages_key, -count, -1)
        except (RedisError, OSError) as e:
            raise SessionStoreError(f"读取会话流水失败: {session_id}") from e

        messages: List[SessionMessage] = []
        for item in raw_items:
            try:
                messages.append(SessionMessage.model_validate_json(item))
            except ValidationError as e:
                # 单条损坏不应让整个历史不可用
                logger.warning("跳过无法解析的会话消息", session_id=session_id, error=str(e))
        return messages

    # ---------------- 澄清断点 ----------------

    async def set_pending_clarification(self, session_id: str, question: Optional[str]) -> None:
        """镜像「待回答的澄清问题」，仅供前端断点恢复与可观测，不参与图的路由决策。"""

        state = await self.get_session(session_id)
        if state is None:
            raise SessionNotFoundError(session_id)

        state.pending_clarification = question
        state.updated_at = _now_iso()
        await self._save_state(state)

    # ---------------- 内部工具 ----------------

    async def _save_state(self, state: SessionState) -> None:
        """整体覆写元数据（对象小、字段总是一起变，用整块 JSON 最简单）。"""
        # 存储层保持简单，整块SET代价是读、改、写非原子，但是上层每会话一把锁负责

        key = META_KEY.format(session_id=state.session_id)
        try:
            await self._redis.set(key, state.model_dump_json(), ex=self._ttl_seconds)
        # RedisError管协议层错误(超时、断连)
        except (RedisError, OSError) as e:
            raise SessionStoreError(f"写入会话元数据失败: {state.session_id}") from e

    async def healthcheck(self) -> bool:
        """探针用：Redis 是否可用（失败不抛异常，由 /health 汇报）。"""

        try:
            return bool(await self._redis.ping())  # 协议级联通测试，不依赖业务，不会因为健缺失误报“不健康”
        except (RedisError, OSError) as e:
            logger.warning("Redis 健康检查失败", error=str(e))
            return False
