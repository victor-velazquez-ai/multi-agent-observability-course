"""Export local de spans OTel con los atributos GenAI vigentes."""

from __future__ import annotations

from typing import Any

from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from . import genai_attributes as ga


def console_span_demo() -> dict[str, Any]:
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    tracer = provider.get_tracer("obs-course", "0.1.0")
    with tracer.start_as_current_span("chat gpt-6-luna") as span:
        attributes = {
            ga.OPERATION_NAME: "chat",
            ga.PROVIDER_NAME: "openai",
            ga.REQUEST_MODEL: "gpt-6-luna",
            ga.RESPONSE_MODEL: "gpt-6-luna",
            ga.INPUT_TOKENS: 418,
            ga.OUTPUT_TOKENS: 82,
            ga.AGENT_NAME: "meridian-billing",
            ga.CONVERSATION_ID: "mx-2048-review-2026-12-02",
            ga.PROMPT_NAME: "meridian-billing-specialist",
            ga.PROMPT_VERSION: "v1",
        }
        for name, value in attributes.items():
            span.set_attribute(name, value)
    provider.shutdown()
    finished = exporter.get_finished_spans()[0]
    return {
        "trace_id": f"{finished.context.trace_id:032x}",
        "span_id": f"{finished.context.span_id:016x}",
        "name": finished.name,
        "attributes": dict(finished.attributes),
        "otel_tracing_stability": "Stable",
        "genai_semantic_conventions_stability": "Development",
        "metrics_source": "deterministic_offline_fixture",
        "narratable_metrics": False,
    }
