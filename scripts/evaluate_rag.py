"""RAG 效果评测脚本。

用法（项目根目录；需先构建知识库，answers 模式还需要真实 LLM）：
    python -m scripts.evaluate_rag --mode retrieval  # 默认 Recall@1/3/5/10
    python -m scripts.evaluate_rag --mode retrieval --k-values 1,3,5
    python -m scripts.evaluate_rag --mode retrieval --top-k 4  # 兼容单 k 用法
    python -m scripts.evaluate_rag --mode answers --limit 5
    python -m scripts.evaluate_rag --mode answers --repeat 3   # 多轮采样，用统计量定阈值
    python -m scripts.evaluate_rag --mode all

采样口径（为什么要有 --repeat）：
项目不固定 LLM 的 temperature，单次运行的准确率会漂移（同一份代码实测出现过 12/24 与
13/24）。因此定阈值前必须先用 --repeat 多跑几轮，用 mean/min/max 和「不稳定题目」清单
作为依据；单次结果不能用来调阈值，也不能用来判定改动是否有效。

评测口径（题目全部来自 rag/eval/golden_set_v1.0.jsonl，不生成任何假数据）：
- retrieval：只检索一次 Top-10，并在同一条有序结果链上计算 Recall@1/3/5/10；
  top-k 中存在同一个文档块，其 section/page 命中 source_section，且
  retrieval_keywords 命中（含数字/型号的关键词必须命中）；
- answers：跑完整主图，expected_behavior 一致 + must_include 全中 +
  must_not_include 全不出现。

被排除的样本会在报告里计数并可复现：
- 不可回答样本（answerable=false）不参与召回计算，避免用「本来就查不到」拉低召回；
- 说明书缺位样本（source_section 为空）无法判定 section 命中；
- 多轮样本需要先把 history 写进图状态，当前评测器只跑单轮，显式跳过。

报告写入 reports/evaluation/rag_eval_<mode>.json 与 .md，便于版本间对比。

evaluate_retrieval()负责检索评测
evaluate_answers()负责回答评测
write_report()负责生成报告
main()负责将上述功能组织起来
"""

from __future__ import annotations

import argparse
import asyncio
import json
import re
import sys
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

import openai

from rag.vector_store import VectorStoreManager, get_vector_store_manager

PROJECT_ROOT = Path(__file__).parent.parent
GOLDEN_SET_PATH = PROJECT_ROOT / "rag" / "eval" / "golden_set_v1.0.jsonl"
DEFAULT_REPORT_DIR = PROJECT_ROOT / "reports" / "evaluation"
DEFAULT_RECALL_K_VALUES = (1, 3, 5, 10)

# 评测期间可能出现的「外部依赖」异常：统一转成可读的失败信息
EVAL_ERRORS = (openai.APIError, ValueError, OSError)


def load_golden_set(path: Path = GOLDEN_SET_PATH) -> List[Dict[str, Any]]:
    """读取 golden set（JSONL，一行一题）。"""

    samples: List[Dict[str, Any]] = []
    with Path(path).open(encoding="utf-8") as file:
        for line in file:
            if line.strip():
                samples.append(json.loads(line))
    return samples


# ---------------------------------------------------------------- 召回评测


def normalize_k_values(k_values: Sequence[int]) -> Tuple[int, ...]:
    """校验并规范化 Recall@k 的 k 值。"""

    values = [int(value) for value in k_values]
    if not values:
        raise ValueError("至少需要一个 Recall@k 的 k 值")
    if any(value < 1 for value in values):
        raise ValueError(f"Recall@k 的 k 必须 >= 1，当前为 {values}")
    return tuple(sorted(set(values)))


def _has_number_or_model(keyword: str) -> bool:
    """数字/型号类关键词必须命中，避免只有泛化词被算作召回。"""

    return any(char.isdigit() or (char.isascii() and char.isalpha()) for char in keyword)


def keywords_match(content: str, keywords: Sequence[str]) -> bool:
    """chunk 是否覆盖了该题的关键词（至少 2 个，数字/型号必须全中）。"""

    content = content or ""
    if not keywords:
        return True
    matched = [keyword for keyword in keywords if keyword in content]
    # 纯数字、纯字母涉及型号，必须匹配
    must_match = [keyword for keyword in keywords if _has_number_or_model(keyword)]
    return len(matched) >= min(2, len(keywords)) and all(
        keyword in content for keyword in must_match
    )


