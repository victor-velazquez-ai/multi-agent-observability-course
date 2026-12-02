"""Responses API con request-hash cache y ledger obligatorio."""

from __future__ import annotations

import json
import math
import os
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from langchain_core.messages import AIMessage, BaseMessage
from langchain_openai import ChatOpenAI

from .config import ARTIFACTS_ROOT, LESSON_CAP_USD, OPENAI_CHAT_MODEL
from .ledger import OpenAILedger, file_lock
from .manifests import canonical_json_bytes, sha256_bytes, write_json
from .telemetry.costs import generation_cost


@dataclass(frozen=True)
class CachedChatResult:
    content: Any
    model_id: str
    request_hash: str
    cache_hit: bool
    input_tokens: int
    cached_read_tokens: int
    cache_write_tokens: int
    output_tokens: int
    cost_usd: float
    response_metadata: dict[str, Any]


def _json_safe(value: Any) -> Any:
    return json.loads(json.dumps(value, ensure_ascii=False, default=str))


def _normalise_messages(messages: list[BaseMessage]) -> list[dict[str, Any]]:
    result = []
    for message in messages:
        role = {"human": "user", "ai": "assistant"}.get(message.type, message.type)
        result.append({"role": role, "content": _json_safe(message.content)})
    return result


def request_hash(model: str, payload: Any) -> str:
    value = {"kind": "responses", "model": model, "payload": payload}
    return sha256_bytes(canonical_json_bytes(value))


def estimate_worst_case(payload: Any, max_output_tokens: int) -> float:
    input_tokens = math.ceil(len(json.dumps(payload, ensure_ascii=False)) / 4) + 256
    return float(
        generation_cost(uncached_input_tokens=input_tokens, output_tokens=max_output_tokens)[
            "cost_usd"
        ]
    )


def _usage(message: AIMessage) -> tuple[int, int, int, int]:
    usage = message.usage_metadata or {}
    if "input_tokens" not in usage or "output_tokens" not in usage:
        raise RuntimeError("OpenAI no reportó input_tokens/output_tokens; no se estiman.")
    details = usage.get("input_token_details") or {}
    input_tokens = int(usage["input_tokens"])
    output_tokens = int(usage["output_tokens"])
    cached_read = int(details.get("cache_read", 0) or 0)
    cache_write = int(details.get("cache_write", 0) or 0)
    uncached = input_tokens - cached_read - cache_write
    if uncached < 0:
        raise RuntimeError("Los buckets de input reportados no son exclusivos.")
    return uncached, cached_read, cache_write, output_tokens


def cache_refresh_enabled() -> bool:
    """`OBS_OPENAI_CACHE=refresh` ignora el cache leído para medir latencia real.

    La llamada pasa igual por reserva y ledger, y el resultado reemplaza la entrada
    del cache, así que una corrida posterior vuelve a ser gratuita.
    """
    mode = os.getenv("OBS_OPENAI_CACHE", "use").strip().lower()
    if mode not in {"use", "refresh"}:
        raise ValueError("OBS_OPENAI_CACHE debe ser 'use' o 'refresh'.")
    return mode == "refresh"


def budgeted_openai_chat(
    messages: list[BaseMessage],
    *,
    lesson_id: str,
    max_output_tokens: int = 220,
    lesson_cap_usd: float = LESSON_CAP_USD,
    cache_root: str | Path | None = None,
) -> CachedChatResult:
    """Hace una llamada como máximo; el SDK tiene retries ocultos desactivados."""
    payload = {
        "messages": _normalise_messages(messages),
        "max_output_tokens": max_output_tokens,
        "reasoning_effort": "none",
        "output_version": "responses/v1",
    }
    digest = request_hash(OPENAI_CHAT_MODEL, payload)
    root = Path(cache_root or ARTIFACTS_ROOT / "cache" / "openai")
    cache_path = root / f"{digest}.json"
    with file_lock(cache_path.with_suffix(".lock")):
        if cache_path.exists() and not cache_refresh_enabled():
            cached = json.loads(cache_path.read_text(encoding="utf-8"))
            return CachedChatResult(**{**cached, "cache_hit": True})
        ledger = OpenAILedger()
        reservation = ledger.reserve(
            request_hash=digest,
            lesson_id=lesson_id,
            estimated_max_usd=estimate_worst_case(payload, max_output_tokens),
            lesson_cap_usd=lesson_cap_usd,
        )
        try:
            model = ChatOpenAI(
                model=OPENAI_CHAT_MODEL,
                use_responses_api=True,
                output_version="responses/v1",
                reasoning_effort="none",
                max_completion_tokens=max_output_tokens,
                max_retries=0,
            )
            message = model.invoke(messages)
            if not isinstance(message, AIMessage):
                raise RuntimeError("La respuesta no fue AIMessage")
            uncached, cached_read, cache_write, output_tokens = _usage(message)
            cost = generation_cost(
                uncached_input_tokens=uncached,
                cached_read_tokens=cached_read,
                cache_write_tokens=cache_write,
                output_tokens=output_tokens,
            )
            metadata = _json_safe(message.response_metadata or {})
            model_id = str(metadata.get("model_name") or metadata.get("model") or OPENAI_CHAT_MODEL)
            result = CachedChatResult(
                content=_json_safe(message.content),
                model_id=model_id,
                request_hash=digest,
                cache_hit=False,
                input_tokens=uncached + cached_read + cache_write,
                cached_read_tokens=cached_read,
                cache_write_tokens=cache_write,
                output_tokens=output_tokens,
                cost_usd=float(cost["cost_usd"]),
                response_metadata=metadata,
            )
            write_json(cache_path, asdict(result))
            ledger.finish(
                reservation,
                input_tokens=result.input_tokens,
                uncached_input_tokens=uncached,
                cached_read_tokens=cached_read,
                cache_write_tokens=cache_write,
                output_tokens=output_tokens,
                cost_usd=result.cost_usd,
                model_id=model_id,
                status="ok",
            )
            return result
        except Exception as exc:
            ledger.fail(reservation, type(exc).__name__)
            raise
