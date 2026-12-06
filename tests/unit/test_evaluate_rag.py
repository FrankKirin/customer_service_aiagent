"""评测脚本纯函数单测：口径判定与报告写出，不需要知识库与 LLM。"""

import json
from types import SimpleNamespace

import pytest

from agent.state import AgentResponse
from scripts.evaluate_rag import (
    AnswerCase,
    AnswerReport,
    RepeatedAnswerReport,
    behavior_of,
    collection_for_sample,
    evaluate_retrieval,
    evaluate_answers_repeated,
    keywords_match,
    load_golden_set,
    location_matches,
    normalize_k_values,
    section_matches,
    write_report,
)


def test_keywords_match_requires_number_or_model_hits():
    content = "消费者自收到产品之日起15日内，发生性能故障，消费者可选择换货或修理。"

    assert keywords_match(content, ["15日", "换货或修理"])
    # 数字/型号类关键词必须命中，否则只靠泛化词不算召回
    assert not keywords_match(content, ["15日", "折旧差价费"])


def test_normalize_k_values_deduplicates_and_sorts():
    assert normalize_k_values([10, 1, 3, 3, 5]) == (1, 3, 5, 10)
    with pytest.raises(ValueError):
        normalize_k_values([])
    with pytest.raises(ValueError):
        normalize_k_values([0, 3])


def test_section_matches_compares_leaf_section():
    assert section_matches("售后政策/退换货规定", "退换货规定")
    assert not section_matches("售后政策/保修条款", "退换货规定")
    assert not section_matches(None, "退换货规定")


def test_location_matches_policy_section_and_manual_page():
    assert location_matches({"section": "售后政策/退换货规定"}, "退换货规定")
    assert location_matches({"page": 19}, "第19页")
    assert not location_matches({"page": "18"}, "第19页")


def test_collection_for_sample_prefers_source_doc_over_bad_routing_flag():
    sample = {
        "requires_manual": False,
        "source_doc": "家用冰箱通用说明书.pdf",
        "source_section": "第19页",
    }

    assert collection_for_sample(sample) == "manual"


def test_behavior_of_maps_response_flags():
    clarify = AgentResponse(
        response="请问您的机器型号是？",
        query_type="general",
        needs_clarification=True,
        clarification_question="请问您的机器型号是？",
    )
    referral = AgentResponse(response="建议转人工处理", query_type="policy", should_escalate=True)
    answered = AgentResponse(response="7天内可以无理由退货", query_type="policy")

    assert behavior_of(clarify) == "clarify"
    assert behavior_of(referral) == "refuse_with_referral"
    assert behavior_of(answered) == "answer"


def test_load_golden_set_reads_real_questions():
    samples = load_golden_set()

    assert len(samples) >= 20
    assert {"id", "question", "expected_behavior"} <= set(samples[0])


class _FakeVectorStore:
    def __init__(self, policy_documents, manual_documents):
        self.policy_documents = policy_documents
        self.manual_documents = manual_documents
        self.calls = []

    def search_policy_documents(self, query, top_k):
        self.calls.append(("policy", query, top_k))
        return self.policy_documents

    def search_manual_documents(self, query, top_k):
        self.calls.append(("manual", query, top_k))
        return self.manual_documents


def _document(content, section=None, page=None):
    return SimpleNamespace(
        page_content=content,
        metadata={
            "file_name": "fixture",
            "section": section,
            "page": page,
        },
    )


def test_evaluate_retrieval_computes_multi_k_and_breakdowns():
    samples = [
        {
            "id": "policy-at-3",
            "question": "什么时候可以退货？",
            "answerable": True,
            "history": [],
            "requires_manual": False,
            "source_doc": "after_sale.md",
            "source_section": "退换货规定",
            "retrieval_keywords": ["7日", "退货"],
            "difficulty": "easy",
        },
        {
            "id": "manual-at-2",
            "question": "冷藏室温度范围？",
            "answerable": True,
            "history": [],
            # v1.0 中部分 PDF 样本确实存在这个错误路由值。
            "requires_manual": False,
            "source_doc": "manual.pdf",
            "source_section": "第19页",
            "retrieval_keywords": ["冷藏室", "温度"],
            "difficulty": "medium",
        },
        {
            "id": "miss-at-10",
            "question": "找不到的问题",
            "answerable": True,
            "history": [],
            "requires_manual": False,
            "source_doc": "after_sale.md",
            "source_section": "退换货流程",
            "retrieval_keywords": ["未送货"],
            "difficulty": "hard",
        },
        {
            "id": "excluded-unanswerable",
            "answerable": False,
            "source_section": "退换货规定",
        },
        {
            "id": "excluded-multi-turn",
            "answerable": True,
            "history": [{"role": "user", "content": "上一轮"}],
            "source_section": "退换货规定",
        },
        {
            "id": "excluded-no-section",
            "answerable": True,
            "history": [],
            "source_section": "",
        },
    ]
    store = _FakeVectorStore(
        policy_documents=[
            _document("7日 退货", section="退换货流程"),
            _document("7日", section="退换货规定"),
            _document("7日内发生性能故障可以退货", section="退换货规定"),
            _document("无相关候选", section="其他规定"),
        ],
        manual_documents=[
            _document("冷藏室温度", page=18),
            _document("冷藏室温度可调", page=19),
        ],
    )

    report = evaluate_retrieval(
        samples,
        manager=store,
        k_values=(1, 3, 5, 10),
    )

    assert report.evaluated == 3
    assert report.excluded == 3
    assert report.excluded_reasons == {
        "multi_turn": 1,
        "unanswerable": 1,
        "missing_source_section": 1,
    }
    assert report.recall_at(1) == 0.0
    assert report.recall_at(3) == 0.6667
    assert report.recall_at(5) == 0.6667
    assert report.recall_at(10) == 0.6667
    assert report.cases[0].hit_rank == 3
    assert report.cases[1].hit_rank == 2
    assert report.to_dict()["failed_cases_by_k"]["1"] == [
        "policy-at-3",
        "manual-at-2",
        "miss-at-10",
    ]
    assert report.to_dict()["failed_cases_by_k"]["3"] == ["miss-at-10"]
    assert report.to_dict()["by_collection"]["policy"]["3"]["recall"] == 0.5
    assert report.to_dict()["by_collection"]["manual"]["3"]["recall"] == 1.0
    assert store.calls == [
        ("policy", "什么时候可以退货？", 10),
        ("manual", "冷藏室温度范围？", 10),
        ("policy", "找不到的问题", 10),
    ]