def section_matches(document_section: Optional[str], source_section: Optional[str]) -> bool:
    """章节判定：文档 section 形如「售后政策/退换货规定」，取叶子节点比较。"""

    if not document_section or not source_section:
        return False
    leaf_section = document_section.split("/")[-1]
    return leaf_section == source_section or source_section in document_section


def _source_page_number(source_section: Optional[str]) -> Optional[int]:
    """从「第19页」或「19」中提取说明书页码。"""

    if not source_section:
        return None
    match = re.search(r"第\s*(\d+)\s*页", source_section)
    if match is None:
        match = re.fullmatch(r"\s*(\d+)\s*", source_section)
    return int(match.group(1)) if match else None


def location_matches(
    metadata: Optional[Mapping[str, Any]],
    source_section: Optional[str],
) -> bool:
    """判断召回块是否来自预期章节或说明书页码。"""

    if metadata is None or not source_section:
        return False

    expected_page = _source_page_number(source_section)
    if expected_page is not None:
        document_page = metadata.get("page")
        try:
            return int(str(document_page).strip()) == expected_page
        except (TypeError, ValueError):
            return False

    document_section = metadata.get("section")
    return section_matches(
        str(document_section) if document_section is not None else None,
        source_section,
    )


def collection_for_sample(sample: Mapping[str, Any]) -> str:
    """判定样本应查询的集合。

    v1.0 中部分 PDF 样本的 requires_manual 仍为 false，因此 source_doc 后缀和页码
    的优先级高于该路由字段，避免把说明书题错误计入 policy。
    """

    if sample.get("requires_manual"):
        return "manual"
    if _source_page_number(sample.get("source_section")) is not None:
        return "manual"

    source_doc = str(sample.get("source_doc") or "").strip().lower()
    if source_doc.endswith(".pdf"):
        return "manual"
    if source_doc.endswith((".md", ".txt")):
        return "policy"
    return "policy"


def _document_summary(document: Any, rank: int) -> Dict[str, Any]:
    """提取失败分析所需的召回块摘要，避免报告中保存整篇文档。"""

    metadata = getattr(document, "metadata", None) or {}
    content = " ".join(str(getattr(document, "page_content", "") or "").split())
    return {
        "rank": rank,
        "file_name": metadata.get("file_name"),
        "section": metadata.get("section"),
        "page": metadata.get("page"),
        "content_preview": content[:240],
    }


@dataclass
class RetrievalCase:
    """单题召回明细。

    只有同一个 chunk 的位置和关键词同时正确，才认为检索成功；hit_rank 是
    该 chunk 在有序结果中的 1-based 名次，便于一次检索计算多个 Recall@k。
    """

    case_id: str
    section_hit: bool
    keywords_hit: bool
    top_sections: List[Optional[str]]
    question: str = ""
    collection: str = "policy"
    difficulty: str = "unknown"
    source_section: Optional[str] = None
    retrieval_keywords: List[str] = field(default_factory=list)
    hit_rank: Optional[int] = None
    max_k: int = 0
    top_results: List[Dict[str, Any]] = field(default_factory=list)

    @property
    def hit(self) -> bool:
        # max_k=0 用于兼容旧代码直接构造 RetrievalCase 的调用方式。
        if self.max_k == 0:
            return self.section_hit and self.keywords_hit
        return self.hit_rank is not None and self.hit_rank <= self.max_k

    def hit_at(self, k: int) -> bool:
        """该题是否在 Recall@k 截断位置之前命中。"""

        return self.hit_rank is not None and self.hit_rank <= k

    def to_dict(self) -> Dict[str, Any]:
        return {
            "case_id": self.case_id,
            "question": self.question,
            "collection": self.collection,
            "difficulty": self.difficulty,
            "source_section": self.source_section,
            "retrieval_keywords": self.retrieval_keywords,
            "hit": self.hit,
            "hit_rank": self.hit_rank,
            "section_hit": self.section_hit,
            "keywords_hit": self.keywords_hit,
            "top_sections": self.top_sections,
            "top_results": self.top_results,
        }


