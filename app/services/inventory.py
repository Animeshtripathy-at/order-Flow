"""Business logic for inventory adjustments and low-stock monitoring."""

from sqlalchemy.orm import Session

from app.core.exceptions import InsufficientStockError, NotFoundError
from app.models.inventory import Inventory
from app.repositories.inventory import InventoryRepository
from app.schemas.inventory import InventoryAdjustRequest, InventoryUpdateRequest


class InventoryService:
    """Service managing stock adjustments, thresholds, and low-stock queries."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = InventoryRepository(db)

    def get_inventory(self, product_id: int) -> Inventory:
        inventory = self.repo.get_by_product_id(product_id)
        if inventory is None:
            raise NotFoundError(f"Inventory for product_id {product_id} was not found.")
        return inventory

    def adjust_stock(
        self, product_id: int, payload: InventoryAdjustRequest
    ) -> Inventory:
        inventory = self.repo.get_by_product_id_for_update(product_id)
        if inventory is None:
            raise NotFoundError(f"Inventory for product_id {product_id} was not found.")

        new_on_hand = inventory.quantity_on_hand + payload.delta
        if new_on_hand < inventory.quantity_reserved:
            raise InsufficientStockError(
                "Cannot reduce on-hand stock below currently reserved quantity.",
                details={
                    "product_id": product_id,
                    "quantity_on_hand": inventory.quantity_on_hand,
                    "quantity_reserved": inventory.quantity_reserved,
                    "delta": payload.delta,
                },
            )

        inventory.quantity_on_hand = new_on_hand
        self.db.commit()
        self.db.refresh(inventory)
        return inventory

    def update_inventory(
        self, product_id: int, payload: InventoryUpdateRequest
    ) -> Inventory:
        inventory = self.repo.get_by_product_id_for_update(product_id)
        if inventory is None:
            raise NotFoundError(f"Inventory for product_id {product_id} was not found.")

        inventory.reorder_level = payload.reorder_level
        self.db.commit()
        self.db.refresh(inventory)
        return inventory

    def list_low_stock(
        self, skip: int = 0, limit: int = 20, active_products_only: bool = True
    ) -> tuple[list[Inventory], int]:
        return self.repo.list_low_stock(
            skip=skip,
            limit=limit,
            active_products_only=active_products_only,
        )
