# 项目配置文件说明

## 文件说明

### 核心配置文件
- `.env.dev` - 开发环境配置文件
- `.env.prod` - 生产环境配置文件

### 使用方式

1. **复制配置文件**到项目根目录：
   ```bash
   cp /Users/frank/.opencode/plan/.env.dev /Users/frank/Documents/customer_service_aiagent/.env.dev
   cp /Users/frank/.opencode/plan/.env.prod /Users/frank/Documents/customer_service_aiagent/.env.prod
   ```

2. **填写API Key**：
   - 编辑`.env.dev`文件，填入您的：
     - `LLM_API_KEY`: DeepSeek API Key
     - `EMBEDDING_API_KEY`: 硅基流动API Key

3. **启动应用**：
   ```bash
   # 开发环境
   APP_ENV=dev uvicorn main:app --reload
    
   # 生产环境
   APP_ENV=prod uvicorn main:app --host 0.0.0.0 --port 8000
   ```

## 配置项说明

### 关键配置项
| 变量名 | 说明 | 开发环境值 | 生产环境值 |
|--------|------|------------|------------|
| `LLM_MODEL` | DeepSeek模型 | `deepseek-ai/DeepSeek-V4-Flash` | `deepseek-ai/DeepSeek-V4-Flash` |
| `LLM_TIME_OUT` | API超时时间 | 30秒 | 60秒 |
| `MAX_RETRY_TIME` | 重试次数 | 3次 | 5次 |
| `SESSION_TTL_SECONDS` | 会话存活时间 | 86400秒(24小时) | 604800秒(7天) |
| `SESSION_MAX_MESSAGES` | 消息上限 | 50条 | 100条 |
| `LOG_LEVEL` | 日志级别 | INFO | WARNING |
| `LOG_FORMAT` | 日志格式 | console | json |

### 需要填写的配置项
```env
# 在相应文件中填写您的API Keys
LLM_API_KEY=your_deepseek_api_key_here
EMBEDDING_API_KEY=your_siliconflow_api_key_here
WEBHOOK_ESCALATION_URL=your_webhook_url_here  # 生产环境需要
WEBHOOK_SECRET=your_webhook_secret_here       # 生产环境需要
```

## 环境变量优先级

根据`settings.py`的设计，配置文件加载顺序为：
1. `.env.{APP_ENV}`文件（如`.env.dev`）
2. 系统环境变量（优先级更高）

## 注意事项

1. **API Key安全**：
   - 不要在代码仓库中提交真实API Key
   - 建议使用`.env.dev.local`（已加入.gitignore）

2. **Redis配置**：
   - 开发环境默认使用本地Redis
   - 生产环境建议使用密码保护的Redis实例

3. **Webhook配置**：
   - 开发环境可以留空（功能禁用）
   - 生产环境必须配置才能启用转人工功能

## 获取API Key

1. **DeepSeek API Key**：
   - 访问：https://platform.deepseek.com/
   - 注册后创建API Key

2. **硅基流动API Key**：
   - 访问：https://siliconflow.cn/
   - 注册后创建API Key