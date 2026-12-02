"""Convierte una mala traza en candidato; nunca la eleva a gold."""

from __future__ import annotations

from typing import Any


def build_dataset_candidate(trace: dict[str, Any], *, score_value: int) -> dict[str, Any]:
    billing = next(
        span
        for span in trace["spans"]
        if span.get("kind") == "generation"
        and span.get("prompt_name") == "meridian-billing-specialist"
    )
    return {
        "candidate_id": "OBS-INC-001-MX-2048",
        "input": {"case_id": "MX-2048", "task": "Review the requested service credit."},
        "observed_output": "Service credit remains pending finance review.",
        "feedback": {"name": "operator_helpful", "value": score_value},
        "provenance": {
            "trace_id": trace["trace_id"],
            "generation_span_id": billing["span_id"],
            "prompt_name": billing["prompt_name"],
            "prompt_version": billing["prompt_version"],
            "source": trace["source"],
        },
        "review_status": "needs_review",
        "gold": False,
    }
