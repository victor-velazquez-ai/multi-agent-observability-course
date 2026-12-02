"""CLI común: ejecuta la lección, imprime y empaqueta exactamente esa salida."""

from __future__ import annotations

import argparse
import json
import os
import time
from contextlib import nullcontext
from pathlib import Path

from ..capture import write_capture_package
from ..config import ARTIFACTS_ROOT
from ..heavy import heavy_lock
from .lesson_data import lesson_artifacts

MODEL_LESSONS = {
    "obs-1-1",
    "obs-1-2",
    "obs-3-1",
    "obs-3-2",
    "obs-3-3",
    "obs-3-4",
    "obs-3-5",
    "obs-4-1",
    "obs-5-2",
    "obs-6-2",
}


def _live_model_ids() -> list[str]:
    replay_path = ARTIFACTS_ROOT / "replay" / "live-runs.json"
    if not replay_path.exists():
        return []
    replay = json.loads(replay_path.read_text(encoding="utf-8"))
    return sorted(
        {
            span["response_model"]
            for run in replay["runs"].values()
            for span in run["spans"]
            if span.get("response_model")
        }
    )


def run_lesson_cli(lesson_id: str, module: str) -> None:
    parser = argparse.ArgumentParser(description=f"Captura reproducible {lesson_id}")
    parser.add_argument("--capture-dir", type=Path, default=Path("artifacts/captures") / lesson_id)
    args = parser.parse_args()
    command = f"uv run --frozen python -m {module} --capture-dir {args.capture_dir.as_posix()}"
    lock = (
        nullcontext()
        if os.getenv("OBS_HEAVY_LOCK_HELD") == "1"
        else heavy_lock(f"obs capture {lesson_id}")
    )
    with lock:
        started = time.perf_counter()
        artifacts, key_values, lines = lesson_artifacts(lesson_id)
        stdout = "\n".join([f"[{lesson_id}] evidencia calculada", *lines]) + "\n"
        print(stdout, end="")
        measurement_source = key_values.get("measurement_source") or next(
            (
                value.get("source")
                for value in artifacts.values()
                if isinstance(value, dict) and value.get("source")
            ),
            "offline_calculation",
        )
        model_ids = _live_model_ids()
        provider = "openai" if lesson_id in MODEL_LESSONS and model_ids else "none"
        backends = []
        if lesson_id == "obs-2-3":
            backends = ["langfuse", "langsmith"]
        elif lesson_id.startswith("obs-3-"):
            backends = ["langfuse"]
        elif lesson_id == "obs-4-1":
            backends = ["langsmith"]
        write_capture_package(
            lesson_id,
            command=command,
            stdout=stdout,
            provider=provider,
            model_id=model_ids[0] if provider == "openai" else None,
            duration_seconds=time.perf_counter() - started,
            key_values=key_values,
            artifacts=artifacts,
            capture_dir=args.capture_dir,
            run_extra={
                "measurement_source": measurement_source,
                "response_model_ids": model_ids if provider == "openai" else [],
                "observability_backends": backends,
            },
        )
