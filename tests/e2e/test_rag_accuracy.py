"""RAG 效果门禁（默认跳过）：真实知识库上复用评测脚本的同一份实现。

    RUN_E2E=1 python -m pytest tests/e2e/test_rag_accuracy.py -q

准确率门禁采用多轮重复采样（`RAG_EVAL_REPEAT`，默认 3），断言的是各轮平均准确率。
原因：项目不固定 LLM temperature，单次准确率会漂移，单次结果不足以判定门禁是否通过。

阈值一律可用环境变量覆盖，无需改代码：
    RAG_MIN_RECALL_AT_K=0.80
    RAG_MIN_ANSWER_ACCURACY=0.70

0.70 的依据：2026-12-04 两次三轮基线分别 mean 86.11% / min 83.33% 与 mean 80.56% / min 75.00%。
项目不固定 LLM temperature，同一份代码两次测量的 min 相差 8 个百分点，所以阈值必须取到
两次实测 min 的更低者（75%）再留 5 个百分点余量。若将来固定了 temperature，可用这个余量重新收紧。
"""

import os

from scripts.evaluate_rag import (
    evaluate_answers_repeated,
    evaluate_retrieval,
    load_golden_set,
)

TOP_K = int(os.getenv("RAG_EVAL_TOP_K", "4"))
MIN_RECALL = float(os.getenv("RAG_MIN_RECALL_AT_K", "0.80"))
MIN_ANSWER_ACCURACY = float(os.getenv("RAG_MIN_ANSWER_ACCURACY", "0.70"))

# 重复采样轮数：1 表示单次采样（结果会漂移，仅用于快速冒烟）
ANSWER_REPEATS = int(os.getenv("RAG_EVAL_REPEAT", "3"))

# 0 表示不限制；answers 模式要调 LLM，可用它控制单次评测成本
_answer_limit = int(os.getenv("RAG_EVAL_ANSWER_LIMIT", "0"))
ANSWER_LIMIT = _answer_limit if _answer_limit > 0 else None


def test_retrieval_recall_at_k_meets_threshold(real_stack):
    report = evaluate_retrieval(load_golden_set(), top_k=TOP_K)
    print(
        f"Recall@{TOP_K}: {report.hits}/{report.evaluated} = {report.recall:.2%}"
        f"（排除 {report.excluded} 条）"
    )

    assert report.evaluated > 0, "没有可评测样本：请先构建知识库"
    assert report.recall >= MIN_RECALL


def test_golden_set_content_is_indexed(real_stack):
    """语料健康度门禁：只卡「目标内容没入库」，不卡名次。

    名次会随 embedding/切块调整而波动，不适合做硬阈值；但黄金集指向的内容如果在
    库里根本不存在，说明构建或切块有缺口，必须直接失败。
    """

    report = evaluate_retrieval(
        load_golden_set(), top_k=TOP_K, diagnose_rank=True
    )
    missing = [
        case.case_id for case in report.cases if case.miss_kind == "missing_from_corpus"
    ]
    oracle = report.oracle_summary() or {}
    print(
        f"语料诊断：期望位置存在 {oracle.get('gold_location_found', 0)}/"
        f"{oracle.get('evaluated', 0)}，候选存在 {oracle.get('gold_candidate_found', 0)}/"
        f"{oracle.get('evaluated', 0)}，最差名次 {oracle.get('max_rank')}"
    )

    assert report.evaluated > 0, "没有可评测样本：请先构建知识库"
    assert not missing, f"黄金集目标内容未入库：{missing}"


def test_answer_accuracy_meets_threshold(real_stack):
    """用多轮采样的平均准确率判定；单轮结果仅供定位，不参与断言。"""

    report = evaluate_answers_repeated(
        load_golden_set(), limit=ANSWER_LIMIT, repeat=ANSWER_REPEATS
    )
    print(
        f"回答准确率（{report.repeats} 轮采样）: mean={report.mean_accuracy:.2%} "
        f"min={report.min_accuracy:.2%} max={report.max_accuracy:.2%}"
        f"（每轮 {report.evaluated} 条，跳过多轮 {report.skipped_multi_turn} 条）"
    )
    if report.unstable_cases:
        print(f"不稳定题目: {report.unstable_cases}")

    assert report.evaluated > 0, "没有可评测样本：请先构建知识库并确认 LLM 可用"
    assert report.mean_accuracy >= MIN_ANSWER_ACCURACY
