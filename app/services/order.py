"""Business logic for order lifecycle and inventory reservation/deduction."""

from decimal import Decimal
from uuid import uuid4

from sqlalchemy.orm import Session

from app.core.exceptions import (
    BadRequestError,
    InsufficientStockError,
    InvalidStateTransitionError,
    NotFoundError,
)
from app.models.order import Order, OrderItem, OrderStatus
from app.repositories.inventory import InventoryRepository
from app.repositories.order import OrderRepository
from app.repositories.user import UserRepository
from app.schemas.order import OrderCreate

_ALLOWED_STATUS_TRANSITIONS: dict[OrderStatus, set[OrderStatus]] = {
    OrderStatus.PENDING: {OrderStatus.CONFIRMED, OrderStatus.CANCELLED},
    OrderStatus.CONFIRMED: {OrderStatus.SHIPPED, OrderStatus.CANCELLED},
    OrderStatus.SHIPPED: {OrderStatus.DELIVERED},
    OrderStatus.DELIVERED: set(),
    OrderStatus.CANCELLED: set(),
}


class OrderService:
    """Service orchestrating order placement, status transitions, and stock locking."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.order_repo = OrderRepository(db)
        self.user_repo = UserRepository(db)
        self.inventory_repo = InventoryRepository(db)

    @staticmethod
    def _generate_order_number() -> str:
        return f"ORD-{uuid4().hex[:12].upper()}"

    def create_order(self, payload: OrderCreate) -> Order:
        user = self.user_repo.get_by_id(payload.user_id)
        if user is None:
            raise NotFoundError(f"User with id {payload.user_id} was not found.")
        if not user.is_active:
            raise BadRequestError("Cannot place an order for an inactive user.")

        # Aggregate quantities per product_id and lock in sorted ID order to avoid deadlocks.
        requested_by_product: dict[int, int] = {}
        for item in payload.items:
            requested_by_product[item.product_id] = (
                requested_by_product.get(item.product_id, 0) + item.quantity
            )

        sorted_product_ids = sorted(requested_by_product)
        inventories = self.inventory_repo.get_by_product_ids_for_update(
            sorted_product_ids
        )

        missing_ids = [pid for pid in sorted_product_ids if pid not in inventories]
        if missing_ids:
            raise NotFoundError(
                f"Products not found: {missing_ids}",
                details={"missing_product_ids": missing_ids},
            )

        order_items: list[OrderItem] = []
        total_amount = Decimal("0.00")

        for product_id in sorted_product_ids:
            qty = requested_by_product[product_id]
            inventory = inventories[product_id]
            product = inventory.product

            if not product.is_active:
                raise BadRequestError(
                    f"Product '{product.sku}' (id={product_id}) is inactive."
                )

            if inventory.available_quantity < qty:
                raise InsufficientStockError(
                    f"Insufficient stock for product '{product.sku}' (id={product_id}).",
                    details={
                        "product_id": product_id,
                        "sku": product.sku,
                        "requested": qty,
                        "available": inventory.available_quantity,
                    },
                )

            inventory.quantity_reserved += qty
            unit_price = Decimal(product.price)
            subtotal = (unit_price * qty).quantize(Decimal("0.01"))
            total_amount += subtotal

            order_items.append(
                OrderItem(
                    product_id=product_id,
                    quantity=qty,
                    unit_price=unit_price,
                    subtotal=subtotal,
                )
            )

        order = Order(
            order_number=self._generate_order_number(),
            user_id=user.id,
            status=OrderStatus.PENDING,
            total_amount=total_amount,
            notes=payload.notes,
            items=order_items,
        )
        self.order_repo.create(order)
        self.db.commit()
        self.db.refresh(order)
        return order

    def get_order(self, order_id: int) -> Order:
        order = self.order_repo.get_by_id(order_id)
        if order is None:
            raise NotFoundError(f"Order with id {order_id} was not found.")
        return order

    def list_orders(
        self,
        skip: int = 0,
        limit: int = 20,
        user_id: int | None = None,
        status: OrderStatus | None = None,
    ) -> tuple[list[Order], int]:
        return self.order_repo.list_orders(
            skip=skip,
            limit=limit,
            user_id=user_id,
            status=status,
        )

    def transition_status(self, order_id: int, new_status: OrderStatus) -> Order:
        order = self.order_repo.get_by_id_for_update(order_id)
        if order is None:
            raise NotFoundError(f"Order with id {order_id} was not found.")

        allowed = _ALLOWED_STATUS_TRANSITIONS[order.status]
        if new_status not in allowed:
            raise InvalidStateTransitionError(
                f"Cannot transition order from {order.status.value} to {new_status.value}.",
                details={
                    "current_status": order.status.value,
                    "requested_status": new_status.value,
                    "allowed_transitions": sorted(s.value for s in allowed),
                },
            )

        if new_status in {OrderStatus.SHIPPED, OrderStatus.CANCELLED}:
            self._apply_inventory_transition(order, new_status)

        order.status = new_status
        self.db.commit()
        self.db.refresh(order)
        return order

    def _apply_inventory_transition(
        self, order: Order, target_status: OrderStatus
    ) -> None:
        quantities_by_product: dict[int, int] = {}
        for item in order.items:
            quantities_by_product[item.product_id] = (
                quantities_by_product.get(item.product_id, 0) + item.quantity
            )

        inventories = self.inventory_repo.get_by_product_ids_for_update(
            list(quantities_by_product)
        )
        for product_id in sorted(quantities_by_product):
            qty = quantities_by_product[product_id]
            inventory = inventories.get(product_id)
            if inventory is None:
                raise NotFoundError(
                    f"Inventory for product_id {product_id} was not found."
                )

            if target_status == OrderStatus.SHIPPED:
                inventory.quantity_reserved -= qty
                inventory.quantity_on_hand -= qty
            elif target_status == OrderStatus.CANCELLED:
                inventory.quantity_reserved -= qty
