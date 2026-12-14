"""Repository for Inventory persistence and row-level locking."""

from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models.inventory import Inventory
from app.models.product import Product


class InventoryRepository:
    """Data access methods for Inventory records."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_product_id(self, product_id: int) -> Inventory | None:
        stmt = select(Inventory).where(Inventory.product_id == product_id)
        return self.db.scalars(stmt).first()

    def get_by_product_id_for_update(self, product_id: int) -> Inventory | None:
        stmt = (
            select(Inventory)
            .where(Inventory.product_id == product_id)
            .with_for_update()
        )
        return self.db.scalars(stmt).first()

    def get_by_product_ids_for_update(
        self, product_ids: Sequence[int]
    ) -> dict[int, Inventory]:
        if not product_ids:
            return {}
        ordered_ids = sorted(set(product_ids))
        stmt = (
            select(Inventory)
            .options(joinedload(Inventory.product))
            .where(Inventory.product_id.in_(ordered_ids))
            .order_by(Inventory.product_id.asc())
            .with_for_update()
        )
        records = self.db.scalars(stmt).all()
        return {record.product_id: record for record in records}

    def list_low_stock(
        self, skip: int = 0, limit: int = 20, active_products_only: bool = True
    ) -> tuple[list[Inventory], int]:
        condition = (
            Inventory.quantity_on_hand - Inventory.quantity_reserved
        ) <= Inventory.reorder_level
        filters = [condition]
        if active_products_only:
            filters.append(Product.is_active.is_(True))

        count_stmt = (
            select(func.count(Inventory.id))
            .join(Inventory.product)
            .where(*filters)
        )
        total = self.db.scalar(count_stmt) or 0

        stmt = (
            select(Inventory)
            .join(Inventory.product)
            .where(*filters)
            .order_by((Inventory.quantity_on_hand - Inventory.quantity_reserved).asc())
            .offset(skip)
            .limit(limit)
        )
        items = list(self.db.scalars(stmt).all())
        return items, int(total)

    def create(self, inventory: Inventory) -> Inventory:
        self.db.add(inventory)
        self.db.flush()
        return inventory
