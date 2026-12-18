"""父图与领域子图之间的契约适配节点。

父图不共享子图 State。wrapper 负责：
1. 用父图字段构建子图输入契约 `{user_query, context_query}`；
2. 调用子图；
3. 只把输出契约字段写回父图，并落实澄清/转人工不变量。
"""

from typing import Any, Dict, Mapping

from pydantic import ValidationError

from core.logger import logger
from langgraph.config import get_config

from ..state import Citation, OrchestratorState
from ..utils.context import build_contextual_query
from ..utils.response_text import append_support_phone

DEFAULT_FALLBACK_ANSWER = "抱歉，当前没有生成有效回答，请稍后重试或联系人工客服。"


def build_subgraph_input(state: OrchestratorState) -> Dict[str, str]:
    """构建两个子图共用的输入契约。"""

    user_query = state.user_query.strip()
    context_query = build_contextual_query(
        user_query=user_query,
        messages=state.messages,
        clarified_info=state.clarified_info,
    )
    return {
        "user_query": user_query,
        "context_query": context_query or user_query,
    }


def _read_output(result: Any, key: str) -> Any:
    if isinstance(result, Mapping):
        return result.get(key)
    return getattr(result, key, None)


def _text_output(result: Any, key: str) -> str:
    value = _read_output(result, key)
    return value.strip() if isinstance(value, str) else ""


def _coerce_citations(result: Any) -> list[Citation]:
    raw_citations = _read_output(result, "source_citations")
    if not isinstance(raw_citations, list):
        return []

    citations: list[Citation] = []
    for item in raw_citations:
        if isinstance(item, Citation):
            citations.append(item)
            continue
        if not isinstance(item, dict):
            logger.warning("忽略无法识别的子图引用", item_type=type(item).__name__)
            continue
        try:
            citations.append(Citation.model_validate(item))
        except ValidationError as e:
            logger.warning("忽略结构不合法的子图引用", error=str(e))
    return citations


def translate_subgraph_output(result: Any, state: OrchestratorState) -> Dict[str, Any]:
    """把子图输出契约转换成父图更新，保证输出不变量。

    子图的缺失槽位（missing_slots）并入父图 missing_info，打通 slot 通路：
    澄清问句由 clarification_node 按 FIELD_PROMPTS 模板生成，缺失字段
    跨轮累积到 clarified_info，模型不再直传自由文本问句。
    """

    final_answer = _text_output(result, "final_answer")
    needs_clarification = bool(_read_output(result, "needs_clarification"))
    should_escalate = bool(_read_output(result, "should_escalate"))
    source_citations = _coerce_citations(result)

    # 子图枚举并入父图 slot 通路（唯一需要 state 参数的根源）
    missing_slots = list(_read_output(result, "missing_slots") or [])
    missing_info = list(state.missing_info) + missing_slots

    if needs_clarification:
        # 澄清优先于转人工：澄清轮不展示引用，也不宣称已经转人工。
        should_escalate = False
        source_citations = []
    elif not final_answer:
        final_answer = append_support_phone(DEFAULT_FALLBACK_ANSWER)
        should_escalate = True

    return {
        "final_answer": final_answer,
        "source_citations": source_citations,
        "should_escalate": should_escalate,
        "needs_clarification": needs_clarification,
        # 问句由 clarification_node 从 missing_info 模板生成，子图不再直传
        "clarification_question": "",
        "missing_info": missing_info,
    }


def _build_wrapper_node(graph: Any, node_name: str):
    """
        工厂函数，创建异步包装节点，作为父图和子图之间的适配器
        输入：子图，节点名
        处理：调用子图跑出结果，更新到父图
        输出：返回一个dict
    """
    async def wrapper_node(state: OrchestratorState) -> dict:
        # 子图的ainvoke方法异步，包装器必须是异步才能使用await
        # 透传父图 config：父图 astream 流式时，子图才能通过
        # get_answer_writer() 拿到同一个 writer 推送增量事件。
        result = await graph.ainvoke(build_subgraph_input(state), config=get_config())
        update = translate_subgraph_output(result, state)  # 子图结果更新到父图状态
        logger.info(
            "子图执行完成",
            node=node_name,
            query_type=state.query_type,
            needs_clarification=update["needs_clarification"],
            should_escalate=update["should_escalate"],
            citation_count=len(update["source_citations"]),
        )
        return update

    return wrapper_node


def build_policy_wrapper_node(policy_graph: Any):
    """创建政策子图 wrapper 节点。"""

    return _build_wrapper_node(policy_graph, "policy_agent")


def build_manual_wrapper_node(manual_graph: Any):
    """创建说明书子图 wrapper 节点。"""

    return _build_wrapper_node(manual_graph, "manual_agent")
