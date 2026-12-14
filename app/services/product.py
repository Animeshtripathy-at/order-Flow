"""Business logic for product catalog management."""

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.models.inventory import Inventory
from app.models.product import Product
from app.repositories.inventory import InventoryRepository
from app.repositories.product import ProductRepository
from app.schemas.product import ProductCreate, ProductUpdate


class ProductService:
    """Service orchestrating Product and initial Inventory creation."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.product_repo = ProductRepository(db)
        self.inventory_repo = InventoryRepository(db)

    def create_product(self, payload: ProductCreate) -> Product:
        if self.product_repo.get_by_sku(payload.sku) is not None:
            raise ConflictError(f"A product with SKU '{payload.sku}' already exists.")

        product = Product(
            sku=payload.sku,
            name=payload.name,
            description=payload.description,
            price=payload.price,
        )
        self.product_repo.create(product)

        inventory = Inventory(
            product_id=product.id,
            quantity_on_hand=payload.initial_stock,
            quantity_reserved=0,
            reorder_level=payload.reorder_level,
        )
        self.inventory_repo.create(inventory)

        self.db.commit()
        self.db.refresh(product)
        return product

    def get_product(self, product_id: int) -> Product:
        product = self.product_repo.get_by_id(product_id)
        if product is None:
            raise NotFoundError(f"Product with id {product_id} was not found.")
        return product

    def list_products(
        self,
        skip: int = 0,
        limit: int = 20,
        active_only: bool = True,
        search: str | None = None,
    ) -> tuple[list[Product], int]:
        return self.product_repo.list_products(
            skip=skip,
            limit=limit,
            active_only=active_only,
            search=search,
        )

    def update_product(self, product_id: int, payload: ProductUpdate) -> Product:
        product = self.get_product(product_id)
        updates = payload.model_dump(exclude_unset=True)
        for field, value in updates.items():
            setattr(product, field, value)

        self.db.commit()
        self.db.refresh(product)
        return product

    def deactivate_product(self, product_id: int) -> None:
        product = self.get_product(product_id)
        product.is_active = False
        self.db.commit()
