from exercises.impl import load
from obs_course.telemetry.fixtures import fixture_trace

# exercise.py por defecto; EXERCISE_IMPL=solution prueba la referencia.
impl = load(__package__)


def test_solution() -> None:
    assert impl.evidence(fixture_trace("v2")) == ("meridian-billing", "v2")
