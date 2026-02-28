"""API v1 module."""

from fastapi import APIRouter

from src.api.v1.routers import auth_router, connections_router, products_router

# Create v1 router
router = APIRouter()

# Include all routers
router.include_router(auth_router)
router.include_router(connections_router)
router.include_router(products_router)
