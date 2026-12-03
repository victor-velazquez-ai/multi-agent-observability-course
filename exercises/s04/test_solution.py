from exercises.impl import load

# exercise.py por defecto; EXERCISE_IMPL=solution prueba la referencia.
impl = load(__package__)


def test_solution() -> None:
    rows = [
        {"agent_id": "meridian-exceptions", "environment": "local"},
        {"agent_id": "other", "environment": "local"},
    ]
    assert len(impl.select_environment(rows, "meridian-exceptions", "local")) == 1
