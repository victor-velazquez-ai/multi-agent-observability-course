from exercises.impl import load

# exercise.py por defecto; EXERCISE_IMPL=solution prueba la referencia.
impl = load(__package__)


def test_solution() -> None:
    parent = {"trace_id": "a", "span_id": "1"}
    assert impl.is_linked(parent, {"trace_id": "a", "parent_span_id": "1"})
    assert not impl.is_linked(parent, {"trace_id": "b", "parent_span_id": "1"})
