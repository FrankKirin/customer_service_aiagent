"""说明书问答子图。

流程：检索真实说明书 -> 结构化生成步骤 -> 从原文抽取安全提示。
不编造故障原因、零件名称、维修参数或安全提示。
"""

from typing import List, Literal, Optional, Sequence

import json

import chromadb
import openai
from langchain_core.documents import Document
from pydantic import BaseModel, Field, ValidationError, field_validator

from core.logger import logger
from langgraph.graph import END, START, StateGraph
from llm.base_llm import json_llm

from ..prompts.manual_prompt import MANUAL_PROMPT_TEMPLATE
from ..routing_rules import extract_slots
from ..state import ManualAgentState
from ..tools.clarification_tool import SLOT_KEYS
from ..tools.manual_retriever import ManualRetrieverTool
from ..utils.documents import (
    build_citations,
    documents_to_prompt_context,
    normalize_documents,
)
from ..utils.json_parser import parse_json_model
from ..utils.response_text import append_support_phone
from ..utils.stream_text import extract_answer_delta, get_answer_writer
from ..utils.safety import extract_safety_warnings

MANUAL_TOP_K = 8
NO_MANUAL_DOCUMENTS_ANSWER = (
    "抱歉，当前说明书知识库没有检索到足够依据，暂时无法确认具体操作步骤。"
    "请补充产品型号、故障现象或页码，或联系人工客服进一步核实。"
)

IssueType = Literal["operation", "maintenance", "troubleshooting"]


class ManualAnswer(BaseModel):
    """说明书问答模型的结构化输出。"""

    issue_summary: str
    steps: List[str] = Field(default_factory=list)
    used_sources: List[str] = Field(default_factory=list)
    insufficient_info: bool = False
    requires_expert: bool = False
    complexity_level: Literal["low", "medium", "high"] = "low"
    tools_needed: List[str] = Field(default_factory=list)
    # 缺失的用户信息槽位（枚举值来自 SLOT_KEYS 注册表）；资料未覆盖时为空列表
    missing_slots: List[str] = Field(default_factory=list)

    @field_validator("missing_slots")
    @classmethod
    def _check_slots(cls, value: List[str]) -> List[str]:
        invalid = [slot for slot in value if slot not in SLOT_KEYS]
        if invalid:
            raise ValueError(f"未知槽位: {invalid}，可选: {list(SLOT_KEYS)}")
        return value


def _subgraph_query(state: ManualAgentState) -> str:
    """父图已经构建好上下文，子图只做一次兜底。"""

    return state.context_query.strip() or state.user_query.strip()


def _resolve_issue_type(state: ManualAgentState) -> Optional[IssueType]:
    """从当前问题和上下文中提取明确出现的问题类型。

    只使用用户真实表达的关键词，不根据产品常识推断。
    """

    slots = extract_slots(_subgraph_query(state), {})
    issue_type = slots.get("issue_type")
    if issue_type in ("operation", "maintenance", "troubleshooting"):
        return issue_type
    return None


def _no_manual_documents_response() -> dict:
    return {
        "final_answer": append_support_phone(NO_MANUAL_DOCUMENTS_ANSWER),
        "source_citations": [],
        "should_escalate": True,
        "needs_clarification": False,
        "clarification_question": "",
        "steps": [],
        "safety_warnings": [],
        "requires_expert": False,
        "complexity_level": "low",
    }


async def manual_retrieve_node(state: ManualAgentState) -> dict:
    """从真实说明书知识库检索，并把 issue_type 作为元数据过滤条件。"""

    query = _subgraph_query(state)
    issue_type = _resolve_issue_type(state)
    try:
        documents = await ManualRetrieverTool.ainvoke(
            {
                "query": query,
                "issue_type": issue_type,
                "top_k": MANUAL_TOP_K,
            }
        )
    except (chromadb.errors.ChromaError, openai.APIError, ValueError) as e:
        logger.error("说明书检索失败", query=query, error=str(e))
        return {
            "final_answer": append_support_phone(
                "抱歉，说明书检索服务暂时不可用，请稍后重试或联系人工客服。"
            ),
            "source_citations": [],
            "should_escalate": True,
            "needs_clarification": False,
            "clarification_question": "",
            "issue_type": issue_type,
            "steps": [],
            "safety_warnings": [],
        }

    documents = normalize_documents(documents)
    if not documents:
        return {
            **_no_manual_documents_response(),
            "issue_type": issue_type,
        }

    safety_warnings = extract_safety_warnings(documents)
    return {
        "documents": documents,
        "source_citations": [],
        "should_escalate": False,
        "needs_clarification": False,
        "clarification_question": "",
        "issue_type": issue_type,
        "steps": [],
        "safety_warnings": safety_warnings,
        "requires_expert": False,
        "complexity_level": "low",
    }


