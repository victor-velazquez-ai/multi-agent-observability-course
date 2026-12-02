"""Corrida v1/v2/v3 medida con OpenAI y árbol OTel manual."""

from __future__ import annotations

import json
import time
import uuid
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from opentelemetry.trace import SpanKind

from .budget import CachedChatResult, budgeted_openai_chat
from .meridian.tools import (
    billing_context,
    case_record,
    communication_context,
    tracking_context,
)
from .prompts.registry import billing_messages
from .telemetry import genai_attributes as ga
from .telemetry.exporters import ExportBundle, create_export_bundle
from .telemetry.scrub import scrub

SESSION_ID = "mx-2048-review-2026-12-02"
USER_ID = "meridian-ops-07"


def _trace_attributes(version: str) -> dict[str, Any]:
    condition = {"v1": "baseline", "v2": "incident", "v3": "fixed"}[version]
    return {
        ga.CONVERSATION_ID: SESSION_ID,
        "course.condition": condition,
        "course.prompt.version": version,
        "langfuse.session.id": SESSION_ID,
        "langfuse.user.id": USER_ID,
        "langfuse.trace.name": "meridian.exception.resolve",
        "langfuse.trace.tags": ("course-06", "mx-2048", condition),
        "langfuse.trace.metadata.case_id": "MX-2048",
        "langsmith.trace.session_id": SESSION_ID,
        "langsmith.span.tags": f"course-06,mx-2048,{condition}",
        "langsmith.metadata.case_id": "MX-2048",
    }


def _text(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, dict) and isinstance(item.get("text"), str):
                parts.append(item["text"])
        if parts:
            return "\n".join(parts)
    return json.dumps(content, ensure_ascii=False)


def _json_or_text(text: str) -> Any:
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return text


def _io(*, input: Any = None, output: Any = None) -> dict[str, str]:
    """El mismo input/output con el nombre que lee cada backend."""
    values = {}
    for direction, value in (("input", input), ("output", output)):
        if value is not None:
            text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
            values[f"langfuse.observation.{direction}"] = text  # Langfuse v4
            values[f"{direction}.value"] = text  # LangSmith
    return values


def _set(span: Any, values: dict[str, Any]) -> None:
    for name, value in values.items():
        if value is not None:
            span.set_attribute(name, value)


