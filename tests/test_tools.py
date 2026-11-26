import pytest

from agent.errors import InvalidQuantityError, ProductNotFoundError
from agent.tools import calculate_price, check_inventory, get_product_details, run_tool


def test_get_product_details():
    assert get_product_details("p101")["name"] == "Wireless Mouse"


def test_check_inventory():
    assert check_inventory("P102")["in_stock"] is False


def test_calculate_price():
    assert calculate_price("P101", 5)["total"] == 6495.0


def test_not_found_is_permanent():
    with pytest.raises(ProductNotFoundError):
        get_product_details("P999")
    r = run_tool("get_product_details", {"product_id": "P999"})
    assert r.error_type == "permanent"


def test_invalid_quantity():
    with pytest.raises(InvalidQuantityError):
        calculate_price("P101", 0)


def test_temporary_failure_is_classified():
    r = run_tool("get_product_details", {"product_id": "P503"})
    assert r.error_type == "temporary"