def _filter_tools_by_documents(
    tools: Sequence[str], documents: List[Document]
) -> List[str]:
    """只保留说明书原文中明确出现的工具。"""

    document_text = "\n".join(document.page_content for document in documents)
    filtered: List[str] = []
    for tool in tools:
        candidate = tool.strip()
        if not candidate or candidate in filtered:
            continue
        if candidate in document_text:
            filtered.append(candidate)
    return filtered


def _format_manual_response(
    summary: str,
    steps: List[str],
    tools_needed: List[str],
    safety_warnings: List[str],
) -> str:
    """把结构化结果组织成用户可读的回答。"""

    parts: List[str] = []
    if summary:
        parts.append(summary)

    if steps:
        step_lines = [f"{index}. {step}" for index, step in enumerate(steps, start=1)]
        parts.append("操作步骤：\n" + "\n".join(step_lines))

    if tools_needed:
        parts.append("所需工具：" + "、".join(tools_needed))

    if safety_warnings:
        warning_lines = [f"- {warning}" for warning in safety_warnings]
        parts.append("安全提示：\n" + "\n".join(warning_lines))

    return "\n\n".join(parts)


async def manual_generate_node(state: ManualAgentState) -> dict:
    """依据真实说明书原文生成步骤，并从原文抽取安全提示。"""

    documents = state.documents
    if not documents:
        return {}

    prompt = MANUAL_PROMPT_TEMPLATE.format(
        documents=documents_to_prompt_context(documents),
        question=_subgraph_query(state),
        slot_list=json.dumps(list(SLOT_KEYS), ensure_ascii=False),
    )

    # 流式展示：astream 累积 buffer，writer 推 issue_summary 前缀增量；
    # steps/安全提示等组合文本由 done 帧整段渲染。
    # 非流式上下文（writer=None，评测/单测的 ainvoke 路径）自动跳过。
    writer = get_answer_writer()
    buffer = ""
    try:
        async for chunk in json_llm.astream(prompt):
            content = chunk.content if isinstance(chunk.content, str) else ""
            buffer += content
            if writer is None:
                continue
            delta = extract_answer_delta(buffer, field="issue_summary")
            if delta:
                writer({"type": "answer_delta", "text": delta})
        if not buffer.strip():
            raise ValueError("说明书分析模型返回内容为空")
        answer = parse_json_model(buffer, ManualAnswer)
    except (openai.APIError, ValueError, ValidationError, TypeError) as e:
        logger.error("说明书结构化回答失败", query=state.user_query, error=str(e))
        return {
            "final_answer": append_support_phone(
                "已检索到说明书原文，但回答生成失败。请稍后重试，或联系人工客服核实。"
            ),
            "source_citations": [],
            "should_escalate": True,
            "needs_clarification": False,
            "clarification_question": "",
            "steps": [],
        }

    citations = build_citations(
        answer.used_sources,
        documents,
        "manual",
        fallback_count=0 if answer.insufficient_info else 3,
    )
    tools_needed = _filter_tools_by_documents(answer.tools_needed, documents)
    steps = [step.strip() for step in answer.steps if step.strip()]
    safety_warnings = state.safety_warnings

    response_text = _format_manual_response(
        summary=answer.issue_summary.strip(),
        steps=steps,
        tools_needed=tools_needed,
        safety_warnings=safety_warnings,
    )
    if not response_text:
        response_text = (
            "当前说明书原文不足以形成明确步骤，请补充产品型号、故障现象或页码，"
            "或联系人工客服进一步核实。"
        )

    needs_clarification = bool(answer.missing_slots)
    if needs_clarification:
        citations = []
    should_escalate = (
        False
        if needs_clarification
        else (
            answer.requires_expert
            or answer.complexity_level == "high"
            or answer.insufficient_info
            or not citations
        )
    )
    if should_escalate:
        # 转人工必须让用户拿到联系方式，不依赖检索是否召回客服热线那段文本
        response_text = append_support_phone(response_text)

    logger.info(
        "说明书问答完成",
        query=state.user_query,
        issue_type=state.issue_type,
        step_count=len(steps),
        tools_needed=tools_needed,
        safety_warning_count=len(safety_warnings),
        citation_count=len(citations),
    )
    return {
        "final_answer": response_text,
        "source_citations": citations,
        "should_escalate": should_escalate,
        "needs_clarification": needs_clarification,
        "missing_slots": answer.missing_slots,
        "steps": steps,
        "safety_warnings": safety_warnings,
        "requires_expert": answer.requires_expert,
        "complexity_level": answer.complexity_level,
    }


def build_manual_agent():
    """编译说明书问答子图。"""

    graph = StateGraph(ManualAgentState)
    graph.add_node("manual_retrieve", manual_retrieve_node)
    graph.add_node("manual_generate", manual_generate_node)

    graph.add_edge(START, "manual_retrieve")
    graph.add_edge("manual_retrieve", "manual_generate")
    graph.add_edge("manual_generate", END)
    return graph.compile()

