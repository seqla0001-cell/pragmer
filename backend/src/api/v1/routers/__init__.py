"""API routers module."""

from src.api.v1.routers.auth import router as auth_router
from src.api.v1.routers.connections import router as connections_router
from src.api.v1.routers.products import router as products_router

__all__ = [
    "auth_router",
    "connections_router",
    "products_router",
]
