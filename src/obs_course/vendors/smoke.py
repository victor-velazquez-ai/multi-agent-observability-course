"""Smoke trace neutral: un árbol OTel, dos exporters y ninguna llamada de modelo."""

from __future__ import annotations

import uuid
from typing import Any

from ..telemetry.exporters import create_export_bundle


def run_dual_otlp_smoke() -> dict[str, Any]:
    bundle = create_export_bundle(enable_vendors=True)
    tracer = bundle.provider.get_tracer("obs-course-dual-smoke", "0.1.0")
    shared = {
        "case.id": "MX-2048",
        "course.capture": "dual-otlp-smoke",
        "langfuse.session.id": "mx-2048-otel-smoke-2026-12-02",
        "langfuse.user.id": "meridian-ops-07",
        "langfuse.trace.name": "meridian.otel.smoke",
        "langfuse.trace.tags": ("course-06", "otel-smoke"),
        "langsmith.trace.session_id": "mx-2048-otel-smoke-2026-12-02",
        "langsmith.span.tags": "course-06,otel-smoke",
    }
    with tracer.start_as_current_span("meridian.otel.smoke") as root:
        trace_id = root.get_span_context().trace_id
        trace_uuid = str(uuid.UUID(int=trace_id))
        shared["langsmith.trace.id"] = trace_uuid
        for key, value in {
            **shared,
            "langfuse.observation.type": "chain",
            "langsmith.is_root": True,
        }.items():
            root.set_attribute(key, value)
        root.set_attribute("langsmith.span.kind", "CHAIN")
        with tracer.start_as_current_span("verify_export_contract") as child:
            for key, value in {**shared, "langfuse.observation.type": "tool"}.items():
                child.set_attribute(key, value)
            child.set_attribute("langsmith.span.kind", "TOOL")
            child.set_attribute("gen_ai.tool.name", "verify-export-contract")
    flushed = bundle.provider.force_flush(timeout_millis=30_000)
    bundle.provider.shutdown()
    return {
        "schema_version": 1,
        "status": "sent",
        "trace_id": f"{trace_id:032x}",
        "trace_uuid": trace_uuid,
        "collector_used": False,
        "model_called": False,
        "force_flush": flushed,
        "destinations": bundle.destinations,
    }
