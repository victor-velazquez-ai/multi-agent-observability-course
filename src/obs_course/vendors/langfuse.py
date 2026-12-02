"""Prompt management, score y exportación API de Langfuse v5."""

from __future__ import annotations

import os
import time
import uuid
from typing import Any
from urllib.parse import quote

from langfuse import get_client

from ..config import ARTIFACTS_ROOT
from ..live import SESSION_ID
from ..manifests import sha256_file, write_json
from ..prompts.registry import PROMPT_NAME, VERSIONS, prompt_path

OUTPUT = ARTIFACTS_ROOT / "vendor-exports" / "langfuse"
REQUEST_OPTIONS = {"max_retries": 2, "timeout_in_seconds": 15}


def _dump(value: Any) -> Any:
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json", by_alias=True, exclude_none=True)
    if all(hasattr(value, name) for name in ("name", "version", "prompt", "config")):
        return {
            "type": "text",
            "name": value.name,
            "version": value.version,
            "prompt": value.prompt,
            "config": value.config,
            "labels": value.labels,
            "tags": value.tags,
            "commitMessage": value.commit_message,
        }
    if isinstance(value, list):
        return [_dump(item) for item in value]
    if isinstance(value, dict):
        return {key: _dump(item) for key, item in value.items()}
    return value


def _project(client: Any) -> dict[str, str]:
    projects = client.api.projects.get(request_options=REQUEST_OPTIONS).data
    if len(projects) != 1:
        raise RuntimeError(
            f"La clave de Langfuse resolvió {len(projects)} proyectos; se esperaba uno."
        )
    return {"id": projects[0].id, "name": projects[0].name}


def _existing_prompt_versions(client: Any) -> list[int]:
    response = client.api.prompts.list(
        name=PROMPT_NAME,
        limit=100,
        request_options=REQUEST_OPTIONS,
    )
    for item in response.data:
        if item.name == PROMPT_NAME:
            return sorted(item.versions)
    return []


def ensure_prompts() -> dict[str, int]:
    """Crea solo las versiones locales que aún no existen con el mismo contenido."""
    client = get_client()
    project = _project(client)
    known: dict[str, dict[str, Any]] = {}
    for number in _existing_prompt_versions(client):
        remote = client.api.prompts.get(
            PROMPT_NAME,
            version=number,
            resolve=False,
            request_options=REQUEST_OPTIONS,
        )
        config = remote.config if isinstance(remote.config, dict) else {}
        local_version = config.get("course_local_version")
        if local_version in VERSIONS and remote.prompt == prompt_path(local_version).read_text(
            encoding="utf-8"
        ):
            known[local_version] = _dump(remote)

    for local_version in VERSIONS:
        if local_version in known:
            continue
        remote = client.create_prompt(
            name=PROMPT_NAME,
            prompt=prompt_path(local_version).read_text(encoding="utf-8"),
            labels=["production"] if local_version == "v3" else [],
            tags=["course-06", "OBS-INC-001"],
            config={
                "course_local_version": local_version,
                "source_sha256": sha256_file(prompt_path(local_version)),
            },
            commit_message=f"OBS-INC-001 {local_version}",
        )
        known[local_version] = _dump(remote)

    mapping = {version: int(known[version]["version"]) for version in VERSIONS}
    public = {
        "schema_version": 1,
        "project": project,
        "prompt_name": PROMPT_NAME,
        "local_to_langfuse_version": mapping,
        "versions": [known[version] for version in VERSIONS],
    }
    write_json(OUTPUT / "prompts.json", public)
    return mapping


def export_traces(trace_ids: dict[str, str], *, timeout_seconds: int = 45) -> dict[str, Any]:
    client = get_client()
    project = _project(client)
    deadline = time.monotonic() + timeout_seconds
    pending = dict(trace_ids)
    exported: dict[str, Any] = {}
    while pending and time.monotonic() < deadline:
        for label, trace_id in list(pending.items()):
            response = client.api.observations.get_many(
                trace_id=trace_id,
                limit=100,
                fields="core,basic,time,io,metadata,model,usage,prompt,metrics,trace_context",
                request_options=REQUEST_OPTIONS,
            )
            if response.data:
                payload = {
                    "schema_version": 1,
                    "project": project,
                    "trace_id": trace_id,
                    "observations": _dump(response.data),
                    "meta": _dump(response.meta),
                }
                write_json(OUTPUT / f"trace-{label}.json", payload)
                exported[label] = payload
                pending.pop(label)
        if pending:
            time.sleep(3)
    if pending:
        raise RuntimeError(f"Langfuse no devolvió a tiempo las trazas: {sorted(pending)}")
    return exported


def ensure_operator_score(trace_id: str, *, timeout_seconds: int = 30) -> dict[str, Any]:
    client = get_client()
    response = client.api.scores.get_many(
        trace_id=trace_id,
        name="operator_helpful",
        fields="details,subject",
        limit=100,
        request_options=REQUEST_OPTIONS,
    )
    if not response.data:
        client.create_score(
            score_id=str(uuid.uuid5(uuid.NAMESPACE_URL, f"obs-course:{trace_id}:operator_helpful")),
            trace_id=trace_id,
            name="operator_helpful",
            value=0.0,
            data_type="BOOLEAN",
            comment="Correct outcome, but duplicated context requires review.",
            metadata={"course": "06", "incident": "OBS-INC-001"},
            environment="course-capture",
        )
        client.flush()

    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        response = client.api.scores.get_many(
            trace_id=trace_id,
            name="operator_helpful",
            fields="details,subject",
            limit=100,
            request_options=REQUEST_OPTIONS,
        )
        if response.data:
            payload = {
                "schema_version": 1,
                "trace_id": trace_id,
                "scores": _dump(response.data),
                "meta": _dump(response.meta),
            }
            write_json(OUTPUT / "score-v2.json", payload)
            return payload
        time.sleep(3)
    raise RuntimeError("Langfuse no devolvió a tiempo el score de operador.")


def ui_urls(trace_ids: dict[str, str]) -> dict[str, str]:
    client = get_client()
    project = _project(client)
    base = os.getenv("LANGFUSE_BASE_URL", "https://us.cloud.langfuse.com").rstrip("/")
    return {
        "trace_v1": f"{base}/project/{project['id']}/traces/{trace_ids['v1']}",
        "trace_v2": f"{base}/project/{project['id']}/traces/{trace_ids['v2']}",
        "session": f"{base}/project/{project['id']}/sessions/{quote(SESSION_ID, safe='')}",
        "prompts": f"{base}/project/{project['id']}/prompts/{quote(PROMPT_NAME, safe='')}",
    }
