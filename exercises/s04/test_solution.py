from .solution import select_environment


def test_solution() -> None:
    rows = [
        {"agent_id": "meridian-exceptions", "environment": "local"},
        {"agent_id": "other", "environment": "local"},
    ]
    assert len(select_environment(rows, "meridian-exceptions", "local")) == 1
