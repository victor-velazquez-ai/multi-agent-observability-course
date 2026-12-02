def reconstruct_tree(spans: list[dict]) -> list[str]:
    children: dict[str | None, list[dict]] = {}
    for span in spans:
        children.setdefault(span.get("parent_span_id"), []).append(span)
    output: list[str] = []

    def visit(parent: str | None) -> None:
        for span in sorted(children.get(parent, []), key=lambda item: item["start_ms"]):
            output.append(span["name"])
            visit(span["span_id"])

    visit(None)
    return output


def first_divergence(baseline: list[dict], incident: list[dict]) -> str:
    left = sorted(baseline, key=lambda item: item["start_ms"])
    right = sorted(incident, key=lambda item: item["start_ms"])
    for before, after in zip(left, right, strict=True):
        if before.get("prompt_version") != after.get("prompt_version"):
            return after["span_id"]
    raise ValueError("No hay divergencia")
