"""日志配置单测：JSON 形态、级别过滤、request_id 上下文贯穿。"""

import json

from core.logger import (
    bind_request_context,
    clear_request_context,
    configure_logging,
    logger,
)


def _json_lines(output: str) -> list[dict]:
    """从输出里挑出 JSON 事件行（console 形态会掺入非 JSON 内容）。"""

    return [json.loads(line) for line in output.splitlines() if line.startswith("{")]


def test_json_format_outputs_event_fields(capsys):
    configure_logging(log_level="INFO", log_format="json")
    try:
        logger.info("会话已创建", session_id="s-1")
    finally:
        configure_logging()

    payload = _json_lines(capsys.readouterr().out)[-1]
    assert payload["event"] == "会话已创建"
    assert payload["level"] == "info"
    assert payload["session_id"] == "s-1"


def test_request_id_is_attached_inside_context(capsys):
    configure_logging(log_level="INFO", log_format="json")
    try:
        bind_request_context("req-1")
        logger.info("第一轮")
        clear_request_context()
        logger.info("第二轮")
    finally:
        configure_logging()

    first, second = _json_lines(capsys.readouterr().out)[-2:]
    assert first["request_id"] == "req-1"
    # 清理后不得把上一条请求的 request_id 带到下一条
    assert "request_id" not in second


def test_log_level_filters_lower_levels(capsys):
    configure_logging(log_level="WARNING", log_format="json")
    try:
        logger.info("不该出现")
        logger.warning("应该出现")
    finally:
        configure_logging()

    events = [item["event"] for item in _json_lines(capsys.readouterr().out)]
    assert "不该出现" not in events
    assert "应该出现" in events


def test_unknown_level_falls_back_to_info(capsys):
    configure_logging(log_level="NOT-A-LEVEL", log_format="json")
    try:
        logger.info("兜底级别生效")
    finally:
        configure_logging()

    assert _json_lines(capsys.readouterr().out)[-1]["event"] == "兜底级别生效"
