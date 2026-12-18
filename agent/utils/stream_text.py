"""流式回答的 best-effort 增量文本提取。

子图的结构化输出（PolicyAnswer/ManualAnswer）经 json_llm 一次调用生成，
SSE 流式场景下 buffer 是 JSON 原文的增量拼接。answer_delta 只服务「展示」：
从 buffer 里尽力提取指定字段的文本前缀，提取失败就静默跳过，最坏退化为整段渲染。
正确性始终由 done 帧的完整 JSON 解析保证，与本模块无关。
"""

from __future__ import annotations

import json
import re

from langgraph.config import get_config


def get_answer_writer():
    """获取当前流式展示通道；非流式上下文（ainvoke/评测/单测）返回 None。

    流式对话时 handle_stream_turn 把 asyncio.Queue 放进 thread config，
    节点经 get_config() 取出后 put_nowait 增量；队列消费者与图执行并发
    消费，边生成边推送给前端。langgraph 的 custom 事件不透传嵌套子图
    （实测顶层节点可冒泡、子图 ainvoke 内被丢弃），故不用 get_stream_writer。
    """

    try:
        config = get_config()
        queue = (config.get("configurable") or {}).get("delta_queue")
    except (RuntimeError, KeyError, AttributeError):
        return None
    if queue is None:
        return None

    def _writer(payload: dict) -> None:
        try:
            queue.put_nowait(payload)
        except Exception:  # 展示通道：队列满等异常不影响回答正确性
            pass

    return _writer


def extract_answer_delta(buffer: str, field: str = "answer") -> str | None:
    """从 JSON 缓冲里提取指定字段文本的可展示前缀。

    - buffer 已能被 json.loads 完整解析：返回 None（文本已完整，交给 done 帧渲染）。
    - 否则截取 "<field>": "..." 的前缀，反转义已出现的转义序列；
      截取不到该字段（如模型还在输出前面的字段）时返回 None。
    """

    text = (buffer or "").strip()
    if not text:
        return None

    try:
        json.loads(text)
    except json.JSONDecodeError:
        pass
    else:
        # 完整 JSON：增量阶段结束，done 帧会渲染最终文本
        return None

    field_pattern = rf'"{field}"\s*:\s*"((?:[^"\\]|\\.)*)"?'
    match = re.search(field_pattern, text)
    if match is None:
        return None

    raw = match.group(1)
    # 反转义顺序：先 \\ 再 \"（避免把 \" 中的 \ 提前吃掉）；仅用于展示，边缘情况容忍
    return raw.replace("\\\\", "\x00").replace('\\"', '"').replace("\x00", "\\")
