from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi import HTTPException

from services.order_service import _normalize_customizations


def _catalog():
    product_id = str(uuid4())
    group_id = str(uuid4())
    opt_a = str(uuid4())
    opt_b = str(uuid4())
    opt_c = str(uuid4())
    product = {"id": product_id, "name": "Build Your Bowl"}
    catalog = {
        product_id: {
            "groups": {
                group_id: {
                    "group_id": group_id,
                    "group_name": "Toppings",
                    "min_select": 2,
                    "max_select": 2,
                    "is_required": True,
                }
            },
            "options": {
                opt_a: {
                    "group_id": group_id,
                    "group_name": "Toppings",
                    "option_id": opt_a,
                    "name": "Avocado",
                    "price_delta": 1.5,
                    "is_available": True,
                },
                opt_b: {
                    "group_id": group_id,
                    "group_name": "Toppings",
                    "option_id": opt_b,
                    "name": "Roasted Corn",
                    "price_delta": 0.75,
                    "is_available": True,
                },
                opt_c: {
                    "group_id": group_id,
                    "group_name": "Toppings",
                    "option_id": opt_c,
                    "name": "Truffle Oil",
                    "price_delta": 2.0,
                    "is_available": False,
                },
            },
        }
    }
    return product, catalog, opt_a, opt_b, opt_c


def test_normalize_customizations_accepts_distinct_options_and_sums_delta():
    product, catalog, opt_a, opt_b, _opt_c = _catalog()
    normalized, total_delta = _normalize_customizations(
        product,
        [{"option_id": opt_a}, {"option_id": opt_b}],
        catalog,
    )
    assert [entry["option_id"] for entry in normalized] == [opt_a, opt_b]
    assert total_delta == Decimal("2.25")


def test_normalize_customizations_rejects_duplicate_option_id():
    product, catalog, opt_a, _opt_b, _opt_c = _catalog()
    with pytest.raises(HTTPException) as exc:
        _normalize_customizations(
            product,
            [{"option_id": opt_a}, {"option_id": opt_a}],
            catalog,
        )
    assert exc.value.status_code == 409
    assert "cannot be selected more than once" in exc.value.detail


def test_normalize_customizations_enforces_availability_and_required_count():
    product, catalog, opt_a, _opt_b, opt_c = _catalog()
    with pytest.raises(HTTPException) as unavail:
        _normalize_customizations(product, [{"option_id": opt_c}], catalog)
    assert unavail.value.status_code == 409

    with pytest.raises(HTTPException) as missing:
        _normalize_customizations(product, [{"option_id": opt_a}], catalog)
    assert missing.value.status_code == 409
