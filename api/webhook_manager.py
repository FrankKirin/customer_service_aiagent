"""转人工事件投递（出站 Webhook）。

设计要点：
- 属于旁路副作用：投递失败只记日志，绝不阻断用户拿到已经生成好的回答；
- 未配置 URL 即禁用，不算错误；
- 用 httpx.AsyncClient 做真异步，并带超时，避免坐席系统抽风拖住客服主链路；
- 用 HMAC-SHA256 对请求体签名，供接收方校验来源。
"""

import hashlib
import hmac
from datetime import datetime, timezone
from typing import Optional

import httpx
from pydantic import BaseModel

from core.logger import logger


class EscalationEvent(BaseModel):
    """转人工事件契约（出站 payload）。"""

    event_type: str = "escalation"
    session_id: str
    question: str
    answer: str
    occurred_at: str
    user_id: Optional[str] = None


class WebhookManager:
    """转人工通知器（目前只有一个出站事件，不做过早的事件总线）。"""

    def __init__(
        self,
        url: Optional[str],
        secret: Optional[str] = None,
        timeout_seconds: int = 5,
        client: Optional[httpx.AsyncClient] = None,
    ) -> None:
        self._url = url
        self._secret = secret
        self._client = client or httpx.AsyncClient(timeout=timeout_seconds)
        # 外部注入的 client 由调用方负责关闭（测试里通常是 MockTransport）
        self._owns_client = client is None

    @property
    def enabled(self) -> bool:
        return bool(self._url)

    async def notify_escalation(
        self,
        session_id: str,
        question: str,
        answer: str,
        user_id: Optional[str] = None,
    ) -> bool:
        """投递一次转人工事件；返回是否投递成功（失败不抛异常）。"""

        if not self.enabled:
            return False

        event = EscalationEvent(
            session_id=session_id,
            question=question,
            answer=answer,
            occurred_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
            user_id=user_id,
        )
        body = event.model_dump_json().encode("utf-8")
        headers = {"Content-Type": "application/json"}
        if self._secret:
            headers["X-CS-Signature"] = self._sign(body)

        try:
            response = await self._client.post(self._url, content=body, headers=headers)
            response.raise_for_status()
        except httpx.HTTPStatusError as e:
            logger.error(
                "转人工事件投递失败：响应非 2xx",
                session_id=session_id,
                status_code=e.response.status_code,
            )
            return False
        except httpx.HTTPError as e:
            logger.error("转人工事件投递失败", session_id=session_id, error=str(e))
            return False
        except Exception as e:  # 兜底：旁路副作用不得影响对话主流程
            logger.exception("转人工事件投递出现未预期错误", session_id=session_id, error=str(e))
            return False

        logger.info("转人工事件已投递", session_id=session_id)
        return True

    def _sign(self, body: bytes) -> str:
        """对请求体做 HMAC-SHA256 签名。"""

        return hmac.new(self._secret.encode("utf-8"), body, hashlib.sha256).hexdigest()

    async def close(self) -> None:
        """释放自建客户端（外部注入的客户端不由本类关闭）。"""

        if not self._owns_client:
            return
        try:
            await self._client.aclose()
        except Exception as e:  # 兜底：关闭失败不应阻断进程退出
            logger.warning("Webhook 客户端关闭失败", error=str(e))
