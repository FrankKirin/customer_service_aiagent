"""PDF 页面质量检测。

这里只根据页面真实文本、OCR 置信度和页面结构做判断，不猜测或补写业务内容。
判定规则迁移自 raw_data/manual_docs/pdf_quanlity_check.py，并修复了目录页省略号
被当成异常字符、以及“标题 + 页码”残片无法识别的问题。
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal, Sequence

QualitySource = Literal["native", "ocr", "vision", "image_caption"]

# 页码可能单独占一行，也可能出现在标题后面。统一按“整行”删除，避免把正文数字误删。
PAGE_NUMBER_PATTERNS = (
    r"-?\s*\d{1,4}\s*-?",
    r"第\s*\d+\s*页",
    r"\d+\s*/\s*\d+",
    r"page\s+\d+",
)

# 常见中英文标点与排版符号。省略号、间隔号是目录/版面中真实存在的符号，不应算乱码。
ALLOWED_PUNCTUATION = set(
    "，。、；：？！“”‘’（）《》〈〉【】「」『』…·—–－-"
    ",.;:?!()[]{}<>/\\|_=+*%￥$#@&~`^"
    "℃°±×÷≤≥Ω①②③④⑤⑥⑦⑧⑨⑩•▪◆※√→←↑↓"
)


# 单行识别分低于该值，视为这一行不可用
LOW_LINE_SCORE = 0.50
# p10 低于该值，说明这一页最差的那批行已经不可靠
SUSPECT_OCR_P10 = 0.60
# 低分行占比达到该比例，说明这一页存在系统性识别问题
SUSPECT_LOW_LINE_RATIO = 0.10
# 低分行占比达到该比例，说明这一页大部分内容不可用
BROKEN_LOW_LINE_RATIO = 0.20


@dataclass(frozen=True)
class OcrStats:
    """一页 OCR 逐行识别分数的真实统计结果。

    只用均值是不够的: 一页 50 行里 45 行清晰、5 行乱码时均值仍有 0.92，
    脏行照样进索引。因此同时记录最差分位数（p10）和低分行占比，
    让判定落在“最差的那部分行”上，而不是被行数稀释的平均水平。
    """

    line_count: int
    mean: float
    p10: float
    low_ratio: float

    def as_dict(self) -> dict[str, float | int]:
        """写入质量报告时使用的扁平结构。"""
        return {
            "line_count": self.line_count,
            "mean": self.mean,
            "p10": self.p10,
            "low_ratio": self.low_ratio,
        }


def _percentile(sorted_values: Sequence[float], ratio: float) -> float:
    """在已排序序列上做线性插值取分位数。"""
    if not sorted_values:
        return 0.0
    position = ratio * (len(sorted_values) - 1)
    lower = int(position)
    upper = min(lower + 1, len(sorted_values) - 1)
    weight = position - lower
    return sorted_values[lower] * (1.0 - weight) + sorted_values[upper] * weight


def summarize_ocr_scores(scores: Sequence[float]) -> OcrStats | None:
    """把逐行识别分汇总成统计量。

    非数值或超出 0-1 范围的分数不参与统计，不做任何填充假设；
    一个有效分数都没有时返回 None，表示这一页没有 OCR 结果。
    """
    valid: list[float] = []
    for raw_value in scores:
        try:
            score = float(raw_value)
        except (TypeError, ValueError):
            continue
        if 0.0 <= score <= 1.0:
            valid.append(score)

    if not valid:
        return None

    valid.sort()
    low_line_count = sum(1 for score in valid if score < LOW_LINE_SCORE)
    return OcrStats(
        line_count=len(valid),
        mean=round(sum(valid) / len(valid), 4),
        p10=round(_percentile(valid, 0.10), 4),
        low_ratio=round(low_line_count / len(valid), 4),
    )



@dataclass(frozen=True)
class PageQuality:
    """单页质量信息。

    source 表示最终采用哪一层文本；indexed 表示最终是否进入索引；
    skip_reason 只在 indexed=False 时有值，便于构建报告解释“为什么跳过”。
    """

    page: int
    text_length: int
    source: QualitySource = "native"
    ocr_stats: OcrStats | None = None
    issues: tuple[str, ...] = ()
    indexed: bool = True
    skip_reason: str | None = None


def effective_length(text: str) -> int:
    """返回去掉空白后的有效字符数。"""
    return len(re.sub(r"\s", "", text or ""))


def _strip_page_number_lines(text: str) -> str:
    """删除所有“纯页码行”，保留正文行。"""
    kept_lines: list[str] = []
    for line in (text or "").splitlines():
        stripped = line.strip()
        if stripped and any(
            re.fullmatch(pattern, stripped, flags=re.IGNORECASE)
            for pattern in PAGE_NUMBER_PATTERNS
        ):
            continue
        kept_lines.append(line)
    return "\n".join(kept_lines)


def is_page_num_only(text: str) -> bool:
    """判断页面是否只剩页码，或只剩“标题 + 页码”这类无检索价值的残片。"""
    if not (text or "").strip():
        return False
    return effective_length(_strip_page_number_lines(text)) < 10


def _is_allowed_char(char: str) -> bool:
    if char.isalnum() or char.isspace():
        return True
    if "\u4e00" <= char <= "\u9fff":
        return True
    return char in ALLOWED_PUNCTUATION


def is_garbled(text: str) -> bool:
    """判断文本是否乱码。

    替换符/``(cid:N)`` 属于明确的解码失败；其他字符按“异常字符占比”判定。
    目录中的 ``……``、间隔号等合法排版符号已列入白名单，不参与异常字符统计。
    """
    content = text or ""
    total = len(content)
    if total == 0:
        return False

    bad_count = content.count("\ufffd") + len(re.findall(r"\(cid:\d+\)", content))
    weird_count = sum(1 for char in content if not _is_allowed_char(char))
    return bad_count / total > 0.10 or weird_count / total > 0.30


def _ocr_quality_issues(stats: OcrStats) -> list[str]:
    """按 p10 与低分行占比判定 OCR 质量，不使用会被行数稀释的均值。

    两个指标互补：
    - 45 行 0.99 + 5 行 0.30：均值 0.92 看不出问题，low_ratio=10% 能抓到；
    - 20 行里 3 行 0.55：没有低于 0.50 的行（low_ratio=0），p10=0.55 能抓到。
    """
    if stats.p10 < LOW_LINE_SCORE or stats.low_ratio >= BROKEN_LOW_LINE_RATIO:
        return ["low_ocr_confidence", "needs_review"]
    if stats.p10 < SUSPECT_OCR_P10 or stats.low_ratio >= SUSPECT_LOW_LINE_RATIO:
        return ["suspect_ocr", "needs_review"]
    return []


def assess_page_quality(
    text: str,
    page: int,
    *,
    source: QualitySource = "native",
    ocr_stats: OcrStats | None = None,
    has_images: bool = False,
) -> PageQuality:
    """根据一层文本生成页面质量信息，不决定是否入库。"""
    text = text or ""
    length = effective_length(text)
    issues: list[str] = []

    # 先识别“标题 + 页码/纯页码”残片：即使有效字符少于 5 个，也应归为
    # page_num_only，而不是笼统的 blank，构建报告才能解释具体原因。
    if is_page_num_only(text):
        issues.append("page_num_only")
    elif length < 5:
        # 无文本但有图片时标记 image_only，交给 caption 决定是否可索引。
        issues.append("image_only" if has_images else "blank")
    elif is_garbled(text):
        issues.append("garbled")
    elif length < 30:
        issues.append("too_short")

    if source == "ocr" and ocr_stats is not None:
        issues.extend(_ocr_quality_issues(ocr_stats))

    return PageQuality(
        page=page,
        text_length=length,
        source=source,
        ocr_stats=ocr_stats,
        issues=tuple(issues),
    )


def decide_page_indexing(
    quality: PageQuality,
    *,
    has_table: bool = False,
    has_caption: bool = False,
    has_vision: bool = False,
) -> tuple[bool, str | None]:
    """决定这一页是否进入索引，并返回可写入报告的跳过原因。

    判定顺序（图片/视觉内容优先）：
    1. blank / page_num_only / garbled → 跳过（无内容或内容损坏）
    2. has_vision / has_caption → 入库（视觉模型提取成功或有嵌入图片 caption）
    3. too_short / image_only → 有表格或 caption 则入库
    4. low_ocr_confidence / suspect_ocr → 跳过（文字质量不可靠且无视觉内容补充）
    5. 其余 → 入库
    """
    issues = set(quality.issues)

    if "blank" in issues:
        return False, "空白页，无有效文本"
    if "page_num_only" in issues:
        return False, "仅页码或标题+页码残片，无有效正文"
    if "garbled" in issues:
        return False, "文本乱码，未通过质量检测"

    # 视觉内容优先：有整页视觉理解结果或嵌入图片 caption，一定入库。
    if has_vision or has_caption:
        return True, None

    if "too_short" in issues or "image_only" in issues:
        if has_table:
            return True, None
        return False, "有效文本过短且没有表格/图片 caption"

    if "low_ocr_confidence" in issues:
        return False, "OCR 置信度过低，需人工复核"
    if "suspect_ocr" in issues:
        return False, "OCR 置信度偏低，默认不入库"

    return True, None


def with_indexing_decision(
    quality: PageQuality,
    *,
    has_table: bool = False,
    has_caption: bool = False,
    has_vision: bool = False,
) -> PageQuality:
    """返回带有最终入库决策的 PageQuality。"""
    indexed, skip_reason = decide_page_indexing(
        quality, has_table=has_table, has_caption=has_caption, has_vision=has_vision
    )
    return PageQuality(
        page=quality.page,
        text_length=quality.text_length,
        source=quality.source,
        ocr_stats=quality.ocr_stats,
        issues=quality.issues,
        indexed=indexed,
        skip_reason=skip_reason,
    )
