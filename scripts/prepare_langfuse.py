"""Reconcilia v1/v2/v3 del prompt administrado sin llamar a OpenAI."""

from __future__ import annotations

import os

from obs_course.heavy import heavy_lock
from obs_course.vendors.langfuse import ensure_prompts


def main() -> None:
    if not os.getenv("LANGFUSE_PUBLIC_KEY") or not os.getenv("LANGFUSE_SECRET_KEY"):
        raise SystemExit("Faltan las credenciales de Langfuse en este proceso.")
    with heavy_lock("obs prepare Langfuse prompts"):
        mapping = ensure_prompts()
    print("Versiones enlazables: " + ", ".join(f"{key}->{value}" for key, value in mapping.items()))


if __name__ == "__main__":
    main()
