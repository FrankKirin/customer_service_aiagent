"""FastAPI 应用入口。

阶段5 起进程生命周期里装配三件事：
1. Redis 客户端（会话视图存储）；
2. Redis checkpoint saver（图状态持久化，重启可续聊）；
3. SessionManager / WebhookManager（用例编排与旁路通知）。

阶段6 起补两件运维能力：
- 请求级可观测性中间件：X-Request-ID 贯穿日志、HTTP 指标写入 Prometheus；
- /metrics 抓取端点（METRICS_ENABLED=False 时按资源不存在处理）。

异常处理集中在这里做「领域异常 → HTTP 状态码」翻译，路由函数不重复写映射：
- SessionNotFoundError → 404
- SessionClosedError → 409（对已关闭会话发消息是状态冲突，不是请求格式错）
- SessionStoreError / openai.APIError → 503（依赖不可用，语义上可重试）
- ValueError → 422
- 其他 → 500 并记录异常堆栈（关掉「裸 500 无日志」的口子）
"""

import time
import uuid
from contextlib import asynccontextmanager

import openai
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, Response

from agent.main_graph import get_main_graph
from agent.session import close_checkpointer, init_checkpointer
from api.customer_service_router import router as customer_service_router
from api.session_manager import SessionManager
from api.webhook_manager import WebhookManager
from core import monitoring
from core.cache import close_redis_client, create_redis_client
from core.exceptions import (
    SessionClosedError,
    SessionNotFoundError,
    SessionStoreError,
)
from core.logger import (
    bind_request_context,
    clear_request_context,
    configure_logging,
    logger,
)
from memory.session_store import AsyncSessionStore
from settings import get_settings

METRICS_PATH = "/metrics"
HEALTH_PATH = "/health"
# 探针与指标端点自身不计入 HTTP 指标，避免抓取频率污染业务曲线
EXCLUDED_METRIC_PATHS = frozenset({METRICS_PATH, HEALTH_PATH})


@asynccontextmanager
async def lifespan(app: FastAPI):
    # FastAPI提供的一个异步上下文管理器，把启动前要做的事和关闭前要做的事写在一个函数里
    """进程启动时装配依赖，退出时按相反顺序释放。
    """

    settings = get_settings()
    # 日志形态在这里定型：开发 console、生产 json
    configure_logging(settings.LOG_LEVEL, settings.LOG_FORMAT)
    redis_client = await create_redis_client(
        settings.REDIS_URL, 
        settings.REDIS_PASSWORD,
        settings.REDIS_CA_CERT,
    )
    webhook_manager = WebhookManager(
        url=settings.WEBHOOK_ESCALATION_URL,
        secret=settings.WEBHOOK_SECRET,
        timeout_seconds=settings.WEBHOOK_TIMEOUT_SECONDS,
    )
    try:
        checkpointer = await init_checkpointer(settings)
        # 清掉可能存在的内存 saver 编译缓存，确保图使用 Redis checkpoint
        get_main_graph.cache_clear()
        store = AsyncSessionStore(
            redis_client,
            ttl_seconds=settings.SESSION_TTL_SECONDS,
            max_messages=settings.SESSION_MAX_MESSAGES,
        )

        app.state.graph = get_main_graph()
        app.state.session_store = store
        app.state.webhook_manager = webhook_manager
        app.state.session_manager = SessionManager(
            store,
            webhook=webhook_manager,
            checkpoint_cleaner=checkpointer.adelete_thread,
        )
        logger.info("客服服务启动完成", llm_model=settings.LLM_MODEL)
        # yield前代码在应用接收请求前执行一次
        # yield后代码在停止接收请求后执行一次
        yield
    finally:
        await webhook_manager.close()
        await close_checkpointer()
        await close_redis_client(redis_client)
        logger.info("客服服务已关闭")


app = FastAPI(title="韩电售后AI客服", lifespan=lifespan)
app.include_router(customer_service_router)


