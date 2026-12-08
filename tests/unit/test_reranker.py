"""reranker 客户端与检索链路 rerank 接入的单元测试。

HTTP 层全部用假客户端，不发起真实 API 调用；get_settings 用 monkeypatch 注入。
"""

from __future__ import annotations

import asyncio
from types import SimpleNamespace

import httpx
from langchain_core.documents import Document

from rag import vector_store as vs_module
from rag.reranker import SiliconFlowReranker
from rag.vector_store import VectorStoreManager


def _doc(text: str) -> Document:
    return Document(page_content=text, metadata={"chunk_id": text, "distance": 0.1})


class _FakeResponse:
    def __init__(self, payload: dict) -> None:
        self._payload = payload

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict:
        return self._payload


class _FakeSyncClient:
    def __init__(self, payload: dict | None = None, error: Exception | None = None) -> None:
        self.payload = payload
        self.error = error
        self.closed = False

    def post(self, url, headers=None, json=None):
        if self.error is not None:
            raise self.error
        return _FakeResponse(self.payload)

    def close(self):
        self.closed = True


class _FakeAsyncClient:
    def __init__(self, payload: dict | None = None, error: Exception | None = None) -> None:
        self.payload = payload
        self.error = error
        self.closed = False

    async def post(self, url, headers=None, json=None):
        if self.error is not None:
            raise self.error
        return _FakeResponse(self.payload)

    async def aclose(self):
        self.closed = True


def _rerank_payload(scores: dict[int, float]) -> dict:
    return {
        "id": "rerank-1",
        "results": [
            {"index": index, "relevance_score": score, "document": {"text": f"doc{index}"}}
            for index, score in scores.items()
        ],
        "tokens": {"input_tokens": 10, "output_tokens": 0},
    }


# --------------------------------------------------------------------- 同步 rerank
def test_rerank_reorders_and_truncates():
    documents = [_doc(f"doc{i}") for i in range(5)]
    reranker = SiliconFlowReranker(
        client=_FakeSyncClient(_rerank_payload({4: 0.99, 2: 0.8, 0: 0.1}))
    )

    ranked = reranker.rerank("query", documents, top_n=3)

    assert [document.page_content for document in ranked] == ["doc4", "doc2", "doc0"]
    assert len(ranked) == 3


def test_rerank_fail_open_on_api_error():
    documents = [_doc(f"doc{i}") for i in range(3)]
    reranker = SiliconFlowReranker(client=_FakeSyncClient(error=httpx.ConnectError("boom")))

    ranked = reranker.rerank("query", documents)

    assert [document.page_content for document in ranked] == ["doc0", "doc1", "doc2"]


def test_rerank_fail_open_on_invalid_index():
    documents = [_doc(f"doc{i}") for i in range(3)]
    payload = _rerank_payload({99: 0.9})  # index 越界
    reranker = SiliconFlowReranker(client=_FakeSyncClient(payload))

    ranked = reranker.rerank("query", documents)

    assert [document.page_content for document in ranked] == ["doc0", "doc1", "doc2"]


def test_rerank_posts_expected_payload():
    captured: dict = {}

    class _CapturingClient(_FakeSyncClient):
        def post(self, url, headers=None, json=None):
            captured["url"] = url
            captured["headers"] = headers
            captured["json"] = json
            return super().post(url, headers=headers, json=json)

    reranker = SiliconFlowReranker(
        base_url="https://example.test/v1",
        api_key="test-key",
        model="test-rerank-model",
        client=_CapturingClient(_rerank_payload({0: 0.9})),
    )
    reranker.rerank("查询文本", [_doc("doc0")], top_n=1)

    assert captured["url"] == "https://example.test/v1/rerank"
    assert captured["headers"]["Authorization"] == "Bearer test-key"
    assert captured["json"]["model"] == "test-rerank-model"
    assert captured["json"]["query"] == "查询文本"
    assert captured["json"]["documents"] == ["doc0"]
    assert captured["json"]["top_n"] == 1


# --------------------------------------------------------------------- 异步 rerank
def test_arerank_reorders():
    async def scenario():
        documents = [_doc(f"doc{i}") for i in range(3)]
        reranker = SiliconFlowReranker(client=_FakeAsyncClient(_rerank_payload({2: 0.9, 0: 0.2})))
        return await reranker.arerank("query", documents)

    ranked = asyncio.run(scenario())

    assert [document.page_content for document in ranked] == ["doc2", "doc0", "doc1"]


def test_arerank_fail_open_on_api_error():
    async def scenario():
        documents = [_doc(f"doc{i}") for i in range(3)]
        reranker = SiliconFlowReranker(client=_FakeAsyncClient(error=httpx.ReadTimeout("slow")))
        return await reranker.arerank("query", documents)

    ranked = asyncio.run(scenario())

    assert [document.page_content for document in ranked] == ["doc0", "doc1", "doc2"]


