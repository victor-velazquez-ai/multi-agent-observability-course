from __future__ import annotations

from obs_course.meridian.graph import run_offline_case
from obs_course.meridian.tools import billing_context, communication_context, tracking_context


def test_specialists_receive_distinct_minimum_context() -> None:
    tracking = set(tracking_context())
    billing = set(billing_context())
    communication = set(communication_context())
    assert "timeline" not in tracking | billing | communication
    assert "refund_requested_usd" in billing
    assert "refund_requested_usd" not in tracking | communication


def test_offline_graph_keeps_sensitive_effect_pending() -> None:
    result = run_offline_case()
    assert result["billing_result"]["requires_human_review"] is True
    assert result["billing_result"]["approval_status"] == "pending finance review"