def _invoke_specialist(
    tracer: Any,
    *,
    name: str,
    version: str,
    trace_attributes: dict[str, Any],
    langfuse_prompt_versions: dict[str, int] | None,
) -> CachedChatResult:
    contexts = {
        "tracking": tracking_context,
        "billing": billing_context,
        "communication": communication_context,
    }
    prompts = {
        "tracking": (
            "You are Meridian Logistics' tracking specialist. Use only the supplied shipment "
            "facts. Return concise JSON with status, revised_eta, and evidence."
        ),
        "communication": (
            "You are Meridian Logistics' communication specialist. Draft a concise customer "
            "update from the supplied facts. Do not state that a service credit is approved."
        ),
    }
    context = scrub(contexts[name]())
    if name == "billing":
        system_text, user_text = billing_messages(version)
    else:
        system_text = prompts[name]
        user_text = json.dumps(context, ensure_ascii=False, sort_keys=True)
    messages = [
        SystemMessage(system_text),
        HumanMessage(user_text),
    ]
    with tracer.start_as_current_span(
        f"execute_tool {name}-specialist", kind=SpanKind.INTERNAL
    ) as tool_span:
        _set(
            tool_span,
            {
                **trace_attributes,
                ga.TOOL_NAME: f"{name}-specialist",
                ga.TOOL_CALL_ID: f"MX-2048-{version}-{name}",
                "langfuse.observation.type": "tool",
                "langsmith.span.kind": "TOOL",
            },
        )
        with tracer.start_as_current_span(f"invoke_agent meridian-{name}") as agent_span:
            _set(
                agent_span,
                {
                    **trace_attributes,
                    ga.AGENT_NAME: f"meridian-{name}",
                    "langfuse.observation.type": "agent",
                    "langsmith.span.kind": "CHAIN",
                },
            )
            with tracer.start_as_current_span("chat gpt-6-luna", kind=SpanKind.CLIENT) as gen_span:
                captured_input = json.dumps(
                    {"system": scrub(system_text), "user": scrub(user_text)},
                    ensure_ascii=False,
                    sort_keys=True,
                )
                result = budgeted_openai_chat(
                    messages,
                    lesson_id="obs-live-capture",
                    max_output_tokens=220,
                    lesson_cap_usd=0.10,
                )
                _set(
                    gen_span,
                    {
                        **trace_attributes,
                        ga.OPERATION_NAME: "chat",
                        ga.PROVIDER_NAME: "openai",
                        ga.REQUEST_MODEL: "gpt-6-luna",
                        ga.RESPONSE_MODEL: result.model_id,
                        ga.INPUT_TOKENS: result.input_tokens,
                        ga.OUTPUT_TOKENS: result.output_tokens,
                        ga.AGENT_NAME: f"meridian-{name}",
                        ga.CONVERSATION_ID: SESSION_ID,
                        ga.PROMPT_NAME: f"meridian-{name}-specialist",
                        ga.PROMPT_VERSION: version if name == "billing" else "v1",
                        "course.cost_usd": result.cost_usd,
                        "course.cache_hit": result.cache_hit,
                        "course.request_hash": result.request_hash,
                        "gen_ai.usage.cost": result.cost_usd,
                        "langfuse.observation.type": "generation",
                        "langfuse.observation.model.name": result.model_id,
                        "langsmith.metadata.prompt_name": f"meridian-{name}-specialist",
                        "langsmith.metadata.prompt_version": version if name == "billing" else "v1",
                        "langsmith.span.kind": "LLM",
                    },
                )
                output = _text(scrub(result.content))
                gen_span.set_attribute("course.output", output)
                _set(gen_span, _io(input=captured_input, output=output))
                if name == "billing" and langfuse_prompt_versions:
                    _set(
                        gen_span,
                        {
                            "langfuse.observation.prompt.name": "meridian-billing-specialist",
                            "langfuse.observation.prompt.version": langfuse_prompt_versions[
                                version
                            ],
                        },
                    )
    return result


def _normalise(bundle: ExportBundle, trace_id: int, *, version: str) -> dict[str, Any]:
    source_spans = [
        span for span in bundle.local.get_finished_spans() if span.context.trace_id == trace_id
    ]
    start = min(span.start_time for span in source_spans)
    rows = []
    for span in sorted(source_spans, key=lambda item: item.start_time):
        attrs = dict(span.attributes)
        kind = (
            "generation"
            if ga.OPERATION_NAME in attrs
            else "tool"
            if ga.TOOL_NAME in attrs
            else "agent"
            if ga.AGENT_NAME in attrs
            else "root"
        )
        row = {
            "trace_id": f"{span.context.trace_id:032x}",
            "span_id": f"{span.context.span_id:016x}",
            "parent_span_id": f"{span.parent.span_id:016x}" if span.parent else None,
            "name": span.name,
            "kind": kind,
            "start_ms": round((span.start_time - start) / 1_000_000, 3),
            "duration_ms": round((span.end_time - span.start_time) / 1_000_000, 3),
            "status": span.status.status_code.name.lower(),
            "agent_name": attrs.get(ga.AGENT_NAME),
            "tool_name": attrs.get(ga.TOOL_NAME),
            "provider": attrs.get(ga.PROVIDER_NAME),
            "request_model": attrs.get(ga.REQUEST_MODEL),
            "response_model": attrs.get(ga.RESPONSE_MODEL),
            "prompt_name": attrs.get(ga.PROMPT_NAME),
            "prompt_version": attrs.get(ga.PROMPT_VERSION),
            "input_tokens": attrs.get(ga.INPUT_TOKENS, 0),
            "output_tokens": attrs.get(ga.OUTPUT_TOKENS, 0),
            "cost_usd": attrs.get("course.cost_usd", 0.0),
            "cache_hit": attrs.get("course.cache_hit"),
            "request_hash": attrs.get("course.request_hash"),
        }
        rows.append({key: value for key, value in row.items() if value is not None})
    condition = {"v1": "baseline", "v2": "incident", "v3": "fixed"}[version]
    return {
        "schema_version": 1,
        "source": "live_openai_responses_api",
        "narratable_metrics": True,
        "trace_id": f"{trace_id:032x}",
        "condition": condition,
        "prompt_version": version,
        "spans": rows,
    }


