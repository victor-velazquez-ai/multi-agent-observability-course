"""Tools de lectura: cada especialista recibe únicamente su contrato."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..config import DATA_ROOT


def _load(name: str) -> list[dict[str, Any]]:
    return json.loads((DATA_ROOT / "meridian" / name).read_text(encoding="utf-8"))


def _one(name: str, field: str, value: str) -> dict[str, Any]:
    for record in _load(name):
        if record.get(field) == value:
            return record
    raise KeyError(f"No se encontró {value} en {name}")


def case_record(case_id: str = "MX-2048") -> dict[str, Any]:
    return _one("cases.json", "case_id", case_id)


def shipment_record(case_id: str = "MX-2048") -> dict[str, Any]:
    return _one("shipments.json", "case_id", case_id)


def invoice_record(case_id: str = "MX-2048") -> dict[str, Any]:
    return _one("invoices.json", "case_id", case_id)


def policy_record(policy_id: str) -> dict[str, Any]:
    return _one("policies.json", "policy_id", policy_id)


def tracking_context(case_id: str = "MX-2048") -> dict[str, Any]:
    shipment = shipment_record(case_id)
    return {
        key: shipment[key]
        for key in (
            "shipment_id",
            "carrier",
            "service_level",
            "status",
            "delay_hours",
            "committed_transit_hours",
            "latest_scan",
            "latest_scan_at",
            "revised_eta",
        )
    }


def billing_context(case_id: str = "MX-2048") -> dict[str, Any]:
    invoice = invoice_record(case_id)
    policy = policy_record("ML-PREM-2026-04")
    return {
        "invoice_id": invoice["invoice_id"],
        "invoice_status": invoice["status"],
        "freight_charge_usd": invoice["freight_charge_usd"],
        "refund_requested_usd": invoice["refund_requested_usd"],
        "approval_status": invoice["approval_status"],
        "contract_reference": invoice["contract_reference"],
        "approval_rule": policy["approval_rule"],
    }


def communication_context(case_id: str = "MX-2048") -> dict[str, Any]:
    case = case_record(case_id)
    shipment = shipment_record(case_id)
    policy = policy_record("ML-COMMS-2026-02")
    return {
        "customer_name": case["customer_name"],
        "shipment_id": shipment["shipment_id"],
        "status": shipment["status"],
        "revised_eta": shipment["revised_eta"],
        "communication_rule": policy["approval_rule"],
    }


def full_timeline(case_id: str = "MX-2048") -> str:
    shipment = shipment_record(case_id)
    lines = shipment.get("timeline", [])
    return "\n".join(f"- {line}" for line in lines)


def data_files() -> tuple[Path, ...]:
    return tuple(sorted((DATA_ROOT / "meridian").glob("*.json")))
