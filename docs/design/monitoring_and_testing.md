# 监控与测试体系（阶段6）

阶段6 的目标是「出问题能被看见，改了代码能被拦住」。本文记录指标、日志、
测试分层的口径，以及有意留到阶段7 的部分。

## 1. 范围

已落地：

- 请求级可观测性：每个 HTTP 请求一个 `request_id`，贯穿日志并可回传客户端；
- Prometheus 指标：HTTP 维度 + 业务维度（对话结果、澄清、转人工、拒绝）；
- `/metrics` 抓取端点，可用 `METRICS_ENABLED=false` 关闭；
- 结构化日志：console（开发）/ json（生产）两种形态，级别可配；
- 测试分层：单元 → 集成 → e2e（默认组）→ e2e（真栈组）→ RAG 效果评测。

不做（留阶段7）：

- 多 worker 下的指标聚合（需 Prometheus multiprocess 模式）；
- 分布式 Trace（OpenTelemetry）、告警规则、Grafana 面板；
- 鉴权与租户维度指标。

## 2. 指标字典

所有指标统一 `cs_` 前缀，只放低基数 label。**严禁**把 `session_id`、用户问题、
真实 URL 路径写进 label——它们是高基数维度，会撑爆时序库。

| 指标 | 类型 | labels | 含义 | 埋点位置 |
| --- | --- | --- | --- | --- |
| `cs_http_requests_total` | Counter | method / path / status | HTTP 请求数 | `main.request_observability` |
| `cs_http_request_duration_seconds` | Histogram | method / path | HTTP 耗时 | 同上 |
| `cs_queries_total` | Counter | query_type / outcome | 对话轮次数 | `SessionManager.handle_turn` |
| `cs_query_duration_seconds` | Histogram | query_type | 单轮总耗时（含等锁与落库） | 同上 |
| `cs_clarifications_total` | Counter | query_type | 澄清轮次数 | 同上 |
| `cs_escalations_total` | Counter | delivery | 转人工投递结果 | `SessionManager._notify_escalation` |
| `cs_rejected_requests_total` | Counter | reason | 被拒请求（closed / not_found） | `SessionManager` |

字段取值约定：

- `path`：路由模板（`/api/v1/sessions/{session_id}`），未匹配路由记 `unmatched`；
  `/health` 与 `/metrics` 本身不计数，避免探针与抓取频率污染业务曲线；
- `outcome`：`answered` / `clarified` / `escalated`，三者互斥，占比即业务分布；
- `delivery`：`delivered` / `failed` / `disabled`，`disabled` 表示未配置 Webhook，
  不是错误；
- `reason`：`closed`（已关闭会话仍发言）/ `not_found`（session_id 不存在）。

埋点边界：指标只在用例层（`api/session_manager.py`）和 HTTP 边界（`main.py`）
记录，`agent/`、`memory/`、节点与工具层**不 import** `prometheus_client`。
这样替换监控方案时不需要动业务代码。

`query_type` 直接取 `AgentResponse.query_type`，因此路由预测错时指标也能反映出来。

## 3. 日志规范

配置入口：`core/logger.py:configure_logging(level, fmt)`，进程启动时由
`main.lifespan` 按 settings 调用；`logger` 仍是模块级单例，业务代码无需改动。

| 配置项 | 取值 | 说明 |
| --- | --- | --- |
| `LOG_LEVEL` | DEBUG / INFO / WARNING / ERROR | 非法值回落 INFO |
| `LOG_FORMAT` | console / json | console 带颜色便于本地阅读；json 供日志平台采集 |

`json` 形态示例（单行）：

```json
{"event": "会话已创建", "request_id": "9f2c…", "level": "info", "timestamp": "2026-11-30 21:13:32"}
```

字段约定：

- `event`：稳定的中文短句，**不要**拼接变量（变量放独立字段，便于按 event 聚合）；
- `request_id`：中间件从 `X-Request-ID` 继承或生成 `uuid4().hex`，并写回响应头，
  客户端报障时可直接定位整条链路；
- `session_id`：会话相关日志必须带，便于按会话回放；
- `error`：异常信息文本；堆栈用 `logger.exception` 自动带上；
- 请求结束时中间件调用 `clear_request_context()`，防止 request_id 串到下一条请求。

## 4. 测试分层

