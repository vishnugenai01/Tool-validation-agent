"""Validate tool output BEFORE it reaches the user."""
from __future__ import annotations

from pydantic import BaseModel, Field, ValidationError

from .schemas import ToolResult


class ProductDetails(BaseModel):
    product_id: str
    name: str = Field(min_length=1)
    category: str
    price: float = Field(gt=0)
    currency: str


class InventoryInfo(BaseModel):
    product_id: str
    available_qty: int = Field(ge=0)
    in_stock: bool


class PriceInfo(BaseModel):
    product_id: str
    quantity: int = Field(gt=0)
    unit_price: float = Field(gt=0)
    total: float = Field(gt=0)
    currency: str


MODELS = {
    "get_product_details": ProductDetails,
    "check_inventory": InventoryInfo,
    "calculate_price": PriceInfo,
}


def _bad(code: str, msg: str) -> ToolResult:
    # A malformed payload is treated as temporary: a retry may return a good one.
    return ToolResult(ok=False, error_type="temporary", error_code=code, message=msg)


def validate_result(tool_name: str, args: dict, result: ToolResult) -> ToolResult:
    if not result.ok:
        return result  # already classified by run_tool

    try:
        model = MODELS[tool_name].model_validate(result.data)
    except ValidationError as exc:
        return _bad("INVALID_PAYLOAD", exc.errors()[0]["msg"])

    if model.product_id != args["product_id"].upper():
        return _bad("PRODUCT_MISMATCH", "Tool returned data for a different product")

    if tool_name == "calculate_price":
        if model.quantity != args["quantity"]:
            return _bad("QUANTITY_MISMATCH", "Tool priced a different quantity")
        if abs(model.total - model.unit_price * model.quantity) > 0.01:
            return _bad("TOTAL_MISMATCH", "Total does not equal unit price × quantity")

    if tool_name == "check_inventory" and model.in_stock != (model.available_qty > 0):
        return _bad("STOCK_INCONSISTENT", "in_stock flag contradicts available quantity")

    return result.model_copy(update={"data": model.model_dump()})