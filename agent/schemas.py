from __future__ import annotations

from typing import Annotated, Any, Literal, Optional, TypedDict

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages
from pydantic import BaseModel, Field

IntentName = Literal[
    "get_product_details",
    "check_inventory",
    "calculate_price",
    "update_quantity",
    "unknown",
]


class IntentResult(BaseModel):
    """Structured output the LLM must return."""

    intent: IntentName = Field(description="What the user wants to do")
    product_id: Optional[str] = Field(
        default=None, description="Product ID such as P101, uppercase, if mentioned"
    )
    quantity: Optional[int] = Field(
        default=None, description="Quantity as an integer if mentioned (convert 'five' -> 5)"
    )


class ToolResult(BaseModel):
    """Uniform envelope returned by every tool."""

    ok: bool
    data: Optional[dict[str, Any]] = None
    error_type: Optional[Literal["temporary", "permanent"]] = None
    error_code: Optional[str] = None
    message: Optional[str] = None


class AgentState(TypedDict, total=False):
    # ---- persists across turns (checkpointed) ----
    messages: Annotated[list[AnyMessage], add_messages]
    product_id: Optional[str]
    product_name: Optional[str]
    quantity: Optional[int]
    pending_intent: Optional[str]
    # ---- per-turn (reset in classify_intent) ----
    intent: str
    missing: list[str]
    tool_name: Optional[str]
    tool_args: dict[str, Any]
    result: Optional[dict[str, Any]]
    attempts: int
    response: str