| 层级 | 目录 | 依赖 | 运行命令 | 职责 |
| --- | --- | --- | --- | --- |
| 单元 | `tests/unit/` | 无外部依赖 | `pytest tests/unit -q` | 纯逻辑：节点、工具、State 契约、指标/日志/缓存 |
| 集成 | `tests/integration/` | 真实知识库或 fakeredis | `pytest tests/integration -q` | 图装配、Redis 持久化、召回冒烟 |
| e2e 默认组 | `tests/e2e/test_api_contract_e2e.py` | fakeredis + 桩处理器 | `pytest tests/e2e -q` | HTTP 契约、多轮/澄清/转人工旅程、指标可见性 |
| e2e 真栈组 | `tests/e2e/test_real_stack_conversation.py` | Redis 8+/Stack + 真 LLM + 知识库 | `RUN_E2E=1 pytest tests/e2e -q` | 真模型输出、跨进程续聊 |
| RAG 效果 | `tests/e2e/test_rag_accuracy.py` | 同上 | `RUN_E2E=1 pytest tests/e2e/test_rag_accuracy.py -q` | 召回率与回答质量门禁 |

「桩处理器」的边界：只替换「调用模型」这一步，返回结构真实（`AgentResponse`），
会话存储、流水、澄清状态、指标、异常映射全部走真实实现。模型输出质量不在
e2e 默认组的职责内——那由 RAG 效果评测负责。

真栈组用 `real_stack` 夹具做前置检查（`RUN_E2E=1` → Redis 可连 → 知识库非空），
缺任何一项整组 skip，因此 `pytest tests` 在本地永远可跑。

## 5. RAG 效果评测

入口：`scripts/evaluate_rag.py`（纯函数 + CLI），测试与脚本共用同一份实现。

```bash
# 召回（只调 embedding，成本低）
python -m scripts.evaluate_rag --mode retrieval --top-k 4

# 回答质量（调真 LLM，可用 --limit 控制成本）
python -m scripts.evaluate_rag --mode answers --limit 5

# 两个都跑
python -m scripts.evaluate_rag --mode all
```

报告写到 `reports/evaluation/rag_eval_<mode>.{json,md}`，用于版本间对比。

样本筛选（口径写在脚本 docstring 里，改动需同步本表）：

| 样本类型 | 是否参与召回评测 | 原因 |
| --- | --- | --- |
| 可回答 + 有 source_section | 是 | 有明确章节可判定 |
| 不可回答（answerable=false） | 否 | 本来就查不到，计入会虚低 |
| 说明书缺位（source_section 为空） | 否 | 无法判定 section 命中 |
| 多轮（history 非空） | 否 | 需先把 history 注入图状态 |

命中判定：top-k 中**同一条**文档同时满足 ① section 叶子节点匹配
`source_section`；② `retrieval_keywords` 至少命中 2 个（不足 2 个则全中），
且其中数字/型号类关键词必须命中。

当前基线（2026-11-30，本地 `.chroma_db`，17 条可评样本）：

- Recall@4 = 17/17 = **100%**，Recall@3 同为 100%；
- 排除 9 条（不可回答 6 + 多轮 2 + 无 section 1）。

门禁阈值用环境变量覆盖，避免改代码：

| 变量 | 默认 | 说明 |
| --- | --- | --- |
| `RAG_EVAL_TOP_K` | 4 | 召回 k |
| `RAG_MIN_RECALL_AT_K` | 0.80 | 召回率下限（基线 100%，留下跌空间但能发现退化） |
| `RAG_MIN_ANSWER_ACCURACY` | 0.70 | 回答准确率下限，**待按首次 answers 基线收紧** |
| `RAG_EVAL_ANSWER_LIMIT` | 0（不限） | 单次评测的 LLM 调用上限 |

## 6. 已知限制

1. 指标为进程内单例：多 worker 时各自统计，Prometheus 侧看到的是多个进程序列，
   需要 multiprocess 模式才能正确聚合（阶段7）。
2. 答案评测依赖真 LLM，输出有随机性：单次不通过不等于回归，建议按周跑并留存报告对比。
3. 多轮样本尚未纳入自动评测，需要先支持把 `history` 写入图状态。
4. `/metrics` 不做鉴权，暴露的是低基数聚合数据；生产部署时应只对监控网段开放。

