"""Unit tests for Phase 2 business logic services."""

from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from app.core.exceptions import (
    BadRequestError,
    ConflictError,
    InsufficientStockError,
    InvalidStateTransitionError,
    NotFoundError,
)
from app.models.inventory import Inventory
from app.models.order import Order, OrderItem, OrderStatus
from app.models.product import Product
from app.schemas.inventory import InventoryAdjustRequest
from app.schemas.order import OrderCreate, OrderItemCreate
from app.schemas.product import ProductCreate
from app.services.inventory import InventoryService
from app.services.order import OrderService
from app.services.product import ProductService


def test_create_product_rejects_duplicate_sku() -> None:
    db = MagicMock()
    service = ProductService(db)
    service.product_repo = MagicMock()
    service.product_repo.get_by_sku.return_value = Product(
        id=1, sku="SKU-1", name="Existing", price=Decimal("10.00")
    )

    with pytest.raises(ConflictError):
        service.create_product(
            ProductCreate(sku="SKU-1", name="New", price=Decimal("10.00"))
        )


def test_inventory_adjust_blocks_reducing_below_reserved() -> None:
    db = MagicMock()
    service = InventoryService(db)
    inventory = Inventory(
        id=1, product_id=10, quantity_on_hand=10, quantity_reserved=6, reorder_level=5
    )
    service.repo = MagicMock()
    service.repo.get_by_product_id_for_update.return_value = inventory

    with pytest.raises(InsufficientStockError):
        service.adjust_stock(10, InventoryAdjustRequest(delta=-5))

    updated = service.adjust_stock(10, InventoryAdjustRequest(delta=-4))
    assert updated.quantity_on_hand == 6
    assert updated.available_quantity == 0


def test_create_order_reserves_stock_and_calculates_totals() -> None:
    db = MagicMock()
    service = OrderService(db)

    service.user_repo = MagicMock()
    service.user_repo.get_by_id.return_value = SimpleNamespace(id=1, is_active=True)

    product = Product(
        id=5, sku="WIDGET-5", name="Widget", price=Decimal("25.50"), is_active=True
    )
    inventory = Inventory(
        id=1, product_id=5, quantity_on_hand=10, quantity_reserved=2, reorder_level=3
    )
    inventory.product = product

    service.inventory_repo = MagicMock()
    service.inventory_repo.get_by_product_ids_for_update.return_value = {5: inventory}
    service.order_repo = MagicMock()

    # Duplicate product lines should be aggregated (2 + 3 = 5)
    order = service.create_order(
        OrderCreate(
            user_id=1,
            items=[
                OrderItemCreate(product_id=5, quantity=2),
                OrderItemCreate(product_id=5, quantity=3),
            ],
        )
    )

    assert order.status == OrderStatus.PENDING
    assert order.total_amount == Decimal("127.50")
    assert len(order.items) == 1
    assert order.items[0].quantity == 5
    assert inventory.quantity_reserved == 7
    assert inventory.available_quantity == 3
    db.commit.assert_called_once()


def test_create_order_rejects_inactive_user_and_insufficient_stock() -> None:
    db = MagicMock()
    service = OrderService(db)
    service.user_repo = MagicMock()
    service.user_repo.get_by_id.return_value = SimpleNamespace(id=1, is_active=False)

    with pytest.raises(BadRequestError):
        service.create_order(
            OrderCreate(user_id=1, items=[OrderItemCreate(product_id=1, quantity=1)])
        )

    service.user_repo.get_by_id.return_value = SimpleNamespace(id=1, is_active=True)
    product = Product(
        id=1, sku="SKU-1", name="Item", price=Decimal("10.00"), is_active=True
    )
    inventory = Inventory(
        id=1, product_id=1, quantity_on_hand=5, quantity_reserved=4, reorder_level=2
    )
    inventory.product = product
    service.inventory_repo = MagicMock()
    service.inventory_repo.get_by_product_ids_for_update.return_value = {1: inventory}

    with pytest.raises(InsufficientStockError):
        service.create_order(
            OrderCreate(user_id=1, items=[OrderItemCreate(product_id=1, quantity=2)])
        )


def test_create_order_rejects_missing_product() -> None:
    db = MagicMock()
    service = OrderService(db)
    service.user_repo = MagicMock()
    service.user_repo.get_by_id.return_value = SimpleNamespace(id=1, is_active=True)
    service.inventory_repo = MagicMock()
    service.inventory_repo.get_by_product_ids_for_update.return_value = {}

    with pytest.raises(NotFoundError):
        service.create_order(
            OrderCreate(user_id=1, items=[OrderItemCreate(product_id=99, quantity=1)])
        )


def test_order_lifecycle_deducts_on_ship_and_releases_on_cancel() -> None:
    db = MagicMock()
    service = OrderService(db)
    service.order_repo = MagicMock()
    service.inventory_repo = MagicMock()

    inventory = Inventory(
        id=1, product_id=2, quantity_on_hand=10, quantity_reserved=4, reorder_level=2
    )
    order = Order(
        id=10,
        order_number="ORD-TEST123",
        user_id=1,
        status=OrderStatus.PENDING,
        total_amount=Decimal("40.00"),
        items=[
            OrderItem(
                id=1,
                order_id=10,
                product_id=2,
                quantity=4,
                unit_price=Decimal("10.00"),
                subtotal=Decimal("40.00"),
            )
        ],
    )
    service.order_repo.get_by_id_for_update.return_value = order
    service.inventory_repo.get_by_product_ids_for_update.return_value = {2: inventory}

    # Cannot jump directly from PENDING -> SHIPPED
    with pytest.raises(InvalidStateTransitionError):
        service.transition_status(10, OrderStatus.SHIPPED)

    # PENDING -> CONFIRMED keeps reservation
    service.transition_status(10, OrderStatus.CONFIRMED)
    assert order.status == OrderStatus.CONFIRMED
    assert inventory.quantity_reserved == 4
    assert inventory.quantity_on_hand == 10

    # CONFIRMED -> SHIPPED deducts both reserved and on-hand stock
    service.transition_status(10, OrderStatus.SHIPPED)
    assert order.status == OrderStatus.SHIPPED
    assert inventory.quantity_reserved == 0
    assert inventory.quantity_on_hand == 6

    # SHIPPED -> CANCELLED is rejected
    with pytest.raises(InvalidStateTransitionError):
        service.transition_status(10, OrderStatus.CANCELLED)

    # Separate PENDING order cancelled releases reserved stock without altering on-hand
    inventory.quantity_reserved = 3
    pending_order = Order(
        id=11,
        order_number="ORD-CANCEL1",
        user_id=1,
        status=OrderStatus.PENDING,
        total_amount=Decimal("30.00"),
        items=[
            OrderItem(
                id=2,
                order_id=11,
                product_id=2,
                quantity=3,
                unit_price=Decimal("10.00"),
                subtotal=Decimal("30.00"),
            )
        ],
    )
    service.order_repo.get_by_id_for_update.return_value = pending_order
    service.transition_status(11, OrderStatus.CANCELLED)
    assert pending_order.status == OrderStatus.CANCELLED
    assert inventory.quantity_reserved == 0
    assert inventory.quantity_on_hand == 6
