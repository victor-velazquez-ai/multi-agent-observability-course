"""Un ejercicio sin implementar se reporta como SKIPPED, no como error."""

from __future__ import annotations

import pytest

from exercises.impl import selected


@pytest.hookimpl(wrapper=True)
def pytest_pyfunc_call(pyfuncitem: pytest.Function):
    try:
        return (yield)
    except NotImplementedError:
        if selected() != "exercise":
            raise
        section = pyfuncitem.path.parent.name
        pytest.skip(
            f"exercises/{section}/exercise.py aún lanza NotImplementedError. "
            "Impleméntalo y vuelve a correr el test; EXERCISE_IMPL=solution prueba la referencia."
        )
