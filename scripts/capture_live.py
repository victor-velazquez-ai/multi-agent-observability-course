"""Captura OpenAI v1/v2/v3; exige que el incidente ya esté en Git."""

from __future__ import annotations

import json
import os
import subprocess

# El tracer propio de LangChain/LangSmith emite un span "ChatOpenAI" extra en el
# provider global que abre el SDK de Langfuse: duplica tokens y costo por llamada.
# La captura exporta a ambos backends solo por los dos exporters OTLP explícitos.
LANGCHAIN_TRACER_VARIABLES = (
    "LANGSMITH_TRACING",
    "LANGSMITH_TRACING_V2",
    "LANGCHAIN_TRACING",
    "LANGCHAIN_TRACING_V2",
    "LANGSMITH_OTEL_ENABLED",
    "LANGSMITH_OTEL_ONLY",
)
for _name in LANGCHAIN_TRACER_VARIABLES:
    os.environ.pop(_name, None)

from build_index import main as build_index  # noqa: E402
from capture_all import capture_all  # noqa: E402

from obs_course.budget import cache_refresh_enabled  # noqa: E402
from obs_course.config import ARTIFACTS_ROOT, INCIDENT_ROOT, PROJECT_ROOT  # noqa: E402
from obs_course.heavy import heavy_lock  # noqa: E402
from obs_course.live import SESSION_ID, run_all_versions  # noqa: E402
from obs_course.manifests import write_json  # noqa: E402
from obs_course.vendors.smoke import run_dual_otlp_smoke  # noqa: E402


def _incident_commit() -> str:
    relative = (INCIDENT_ROOT / "manifest.json").relative_to(PROJECT_ROOT).as_posix()
    result = subprocess.run(
        ["git", "-c", "safe.directory=*", "log", "-1", "--format=%H", "--", relative],
        cwd=PROJECT_ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    return result.stdout.strip() if result.returncode == 0 else ""


def main() -> None:
    if not os.getenv("OPENAI_API_KEY"):
        raise SystemExit("OPENAI_API_KEY no está definida en este proceso.")
    incident_commit = _incident_commit()
    if not incident_commit:
        raise SystemExit(
            "OBS-INC-001 aún no está commiteado. Ejecuta el paso PRE-RUN de .coord/lead-run.md."
        )
    langfuse_enabled = bool(os.getenv("LANGFUSE_PUBLIC_KEY") and os.getenv("LANGFUSE_SECRET_KEY"))
    langsmith_enabled = bool(
        os.getenv("LANGSMITH_API_KEY")
        and os.getenv("LANGSMITH_AGENT_ID")
        and os.getenv("LANGSMITH_AGENT_ENVIRONMENT")
    )
    enable_vendors = langfuse_enabled or langsmith_enabled
    with heavy_lock("obs live OpenAI v1-v2-v3"):
        prompt_versions = None
        if langfuse_enabled:
            from obs_course.vendors.langfuse import ensure_prompts

            prompt_versions = ensure_prompts()
        smoke_path = ARTIFACTS_ROOT / "vendor-exports" / "dual-otlp.json"
        if enable_vendors and smoke_path.exists():
            existing_smoke = json.loads(smoke_path.read_text(encoding="utf-8"))
            smoke = existing_smoke if existing_smoke.get("status") == "captured" else None
        else:
            smoke = None
        if enable_vendors and smoke is None:
            smoke = run_dual_otlp_smoke()
        replay = run_all_versions(
            enable_vendors=enable_vendors,
            langfuse_prompt_versions=prompt_versions,
        )
        replay["incident_commit"] = incident_commit
        replay["openai_cache_mode"] = "refresh" if cache_refresh_enabled() else "use"
        replay["langchain_tracer"] = "disabled"
        output = ARTIFACTS_ROOT / "replay" / "live-runs.json"
        write_json(output, replay)

        trace_ids = {version: replay["runs"][version]["trace_id"] for version in ("v1", "v2", "v3")}
        all_trace_ids = {**trace_ids, **({"smoke": smoke["trace_id"]} if smoke else {})}
        screenshot_entries = []
        if langfuse_enabled:
            from obs_course.vendors.langfuse import ensure_operator_score
            from obs_course.vendors.langfuse import (
                export_traces as export_langfuse,
            )
            from obs_course.vendors.langfuse import ui_urls as langfuse_urls

            export_langfuse(all_trace_ids)
            ensure_operator_score(trace_ids["v2"])
            lf_urls = langfuse_urls(trace_ids, SESSION_ID)
            # obs-3-4 abre la generación de billing v2 para que se vea su prompt enlazado.
            billing_v2 = next(
                span["span_id"]
                for span in replay["runs"]["v2"]["spans"]
                if span.get("prompt_name") == "meridian-billing-specialist"
            )
            screenshot_entries.extend(
                [
                    {
                        "lesson_id": "obs-3-1",
                        "vendor": "langfuse",
                        "trace_id": trace_ids["v1"],
                        "url": lf_urls["trace_v1"],
                        "output": "artifacts/captures/obs-3-1/langfuse-trace.png",
                    },
                    {
                        "lesson_id": "obs-3-3",
                        "vendor": "langfuse",
                        "session_id": SESSION_ID,
                        "trace_ids": [trace_ids[version] for version in ("v1", "v2", "v3")],
                        "url": lf_urls["session"],
                        "output": "artifacts/captures/obs-3-3/langfuse-session.png",
                    },
                    {
                        "lesson_id": "obs-3-4",
                        "vendor": "langfuse",
                        "trace_id": trace_ids["v2"],
                        "observation_id": billing_v2,
                        "url": f"{lf_urls['trace_v2']}?observation={billing_v2}",
                        "output": "artifacts/captures/obs-3-4/langfuse-prompt-link.png",
                    },
                    {
                        "lesson_id": "obs-3-5",
                        "vendor": "langfuse",
                        "trace_id": trace_ids["v2"],
                        "url": lf_urls["trace_v2"],
                        "output": "artifacts/captures/obs-3-5/langfuse-score.png",
                    },
                ]
            )
        if langsmith_enabled:
            from obs_course.vendors.langsmith import export_traces as export_langsmith

            _, ls_urls = export_langsmith(all_trace_ids)
            screenshot_entries.append(
                {
                    "lesson_id": "obs-4-1",
                    "vendor": "langsmith",
                    "trace_id": trace_ids["v1"],
                    "url": ls_urls["v1"],
                    "output": "artifacts/captures/obs-4-1/langsmith-trace.png",
                }
            )
        if smoke:
            smoke["status"] = "captured"
            smoke["langfuse_api_export"] = langfuse_enabled
            smoke["langsmith_api_export"] = langsmith_enabled
            write_json(ARTIFACTS_ROOT / "vendor-exports" / "dual-otlp.json", smoke)
        write_json(
            ARTIFACTS_ROOT / "vendor-exports" / "trace-urls.json",
            {"schema_version": 1, "screenshots": screenshot_entries},
        )
        capture_all(acquire_lock=False)
        build_index()
    print(f"Live replay escrito en {output.relative_to(PROJECT_ROOT).as_posix()}")


if __name__ == "__main__":
    main()
