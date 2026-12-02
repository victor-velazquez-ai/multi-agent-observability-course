def validate_candidate(candidate: dict) -> bool:
    provenance = candidate.get("provenance", {})
    return (
        candidate.get("review_status") == "needs_review"
        and candidate.get("gold") is False
        and bool(provenance.get("trace_id"))
        and bool(provenance.get("prompt_version"))
    )
