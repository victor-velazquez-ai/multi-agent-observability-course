"""Grafo determinista para explicar la topología sin gastar tokens."""

from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from .state import ExceptionState
from .tools import billing_context, communication_context, tracking_context


def build_offline_graph():
    def tracking(state: ExceptionState) -> dict:
        return {"tracking_result": tracking_context(state["case_id"])}

    def billing(state: ExceptionState) -> dict:
        facts = billing_context(state["case_id"])
        return {
            "billing_result": {
                **facts,
                "recommendation": "send_to_finance_review",
                "requires_human_review": True,
            }
        }

    def communication(state: ExceptionState) -> dict:
        facts = communication_context(state["case_id"])
        return {"communication_result": {**facts, "channel": "email"}}

    def supervisor(_: ExceptionState) -> dict:
        return {
            "recommendation": (
                "Keep the service credit pending finance review and send the confirmed "
                "Friday 4:30 p.m. Central delivery window to Atlas Outdoor Supply."
            )
        }

    builder = StateGraph(ExceptionState)
    builder.add_node("tracking", tracking)
    builder.add_node("billing", billing)
    builder.add_node("communication", communication)
    builder.add_node("supervisor", supervisor)
    builder.add_edge(START, "tracking")
    builder.add_edge("tracking", "billing")
    builder.add_edge("billing", "communication")
    builder.add_edge("communication", "supervisor")
    builder.add_edge("supervisor", END)
    return builder.compile()


def run_offline_case(case_id: str = "MX-2048") -> ExceptionState:
    return build_offline_graph().invoke(
        {
            "case_id": case_id,
            "session_id": "mx-2048-review-2026-12-02",
            "user_id": "meridian-ops-07",
            "condition": "baseline",
            "prompt_version": "v1",
        }
    )
