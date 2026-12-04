"""Prometheus 指标定义与埋点入口。

职责边界：
- 只有本模块 import `prometheus_client`；业务层（agent / memory）不感知指标库；
- 指标名统一 `cs_` 前缀，label 只放低基数维度（query_type / outcome / status /
  路由模板），绝不能把 session_id、用户问题写进 label，否则时序库会被打爆；
- 指标对象在模块导入时创建一次：prometheus_client 的默认 Registry 不允许重复注册，
  所以这里不做「按需创建」，测试也复用同一批对象（断言用增量而非绝对值）。
"""

from typing import Any, Dict, Tuple

from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

# 分桶按客服场景的常识分布设定：HTTP 多数在秒级内，单轮对话含 LLM 与检索
HTTP_DURATION_BUCKETS = (0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0)
QUERY_DURATION_BUCKETS = (0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 20.0, 60.0)

UNMATCHED_PATH = "unmatched"

REQUEST_TOTAL = Counter(
    "cs_http_requests_total",
    "HTTP 请求总数",
    ("method", "path", "status"),
)
REQUEST_DURATION = Histogram(
    "cs_http_request_duration_seconds",
    "HTTP 请求耗时（秒）",
    ("method", "path"),
    buckets=HTTP_DURATION_BUCKETS,
)
QUERY_TOTAL = Counter(
    "cs_queries_total",
    "客服对话轮次总数",
    ("query_type", "outcome"),
)
QUERY_DURATION = Histogram(
    "cs_query_duration_seconds",
    "单轮对话总耗时（秒，含会话流水落库）",
    ("query_type",),
    buckets=QUERY_DURATION_BUCKETS,
)
CLARIFICATION_TOTAL = Counter(
    "cs_clarifications_total",
    "需要用户补充信息的轮次总数",
    ("query_type",),
)
ESCALATION_TOTAL = Counter(
    "cs_escalations_total",
    "转人工事件投递结果",
    ("delivery",),
)
REJECTED_TOTAL = Counter(
    "cs_rejected_requests_total",
    "被拒绝的请求（会话已关闭或不存在）",
    ("reason",),
)


def route_path(scope: Dict[str, Any]) -> str:
    """把真实路径归一化成路由模板，避免 label 基数爆炸。

    例：/api/v1/sessions/abc123 → /api/v1/sessions/{session_id}；
    未匹配到路由（404）时 `route` 为 None，统一记为 unmatched。
    """

    route = scope.get("route")
    return getattr(route, "path", None) or UNMATCHED_PATH


def record_http_request(method: str, path: str, status_code: int, duration_seconds: float) -> None:
    """记录一次 HTTP 请求（计数 + 耗时）。"""

    REQUEST_TOTAL.labels(method=method, path=path, status=str(status_code)).inc()
    REQUEST_DURATION.labels(method=method, path=path).observe(duration_seconds)


def record_query(query_type: str, outcome: str, duration_seconds: float) -> None:
    """记录一轮对话结果；outcome 取 answered / clarified / escalated。"""

    QUERY_TOTAL.labels(query_type=query_type, outcome=outcome).inc()
    QUERY_DURATION.labels(query_type=query_type).observe(duration_seconds)


def record_clarification(query_type: str) -> None:
    """记录一次澄清（与 record_query 分开，便于单独算澄清率）。"""

    CLARIFICATION_TOTAL.labels(query_type=query_type).inc()


def record_escalation(delivery: str) -> None:
    """记录转人工投递结果；delivery 取 delivered / failed / disabled。"""

    ESCALATION_TOTAL.labels(delivery=delivery).inc()


def record_rejection(reason: str) -> None:
    """记录被拒绝的请求；reason 取 closed / not_found。"""

    REJECTED_TOTAL.labels(reason=reason).inc()


def render_metrics() -> Tuple[bytes, str]:
    """返回 (指标文本, Content-Type)，供 /metrics 端点直接使用。"""

    return generate_latest(), CONTENT_TYPE_LATEST
