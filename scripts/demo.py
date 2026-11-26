"""Runs every acceptance scenario and prints the replies."""
import os

os.environ.setdefault("BACKOFF_BASE", "0")

from agent.cli import ask
from agent.graph import build_graph
from agent.tools import reset_failure_simulation

SCENARIOS = [
    ("main-flow", [
        "Show product P101",
        "Is it available?",
        "How much for five units?",
        "Change quantity to three",
        "Check product P999",
    ]),
    ("missing-info", ["Show product P101", "How much would it cost?", "5"]),
    ("temporary-recovers", ["Check product P502"]),       # fails 2x then succeeds
    ("temporary-exhausted", ["Check product P503"]),      # always fails -> graceful stop
]

if __name__ == "__main__":
    reset_failure_simulation()
    app = build_graph()
    for thread, turns in SCENARIOS:
        print(f"\n=== {thread} ===")
        for t in turns:
            print("you>", t)
            print("bot>", ask(app, thread, t))