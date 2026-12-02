"""Regenera las 17 capturas en orden y sin red."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

from obs_course.config import PROJECT_ROOT
from obs_course.heavy import heavy_lock

LESSONS = (
    "obs-1-1",
    "obs-1-2",
    "obs-2-1",
    "obs-2-2",
    "obs-2-3",
    "obs-3-1",
    "obs-3-2",
    "obs-3-3",
    "obs-3-4",
    "obs-3-5",
    "obs-4-1",
    "obs-4-2",
    "obs-5-1",
    "obs-5-2",
    "obs-5-3",
    "obs-6-1",
    "obs-6-2",
)


def capture_all(*, acquire_lock: bool = True) -> None:
    environment = os.environ.copy()
    environment.update({"PYTHONUTF8": "1", "OBS_HEAVY_LOCK_HELD": "1"})

    def run() -> None:
        for index, lesson_id in enumerate(LESSONS, 1):
            module = f"obs_course.demos.{lesson_id.replace('-', '_')}"
            capture_dir = Path("artifacts") / "captures" / lesson_id
            print(f"[{index:02d}/{len(LESSONS)}] {lesson_id}", flush=True)
            completed = subprocess.run(
                [sys.executable, "-m", module, "--capture-dir", capture_dir.as_posix()],
                cwd=PROJECT_ROOT,
                env=environment,
                text=True,
                encoding="utf-8",
                errors="replace",
                capture_output=True,
                check=False,
            )
            sys.stdout.write(completed.stdout)
            sys.stderr.write(completed.stderr)
            if completed.returncode:
                raise SystemExit(f"{lesson_id} falló con exit code {completed.returncode}")

    if acquire_lock:
        with heavy_lock("obs capture-all"):
            run()
    else:
        run()
    print("17/17 capturas regeneradas.")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--lock-held", action="store_true")
    args = parser.parse_args()
    capture_all(acquire_lock=not args.lock_held)


if __name__ == "__main__":
    main()
