"""客服服务领域异常。

约定：
- 内部层（memory / agent 装配）只抛这里的异常，不关心 HTTP；
- 状态码翻译统一在 main.py 的全局异常处理器完成，路由函数不重复写映射。
"""


class CustomerServiceError(Exception):
    """客服服务异常基类。"""


class SessionNotFoundError(CustomerServiceError):
    """会话不存在（未创建、已过期或已删除）。"""

    def __init__(self, session_id: str) -> None:
        self.session_id = session_id
        super().__init__(f"会话不存在或已过期: {session_id}")


class SessionClosedError(CustomerServiceError):
    """会话已结束，不接受新的对话轮次。"""

    def __init__(self, session_id: str) -> None:
        self.session_id = session_id
        super().__init__(f"会话已结束，请创建新会话: {session_id}")


class SessionStoreError(CustomerServiceError):
    """会话存储（Redis 客户端 / checkpoint）访问失败。"""


class WebhookDeliveryError(CustomerServiceError):
    """转人工事件投递失败（旁路副作用，不阻断对话）。"""

