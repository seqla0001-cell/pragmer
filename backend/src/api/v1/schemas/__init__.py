"""API schemas module."""

from src.api.v1.schemas.auth import (
    LoginRequest,
    OrganizationResponse,
    RefreshTokenRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
    UserWithOrganizationsResponse,
)
from src.api.v1.schemas.connection import (
    ConnectionCreateRequest,
    ConnectionListResponse,
    ConnectionResponse,
    ConnectionUpdateRequest,
    SyncStatusResponse,
)
from src.api.v1.schemas.product import (
    ProductCostRequest,
    ProductCostResponse,
    ProductFilterParams,
    ProductListResponse,
    ProductResponse,
    ProductWithAnalytics,
)

__all__ = [
    # Auth
    "RegisterRequest",
    "LoginRequest",
    "RefreshTokenRequest",
    "TokenResponse",
    "UserResponse",
    "OrganizationResponse",
    "UserWithOrganizationsResponse",
    # Connection
    "ConnectionCreateRequest",
    "ConnectionUpdateRequest",
    "ConnectionResponse",
    "ConnectionListResponse",
    "SyncStatusResponse",
    # Product
    "ProductCostRequest",
    "ProductCostResponse",
    "ProductFilterParams",
    "ProductListResponse",
    "ProductResponse",
    "ProductWithAnalytics",
]
