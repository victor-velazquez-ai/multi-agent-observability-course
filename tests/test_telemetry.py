from __future__ import annotations

import uuid

from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from obs_course.telemetry.costs import aggregate_leaf_costs
from obs_course.telemetry.exporters import LangSmithIdentityProcessor
from obs_course.telemetry.fixtures import fixture_trace
from obs_course.telemetry.genai_attributes import CURRENT_ATTRIBUTES, RETIRED_ATTRIBUTES
from obs_course.telemetry.propagation import propagation_demo
from obs_course.telemetry.scrub import scrub


def test_cost_aggregation_counts_generation_leaves_once() -> None:
    trace = fixture_trace("v1")
    rows = aggregate_leaf_costs(trace["spans"])
    root = next(row for row in rows if row["kind"] == "root")
    generations = [row for row in rows if row["kind"] == "generation"]
    assert len(root["generation_leaf_ids"]) == 3
    assert root["subtree_cost_usd"] == round(
        sum(row["subtree_cost_usd"] for row in generations), 10
    )


def test_w3c_context_links_only_the_propagated_pair() -> None:
    result = propagation_demo()
    assert result["linked"] == {"one_trace": True, "correct_parent": True}
    assert result["broken"]["one_trace"] is False


def test_scrubber_runs_before_export() -> None:
    value = scrub(
        {
            "email": "owner@example.org",
            "phone": "+1 512-555-0182",
            "authorization": "Bearer sk-example-1234567890123456",
            "path": r"C:\Users\operator\capture.json",
        }
    )
    assert all("example.org" not in text for text in value.values())
    assert value["path"].startswith("[REDACTED_USER_PATH]")


def test_current_attribute_snapshot_excludes_retired_names() -> None:
    assert CURRENT_ATTRIBUTES.isdisjoint(RETIRED_ATTRIBUTES)
    assert "gen_ai.provider.name" in CURRENT_ATTRIBUTES


def test_langsmith_identity_keeps_the_full_otel_trace_id() -> None:
    provider = TracerProvider()
    memory = InMemorySpanExporter()
    provider.add_span_processor(LangSmithIdentityProcessor())
    provider.add_span_processor(SimpleSpanProcessor(memory))
    tracer = provider.get_tracer("identity-test")
    with tracer.start_as_current_span("root"):
        with tracer.start_as_current_span("child"):
            pass
    by_name = {span.name: span for span in memory.get_finished_spans()}
    root, child = by_name["root"], by_name["child"]
    trace_uuid = str(uuid.UUID(int=root.context.trace_id))
    assert root.attributes["langsmith.trace.id"] == trace_uuid
    assert root.attributes["langsmith.span.id"] == trace_uuid
    assert child.attributes["langsmith.trace.id"] == trace_uuid
    assert child.attributes["langsmith.span.parent_id"] == trace_uuid
