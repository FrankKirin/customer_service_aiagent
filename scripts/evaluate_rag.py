"""RAG 效果评测脚本。

用法（项目根目录；需先构建知识库，answers 模式还需要真实 LLM）：
    python -m scripts.evaluate_rag --mode retrieval --top-k 4
    python -m scripts.evaluate_rag --mode answers --limit 5
    python -m scripts.evaluate_rag --mode answers --repeat 3   # 多轮采样，用统计量定阈值
    python -m scripts.evaluate_rag --mode all

采样口径（为什么要有 --repeat）：
项目不固定 LLM 的 temperature，单次运行的准确率会漂移（同一份代码实测出现过 12/24 与
13/24）。因此定阈值前必须先用 --repeat 多跑几轮，用 mean/min/max 和「不稳定题目」清单
作为依据；单次结果不能用来调阈值，也不能用来判定改动是否有效。

评测口径（题目全部来自 rag/eval/golden_set.jsonl，不生成任何假数据）：
- retrieval：top-k 中存在一条文档，其 section 命中 source_section，且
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
import sys
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence

import openai

from agent.main_graph import process_query
from agent.state import AgentResponse
from rag.vector_store import VectorStoreManager, get_vector_store_manager

PROJECT_ROOT = Path(__file__).parent.parent
GOLDEN_SET_PATH = PROJECT_ROOT / "rag" / "eval" / "golden_set.jsonl"
DEFAULT_REPORT_DIR = PROJECT_ROOT / "reports" / "evaluation"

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


def _has_number_or_model(keyword: str) -> bool:
    """数字/型号类关键词必须命中，避免只有泛化词被算作召回。"""

    return any(char.isdigit() or (char.isascii() and char.isalpha()) for char in keyword)


def keywords_match(content: str, keywords: Sequence[str]) -> bool:
    """chunk 是否覆盖了该题的关键词（至少 2 个，数字/型号必须全中）。"""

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


@dataclass # python提供的一种简化数据类定义方式、适合存储-组结构固定的数据
class RetrievalCase:
    """单题召回明细。
       只有章节正确和关键词正确，才能认为这道题检索成功
    """

    case_id: str
    section_hit: bool
    keywords_hit: bool
    top_sections: List[Optional[str]]

    @property
    def hit(self) -> bool:
        return self.section_hit and self.keywords_hit


@dataclass
class RetrievalReport:
    """召回汇总。
    参与评测的每道题、Top-K检索结果中是否至少存在满足章节和关键词规则的内容
    """

    top_k: int  # 检索多少个chunk
    evaluated: int  # 实际参与评测的题目数量
    excluded: int  # 被排除的题目数量
    hits: int  # 检索成功的题目数量
    cases: List[RetrievalCase]  # 每道题的具体评测情况

    @property
    def recall(self) -> float:  # 检索命中率
        return round(self.hits / self.evaluated, 4) if self.evaluated else 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "top_k": self.top_k,
            "evaluated": self.evaluated,
            "excluded": self.excluded,
            "hits": self.hits,
            "recall": self.recall,
            "failed_cases": [case.case_id for case in self.cases if not case.hit],
            "cases": [
                {
                    "case_id": case.case_id,
                    "hit": case.hit,
                    "section_hit": case.section_hit,
                    "keywords_hit": case.keywords_hit,
                    "top_sections": case.top_sections,
                }
                for case in self.cases
            ],
        }


def evaluate_retrieval(
    samples: Iterable[Dict[str, Any]],
    top_k: int = 4,
    manager: Optional[VectorStoreManager] = None,
) -> RetrievalReport:
    """在真实知识库上计算 Recall@k（只评可回答且有 source_section 的单轮样本）。"""

    # 支持两种方式： 外部传入manager或自己获取
    vector_store = manager or get_vector_store_manager()
    cases: List[RetrievalCase] = []
    excluded = 0
    for sample in samples:
        # 过滤不参与评测的题目; 明确知道知识位于哪个章节，而且只评估可以直接回答的单轮问题
        if sample.get("history") or not sample.get("answerable") or not sample.get("source_section"):
            excluded += 1
            continue

        search = (
            vector_store.search_manual_documents
            if sample.get("requires_manual")
            else vector_store.search_policy_documents
        )
        documents = search(sample["question"], top_k=top_k)
        sections = [document.metadata.get("section") for document in documents]
        cases.append(
            RetrievalCase(
                case_id=sample["id"],
                # 只要top-K中有一个chunk所属章节符合预期，就算命中
                section_hit=any(section_matches(section, sample["source_section"]) for section in sections),
                # 只要top-K中有一个chunk满足关键词规则，就算关键词命中
                keywords_hit=any(
                    keywords_match(document.page_content, sample.get("retrieval_keywords") or [])
                    for document in documents
                ),
                top_sections=sections,
            )
        )

    return RetrievalReport(
        top_k=top_k,
        evaluated=len(cases),
        excluded=excluded,
        hits=sum(1 for case in cases if case.hit),
        cases=cases,
    )


# ---------------------------------------------------------------- 回答评测


def behavior_of(response: AgentResponse) -> str:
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
        lines.append(f"- 指标：Recall@{payload['top_k']}")
        lines.append(f"- 样本：评测 {payload['evaluated']} 条，排除 {payload['excluded']} 条")
        lines.append(f"- 结果：{payload['hits']}/{payload['evaluated']} = {payload['recall']:.2%}")
        if payload["failed_cases"]:
            lines += ["", "## 未命中", ""]
            lines += [f"- {case_id}" for case_id in payload["failed_cases"]]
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
    # 检索返回数量
    parser.add_argument("--top-k", type=int, default=4)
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


def main(argv: Optional[List[str]] = None) -> int:
    args = _parse_args(argv)
    samples = load_golden_set(Path(args.golden_set))
    report_dir = Path(args.report_dir)

    try:
        if args.mode in ("retrieval", "all"):
            retrieval = evaluate_retrieval(samples, top_k=args.top_k)
            write_report(report_dir, "retrieval", retrieval.to_dict())
            print(
                f"Recall@{args.top_k}: {retrieval.hits}/{retrieval.evaluated} = "
                f"{retrieval.recall:.2%}（排除 {retrieval.excluded} 条）"
            )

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



