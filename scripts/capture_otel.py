"""Smoke OTLP dual sin OpenAI; guarda export API de ambos destinos."""

from __future__ import annotations

import os

from obs_course.config import ARTIFACTS_ROOT, PROJECT_ROOT
from obs_course.heavy import heavy_lock
from obs_course.manifests import write_json
from obs_course.vendors.langfuse import export_traces as export_langfuse
from obs_course.vendors.langsmith import export_traces as export_langsmith
from obs_course.vendors.smoke import run_dual_otlp_smoke


def main() -> None:
    required = (
        "LANGFUSE_PUBLIC_KEY",
        "LANGFUSE_SECRET_KEY",
        "LANGSMITH_API_KEY",
        "LANGSMITH_AGENT_ID",
        "LANGSMITH_AGENT_ENVIRONMENT",
    )
    missing = [name for name in required if not os.getenv(name)]
    if missing:
        raise SystemExit("Faltan variables de vendor: " + ", ".join(missing))
    with heavy_lock("obs dual OTLP smoke"):
        result = run_dual_otlp_smoke()
        trace_ids = {"smoke": result["trace_id"]}
        export_langfuse(trace_ids)
        export_langsmith(trace_ids)
        result.update(
            {
                "status": "captured",
                "langfuse_api_export": True,
                "langsmith_api_export": True,
            }
        )
        output = ARTIFACTS_ROOT / "vendor-exports" / "dual-otlp.json"
        write_json(output, result)
    print(output.relative_to(PROJECT_ROOT).as_posix())


if __name__ == "__main__":
    main()
