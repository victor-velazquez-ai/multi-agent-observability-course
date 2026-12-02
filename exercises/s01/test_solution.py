from obs_course.telemetry.fixtures import fixture_trace

from .solution import first_divergence, reconstruct_tree


def test_solution() -> None:
    baseline = fixture_trace("v1")["spans"]
    incident = fixture_trace("v2")["spans"]
    assert reconstruct_tree(baseline)[0] == "meridian.exception.resolve"
    assert first_divergence(baseline, incident) == "0000000000000022"
