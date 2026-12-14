"""Unit tests for Phase 2 Pydantic validation schemas."""

from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.schemas.inventory import InventoryAdjustRequest
from app.schemas.order import OrderCreate, OrderItemCreate
from app.schemas.product import ProductCreate
from app.schemas.user import UserCreate


def test_user_create_normalizes_email() -> None:
    user = UserCreate(email="  Alice@Example.COM ", full_name="  Alice Smith ")
    assert user.email == "alice@example.com"
    assert user.full_name == "Alice Smith"


def test_user_create_rejects_invalid_email() -> None:
    with pytest.raises(ValidationError):
        UserCreate(email="not-an-email", full_name="Alice")


def test_product_create_normalizes_sku_and_validates_price() -> None:
    product = ProductCreate(sku=" sku-100 ", name="Keyboard", price=Decimal("49.99"))
    assert product.sku == "SKU-100"
    assert product.initial_stock == 0
    assert product.reorder_level == 10

    with pytest.raises(ValidationError):
        ProductCreate(sku="SKU-1", name="Bad", price=Decimal("-1.00"))


def test_inventory_adjust_rejects_zero_delta() -> None:
    with pytest.raises(ValidationError):
        InventoryAdjustRequest(delta=0)


def test_order_create_requires_items_and_positive_quantity() -> None:
    with pytest.raises(ValidationError):
        OrderCreate(user_id=1, items=[])

    with pytest.raises(ValidationError):
        OrderItemCreate(product_id=1, quantity=0)
