"""Repository for Order and OrderItem persistence operations."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models.order import Order, OrderStatus


class OrderRepository:
    """Data access methods for Order records."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, order_id: int) -> Order | None:
        stmt = (
            select(Order)
            .options(selectinload(Order.items))
            .where(Order.id == order_id)
        )
        return self.db.scalars(stmt).first()

    def get_by_id_for_update(self, order_id: int) -> Order | None:
        stmt = (
            select(Order)
            .options(selectinload(Order.items))
            .where(Order.id == order_id)
            .with_for_update()
        )
        return self.db.scalars(stmt).first()

    def list_orders(
        self,
        skip: int = 0,
        limit: int = 20,
        user_id: int | None = None,
        status: OrderStatus | None = None,
    ) -> tuple[list[Order], int]:
        filters = []
        if user_id is not None:
            filters.append(Order.user_id == user_id)
        if status is not None:
            filters.append(Order.status == status)

        total = self.db.scalar(select(func.count(Order.id)).where(*filters)) or 0
        stmt = (
            select(Order)
            .options(selectinload(Order.items))
            .where(*filters)
            .order_by(Order.created_at.desc(), Order.id.desc())
            .offset(skip)
            .limit(limit)
        )
        items = list(self.db.scalars(stmt).all())
        return items, int(total)

    def create(self, order: Order) -> Order:
        self.db.add(order)
        self.db.flush()
        return order
