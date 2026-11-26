"""Data-driven tests: every scenario in data/scenarios.json is replayed turn by turn."""
import json
from pathlib import Path

import pytest

from agent.tools import call_count

SCENARIOS = json.loads(
    (Path(__file__).resolve().parent.parent / "data" / "scenarios.json").read_text(encoding="utf-8")
)["scenarios"]


@pytest.mark.parametrize("sc", SCENARIOS, ids=[s["id"] for s in SCENARIOS])
def test_scenario(sc, chat):
    for turn in sc["turns"]:
        reply = chat(sc["id"], turn["user"])
        for expected in turn["expect_contains"]:
            assert expected in reply, f"{sc['id']} | {turn['user']!r} -> {reply!r}"
    for key, n in sc.get("expect_tool_calls", {}).items():
        tool, pid = key.split("|")
        assert call_count(tool, pid) == n