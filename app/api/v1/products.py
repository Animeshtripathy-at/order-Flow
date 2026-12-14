"""Product catalog API endpoints."""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.common import PaginatedResponse
from app.schemas.product import ProductCreate, ProductResponse, ProductUpdate
from app.services.product import ProductService

router = APIRouter(prefix="/products", tags=["Products"])


@router.post(
    "",
    response_model=ProductResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a product with initial inventory",
)
def create_product(
    payload: ProductCreate,
    db: Session = Depends(get_db),
) -> ProductResponse:
    product = ProductService(db).create_product(payload)
    return ProductResponse.model_validate(product)


@router.get(
    "",
    response_model=PaginatedResponse[ProductResponse],
    summary="List products",
)
def list_products(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    active_only: bool = Query(default=True),
    search: str | None = Query(default=None, max_length=100),
    db: Session = Depends(get_db),
) -> PaginatedResponse[ProductResponse]:
    items, total = ProductService(db).list_products(
        skip=skip,
        limit=limit,
        active_only=active_only,
        search=search,
    )
    return PaginatedResponse[ProductResponse](
        items=[ProductResponse.model_validate(item) for item in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/{product_id}",
    response_model=ProductResponse,
    summary="Get a product by ID",
)
def get_product(
    product_id: int,
    db: Session = Depends(get_db),
) -> ProductResponse:
    product = ProductService(db).get_product(product_id)
    return ProductResponse.model_validate(product)


@router.patch(
    "/{product_id}",
    response_model=ProductResponse,
    summary="Update a product",
)
def update_product(
    product_id: int,
    payload: ProductUpdate,
    db: Session = Depends(get_db),
) -> ProductResponse:
    product = ProductService(db).update_product(product_id, payload)
    return ProductResponse.model_validate(product)


@router.delete(
    "/{product_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Deactivate a product",
)
def deactivate_product(
    product_id: int,
    db: Session = Depends(get_db),
) -> None:
    ProductService(db).deactivate_product(product_id)
