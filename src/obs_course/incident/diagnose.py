"""Localiza cronológicamente la primera divergencia sin abrir la respuesta."""

from __future__ import annotations

from typing import Any


def _generations(trace: dict[str, Any]) -> list[dict[str, Any]]:
    return sorted(
        (span for span in trace["spans"] if span.get("kind") == "generation"),
        key=lambda span: span.get("start_ms", 0),
    )


def diagnose_incident(
    baseline: dict[str, Any], incident: dict[str, Any], fixed: dict[str, Any]
) -> dict[str, Any]:
    first = None
    base_rows = _generations(baseline)
    incident_rows = _generations(incident)
    fixed_rows = _generations(fixed)
    for base, changed in zip(base_rows, incident_rows, strict=True):
        if base.get("input_tokens") != changed.get("input_tokens") or base.get(
            "prompt_version"
        ) != changed.get("prompt_version"):
            first = (base, changed)
            break
    if first is None:
        raise RuntimeError("La corrida de incidente no contiene divergencia")
    base, changed = first
    fixed_match = next(
        row for row in fixed_rows if row.get("prompt_name") == changed.get("prompt_name")
    )
    return {
        "incident_id": "OBS-INC-001",
        "source": incident["source"],
        "narratable_metrics": incident["narratable_metrics"],
        "response_opened_during_search": False,
        "first_divergence_agent": changed.get("agent_name", "meridian-billing"),
        "first_divergence_span_id": changed["span_id"],
        "baseline_prompt_version": base["prompt_version"],
        "first_divergence_prompt_version": changed["prompt_version"],
        "baseline_input_tokens": base["input_tokens"],
        "incident_input_tokens": changed["input_tokens"],
        "input_token_delta": changed["input_tokens"] - base["input_tokens"],
        "input_token_ratio": round(changed["input_tokens"] / base["input_tokens"], 4),
        "fixed_prompt_version": fixed_match["prompt_version"],
        "fixed_input_tokens": fixed_match["input_tokens"],
        "verification_status": (
            "returned_toward_baseline"
            if fixed_match["input_tokens"] < changed["input_tokens"]
            else "mixed"
        ),
    }
