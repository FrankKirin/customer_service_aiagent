"""页面质量规则单元测试（使用真实 PDF 页面文本）。"""

from pathlib import Path

import pymupdf
import pytest

from rag.document_quality import (
    assess_page_quality,
    decide_page_indexing,
    is_garbled,
    is_page_num_only,
    summarize_ocr_scores,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
MANUAL_FILE = PROJECT_ROOT / "raw_data" / "manual_docs" / "家用冰箱通用说明书_N.30-2-31.pdf"


@pytest.fixture(scope="module")
def page_texts():
    if not MANUAL_FILE.is_file():
        pytest.skip("真实说明书文档不存在")
    document = pymupdf.open(str(MANUAL_FILE))
    try:
        return {page.number + 1: page.get_text("text") or "" for page in document}
    finally:
        document.close()


def test_page_num_only_covers_title_plus_page_number(page_texts):
    assert is_page_num_only(page_texts[8])
    assert is_page_num_only(page_texts[31])


def test_toc_symbols_are_not_treated_as_garbled(page_texts):
    assert not is_garbled(page_texts[2])
    quality = assess_page_quality(page_texts[2], page=2)
    assert "garbled" not in quality.issues


def test_assess_page_quality_records_expected_issues(page_texts):
    assert "too_short" in assess_page_quality(
        page_texts[1], page=1, has_images=False
    ).issues
    assert "page_num_only" in assess_page_quality(
        page_texts[15], page=15, has_images=False
    ).issues


def test_too_short_page_needs_table_or_caption_to_be_indexed():
    quality = assess_page_quality("这是简短页面的一段正文", page=1, has_images=False)

    indexed, reason = decide_page_indexing(quality)
    assert indexed is False
    assert reason
    indexed_with_table, _ = decide_page_indexing(quality, has_table=True)
    assert indexed_with_table is True


def test_blank_page_is_not_indexed():
    quality = assess_page_quality("", page=1, has_images=False)

    assert "blank" in quality.issues
    indexed, reason = decide_page_indexing(quality)
    assert indexed is False
    assert reason == "空白页，无有效文本"


def test_ocr_p10_catches_minority_bad_lines_below_ratio_threshold():
    """3 行只有 0.55：没有低于 0.50 的行，但 p10 已经低于 0.60"""
    stats = summarize_ocr_scores([0.99] * 17 + [0.55] * 3)
    assert stats.low_ratio == 0.0
    assert stats.p10 < 0.60

    quality = assess_page_quality(
        "可识别的正文内容足够长一些", page=8, source="ocr", ocr_stats=stats
    )

    assert "suspect_ocr" in quality.issues
    assert "needs_review" in quality.issues
    assert decide_page_indexing(quality)[0] is False


def test_ocr_low_ratio_catches_dirty_lines_hidden_by_mean():
    """45 行清晰 + 5 行乱码：均值 0.92 看不出问题，低分行占比 10% 能抓到"""
    stats = summarize_ocr_scores([0.99] * 45 + [0.30] * 5)
    assert stats.mean > 0.90

    quality = assess_page_quality(
        "可识别的正文内容足够长一些", page=12, source="ocr", ocr_stats=stats
    )

    assert "suspect_ocr" in quality.issues
    assert decide_page_indexing(quality)[0] is False


def test_ocr_broken_page_is_marked_low_confidence():
    """20 行里 5 行不可用：低分行占比 25%，直接判为不可入库"""
    stats = summarize_ocr_scores([0.95] * 15 + [0.20] * 5)
    assert stats.low_ratio >= 0.20

    quality = assess_page_quality(
        "可识别的正文内容足够长一些", page=9, source="ocr", ocr_stats=stats
    )

    assert "low_ocr_confidence" in quality.issues
    assert "needs_review" in quality.issues
    assert decide_page_indexing(quality)[0] is False


def test_ocr_stats_ignores_invalid_scores_and_returns_none_when_empty():
    assert summarize_ocr_scores([]) is None
    assert summarize_ocr_scores([1.5, -0.1, "非法"]) is None

    stats = summarize_ocr_scores([0.9, "非法", 2.0, 0.7])
    assert stats.line_count == 2
    assert stats.mean == pytest.approx(0.8)


def test_native_page_does_not_use_ocr_stats():
    """原生文本页没有 OCR 结果，不应因为传入统计量就被打上 OCR 问题"""
    stats = summarize_ocr_scores([0.20] * 10)
    quality = assess_page_quality("原生文本足够长的一段正文内容", page=1, ocr_stats=stats)

    assert "low_ocr_confidence" not in quality.issues
    assert "suspect_ocr" not in quality.issues
