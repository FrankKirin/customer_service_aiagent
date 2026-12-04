### 阶段5 已知遗留（有意留到后续阶段）

1. 会话锁是进程内 `asyncio.Lock`，多 worker 部署前必须换 Redis 分布式锁。
2. checkpoint 与业务流水非事务一致，极端情况下可能少一条流水（靠 `turn_count` 对账）。
3. `USER_ID` 只透传、无鉴权（留阶段7）。
4. TTL 到期即会话消失，回访返回 404（阶段5 不做自动重建）。

### 阶段6 已知遗留（有意留到后续阶段）

1. Prometheus 指标是进程内单例，多 worker 部署时每个进程各算一份，聚合需要改成
   multiprocess 模式（阶段7 与多 worker 部署一起做）。
2. 指标 label 只有低基数维度（method/path/status/query_type/outcome/reason），
   不含租户与知识库版本；当前按单租户假设设计，多租户需重新评估 label 与采集侧。
3. RAG 评测只覆盖单轮可回答样本：多轮样本需先把 history 写入图状态（checkpoint）
   才能评；说明书缺位样本（source_section 为空）无法判定 section 命中，只做人工抽查。
4. `RAG_MIN_RECALL_AT_K` / `RAG_MIN_ANSWER_ACCURACY` 目前是保守默认值
   （0.80 / 0.70），答案评测要调真 LLM、成本高，建议按周跑而不是每次提交都跑。
