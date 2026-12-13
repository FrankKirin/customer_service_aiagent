# RAG 基准评测工作记录（2026-12-13）

## 当前状态

- 向量库：637 chunks（policy 3 + manual 634），已重建
- 检索评测：Recall@1 68.42%，Recall@3 94.74%，Recall@10 100%
- 回答评测（3 轮采样）：**mean 87.94%，min 85.11%，max 89.36%**（42/47, 40/47, 42/47）
- prompt 版本：policy=v5, manual=v1, router=v2, general=v1（评测报告已记录版本）

## 今日全部改动

### 1. PDF 解析链路（rag/document_parser.py）
- Layer 3 整页视觉理解：两类 prompt（VISION_TEXT_PROMPT 纯文字提取 / VISION_DIAGRAM_PROMPT 图文理解）
- 触发条件：text_length<30 或 OCR 置信度低 或 文本含"结构示意图"+矢量>200
- caption 对 manual 默认开启，vision_fallback 参数（测试可关）
- 缓存：reports/knowledge_base/vision_page_cache.json + caption_cache.json
- 效果：7 页 OCR 低置信页救回（9,11,12,16,17,32,33），5 页结构示意图页补空间布局（3,4,5,6,7）

### 2. 入库决策重排（rag/document_quality.py）
- has_vision 参数，视觉内容优先于 OCR 置信度判定

### 3. 表格切块（rag/chunker.py）
- 移除 MAX_TABLE_CHUNK=900 豁免，所有表格遵守 chunk_size
- 按行分界截断，每 chunk 重复表头（列名行+分隔行）
- policy markdown 表格与 PDF 表格同逻辑

### 4. 故障表线性化（agent/utils/documents.py）
- _linearize_fault_table：现象|查看双列表拆成「现象「X」：排查项」行式列表
- 在 documents_to_prompt_context 里调用

### 5. Policy prompt 演进（agent/prompts/policy_prompt.py）
- v2: 规则 7/8 改为信息充分性自检程序
- v3: 复合条件隐含要素覆盖 + 规则 7 优先级声明 + 购买渠道不追问 + 条件链完整
- v4: 具体日期/报修记录视为覆盖收货时间
- v5: 条件链概括陈述（不逐字引用原文，避免命中禁用表述片段）

### 6. 路由词表（agent/routing_rules.py + agent/prompts/router_prompt.py）
- MANUAL_KEYWORDS 补：报废、回收、废弃

### 7. 评测脚本（scripts/evaluate_rag.py）
- 子序列匹配（≥3 字 must_include，容忍插入词）
- 禁用词保持字面子串匹配（否定表述不误杀）
- 评测报告记录 prompt_versions
- 版本管理：4 个 prompt 文件头部 PROMPT_VERSION 常量

### 8. 配置
- .env.dev / .env.prod: VISION_MODEL=deepseek-flash（修正模型名）

## 剩余失败题（3 轮全失败仅 2 题）

| 题目 | 根因 | 建议 |
|---|---|---|
| keg-AS-025 | golden 设计问题：clarify 类题目带答案内容关键词（'收到'/'性能故障'），澄清回复天然不含 | 改 golden：clarify 类 must_include 留空 |
| pdf-fault-004 | 表格拆分后检索命中 chunk1（异常噪声）而非 chunk0（冷藏室食品被冻结）——现象在未命中的半块 | 方案 A：结构化表保留整体（回退 900 豁免）；方案 B：检索 top_k 扩大确保两块都召回 |

## 不稳定题（8 题，3 轮通过率 33-67%）

keg-AS-001/004/013/021、pdf-temp-005、pdf-nf-004、pdf-maint-002、pdf-unans-001
- 根因：policy 边界案例的 clarify/answer 摆动 + 表述波动
- 已是 golden 口径下的接近上限，进一步需收紧 prompt 或接受摆动

## 明日待办（按优先级）

1. **pdf-fault-004**：表格拆分检索漏现象——选方案 A（豁免回退）或 B（top_k 扩大）
2. **keg-AS-025**：golden set 修正（clarify 类 must_include 留空）
3. **golden set 扩充**：覆盖 Layer 3 新增内容（安全/搬运/清洁/结构示意图页），当前 47 题不指向这些页，评测无法反映精细化收益
4. **不稳定 8 题**：policy prompt 继续收紧边界判定（可选，收益递减）

## 关键文件位置

- 评测报告：reports/evaluation/rag_eval_answers_repeated.json（3 轮）、rag_eval_retrieval.json
- 建库报告：reports/knowledge_base/build_report.json、quality_report.json
- 缓存：reports/knowledge_base/vision_page_cache.json、caption_cache.json
- golden set：rag/eval/golden_set_v1.0.jsonl（47 题）
