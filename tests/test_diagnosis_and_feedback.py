from __future__ import annotations

from obs_course.feedback.dataset_candidates import build_dataset_candidate
from obs_course.incident.diagnose import diagnose_incident
from obs_course.telemetry.fixtures import fixture_trace


def test_diagnosis_finds_billing_before_reading_output() -> None:
    result = diagnose_incident(fixture_trace("v1"), fixture_trace("v2"), fixture_trace("v3"))
    assert result["first_divergence_agent"] == "meridian-billing"
    assert result["first_divergence_prompt_version"] == "v2"
    assert result["response_opened_during_search"] is False


def test_feedback_becomes_review_candidate_not_gold() -> None:
    candidate = build_dataset_candidate(fixture_trace("v2"), score_value=0)
    assert candidate["review_status"] == "needs_review"
    assert candidate["gold"] is False
    assert candidate["provenance"]["trace_id"]
