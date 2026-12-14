"""Data access repositories package."""

from app.repositories.inventory import InventoryRepository
from app.repositories.order import OrderRepository
from app.repositories.product import ProductRepository
from app.repositories.user import UserRepository

__all__ = [
    "InventoryRepository",
    "OrderRepository",
    "ProductRepository",
    "UserRepository",
]
