from obs_course.feedback.dataset_candidates import build_dataset_candidate
from obs_course.telemetry.fixtures import fixture_trace

from .solution import validate_candidate


def test_solution() -> None:
    assert validate_candidate(build_dataset_candidate(fixture_trace("v2"), score_value=0))


# Las líneas 1-8 aparecen en video y no se mueven. Aquí se elige qué se prueba:
# exercise.py por defecto; EXERCISE_IMPL=solution prueba la referencia.
from exercises.impl import load  # noqa: E402

validate_candidate = load(__package__).validate_candidate  # noqa: F811
