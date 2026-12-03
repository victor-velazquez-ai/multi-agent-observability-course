"""Rutas, modelos y versiones que forman parte del contrato público."""

from __future__ import annotations

import os
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_ROOT = PROJECT_ROOT / "data"
ARTIFACTS_ROOT = PROJECT_ROOT / "artifacts"
COORD_ROOT = PROJECT_ROOT / ".coord"
CACHE_ROOT = PROJECT_ROOT / ".cache"
INCIDENT_ROOT = PROJECT_ROOT / "incident" / "OBS-INC-001"


def _optional_path(name: str) -> Path | None:
    value = os.getenv(name, "").strip()
    return Path(value).expanduser() if value else None


# Espejo editorial del estudio de video: solo existe si COURSE_STUDIO_ASSETS apunta a
# esa carpeta. Sin la variable, las capturas quedan únicamente dentro del repo.
VIDEO_ASSETS_ROOT = _optional_path("COURSE_STUDIO_ASSETS")
# Candado de operaciones pesadas. Por defecto vive dentro del clon (.cache/, ignorado
# por git); COURSE_HEAVY_LOCK lo comparte entre repos de una misma máquina y además
# activa la espera de 4,000 MB de memoria libre.
SHARED_HEAVY_LOCK = _optional_path("COURSE_HEAVY_LOCK")
MACHINE_HEAVY_LOCK = SHARED_HEAVY_LOCK or CACHE_ROOT / "heavy.lock"

OPENAI_CHAT_MODEL = "gpt-6-luna"
COURSE_HARD_CAP_USD = 0.50
LESSON_CAP_USD = 0.10

os.environ.setdefault("UV_CACHE_DIR", str(CACHE_ROOT / "uv"))
os.environ.setdefault("UV_PYTHON_DOWNLOADS", "never")
os.environ.setdefault("DO_NOT_TRACK", "1")


def available_memory_mb() -> float:
    """Memoria física disponible; nunca inventa una cifra si no puede medirla."""
    try:
        import psutil

        return psutil.virtual_memory().available / (1024 * 1024)
    except Exception:
        return -1.0


def cache_refresh_enabled() -> bool:
    """`OBS_OPENAI_CACHE=refresh` ignora el cache leído para medir latencia real.

    La llamada pasa igual por reserva y ledger, y el resultado reemplaza la entrada
    del cache, así que una corrida posterior vuelve a ser gratuita.
    """
    mode = os.getenv("OBS_OPENAI_CACHE", "use").strip().lower()
    if mode not in {"use", "refresh"}:
        raise ValueError("OBS_OPENAI_CACHE debe ser 'use' o 'refresh'.")
    return mode == "refresh"


def package_versions() -> dict[str, str]:
    names = (
        "multi-agent-observability-course",
        "langgraph",
        "langchain",
        "langchain-core",
        "langchain-openai",
        "langfuse",
        "langsmith",
        "opentelemetry-api",
        "opentelemetry-sdk",
        "opentelemetry-exporter-otlp-proto-http",
        "pydantic",
    )
    result: dict[str, str] = {}
    for name in names:
        try:
            result[name] = version(name)
        except PackageNotFoundError:
            result[name] = "not-installed"
    return result
