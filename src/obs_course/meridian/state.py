"""Estado público reducido del flujo Meridian."""

from __future__ import annotations

from typing import Any, TypedDict


class ExceptionState(TypedDict, total=False):
    case_id: str
    session_id: str
    user_id: str
    condition: str
    prompt_version: str
    tracking_result: dict[str, Any]
    billing_result: dict[str, Any]
    communication_result: dict[str, Any]
    recommendation: str
