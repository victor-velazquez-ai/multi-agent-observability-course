from obs_course.feedback.dataset_candidates import build_dataset_candidate
from obs_course.telemetry.fixtures import fixture_trace

from .solution import validate_candidate


def test_solution() -> None:
    assert validate_candidate(build_dataset_candidate(fixture_trace("v2"), score_value=0))