@dataclass
class RetrievalReport:
    """召回汇总，包含整体、集合和难度三个维度的 Recall@k。"""

    top_k: int  # 实际检索的最大 chunk 数
    evaluated: int  # 实际参与评测的题目数量
    excluded: int  # 被排除的题目数量
    hits: int  # 在 Top-top_k 中检索成功的题目数量
    cases: List[RetrievalCase]  # 每道题的具体评测情况
    k_values: Tuple[int, ...] = field(default_factory=tuple)
    excluded_reasons: Dict[str, int] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.k_values:
            self.k_values = (self.top_k,)

    @property
    def recall(self) -> float:  # 检索命中率
        return round(self.hits / self.evaluated, 4) if self.evaluated else 0.0

    def hit_count_at(self, k: int) -> int:
        return sum(1 for case in self.cases if case.hit_at(k))

    def recall_at(self, k: int) -> float:
        return round(self.hit_count_at(k) / self.evaluated, 4) if self.evaluated else 0.0

    def failed_cases_at(self, k: int) -> List[str]:
        return [case.case_id for case in self.cases if not case.hit_at(k)]

    def _metrics(self, cases: Sequence[RetrievalCase]) -> Dict[str, Dict[str, Any]]:
        metrics: Dict[str, Dict[str, Any]] = {}
        for k in self.k_values:
            hits = sum(1 for case in cases if case.hit_at(k))
            metrics[str(k)] = {
                "hits": hits,
                "evaluated": len(cases),
                "recall": round(hits / len(cases), 4) if cases else 0.0,
            }
        return metrics

    def _breakdown(
        self,
        key: str,
        groups: Sequence[str],
    ) -> Dict[str, Dict[str, Any]]:
        breakdown: Dict[str, Dict[str, Any]] = {}
        for group in groups:
            group_cases = [case for case in self.cases if getattr(case, key) == group]
            breakdown[group] = self._metrics(group_cases)
        return breakdown

    def failure_analysis(self) -> List[Dict[str, Any]]:
        """分析最大 Top-k 仍未命中的查询及可能原因。"""

        failures: List[Dict[str, Any]] = []
        for case in self.cases:
            if case.hit_at(self.top_k):
                continue

            if case.section_hit and case.keywords_hit:
                reason = "split_across_chunks"
            elif case.section_hit:
                reason = "location_without_keywords"
            elif case.keywords_hit:
                reason = "keywords_in_wrong_location"
            else:
                reason = "no_relevant_candidate"

            failures.append(
                {
                    "case_id": case.case_id,
                    "question": case.question,
                    "collection": case.collection,
                    "difficulty": case.difficulty,
                    "source_section": case.source_section,
                    "retrieval_keywords": case.retrieval_keywords,
                    "missed_at": [k for k in self.k_values if not case.hit_at(k)],
                    "reason": reason,
                    "top_results": case.top_results,
                }
            )
        return failures

    def to_dict(self) -> Dict[str, Any]:
        return {
            "top_k": self.top_k,
            "k_values": list(self.k_values),
            "evaluated": self.evaluated,
            "excluded": self.excluded,
            "excluded_reasons": self.excluded_reasons,
            "hits": self.hits,
            "recall": self.recall,
            "recall_at": {str(k): self.recall_at(k) for k in self.k_values},
            "overall": self._metrics(self.cases),
            "by_collection": self._breakdown(
                "collection",
                ("policy", "manual"),
            ),
            "by_difficulty": self._breakdown(
                "difficulty",
                ("easy", "medium", "hard", "unknown"),
            ),
            "failed_cases": self.failed_cases_at(self.top_k),
            "failed_cases_by_k": {
                str(k): self.failed_cases_at(k) for k in self.k_values
            },
            "failure_analysis": self.failure_analysis(),
            "cases": [case.to_dict() for case in self.cases],
        }


