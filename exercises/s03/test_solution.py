from obs_course.telemetry.fixtures import fixture_trace

from .solution import unique_generation_cost


def test_solution() -> None:
    spans = fixture_trace("v1")["spans"]
    expected = sum(span.get("cost_usd", 0) for span in spans if span["kind"] == "generation")
    assert unique_generation_cost(spans) == round(expected, 10)
