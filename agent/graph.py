from __future__ import annotations

import sqlite3

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from .config import get_settings
from .nodes import (
    classify_intent,
    execute_tool,
    resolve_slots,
    respond,
    route_after_resolve,
    route_after_validate,
    validate_result,
)
from .schemas import AgentState


def build_checkpointer():
    db = get_settings().checkpoint_db
    if not db:
        return MemorySaver()
    from langgraph.checkpoint.sqlite import SqliteSaver

    return SqliteSaver(sqlite3.connect(db, check_same_thread=False))


def build_graph(checkpointer=None):
    g = StateGraph(AgentState)
    g.add_node("classify_intent", classify_intent)
    g.add_node("resolve_slots", resolve_slots)
    g.add_node("execute_tool", execute_tool)
    g.add_node("validate_result", validate_result)
    g.add_node("respond", respond)

    g.add_edge(START, "classify_intent")
    g.add_edge("classify_intent", "resolve_slots")
    g.add_conditional_edges(
        "resolve_slots", route_after_resolve,
        {"execute_tool": "execute_tool", "respond": "respond"},
    )
    g.add_edge("execute_tool", "validate_result")
    g.add_conditional_edges(
        "validate_result", route_after_validate,
        {"execute_tool": "execute_tool", "respond": "respond"},
    )
    g.add_edge("respond", END)
    return g.compile(checkpointer=checkpointer or build_checkpointer())