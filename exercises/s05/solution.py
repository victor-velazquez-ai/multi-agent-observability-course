def evidence(trace: dict) -> tuple[str, str]:
    row = next(
        span for span in trace["spans"] if span.get("prompt_name") == "meridian-billing-specialist"
    )
    return row["agent_name"], row["prompt_version"]
