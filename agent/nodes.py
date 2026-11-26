from __future__ import annotations

import time

from langchain_core.messages import AIMessage

from .config import get_settings
from .intent import classify
from .responses import render
from .schemas import AgentState, ToolResult
from .tools import run_tool
from .validation import validate_result as _validate

INTENT_TO_TOOL = {
    "get_product_details": "get_product_details",
    "check_inventory": "check_inventory",
    "calculate_price": "calculate_price",
    "update_quantity": "calculate_price",
}
REQUIRED = {
    "get_product_details": ["product_id"],
    "check_inventory": ["product_id"],
    "calculate_price": ["product_id", "quantity"],
}
ASK = {
    "product_id": "Which product do you mean? Please give a product ID (e.g. P101).",
    "quantity": "How many units would you like?",
}
HELP = (
    "I can show product details, check availability, and calculate prices. "
    "Try: 'Show product P101'."
)


def _last_user_text(state: AgentState) -> str:
    for m in reversed(state["messages"]):
        if m.type == "human":
            return m.content
    return ""


#nodes
def classify_intent(state: AgentState) -> dict:
    ctx = {
        "product_id": state.get("product_id"),
        "quantity": state.get("quantity"),
        "pending_intent": state.get("pending_intent"),
    }
    r = classify(_last_user_text(state), ctx)

    intent = r.intent
    pending = state.get("pending_intent")
    # A bare answer ("5", "P101") completes the question we asked earlier.
    if intent == "unknown" and pending and (r.product_id or r.quantity is not None):
        intent = pending
    # A bare product ID with nothing pending is a request to see that product.
    elif intent == "unknown" and r.product_id and not pending:
        intent = "get_product_details"

    updates: dict = {
        # reset per-turn fields
        "intent": intent, "tool_name": None, "tool_args": {}, "result": None,
        "attempts": 0, "response": "", "missing": [],
    }
    # merge new info over remembered context
    if r.product_id:
        updates["product_id"] = r.product_id.upper()
    if r.quantity is not None:
        updates["quantity"] = r.quantity
    return updates


def resolve_slots(state: AgentState) -> dict:
    intent = state["intent"]
    if intent == "unknown":
        return {"response": HELP, "pending_intent": None}

    tool = INTENT_TO_TOOL[intent]
    effective = "calculate_price" if intent == "update_quantity" else intent
    values = {"product_id": state.get("product_id"), "quantity": state.get("quantity")}

    missing = [s for s in REQUIRED[tool] if values[s] is None]
    if missing:
        return {
            "missing": missing,
            "pending_intent": effective,
            "response": ASK[missing[0]],
        }
    return {
        "tool_name": tool,
        "tool_args": {s: values[s] for s in REQUIRED[tool]},
        "pending_intent": None,
        "missing": [],
    }


def execute_tool(state: AgentState) -> dict:
    attempt = state.get("attempts", 0) + 1
    if attempt > 1:  # exponential backoff: base, 2*base, 4*base ...
        time.sleep(get_settings().backoff_base * 2 ** (attempt - 2))
    result = run_tool(state["tool_name"], state["tool_args"])
    return {"attempts": attempt, "result": result.model_dump()}


def validate_result(state: AgentState) -> dict:
    checked = _validate(
        state["tool_name"], state["tool_args"], ToolResult(**state["result"])
    )
    return {"result": checked.model_dump()}


def respond(state: AgentState) -> dict:
    # Either a clarification/help message was already prepared, or render the tool result.
    if state.get("result") is None:
        text, updates = state["response"], {}
    else:
        text, updates = render(state), {}
        res = state["result"]
        if res["ok"] and state["tool_name"] == "get_product_details":
            updates["product_name"] = res["data"]["name"]
        elif res["error_code"] == "PRODUCT_NOT_FOUND":
            updates.update(product_id=None, product_name=None)  # drop bad context
        elif res["error_code"] == "INVALID_QUANTITY":
            updates.update(quantity=None, pending_intent="calculate_price")
    return {"response": text, "messages": [AIMessage(content=text)], **updates}


#routers
def route_after_resolve(state: AgentState) -> str:
    return "execute_tool" if state.get("tool_name") else "respond"


def route_after_validate(state: AgentState) -> str:
    res = state["result"]
    if res["ok"]:
        return "respond"
    retryable = res["error_type"] == "temporary"
    # attempts == executions so far; allow max_retries retries after the first try
    if retryable and state["attempts"] <= get_settings().max_retries:
        return "execute_tool"
    return "respond"