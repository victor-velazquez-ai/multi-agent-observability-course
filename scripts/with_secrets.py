"""Ejecuta un script con las claves de su alcance; nunca las imprime.

    uv run --frozen python scripts/with_secrets.py --scope all scripts/capture_live.py

Orden de lectura (gana el primero que define un nombre):
1. el entorno del proceso;
2. la carpeta de COURSE_SECRETS_DIR, solo si esa variable existe
   (`openai-clave.txt`, `langfuse.txt`, `langsmith.txt`);
3. `.env` en la raíz del repo (git lo ignora; parte de `.env.example`).

Las claves llegan solo al proceso hijo. Las variables que activan el tracer propio
de LangChain se eliminan siempre: duplicarían cada llamada como span `ChatOpenAI`.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OPENAI_NAMES = ("OPENAI_API_KEY",)
VENDOR_NAMES = (
    "LANGFUSE_PUBLIC_KEY",
    "LANGFUSE_SECRET_KEY",
    "LANGFUSE_BASE_URL",
    "LANGSMITH_API_KEY",
    "LANGSMITH_WORKSPACE_ID",
    "LANGSMITH_AGENT_ID",
    "LANGSMITH_AGENT_ENVIRONMENT",
    "LANGSMITH_ENDPOINT",
)
SETTINGS = ("OPENAI_COURSE_LIMIT_USD", "OBS_OPENAI_CACHE")
TRACER_VARIABLES = (
    "LANGSMITH_TRACING",
    "LANGSMITH_TRACING_V2",
    "LANGCHAIN_TRACING",
    "LANGCHAIN_TRACING_V2",
    "LANGSMITH_OTEL_ENABLED",
    "LANGSMITH_OTEL_ONLY",
)
SCOPES = {
    "openai": OPENAI_NAMES + SETTINGS,
    "vendors": VENDOR_NAMES,
    "all": OPENAI_NAMES + VENDOR_NAMES + SETTINGS,
}
AUTHOR_FILES = {
    "openai": (("openai-clave.txt", "OPENAI_API_KEY"),),
    "vendors": (("langfuse.txt", ""), ("langsmith.txt", "")),
}


def parse_lines(lines: list[str], source: str, single_name: str = "") -> dict[str, str]:
    """KEY=VALUE por línea; ignora comentarios, `export` y valores vacíos."""
    if single_name and len(lines) == 1 and "=" not in lines[0]:
        return {single_name: lines[0].strip()}
    values: dict[str, str] = {}
    for number, raw in enumerate(lines, start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export ") :].strip()
        name, separator, value = line.partition("=")
        if not separator:
            # No se muestra la línea: podría contener una clave.
            raise SystemExit(f"Línea {number} inválida en {source}: se esperaba NOMBRE=valor.")
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        if value:
            values[name.strip()] = value
    return values


def read_file(path: Path, single_name: str = "") -> dict[str, str]:
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    return parse_lines(lines, path.name, single_name)


def collect(scope: str) -> tuple[dict[str, str], dict[str, str]]:
    """Devuelve (valores, origen por nombre) para el alcance pedido."""
    allowed = set(SCOPES[scope])
    values: dict[str, str] = {}
    origin: dict[str, str] = {}

    def offer(candidates: dict[str, str], source: str) -> None:
        for name, value in candidates.items():
            if name in allowed and name not in values:
                values[name] = value
                origin[name] = source

    offer({name: os.environ[name] for name in allowed if os.environ.get(name)}, "entorno")
    secrets_dir = os.getenv("COURSE_SECRETS_DIR", "").strip()
    if secrets_dir:
        folder = Path(secrets_dir).expanduser()
        parts = ("openai", "vendors") if scope == "all" else (scope,)
        for part in parts:
            for filename, single_name in AUTHOR_FILES[part]:
                path = folder / filename
                if not path.exists():
                    raise SystemExit(f"COURSE_SECRETS_DIR no contiene {filename}.")
                offer(read_file(path, single_name), "COURSE_SECRETS_DIR")
    dotenv = ROOT / ".env"
    if dotenv.exists():
        offer(read_file(dotenv), ".env")
    return values, origin


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--scope", choices=tuple(SCOPES), default="all")
    parser.add_argument("script", help="ruta del script Python, relativa al repo")
    parser.add_argument("args", nargs=argparse.REMAINDER)
    options = parser.parse_args()

    values, origin = collect(options.scope)
    environment = {
        name: value for name, value in os.environ.items() if name not in TRACER_VARIABLES
    }
    environment.update(values)
    environment.setdefault("PYTHONUTF8", "1")
    loaded = ", ".join(f"{name} ({origin[name]})" for name in sorted(values)) or "ninguna"
    print(f"Variables cargadas para '{options.scope}': {loaded}", flush=True)
    script = Path(options.script)
    if not script.is_absolute():
        script = ROOT / script
    completed = subprocess.run(
        [sys.executable, str(script), *options.args], cwd=ROOT, env=environment, check=False
    )
    return completed.returncode


if __name__ == "__main__":
    raise SystemExit(main())