def test_evaluate_retrieval_explains_split_chunk_failure():
    sample = {
        "id": "split",
        "question": "split",
        "answerable": True,
        "history": [],
        "source_doc": "after_sale.md",
        "source_section": "退换货规定",
        "retrieval_keywords": ["7日", "退货"],
        "difficulty": "hard",
    }
    store = _FakeVectorStore(
        policy_documents=[
            _document("7日 退货", section="其他规定"),
            _document("7日", section="退换货规定"),
            _document("退货", section="退换货规定"),
        ],
        manual_documents=[],
    )

    report = evaluate_retrieval(samples=[sample], manager=store, top_k=3)

    assert report.to_dict()["failed_cases"] == ["split"]
    failure = report.to_dict()["failure_analysis"][0]
    assert failure["reason"] == "split_across_chunks"


def test_write_report_emits_json_and_markdown(tmp_path):
    payload = {
        "top_k": 4,
        "evaluated": 2,
        "excluded": 1,
        "hits": 1,
        "recall": 0.5,
        "failed_cases": ["keg-AS-002"],
        "cases": [],
    }

    json_path = write_report(tmp_path, "retrieval", payload)

    document = json.loads(json_path.read_text(encoding="utf-8"))
    assert document["mode"] == "retrieval"
    assert document["recall"] == 0.5
    markdown = (tmp_path / "rag_eval_retrieval.md").read_text(encoding="utf-8")
    assert "Recall@4" in markdown
    assert "keg-AS-002" in markdown


# ------------------------------------------------------------ 多轮重复采样


def _make_round(passed_flags: dict[str, bool]) -> AnswerReport:
    """按 {题目ID: 是否通过} 构造一轮评测结果。"""

    cases = [
        AnswerCase(
            case_id=case_id,
            expected_behavior="answer",
            actual_behavior="answer" if passed else "clarify",
            missing_keywords=[] if passed else ["关键词"],
            forbidden_hits=[],
        )
        for case_id, passed in passed_flags.items()
    ]
    return AnswerReport(
        evaluated=len(cases),
        skipped_multi_turn=0,
        passed=sum(1 for case in cases if case.passed),
        cases=cases,
    )


def test_repeated_report_summarizes_rounds():
    report = RepeatedAnswerReport(
        repeats=3,
        rounds=[
            _make_round({"q1": True, "q2": True}),
            _make_round({"q1": True, "q2": False}),
            _make_round({"q1": True, "q2": False}),
        ],
    )

    assert report.evaluated == 2
    assert report.min_accuracy == 0.5
    assert report.max_accuracy == 1.0
    assert report.mean_accuracy == 0.6667


def test_repeated_report_only_flags_unstable_cases():
    report = RepeatedAnswerReport(
        repeats=3,
        rounds=[
            _make_round({"stable_pass": True, "stable_fail": False, "flaky": True}),
            _make_round({"stable_pass": True, "stable_fail": False, "flaky": False}),
            _make_round({"stable_pass": True, "stable_fail": False, "flaky": False}),
        ],
    )

    rates = report.case_pass_rates()
    assert rates["stable_pass"] == 1.0
    assert rates["stable_fail"] == 0.0
    assert rates["flaky"] == 0.3333
    # 只有时好时坏的题才算不稳定，稳定通过与稳定失败都不进清单
    assert report.unstable_cases == {"flaky": 0.3333}
    assert report.to_dict()["unstable_cases"] == {"flaky": 0.3333}


def test_evaluate_answers_repeated_rejects_invalid_repeat():
    with pytest.raises(ValueError):
        evaluate_answers_repeated([], repeat=0)


def test_write_report_renders_repeated_answers(tmp_path):
    report = RepeatedAnswerReport(
        repeats=2,
        rounds=[_make_round({"q1": True}), _make_round({"q1": False})],
    )

    json_path = write_report(tmp_path, "answers_repeated", report.to_dict())
    document = json.loads(json_path.read_text(encoding="utf-8"))
    assert document["repeats"] == 2
    assert document["round_accuracies"] == [1.0, 0.0]

    markdown = (tmp_path / "rag_eval_answers_repeated.md").read_text(encoding="utf-8")
    assert "mean=50.00%" in markdown
    assert "q1: 通过率 50.00%" in markdown
