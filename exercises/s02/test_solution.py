from .solution import is_linked


def test_solution() -> None:
    parent = {"trace_id": "a", "span_id": "1"}
    assert is_linked(parent, {"trace_id": "a", "parent_span_id": "1"})
    assert not is_linked(parent, {"trace_id": "b", "parent_span_id": "1"})