def evaluate_retrieval(
    samples: Iterable[Dict[str, Any]],
    top_k: Optional[int] = None,
    manager: Optional[VectorStoreManager] = None,
    k_values: Optional[Sequence[int]] = None,
) -> RetrievalReport:
    """在真实知识库上计算 Recall@k。

    每个问题只做一次 Top-max(k) 检索，并复用有序结果计算所有 k，避免为 1/3/5/10
    重复调用 embedding。只评可回答且有 source_section 的单轮样本。
    """

    # top_k 保留为单 k 的兼容参数；k_values 用于 1/3/5/10 这类多 k 评测。
    if k_values is None:
        k_values = (top_k,) if top_k is not None else DEFAULT_RECALL_K_VALUES
    normalized_ks = normalize_k_values(k_values)
    max_k = max(normalized_ks)

    # 支持两种方式：外部传入 manager 或自己获取。
    vector_store = manager or get_vector_store_manager()
    cases: List[RetrievalCase] = []
    excluded = 0
    excluded_reasons = {
        "multi_turn": 0,
        "unanswerable": 0,
        "missing_source_section": 0,
    }
    for sample in samples:
        # 过滤不参与评测的题目；明确知道知识所在位置，而且只评估单轮可回答题。
        if sample.get("history"):
            excluded += 1
            excluded_reasons["multi_turn"] += 1
            continue
        if not sample.get("answerable", True):
            excluded += 1
            excluded_reasons["unanswerable"] += 1
            continue
        source_section = sample.get("source_section")
        if not source_section:
            excluded += 1
            excluded_reasons["missing_source_section"] += 1
            continue

        collection = collection_for_sample(sample)
        search = (
            vector_store.search_manual_documents
            if collection == "manual"
            else vector_store.search_policy_documents
        )
        documents = search(sample["question"], top_k=max_k)
        sections = [document.metadata.get("section") for document in documents]
        keywords = list(sample.get("retrieval_keywords") or [])
        location_hits = [
            location_matches(document.metadata, source_section) for document in documents
        ]
        keyword_hits = [
            keywords_match(document.page_content, keywords) for document in documents
        ]
        hit_rank = next(
            (
                rank
                for rank, (location_hit, keyword_hit) in enumerate(
                    zip(location_hits, keyword_hits),
                    start=1,
                )
                if location_hit and keyword_hit
            ),
            None,
        )
        difficulty = str(sample.get("difficulty") or "unknown").lower()
        if difficulty not in {"easy", "medium", "hard"}:
            difficulty = "unknown"
        cases.append(
            RetrievalCase(
                case_id=sample["id"],
                section_hit=any(location_hits),
                keywords_hit=any(keyword_hits),
                top_sections=sections,
                question=sample.get("question", ""),
                collection=collection,
                difficulty=difficulty,
                source_section=source_section,
                retrieval_keywords=keywords,
                hit_rank=hit_rank,
                max_k=max_k,
                top_results=[
                    _document_summary(document, rank)
                    for rank, document in enumerate(documents, start=1)
                ],
            )
        )

    return RetrievalReport(
        top_k=max_k,
        evaluated=len(cases),
        excluded=excluded,
        hits=sum(1 for case in cases if case.hit_at(max_k)),
        cases=cases,
        k_values=normalized_ks,
        excluded_reasons=excluded_reasons,
    )


# ---------------------------------------------------------------- 回答评测


def behavior_of(response: Any) -> str:
    """把响应映射回 golden_set 的 expected_behavior 取值。"""
    # 这里如果needs_clarification和should_escalate同时为True，会返回"clarify"
    if response.needs_clarification:
        return "clarify"
    if response.should_escalate:
        return "refuse_with_referral"
    return "answer"


@dataclass
class AnswerCase:
    """单题回答明细。"""

    # 实际行为符合预期；没有遗漏必须包含的关键词；没有命中禁止出现的关键词
    case_id: str
    expected_behavior: str
    actual_behavior: str
    missing_keywords: List[str]
    forbidden_hits: List[str]

    @property
    def passed(self) -> bool:
        return (
            self.expected_behavior == self.actual_behavior
            and not self.missing_keywords
            and not self.forbidden_hits
        )


