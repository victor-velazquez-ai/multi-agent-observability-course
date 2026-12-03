"""Valida congelación, packages, secretos y contrato de las 17 capturas."""

from __future__ import annotations

import hashlib
import json
import re
import struct
from pathlib import Path
from typing import Any

from obs_course.manifests import canonical_json_bytes, sha256_file, verify_file_manifest

ROOT = Path(__file__).resolve().parents[1]
LESSONS = tuple(
    ["obs-1-1", "obs-1-2"]
    + [f"obs-2-{index}" for index in range(1, 4)]
    + [f"obs-3-{index}" for index in range(1, 6)]
    + ["obs-4-1", "obs-4-2"]
    + [f"obs-5-{index}" for index in range(1, 4)]
    + ["obs-6-1", "obs-6-2"]
)
SECRET = re.compile(
    r"(?:sk-(?!example)[A-Za-z0-9_-]{16,}|pk-lf-[A-Za-z0-9_-]{8,}|sk-lf-[A-Za-z0-9_-]{8,}|lsv2_[A-Za-z0-9_-]{12,}|Authorization:\s*(?:Bearer|Basic)\s+[A-Za-z0-9+/=._-]+)",
    re.IGNORECASE,
)
USER_PATH = re.compile(r"[A-Za-z]:\\Users\\(?!\[REDACTED_USER_PATH\])", re.IGNORECASE)


def _incident_errors() -> list[str]:
    root = ROOT / "incident" / "OBS-INC-001"
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    errors = []
    for version, expected in manifest["prompt_sha256"].items():
        actual = sha256_file(root / "prompts" / f"{version}.txt")
        if actual != expected:
            errors.append(f"hash de prompt {version} no coincide")
    expected_self = manifest["manifest_sha256"]
    body: dict[str, Any] = dict(manifest)
    body.pop("manifest_sha256")
    actual_self = hashlib.sha256(canonical_json_bytes(body)).hexdigest()
    if actual_self != expected_self:
        errors.append("manifest_sha256 de OBS-INC-001 no coincide")
    if not manifest.get("designed_before_run"):
        errors.append("OBS-INC-001 no declara congelación previa")
    return errors