# ------------------------------------------------------------------- 检索链路接入
def _manager_with(monkeypatch, reranker: object, *, enabled: bool, candidates: int):
    manager = object.__new__(VectorStoreManager)
    manager.reranker = reranker
    monkeypatch.setattr(
        vs_module,
        "get_settings",
        lambda: SimpleNamespace(RERANK_ENABLED=enabled, RERANK_CANDIDATES=candidates),
    )
    return manager


def test_fetch_k_expands_pool_when_enabled(monkeypatch):
    manager = _manager_with(monkeypatch, reranker=None, enabled=True, candidates=30)
    assert manager._fetch_k(5) == 30
    assert manager._fetch_k(40) == 40

    manager = _manager_with(monkeypatch, reranker=None, enabled=False, candidates=30)
    assert manager._fetch_k(5) == 5


class _ReverseReranker:
    """假 reranker：把候选倒序后截断到 top_n。"""

    def __init__(self) -> None:
        self.calls = 0

    def rerank(self, query, documents, top_n=None):
        self.calls += 1
        return list(reversed(documents))[: top_n if top_n is not None else None]

    async def arerank(self, query, documents, top_n=None):
        return self.rerank(query, documents, top_n)


def test_apply_rerank_truncates_and_marks_documents(monkeypatch):
    reranker = _ReverseReranker()
    manager = _manager_with(monkeypatch, reranker, enabled=True, candidates=30)
    documents = [_doc(f"doc{i}") for i in range(5)]

    ranked = manager._apply_rerank("manual_docs", "query", documents, top_k=3)

    assert [document.page_content for document in ranked] == ["doc4", "doc3", "doc2"]
    assert all(document.metadata["reranked"] is True for document in ranked)
    assert all("relevance_score" not in document.metadata for document in ranked)
    assert reranker.calls == 1


def test_search_end_to_end_expands_pool_and_reranks(monkeypatch):
    """_search 完整链路：粗排按 fetch_k 取回 → rerank 截断回 top_k。"""

    class _FakeCollection:
        def __init__(self) -> None:
            self.queries: list[dict] = []

        def similarity_search_with_score(self, query, k, filter=None):
            self.queries.append({"query": query, "k": k})
            return [(_doc(f"doc{i}"), 0.5) for i in range(k)]

    reranker = _ReverseReranker()
    manager = _manager_with(monkeypatch, reranker, enabled=True, candidates=30)
    collection = _FakeCollection()

    ranked = manager._search(
        collection, "manual_docs", "query", None, top_k=5
    )

    assert collection.queries[0]["k"] == 30  # 粗排取回候选池
    assert [document.page_content for document in ranked] == [
        f"doc{i}" for i in (29, 28, 27, 26, 25)
    ]
    assert reranker.calls == 1


def test_aapply_rerank_truncates(monkeypatch):
    reranker = _ReverseReranker()
    manager = _manager_with(monkeypatch, reranker, enabled=True, candidates=30)
    documents = [_doc(f"doc{i}") for i in range(5)]

    async def scenario():
        return await manager._aapply_rerank("manual_docs", "query", documents, top_k=3)

    ranked = asyncio.run(scenario())

    assert [document.page_content for document in ranked] == ["doc4", "doc3", "doc2"]


def test_apply_rerank_skipped_when_disabled_or_pool_small(monkeypatch):
    reranker = _ReverseReranker()
    manager = _manager_with(monkeypatch, reranker, enabled=False, candidates=30)
    documents = [_doc(f"doc{i}") for i in range(5)]

    assert manager._apply_rerank("manual_docs", "query", documents, top_k=3) is documents
    assert reranker.calls == 0

    manager = _manager_with(monkeypatch, reranker, enabled=True, candidates=30)
    small_pool = [_doc("only")]
    assert manager._apply_rerank("manual_docs", "query", small_pool, top_k=3) is small_pool
    assert reranker.calls == 0


def test_settings_expose_rerank_config(monkeypatch):
    from settings import Settings

    values = {
        "LLM_BASE_URL": "https://llm.test",
        "LLM_API_KEY": "k",
        "LLM_TIME_OUT": "10",
        "MAX_RETRY_TIME": "3",
        "EMBEDDING_BASE_URL": "https://embed.test",
        "EMBEDDING_API_KEY": "ek",
    }
    for key, value in values.items():
        monkeypatch.setenv(key, value)
    monkeypatch.setenv("APP_ENV", "does-not-exist")  # 强制走环境变量，不读任何 .env 文件

    settings = Settings()
    assert settings.RERANK_ENABLED is True
    assert settings.RERANK_MODEL == "BAAI/bge-reranker-v2-m3"
    assert settings.RERANK_CANDIDATES == 30
