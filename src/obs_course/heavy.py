"""Candado de máquina y puerta de memoria para sync, captura y benchmark."""

from __future__ import annotations

import json
import os
import threading
import time
import uuid
from collections.abc import Iterator
from contextlib import contextmanager, suppress
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .config import MACHINE_HEAVY_LOCK, SHARED_HEAVY_LOCK, available_memory_mb

# La puerta de memoria protege la máquina compartida de producción; en un clon local
# (sin COURSE_HEAVY_LOCK) las demos offline no esperan memoria libre.
MINIMUM_AVAILABLE_MB = 4000.0 if SHARED_HEAVY_LOCK else 0.0
STALE_SECONDS = 30 * 60


@contextmanager
def heavy_lock(
    operation: str,
    *,
    lock_path: str | Path = MACHINE_HEAVY_LOCK,
    minimum_available_mb: float = MINIMUM_AVAILABLE_MB,
    timeout_seconds: float | None = 30 * 60,
) -> Iterator[dict[str, Any]]:
    """Adquiere por creación exclusiva y mantiene heartbeat cada minuto."""
    path = Path(lock_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    token = uuid.uuid4().hex
    started = time.monotonic()
    while True:
        try:
            with path.open("x", encoding="utf-8", newline="\n") as handle:
                json.dump(
                    {
                        "course": "obs",
                        "operation": operation,
                        "pid": os.getpid(),
                        "token": token,
                        "acquired_at_utc": datetime.now(UTC).isoformat(),
                    },
                    handle,
                    sort_keys=True,
                )
                handle.write("\n")
            break
        except FileExistsError:
            try:
                stale = time.time() - path.stat().st_mtime > STALE_SECONDS
            except FileNotFoundError:
                continue
            if stale:
                with suppress(FileNotFoundError):
                    path.unlink()
                continue
            if timeout_seconds is not None and time.monotonic() - started >= timeout_seconds:
                raise TimeoutError(f"No se pudo adquirir {path}") from None
            time.sleep(2)

    stop = threading.Event()

    def heartbeat() -> None:
        while not stop.wait(60):
            with suppress(FileNotFoundError):
                path.touch()

    thread = threading.Thread(target=heartbeat, daemon=True)
    thread.start()
    try:
        available = available_memory_mb()
        while minimum_available_mb > 0:
            available = available_memory_mb()
            if available >= minimum_available_mb:
                break
            if available < 0:
                raise RuntimeError("No fue posible medir la memoria disponible con psutil.")
            if timeout_seconds is not None and time.monotonic() - started >= timeout_seconds:
                raise TimeoutError("No se alcanzaron 4,000 MB de memoria disponible")
            time.sleep(15)
        yield {"available_memory_mb": round(available, 2), "lock_path": str(path)}
    finally:
        stop.set()
        thread.join(timeout=1)
        try:
            owner = json.loads(path.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError):
            owner = {}
        if owner.get("token") == token:
            path.unlink(missing_ok=True)
