"""Loads the product catalog and failure-injection plan from data/products.json."""
import json
from pathlib import Path

_DATA = json.loads(
    (Path(__file__).resolve().parent.parent / "data" / "products.json").read_text(encoding="utf-8")
)

CURRENCY: str = _DATA["currency"]
FAILURE_PLAN: dict[str, int | str] = _DATA["failure_simulation"]
CATALOG: dict[str, dict] = {
    p["product_id"]: {k: p[k] for k in ("name", "category", "price", "stock")}
    for p in _DATA["products"]
}