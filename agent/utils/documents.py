"""检索文档、来源信息和引用的纯函数工具。

原则：
- 来源和引用只能从真实 Document.metadata 构造；
- checkpoint 前把 metadata 规范化为基础类型；
- 没有检索结果时返回空列表，不生成占位来源。
"""

import re
from datetime import date, datetime
from typing import Any, Dict, List, Literal, Optional

from langchain_core.documents import Document
from pydantic import BaseModel, ValidationError

from ..state import Citation, SourceInfo

SourceType = Literal["policy", "manual"]

_USED_SOURCE_PATTERN = re.compile(r"^[Ss]?(\d+)$")
_MAX_CITATION_TEXT = 500
_MAX_CITATIONS = 5


def _to_primitive(value: Any) -> Any:
    """把 metadata 中的第三方对象递归转换成可序列化值。"""

    if isinstance(value, BaseModel):
        return value.model_dump(mode="json")
    if isinstance(value, dict):
        return {str(key): _to_primitive(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_to_primitive(item) for item in value]
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return str(value)


def _normalize_metadata(metadata: Dict[str, Any]) -> Dict[str, Any]:
    return {str(key): _to_primitive(value) for key, value in metadata.items()}


def normalize_documents(documents: List[Document], max_documents: int = 20) -> List[Document]:
    """规范化 metadata，并按 chunk_id 去重。"""

    normalized: List[Document] = []
    seen: set[tuple[Any, ...]] = set()

    for document in documents:
        if not isinstance(document, Document):
            raise TypeError(f"检索结果必须是 Document，实际为 {type(document).__name__}")

        metadata = _normalize_metadata(document.metadata)
        dedupe_key: tuple[Any, ...] = (
            metadata.get("chunk_id")
            or metadata.get("doc_id")
            or metadata.get("source")
            or document.page_content[:80]
        )
        if dedupe_key in seen:
            continue
        seen.add(dedupe_key)
        normalized.append(
            Document(page_content=document.page_content, metadata=metadata)
        )
        if len(normalized) >= max_documents:
            break
    return normalized


def _coerce_page(value: Any) -> Optional[int]:
    if value is None or value == "":
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _coerce_score(value: Any) -> float:
    try:
        score = float(value)
    except (TypeError, ValueError):
        return 0.0
    if 0.0 <= score <= 1.0:
        return round(score, 4)
    return 0.0


def source_info_from_document(
    document: Document, source_type: SourceType
) -> Optional[SourceInfo]:
    """从真实文档 metadata 构造 SourceInfo。"""

    metadata = document.metadata
    raw_source_info = metadata.get("source_info")

    if isinstance(raw_source_info, SourceInfo):
        return raw_source_info
    if isinstance(raw_source_info, dict):
        try:
            return SourceInfo.model_validate(raw_source_info)
        except ValidationError:
            pass

    source_id = (
        metadata.get("document_id")
        or metadata.get("source")
        or metadata.get("file_name")
        or metadata.get("doc_id")
    )
    if not source_id:
        return None

    try:
        return SourceInfo(
            source_id=str(source_id),
            source_type=source_type,
            section=metadata.get("section"),
            page=_coerce_page(metadata.get("page")),
            url=metadata.get("url") or metadata.get("source_url"),
            relevance_score=_coerce_score(metadata.get("relevance_score")),
        )
    except (ValidationError, TypeError, ValueError):
        return None


def _parse_used_source_indexes(
    used_sources: List[str], document_count: int
) -> List[int]:
    """
        输入: 
        处理: 
        输出:
    """
    indexes: List[int] = []
    for item in used_sources:
        if not isinstance(item, str):
            continue
        match = _USED_SOURCE_PATTERN.match(item.strip())
        if not match:
            continue
        index = int(match.group(1)) - 1
        if 0 <= index < document_count and index not in indexes:
            indexes.append(index)
    return indexes


def build_citations(
    used_sources: List[str],
    documents: List[Document],
    source_type: SourceType,
    fallback_count: int = 3,
) -> List[Citation]:
    """根据模型返回的 S1/S2 编号，从真实文档生成引用。

    fallback_count>0 时，如果模型没有返回有效编号，使用本次实际提供给模型的
    前几个文档作为引用；这些仍然是真实检索结果，不是模型编造的内容。
    """

    if not documents:
        return []

    indexes = _parse_used_source_indexes(used_sources, len(documents))
    if not indexes and fallback_count > 0:
        indexes = list(range(min(fallback_count, len(documents))))

    citations: List[Citation] = []
    seen: set[tuple[Any, ...]] = set()
    for index in indexes:
        document = documents[index]
        source = source_info_from_document(document, source_type)
        if source is None:
            continue
        dedupe_key = (source.source_id, source.section, source.page)
        if dedupe_key in seen:
            continue
        seen.add(dedupe_key)
        text = document.page_content.strip()
        if not text:
            continue
        citations.append(
            Citation(
                text=text[:_MAX_CITATION_TEXT],
                source=source,
                start_char=0,
                end_char=min(len(text), _MAX_CITATION_TEXT),
            )
        )
        if len(citations) >= _MAX_CITATIONS:
            break
    return citations


def _linearize_fault_table(content: str) -> str:
    """把说明书故障判定表（现象|查看 双列对排版）拆成行式描述。

    原表格是 4 列密集排版（现象|查看|现象|查看），LLM 难以把用户问题
    映射到表格行；拆成「现象「X」：排查项1；排查项2」后可直接匹配。
    只处理表头含「现象/查看」的表格，其他表格原样保留。
    """
    lines = content.splitlines()
    table_rows = [line for line in lines if line.strip().startswith("|")]
    if len(table_rows) < 3:
        return content

    # 确认是故障判定表：表头行含「现象」和「查看」
    header_cells = [
        c.strip() for c in table_rows[0].strip().strip("|").split("|")
    ]
    if "现象" not in header_cells or "查看" not in header_cells:
        return content

    entries: List[tuple[str, str]] = []  # (现象, 排查项)
    current_left: Optional[str] = None
    current_right: Optional[str] = None

    for line in table_rows:
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        # 跳过分隔行（全是 -/: 的行）
        if all(set(c) <= {"-", ":", " ", ""} for c in cells):
            continue
        # 跳过表头行本身
        if "现象" in cells:
            continue
        # 左半对：cells[0]=现象, cells[1]=查看
        if len(cells) >= 2 and cells[0]:
            current_left = cells[0]
        if len(cells) >= 2 and cells[1] and current_left:
            entries.append((current_left, cells[1]))
        # 右半对：cells[2]=现象, cells[3]=查看
        if len(cells) >= 4 and cells[2]:
            current_right = cells[2]
        if len(cells) >= 4 and cells[3] and current_right:
            entries.append((current_right, cells[3]))

    if not entries:
        return content

    # 合并同一现象的排查项，保持首次出现顺序
    merged: Dict[str, List[str]] = {}
    order: List[str] = []
    for phen, check in entries:
        if phen not in merged:
            merged[phen] = []
            order.append(phen)
        merged[phen].append(check)

    out = ["故障判定表（现象→排查项）："]
    for phen in order:
        checks = "；".join(merged[phen])
        out.append(f"- 现象「{phen}」：{checks}")
    return "\n".join(out)


def documents_to_prompt_context(
    documents: List[Document], max_chars_per_document: int = 1200
) -> str:
    """把真实文档格式化为带 S1/S2 编号的提示词上下文。"""

    blocks: List[str] = []
    for index, document in enumerate(documents, start=1):
        metadata = document.metadata
        lines = [f"[S{index}]"]
        if metadata.get("source"):
            lines.append(f"来源: {metadata['source']}")
        if metadata.get("file_name"):
            lines.append(f"文件: {metadata['file_name']}")
        if metadata.get("section"):
            lines.append(f"章节: {metadata['section']}")
        if metadata.get("page") is not None:
            lines.append(f"页码: {metadata['page']}")
        content = document.page_content.strip()
        # 故障判定表线性化：密集双列表格拆成「现象→排查项」行式描述，
        # 便于 LLM 把用户问题直接映射到对应现象。
        content = _linearize_fault_table(content)
        lines.append(f"内容: {content[:max_chars_per_document]}")
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)

