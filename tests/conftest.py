import os

os.environ["USE_LLM"] = "false"      # deterministic, offline
os.environ["BACKOFF_BASE"] = "0"     # no sleeping in tests
os.environ["MAX_RETRIES"] = "3"

import pytest

from agent.cli import ask
from agent.graph import build_graph
from agent.tools import reset_failure_simulation


@pytest.fixture(autouse=True)
def _reset():
    reset_failure_simulation()


@pytest.fixture
def chat():
    app = build_graph()
    return lambda thread, text: ask(app, thread, text)