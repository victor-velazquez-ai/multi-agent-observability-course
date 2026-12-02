def is_linked(parent: dict, child: dict) -> bool:
    return parent["trace_id"] == child["trace_id"] and child["parent_span_id"] == parent["span_id"]
