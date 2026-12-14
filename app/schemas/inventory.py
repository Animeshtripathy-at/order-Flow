"""Pydantic schemas for Inventory endpoints."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class InventoryResponse(BaseModel):
    """Serialized inventory status for a product."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int
    quantity_on_hand: int
    quantity_reserved: int
    available_quantity: int
    reorder_level: int
    is_low_stock: bool
    updated_at: datetime


class InventoryAdjustRequest(BaseModel):
    """Payload to add or remove stock on hand."""

    delta: int = Field(..., description="Positive to restock, negative to deduct.")

    @field_validator("delta")
    @classmethod
    def delta_must_be_non_zero(cls, value: int) -> int:
        if value == 0:
            raise ValueError("Adjustment delta must not be zero.")
        return value


class InventoryUpdateRequest(BaseModel):
    """Payload to update inventory configuration (e.g., reorder threshold)."""

    reorder_level: int = Field(..., ge=0)
