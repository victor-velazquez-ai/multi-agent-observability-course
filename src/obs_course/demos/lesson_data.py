"""Cálculos que alimentan las 17 capturas; ningún número se teclea en la UI."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..config import ARTIFACTS_ROOT, INCIDENT_ROOT, PROJECT_ROOT
from ..feedback.dataset_candidates import build_dataset_candidate
from ..incident.diagnose import diagnose_incident
from ..manifests import sha256_file
from ..meridian.graph import run_offline_case
from ..prompts.registry import PROMPT_NAME, VERSIONS, prompt_path, render_billing_prompt
from ..telemetry.costs import aggregate_leaf_costs
from ..telemetry.fixtures import fixture_trace, incident_fixture_comparison
from ..telemetry.otel import console_span_demo
from ..telemetry.propagation import propagation_demo
from ..telemetry.scrub import scrub


def _json(path: Path) -> Any | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def trace_for(version: str) -> dict[str, Any]:
    live = _json(ARTIFACTS_ROOT / "replay" / "live-runs.json")
    if live and version in live.get("runs", {}):
        return live["runs"][version]
    return fixture_trace(version)


def comparison() -> dict[str, Any]:
    live = _json(ARTIFACTS_ROOT / "replay" / "live-runs.json")
    if live and live.get("comparison"):
        return live["comparison"]
    return incident_fixture_comparison()


def _vendor(name: str, artifact: str) -> dict[str, Any]:
    path = ARTIFACTS_ROOT / "vendor-exports" / name / artifact
    value = _json(path)
    if value is not None:
        return {
            "status": "captured",
            "path": path.relative_to(PROJECT_ROOT).as_posix(),
            "export": value,
        }
    return {
        "status": "pending_vendor_credentials",
        "vendor": name,
        "fabricated_ui": False,
        "message": "No vendor export exists; the offline replay is shown and labeled.",
    }


def _tree_lines(spans: list[dict[str, Any]]) -> list[str]:
    children: dict[str | None, list[dict[str, Any]]] = {}
    for span in spans:
        children.setdefault(span.get("parent_span_id"), []).append(span)
    lines: list[str] = []

    def visit(parent: str | None, depth: int) -> None:
        for span in sorted(children.get(parent, []), key=lambda item: item.get("start_ms", 0)):
            lines.append(f"{'  ' * depth}{span['kind']}: {span['name']}")
            visit(span["span_id"], depth + 1)

    visit(None, 0)
    return lines


def lesson_artifacts(lesson_id: str) -> tuple[dict[str, Any], dict[str, Any], list[str]]:
    """Devuelve artifacts, valores narrables y líneas de terminal."""
    baseline = trace_for("v1")
    incident = trace_for("v2")
    fixed = trace_for("v3")
    diff = comparison()

    if lesson_id == "obs-1-1":
        response = run_offline_case()
        artifacts = {"response.json": response, "comparison.json": diff}
        keys = {
            "measurement_source": diff["source"],
            "narratable_metrics": diff["narratable_metrics"],
            "response_requires_human_review": response["billing_result"]["requires_human_review"],
        }
        lines = ["MX-2048: recommendation remains correct", f"measurement={diff['source']}"]
        return artifacts, keys, lines

    if lesson_id == "obs-1-2":
        tree = {
            "trace_id": baseline["trace_id"],
            "tree": _tree_lines(baseline["spans"]),
            "spans": baseline["spans"],
        }
        return (
            {"trace-tree.json": tree},
            {"span_count": len(tree["spans"]), "trace_id": tree["trace_id"]},
            tree["tree"],
        )

    if lesson_id == "obs-2-1":
        value = console_span_demo()
        keys = {
            "otel_tracing_stability": "Stable",
            "genai_conventions_stability": "Development",
            "attribute_count": len(value["attributes"]),
        }
        return (
            {"console-span.json": value},
            keys,
            [f"{name}={item}" for name, item in value["attributes"].items()],
        )

    if lesson_id == "obs-2-2":
        value = propagation_demo()
        keys = {
            "linked_one_trace": value["linked"]["one_trace"],
            "linked_correct_parent": value["linked"]["correct_parent"],
            "broken_one_trace": value["broken"]["one_trace"],
        }
        return (
            {"propagation.json": value},
            keys,
            [
                f"linked: one_trace={keys['linked_one_trace']} "
                f"correct_parent={keys['linked_correct_parent']}",
                f"broken: one_trace={keys['broken_one_trace']}",
            ],
        )

    if lesson_id == "obs-2-3":
        dual = _json(ARTIFACTS_ROOT / "vendor-exports" / "dual-otlp.json") or {
            "status": "pending_vendor_credentials",
            "trace_id": baseline["trace_id"],
            "langfuse": {"endpoint": "/api/public/otel/v1/traces", "sent": False},
            "langsmith": {"endpoint": "/otel/v1/traces", "sent": False},
            "collector_used": False,
        }
        langfuse = _vendor("langfuse", "trace-smoke.json")
        langsmith = _vendor("langsmith", "trace-smoke.json")
        trace_id = dual["trace_id"]
        exported_ids = []
        if langfuse["status"] == "captured":
            exported_ids.append(langfuse["export"]["trace_id"])
        if langsmith["status"] == "captured":
            exported_ids.append(langsmith["export"]["langsmith_trace_id"].replace("-", ""))
        same_trace = bool(exported_ids) and all(value == trace_id for value in exported_ids)
        keys = {
            "same_trace_id": same_trace,
            "collector_used": False,
            "live_export_complete": dual["status"] == "captured",
        }
        return (
            {
                "dual-otlp.json": dual,
                "langfuse-export.json": langfuse,
                "langsmith-export.json": langsmith,
            },
            keys,
            [
                f"trace_id={trace_id}",
                f"dual_export={dual['status']}",
            ],
        )

    if lesson_id == "obs-3-1":
        vendor = _vendor("langfuse", "trace-v1.json")
        keys = {
            "langfuse_status": vendor["status"],
            "trace_id": baseline["trace_id"],
            "fabricated_ui": False,
        }
        return (
            {"langfuse-export.json": vendor, "replay.json": baseline},
            keys,
            [f"Langfuse={vendor['status']}", f"trace_id={baseline['trace_id']}"],
        )

    if lesson_id == "obs-3-2":
        rows = aggregate_leaf_costs(baseline["spans"])
        generation_rows = [row for row in rows if row["kind"] == "generation"]
        trace_cost = round(sum(row["subtree_cost_usd"] for row in generation_rows), 10)
        report = {
            "source": baseline["source"],
            "narratable_metrics": baseline["narratable_metrics"],
            "rule": "Only unique generation leaves own tokens and cost.",
            "rows": rows,
            "trace_cost_usd": trace_cost,
        }
        keys = {
            "generation_count": len(generation_rows),
            "trace_cost_usd": trace_cost,
            "narratable_metrics": report["narratable_metrics"],
        }
        return (
            {"cost-report.json": report},
            keys,
            [f"generation leaves={len(generation_rows)}", f"trace cost={trace_cost:.10f} USD"],
        )

    if lesson_id == "obs-3-3":
        records = [
            {
                "trace_id": baseline["trace_id"],
                "session_id": "mx-2048-review-2026-12-02",
                "user_id": "meridian-ops-07",
                "tags": ["course-06", "baseline", "mx-2048"],
            },
            {
                "trace_id": incident["trace_id"],
                "session_id": "mx-2048-review-2026-12-02",
                "user_id": "meridian-ops-07",
                "tags": ["course-06", "incident", "mx-2048"],
            },
            {
                "trace_id": fixed["trace_id"],
                "session_id": "mx-2048-review-2026-12-02",
                "user_id": "meridian-ops-07",
                "tags": ["course-06", "fixed", "mx-2048"],
            },
        ]
        filters = {
            "session_match_count": len(records),
            "user_match_count": len(records),
            "stable_session_not_trace_id": records[0]["session_id"] != records[0]["trace_id"],
            "records": records,
        }
        return (
            {"filters.json": filters},
            {
                key: filters[key]
                for key in (
                    "session_match_count",
                    "user_match_count",
                    "stable_session_not_trace_id",
                )
            },
            [f"session matches={len(records)}", "session ID is application-owned"],
        )

    if lesson_id == "obs-3-4":
        prompts = []
        for version in VERSIONS:
            rendered = render_billing_prompt(version)
            prompts.append(
                {
                    "name": PROMPT_NAME,
                    "version": version,
                    "source_sha256": sha256_file(prompt_path(version)),
                    "rendered_characters": len(rendered),
                    "linked_generation": version,
                }
            )
        vendor = _vendor("langfuse", "prompts.json")
        linked_trace = _vendor("langfuse", "trace-v2.json")
        return (
            {
                "prompts.json": {"local": prompts, "vendor": vendor},
                "linked-trace-v2.json": linked_trace,
            },
            {
                "prompt_versions": len(prompts),
                "all_linked": all(item["linked_generation"] for item in prompts),
                "vendor_status": vendor["status"],
            },
            [
                *[
                    f"{item['name']} {item['version']} chars={item['rendered_characters']}"
                    for item in prompts
                ],
                f"vendor={vendor['status']}",
            ],
        )

    if lesson_id == "obs-3-5":
        score = {
            "trace_id": incident["trace_id"],
            "name": "operator_helpful",
            "data_type": "BOOLEAN",
            "value": 0,
            "comment": "Correct outcome, but duplicated context requires review.",
            "source": "course_fixture_until_vendor_export",
        }
        vendor = _vendor("langfuse", "score-v2.json")
        return (
            {"score.json": score, "langfuse-score-export.json": vendor},
            {
                "score_value": 0,
                "linked_trace_id": score["trace_id"],
                "vendor_status": vendor["status"],
            },
            [f"score={score['value']} trace_id={score['trace_id']}", f"vendor={vendor['status']}"],
        )

    if lesson_id == "obs-4-1":
        vendor = _vendor("langsmith", "trace-v1.json")
        routing = {
            "agent_id": "meridian-exceptions",
            "environment": "local",
            "project_variable_present": False,
        }
        return (
            {"langsmith-export.json": vendor, "routing.json": routing, "replay.json": baseline},
            {"langsmith_status": vendor["status"], **routing},
            ["agent=meridian-exceptions environment=local", f"LangSmith={vendor['status']}"],
        )

    if lesson_id == "obs-4-2":
        matrix = [
            {
                "criterion": "neutral OTLP/HTTP",
                "langfuse": "yes, traces v4",
                "langsmith": "yes, OTLP endpoint",
            },
            {
                "criterion": "LangGraph integration",
                "langfuse": "CallbackHandler",
                "langsmith": "native tracing",
            },
            {
                "criterion": "routing shown",
                "langfuse": "project keys",
                "langsmith": "agent ID + environment",
            },
            {
                "criterion": "prompt workflow in course",
                "langfuse": "version link + compile",
                "langsmith": "not evaluated here",
            },
            {
                "criterion": "free-plan retention verified",
                "langfuse": "30 days access",
                "langsmith": "14 days base traces",
            },
            {"criterion": "winner", "langfuse": "none", "langsmith": "none"},
        ]
        return (
            {"backend-matrix.json": matrix},
            {"criteria_count": len(matrix), "winner_declared": False},
            [*[f"{row['criterion']}: {row['langfuse']} | {row['langsmith']}" for row in matrix]],
        )

    if lesson_id == "obs-5-1":
        manifest = json.loads((INCIDENT_ROOT / "manifest.json").read_text(encoding="utf-8"))
        return (
            {"incident-manifest.json": manifest},
            {
                "incident_id": manifest["incident_id"],
                "designed_before_run": manifest["designed_before_run"],
                "manifest_sha256": manifest["manifest_sha256"],
            },
            [
                f"incident={manifest['incident_id']}",
                f"manifest_sha256={manifest['manifest_sha256']}",
            ],
        )

    if lesson_id == "obs-5-2":
        diagnosis = diagnose_incident(baseline, incident, fixed)
        return (
            {"diagnosis.json": diagnosis, "comparison.json": diff},
            {
                key: diagnosis[key]
                for key in (
                    "first_divergence_agent",
                    "first_divergence_prompt_version",
                    "verification_status",
                    "narratable_metrics",
                )
            },
            [
                f"first divergence={diagnosis['first_divergence_agent']} "
                f"prompt={diagnosis['first_divergence_prompt_version']}",
                f"verification={diagnosis['verification_status']} source={diagnosis['source']}",
            ],
        )

    if lesson_id == "obs-5-3":
        raw = {
            "contact": "case.owner@example.org",
            "phone": "+1 512-555-0182",
            "authorization": "Bearer sk-example-do-not-export-123456789",
            "path": r"C:\Users\operator\capture.json",
        }
        redacted = scrub(raw)
        sample_trace_ids = [f"trace-{index:02d}" for index in range(10)]
        kept = [trace_id for trace_id in sample_trace_ids if int(trace_id[-2:]) % 4 == 0]
        token_rows = [418, 1036, 441, 455, 460]
        threshold = 800
        value = {
            "raw_present_in_export": False,
            "redacted": redacted,
            "sampling": {
                "kind": "head",
                "configured_rate": 0.25,
                "kept_trace_ids": kept,
                "cannot_retain_future_errors_selectively": True,
            },
            "alert_demo": {
                "metric": "billing_input_tokens",
                "threshold": threshold,
                "observations": token_rows,
                "breaches": sum(value > threshold for value in token_rows),
                "is_slo": False,
            },
        }
        keys = {
            "redacted_fields": sum("[REDACTED" in text for text in redacted.values()),
            "sampled_traces": len(kept),
            "alert_breaches": value["alert_demo"]["breaches"],
        }
        return (
            {"privacy-sampling-alert.json": value},
            keys,
            [
                f"redacted fields={keys['redacted_fields']}",
                f"head-sampled traces={len(kept)}/10",
                f"demo breaches={keys['alert_breaches']}",
            ],
        )

    if lesson_id == "obs-6-1":
        diagram = (PROJECT_ROOT / "docs" / "aws-architecture.mmd").read_text(encoding="utf-8")
        sources = [
            "https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/GenAI-observability.html",
            "https://docs.aws.amazon.com/bedrock/latest/userguide/model-invocation-logging.html",
            "https://docs.aws.amazon.com/bedrock/latest/userguide/monitoring-runtime-metrics.html",
        ]
        value = {
            "executed": False,
            "account_used": False,
            "diagram_label": "NO EJECUTADO",
            "sources": sources,
        }
        return (
            {"aws-diagram.mmd": diagram, "aws-evidence.json": value},
            {"executed": False, "source_count": len(sources)},
            ["AWS: diagram only — NO EJECUTADO", f"official sources={len(sources)}"],
        )

    if lesson_id == "obs-6-2":
        candidate = build_dataset_candidate(incident, score_value=0)
        jsonl = json.dumps(candidate, ensure_ascii=False, sort_keys=True) + "\n"
        return (
            {"dataset-candidate.jsonl": jsonl, "candidate.json": candidate},
            {
                "candidate_count": 1,
                "review_status": candidate["review_status"],
                "gold": candidate["gold"],
            },
            [
                f"candidate trace={candidate['provenance']['trace_id']}",
                f"status={candidate['review_status']} gold={candidate['gold']}",
            ],
        )

    raise ValueError(f"Lección no soportada: {lesson_id}")
