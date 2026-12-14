"""Pydantic schemas for Order endpoints."""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.models.order import OrderStatus


class OrderItemCreate(BaseModel):
    """Line item input when creating an order."""

    product_id: int = Field(..., gt=0)
    quantity: int = Field(..., gt=0)


class OrderCreate(BaseModel):
    """Payload to create a customer order and reserve inventory."""

    user_id: int = Field(..., gt=0)
    items: list[OrderItemCreate] = Field(..., min_length=1)
    notes: str | None = Field(default=None, max_length=2000)


class OrderStatusUpdate(BaseModel):
    """Payload to transition an order to a new status."""

    status: OrderStatus


class OrderItemResponse(BaseModel):
    """Serialized order line item."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int
    quantity: int
    unit_price: Decimal
    subtotal: Decimal


class OrderResponse(BaseModel):
    """Serialized order representation with line items."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    order_number: str
    user_id: int
    status: OrderStatus
    total_amount: Decimal
    notes: str | None
    created_at: datetime
    updated_at: datetime
    items: list[OrderItemResponse]
