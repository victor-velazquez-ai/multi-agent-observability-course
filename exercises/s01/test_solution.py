from exercises.impl import load
from obs_course.telemetry.fixtures import fixture_trace

# exercise.py por defecto; EXERCISE_IMPL=solution prueba la referencia.
impl = load(__package__)


def test_solution() -> None:
    baseline = fixture_trace("v1")["spans"]
    incident = fixture_trace("v2")["spans"]
    assert impl.reconstruct_tree(baseline)[0] == "meridian.exception.resolve"
    assert impl.first_divergence(baseline, incident) == "0000000000000022"