@dataclass
class AnswerReport:
    """回答汇总。"""

    evaluated: int
    skipped_multi_turn: int
    passed: int
    cases: List[AnswerCase]

    @property
    def accuracy(self) -> float:
        return round(self.passed / self.evaluated, 4) if self.evaluated else 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "evaluated": self.evaluated,
            "skipped_multi_turn": self.skipped_multi_turn,
            "passed": self.passed,
            "accuracy": self.accuracy,
            "failed_cases": [case.case_id for case in self.cases if not case.passed],
            "cases": [
                {
                    "case_id": case.case_id,
                    "passed": case.passed,
                    "expected_behavior": case.expected_behavior,
                    "actual_behavior": case.actual_behavior,
                    "missing_keywords": case.missing_keywords,
                    "forbidden_hits": case.forbidden_hits,
                }
                for case in self.cases
            ],
        }


@dataclass
class RepeatedAnswerReport:
    """同一批样本重复采样的统计结果。

    项目不固定 LLM 的 temperature，单次运行的 accuracy 会漂移（同一份代码实测出现过
    12/24 与 13/24），因此门禁只能用多轮重复采样的统计量，不能用单次结果。
    """

    repeats: int
    rounds: List[AnswerReport]

    @property
    def evaluated(self) -> int:
        """单轮参与评测的题数（各轮相同）。"""
        return self.rounds[0].evaluated if self.rounds else 0

    @property
    def skipped_multi_turn(self) -> int:
        return self.rounds[0].skipped_multi_turn if self.rounds else 0

    def _round_accuracies(self) -> List[float]:
        return [round_report.accuracy for round_report in self.rounds]

    @property
    def mean_accuracy(self) -> float:
        accuracies = self._round_accuracies()
        return round(sum(accuracies) / len(accuracies), 4) if accuracies else 0.0

    @property
    def min_accuracy(self) -> float:
        accuracies = self._round_accuracies()
        return round(min(accuracies), 4) if accuracies else 0.0

    @property
    def max_accuracy(self) -> float:
        accuracies = self._round_accuracies()
        return round(max(accuracies), 4) if accuracies else 0.0

    def case_pass_rates(self) -> Dict[str, float]:
        """每题在各轮中的通过率：1.0 稳定通过，0.0 稳定失败，中间值说明这题不稳定。"""

        pass_counts: Dict[str, int] = {}
        for round_report in self.rounds:
            for case in round_report.cases:
                passed = 1 if case.passed else 0
                pass_counts[case.case_id] = pass_counts.get(case.case_id, 0) + passed
        return {
            case_id: round(count / len(self.rounds), 4)
            for case_id, count in pass_counts.items()
        }

    @property
    def unstable_cases(self) -> Dict[str, float]:
        """各轮结果不一致的题（通过率介于 0 和 1 之间）；稳定通过/失败都不算。"""

        return {
            case_id: rate
            for case_id, rate in self.case_pass_rates().items()
            if 0.0 < rate < 1.0
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "repeats": self.repeats,
            "evaluated": self.evaluated,
            "skipped_multi_turn": self.skipped_multi_turn,
            "round_accuracies": self._round_accuracies(),
            "mean_accuracy": self.mean_accuracy,
            "min_accuracy": self.min_accuracy,
            "max_accuracy": self.max_accuracy,
            "unstable_cases": self.unstable_cases,
            "rounds": [round_report.to_dict() for round_report in self.rounds],
        }


async def _evaluate_answers_async(
    samples: Iterable[Dict[str, Any]],
    limit: Optional[int],
) -> AnswerReport:
    """逐题跑主图；每题独立 session_id，避免跨题串上下文。"""

    # 仅在回答评测时加载完整 Agent 图，检索评测不依赖 LLM/Redis 配置。
    from agent.main_graph import process_query

    cases: List[AnswerCase] = []
    skipped = 0
    # 跳过多轮对话
    for sample in samples:
        if sample.get("history"):
            skipped += 1
            continue
        # 通过--limit参数挑部分数据集去跑
        if limit is not None and len(cases) >= limit:
            break

        response = await process_query(sample["question"], f"rag-eval-{uuid.uuid4().hex}")
        answer_text = response.response
        cases.append(
            AnswerCase(
                case_id=sample["id"],
                expected_behavior=sample["expected_behavior"],
                actual_behavior=behavior_of(response),
                missing_keywords=[
                    keyword for keyword in sample.get("must_include") or [] if keyword not in answer_text
                ],
                forbidden_hits=[
                    keyword for keyword in sample.get("must_not_include") or [] if keyword in answer_text
                ],
            )
        )

    return AnswerReport(
        evaluated=len(cases),
        skipped_multi_turn=skipped,
        passed=sum(1 for case in cases if case.passed),
        cases=cases,
    )


