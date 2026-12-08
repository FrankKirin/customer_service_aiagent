"""硅基流动 Rerank（重排序）客户端。

Rerank 用 cross-encoder 对粗排候选做精排，捞回「库内存在但排序过低」的块。
约定：
- 端点 POST {EMBEDDING_BASE_URL}/rerank，Bearer 认证（官方文档：/v1/rerank）；
- 失败必须 fail-open：API 异常或响应非法时返回粗排原序，检索链路不因 rerank 中断；
- 同步 rerank() 与真异步 arerank()（httpx 异步客户端，不阻塞事件循环）。
"""

from __future__ import annotations

import time
from typing import Any, List, Optional, Sequence

import httpx
from langchain_core.documents import Document

from core.logger import logger
from settings import get_settings

RERANK_TIMEOUT_SECONDS = 10


class SiliconFlowReranker:
    """硅基流动 rerank API 适配器；粗排候选精排后返回按相关度降序的文档列表。"""

    def __init__(
        self,
        *,
        base_url: Optional[str] = None,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        timeout: float = RERANK_TIMEOUT_SECONDS,
        client: Optional[Any] = None,
    ) -> None:
        settings = get_settings()
        self.base_url = (base_url or settings.EMBEDDING_BASE_URL).rstrip("/")
        self.api_key = api_key or settings.EMBEDDING_API_KEY
        self.model = model or settings.RERANK_MODEL
        self.timeout = timeout
        self._client = client  # 注入点（测试用）；为 None 时自建

    # ------------------------------------------------------------------ 同步
    def rerank(
        self, query: str, documents: Sequence[Document], top_n: Optional[int] = None
    ) -> List[Document]:
        """按 cross-encoder 相关度重排文档；失败时返回粗排原序（fail-open）。"""

        if not documents:
            return []
        started = time.monotonic()
        texts = [document.page_content or "" for document in documents]
        payload: dict[str, Any] = {
            "model": self.model,
            "query": query,
            "documents": list(texts),
        }
        if top_n is not None:
            payload["top_n"] = top_n

        try:
            response = self._post(payload)
            scored = _scored_documents(documents, response)
        except (httpx.HTTPError, ValueError) as e:
            logger.warning("rerank 失败，回退粗排原序", error=str(e), candidates=len(texts))
            return list(documents)

        ranked = _rank_by_scores(documents, scored)
        logger.info(
            "rerank 完成",
            model=self.model,
            candidates=len(documents),
            returned=len(ranked),
            elapsed_ms=round((time.monotonic() - started) * 1000, 1),
        )
        return ranked[:top_n] if top_n is not None else ranked

    def _post(self, payload: dict[str, Any]) -> dict[str, Any]:
        client = self._client or httpx.Client(timeout=self.timeout)
        try:
            response = client.post(
                f"{self.base_url}/rerank",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json=payload,
            )
            response.raise_for_status()
            data = response.json()
        finally:
            if self._client is None:
                client.close()
        return _validated_results(data)

    # ------------------------------------------------------------------ 异步
    async def arerank(
        self, query: str, documents: Sequence[Document], top_n: Optional[int] = None
    ) -> List[Document]:
        """异步精排；失败时返回粗排原序（fail-open）。"""

        if not documents:
            return []
        texts = [document.page_content or "" for document in documents]
        payload: dict[str, Any] = {
            "model": self.model,
            "query": query,
            "documents": list(texts),
        }
        if top_n is not None:
            payload["top_n"] = top_n

        client = self._client or httpx.AsyncClient(timeout=self.timeout)
        try:
            response = await client.post(
                f"{self.base_url}/rerank",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json=payload,
            )
            response.raise_for_status()
            data = response.json()
        except (httpx.HTTPError, ValueError) as e:
            logger.warning("rerank 失败(异步)，回退粗排原序", error=str(e), candidates=len(texts))
            return list(documents)
        finally:
            if self._client is None:
                await client.aclose()

        try:
            scored = _scored_documents(documents, _validated_results(data))
        except ValueError as e:
            logger.warning("rerank 响应非法，回退粗排原序(异步)", error=str(e))
            return list(documents)

        ranked = _rank_by_scores(documents, scored)
        logger.info(
            "rerank 完成(异步)",
            model=self.model,
            candidates=len(documents),
            returned=len(ranked),
        )
        return ranked[:top_n] if top_n is not None else ranked


def _validated_results(data: Any) -> List[dict[str, Any]]:
    """校验 rerank 响应：results 必须非空、index 合法且互不重复。"""

    results = (data or {}).get("results") or []
    if not results:
        raise ValueError("rerank 响应缺少 results")
    indexes = [item.get("index") for item in results]
    if any(not isinstance(index, int) for index in indexes):
        raise ValueError(f"rerank 响应 index 非法: {indexes}")
    if len(set(indexes)) != len(indexes):
        raise ValueError(f"rerank 响应 index 重复: {indexes}")
    return results


def _scored_documents(
    documents: Sequence[Document], results: Sequence[dict[str, Any]]
) -> List[tuple[Document, float]]:
    """按下标把候选文档与 rerank 分数配对；越界 index 显式报错。"""

    scored: List[tuple[Document, float]] = []
    for item in results:
        index = item["index"]
        if not 0 <= index < len(documents):
            raise ValueError(f"rerank 响应 index 越界: {index}")
        scored.append((documents[index], float(item.get("relevance_score") or 0.0)))
    return scored


def _rank_by_scores(
    documents: Sequence[Document], scored: Sequence[tuple[Document, float]]
) -> List[Document]:
    """按分数降序返回；未拿到分数的候选保持粗排原序排在末尾。"""

    scored_index = {id(document): score for document, score in scored}
    return sorted(
        documents,
        key=lambda document: scored_index.get(id(document), float("-inf")),
        reverse=True,
    )