@app.middleware("http")
async def request_observability(request: Request, call_next):
    """给每个请求一个 request_id，并记录 HTTP 指标。

    status_code 默认 500：下游抛未捕获异常时 `call_next` 会 re-raise，
    finally 里仍能记到真实结果，不会漏掉失败请求。
    """

    request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex
    # 存到 state：未捕获异常时中间件会把异常 re-raise 出去，全局 handler 需要
    # 这个 id 才能回写响应头（contextvars 在中间件 finally 里已被清理）
    request.state.request_id = request_id
    bind_request_context(request_id)
    started_at = time.perf_counter()
    status_code = 500
    try:
        response = await call_next(request)
        status_code = response.status_code
        response.headers["X-Request-ID"] = request_id
        return response
    finally:
        # 用路由模板而不是真实路径做 label，避免 /sessions/{uuid} 撑爆基数
        if request.url.path not in EXCLUDED_METRIC_PATHS:
            monitoring.record_http_request(
                method=request.method,
                path=monitoring.route_path(request.scope),
                status_code=status_code,
                duration_seconds=time.perf_counter() - started_at,
            )
        clear_request_context()


@app.exception_handler(SessionNotFoundError)
async def _handle_session_not_found(request: Request, exc: SessionNotFoundError) -> JSONResponse:
    logger.warning("会话不存在", path=request.url.path, error=str(exc))
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.exception_handler(SessionClosedError)
async def _handle_session_closed(request: Request, exc: SessionClosedError) -> JSONResponse:
    logger.warning("会话已结束", path=request.url.path, error=str(exc))
    # 会话不存在，操作存在状态冲突
    return JSONResponse(status_code=409, content={"detail": str(exc)})


@app.exception_handler(SessionStoreError)
async def _handle_session_store_error(request: Request, exc: SessionStoreError) -> JSONResponse:
    logger.error("会话存储不可用", path=request.url.path, error=str(exc))
    return JSONResponse(status_code=503, content={"detail": "会话存储暂时不可用，请稍后重试"})


@app.exception_handler(openai.APIError)
async def _handle_llm_error(request: Request, exc: openai.APIError) -> JSONResponse:
    logger.error("模型服务调用失败", path=request.url.path, error=str(exc))
    return JSONResponse(status_code=503, content={"detail": "模型服务暂时不可用，请稍后重试"})


@app.exception_handler(ValueError)
async def _handle_value_error(request: Request, exc: ValueError) -> JSONResponse:
    logger.warning("请求参数无效", path=request.url.path, error=str(exc))
    return JSONResponse(status_code=422, content={"detail": str(exc)})


@app.exception_handler(Exception)
async def _handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    # 兜底：任何漏网异常都要留下堆栈，不能变成无日志的裸 500
    request_id = getattr(request.state, "request_id", None)
    logger.exception("未捕获异常", path=request.url.path, request_id=request_id)
    # 5xx 最需要 request_id：显式回写，方便客户端报障时直接定位链路
    headers = {"X-Request-ID": request_id} if request_id else None
    return JSONResponse(
        status_code=500,
        content={"detail": "服务内部错误，请稍后重试"},
        headers=headers,
    )


@app.get("/")
def root():
    return {"message": "韩电售后客服API已启动，请访问/docs查看文档"}


@app.get("/health")
async def health(request: Request) -> dict:
    """探针：汇报 Redis 与主图是否就绪。"""

    store = getattr(request.app.state, "session_store", None)
    redis_ok = await store.healthcheck() if store is not None else False
    graph_ready = getattr(request.app.state, "graph", None) is not None
    return {
        "status": "ok" if redis_ok and graph_ready else "degraded",
        "redis": "ok" if redis_ok else "unavailable",
        "graph": "ready" if graph_ready else "missing",
    }


@app.get(METRICS_PATH, include_in_schema=False)
async def metrics() -> Response:
    """Prometheus 抓取端点；关闭开关时按资源不存在处理（不暴露任何指标）。"""

    if not get_settings().METRICS_ENABLED:
        raise HTTPException(status_code=404, detail="指标端点已关闭")
    content, media_type = monitoring.render_metrics()
    return Response(content=content, media_type=media_type)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
