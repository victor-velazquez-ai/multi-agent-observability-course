"""Resolución del agent address y exportación actual de LangSmith."""

from __future__ import annotations

import asyncio
import os
import time
import uuid
from typing import Any

from langsmith import Client

from ..config import ARTIFACTS_ROOT
from ..manifests import write_json

OUTPUT = ARTIFACTS_ROOT / "vendor-exports" / "langsmith"
SELECTS = [
    "ID",
    "NAME",
    "RUN_TYPE",
    "STATUS",
    "START_TIME",
    "END_TIME",
    "LATENCY_SECONDS",
    "ERROR",
    "EXTRA",
    "INPUTS",
    "OUTPUTS",
    "METADATA",
    "PARENT_RUN_IDS",
    "PROJECT_ID",
    "TRACE_ID",
    "THREAD_ID",
    "DOTTED_ORDER",
    "IS_ROOT",
    "TOTAL_TOKENS",
    "PROMPT_TOKENS",
    "COMPLETION_TOKENS",
    "TOTAL_COST",
    "TAGS",
    "APP_PATH",
]


def _dump(value: Any) -> Any:
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json", exclude_none=True)
    if isinstance(value, list):
        return [_dump(item) for item in value]
    return value


async def _export_traces(
    trace_ids: dict[str, str], *, timeout_seconds: int = 45
) -> tuple[dict[str, Any], dict[str, str]]:
    client = Client()
    agent_id = os.environ["LANGSMITH_AGENT_ID"]
    environment = os.environ["LANGSMITH_AGENT_ENVIRONMENT"]
    resolution = await client.sessions.resolve(
        kind="AGENT",
        id=agent_id,
        environment=environment.upper(),
    )
    routing = {
        "schema_version": 1,
        "agent_id": agent_id,
        "environment": environment,
        "session_id": resolution.session_id,
        "project_variable_present": bool(os.getenv("LANGSMITH_PROJECT")),
    }
    if routing["project_variable_present"]:
        raise RuntimeError("LANGSMITH_PROJECT no debe coexistir con agent addressing.")
    write_json(OUTPUT / "routing.json", routing)

    pending = dict(trace_ids)
    exported: dict[str, Any] = {}
    urls: dict[str, str] = {}
    deadline = time.monotonic() + timeout_seconds
    while pending and time.monotonic() < deadline:
        for label, trace_hex in list(pending.items()):
            trace_uuid = str(uuid.UUID(hex=trace_hex))
            page = client.runs.query(
                project_ids=[resolution.session_id],
                trace_id=trace_uuid,
                selects=SELECTS,
                page_size=100,
            )
            runs = [run async for run in page]
            if not runs:
                continue
            root = next((run for run in runs if run.is_root), runs[0])
            retrieved = await client.runs.retrieve(
                root.id,
                project_id=resolution.session_id,
                selects=SELECTS,
                start_time=root.start_time,
            )
            link = (
                await client.runs.get_url(
                    root.id,
                    project_id=resolution.session_id,
                    trace_id=trace_uuid,
                    start_time=root.start_time.isoformat() if root.start_time else None,
                )
            ).url
            payload = {
                "schema_version": 1,
                "routing": routing,
                "otel_trace_id": trace_hex,
                "langsmith_trace_id": trace_uuid,
                "query": _dump(runs),
                "root_retrieved": _dump(retrieved),
                "ui_url": link,
            }
            write_json(OUTPUT / f"trace-{label}.json", payload)
            exported[label] = payload
            if link:
                urls[label] = link
            pending.pop(label)
        if pending:
            await asyncio.sleep(3)
    if pending:
        raise RuntimeError(f"LangSmith no devolvió a tiempo las trazas: {sorted(pending)}")
    return exported, urls


def export_traces(
    trace_ids: dict[str, str], *, timeout_seconds: int = 45
) -> tuple[dict[str, Any], dict[str, str]]:
    return asyncio.run(_export_traces(trace_ids, timeout_seconds=timeout_seconds))