def evaluate_answers(
    samples: Iterable[Dict[str, Any]],
    limit: Optional[int] = None,
) -> AnswerReport:
    """同步入口（脚本与 pytest 共用）；内部只 await 异步 API，不做同步阻塞。"""

    #让脚本或普通同步测试代码比较方便实用异步Agent
    return asyncio.run(_evaluate_answers_async(samples, limit))


async def _evaluate_answers_repeated_async(
    samples: Iterable[Dict[str, Any]],
    limit: Optional[int],
    repeat: int,
) -> RepeatedAnswerReport:
    """在同一批样本上重复采样；复用同一个事件循环，避免反复创建。"""

    sample_list = list(samples)
    rounds: List[AnswerReport] = []
    for _ in range(repeat):
        rounds.append(await _evaluate_answers_async(sample_list, limit))
    return RepeatedAnswerReport(repeats=repeat, rounds=rounds)


def evaluate_answers_repeated(
    samples: Iterable[Dict[str, Any]],
    limit: Optional[int] = None,
    repeat: int = 1,
) -> RepeatedAnswerReport:
    """固定采样口径：同一批题重复跑 repeat 轮，用统计量代替单次结果。"""

    if repeat < 1:
        raise ValueError(f"repeat 必须 >= 1，当前为 {repeat}")
    return asyncio.run(_evaluate_answers_repeated_async(samples, limit, repeat))


# ---------------------------------------------------------------- 报告输出


