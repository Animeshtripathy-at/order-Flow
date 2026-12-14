"""Inventory management API endpoints."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.common import PaginatedResponse
from app.schemas.inventory import (
    InventoryAdjustRequest,
    InventoryResponse,
    InventoryUpdateRequest,
)
from app.services.inventory import InventoryService

router = APIRouter(prefix="/inventory", tags=["Inventory"])


@router.get(
    "/low-stock",
    response_model=PaginatedResponse[InventoryResponse],
    summary="List products at or below their reorder threshold",
)
def list_low_stock(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    active_products_only: bool = Query(default=True),
    db: Session = Depends(get_db),
) -> PaginatedResponse[InventoryResponse]:
    items, total = InventoryService(db).list_low_stock(
        skip=skip,
        limit=limit,
        active_products_only=active_products_only,
    )
    return PaginatedResponse[InventoryResponse](
        items=[InventoryResponse.model_validate(item) for item in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/{product_id}",
    response_model=InventoryResponse,
    summary="Get inventory levels for a product",
)
def get_inventory(
    product_id: int,
    db: Session = Depends(get_db),
) -> InventoryResponse:
    inventory = InventoryService(db).get_inventory(product_id)
    return InventoryResponse.model_validate(inventory)


@router.post(
    "/{product_id}/adjust",
    response_model=InventoryResponse,
    summary="Adjust on-hand inventory quantity",
)
def adjust_stock(
    product_id: int,
    payload: InventoryAdjustRequest,
    db: Session = Depends(get_db),
) -> InventoryResponse:
    inventory = InventoryService(db).adjust_stock(product_id, payload)
    return InventoryResponse.model_validate(inventory)


@router.patch(
    "/{product_id}",
    response_model=InventoryResponse,
    summary="Update inventory reorder threshold",
)
def update_inventory(
    product_id: int,
    payload: InventoryUpdateRequest,
    db: Session = Depends(get_db),
) -> InventoryResponse:
    inventory = InventoryService(db).update_inventory(product_id, payload)
    return InventoryResponse.model_validate(inventory)
