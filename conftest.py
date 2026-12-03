"""pyproject usa --basetemp=.cache/pytest y pytest no crea el padre en un clon nuevo."""

from pathlib import Path

(Path(__file__).resolve().parent / ".cache").mkdir(exist_ok=True)