def _render_markdown(mode: str, payload: Dict[str, Any]) -> str:
    """把报告渲染成可读的 Markdown：先摘要，再失败明细。"""

    lines = [f"# RAG 评测报告（{mode}）", "", f"- 生成时间：{payload['generated_at']}"]

    if mode == "retrieval":
        k_values = payload.get("k_values") or [payload["top_k"]]
        lines.append("- 指标：" + " / ".join(f"Recall@{k}" for k in k_values))
        lines.append(f"- 样本：评测 {payload['evaluated']} 条，排除 {payload['excluded']} 条")
        lines.append(
            "- 口径：同一条有序 Top-k 结果链；位置与关键词必须由同一个 chunk 同时满足"
        )
        lines += [
            "",
            "## 整体性能",
            "",
            "| K | 命中 | 评测数 | Recall |",
            "| ---: | ---: | ---: | ---: |",
        ]
        overall = payload.get("overall") or {}
        for k in k_values:
            metric = overall.get(str(k))
            if metric is None:
                # 兼容旧版单 top_k 报告。
                metric = {
                    "hits": payload.get("hits", 0),
                    "evaluated": payload.get("evaluated", 0),
                    "recall": payload.get("recall", 0.0),
                }
            lines.append(
                f"| {k} | {metric['hits']} | {metric['evaluated']} | "
                f"{metric['recall']:.2%} |"
            )

        for title, key in (("集合区分", "by_collection"), ("难度分层", "by_difficulty")):
            breakdown = payload.get(key) or {}
            if not breakdown:
                continue
            lines += [
                "",
                f"## {title}",
                "",
                "| 分组 | 评测数 | " + " | ".join(f"Recall@{k}" for k in k_values) + " |",
                "| --- | ---: | " + " | ".join("---:" for _ in k_values) + " |",
            ]
            for group, metrics in breakdown.items():
                evaluated = next(
                    (value.get("evaluated", 0) for value in metrics.values()),
                    0,
                )
                recall_cells = " | ".join(
                    f"{metrics.get(str(k), {}).get('recall', 0.0):.2%}" for k in k_values
                )
                lines.append(f"| {group} | {evaluated} | {recall_cells} |")

        if payload.get("excluded_reasons"):
            reasons = "，".join(
                f"{reason}={count}" for reason, count in payload["excluded_reasons"].items()
            )
            lines += ["", f"- 排除原因：{reasons}"]

        if payload["failed_cases"]:
            top_k = payload["top_k"]
            lines += [
                "",
                f"## 失败分析（Top-{top_k} 未召回）",
                "",
                "| 查询 | 集合 | 难度 | 期望位置 | 原因 |",
                "| --- | --- | --- | --- | --- |",
            ]
            reason_labels = {
                "split_across_chunks": "位置与关键词分散在不同 chunk",
                "location_without_keywords": "位置正确但关键词不足",
                "keywords_in_wrong_location": "关键词命中但位置错误",
                "no_relevant_candidate": "无相关候选",
            }
            details = payload.get("failure_analysis", [])
            if details:
                for failure in details:
                    lines.append(
                        f"| {failure['case_id']} | {failure['collection']} "
                        f"| {failure['difficulty']} | {failure['source_section'] or '-'} "
                        f"| {reason_labels.get(failure['reason'], failure['reason'])} |"
                    )
            else:
                # 兼容旧版报告中的 failed_cases 列表。
                for case_id in payload["failed_cases"]:
                    lines.append(f"| {case_id} | - | - | - | - |")

            if details:
                lines += ["", "### 未召回查询明细"]
                for failure in details:
                    lines += [
                        "",
                        f"#### {failure['case_id']}",
                        "",
                        f"- 问题：{failure['question']}",
                        f"- 期望关键词：{', '.join(failure['retrieval_keywords']) or '-'}",
                    ]
                    if not failure["top_results"]:
                        lines.append("- Top-k 结果：空")
                        continue
                    lines.append("- Top-k 结果：")
                    for result in failure["top_results"]:
                        location = result.get("section") or (
                            f"第{result['page']}页" if result.get("page") is not None else "-"
                        )
                        lines.append(
                            f"  {result['rank']}. {result.get('file_name') or '-'} / "
                            f"{location}：{result.get('content_preview') or '-'}"
                        )
    elif mode == "answers_repeated":
        lines.append("- 指标：回答准确率（多轮重复采样；temperature 未固定，单次结果不可作判据）")
        lines.append(
            f"- 采样：重复 {payload['repeats']} 轮，每轮评测 {payload['evaluated']} 条，"
            f"跳过多轮 {payload['skipped_multi_turn']} 条"
        )
        round_text = " / ".join(
            f"{round_payload['passed']}/{round_payload['evaluated']}"
            for round_payload in payload["rounds"]
        )
        lines.append(f"- 各轮通过数：{round_text}")
        lines.append(
            f"- 结果：mean={payload['mean_accuracy']:.2%} "
            f"min={payload['min_accuracy']:.2%} max={payload['max_accuracy']:.2%}"
        )
        if payload["unstable_cases"]:
            lines += ["", "## 不稳定题目（各轮结果不一致，阈值必须按此抖动留余量）", ""]
            lines += [
                f"- {case_id}: 通过率 {rate:.2%}"
                for case_id, rate in payload["unstable_cases"].items()
            ]
    else:
        lines.append("- 指标：回答准确率（行为一致 + 关键词约束）")
        lines.append(
            f"- 样本：评测 {payload['evaluated']} 条，跳过多轮 {payload['skipped_multi_turn']} 条"
        )
        lines.append(f"- 结果：{payload['passed']}/{payload['evaluated']} = {payload['accuracy']:.2%}")
        failed = [case for case in payload["cases"] if not case["passed"]]
        if failed:
            lines += [
                "",
                "## 未通过",
                "",
                "| 题目 | 期望行为 | 实际行为 | 缺失关键词 | 命中禁用词 |",
                "| --- | --- | --- | --- | --- |",
            ]
            for case in failed:
                lines.append(
                    f"| {case['case_id']} | {case['expected_behavior']} | {case['actual_behavior']} "
                    f"| {', '.join(case['missing_keywords']) or '-'} "
                    f"| {', '.join(case['forbidden_hits']) or '-'} |"
                )

    return "\n".join(lines) + "\n"


