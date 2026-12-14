"""Order lifecycle API endpoints."""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.order import OrderStatus
from app.schemas.common import PaginatedResponse
from app.schemas.order import OrderCreate, OrderResponse, OrderStatusUpdate
from app.services.order import OrderService

router = APIRouter(prefix="/orders", tags=["Orders"])


@router.post(
    "",
    response_model=OrderResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Place a new order and reserve inventory",
)
def create_order(
    payload: OrderCreate,
    db: Session = Depends(get_db),
) -> OrderResponse:
    order = OrderService(db).create_order(payload)
    return OrderResponse.model_validate(order)


@router.get(
    "",
    response_model=PaginatedResponse[OrderResponse],
    summary="List orders",
)
def list_orders(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    user_id: int | None = Query(default=None, gt=0),
    order_status: OrderStatus | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
) -> PaginatedResponse[OrderResponse]:
    items, total = OrderService(db).list_orders(
        skip=skip,
        limit=limit,
        user_id=user_id,
        status=order_status,
    )
    return PaginatedResponse[OrderResponse](
        items=[OrderResponse.model_validate(item) for item in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/{order_id}",
    response_model=OrderResponse,
    summary="Get an order by ID",
)
def get_order(
    order_id: int,
    db: Session = Depends(get_db),
) -> OrderResponse:
    order = OrderService(db).get_order(order_id)
    return OrderResponse.model_validate(order)


@router.patch(
    "/{order_id}/status",
    response_model=OrderResponse,
    summary="Transition order status and update inventory accordingly",
)
def update_order_status(
    order_id: int,
    payload: OrderStatusUpdate,
    db: Session = Depends(get_db),
) -> OrderResponse:
    order = OrderService(db).transition_status(order_id, payload.status)
    return OrderResponse.model_validate(order)


@router.post(
    "/{order_id}/cancel",
    response_model=OrderResponse,
    summary="Cancel an order and release reserved inventory",
)
def cancel_order(
    order_id: int,
    db: Session = Depends(get_db),
) -> OrderResponse:
    order = OrderService(db).transition_status(order_id, OrderStatus.CANCELLED)
    return OrderResponse.model_validate(order)
