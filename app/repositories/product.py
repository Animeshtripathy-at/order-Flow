"""Repository for Product persistence operations."""

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.product import Product


class ProductRepository:
    """Data access methods for Product records."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, product_id: int) -> Product | None:
        return self.db.get(Product, product_id)

    def get_by_sku(self, sku: str) -> Product | None:
        stmt = select(Product).where(Product.sku == sku)
        return self.db.scalars(stmt).first()

    def list_products(
        self,
        skip: int = 0,
        limit: int = 20,
        active_only: bool = True,
        search: str | None = None,
    ) -> tuple[list[Product], int]:
        filters = []
        if active_only:
            filters.append(Product.is_active.is_(True))
        if search:
            pattern = f"%{search.strip()}%"
            filters.append(or_(Product.name.ilike(pattern), Product.sku.ilike(pattern)))

        count_stmt = select(func.count(Product.id)).where(*filters)
        total = self.db.scalar(count_stmt) or 0

        stmt = (
            select(Product)
            .where(*filters)
            .order_by(Product.id.asc())
            .offset(skip)
            .limit(limit)
        )
        items = list(self.db.scalars(stmt).all())
        return items, int(total)

    def create(self, product: Product) -> Product:
        self.db.add(product)
        self.db.flush()
        return product