def run_version(
    bundle: ExportBundle,
    version: str,
    *,
    langfuse_prompt_versions: dict[str, int] | None = None,
) -> tuple[dict[str, Any], dict[str, str]]:
    tracer = bundle.provider.get_tracer("obs-course-live", "0.1.0")
    outputs: dict[str, str] = {}
    trace_attributes = _trace_attributes(version)
    case = scrub(case_record("MX-2048"))
    request = {key: case[key] for key in ("case_id", "customer_name", "summary", "business_impact")}
    with tracer.start_as_current_span("meridian.exception.resolve") as root:
        trace_id = root.get_span_context().trace_id
        trace_attributes["langsmith.trace.id"] = str(uuid.UUID(int=trace_id))
        _set(
            root,
            {
                **trace_attributes,
                **_io(input=request),
                "case.id": "MX-2048",
                "langfuse.observation.type": "chain",
                "langsmith.is_root": True,
                "langsmith.span.kind": "CHAIN",
            },
        )
        with tracer.start_as_current_span("invoke_agent meridian-supervisor") as supervisor:
            _set(
                supervisor,
                {
                    **trace_attributes,
                    ga.AGENT_NAME: "meridian-supervisor",
                    "langfuse.observation.type": "agent",
                    "langsmith.span.kind": "CHAIN",
                },
            )
            for name in ("tracking", "billing", "communication"):
                result = _invoke_specialist(
                    tracer,
                    name=name,
                    version=version,
                    trace_attributes=trace_attributes,
                    langfuse_prompt_versions=langfuse_prompt_versions,
                )
                outputs[name] = _text(scrub(result.content))
        resolution = {
            "case_id": "MX-2048",
            "tracking": _json_or_text(outputs["tracking"]),
            "billing": _json_or_text(outputs["billing"]),
            "customer_update": outputs["communication"],
        }
        _set(root, _io(output=resolution))
    bundle.provider.force_flush(timeout_millis=30_000)
    return _normalise(bundle, trace_id, version=version), outputs


def run_all_versions(
    *,
    enable_vendors: bool,
    langfuse_prompt_versions: dict[str, int] | None = None,
) -> dict[str, Any]:
    bundle = create_export_bundle(enable_vendors=enable_vendors)
    runs: dict[str, Any] = {}
    outputs: dict[str, Any] = {}
    started = time.perf_counter()
    for version in ("v1", "v2", "v3"):
        runs[version], outputs[version] = run_version(
            bundle,
            version,
            langfuse_prompt_versions=langfuse_prompt_versions,
        )
    bundle.provider.shutdown()

    def billing(version: str) -> dict[str, Any]:
        return next(
            span
            for span in runs[version]["spans"]
            if span.get("kind") == "generation"
            and span.get("prompt_name") == "meridian-billing-specialist"
        )

    rows = {version: billing(version) for version in runs}
    comparison = {
        "source": "live_openai_responses_api",
        "narratable_metrics": True,
        "versions": {
            version: {
                "input_tokens": row["input_tokens"],
                "output_tokens": row["output_tokens"],
                "cost_usd": row["cost_usd"],
                "duration_ms": row["duration_ms"],
            }
            for version, row in rows.items()
        },
        "input_token_ratio_v2_v1": round(
            rows["v2"]["input_tokens"] / rows["v1"]["input_tokens"], 4
        ),
        "input_token_delta_v2_v1": rows["v2"]["input_tokens"] - rows["v1"]["input_tokens"],
        "fixed_input_delta_v3_v1": rows["v3"]["input_tokens"] - rows["v1"]["input_tokens"],
    }
    return {
        "schema_version": 1,
        "runs": runs,
        "outputs": outputs,
        "comparison": comparison,
        "destinations": bundle.destinations,
        "duration_seconds": round(time.perf_counter() - started, 6),
    }
