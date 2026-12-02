"""Replay determinista; sus métricas son fixtures y nunca se narran como live."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from .costs import generation_cost

TRACE_ID = "4f42532d494e432d3030312d4d582048"
ROOT_ID = "0000000000000001"


def _span(
    span_id: str,
    parent_span_id: str | None,
    name: str,
    kind: str,
    start_ms: int,
    duration_ms: int,
    **extra: Any,
) -> dict[str, Any]:
    return {
        "trace_id": TRACE_ID,
        "span_id": span_id,
        "parent_span_id": parent_span_id,
        "name": name,
        "kind": kind,
        "start_ms": start_ms,
        "duration_ms": duration_ms,
        "status": "ok",
        **extra,
    }


def fixture_trace(version: str = "v1") -> dict[str, Any]:
    if version not in {"v1", "v2", "v3"}:
        raise ValueError(version)
    billing_usage = {"v1": (418, 82), "v2": (1036, 83), "v3": (441, 80)}[version]
    condition = {"v1": "baseline", "v2": "incident", "v3": "fixed"}[version]
    usage = {
        "tracking": (382, 68),
        "billing": billing_usage,
        "communication": (356, 70),
    }
    spans = [
        _span(
            ROOT_ID,
            None,
            "meridian.exception.resolve",
            "root",
            0,
            2140,
            case_id="MX-2048",
            conversation_id="mx-2048-review-2026-12-02",
            condition=condition,
        ),
        _span("0000000000000002", ROOT_ID, "invoke_agent meridian-supervisor", "agent", 10, 2110),
    ]
    specs = (
        ("tracking", "0000000000000010", "0000000000000011", "0000000000000012", 80),
        ("billing", "0000000000000020", "0000000000000021", "0000000000000022", 730),
        (
            "communication",
            "0000000000000030",
            "0000000000000031",
            "0000000000000032",
            1430,
        ),
    )
    for name, tool_id, agent_id, generation_id, start in specs:
        input_tokens, output_tokens = usage[name]
        cost = generation_cost(
            uncached_input_tokens=input_tokens,
            output_tokens=output_tokens,
        )["cost_usd"]
        spans.extend(
            [
                _span(
                    tool_id,
                    "0000000000000002",
                    f"execute_tool {name}-specialist",
                    "tool",
                    start,
                    610,
                    tool_name=f"{name}-specialist",
                ),
                _span(
                    agent_id,
                    tool_id,
                    f"invoke_agent meridian-{name}",
                    "agent",
                    start + 15,
                    580,
                    agent_name=f"meridian-{name}",
                ),
                _span(
                    generation_id,
                    agent_id,
                    "chat gpt-6-luna",
                    "generation",
                    start + 30,
                    540,
                    provider="openai",
                    agent_name=f"meridian-{name}",
                    request_model="gpt-6-luna",
                    response_model="gpt-6-luna",
                    prompt_name=f"meridian-{name}-specialist",
                    prompt_version=version if name == "billing" else "v1",
                    input_tokens=input_tokens,
                    output_tokens=output_tokens,
                    cost_usd=cost,
                ),
            ]
        )
    return {
        "schema_version": 1,
        "source": "deterministic_offline_fixture",
        "narratable_metrics": False,
        "trace_id": TRACE_ID,
        "condition": condition,
        "prompt_version": version,
        "spans": deepcopy(spans),
    }


def incident_fixture_comparison() -> dict[str, Any]:
    traces = {version: fixture_trace(version) for version in ("v1", "v2", "v3")}

    def billing(trace: dict[str, Any]) -> dict[str, Any]:
        return next(
            span
            for span in trace["spans"]
            if span.get("kind") == "generation"
            and span.get("prompt_name") == "meridian-billing-specialist"
        )

    rows = {version: billing(trace) for version, trace in traces.items()}
    return {
        "source": "deterministic_offline_fixture",
        "narratable_metrics": False,
        "versions": {
            version: {
                "input_tokens": row["input_tokens"],
                "output_tokens": row["output_tokens"],
                "cost_usd": row["cost_usd"],
            }
            for version, row in rows.items()
        },
        "input_token_ratio_v2_v1": round(
            rows["v2"]["input_tokens"] / rows["v1"]["input_tokens"], 4
        ),
        "input_token_delta_v2_v1": rows["v2"]["input_tokens"] - rows["v1"]["input_tokens"],
        "fixed_input_delta_v3_v1": rows["v3"]["input_tokens"] - rows["v1"]["input_tokens"],
    }
