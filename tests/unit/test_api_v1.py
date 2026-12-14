"""Unit tests for API v1 routes using dependency overrides and mocked services."""

from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from app.database.session import get_db
from app.main import app
from app.models.inventory import Inventory
from app.models.order import Order, OrderItem, OrderStatus
from app.models.product import Product
from app.models.user import User

NOW = datetime.now(timezone.utc)


def _override_get_db():
    yield MagicMock()


def test_api_v1_users_products_inventory_and_orders() -> None:
    app.dependency_overrides[get_db] = _override_get_db
    client = TestClient(app)

    try:
        user = User(
            id=1,
            email="alice@example.com",
            full_name="Alice",
            is_active=True,
            created_at=NOW,
            updated_at=NOW,
        )
        with patch("app.api.v1.users.UserService.create_user", return_value=user):
            resp = client.post(
                "/api/v1/users",
                json={"email": "alice@example.com", "full_name": "Alice"},
            )
        assert resp.status_code == 201
        assert resp.json()["email"] == "alice@example.com"

        inventory = Inventory(
            id=1,
            product_id=1,
            quantity_on_hand=20,
            quantity_reserved=0,
            reorder_level=5,
            updated_at=NOW,
        )
        product = Product(
            id=1,
            sku="MOUSE-01",
            name="Wireless Mouse",
            description="Ergonomic",
            price=Decimal("29.99"),
            is_active=True,
            created_at=NOW,
            updated_at=NOW,
            inventory=inventory,
        )
        with patch("app.api.v1.products.ProductService.create_product", return_value=product):
            resp = client.post(
                "/api/v1/products",
                json={
                    "sku": "MOUSE-01",
                    "name": "Wireless Mouse",
                    "description": "Ergonomic",
                    "price": "29.99",
                    "initial_stock": 20,
                    "reorder_level": 5,
                },
            )
        assert resp.status_code == 201
        assert resp.json()["inventory"]["available_quantity"] == 20

        with patch(
            "app.api.v1.inventory.InventoryService.list_low_stock",
            return_value=([inventory], 1),
        ):
            resp = client.get("/api/v1/inventory/low-stock")
        assert resp.status_code == 200
        assert resp.json()["total"] == 1

        order = Order(
            id=1,
            order_number="ORD-ABC123",
            user_id=1,
            status=OrderStatus.PENDING,
            total_amount=Decimal("59.98"),
            notes=None,
            created_at=NOW,
            updated_at=NOW,
            items=[
                OrderItem(
                    id=1,
                    order_id=1,
                    product_id=1,
                    quantity=2,
                    unit_price=Decimal("29.99"),
                    subtotal=Decimal("59.98"),
                )
            ],
        )
        with patch("app.api.v1.orders.OrderService.create_order", return_value=order):
            resp = client.post(
                "/api/v1/orders",
                json={"user_id": 1, "items": [{"product_id": 1, "quantity": 2}]},
            )
        assert resp.status_code == 201
        assert resp.json()["status"] == "PENDING"
        assert resp.json()["total_amount"] == "59.98"
    finally:
        app.dependency_overrides.clear()
