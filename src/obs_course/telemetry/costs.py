"""Costo de generaciones y agregación sin doble conteo."""

from __future__ import annotations

from decimal import Decimal
from typing import Any


def generation_cost(
    *,
    uncached_input_tokens: int,
    cached_read_tokens: int = 0,
    cache_write_tokens: int = 0,
    output_tokens: int,
) -> dict[str, Any]:
    buckets = (uncached_input_tokens, cached_read_tokens, cache_write_tokens, output_tokens)
    if any(value < 0 for value in buckets):
        raise ValueError("Los buckets de tokens no pueden ser negativos")
    rates = (Decimal("0.10"), Decimal("0.01"), Decimal("0.125"), Decimal("0.50"))
    raw = sum(Decimal(value) * rate for value, rate in zip(buckets, rates, strict=True))
    cost = raw / Decimal(1_000_000)
    return {
        "uncached_input_tokens": uncached_input_tokens,
        "cached_read_tokens": cached_read_tokens,
        "cache_write_tokens": cache_write_tokens,
        "output_tokens": output_tokens,
        "cost_usd": float(cost),
        "effective_date": "2026-12-02",
    }


def aggregate_leaf_costs(spans: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Suma cada generación descendiente una sola vez por span ID."""
    children: dict[str | None, list[dict[str, Any]]] = {}
    for span in spans:
        children.setdefault(span.get("parent_span_id"), []).append(span)

    def descendants(span_id: str) -> set[str]:
        found: set[str] = set()
        stack = list(children.get(span_id, []))
        while stack:
            item = stack.pop()
            if item["span_id"] in found:
                continue
            found.add(item["span_id"])
            stack.extend(children.get(item["span_id"], []))
        return found

    by_id = {span["span_id"]: span for span in spans}
    rows = []
    for span in spans:
        leaf_ids = {
            item_id
            for item_id in descendants(span["span_id"])
            if by_id[item_id].get("kind") == "generation"
        }
        if span.get("kind") == "generation":
            leaf_ids.add(span["span_id"])
        rows.append(
            {
                "span_id": span["span_id"],
                "name": span["name"],
                "kind": span["kind"],
                "generation_leaf_ids": sorted(leaf_ids),
                "subtree_cost_usd": round(
                    sum(float(by_id[item_id].get("cost_usd", 0)) for item_id in leaf_ids), 10
                ),
                "subtree_input_tokens": sum(
                    int(by_id[item_id].get("input_tokens", 0)) for item_id in leaf_ids
                ),
                "subtree_output_tokens": sum(
                    int(by_id[item_id].get("output_tokens", 0)) for item_id in leaf_ids
                ),
            }
        )
    return rows
