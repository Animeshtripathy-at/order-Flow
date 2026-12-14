"""Live MySQL integration test covering Phase 2 order and inventory flow."""

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.exceptions import DatabaseConnectionError
from app.database.session import SessionLocal, check_database_connection
from app.main import app
from app.models.order import Order
from app.models.product import Product
from app.models.user import User


def test_live_order_and_inventory_lifecycle() -> None:
    settings = get_settings()
    if not settings.is_database_configured:
        pytest.skip("MySQL environment variables are not configured.")

    try:
        check_database_connection()
    except DatabaseConnectionError:
        pytest.skip("MySQL database is not reachable from the current environment.")

    client = TestClient(app)
    suffix = uuid4().hex[:8].upper()
    created_user_id: int | None = None
    created_product_id: int | None = None
    created_order_ids: list[int] = []

    try:
        user_resp = client.post(
            "/api/v1/users",
            json={
                "email": f"integration-{suffix.lower()}@example.com",
                "full_name": "Integration Tester",
            },
        )
        assert user_resp.status_code == 201
        created_user_id = user_resp.json()["id"]

        prod_resp = client.post(
            "/api/v1/products",
            json={
                "sku": f"INT-{suffix}",
                "name": "Integration Item",
                "price": "15.00",
                "initial_stock": 10,
                "reorder_level": 3,
            },
        )
        assert prod_resp.status_code == 201
        created_product_id = prod_resp.json()["id"]

        # Place order for 4 units -> reserved=4, available=6
        order_resp = client.post(
            "/api/v1/orders",
            json={
                "user_id": created_user_id,
                "items": [{"product_id": created_product_id, "quantity": 4}],
            },
        )
        assert order_resp.status_code == 201
        order_id = order_resp.json()["id"]
        created_order_ids.append(order_id)

        inv_resp = client.get(f"/api/v1/inventory/{created_product_id}")
        assert inv_resp.status_code == 200
        assert inv_resp.json()["quantity_reserved"] == 4
        assert inv_resp.json()["available_quantity"] == 6

        # Confirm and ship -> on_hand=6, reserved=0
        assert (
            client.patch(
                f"/api/v1/orders/{order_id}/status", json={"status": "CONFIRMED"}
            ).status_code
            == 200
        )
        assert (
            client.patch(
                f"/api/v1/orders/{order_id}/status", json={"status": "SHIPPED"}
            ).status_code
            == 200
        )

        inv_after_ship = client.get(f"/api/v1/inventory/{created_product_id}").json()
        assert inv_after_ship["quantity_on_hand"] == 6
        assert inv_after_ship["quantity_reserved"] == 0
    finally:
        with SessionLocal() as db:
            if created_order_ids:
                db.query(Order).filter(Order.id.in_(created_order_ids)).delete(
                    synchronize_session=False
                )
            if created_product_id is not None:
                db.query(Product).filter(Product.id == created_product_id).delete(
                    synchronize_session=False
                )
            if created_user_id is not None:
                db.query(User).filter(User.id == created_user_id).delete(
                    synchronize_session=False
                )
            db.commit()
