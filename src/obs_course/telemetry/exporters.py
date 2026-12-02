"""Un provider OTel y dos exporters HTTP opcionales, sin Collector."""

from __future__ import annotations

import base64
import os
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, SimpleSpanProcessor, SpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter


@dataclass
class ExportBundle:
    provider: TracerProvider
    local: InMemorySpanExporter
    destinations: dict[str, dict[str, object]]


class LangSmithIdentityProcessor(SpanProcessor):
    """Conserva el trace OTel y crea UUIDs de run/padre coherentes para LangSmith."""

    def __init__(self) -> None:
        self._runs: dict[tuple[int, int], tuple[str, str]] = {}

    def on_start(self, span: Any, parent_context: Any | None = None) -> None:
        del parent_context
        context = span.get_span_context()
        trace_uuid = str(uuid.UUID(int=context.trace_id))
        parent = span.parent
        parent_key = (context.trace_id, parent.span_id) if parent is not None else None
        is_root = parent_key not in self._runs
        run_uuid = trace_uuid if is_root else str(uuid.UUID(int=context.span_id))
        instant = datetime.fromtimestamp(span.start_time / 1_000_000_000, tz=UTC).strftime(
            "%Y%m%dT%H%M%S%fZ"
        )
        dotted = f"{instant}{run_uuid}"
        span.set_attribute("langsmith.trace.id", trace_uuid)
        span.set_attribute("langsmith.span.id", run_uuid)
        if is_root:
            span.set_attribute("langsmith.is_root", True)
        else:
            parent_run, parent_dotted = self._runs[parent_key]
            span.set_attribute("langsmith.span.parent_id", parent_run)
            dotted = f"{parent_dotted}.{dotted}"
        span.set_attribute("langsmith.span.dotted_order", dotted)
        self._runs[(context.trace_id, context.span_id)] = (run_uuid, dotted)


def create_export_bundle(*, enable_vendors: bool) -> ExportBundle:
    resource = Resource.create(
        {
            "service.name": "meridian-exceptions-desk",
            "service.version": "0.1.0",
            "deployment.environment.name": "course-capture",
        }
    )
    provider = TracerProvider(resource=resource)
    local = InMemorySpanExporter()
    provider.add_span_processor(SimpleSpanProcessor(local))
    destinations: dict[str, dict[str, object]] = {}

    lf_public = os.getenv("LANGFUSE_PUBLIC_KEY")
    lf_secret = os.getenv("LANGFUSE_SECRET_KEY")
    lf_base = os.getenv("LANGFUSE_BASE_URL", "https://us.cloud.langfuse.com").rstrip("/")
    if enable_vendors and lf_public and lf_secret:
        credential = base64.b64encode(f"{lf_public}:{lf_secret}".encode()).decode()
        endpoint = f"{lf_base}/api/public/otel/v1/traces"
        exporter = OTLPSpanExporter(
            endpoint=endpoint,
            headers={
                "Authorization": f"Basic {credential}",
                "x-langfuse-ingestion-version": "4",
            },
            timeout=15,
        )
        provider.add_span_processor(BatchSpanProcessor(exporter))
        destinations["langfuse"] = {"enabled": True, "endpoint": endpoint}
    else:
        destinations["langfuse"] = {"enabled": False, "reason": "credentials_missing_or_disabled"}

    ls_key = os.getenv("LANGSMITH_API_KEY")
    ls_agent = os.getenv("LANGSMITH_AGENT_ID")
    ls_environment = os.getenv("LANGSMITH_AGENT_ENVIRONMENT")
    ls_base = os.getenv("LANGSMITH_ENDPOINT", "https://api.smith.langchain.com").rstrip("/")
    if enable_vendors and ls_key and ls_agent and ls_environment:
        provider.add_span_processor(LangSmithIdentityProcessor())
        endpoint = f"{ls_base}/otel/v1/traces"
        exporter = OTLPSpanExporter(
            endpoint=endpoint,
            headers={
                "x-api-key": ls_key,
                "Langsmith-Agent-Id": ls_agent,
                "Langsmith-Agent-Environment": ls_environment,
            },
            timeout=15,
        )
        provider.add_span_processor(BatchSpanProcessor(exporter))
        destinations["langsmith"] = {
            "enabled": True,
            "endpoint": endpoint,
            "agent_id": ls_agent,
            "environment": ls_environment,
        }
    else:
        destinations["langsmith"] = {"enabled": False, "reason": "credentials_missing_or_disabled"}
    return ExportBundle(provider=provider, local=local, destinations=destinations)
