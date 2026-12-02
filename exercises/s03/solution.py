def unique_generation_cost(spans: list[dict]) -> float:
    leaves = {span["span_id"]: span for span in spans if span["kind"] == "generation"}
    return round(sum(float(span["cost_usd"]) for span in leaves.values()), 10)
