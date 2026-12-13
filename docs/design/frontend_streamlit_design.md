# 阶段7 前端（Streamlit）落地说明

## 1. 目标与边界

- 用 Streamlit 做客服 Agent 的可视化前端，**只通过 HTTP 调用 FastAPI**（`/api/v1`），
  不在 Streamlit 进程里 import agent/api 内部实现；
- 首版范围：聊天 + 会话管理（创建/结束/删除/刷新恢复）+ 引用详情 + 健康检查；
- 首版**非流式**：一轮对话用 spinner 等待完整回答；token 流式留待后续阶段；
- 后端零改动：`main.py`、`api/`、`agent/`、`memory/` 均不动。

## 2. 关键决策（已确认）

| 决策点 | 选择 | 理由 |
|---|---|---|
| 前后端对接 | HTTP 调 FastAPI | 复用 SessionManager、会话锁、Redis checkpoint、异常→状态码契约；前后端可独立启动/部署 |
| 流式输出 | 首版非流式 | 现有图节点均为 `ainvoke` 一次性返回；SSE 需改节点输出与 API，另行立项 |
| 首版范围 | 聊天+会话+引用 | 覆盖核心用户旅程；运维面板、会话列表接口留待后续 |
| 依赖与部署 | 同项目加 `streamlit>=1.40,<2`，先本地跑 | 最省事；代价是后端镜像也会装上 Streamlit（已接受） |

## 3. 分层

```
frontend/app.py        页面编排：健康检查 → 会话恢复/创建 → 历史 → 输入 → 一轮对话
frontend/api_client.py /api/v1 契约封装 + 状态码 → 前端异常翻译
frontend/components.py 展示组件：侧边栏、消息气泡、徽章、引用详情
```

- 前端不 import `api.customer_service_router`（避免把 LangGraph/ChromaDB/Redis 装配带进来）；
- 反序列化复用轻量契约模型：`agent.state.AgentResponse`、`memory.session_store.SessionState/SessionMessage`；
- 组件不持有业务状态；前端不保存消息副本，历史始终以 `GET /messages` 为准。

## 4. 异常翻译约定

| 后端情况 | 前端异常 | UI 行为 |
|---|---|---|
| 连接失败 / 超时 / 503 | `BackendUnavailableError`（503 附 `request_id`） | 保留输入，提供「重试」 |
| 404 | `SessionNotFoundError` | 提示会话过期，引导新建 |
| 409 | `SessionClosedError` | 输入禁用，历史只读 |
| 422 | `InvalidRequestError` | 展示后端 `detail` |
| 响应不符合契约 | `BackendContractError` | 提示接口异常 |
| 其他 HTTP ≥400 | `BackendError` | 通用错误提示 |
| 未归类 `Exception` | 兜底捕获 + `logger.exception` | 页面不裸崩 |

## 5. 会话生命周期

- `session_id` 写入 URL `st.query_params`，刷新页面先 `GET /sessions/{id}` 恢复；
- 404 → 提示过期并新建，不静默续写；
- 关闭 → 历史保留、输入禁用；删除 → 二次确认（checkbox），成功后清 URL 参数；
- `user_id` 仅在创建会话时生效，服务端以首次创建者为准；
- `pending_clarification` 从 `GET /sessions/{id}` 恢复，澄清不设专门端点（同会话下一句即回答澄清）。

## 6. 引用展示约定

- `finalize_node` 已把来源拼进回答正文（"参考来源：…"），正文原样展示，**前端不重复拼接**；
- `source_citations` 只用于「引用详情」折叠面板：来源类型/章节/页码/相关度/引用片段；
- 历史流水只存 `content + query_type`，刷新后结构化引用不可得，只剩正文来源行——
  这是当前 `SessionMessage` 契约的限制，首版不扩展 Redis schema。

## 7. 运行

```bash
# 1. Redis 8+ / Redis Stack（checkpoint 依赖 RedisJSON + RediSearch，缺模块启动即报错）
redis-cli ping

# 2. 后端
APP_ENV=dev uv run uvicorn main:app --host 127.0.0.1 --port 8000

# 3. 前端
BACKEND_BASE_URL=http://127.0.0.1:8000 \
  uv run streamlit run frontend/app.py --server.port 8501
```

## 8. 测试

| 层 | 文件 | 依赖 |
|---|---|---|
| 客户端契约 | `tests/unit/test_frontend_api_client.py` | `httpx.MockTransport`，15 例全绿 |
| HTTP 契约回归 | `tests/e2e/test_api_contract_e2e.py` | fakeredis + 桩对话处理器，6 例全绿 |
| 真实栈手工验收 | 启动后端后按下方清单 | 需要 Redis Stack + 真 LLM + 已构建知识库 |

手工验收清单：政策问题有回答与引用；说明书问题有页码引用；澄清轮同会话续接；
转人工显示标记；刷新恢复历史与 pending；关闭/删除会话行为正确；停后端/停 Redis 有可操作提示。

## 9. 已知限制与后续

- 本地 Redis 缺 RediSearch 时后端按设计直接启动失败（`SessionStoreError`），
  前端会显示启动提示；真实栈验收需 Redis Stack；
- 无登录鉴权（`user_id` 仅为元数据），公网使用前必须加认证；
- 无会话列表接口，侧边栏只管理当前会话；
- Dockerfile 的 `uv sync --frozen` 在 `COPY . .` 之前、构建会失败；compose 的
  `.env` 文件与 chroma 挂载路径也与现状不符——Docker 部署留待后续阶段先修这些；
- 流式输出（`/chat/stream`）、会话列表、运维面板为后续候选，不在首版范围。
