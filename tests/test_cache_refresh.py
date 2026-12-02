from __future__ import annotations

from dataclasses import asdict

import pytest
from langchain_core.messages import AIMessage, HumanMessage

from obs_course import budget


class _FakeLedger:
    calls: list[dict] = []

    def reserve(self, **_) -> str:
        return "reservation"

    def finish(self, reservation_id: str, **observed) -> None:
        self.calls.append(observed)

    def fail(self, reservation_id: str, error: str) -> None:
        raise AssertionError(error)


class _FakeModel:
    invocations = 0

    def __init__(self, **_) -> None:
        pass

    def invoke(self, messages):
        type(self).invocations += 1
        return AIMessage(
            content="fresh",
            usage_metadata={"input_tokens": 12, "output_tokens": 4, "total_tokens": 16},
            response_metadata={"model_name": "gpt-6-luna-test"},
        )


@pytest.fixture
def offline_model(monkeypatch):
    _FakeModel.invocations = 0
    _FakeLedger.calls = []
    monkeypatch.setattr(budget, "ChatOpenAI", _FakeModel)
    monkeypatch.setattr(budget, "OpenAILedger", _FakeLedger)


def _seed_cache(tmp_path, messages) -> None:
    first = budget.budgeted_openai_chat(messages, lesson_id="t", cache_root=tmp_path)
    stale = {**asdict(first), "content": "stale"}
    budget.write_json(tmp_path / f"{first.request_hash}.json", stale)


def test_default_mode_reads_cache(monkeypatch, tmp_path, offline_model) -> None:
    monkeypatch.delenv("OBS_OPENAI_CACHE", raising=False)
    messages = [HumanMessage("hello")]
    _seed_cache(tmp_path, messages)
    result = budget.budgeted_openai_chat(messages, lesson_id="t", cache_root=tmp_path)
    assert result.cache_hit and result.content == "stale"
    assert _FakeModel.invocations == 1


def test_refresh_mode_calls_model_and_rewrites_cache(monkeypatch, tmp_path, offline_model) -> None:
    messages = [HumanMessage("hello")]
    _seed_cache(tmp_path, messages)
    monkeypatch.setenv("OBS_OPENAI_CACHE", "refresh")
    result = budget.budgeted_openai_chat(messages, lesson_id="t", cache_root=tmp_path)
    assert not result.cache_hit and result.content == "fresh"
    assert _FakeModel.invocations == 2
    assert len(_FakeLedger.calls) == 2
    monkeypatch.setenv("OBS_OPENAI_CACHE", "use")
    again = budget.budgeted_openai_chat(messages, lesson_id="t", cache_root=tmp_path)
    assert again.cache_hit and again.content == "fresh"


def test_unknown_cache_mode_fails(monkeypatch) -> None:
    monkeypatch.setenv("OBS_OPENAI_CACHE", "skip")
    with pytest.raises(ValueError):
        budget.cache_refresh_enabled()
