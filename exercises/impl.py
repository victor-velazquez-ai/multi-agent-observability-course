"""Elige qué implementación prueba cada `test_solution.py`.

Por defecto se prueba tu `exercise.py`. Con `EXERCISE_IMPL=solution` el mismo test
corre contra `solution.py`, la referencia; así lo hace `scripts/check.py`.
"""

from __future__ import annotations

import importlib
import os
from types import ModuleType

CHOICES = ("exercise", "solution")


def selected() -> str:
    choice = os.getenv("EXERCISE_IMPL", "exercise").strip().lower() or "exercise"
    if choice not in CHOICES:
        raise ValueError("EXERCISE_IMPL debe ser 'exercise' o 'solution'.")
    return choice


def load(package: str) -> ModuleType:
    """Importa `<package>.exercise` o `<package>.solution` según EXERCISE_IMPL."""
    return importlib.import_module(f"{package}.{selected()}")
