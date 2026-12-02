from __future__ import annotations

import json

from obs_course import live
from obs_course.budget import CachedChatResult
from obs_course.telemetry.exporters import create_export_bundle

ANSWERS = {
    "tracking": '{"status": "delayed at transfer hub"}',
    "billing": '{"requires_human_review": true}',
    "communication": "Hello Atlas Outdoor Supply, the revised ETA is Friday.",
}


def _fake_chat(messages, **_):
    name = next(key for key in ANSWERS if f"{key} specialist" in messages[0].content)
    return CachedChatResult(
        content=ANSWERS[name],
        model_id="gpt-6-luna",
        request_hash=f"hash-{name}",
        cache_hit=True,
        input_tokens=10,
        cached_read_tokens=0,
        cache_write_tokens=0,
        output_tokens=5,
        cost_usd=0.0,
        response_metadata={},
    )


def test_root_span_carries_request_and_resolution_for_both_backends(monkeypatch) -> None:
    monkeypatch.setattr(live, "budgeted_openai_chat", _fake_chat)
    bundle = create_export_bundle(enable_vendors=False)
    live.run_version(bundle, "v1")
    spans = bundle.local.get_finished_spans()
    root = next(span for span in spans if span.parent is None).attributes

    for direction in ("input", "output"):
        assert root[f"{direction}.value"] == root[f"langfuse.observation.{direction}"]
    request = json.loads(root["input.value"])
    assert request["case_id"] == "MX-2048"
    assert "Dallas transfer hub" in request["summary"]
    resolution = json.loads(root["output.value"])
    assert resolution["tracking"] == {"status": "delayed at transfer hub"}
    assert resolution["billing"] == {"requires_human_review": True}
    assert resolution["customer_update"] == ANSWERS["communication"]

    generations = [span.attributes for span in spans if span.name == "chat gpt-6-luna"]
    assert len(generations) == 3
    for attributes in generations:
        assert attributes["input.value"] == attributes["langfuse.observation.input"]
        assert attributes["output.value"] == attributes["course.output"]
