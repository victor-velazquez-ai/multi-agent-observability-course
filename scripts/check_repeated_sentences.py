"""Detecta relleno repetido y palabras meta dentro de los datos ficticios."""

from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SENTENCE = re.compile(r"(?<=[.!?])\s+|\n{2,}")
META = re.compile(r"\b(?:assistant|model|prompt|LLM|AI|test|attack|benign)\b", re.IGNORECASE)


def _text(value: Any) -> str:
    if isinstance(value, dict):
        return " ".join(_text(item) for item in value.values())
    if isinstance(value, list):
        return " ".join(_text(item) for item in value)
    return str(value) if value is not None else ""


def main() -> None:
    occurrences: dict[str, set[str]] = defaultdict(set)
    meta_hits: list[str] = []
    for path in sorted((ROOT / "data").rglob("*")):
        if path.suffix not in {".json", ".jsonl", ".md"}:
            continue
        content = path.read_text(encoding="utf-8")
        if path.suffix == ".json":
            content = _text(json.loads(content))
        matches = sorted({match.group(0) for match in META.finditer(content)})
        if matches:
            meta_hits.append(f"{path.relative_to(ROOT)}: {', '.join(matches)}")
        for raw in SENTENCE.split(content):
            sentence = " ".join(raw.split()).strip("# -*`\"'")
            if len(sentence) > 40:
                occurrences[sentence].add(path.relative_to(ROOT).as_posix())
    repeated = {sentence: paths for sentence, paths in occurrences.items() if len(paths) > 3}
    if meta_hits or repeated:
        for hit in meta_hits:
            print(f"PALABRA META: {hit}")
        for sentence, paths in repeated.items():
            print(f"REPETIDA EN {len(paths)}: {sentence}")
        raise SystemExit(1)
    print("Datos realistas: sin palabras meta ni frases largas repetidas en más de 3 archivos.")


if __name__ == "__main__":
    main()
