"""Paquete de evidencia por lección y espejo exacto para video."""

from __future__ import annotations

import shutil
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .config import (
    ARTIFACTS_ROOT,
    INCIDENT_ROOT,
    PROJECT_ROOT,
    VIDEO_ASSETS_ROOT,
    package_versions,
)
from .ledger import OpenAILedger
from .manifests import build_file_manifest, git_state, sha256_file, write_json
from .meridian.tools import data_files


def _data_hashes() -> dict[str, str]:
    result = {path.relative_to(PROJECT_ROOT).as_posix(): sha256_file(path) for path in data_files()}
    incident_manifest = INCIDENT_ROOT / "manifest.json"
    if incident_manifest.exists():
        result[incident_manifest.relative_to(PROJECT_ROOT).as_posix()] = sha256_file(
            incident_manifest
        )
    return result


def write_capture_package(
    lesson_id: str,
    *,
    command: str,
    stdout: str,
    stderr: str = "",
    exit_code: int = 0,
    provider: str = "none",
    model_id: str | None = None,
    duration_seconds: float = 0.0,
    key_values: Mapping[str, Any] | None = None,
    artifacts: Mapping[str, Any] | None = None,
    capture_dir: str | Path | None = None,
    stdout_ansi: str | None = None,
    run_extra: Mapping[str, Any] | None = None,
    mirror: bool = True,
) -> Path:
    target = Path(capture_dir or ARTIFACTS_ROOT / "captures" / lesson_id)
    target.mkdir(parents=True, exist_ok=True)
    for stale in target.iterdir():
        if stale.is_file():
            stale.unlink()
        elif stale.is_dir():
            resolved = stale.resolve()
            if target.resolve() not in resolved.parents:
                raise ValueError(f"Ruta fuera de captura: {resolved}")
            shutil.rmtree(stale)
    (target / "command.txt").write_text(command.rstrip() + "\n", encoding="utf-8", newline="\n")
    (target / "stdout.txt").write_text(stdout, encoding="utf-8", newline="\n")
    (target / "stderr.txt").write_text(stderr, encoding="utf-8", newline="\n")
    if stdout_ansi is not None:
        (target / "stdout.ansi").write_text(stdout_ansi, encoding="utf-8", newline="\n")

    ledger = OpenAILedger().snapshot()
    run = {
        "schema_version": 1,
        "lesson_id": lesson_id,
        "command": command,
        "exit_code": exit_code,
        "provider": provider,
        "model_id": model_id,
        "package_versions": package_versions(),
        "data_hashes": _data_hashes(),
        "timestamp_utc": datetime.now(UTC).isoformat(),
        "duration_seconds": round(duration_seconds, 6),
        "ledger_total_usd": ledger["total_cost_usd"],
        "key_values": dict(key_values or {}),
        **git_state(PROJECT_ROOT),
        **dict(run_extra or {}),
    }
    write_json(target / "run.json", run)
    for relative, value in (artifacts or {}).items():
        output = target / relative
        output.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(value, Path):
            shutil.copy2(value, output)
        elif isinstance(value, bytes):
            output.write_bytes(value)
        elif isinstance(value, str):
            output.write_text(value, encoding="utf-8", newline="\n")
        else:
            write_json(output, value)
    write_json(target / "manifest.json", build_file_manifest(target))
    if mirror and VIDEO_ASSETS_ROOT is not None:
        destination = VIDEO_ASSETS_ROOT / lesson_id
        if destination.parent.resolve() != VIDEO_ASSETS_ROOT.resolve():
            raise ValueError(f"Destino de espejo fuera de assets: {destination}")
        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.exists():
            shutil.rmtree(destination)
        shutil.copytree(target, destination)
    return target