def write_report(report_dir: Path, mode: str, payload: Dict[str, Any]) -> Path:
    """同时写 JSON（机读）与 Markdown（人读），返回 JSON 路径。
    是否会覆盖报告
    """

    directory = Path(report_dir)
    directory.mkdir(parents=True, exist_ok=True)
    document = {
        "mode": mode,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        **payload,
    }
    json_path = directory / f"rag_eval_{mode}.json"
    json_path.write_text(json.dumps(document, ensure_ascii=False, indent=2), encoding="utf-8")
    (directory / f"rag_eval_{mode}.md").write_text(
        _render_markdown(mode, document), encoding="utf-8"
    )
    return json_path


# ---------------------------------------------------------------- CLI


def _parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="RAG 效果评测（真实知识库）")
    parser.add_argument("--mode", choices=["retrieval", "answers", "all"], default="retrieval")
    parser.add_argument(
        "--k-values",
        default="1,3,5,10",
        help="逗号分隔的 Recall@k，例如 1,3,5,10",
    )
    parser.add_argument(
        "--top-k",
        type=int,
        default=None,
        help="兼容旧命令；设置后只评测该单一 k（优先于 --k-values）",
    )
    parser.add_argument(
        "--limit", type=int, default=None, help="answers 模式最多评测几条，用于控制 LLM 成本"
    )
    parser.add_argument(
        "--repeat",
        type=int,
        default=1,
        help="answers 模式重复采样轮数；>1 时用 mean/min/max 代替单次准确率（temperature 未固定）",
    )
    parser.add_argument("--golden-set", default=str(GOLDEN_SET_PATH))
    parser.add_argument("--report-dir", default=str(DEFAULT_REPORT_DIR))
    return parser.parse_args(argv)


def _parse_k_values(value: str) -> Tuple[int, ...]:
    """解析 CLI 中的逗号分隔 k 值。"""

    try:
        values = [int(part.strip()) for part in value.split(",") if part.strip()]
    except ValueError as exc:
        raise ValueError(f"--k-values 必须为逗号分隔的整数，当前为 {value!r}") from exc
    return normalize_k_values(values)


def main(argv: Optional[List[str]] = None) -> int:
    args = _parse_args(argv)
    samples = load_golden_set(Path(args.golden_set))
    report_dir = Path(args.report_dir)

    try:
        if args.mode in ("retrieval", "all"):
            k_values = (
                (args.top_k,) if args.top_k is not None else _parse_k_values(args.k_values)
            )
            retrieval = evaluate_retrieval(samples, k_values=k_values)
            write_report(report_dir, "retrieval", retrieval.to_dict())
            for k in retrieval.k_values:
                print(
                    f"Recall@{k}: {retrieval.hit_count_at(k)}/{retrieval.evaluated} = "
                    f"{retrieval.recall_at(k):.2%}"
                )
            print(f"已排除 {retrieval.excluded} 条不适合检索评测的样本")

        if args.mode in ("answers", "all"):
            if args.repeat > 1:
                repeated = evaluate_answers_repeated(
                    samples, limit=args.limit, repeat=args.repeat
                )
                write_report(report_dir, "answers_repeated", repeated.to_dict())
                print(
                    f"回答准确率（{args.repeat} 轮采样）: mean={repeated.mean_accuracy:.2%} "
                    f"min={repeated.min_accuracy:.2%} max={repeated.max_accuracy:.2%}"
                    f"（每轮 {repeated.evaluated} 条，跳过多轮 {repeated.skipped_multi_turn} 条）"
                )
            else:
                answers = evaluate_answers(samples, limit=args.limit)
                write_report(report_dir, "answers", answers.to_dict())
                print(
                    f"回答准确率: {answers.passed}/{answers.evaluated} = {answers.accuracy:.2%}"
                    f"（跳过多轮 {answers.skipped_multi_turn} 条）"
                )
    except EVAL_ERRORS as e:
        print(f"评测失败：{e}", file=sys.stderr)
        return 1
    except Exception as e:  # 兜底：脚本必须给出可读失败信息，不能只留堆栈
        print(f"评测出现未预期错误：{e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())



