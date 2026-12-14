"""Pydantic request and response schemas."""

from app.schemas.common import PaginatedResponse
from app.schemas.health import DatabaseHealthResponse, HealthResponse
from app.schemas.inventory import (
    InventoryAdjustRequest,
    InventoryResponse,
    InventoryUpdateRequest,
)
from app.schemas.order import (
    OrderCreate,
    OrderItemCreate,
    OrderItemResponse,
    OrderResponse,
    OrderStatusUpdate,
)
from app.schemas.product import ProductCreate, ProductResponse, ProductUpdate
from app.schemas.user import UserCreate, UserResponse, UserUpdate

__all__ = [
    "DatabaseHealthResponse",
    "HealthResponse",
    "InventoryAdjustRequest",
    "InventoryResponse",
    "InventoryUpdateRequest",
    "OrderCreate",
    "OrderItemCreate",
    "OrderItemResponse",
    "OrderResponse",
    "OrderStatusUpdate",
    "PaginatedResponse",
    "ProductCreate",
    "ProductResponse",
    "ProductUpdate",
    "UserCreate",
    "UserResponse",
    "UserUpdate",
]
