"""读取同目录下的 quality_report.json，完整展示 ocr_conf <= 0.7 的记录。

quality_report.json 由同目录的 pdf_quanlity_check.py 生成，结构为数组，
每条记录对应 PDF 的一页，字段：page / source / ocr_conf / eff_len / issues / text。

用法（在任意目录执行均可）：
    python read_quality_report.py
    python read_quality_report.py --threshold 0.6
    python read_quality_report.py --path ./quality_report.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

# 默认读脚本同目录的报告，保证"同一目录下"的语义
REPORT_PATH = Path(__file__).parent / "quality_report.json"
DEFAULT_THRESHOLD = 0.7


def load_records(path: Path) -> List[Dict[str, Any]]:
    """读取质检报告；结构不符合预期时直接报错，不做猜测性修补。"""

    try:
        content = path.read_text(encoding="utf-8")
    except FileNotFoundError as e:
        raise RuntimeError(f"质检报告不存在: {path}") from e
    except UnicodeDecodeError as e:
        raise RuntimeError(f"质检报告不是 UTF-8 编码: {path}") from e
    except OSError as e:
        raise RuntimeError(f"质检报告读取失败: {path} ({e})") from e

    try:
        raw = json.loads(content)
    except json.JSONDecodeError as e:
        raise RuntimeError(f"质检报告不是合法 JSON: {path} ({e})") from e

    if not isinstance(raw, list):
        raise RuntimeError(
            f"质检报告顶层应为数组，实际为 {type(raw).__name__}: {path}"
        )

    records: List[Dict[str, Any]] = []
    for index, item in enumerate(raw):
        if not isinstance(item, dict):
            raise RuntimeError(
                f"第 {index} 条记录不是对象，实际为 {type(item).__name__}"
            )
        records.append(item)
    return records


def read_confidence(record: Dict[str, Any]) -> Optional[float]:
    """取出 ocr_conf；缺失或非数值时返回 None（这类记录不参与阈值比较）。"""

    value = record.get("ocr_conf")
    # bool 是 int 的子类，必须排除，否则 True 会被当成 1.0
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def select_low_confidence(
    records: List[Dict[str, Any]],
    threshold: float,
) -> List[Dict[str, Any]]:
    """筛出 ocr_conf <= threshold 的记录，按页码升序，便于对照 PDF。"""

    hits = [
        record
        for record in records
        if (confidence := read_confidence(record)) is not None
        and confidence <= threshold
    ]
    return sorted(hits, key=lambda record: record.get("page") or 0)


def format_record(record: Dict[str, Any]) -> str:
    """把一条记录完整展开：text 输出全文，其余字段按原样输出。"""

    lines = ["=" * 72]
    for key, value in record.items():
        if key == "text":
            text = str(value)
            lines.append(f"text ({len(text)} 字符):")
            lines.append(text)
        else:
            lines.append(f"{key}: {value}")
    return "\n".join(lines)


def main() -> int:
    """CLI 入口：打印命中数量与每条完整记录。"""

    parser = argparse.ArgumentParser(
        description="展示 quality_report.json 中 ocr_conf 不高于阈值的完整记录"
    )
    parser.add_argument(
        "-t", "--threshold", type=float, default=DEFAULT_THRESHOLD,
        help=f"ocr_conf 阈值，含等于（默认 {DEFAULT_THRESHOLD}）",
    )
    parser.add_argument(
        "-p", "--path", default=str(REPORT_PATH),
        help="质检报告路径（默认取脚本同目录的 quality_report.json）",
    )
    args = parser.parse_args()

    try:
        records = load_records(Path(args.path))
        hits = select_low_confidence(records, args.threshold)

        print(f"报告: {args.path}")
        print(f"总页数: {len(records)}，ocr_conf <= {args.threshold} 的页数: {len(hits)}")
        if not hits:
            print("没有满足条件的记录")
            return 0

        for record in hits:
            print(format_record(record))
        print("=" * 72)
    except RuntimeError as e:
        # 报告缺失、编码或结构异常等可预期问题
        print(f"[错误] {e}", file=sys.stderr)
        return 1
    except Exception as e:  # 兜底：任何未预期异常都要有明确提示，不能静默退出
        print(f"[未知错误] {type(e).__name__}: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

