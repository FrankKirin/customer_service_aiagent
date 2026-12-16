import os
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file_encoding="utf-8",
        extra="ignore",     # Settings中没有定义的配置字段会被忽略
    )

    LLM_BASE_URL: str
    # 测试契约要求缺省时可回退到默认模型；真实环境仍可由 .env 覆盖
    LLM_MODEL: str = "deepseek-ai/DeepSeek-V3.2"
    LLM_API_KEY: str
    LLM_TIME_OUT: int          # 必填, 在 .env.{APP_ENV} 中提供
    MAX_RETRY_TIME: int

    # LLM 采样温度（固定后评测基线可复现，门禁阈值可据此收紧）：
    # 路由是结构化分类输出，低温保证 query_type/confidence 判定稳定；
    # 回答生成面向用户，中温保留自然度。
    LLM_TEMPERATURE_ROUTER: float = 0.0
    LLM_TEMPERATURE_ANSWER: float = 0.2

    # Embedding模型接入
    EMBEDDING_BASE_URL: str
    EMBEDDING_API_KEY: str
    EMBEDDING_MODEL: str = "BAAI/bge-m3"

    # Rerank（粗排候选精排）接入；与 embedding 共用硅基流动账号
    RERANK_ENABLED: bool = True               # 总开关，false 时退化为纯粗排
    RERANK_MODEL: str = "BAAI/bge-reranker-v2-m3"
    RERANK_CANDIDATES: int = 30               # 粗排候选池大小（>= top_k 时才触发 rerank）

    # 混合检索（dense + sparse 双通道 RRF 融合）：精确参数条款（铭牌/三孔插座）
    # 在 dense 语义检索里被字面重叠多的泛条目挤到池外，sparse 关键词命中通道补位。
    HYBRID_RETRIEVAL_ENABLED: bool = True     # 总开关，false 时退回纯 dense

    # 图片 caption 可选视觉模型；未配置时 --caption-images 会明确报错
    VISION_MODEL: str | None = None

    # 会话持久化：Redis 8+ 或 Redis Stack（checkpoint 依赖 RedisJSON + RediSearch）
    REDIS_URL: str = "redis://localhost:6379/0"
    SESSION_TTL_SECONDS: int = 86400      # 会话与 checkpoint 的存活时间（秒）
    SESSION_MAX_MESSAGES: int = 50        # 单会话保留的流水条数上限（2 条 = 1 轮）
    REDIS_CA_CERT: str | None = None
    REDIS_PASSWORD: str | None = None

    # 转人工 Webhook（出站）；未配置 URL 时功能禁用
    WEBHOOK_ESCALATION_URL: str | None = None
    WEBHOOK_SECRET: str | None = None
    WEBHOOK_TIMEOUT_SECONDS: int = 5

    # 转人工话术里固定附带的客服热线。
    # 真实数据来源：raw_data/policy_docs/售后服务政策.md「全国客户服务热线 400-8866-191」。
    # 之所以放进配置而不是靠检索：热线是固定事实，不该因为 top-k 没召回那一小段就丢失联系方式。
    SUPPORT_PHONE: str = "400-8866-191"

    # 可观测性：日志级别与形态（console 便于开发，json 便于日志平台采集）
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "console"
    METRICS_ENABLED: bool = True          # /metrics 指标端点开关


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    env = os.getenv("APP_ENV", "dev")
    return Settings(_env_file=f".env.{env}")
