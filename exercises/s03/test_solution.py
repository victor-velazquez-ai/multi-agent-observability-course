from exercises.impl import load
from obs_course.telemetry.fixtures import fixture_trace

# exercise.py por defecto; EXERCISE_IMPL=solution prueba la referencia.
impl = load(__package__)


def test_solution() -> None:
    spans = fixture_trace("v1")["spans"]
    expected = sum(span.get("cost_usd", 0) for span in spans if span["kind"] == "generation")
    assert impl.unique_generation_cost(spans) == round(expected, 10)
