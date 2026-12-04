"""结构化日志配置。

- 开发默认彩色 console，生产可用 `LOG_FORMAT=json` 输出单行 JSON 便于日志平台采集；
- `logger` 保持模块级导出，业务代码的 `from core.logger import logger` 零改动；
- 模块导入时给出一份可用配置（脚本/测试无需显式初始化），进程启动时再由
  `main.lifespan` 按 settings 覆盖。
"""

import logging

import structlog

DEFAULT_LOG_LEVEL = "INFO"
DEFAULT_LOG_FORMAT = "console"

# structlog 的过滤级别用标准库 logging 的数值表示
_LOG_LEVELS = {
    "CRITICAL": logging.CRITICAL,
    "ERROR": logging.ERROR,
    "WARNING": logging.WARNING,
    "WARN": logging.WARNING,
    "INFO": logging.INFO,
    "DEBUG": logging.DEBUG,
}


def _resolve_level(log_level: str) -> int:
    """把配置里的级别名转成 logging 数值；无法识别时回落到 INFO。"""

    return _LOG_LEVELS.get((log_level or DEFAULT_LOG_LEVEL).upper(), logging.INFO)


def configure_logging(
    log_level: str = DEFAULT_LOG_LEVEL,
    log_format: str = DEFAULT_LOG_FORMAT,
) -> None:
    """按级别与输出形态重建 structlog 配置（进程启动时调用一次）。

    渲染器必须放在 processor 链最后；`merge_contextvars` 放最前，保证
    `bind_request_context()` 绑定的 request_id 出现在每一条日志里。
    """

    shared_processors = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.format_exc_info,
        structlog.processors.TimeStamper(fmt="%Y-%m-%d %H:%M:%S", utc=False),
        structlog.processors.StackInfoRenderer(),
    ]
    renderer = (
        structlog.processors.JSONRenderer(ensure_ascii=False)
        if (log_format or DEFAULT_LOG_FORMAT).lower() == "json"
        else structlog.dev.ConsoleRenderer(colors=True)
    )
    structlog.configure(
        processors=[*shared_processors, renderer],
        # 没有 wrapper_class 时级别过滤不生效，DEBUG 也会打出来
        wrapper_class=structlog.make_filtering_bound_logger(_resolve_level(log_level)),
    )


def bind_request_context(request_id: str, session_id: str | None = None) -> None:
    """把本次请求的标识绑定到 contextvars，后续日志自动携带。"""

    context = {"request_id": request_id}
    if session_id:
        context["session_id"] = session_id
    structlog.contextvars.bind_contextvars(**context)


def clear_request_context() -> None:
    """请求结束后清理上下文，避免 request_id 串到下一条请求。"""

    structlog.contextvars.clear_contextvars()


configure_logging()
logger = structlog.get_logger()


