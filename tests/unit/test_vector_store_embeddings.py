"""embedding 适配器的配置回归：必须发送原文，而不是 tiktoken token id。

背景：OpenAIEmbeddings 默认 check_embedding_ctx_length=True，会先用 tiktoken 编码再
把 token id 发给 API；bge-m3 的分词器是 XLM-RoBERTa 系，收到 cl100k 的 id 后语义会被
破坏（实测同一文本两条路径余弦仅 0.275）。这里把该配置钉死，避免有人顺手删掉。
"""

from types import SimpleNamespace

from rag.vector_store import SiliconFlowEmbeddings


def test_siliconflow_embeddings_sends_raw_text(monkeypatch):
    import rag.vector_store as vector_store

    monkeypatch.setattr(
        vector_store,
        "get_settings",
        lambda: SimpleNamespace(
            EMBEDDING_API_KEY="test-key",
            EMBEDDING_BASE_URL="https://example.invalid/v1",
            EMBEDDING_MODEL="BAAI/bge-m3",
        ),
    )

    embeddings = SiliconFlowEmbeddings()

    assert embeddings.check_embedding_ctx_length is False
