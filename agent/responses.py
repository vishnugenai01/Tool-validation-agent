from __future__ import annotations


def _money(cur: str, value: float) -> str:
    return f"{cur} {value:,.2f}"


def render(state: dict) -> str:
    res = state["result"]
    tool = state["tool_name"]

    if res["ok"]:
        d = res["data"]
        if tool == "get_product_details":
            return (
                f"{d['product_id']} — {d['name']}: "
                f"{_money(d['currency'], d['price'])} ({d['category']})."
            )
        if tool == "check_inventory":
            if d["in_stock"]:
                return f"{d['product_id']} is in stock: {d['available_qty']} units available."
            return f"{d['product_id']} is currently out of stock."
        if tool == "calculate_price":
            prefix = "Updated quantity to {q}: ".format(q=d["quantity"]) if state.get(
                "intent"
            ) == "update_quantity" else ""
            return (
                f"{prefix}{d['quantity']} × {_money(d['currency'], d['unit_price'])} = "
                f"{_money(d['currency'], d['total'])} for {d['product_id']}."
            )

    code = res.get("error_code")
    if res["error_type"] == "permanent":
        pid = state.get("tool_args", {}).get("product_id", "that product")
        if code == "PRODUCT_NOT_FOUND":
            return f"I couldn't find product {pid}. Please check the ID and try again."
        if code == "INVALID_QUANTITY":
            return "The quantity must be a positive whole number. How many units do you want?"
        return "Sorry, I can't complete that request."

    # temporary failure and retries exhausted
    return (
        "The service is temporarily unavailable. I tried "
        f"{state.get('attempts', 1)} times without success. Please try again in a few minutes."
    )