"""通用问答节点。"""

import openai
from langchain_core.messages import HumanMessage, SystemMessage

from core.logger import logger
from ..utils.stream_text import get_answer_writer
from llm.base_llm import llm

from ..prompts.general_prompt import GENERAL_SYSTEM_PROMPT
from ..state import OrchestratorState


async def general_node(state: OrchestratorState) -> dict:
    """处理与售后政策、说明书都无关的普通问题。"""

    if not state.user_query.strip():
        raise ValueError("用户问题不能为空")

    # 流式展示：astream 逐段推纯文本 delta；非流式上下文（writer=None）自动跳过。
    writer = get_answer_writer()
    buffer = ""
    try:
        async for chunk in llm.astream(
            [
                SystemMessage(content=GENERAL_SYSTEM_PROMPT),
                HumanMessage(content=state.user_query),
            ]
        ):
            content = chunk.content if isinstance(chunk.content, str) else ""
            buffer += content
            if writer is not None and content:
                writer({"type": "answer_delta", "text": buffer})
        if not buffer.strip():
            raise ValueError("通用回答模型返回内容为空")
    except (openai.APIError, ValueError) as e:
        logger.error("通用回答失败", query=state.user_query, error=str(e))
        return {
            "final_answer": "抱歉，回答服务暂时不可用，请稍后重试。",
            "query_type": "general",
            "source_citations": [],
            "needs_clarification": False,
            "clarification_question": "",
            "should_escalate": True,
        }

    return {
        "final_answer": buffer.strip(),
        "query_type": "general",
        "source_citations": [],
        "needs_clarification": False,
        "clarification_question": "",
        "should_escalate": False,
    }
