"""Demostración W3C: carrier roto frente a contexto extraído."""

from __future__ import annotations

from typing import Any

from opentelemetry import context
from opentelemetry.propagate import extract, inject
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter


def propagation_demo() -> dict[str, Any]:
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    tracer = provider.get_tracer("obs-course-propagation")

    with tracer.start_as_current_span("parent-linked"):
        linked_carrier: dict[str, str] = {}
        inject(linked_carrier)
        linked_context = extract(linked_carrier)
        token = context.attach(linked_context)
        try:
            with tracer.start_as_current_span("child-linked"):
                pass
        finally:
            context.detach(token)

    empty_context = context.Context()
    token = context.attach(empty_context)
    try:
        with tracer.start_as_current_span("parent-broken") as broken_parent:
            broken_parent_id = broken_parent.get_span_context().span_id
        with tracer.start_as_current_span("child-broken"):
            pass
    finally:
        context.detach(token)

    provider.shutdown()
    records = []
    for span in exporter.get_finished_spans():
        records.append(
            {
                "name": span.name,
                "trace_id": f"{span.context.trace_id:032x}",
                "span_id": f"{span.context.span_id:016x}",
                "parent_span_id": f"{span.parent.span_id:016x}" if span.parent else None,
            }
        )
    by_name = {item["name"]: item for item in records}
    return {
        "linked_carrier": linked_carrier,
        "linked": {
            "one_trace": by_name["parent-linked"]["trace_id"]
            == by_name["child-linked"]["trace_id"],
            "correct_parent": by_name["child-linked"]["parent_span_id"]
            == by_name["parent-linked"]["span_id"],
        },
        "broken": {
            "one_trace": by_name["parent-broken"]["trace_id"]
            == by_name["child-broken"]["trace_id"],
            "parent_span_id": f"{broken_parent_id:016x}",
        },
        "spans": records,
    }
