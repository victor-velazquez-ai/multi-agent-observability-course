from obs_course.telemetry.fixtures import fixture_trace

from .solution import evidence


def test_solution() -> None:
    assert evidence(fixture_trace("v2")) == ("meridian-billing", "v2")
