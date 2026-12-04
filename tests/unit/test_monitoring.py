"""指标埋点单测：验证计数值、label 维度与路由归一化。

断言一律用「增量」：prometheus_client 的 Registry 是进程级单例，
同一次 pytest 进程里前面的用例也会累加计数。
"""

from types import SimpleNamespace

from prometheus_client import REGISTRY

from core import monitoring


def _sample(name: str, **labels) -> float:
    """读当前样本值；样本尚未出现时按 0 处理。"""

    return REGISTRY.get_sample_value(name, labels) or 0.0


def test_record_query_counts_by_query_type_and_outcome():
    before = _sample("cs_queries_total", query_type="policy", outcome="answered")

    monitoring.record_query("policy", "answered", 0.3)

    assert _sample("cs_queries_total", query_type="policy", outcome="answered") == before + 1
    # 耗时直方图的观测次数同步增长
    assert _sample("cs_query_duration_seconds_count", query_type="policy") >= 1


def test_record_clarification_and_rejection_use_own_counters():
    clarified_before = _sample("cs_clarifications_total", query_type="manual")
    closed_before = _sample("cs_rejected_requests_total", reason="closed")

    monitoring.record_clarification("manual")
    monitoring.record_rejection("closed")

    assert _sample("cs_clarifications_total", query_type="manual") == clarified_before + 1
    assert _sample("cs_rejected_requests_total", reason="closed") == closed_before + 1


def test_record_escalation_counts_delivery_outcome():
    before = _sample("cs_escalations_total", delivery="failed")

    monitoring.record_escalation("failed")

    assert _sample("cs_escalations_total", delivery="failed") == before + 1


def test_record_http_request_counts_status_and_duration():
    labels = {"method": "GET", "path": "/api/v1/sessions/{session_id}", "status": "404"}
    before = _sample("cs_http_requests_total", **labels)

    monitoring.record_http_request("GET", labels["path"], 404, 0.02)

    assert _sample("cs_http_requests_total", **labels) == before + 1


def test_route_path_uses_route_template():
    """真实路径里带 session_id 时，必须换成模板，避免 label 基数爆炸。"""

    scope = {"route": SimpleNamespace(path="/api/v1/sessions/{session_id}")}

    assert monitoring.route_path(scope) == "/api/v1/sessions/{session_id}"


def test_route_path_falls_back_when_route_missing():
    assert monitoring.route_path({}) == monitoring.UNMATCHED_PATH


def test_render_metrics_exposes_business_series():
    content, media_type = monitoring.render_metrics()

    assert b"cs_queries_total" in content
    assert media_type.startswith("text/plain")
