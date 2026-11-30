# 阶段5 会话持久化（落地说明）

## 1. 目标与边界

- 图状态从 `InMemorySaver` 迁移到 `AsyncRedisSaver`：进程重启、多实例后仍能续聊。
- 新增会话资源 API（创建/查询/历史/关闭/删除）、对话 API、转人工出站 webhook。
- **零改动**：`agent/` 图逻辑、`process_query`、`AgentResponse`、`OrchestratorState` 契约不变。

## 2. 分层

```
Router（api/customer_service_router.py、api/chat_router.py）
  └── SessionManager（api/session_manager.py，用例编排 + 单会话串行锁）
        ├── AsyncSessionStore（memory/session_store.py，业务视图/流水，不认识图）
        ├── process_query（agent/main_graph.py，图执行，不认识 Redis 键）
        └── WebhookManager（api/webhook_manager.py，旁路通知，失败只告警）
```

- 异常只在 `main.py` 边界翻译成状态码：`SessionNotFound → 404`、`SessionClosed → 409`、
  `ValueError → 422`、`SessionStoreError / openai.APIError → 503`、其他 → `500 + logger.exception`。

## 3. 两套状态（唯一真相源 + 投影副本）

| 数据 | 存放 | 说明 |
| --- | --- | --- |
| 图状态（messages / clarified_info / 待澄清） | `AsyncRedisSaver`，`thread_id = session_id` | **唯一对话真相源**，键前缀由库管理 |
| 会话元数据 | `cs:session:{id}:meta`（STRING/JSON） | 展示与审计：`turn_count`、`pending_clarification`、`status` |
| 对话流水 | `cs:session:{id}:messages`（LIST/JSON） | 一次 pipeline：RPUSH + LTRIM + EXPIRE + 元数据更新 |

一致性策略：checkpoint 与流水**不做跨库事务**，流水写入失败只告警不回滚（回答已生成），
极端情况下可能少一条流水，靠 `turn_count` 对账。

## 4. API 契约

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| POST | `/api/v1/sessions` | 创建会话，body `{user_id?}`，返回 `SessionState`（201） |
| GET | `/api/v1/sessions/{session_id}` | 会话元数据（含 `pending_clarification`，供前端断点恢复） |
| GET | `/api/v1/sessions/{session_id}/messages?limit=` | 最近若干条流水 |
| POST | `/api/v1/sessions/{session_id}/close` | 关闭会话（保留历史，后续对话 409） |
| DELETE | `/api/v1/sessions/{session_id}` | 删除会话（业务键 + 图 checkpoint 一并清理，204） |
| POST | `/api/v1/chat` | 一轮对话，返回 `{session_id, turn_index, result: AgentResponse, pending_clarification}` |
| POST | `/chat` | 旧契约，保持返回 `AgentResponse`；装配了 SessionManager 时内部复用同一编排 |
| GET | `/health` | 探针：`{status, redis, graph}` |

澄清不设专门端点：同一 `session_id` 的下一句话即「回答澄清」，前端用
`GET /api/v1/sessions/{id}` 的 `pending_clarification` 恢复现场。

## 5. 配置（全部有默认值，可只填 `.env.{APP_ENV}`）

| 变量 | 默认 | 说明 |
| --- | --- | --- |
| `REDIS_URL` | `redis://localhost:6379/0` | 会话视图与 checkpoint 共用 |
| `REDIS_PASSWORD` | `None` | 无密码时留空 |
| `SESSION_TTL_SECONDS` | `86400` | 秒；checkpoint 侧换算为分钟（`max(1, //60)`） |
| `SESSION_MAX_MESSAGES` | `50` | 单会话保留流水条数（2 条 = 1 轮） |
| `WEBHOOK_ESCALATION_URL` | `None` | 为空则禁用转人工通知 |
| `WEBHOOK_SECRET` | `None` | HMAC-SHA256 签名密钥（`X-CS-Signature`） |
| `WEBHOOK_TIMEOUT_SECONDS` | `5` | 出站超时，避免拖住主链路 |

## 6. 部署前提（硬性）

必须 **Redis 8+ 或 Redis Stack**（需 RedisJSON + RediSearch）。
不满足时启动阶段即抛 `SessionStoreError` 并给出明确提示，**不静默降级为内存**——
否则「重启续聊」会变成谎言。

## 7. 并发

`SessionManager` 用按 `session_id` 的 `asyncio.Lock` 把「读 → 跑图 → 写流水」串行化，
**仅单进程有效**；多 worker 部署前必须升级为 Redis 分布式锁。

## 8. 测试

| 层 | 文件 | 依赖 |
| --- | --- | --- |
| 存储 | `tests/unit/test_session_store.py` | `fakeredis`（无 RedisJSON/RediSearch） |
| 编排 | `tests/unit/test_session_manager.py` | fake query_handler + fakeredis + httpx MockTransport |
| HTTP | `tests/unit/test_customer_service_api.py` | `TestClient` + 手动注入 `app.state`，不跑 lifespan |
| 集成 | `tests/integration/test_redis_persistence.py` | 真 Redis（缺失自动 skip；含跨 saver 重建续读） |

## 9. 已知弱点（诚实记录）

1. checkpoint 与业务流水非事务一致，极端可能缺一轮（`turn_count` 可对账）。
2. 会话锁单进程有效，多 worker 前必须升级。
3. TTL 到期会话即消失，回访 404（阶段5 不做自动重建）。
4. `USER_ID` 仅透传无鉴权（留阶段7）。
