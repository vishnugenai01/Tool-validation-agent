from __future__ import annotations

from collections import defaultdict
from typing import Any, Callable

from .data import CATALOG, CURRENCY, FAILURE_PLAN
from .errors import (
    InvalidQuantityError,
    ProductNotFoundError,
    TemporaryToolError,
    ToolError,
)
from .schemas import ToolResult

_calls: dict[tuple[str, str], int] = defaultdict(int)  # (tool, product_id) -> call count


def reset_failure_simulation() -> None:
    _calls.clear()


def call_count(tool: str, product_id: str) -> int:
    return _calls[(tool, product_id)]


def _maybe_fail(tool: str, product_id: str) -> None:
    key = (tool, product_id)
    _calls[key] += 1
    plan = FAILURE_PLAN.get(product_id)
    if plan is None:
        return
    if plan == "always" or _calls[key] <= plan:
        raise TemporaryToolError(f"{tool} backend timed out for {product_id}")


def _lookup(product_id: str) -> dict:
    product = CATALOG.get(product_id.upper())
    if product is None:
        raise ProductNotFoundError(f"Product {product_id} does not exist")
    return product


#tools
def get_product_details(product_id: str) -> dict:
    product_id = product_id.upper()
    _maybe_fail("get_product_details", product_id)
    p = _lookup(product_id)
    return {
        "product_id": product_id,
        "name": p["name"],
        "category": p["category"],
        "price": p["price"],
        "currency": CURRENCY,
    }


def check_inventory(product_id: str) -> dict:
    product_id = product_id.upper()
    _maybe_fail("check_inventory", product_id)
    p = _lookup(product_id)
    return {
        "product_id": product_id,
        "available_qty": p["stock"],
        "in_stock": p["stock"] > 0,
    }


def calculate_price(product_id: str, quantity: int) -> dict:
    product_id = product_id.upper()
    _maybe_fail("calculate_price", product_id)
    p = _lookup(product_id)
    if not isinstance(quantity, int) or quantity <= 0:
        raise InvalidQuantityError("Quantity must be a positive whole number")
    return {
        "product_id": product_id,
        "quantity": quantity,
        "unit_price": p["price"],
        "total": round(p["price"] * quantity, 2),
        "currency": CURRENCY,
    }


TOOLS: dict[str, Callable[..., dict]] = {
    "get_product_details": get_product_details,
    "check_inventory": check_inventory,
    "calculate_price": calculate_price,
}


def run_tool(name: str, args: dict[str, Any]) -> ToolResult:
    """Run a tool and convert every outcome into a ToolResult (never raises)."""
    try:
        return ToolResult(ok=True, data=TOOLS[name](**args))
    except ToolError as exc:
        return ToolResult(
            ok=False,
            error_type="temporary" if exc.retryable else "permanent",
            error_code=exc.code,
            message=str(exc),
        )
    except Exception as exc:  # unknown bug -> do not retry blindly
        return ToolResult(
            ok=False, error_type="permanent", error_code="UNEXPECTED", message=str(exc)
        )