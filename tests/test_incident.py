from __future__ import annotations

import hashlib
import json

from obs_course.config import INCIDENT_ROOT
from obs_course.manifests import canonical_json_bytes, sha256_file
from obs_course.prompts.registry import billing_messages, render_billing_prompt


def test_incident_manifest_and_prompt_hashes_are_frozen() -> None:
    manifest = json.loads((INCIDENT_ROOT / "manifest.json").read_text(encoding="utf-8"))
    for version, expected in manifest["prompt_sha256"].items():
        assert sha256_file(INCIDENT_ROOT / "prompts" / f"{version}.txt") == expected
    expected_self = manifest.pop("manifest_sha256")
    assert hashlib.sha256(canonical_json_bytes(manifest)).hexdigest() == expected_self


def test_v2_duplicates_timeline_and_v3_does_not() -> None:
    marker = "2026-11-19 21:47 UTC"
    assert render_billing_prompt("v1").count(marker) == 0
    assert render_billing_prompt("v2").count(marker) == 2
    assert render_billing_prompt("v3").count(marker) == 0
    system, user = billing_messages("v2")
    assert system.count(marker) == 1
    assert user.count(marker) == 1
