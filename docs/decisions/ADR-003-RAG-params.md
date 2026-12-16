# ADR-002: RAG参数

## 背景
项目的RAG每个参数不应该是拍脑袋决定的，记录参数及其背后原因

## 考虑过的方案

## 最终决策
| 参数 | 值 | 设定原因 |
| --- | --- | --- |
| EMBEDDING_MODEL | BAAI/bge-m3 | 多语言 embedding，支持中文；硅基流动 API 可用。最初因 langchain 默认 tiktoken token id 破坏 bge-m3 语义（余弦 0.275），修复为发原文 |
| CHUNK_SIZE | 500 字 | 说明书 chunk 平均 426 字；500 字在"信息密度"和"embedding 语义完整"间平衡——太短丢上下文、太长稀释关键词 |
| CHUNK_OVERLAP | 50 字 | 切块边界处的句子不至于被腰斩——50 字约一个短句，够恢复跨块语义 |
| DEFAULT_MIN_CHARS | 120 字 | 过短块（如页码残片 12 字）合并到相邻块；120 字约 2-3 句，低于此无独立检索价值 |
| RERANK_ENABLED | True | 粗排（embedding）把答案块排到 11-19 名是常态，reranker cross-encoder 能捞回——实测 4 条失败全解决 |
| RERANK_CANDIDATES | 30 | 失败名次 11-19，30 留足余量；policy 仅 3 块自动跳过 rerank（零开销） |
| RERANK_MODEL | BAAI/bge-reranker-v2-m3 | 与 embedding 同系列，cross-encoder 对"精确条款 vs 泛条目"区分度好 |
| HYBRID_RETRIEVAL_ENABLED | True | dense 语义检索对"铭牌/三孔插座"这类精确参数词不敏感（字面重叠多的泛条目占前 25），sparse 关键词命中补位——safe-001 从 1/10 稳定到 10/10 |
| MANUAL_TOP_K | 8 | 检索返回 8 块进 manual 子图 prompt——平衡"信息充分"和"prompt 长度/成本" |
| LLM_TEMPERATURE_ROUTER | 0.0 | 路由是结构化分类（query_type/confidence/slots），低温保证判定稳定——评测不稳定题从 8 条降到边界案例 |
| LLM_TEMPERATURE_ANSWER | 0.2 | 回答生成面向用户，保留自然度；0.2 足够让措辞稳定（golden 关键词命中），又不至于完全模板化 |
| OCR 回退 | manual 默认开启 | 扫描版说明书第 8-17 页安全正文只有图像，不开 OCR 会整节缺失 |
| Layer 3 视觉理解 | manual 默认开启 | OCR 置信度不达标的 7 页（9/11/12/16/17/32/33）+ 结构示意图页（3-7）靠 VLM 救回 |
| 繁简归一化 | OpenCC t2s | OCR 把简体识别成繁体（"安全註意事項"），不归一化会与用户简体提问、golden 关键词字面不匹配 |

## 原因

## 影响
RAG检索和Agent生成性能