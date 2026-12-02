"""Carga y render de versiones sin ocultar el texto usado."""

from __future__ import annotations

import json
from pathlib import Path

from ..config import INCIDENT_ROOT
from ..meridian.tools import billing_context, full_timeline

PROMPT_NAME = "meridian-billing-specialist"
VERSIONS = ("v1", "v2", "v3")


def prompt_path(version: str) -> Path:
    if version not in VERSIONS:
        raise ValueError(f"Versión desconocida: {version}")
    return INCIDENT_ROOT / "prompts" / f"{version}.txt"


def render_billing_prompt(version: str, case_id: str = "MX-2048") -> str:
    template = prompt_path(version).read_text(encoding="utf-8")
    context = json.dumps(billing_context(case_id), ensure_ascii=False, sort_keys=True, indent=2)
    return template.format(billing_context=context, full_timeline=full_timeline(case_id))


def billing_messages(version: str, case_id: str = "MX-2048") -> tuple[str, str]:
    """Separa el template congelado entre instrucciones y contexto de usuario."""
    rendered = render_billing_prompt(version, case_id)
    markers = {
        "v1": "\n\nBilling facts:\n",
        "v2": "\n\nBilling facts and complete case history included again in user context:\n",
        "v3": "\n\nBilling facts:\n",
    }
    system, user = rendered.split(markers[version], maxsplit=1)
    return system, user
