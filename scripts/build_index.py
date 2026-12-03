"""Construye el índice editorial desde run.json; no acepta cifras manuales."""

from __future__ import annotations

import json

from capture_all import LESSONS

from obs_course.config import PROJECT_ROOT, VIDEO_ASSETS_ROOT


def main() -> None:
    if VIDEO_ASSETS_ROOT is None:
        # Sin COURSE_STUDIO_ASSETS no hay espejo editorial que indexar.
        return
    lines = [
        "# Capturas de Observabilidad — curso 06",
        "",
        "Generado desde cada `run.json`. `no narrable` se reserva para métricas "
        "de claude-sub; este curso no captura Claude.",
        "",
        "| Lección | Comando | Proveedor / modelo | Versiones | UTC | Ledger USD | Valores clave |",
        "|---|---|---|---|---|---:|---|",
    ]
    for lesson_id in LESSONS:
        run_path = PROJECT_ROOT / "artifacts" / "captures" / lesson_id / "run.json"
        run = json.loads(run_path.read_text(encoding="utf-8"))
        versions = run["package_versions"]
        short_versions = ", ".join(
            f"{name} {versions.get(name)}"
            for name in ("langfuse", "langsmith", "opentelemetry-sdk", "langgraph")
        )
        provider = run.get("provider") or "none"
        model = run.get("model_id") or "—"
        values = "; ".join(f"{key}={value}" for key, value in run.get("key_values", {}).items())
        command = run["command"].replace("|", "\\|")
        lines.append(
            f"| {lesson_id} | `{command}` | {provider} / {model} | {short_versions} | "
            f"{run['timestamp_utc']} | {run['ledger_total_usd']:.10f} | {values} |"
        )
    VIDEO_ASSETS_ROOT.mkdir(parents=True, exist_ok=True)
    (VIDEO_ASSETS_ROOT / "INDEX.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8", newline="\n"
    )
    print(f"INDEX escrito en {VIDEO_ASSETS_ROOT / 'INDEX.md'}")


if __name__ == "__main__":
    main()
