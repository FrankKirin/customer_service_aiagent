"""政策问答子图。

流程：检索真实政策 -> 结构化分析 -> 生成真实引用。
检索不到或模型输出不合法时明确兜底，不编造政策内容。
"""

from typing import List, Literal

import chromadb
import openai
from pydantic import BaseModel, Field, ValidationError

from core.logger import logger
from langgraph.graph import END, START, StateGraph
from llm.base_llm import json_llm

from ..prompts.policy_prompt import POLICY_PROMPT_TEMPLATE
from ..state import PolicyAgentState
from ..tools.policy_retriever import PolicyRetrieverTool
from ..utils.documents import (
    build_citations,
    documents_to_prompt_context,
    normalize_documents,
)
from ..utils.json_parser import parse_json_model
from ..utils.response_text import append_support_phone, is_clarification

POLICY_TOP_K = 5
NO_POLICY_DOCUMENTS_ANSWER = (
    "抱歉，当前政策知识库没有检索到足够依据，暂时无法确认这项售后政策。"
    "请补充购买渠道、收货时间或故障情况，或联系人工客服进一步核实。"
)


class PolicyAnswer(BaseModel):
    """政策问答模型的结构化输出。"""

    answer: str
    applicability: Literal["applicable", "not_applicable", "conditional", "unknown"] = "unknown"
    conditions: List[str] = Field(default_factory=list)
    violations: List[str] = Field(default_factory=list)
    used_sources: List[str] = Field(default_factory=list)
    insufficient_info: bool = False
    follow_up_question: str = ""


def _subgraph_query(state: PolicyAgentState) -> str:
    """父图已经构建好上下文，子图只做一次兜底。"""

    return state.context_query.strip() or state.user_query.strip()


def _no_policy_documents_response() -> dict:
    """没有文档，转人工"""
    return {
        "final_answer": append_support_phone(NO_POLICY_DOCUMENTS_ANSWER),
        "source_citations": [],
        "should_escalate": True,
        "needs_clarification": False,
        "clarification_question": "",
        "policy_applicability": "unknown",
        "policy_conditions": [],
        "policy_violations": [],
    }


async def policy_retrieve_node(state: PolicyAgentState) -> dict:
    """从真实政策知识库检索。"""

    query = _subgraph_query(state)
    try:
        documents = await PolicyRetrieverTool.ainvoke({"query": query, "top_k": POLICY_TOP_K})
    except (chromadb.errors.ChromaError, openai.APIError, ValueError) as e:
        logger.error("政策检索失败", query=query, error=str(e))
        return {
            "final_answer": append_support_phone(
                "抱歉，政策检索服务暂时不可用，请稍后重试或联系人工客服。"
            ),
            "source_citations": [],
            "should_escalate": True,
            "needs_clarification": False,
            "clarification_question": "",
        }

    documents = normalize_documents(documents)
    if not documents:
        return _no_policy_documents_response()

    return {
        "documents": documents,
        "source_citations": [],
        "should_escalate": False,
        "needs_clarification": False,
        "clarification_question": "",
        "policy_applicability": "unknown",
        "policy_conditions": [],
        "policy_violations": [],
    }


async def policy_analyze_node(state: PolicyAgentState) -> dict:
    """依据真实政策原文生成结构化回答和引用。
       处理:
            拿到json的response，如果有follow_up_question，就不升级人工处理
            澄清逻辑：如果需要澄清，就不升级人工客服，否则信息不足转人工；引用为空转人工
    """

    documents = state.documents
    if not documents:
        return {}

    prompt = POLICY_PROMPT_TEMPLATE.format(
        documents=documents_to_prompt_context(documents),
        question=_subgraph_query(state),
    )

    try:
        response = await json_llm.ainvoke(prompt)
        content = response.content
        if not isinstance(content, str):
            raise ValueError("政策分析模型返回内容不是文本")
        answer = parse_json_model(content, PolicyAnswer)
    except (openai.APIError, ValueError, ValidationError, TypeError) as e:
        logger.error("政策结构化回答失败", query=state.user_query, error=str(e))
        return {
            "final_answer": append_support_phone(
                "已检索到政策原文，但回答生成失败。请稍后重试，或联系人工客服核实。"
            ),
            "source_citations": [],
            "should_escalate": True,
            "needs_clarification": False,
            "clarification_question": "",
            "policy_applicability": "unknown",
        }

    # 构造引用来源
    citations = build_citations(
        answer.used_sources,
        documents,
        "policy",
        fallback_count=0 if answer.insufficient_info else 3,
    )
    response_text = answer.answer.strip()
    if not response_text:
        response_text = (
            "当前政策原文不足以形成明确回答，请补充购买渠道、收货时间或故障情况，"
            "或联系人工客服进一步核实。"
        )

    needs_clarification = is_clarification(
        answer.follow_up_question, answer.insufficient_info
    )
    if needs_clarification:
        citations = []
    should_escalate = (
        False
        if needs_clarification
        else (answer.insufficient_info or not citations)
    )
    if should_escalate:
        # 转人工必须让用户拿到联系方式，不依赖检索是否召回客服热线那段文本
        response_text = append_support_phone(response_text)

    logger.info(
        "政策问答完成",
        query=state.user_query,
        applicability=answer.applicability,
        used_sources=answer.used_sources,
        citation_count=len(citations),
    )
    return {
        "final_answer": response_text,
        "source_citations": citations,
        "should_escalate": should_escalate,
        "needs_clarification": needs_clarification,
        "clarification_question": answer.follow_up_question.strip(),
        "policy_applicability": answer.applicability,
        "policy_conditions": answer.conditions,
        "policy_violations": answer.violations,
    }

def build_policy_agent():
    """编译政策问答子图。"""

    graph = StateGraph(PolicyAgentState)
    graph.add_node("policy_retrieve", policy_retrieve_node)
    graph.add_node("policy_analyze", policy_analyze_node)

    graph.add_edge(START, "policy_retrieve")
    graph.add_edge("policy_retrieve", "policy_analyze")
    graph.add_edge("policy_analyze", END)
    return graph.compile()
