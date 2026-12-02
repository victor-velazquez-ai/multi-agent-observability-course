from __future__ import annotations

import inspect

from langfuse import get_client
from langsmith import Client
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter


def test_resolved_packages_expose_verified_contracts() -> None:
    assert callable(get_client)
    assert "endpoint" in inspect.signature(OTLPSpanExporter).parameters
    client = Client(api_key="placeholder", auto_batch_tracing=False)
    assert hasattr(client.sessions, "resolve")
    assert hasattr(client.runs, "query")
    assert hasattr(client.runs, "retrieve")
    assert inspect.iscoroutinefunction(client.sessions.resolve)
    assert inspect.iscoroutinefunction(client.runs.retrieve)