def main() -> None:
    errors = _incident_errors()
    captures = ROOT / "artifacts" / "captures"
    for lesson_id in LESSONS:
        folder = captures / lesson_id
        if not folder.exists():
            errors.append(f"falta captura {lesson_id}")
            continue
        errors.extend(f"{lesson_id}: {item}" for item in verify_file_manifest(folder))
        run_path = folder / "run.json"
        if not run_path.exists():
            errors.append(f"{lesson_id}: falta run.json")
            continue
        run = json.loads(run_path.read_text(encoding="utf-8"))
        if run.get("lesson_id") != lesson_id:
            errors.append(f"{lesson_id}: lesson_id incorrecto")
        if not run.get("package_versions"):
            errors.append(f"{lesson_id}: faltan package_versions")
        for path in folder.rglob("*"):
            if path.is_file() and path.suffix.lower() in {
                ".txt",
                ".json",
                ".jsonl",
                ".md",
                ".ansi",
            }:
                text = path.read_text(encoding="utf-8", errors="ignore")
                if SECRET.search(text):
                    errors.append(f"{lesson_id}: posible secreto en {path.name}")
                if USER_PATH.search(text):
                    errors.append(f"{lesson_id}: ruta de usuario en {path.name}")
    url_manifest = ROOT / "artifacts" / "vendor-exports" / "trace-urls.json"
    dual = ROOT / "artifacts" / "vendor-exports" / "dual-otlp.json"
    if dual.exists():
        dual_value = json.loads(dual.read_text(encoding="utf-8"))
        if dual_value.get("status") == "captured":
            trace_id = dual_value["trace_id"]
            lf = json.loads(
                (ROOT / "artifacts/vendor-exports/langfuse/trace-smoke.json").read_text(
                    encoding="utf-8"
                )
            )
            ls = json.loads(
                (ROOT / "artifacts/vendor-exports/langsmith/trace-smoke.json").read_text(
                    encoding="utf-8"
                )
            )
            if lf.get("trace_id") != trace_id:
                errors.append("dual OTLP: Langfuse no conserva el trace ID")
            if str(ls.get("langsmith_trace_id", "")).replace("-", "") != trace_id:
                errors.append("dual OTLP: LangSmith no conserva el trace ID")
            if dual_value.get("collector_used") or dual_value.get("model_called"):
                errors.append("dual OTLP: el smoke usó Collector o modelo")
    if url_manifest.exists():
        screenshots = json.loads(url_manifest.read_text(encoding="utf-8"))["screenshots"]
        for entry in screenshots:
            image = ROOT / entry["output"]
            if not image.exists():
                errors.append(f"{entry['lesson_id']}: falta screenshot real de {entry['vendor']}")
                continue
            with image.open("rb") as handle:
                header = handle.read(24)
            if header[:8] != b"\x89PNG\r\n\x1a\n":
                errors.append(f"{entry['lesson_id']}: screenshot no es PNG")
                continue
            width, height = struct.unpack(">II", header[16:24])
            if (width, height) != (1920, 1080):
                errors.append(
                    f"{entry['lesson_id']}: screenshot mide {width}x{height}, no 1920x1080"
                )
            if "session_id" in entry:
                # Vista de sesión: la URL nombra la sesión y cada traza exportada la lleva.
                if entry["session_id"] not in entry["url"]:
                    errors.append(f"{entry['lesson_id']}: la URL no contiene la sesión")
                for trace_id in entry["trace_ids"]:
                    sessions = set()
                    for export in (ROOT / "artifacts/vendor-exports/langfuse").glob("trace-*.json"):
                        value = json.loads(export.read_text(encoding="utf-8"))
                        if value.get("trace_id") == trace_id:
                            sessions = {o.get("sessionId") for o in value["observations"]}
                    if sessions != {entry["session_id"]}:
                        errors.append(f"{entry['lesson_id']}: {trace_id} sin la sesión exportada")
                continue
            trace_id = entry["trace_id"]
            if trace_id not in entry["url"].replace("-", ""):
                errors.append(f"{entry['lesson_id']}: la URL no contiene el trace ID exportado")
            vendor_folder = ROOT / "artifacts" / "vendor-exports" / entry["vendor"]
            paired = False
            for export in vendor_folder.glob("trace-*.json"):
                value = json.loads(export.read_text(encoding="utf-8"))
                exported_id = value.get("trace_id") or value.get("otel_trace_id")
                if exported_id == trace_id:
                    paired = True
                    break
            if not paired:
                errors.append(f"{entry['lesson_id']}: screenshot sin JSON del mismo trace ID")
    vendor_exports = ROOT / "artifacts" / "vendor-exports"
    for version in ("v1", "v2", "v3"):
        lf_path = vendor_exports / "langfuse" / f"trace-{version}.json"
        if lf_path.exists():
            observations = json.loads(lf_path.read_text(encoding="utf-8"))["observations"]
            root = next((o for o in observations if not o.get("parentObservationId")), {})
            if not (root.get("input") and root.get("output")):
                errors.append(f"Langfuse {version}: la raíz no tiene input/output")
            # Una generación por especialista: un span "ChatOpenAI" extra duplicaría costo.
            generations = [o for o in observations if o.get("type") == "GENERATION"]
            if len(generations) != 3 or any(o.get("name") == "ChatOpenAI" for o in observations):
                errors.append(
                    f"Langfuse {version}: {len(generations)} generaciones, se esperaban 3"
                )
        ls_path = vendor_exports / "langsmith" / f"trace-{version}.json"
        if ls_path.exists():
            exported = json.loads(ls_path.read_text(encoding="utf-8"))
            root = exported["root_retrieved"]
            if not (root.get("inputs") and root.get("outputs")):
                errors.append(f"LangSmith {version}: la raíz no tiene inputs/outputs")
            llm_runs = [run for run in exported["query"] if run.get("run_type") == "llm"]
            if len(llm_runs) != 3 or any(
                run.get("name") == "ChatOpenAI" for run in exported["query"]
            ):
                errors.append(f"LangSmith {version}: {len(llm_runs)} runs LLM, se esperaban 3")
    if vendor_exports.exists():
        for path in vendor_exports.rglob("*.json"):
            text = path.read_text(encoding="utf-8", errors="ignore")
            if SECRET.search(text):
                errors.append(f"vendor export: posible secreto en {path.relative_to(ROOT)}")
            if USER_PATH.search(text):
                errors.append(f"vendor export: ruta de usuario en {path.relative_to(ROOT)}")
    # El espejo editorial es opcional: solo se valida si COURSE_STUDIO_ASSETS existe.
    from obs_course.config import VIDEO_ASSETS_ROOT

    if VIDEO_ASSETS_ROOT is not None and not (VIDEO_ASSETS_ROOT / "INDEX.md").exists():
        errors.append(f"falta {VIDEO_ASSETS_ROOT / 'INDEX.md'} (COURSE_STUDIO_ASSETS)")
    if errors:
        raise SystemExit("\n".join(errors))
    print("17 capturas, hashes, congelación y redacción válidos.")


if __name__ == "__main__":
    main()
