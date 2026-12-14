"""Version 1 API router aggregation."""

from fastapi import APIRouter

from app.api.v1.inventory import router as inventory_router
from app.api.v1.orders import router as orders_router
from app.api.v1.products import router as products_router
from app.api.v1.users import router as users_router

api_v1_router = APIRouter()
api_v1_router.include_router(users_router)
api_v1_router.include_router(products_router)
api_v1_router.include_router(inventory_router)
api_v1_router.include_router(orders_router)
