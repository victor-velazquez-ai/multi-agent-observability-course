"""Captura UIs reales con Edge instalado; no descarga navegador ni driver."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from urllib.parse import urlparse

from obs_course.config import ARTIFACTS_ROOT, PROJECT_ROOT, VIDEO_ASSETS_ROOT
from obs_course.manifests import build_file_manifest, write_json

EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
PROFILE = Path(r"C:\Users\rotci\Documents\AI\_edge-profile-cursos")
ALLOWED_HOSTS = {"us.cloud.langfuse.com", "smith.langchain.com"}


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--only", nargs="*", help="lesson_id a recapturar; por defecto todas")
    args = parser.parse_args()
    if not EDGE.exists():
        raise SystemExit(f"Edge instalado no encontrado: {EDGE}")
    source = ARTIFACTS_ROOT / "vendor-exports" / "trace-urls.json"
    if not source.exists():
        raise SystemExit("Falta artifacts/vendor-exports/trace-urls.json")
    entries = json.loads(source.read_text(encoding="utf-8"))["screenshots"]
    if args.only:
        entries = [entry for entry in entries if entry["lesson_id"] in args.only]
    changed_lessons = set()
    for entry in entries:
        url = entry["url"]
        if urlparse(url).hostname not in ALLOWED_HOSTS:
            raise SystemExit(f"Host no permitido para screenshot: {url}")
        output = (PROJECT_ROOT / entry["output"]).resolve()
        captures_root = (ARTIFACTS_ROOT / "captures").resolve()
        if captures_root not in output.parents or output.suffix.lower() != ".png":
            raise SystemExit(f"Destino de screenshot fuera de artifacts/captures: {output}")
        output.parent.mkdir(parents=True, exist_ok=True)
        command = [
            str(EDGE),
            "--headless=new",
            f"--screenshot={output}",
            "--window-size=1920,1080",
            "--virtual-time-budget=8000",
            f"--user-data-dir={PROFILE}",
            url,
        ]
        completed = subprocess.run(command, check=False, capture_output=True, text=True)
        if completed.returncode:
            raise SystemExit(f"Edge falló para {entry['lesson_id']}: {completed.returncode}")
        changed_lessons.add(entry["lesson_id"])
        print(f"{entry['lesson_id']}: {output.relative_to(PROJECT_ROOT)}")
    for lesson_id in sorted(changed_lessons):
        capture = ARTIFACTS_ROOT / "captures" / lesson_id
        write_json(capture / "manifest.json", build_file_manifest(capture))
        mirror = VIDEO_ASSETS_ROOT / lesson_id
        if mirror.exists():
            shutil.rmtree(mirror)
        shutil.copytree(capture, mirror)


if __name__ == "__main__":
    main()
